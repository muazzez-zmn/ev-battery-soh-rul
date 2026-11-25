"""Hücre bazlı ayrım, deney senaryoları ve veri erişim kuralları (#9).

Temel kurallar (ayrıntı: ``docs/experiment_protocol.md``):

1. Bir fiziksel hücrenin bütün döngüleri/pencereleri **tek bir** bölümde (train / validation / test)
   bulunur. Rastgele satır ayrımı ana sonuçlarda kullanılmaz.
2. Veri seti içi: hücre sayısı ``LOCO_MAX_CELLS`` veya daha azsa leave-one-cell-out, fazlaysa
   hücre gruplu K-fold. Her dış katlamada model seçimi için eğitim hücrelerinden ayrı bir
   doğrulama kümesi ayrılır.
3. Veri setleri arası: test kümesi hedef veri setinin **tüm** hücreleridir; eğitim ve doğrulama
   yalnız kaynak veri setlerindendir. Hedef veri model seçimine, ön işleme fit'ine veya erken
   durdurmaya hiçbir biçimde girmez.
4. Split dosyaları ``splits/<sürüm>/`` altında sürümlenir ve deterministik olarak yeniden
   üretilebilir; ``python -m src.splits check`` farkı yakalar.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import yaml

SPLIT_VERSION = "v1"
LOCO_MAX_CELLS = 12
REPO_ROOT = Path(__file__).resolve().parents[1]
SPLITS_DIR = REPO_ROOT / "splits" / SPLIT_VERSION
SCENARIOS_FILE = REPO_ROOT / "configs" / "scenarios.yaml"
GROUPS_FILE = REPO_ROOT / "configs" / "cell_groups.yaml"

FAMILIES = ("in_domain", "cross_domain_zero_shot", "cross_domain_mit_source", "author_reference")
# author_reference: makaledeki sabit ayrımın yeniden üretimi (ör. Severson eğitim / birincil test / ikincil test).
# Karşılaştırma içindir; her hücrenin bir kez test edilmesi kuralı uygulanmaz, kesişim ve test kilidi uygulanır.


class ProtocolError(RuntimeError):
    """Deney protokolü ihlal edildiğinde yükseltilir."""


def cell_key(dataset_id: str, cell_id: str) -> str:
    """Veri setleri arasında tekil hücre anahtarı: ``<dataset_id>/<cell_id>``."""
    return f"{dataset_id}/{cell_id}"


def add_cell_key(df: pd.DataFrame) -> pd.DataFrame:
    return df.assign(cell_key=df["dataset_id"].astype(str) + "/" + df["cell_id"].astype(str))


# --------------------------------------------------------------------------- veri yapıları


@dataclass
class Fold:
    fold: int
    train: list[str]
    validation: list[str]
    test: list[str]


@dataclass
class SplitManifest:
    name: str
    family: str
    sources: list[str]
    target: str
    strategy: str
    seed: int
    folds: list[Fold]
    version: str = SPLIT_VERSION
    access_rules: dict[str, str] = field(default_factory=dict)

    def content_hash(self) -> str:
        payload = json.dumps([asdict(f) for f in self.folds], sort_keys=True).encode()
        return hashlib.sha256(payload).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["split_id"] = self.content_hash()
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "SplitManifest":
        d = {k: v for k, v in d.items() if k != "split_id"}
        d["folds"] = [Fold(**f) for f in d["folds"]]
        return cls(**d)

    def validate(self) -> None:
        """Kesişim ve kaynak/hedef kurallarını denetler; ihlalde ``ProtocolError``."""
        if self.family not in FAMILIES:
            raise ProtocolError(f"{self.name}: bilinmeyen aile {self.family}")
        for f in self.folds:
            tr, va, te = set(f.train), set(f.validation), set(f.test)
            for a, b, label in ((tr, va, "train∩validation"), (tr, te, "train∩test"), (va, te, "validation∩test")):
                if a & b:
                    raise ProtocolError(f"{self.name} fold {f.fold}: {label} boş değil: {sorted(a & b)[:5]}")
            if not tr or not te:
                raise ProtocolError(f"{self.name} fold {f.fold}: train veya test boş")
            ds = lambda keys: {k.split("/", 1)[0] for k in keys}  # noqa: E731
            if ds(te) != {self.target}:
                raise ProtocolError(f"{self.name} fold {f.fold}: test yalnız hedef veri setinden olmalı")
            if not ds(tr | va) <= set(self.sources):
                raise ProtocolError(f"{self.name} fold {f.fold}: train/validation kaynak dışı hücre içeriyor")
        if self.family == "in_domain":
            tests = [k for f in self.folds for k in f.test]
            if len(tests) != len(set(tests)):
                raise ProtocolError(f"{self.name}: bir hücre birden fazla test katlamasında")
            all_cells = set(self.folds[0].train) | set(self.folds[0].validation) | set(self.folds[0].test)
            if set(tests) != all_cells:
                raise ProtocolError(f"{self.name}: her hücre tam bir kez test edilmeli")
        elif self.family != "author_reference":
            if self.target in self.sources:
                raise ProtocolError(f"{self.name}: hedef veri seti kaynaklar arasında olamaz")


# --------------------------------------------------------------------------- ayrım üreticileri


def _validation_from(train_pool: list[str], fraction: float, rng: np.random.Generator, stratify_by_dataset: bool) -> list[str]:
    """Eğitim havuzundan doğrulama hücreleri seçer (her kaynak veri setinden en az 1, mümkünse)."""
    if fraction <= 0 or len(train_pool) < 2:
        return []
    groups: dict[str, list[str]] = {}
    for k in train_pool:
        groups.setdefault(k.split("/", 1)[0] if stratify_by_dataset else "_", []).append(k)
    val: list[str] = []
    for ds in sorted(groups):
        cells = sorted(groups[ds])
        if len(cells) < 2:
            continue
        n = min(len(cells) - 1, max(1, int(round(len(cells) * fraction))))
        val += sorted(rng.choice(cells, size=n, replace=False).tolist())
    return sorted(val)


def stratified_group_folds(keys: list[str], strata: dict[str, str], n_splits: int, rng: np.random.Generator) -> list[list[str]]:
    """Hücreleri katlamalara, her protokol grubu katlamalara dengeli dağılacak biçimde atar.

    Gruplar büyükten küçüğe işlenir; her grubun hücreleri karıştırılıp o an en az hücresi olan
    katlamalardan başlayarak sırayla dağıtılır. Grubu bilinmeyen hücreler tek bir "_diğer" grubu sayılır.
    """
    groups: dict[str, list[str]] = {}
    for k in keys:
        groups.setdefault(strata.get(k, "_diğer"), []).append(k)
    folds: list[list[str]] = [[] for _ in range(n_splits)]
    for g in sorted(groups, key=lambda g: (-len(groups[g]), g)):
        for k in rng.permutation(sorted(groups[g])):
            target = min(range(n_splits), key=lambda i: (len(folds[i]), i))
            folds[target].append(str(k))
    return [sorted(f) for f in folds]


def in_domain_split(dataset: str, cells: Iterable[str], seed: int, n_splits: int = 5, val_fraction: float = 0.2,
                    groups: dict[str, list[str]] | None = None) -> SplitManifest:
    keys = sorted(cell_key(dataset, c) for c in cells)
    if len(keys) < 3:
        raise ProtocolError(f"{dataset}: veri seti içi değerlendirme için en az 3 hücre gerekir")
    rng = np.random.default_rng(seed)
    strata = {cell_key(dataset, c): g for g, cs in (groups or {}).items() for c in cs}
    if len(keys) <= LOCO_MAX_CELLS:
        strategy, test_sets = "leave_one_cell_out", [[k] for k in keys]
    else:
        strategy = f"stratified_group_kfold_{n_splits}" if strata else f"group_kfold_{n_splits}"
        test_sets = stratified_group_folds(keys, strata, n_splits, rng)
    folds = []
    for i, test in enumerate(test_sets):
        pool = [k for k in keys if k not in test]
        val = _validation_from(pool, val_fraction, np.random.default_rng([seed, i]), stratify_by_dataset=False)
        folds.append(Fold(i, sorted(set(pool) - set(val)), val, sorted(test)))
    return SplitManifest(
        name=f"in_domain__{dataset}", family="in_domain", sources=[dataset], target=dataset,
        strategy=strategy, seed=seed, folds=folds, access_rules=ACCESS_RULES["in_domain"],
    )


def cross_domain_split(sources: dict[str, Iterable[str]], target: str, target_cells: Iterable[str],
                       seed: int, val_fraction: float = 0.2, family: str = "cross_domain_zero_shot") -> SplitManifest:
    pool = sorted(cell_key(ds, c) for ds, cells in sources.items() for c in cells)
    test = sorted(cell_key(target, c) for c in target_cells)
    val = _validation_from(pool, val_fraction, np.random.default_rng(seed), stratify_by_dataset=True)
    name = f"{family}__{'+'.join(sorted(sources))}__to__{target}"
    return SplitManifest(
        name=name, family=family, sources=sorted(sources), target=target, strategy="source_holdout_validation",
        seed=seed, folds=[Fold(0, sorted(set(pool) - set(val)), val, test)], access_rules=ACCESS_RULES[family],
    )


ACCESS_RULES: dict[str, dict[str, str]] = {
    "in_domain": {
        "train": "Model ve ön işleme (imputer, ölçekleyici, öznitelik seçimi) yalnız bu hücrelere fit edilir.",
        "validation": "Hiperparametre ve erken durdurma seçimi yalnız bu hücrelerle yapılır.",
        "test": "Yalnız seçim dondurulduktan sonra bir kez değerlendirme için açılır; seçimde kullanılmaz.",
    },
    "cross_domain_zero_shot": {
        "train": "Yalnız kaynak veri setlerinin hücreleri.",
        "validation": "Kaynak veri setlerinden ayrılmış hücreler; hedef veri setinden hiçbir bilgi yok.",
        "test": "Hedef veri setinin tüm hücreleri. Hedefin girdileri de ölçekleyici/imputer fit'ine girmez "
                "(transdüktif uyarlama yok). Yalnız dondurulmuş model ile değerlendirilir.",
    },
    "cross_domain_mit_source": {
        "train": "MIT (Severson) kaynak olarak kullanılır; sonuçlar ana dış test ailesinden ayrı raporlanır.",
        "validation": "Kaynak veri setlerinden ayrılmış hücreler.",
        "test": "Hedef veri setinin tüm hücreleri; dondurulmuş model ile değerlendirilir.",
    },
}


# --------------------------------------------------------------------------- senaryolar


def load_scenarios(path: str | Path = SCENARIOS_FILE) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_groups(path: str | Path = GROUPS_FILE) -> dict[str, dict[str, list[str]]]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def build_manifests(cells_by_dataset: dict[str, list[str]], scenarios: dict[str, Any],
                    groups: dict[str, dict[str, list[str]]] | None = None) -> tuple[list[SplitManifest], list[dict]]:
    """Hücre kimlikleri bilinen veri setleri için tüm split'leri üretir.

    Döndürür: (manifestler, bekleyen senaryolar). Hücre kimlikleri henüz bilinmeyen bir veri
    setini içeren senaryolar üretilmez, "pending" olarak listelenir (ör. Severson, #7'den önce).
    """
    seed = int(scenarios["seed"])
    known = {ds for ds, c in cells_by_dataset.items() if c}
    out, pending = [], []
    for ds in scenarios["in_domain"]:
        if ds in known:
            out.append(in_domain_split(ds, cells_by_dataset[ds], seed, scenarios["n_splits"], scenarios["val_fraction"],
                                       (groups or {}).get(ds)))
        else:
            pending.append({"name": f"in_domain__{ds}", "missing": [ds]})
    for sc in scenarios["cross_domain"]:
        needed = set(sc["sources"]) | {sc["target"]}
        family = "cross_domain_mit_source" if "severson" in sc["sources"] else "cross_domain_zero_shot"
        if needed <= known:
            out.append(cross_domain_split({s: cells_by_dataset[s] for s in sc["sources"]}, sc["target"],
                                          cells_by_dataset[sc["target"]], seed, scenarios["val_fraction"], family))
        else:
            name = f"{family}__{'+'.join(sorted(sc['sources']))}__to__{sc['target']}"
            pending.append({"name": name, "missing": sorted(needed - known)})
    for m in out:
        m.validate()
    return out, pending


def cells_from_manifest(manifest_csv: str | Path | None = None) -> dict[str, list[str]]:
    """data_manifest.csv'deki hücre kimlikleri (Severson'unkiler dosya içinden okunacağı için boş)."""
    from src.data.acquire import DEFAULT_MANIFEST, read_manifest

    out: dict[str, set[str]] = {"nasa": set(), "calce": set(), "severson": set()}
    for e in read_manifest(manifest_csv or DEFAULT_MANIFEST):
        out[e.dataset].update(c for c in e.cells.split(";") if c)
    return {k: sorted(v) for k, v in out.items()}


def write_manifests(manifests: list[SplitManifest], pending: list[dict], out_dir: str | Path = SPLITS_DIR) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in manifests:
        d = m.to_dict()
        (out / f"{m.name}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        rows.append(dict(name=m.name, family=m.family, sources="+".join(m.sources), target=m.target,
                         strategy=m.strategy, n_folds=len(m.folds), split_id=d["split_id"], status="ready"))
    for p in pending:
        rows.append(dict(name=p["name"], family=p["name"].split("__")[0], sources="", target="", strategy="",
                         n_folds=0, split_id="", status="pending: " + ",".join(p["missing"])))
    pd.DataFrame(rows).to_csv(out / "index.csv", index=False)


def load_manifest(name: str, splits_dir: str | Path = SPLITS_DIR) -> SplitManifest:
    m = SplitManifest.from_dict(json.loads((Path(splits_dir) / f"{name}.json").read_text(encoding="utf-8")))
    m.validate()
    return m


# --------------------------------------------------------------------------- erişim koruyucusu


class DataAccessGuard:
    """Bir katlamanın verisine rol bazlı erişim sağlar ve test erişimini kısıtlar.

    - ``train()`` / ``validation()``: seçim aşamasında serbest.
    - ``freeze(selection)``: model ve hiperparametre seçimini dondurur (bir kez).
    - ``test()``: yalnız ``freeze`` sonrasında açılır. Böylece test etiketi model seçiminde
      kullanılamaz. Erişim günlüğü ``log`` içinde tutulur ve run_info'ya yazılabilir.
    """

    def __init__(self, manifest: SplitManifest, fold: int = 0):
        manifest.validate()
        self.manifest = manifest
        self.fold = next(f for f in manifest.folds if f.fold == fold)
        self.selection: dict[str, Any] | None = None
        self.log: list[str] = []

    def _rows(self, df: pd.DataFrame, keys: list[str], role: str) -> pd.DataFrame:
        if "cell_key" not in df.columns:
            df = add_cell_key(df)
        self.log.append(role)
        return df[df["cell_key"].isin(keys)].reset_index(drop=True)

    def train(self, df: pd.DataFrame) -> pd.DataFrame:
        return self._rows(df, self.fold.train, "train")

    def validation(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.selection is not None:
            raise ProtocolError("Seçim dondurulduktan sonra doğrulama verisiyle yeniden seçim yapılamaz")
        return self._rows(df, self.fold.validation, "validation")

    def train_final(self, df: pd.DataFrame) -> pd.DataFrame:
        """Seçim sonrası son model için train + validation (yalnız freeze sonrası)."""
        if self.selection is None:
            raise ProtocolError("train_final yalnız freeze() sonrasında kullanılabilir")
        return self._rows(df, self.fold.train + self.fold.validation, "train_final")

    def freeze(self, selection: dict[str, Any]) -> str:
        if self.selection is not None:
            raise ProtocolError("Seçim zaten dondurulmuş; test sonrası yeniden seçim yapılamaz")
        self.selection = dict(selection)
        self.log.append("freeze")
        return hashlib.sha256(json.dumps(self.selection, sort_keys=True, default=str).encode()).hexdigest()[:16]

    def test(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.selection is None:
            raise ProtocolError("Test verisi model/hiperparametre seçimi dondurulmadan açılamaz (freeze çağırın)")
        return self._rows(df, self.fold.test, "test")


# --------------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.splits")
    p.add_argument("command", choices=["make", "check"])
    args = p.parse_args(argv)
    manifests, pending = build_manifests(cells_from_manifest(), load_scenarios(), load_groups())
    if args.command == "make":
        write_manifests(manifests, pending)
        print(f"{len(manifests)} split yazıldı, {len(pending)} senaryo bekliyor → {SPLITS_DIR}")
        return 0
    bad = []
    for m in manifests:
        path = SPLITS_DIR / f"{m.name}.json"
        if not path.is_file() or json.loads(path.read_text(encoding="utf-8")) != json.loads(json.dumps(m.to_dict())):
            bad.append(m.name)
    print("Tüm split dosyaları güncel." if not bad else f"Güncel olmayan split dosyaları: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
