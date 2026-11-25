"""Geçmiş döngü pencereleriyle LSTM (#14) ve kompakt Transformer (#15).

**Pencere ve maske**

- **Pencere:** ``k`` döngüsünün girdisi, aynı hücrenin ``k − L + 1 … k`` döngülerindeki öznitelik
  vektörleridir. Pencere ``k``'da biter; gelecek döngüler hiçbir zaman girmez.
- **Kısa geçmiş:** ``k < L`` iken pencere soldan sıfırla doldurulur ve maske taşınır. LSTM yalnız
  gerçek adımları işler (pack). Transformer'da dolgu adımları ``src_key_padding_mask`` ile görünmez.
  Kısa geçmişli satırlar da tahmin alır; kapsama kaybı olmaz, bu satırların oranı raporlanır.
- **Bilgi ufku (Transformer):** Yalnız pencerenin son adımı tahmin edilir ve pencere ``k``'da biter.
  Bu yüzden ek bir nedensellik (causal) maskesi gerekmez; pencere içindeki tüm adımlar zaten geçmiştir.

**Eğitim**

- **Normalizasyon:** Girdi ve hedef yalnız eğitim hücrelerinden hesaplanan ortalama/std ile normalize
  edilir. Eksik değerler normalize edildikten sonra 0'a çekilir; eksiklik maskesi ayrı kanaldır.
- **Erken durdurma:** Eğitim hücrelerinin %15'i (hücre bazlı, tohumla) ayrılır. En iyi epoch bu hücrelerde
  makro MAE ile seçilir ve o checkpoint geri yüklenir.
- **Kararlılık:** Gradient kırpma (1.0) ve NaN denetimi var; kayıp NaN olursa eğitim hata verir.
- **Ağırlık ve seyreltme:** Her hücreye eşit toplam ağırlık verilir. Eğitim örnekleri hücre başına en çok
  200 hedef konumla sınırlıdır, ama pencereler her zaman hücrenin tam geçmişinden kurulur.

PyTorch isteğe bağlıdır (``requirements-dl.txt``). Kurulu değilse bu modeller benchmark'ta "atlandı" olarak
raporlanır.
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd

KEYS = ["dataset_id", "cell_id", "cycle_index"]


def make_windows(df: pd.DataFrame, cols: list[str], window: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Her satır için (window, n_features) pencere, maske ve satır sırası.

    ``df`` hücre ve ``label_cycle`` sırasına göre işlenir; döndürülen dizilerin sırası ``df.index`` sırasıdır.
    """
    from numpy.lib.stride_tricks import sliding_window_view

    n, f = len(df), len(cols)
    X = np.zeros((n, window, f), np.float32)
    M = np.zeros((n, window), bool)
    vals = df[cols].to_numpy(np.float32)
    lc = df["label_cycle"].to_numpy()
    groups = df.groupby(["dataset_id", "cell_id"], sort=False).indices  # konumsal indeksler
    for idx in groups.values():
        idx = idx[np.argsort(lc[idx], kind="stable")]
        v = np.vstack([np.zeros((window - 1, f), np.float32), vals[idx]])
        X[idx] = sliding_window_view(v, window, axis=0).transpose(0, 2, 1)
        m = np.concatenate([np.zeros(window - 1, bool), np.ones(len(idx), bool)])
        M[idx] = sliding_window_view(m, window)
    return X, M, np.arange(n)


def _require_torch():
    import torch  # noqa: F401  (ImportError benchmark'ta "atlandı" olarak raporlanır)

    return torch


def _build_net(kind: str, n_in: int, hidden: int, layers: int, dropout: float, heads: int, window: int):
    torch = _require_torch()
    nn = torch.nn

    class LSTMNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm = nn.LSTM(n_in, hidden, num_layers=layers, batch_first=True, dropout=dropout if layers > 1 else 0.0)
            self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden, 1))

        def forward(self, x, mask):
            lengths = mask.sum(1).clamp(min=1)
            w = x.shape[1]
            # dolgu solda: gerçek adımları başa kaydırıp (gather) pack et
            idx = (torch.arange(w, device=x.device)[None, :] + (w - lengths)[:, None]).clamp(max=w - 1)
            shifted = torch.gather(x, 1, idx[:, :, None].expand(-1, -1, x.shape[2]))
            lengths = lengths.cpu()
            packed = nn.utils.rnn.pack_padded_sequence(shifted, lengths, batch_first=True, enforce_sorted=False)
            _, (h, _) = self.lstm(packed)
            return self.head(h[-1]).squeeze(-1)

    class TransformerNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.embed = nn.Linear(n_in, hidden)
            self.pos = nn.Parameter(torch.zeros(1, window, hidden))
            nn.init.normal_(self.pos, std=0.02)
            enc = nn.TransformerEncoderLayer(hidden, heads, dim_feedforward=2 * hidden, dropout=dropout, batch_first=True)
            self.encoder = nn.TransformerEncoder(enc, layers, enable_nested_tensor=False)
            self.head = nn.Linear(hidden, 1)

        def forward(self, x, mask):
            h = self.encoder(self.embed(x) + self.pos, src_key_padding_mask=~mask)
            return self.head(h[:, -1]).squeeze(-1)  # son adım = tahmin döngüsü k (her zaman gerçek)

    return LSTMNet() if kind == "lstm" else TransformerNet()


class SequenceRegressor:
    """Benchmark arayüzü: ``fit(df, y, sample_weight)`` / ``predict(df)``; ``df`` anahtar ve label_cycle içerir."""

    needs_context = True

    def __init__(self, kind: str = "lstm", feature_cols: list[str] | None = None, window: int = 20, hidden: int = 32,
                 layers: int = 1, dropout: float = 0.1, heads: int = 2, lr: float = 1e-3, batch_size: int = 256,
                 max_epochs: int = 40, patience: int = 6, max_rows_per_cell: int = 200, seed: int = 0):
        self.kind, self.feature_cols, self.window, self.hidden, self.layers = kind, feature_cols, window, hidden, layers
        self.dropout, self.heads, self.lr, self.batch_size = dropout, heads, lr, batch_size
        self.max_epochs, self.patience, self.max_rows_per_cell, self.seed = max_epochs, patience, max_rows_per_cell, seed

    # ------------------------------------------------------------------ yardımcılar
    def _prep(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        X, M, _ = make_windows(df, self.feature_cols, self.window)
        miss = np.isnan(X)
        X = (X - self.mu_) / self.sd_
        X[miss] = 0.0
        X = np.concatenate([X, miss.astype(np.float32)], axis=2)  # eksiklik kanalı
        X[~M] = 0.0
        return X.astype(np.float32), M

    def _targets_positions(self, df: pd.DataFrame, rng) -> np.ndarray:
        pos = []
        for _, g in df.reset_index(drop=True).groupby(["dataset_id", "cell_id"], sort=False):
            idx = g.sort_values("label_cycle").index.to_numpy()
            if len(idx) > self.max_rows_per_cell:
                idx = idx[np.unique(np.linspace(0, len(idx) - 1, self.max_rows_per_cell).round().astype(int))]
            pos.append(idx)
        return np.concatenate(pos)

    # ------------------------------------------------------------------ eğitim
    def fit(self, df: pd.DataFrame, y, sample_weight=None):
        torch = _require_torch()
        t0 = time.time()
        torch.manual_seed(self.seed)
        rng = np.random.default_rng(self.seed)
        df = df.reset_index(drop=True)
        y = np.asarray(y, np.float32)
        vals = df[self.feature_cols].to_numpy(np.float64)
        self.mu_ = np.nan_to_num(np.nanmean(vals, 0)).astype(np.float32)
        sd = np.nan_to_num(np.nanstd(vals, 0))
        self.sd_ = np.where(sd > 1e-8, sd, 1.0).astype(np.float32)
        self.y_mu_, self.y_sd_ = float(y.mean()), float(y.std() or 1.0)
        X, M = self._prep(df)
        ys = (y - self.y_mu_) / self.y_sd_
        cell = (df["dataset_id"].astype(str) + "|" + df["cell_id"].astype(str)).to_numpy()
        uniq = np.unique(cell)
        n_val = max(1, int(round(0.15 * len(uniq)))) if len(uniq) >= 4 else 0
        val_cells = set(rng.choice(uniq, n_val, replace=False)) if n_val else set()
        is_val = np.isin(cell, list(val_cells))
        pos = self._targets_positions(df, rng)
        tr_pos = pos[~is_val[pos]]
        va_pos = np.where(is_val)[0]
        counts = pd.Series(cell[tr_pos]).value_counts()
        w = (1.0 / counts.reindex(cell[tr_pos]).to_numpy()).astype(np.float32)
        w = w * len(w) / w.sum()

        self.net_ = _build_net(self.kind, X.shape[2], self.hidden, self.layers, self.dropout, self.heads, self.window)
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr, weight_decay=1e-5)
        Xt, Mt, yt, wt = torch.from_numpy(X), torch.from_numpy(M), torch.from_numpy(ys), torch.from_numpy(w)
        best, best_state, bad, self.curve_ = np.inf, None, 0, []
        for epoch in range(self.max_epochs):
            self.net_.train()
            perm = rng.permutation(len(tr_pos))
            losses = []
            for b in range(0, len(perm), self.batch_size):
                ib = tr_pos[perm[b:b + self.batch_size]]
                wb = wt[perm[b:b + self.batch_size]]
                pred = self.net_(Xt[ib], Mt[ib])
                loss = (wb * torch.nn.functional.smooth_l1_loss(pred, yt[ib], reduction="none")).mean()
                if not torch.isfinite(loss):
                    raise FloatingPointError(f"{self.kind}: kayıp NaN/inf (epoch {epoch})")
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.net_.parameters(), 1.0)
                opt.step()
                losses.append(float(loss))
            val_mae = self._val_mae(Xt, Mt, y, cell, va_pos) if len(va_pos) else float(np.mean(losses))
            self.curve_.append({"epoch": epoch + 1, "train_loss": float(np.mean(losses)), "val_mae_macro": val_mae})
            if val_mae < best - 1e-6:
                best, bad = val_mae, 0
                best_state = {k: v.detach().clone() for k, v in self.net_.state_dict().items()}
            else:
                bad += 1
                if bad >= self.patience:
                    break
        if best_state is not None:
            self.net_.load_state_dict(best_state)
        self.best_epoch_ = int(np.argmin([c["val_mae_macro"] for c in self.curve_]) + 1)
        self.n_params_ = int(sum(p.numel() for p in self.net_.parameters()))
        self.fit_seconds_ = round(time.time() - t0, 2)
        self.short_history_frac_ = float((M.sum(1) < self.window).mean())
        self.device_ = "cpu"
        return self

    def _raw_predict(self, Xt, Mt, idx):
        torch = _require_torch()
        self.net_.eval()
        out = []
        with torch.no_grad():
            for b in range(0, len(idx), 2048):
                ib = idx[b:b + 2048]
                out.append(self.net_(Xt[ib], Mt[ib]).numpy())
        return np.concatenate(out) * self.y_sd_ + self.y_mu_ if out else np.array([])

    def _val_mae(self, Xt, Mt, y, cell, va_pos) -> float:
        p = self._raw_predict(Xt, Mt, va_pos)
        e = pd.DataFrame({"c": cell[va_pos], "e": np.abs(p - y[va_pos])})
        return float(e.groupby("c").e.mean().mean())

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        torch = _require_torch()
        df = df.reset_index(drop=True)
        X, M = self._prep(df)
        return self._raw_predict(torch.from_numpy(X), torch.from_numpy(M), np.arange(len(df)))

    def info(self) -> dict[str, Any]:
        return {"n_params": self.n_params_, "best_epoch": self.best_epoch_, "epochs_run": len(self.curve_),
                "fit_seconds": self.fit_seconds_, "device": self.device_, "short_history_frac": self.short_history_frac_,
                "curve": self.curve_}
