"""CALCE CS2 veri adaptörü (#6).

Kaynak: University of Maryland CALCE batarya veri tabanı, "CS2" hücreleri. Hücre: 1,1 Ah prizmatik,
LiCoO₂ katot (kaynakta belirtilen; NASA kimyası hakkında buradan çıkarım yapılmaz).

Her hücre bir zip arşividir (``data/raw/calce/CS2_35.zip``) ve test birden çok tarihli dosyaya
bölünmüştür (ör. ``CS2_35_1_10_11.xlsx`` = 10 Ocak 2011). Dosyalar Arbin çıktısıdır:

- ``.xlsx`` / ``.xls``: adı ``Channel`` ile başlayan sayfalar ölçüm satırlarını içerir
  (``Test_Time(s)``, ``Date_Time``, ``Cycle_Index``, ``Current(A)``, ``Voltage(V)``,
  ``Charge_Capacity(Ah)``, ``Discharge_Capacity(Ah)``, ``Internal_Resistance(Ohm)`` …).
- ``.txt`` (CS2_8, CS2_21): sekme/virgül ayraçlı tablo. Sütunlar ad eşlemesiyle bulunur; birim
  başlıkta yoksa büyüklükten çıkarılır ve raporlanır.

Dönüşüm kuralları
-----------------
1. **Kronoloji.** Dosyalar adlarındaki tarihe göre sıralanır; dosyanın ilk ``Date_Time`` değeri bu
   sırayla çelişirse raporlanır. ``Cycle_Index`` her dosyada yeniden başladığından ortak şemadaki
   ``cycle_index`` dosyalar boyunca kesintisiz sayılır; kaynak konumu ``source_cycle_id`` içinde
   (``CS2_35_1_10_11:c3``).
2. **Yinelenen kayıtlar.** İçeriği aynı dosyalar ve önceki dosyanın bitişinden önce başlayan
   (zaman olarak çakışan) döngüler dışlanır ve raporlanır.
3. **Kapasite.** Kaynakta kapasite sütunu varsa döngü içindeki artışı (son − ilk) kullanılır; yoksa
   akım–zaman integrali hesaplanır. İkisi birlikte varsa birim kontrolü yapılır (oran ≈ 1000 → mAh).
4. **Tam / kısmi döngü.** Şarjı 4,15 V'a, deşarjı 2,75 V'a ulaşmayan döngüler ``PARTIAL_CYCLE``
   alır. Ana deney sabit akımlı tam döngülerdir (0,5C ve 1C grupları); değişken akımlı, rastgele
   kesmeli ve kısmi SOC hücreleri ayrı analiz olarak işaretlenir.
5. **Uydurma yok.** Sıcaklık veya direnç sütunu yoksa null kalır; saat dilimi bilinmediği için
   ``start_time_utc`` null bırakılır.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import re
import sys
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.adapters.base import BaseAdapter
from src.data.schema import TIMESERIES, CellBundle, QualityFlag, empty_frame

NOMINAL_CAPACITY_AH = 1.1
CHEMISTRY = "LCO"  # kaynak: CALCE CS2 açıklaması (LiCoO₂ katot)
CHARGE_PROTOCOL = "cc_0.5C_to_4.2V_cv_to_0.05A"
CURRENT_TOL_A = 0.05
FULL_CHARGE_V = 4.15  # 4,2 V hedefinin altında küçük pay
FULL_DISCHARGE_V = 2.75  # 2,7 V kesmenin üstünde küçük pay
OUTLIER_FRAC = 0.10
RECOVERY_FRAC = 0.01
EXCLUDE_NAME_KEYWORDS = ("calibration", "logicerror", "brokenchannel", "tricklecharge")
DATA_SUFFIXES = (".xlsx", ".xls", ".txt")


@dataclass(frozen=True)
class GroupInfo:
    main: bool  # ana deney (sabit akımlı tam döngü) mü
    discharge: str
    description: str


# configs/cell_groups.yaml ile aynı grup adları; testler eşleşmeyi doğrular.
GROUPS: dict[str, GroupInfo] = {
    "cc_0p5C": GroupInfo(True, "cc_0.5C_to_2.7V", "0,5C sabit akım, tam döngü"),
    "cc_1C": GroupInfo(True, "cc_1C_to_2.7V", "1C sabit akım, tam döngü"),
    "multi_rate": GroupInfo(False, "multi_level_0.11-2.2A", "çok seviyeli deşarj; akım döngüden döngüye değişir"),
    "random_cutoff": GroupInfo(False, "cc_0.55A_random_cutoff", "0,55 A; kesme gerilimi rastgele değiştirilmiş"),
    "partial_low_soc": GroupInfo(False, "partial_3.77-2.7V_0.55A", "kısmi döngü, düşük SOC bölgesi"),
    "partial_high_soc": GroupInfo(False, "partial_4.2-3.77V_0.55A", "kısmi döngü, yüksek SOC bölgesi"),
}


def load_cell_groups(path: Path | None = None) -> dict[str, str]:
    import yaml

    from src.data.acquire import REPO_ROOT

    cfg = yaml.safe_load(open(path or REPO_ROOT / "configs" / "cell_groups.yaml", encoding="utf-8"))
    return {cell: group for group, cells in cfg["calce"].items() for cell in cells}


class CalceFormatError(ValueError):
    """Dosya beklenen yapıda değil; mesaj dosyayı ve eksik parçayı söyler."""


# --------------------------------------------------------------------------- sütun eşleme

_ALIASES: dict[str, tuple[str, ...]] = {
    "test_time": ("testtime", "testtimes", "testtimesec", "time", "times", "timesec", "totaltime"),
    "date_time": ("datetime", "date", "timestamp"),
    "cycle": ("cycleindex", "cycle", "cyclenumber", "cycleno", "cyclenum"),
    "step": ("stepindex", "step", "stepno"),
    "current": ("current", "currenta", "currentma", "i"),
    "voltage": ("voltage", "voltagev", "voltagemv", "v"),
    "charge_cap": ("chargecapacity", "chargecapacityah", "chargecapacitymah", "chgcapacity"),
    "discharge_cap": ("dischargecapacity", "dischargecapacityah", "dischargecapacitymah", "dchgcapacity"),
    "temperature": ("temperature", "temperaturec", "temperature1", "auxtemperature", "temp"),
    "ir": ("internalresistance", "internalresistanceohm", "ir"),
}
_UNIT_RE = re.compile(r"\(([^)]*)\)")


def _norm(name: str) -> str:
    base = _UNIT_RE.sub("", str(name))
    return re.sub(r"[^a-z0-9]", "", base.lower())


def _unit(name: str) -> str | None:
    m = _UNIT_RE.search(str(name))
    return m.group(1).strip() if m else None


def map_columns(columns) -> dict[str, str]:
    """Kaynak sütun adlarını ortak anahtarlara eşler (büyük/küçük harf, birim ve ayraçtan bağımsız)."""
    out: dict[str, str] = {}
    for key, aliases in _ALIASES.items():
        for c in columns:
            if _norm(c) in aliases and key not in out:
                out[key] = c
    return out


# --------------------------------------------------------------------------- dosya okuma


@dataclass
class SourceFile:
    name: str  # arşiv içindeki ad (klasörsüz)
    data: pd.DataFrame  # ortak anahtarlı, SI birimli satırlar
    sha256: str
    file_date: datetime | None
    first_time: pd.Timestamp | None
    last_time: pd.Timestamp | None
    columns: list[str]
    unit_notes: list[str] = field(default_factory=list)


def file_date(name: str) -> datetime | None:
    """``CS2_35_1_10_11.xlsx`` → 2011-01-10. Ad tarih içermiyorsa None."""
    m = re.search(r"CS2_\d+_(\d{1,2})_(\d{1,2})_(\d{2,4})", name)
    if not m:
        return None
    mo, d, y = (int(x) for x in m.groups())
    y = y + 2000 if y < 100 else y
    try:
        return datetime(y, mo, d)
    except ValueError:
        return None


def _read_table(name: str, raw: bytes) -> pd.DataFrame:
    suffix = Path(name).suffix.lower()
    try:
        # biçim uzantıdan değil içerikten: CALCE arşivinde .xls uzantılı xlsx (zip) dosyalar var (CS2_5_5_15_12.xls)
        kind = "xlsx" if raw[:2] == b"PK" else "xls" if raw[:4] == b"\xd0\xcf\x11\xe0" else None
        if kind is None and suffix in (".xlsx", ".xls") and raw.lstrip()[:1] != b"<" and b"\t" not in raw[:2000]:
            kind = suffix.lstrip(".")
        if kind:
            sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None, engine="openpyxl" if kind == "xlsx" else "xlrd")
            data = [df for s, df in sheets.items() if str(s).lower().startswith("channel")]
            if not data:
                raise CalceFormatError(f"{name}: 'Channel' ile başlayan ölçüm sayfası yok; sayfalar {list(sheets)}")
            return pd.concat(data, ignore_index=True)
        text = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
        lines = text.split("\n")
        head = next((i for i, ln in enumerate(lines[:50]) if re.search(r"volt", ln, re.I)), None)
        if head is None:
            sample = [ln.strip()[:120] for ln in lines[:40] if ln.strip()][:3]
            raise CalceFormatError(f"{name}: başlık satırı (Voltage sütunu) bulunamadı; ilk satırlar: {sample}")
        sep = "\t" if "\t" in lines[head] else ("," if "," in lines[head] else r"\s+")
        return pd.read_csv(io.StringIO("\n".join(lines[head:])), sep=sep, engine="python")
    except CalceFormatError:
        raise
    except Exception as e:
        raise CalceFormatError(f"{name}: okunamadı ({type(e).__name__}: {e})") from None


def _to_si(df: pd.DataFrame, colmap: dict[str, str], name: str) -> tuple[pd.DataFrame, list[str]]:
    notes: list[str] = []
    out = pd.DataFrame(index=df.index)
    for key in ("test_time", "current", "voltage", "charge_cap", "discharge_cap", "temperature", "ir", "cycle", "step"):
        if key in colmap:
            out[key] = pd.to_numeric(df[colmap[key]], errors="coerce")
    if "date_time" in colmap:
        out["date_time"] = pd.to_datetime(df[colmap["date_time"]], errors="coerce")
    for key, (small, big, threshold) in {"current": ("mA", "A", 20), "voltage": ("mV", "V", 10), "charge_cap": ("mAh", "Ah", 50),
                                          "discharge_cap": ("mAh", "Ah", 50)}.items():
        if key not in out:
            continue
        unit = _unit(colmap[key])
        if unit is not None and unit.lower() == small.lower():
            out[key] = out[key] / 1000
            notes.append(f"{colmap[key]}: başlıktaki birim {small} → {big}")
        elif unit is None and out[key].abs().median() > threshold:
            out[key] = out[key] / 1000
            notes.append(f"{colmap[key]}: birim başlıkta yok, büyüklükten {small} kabul edilip {big}'e çevrildi")
    if "ir" in out and _unit(colmap["ir"]) and _unit(colmap["ir"]).lower() == "mohm":
        out["ir"] = out["ir"] / 1000
    return out, notes


def read_source_file(name: str, raw: bytes) -> SourceFile:
    df = _read_table(name, raw)
    colmap = map_columns(df.columns)
    missing = [k for k in ("current", "voltage") if k not in colmap]
    if "test_time" not in colmap and "date_time" not in colmap:
        missing.append("test_time/date_time")
    if missing:
        raise CalceFormatError(f"{name}: zorunlu sütunlar bulunamadı {missing}; dosyadaki sütunlar {list(map(str, df.columns))[:20]}")
    data, notes = _to_si(df, colmap, name)
    if "test_time" not in data:  # yalnız mutlak zaman varsa dosya içi göreli zaman ondan türetilir
        data["test_time"] = (data["date_time"] - data["date_time"].iloc[0]).dt.total_seconds()
        notes.append("Test_Time yok; dosya içi süre Date_Time'dan hesaplandı")
    dt = data["date_time"].dropna() if "date_time" in data else pd.Series(dtype="datetime64[ns]")
    return SourceFile(
        name=name, data=data.reset_index(drop=True), sha256=hashlib.sha256(raw).hexdigest(), file_date=file_date(name),
        first_time=dt.iloc[0] if len(dt) else None, last_time=dt.iloc[-1] if len(dt) else None,
        columns=list(map(str, df.columns)), unit_notes=notes,
    )


# --------------------------------------------------------------------------- döngü bölme


def segment_cycles(current: np.ndarray) -> np.ndarray:
    """Döngü sütunu yoksa: her yeni şarj başlangıcı (deşarj/dinlenmeden sonra) yeni döngüdür."""
    state = np.where(current > CURRENT_TOL_A, 1, np.where(current < -CURRENT_TOL_A, -1, 0))
    cyc = np.zeros(len(current), dtype=int)
    k, seen_dis, prev = 1, False, 0
    for j, s in enumerate(state):
        if s == 1 and prev != 1 and seen_dis:
            k += 1
            seen_dis = False
        if s == -1:
            seen_dis = True
        if s != 0:
            prev = s
        cyc[j] = k
    return cyc


def _runs(values: np.ndarray) -> np.ndarray:
    """Ardışık aynı değerlerin koşu numarası (dosya içinde döngü numarası sıfırlansa da ayrı tutulur)."""
    v = pd.Series(values).ffill().bfill().to_numpy()
    return np.concatenate([[0], np.cumsum(v[1:] != v[:-1])]) if len(v) else np.array([], dtype=int)


def _integral(t: np.ndarray, i: np.ndarray, mask: np.ndarray) -> float:
    """Yalnız iki ucu da ``mask`` içinde olan aralıkları integre eder (Ah).

    Seyrek kaydedilmiş dinlenme adımına geçişteki aralık akıma dahil edilmez; aksi halde son akım
    değeri dinlenme süresi boyunca sürmüş gibi sayılırdı.
    """
    if len(t) < 2:
        return 0.0
    both = mask[1:] & mask[:-1]
    return float(np.sum(np.diff(t)[both] * (i[1:] + i[:-1])[both] / 2) / 3600.0)


# --------------------------------------------------------------------------- kalite raporu


@dataclass
class CalceQC:
    cell_id: str
    group: str
    main_experiment: bool
    archive_sha256: str = ""
    files_used: list[dict] = field(default_factory=list)
    files_excluded: list[dict] = field(default_factory=list)
    chronology_conflicts: list[str] = field(default_factory=list)
    overlapping_cycles_dropped: list[str] = field(default_factory=list)
    cycle_resets_within_file: list[str] = field(default_factory=list)
    cycles_without_discharge: list[str] = field(default_factory=list)
    capacity_source: dict[str, int] = field(default_factory=dict)  # column | integral
    unit_notes: list[str] = field(default_factory=list)
    capacity_integral_mismatch: list[int] = field(default_factory=list)
    invalid_capacity: list[int] = field(default_factory=list)
    capacity_outliers: list[int] = field(default_factory=list)
    recoveries: list[dict] = field(default_factory=list)
    partial_cycles: int = 0
    full_cycles: int = 0
    has_temperature: bool = False
    has_resistance: bool = False
    samples_dropped: int = 0
    cycles: int = 0
    cell_excluded: str = ""  # hücrenin hiç kullanılabilir dosyası yoksa gerekçe

    def summary_row(self, cycles: pd.DataFrame) -> dict:
        cap = cycles["discharge_capacity_Ah"].dropna()
        cur = cycles["discharge_current_A"].dropna()
        return {
            "cell_id": self.cell_id, "group": self.group, "main_experiment": self.main_experiment,
            "files_used": len(self.files_used), "files_excluded": len(self.files_excluded), "cycles": self.cycles,
            "full_cycles": self.full_cycles, "partial_cycles": self.partial_cycles,
            "median_discharge_current_A": round(float(cur.median()), 3) if len(cur) else None,
            "capacity_first_Ah": round(float(cap.iloc[0]), 4) if len(cap) else None,
            "capacity_last_Ah": round(float(cap.iloc[-1]), 4) if len(cap) else None,
            "overlap_dropped": len(self.overlapping_cycles_dropped), "resets_within_file": len(self.cycle_resets_within_file),
            "chronology_conflicts": len(self.chronology_conflicts), "no_discharge": len(self.cycles_without_discharge),
            "capacity_from_column": self.capacity_source.get("column", 0), "capacity_from_integral": self.capacity_source.get("integral", 0),
            "capacity_integral_mismatch": len(self.capacity_integral_mismatch), "invalid_capacity": len(self.invalid_capacity),
            "capacity_outliers": len(self.capacity_outliers), "recoveries": len(self.recoveries),
            "temperature": self.has_temperature, "resistance": self.has_resistance, "samples_dropped": self.samples_dropped,
        }


# --------------------------------------------------------------------------- adaptör


class CalceAdapter(BaseAdapter):
    """CALCE CS2 arşivlerini (zip veya açılmış klasör) ortak şemaya çevirir."""

    dataset_id = "calce"

    def __init__(self, data_root: str | Path | None = None, cells: list[str] | None = None, main_only: bool = False,
                 verify_checksums: bool = True, manifest: str | Path | None = None, groups_path: str | Path | None = None):
        from src.data.acquire import DEFAULT_DATA_ROOT, DEFAULT_MANIFEST, read_manifest

        super().__init__(data_root if data_root is not None else DEFAULT_DATA_ROOT)
        self.groups = load_cell_groups(Path(groups_path) if groups_path else None)
        all_cells = sorted(self.groups, key=lambda c: int(c.split("_")[1]))
        unknown = [c for c in (cells or []) if c not in self.groups]
        if unknown:
            raise ValueError(f"{unknown} CS2 hücre listesinde yok; bilinen hücreler {all_cells}")
        chosen = list(cells) if cells else all_cells
        self.cells = [c for c in chosen if GROUPS[self.groups[c]].main] if main_only else chosen
        self.verify_checksums = verify_checksums
        self._manifest = {e.file_id: e for e in read_manifest(manifest or DEFAULT_MANIFEST) if e.dataset == "calce"}
        self.qc: dict[str, CalceQC] = {}

    # ---------------------------------------------------------------- kaynak dosyalar

    def _members(self, cell: str, qc: CalceQC) -> list[tuple[str, bytes]]:
        zpath = self.data_root / "calce" / f"{cell}.zip"
        folder = self.data_root / "calce" / cell
        items: list[tuple[str, bytes]] = []
        if zpath.is_file():
            raw = zpath.read_bytes()
            qc.archive_sha256 = hashlib.sha256(raw).hexdigest()
            entry = self._manifest.get(f"calce_{cell}")
            if self.verify_checksums and entry is not None and entry.sha256 and entry.sha256 != qc.archive_sha256:
                raise CalceFormatError(f"{zpath.name}: SHA-256 manifestle uyuşmuyor (beklenen {entry.sha256[:12]}…, bulunan {qc.archive_sha256[:12]}…)")
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                    for info in zf.infolist():
                        if not info.is_dir():
                            items.append((Path(info.filename).name, zf.read(info)))
            except zipfile.BadZipFile:
                raise CalceFormatError(f"{zpath.name}: geçerli bir zip arşivi değil") from None
        elif folder.is_dir():
            items = [(p.name, p.read_bytes()) for p in sorted(folder.rglob("*")) if p.is_file()]
        else:
            raise FileNotFoundError(f"CALCE arşivi bulunamadı: {zpath} (önce `python -m src.data.acquire download --dataset calce`)")
        return items

    def _select_files(self, cell: str, qc: CalceQC) -> list[SourceFile]:
        files: list[SourceFile] = []
        seen_hash: dict[str, str] = {}
        for name, raw in self._members(cell, qc):
            low = name.lower()
            if Path(low).suffix not in DATA_SUFFIXES:
                qc.files_excluded.append({"file": name, "reason": "veri dosyası değil"})
                continue
            kw = next((k for k in EXCLUDE_NAME_KEYWORDS if k in low), None)
            if kw:
                qc.files_excluded.append({"file": name, "reason": f"yaşlandırma dışı ({kw})"})
                continue
            h = hashlib.sha256(raw).hexdigest()
            if h in seen_hash:
                qc.files_excluded.append({"file": name, "reason": f"{seen_hash[h]} ile birebir aynı içerik"})
                continue
            seen_hash[h] = name
            try:
                files.append(read_source_file(name, raw))
            except CalceFormatError as e:  # tek bir bozuk/tanınmayan dosya hücrenin geri kalanını durdurmaz
                qc.files_excluded.append({"file": name, "reason": f"okunamadı: {e}"})
        # İçerik özdeşliği (biçim farklı, veri aynı)
        uniq, data_hash = [], {}
        for f in files:
            dh = hashlib.sha256(pd.util.hash_pandas_object(f.data, index=False).values.tobytes()).hexdigest()
            if dh in data_hash:
                qc.files_excluded.append({"file": f.name, "reason": f"{data_hash[dh]} ile aynı ölçümler"})
                continue
            data_hash[dh] = f.name
            uniq.append(f)
        far = datetime(9999, 1, 1)
        uniq.sort(key=lambda f: (f.file_date or far, f.first_time if f.first_time is not None else pd.Timestamp.max, f.name))
        for a, b in zip(uniq, uniq[1:]):
            if a.first_time is not None and b.first_time is not None and b.first_time < a.first_time:
                qc.chronology_conflicts.append(f"{b.name} adı {a.name}'den sonra ama ilk ölçümü daha önce")
        return uniq

    # ---------------------------------------------------------------- tek hücre

    def convert_cell(self, cell: str, include_timeseries: bool):
        group = self.groups[cell]
        info = GROUPS[group]
        qc = CalceQC(cell_id=cell, group=group, main_experiment=info.main)
        files = self._select_files(cell, qc)
        if not files:
            raise CalceFormatError(f"{cell}: kullanılabilir veri dosyası yok (dışlananlar: {qc.files_excluded})")

        rows, res_rows, ts_parts = [], [], []
        k = 0
        last_end: pd.Timestamp | None = None
        t_origin = next((f.first_time for f in files if f.first_time is not None), None)
        for f in files:
            d = f.data
            ok = np.isfinite(d[["test_time", "current", "voltage"]]).all(axis=1) & d["voltage"].between(0, 5)
            qc.samples_dropped += int((~ok).sum())
            d = d[ok].reset_index(drop=True)
            qc.unit_notes += [f"{f.name}: {n}" for n in f.unit_notes]
            if "temperature" in d and d["temperature"].notna().any():
                qc.has_temperature = True
            if "cycle" in d and d["cycle"].notna().any():
                runs = _runs(d["cycle"].to_numpy())
                cyc_vals = d["cycle"].ffill().bfill().to_numpy()
                starts = pd.Series(cyc_vals).groupby(runs).first().to_numpy()
                if (np.diff(starts) < 0).any():
                    qc.cycle_resets_within_file.append(f.name)
                # Bazı dosyalarda (ör. çok seviyeli deşarj) tek Cycle_Index birden çok şarj–deşarj çifti içerir;
                # böyle bir koşu akım segmentlerine bölünür. Tek deşarj segmentli koşular olduğu gibi kalır.
                seg = segment_cycles(d["current"].to_numpy())
                has_dis = pd.Series(d["current"].to_numpy() < -CURRENT_TOL_A)
                n_dis = has_dis.groupby([runs, seg]).any().groupby(level=0).sum()
                split = np.isin(runs, n_dis.index[n_dis > 1])
                sub = np.where(split, seg, -1)
                keys = pd.MultiIndex.from_arrays([runs, sub])
                labels, uniq = pd.factorize(keys)
                rank = pd.Series(uniq.get_level_values(1)).groupby(uniq.get_level_values(0)).rank(method="dense").astype(int).to_numpy()
                if split.any():
                    qc.unit_notes.append(f"{f.name}: {int((n_dis > 1).sum())} Cycle_Index koşusu birden çok deşarj içeriyordu; akım segmentlerine bölündü")
                src_label = lambda r: (f"c{int(starts[uniq[r][0]])}" + (f"s{rank[r]}" if uniq[r][1] >= 0 else ""))  # noqa: E731
            else:
                labels = segment_cycles(d["current"].to_numpy()) - 1
                src_label = lambda r: f"seg{int(r) + 1}"  # noqa: E731
            used_cycles = 0
            for r, g in d.groupby(labels, sort=True):
                t, i, v = g["test_time"].to_numpy(), g["current"].to_numpy(), g["voltage"].to_numpy()
                dis = i < -CURRENT_TOL_A
                chg = i > CURRENT_TOL_A
                sid = f"{Path(f.name).stem}:{src_label(r)}"
                if not dis.any():
                    qc.cycles_without_discharge.append(sid)
                    continue
                start_dt = g["date_time"].iloc[0] if "date_time" in g and pd.notna(g["date_time"].iloc[0]) else None
                if start_dt is not None and last_end is not None and start_dt <= last_end:
                    qc.overlapping_cycles_dropped.append(sid)
                    continue
                k += 1
                used_cycles += 1
                flag = QualityFlag.OK
                dis_int = -_integral(t, i, dis)
                chg_int = _integral(t, i, chg)
                cap = None
                if "discharge_cap" in g and g["discharge_cap"].notna().sum() >= 2:
                    cap = float(g["discharge_cap"].max() - g["discharge_cap"].min())
                    qc.capacity_source["column"] = qc.capacity_source.get("column", 0) + 1
                    if dis_int > 0.05 and cap > 0:
                        ratio = cap / dis_int
                        if 900 < ratio < 1100:
                            cap /= 1000
                            qc.unit_notes.append(f"{sid}: kapasite/integral ≈ 1000 → mAh kabul edildi")
                        elif not 0.9 < ratio < 1.1:
                            qc.capacity_integral_mismatch.append(k)
                            flag |= QualityFlag.CAPACITY_OUTLIER
                else:
                    cap = dis_int
                    qc.capacity_source["integral"] = qc.capacity_source.get("integral", 0) + 1
                chg_cap = float(g["charge_cap"].max() - g["charge_cap"].min()) if "charge_cap" in g and g["charge_cap"].notna().sum() >= 2 else chg_int
                if chg_cap is not None and chg_cap > 500:
                    chg_cap = None
                if not (np.isfinite(cap) and 0 < cap <= 500):
                    qc.invalid_capacity.append(k)
                    cap = np.nan
                    flag |= QualityFlag.MISSING_MEASUREMENT
                full = (chg.any() and v[chg].max() >= FULL_CHARGE_V) and v[dis].min() <= FULL_DISCHARGE_V
                if not full:
                    flag |= QualityFlag.PARTIAL_CYCLE
                    qc.partial_cycles += 1
                else:
                    qc.full_cycles += 1
                gaps = np.diff(t)
                step_time = lambda m: float(gaps[m[1:] & m[:-1]].sum())  # noqa: E731  yalnız adım içi aralıklar
                temps = g["temperature"] if "temperature" in g else pd.Series(dtype=float)
                temps = temps[temps.between(-40, 100)]
                rows.append({
                    "dataset_id": "calce", "cell_id": cell, "cycle_index": k, "source_cycle_id": sid,
                    "cycle_type": "cycle" if chg.any() else "discharge",
                    "test_time_s": (start_dt - t_origin).total_seconds() if start_dt is not None and t_origin is not None else np.nan,
                    "charge_capacity_Ah": chg_cap if chg.any() else np.nan,
                    "discharge_capacity_Ah": cap,
                    "charge_time_s": step_time(chg) if chg.any() else np.nan,
                    "discharge_time_s": step_time(dis),
                    "discharge_current_A": float(np.median(i[dis])),
                    "temperature_mean_C": float(temps.mean()) if len(temps) else np.nan,
                    "temperature_max_C": float(temps.max()) if len(temps) else np.nan,
                    "ambient_temperature_C": np.nan,
                    "quality_flag": int(flag),
                })
                if "ir" in g:
                    ir = g["ir"][(g["ir"] > 0) & (g["ir"] < 10)]
                    if len(ir):
                        qc.has_resistance = True
                        res_rows.append({"dataset_id": "calce", "cell_id": cell, "cycle_index": k, "measurement_id": 0, "method": "dc_pulse",
                                         "value_Ohm": float(ir.median()), "frequency_Hz": np.nan, "soc_pct": np.nan, "pulse_width_s": np.nan,
                                         "measured_at_utc": pd.NaT})
                if include_timeseries:
                    ts_parts.append(self._timeseries(cell, k, g))
            if used_cycles and f.last_time is not None:
                last_end = f.last_time if last_end is None else max(last_end, f.last_time)
            qc.files_used.append({"file": f.name, "date": f.file_date.date().isoformat() if f.file_date else None,
                                  "rows": len(d), "cycles": used_cycles, "columns": ", ".join(f.columns[:12])})
        if not rows:
            raise CalceFormatError(f"{cell}: deşarj içeren döngü bulunamadı")
        cycles = pd.DataFrame(rows)
        self._capacity_checks(cycles, qc)
        cycles["start_time_utc"] = pd.Series(pd.NaT, index=cycles.index, dtype="datetime64[ns, UTC]")
        cycles = self._fix_time_order(cycles)
        qc.cycles = len(cycles)
        res = pd.DataFrame(res_rows, columns=["dataset_id", "cell_id", "cycle_index", "measurement_id", "method", "value_Ohm",
                                              "frequency_Hz", "soc_pct", "pulse_width_s", "measured_at_utc"])
        res["measured_at_utc"] = pd.Series(pd.NaT, index=res.index, dtype="datetime64[ns, UTC]")
        res = res.astype({"cycle_index": "int64", "measurement_id": "int64", "value_Ohm": "float64", "frequency_Hz": "float64",
                          "soc_pct": "float64", "pulse_width_s": "float64"})  # direnç olmayan hücrede boş tablo object kalmasın
        entry = self._manifest.get(f"calce_{cell}")
        cell_row = {
            "dataset_id": "calce", "cell_id": cell, "chemistry": CHEMISTRY, "nominal_capacity_Ah": NOMINAL_CAPACITY_AH,
            "form_factor": "prismatic", "manufacturer_model": None, "batch_id": group,
            "protocol": f"{group}:discharge_{info.discharge};charge_{CHARGE_PROTOCOL}",
            "ambient_temperature_C": np.nan,
            "source_files": f"calce_{cell}" if entry else cell,
            "notes": ("Ana deney: " if info.main else "Ayrı analiz: ") + info.description,
        }
        ts = pd.concat(ts_parts, ignore_index=True) if include_timeseries and ts_parts else (empty_frame(TIMESERIES) if include_timeseries else None)
        return cell_row, cycles, res, ts, qc

    @staticmethod
    def _timeseries(cell: str, k: int, g: pd.DataFrame) -> pd.DataFrame:
        t = g["test_time"].to_numpy(dtype=float)
        if (np.diff(t) < 0).any():
            return empty_frame(TIMESERIES)
        i = g["current"].to_numpy(dtype=float)
        step = np.where(i > CURRENT_TOL_A, "charge", np.where(i < -CURRENT_TOL_A, "discharge", "rest"))
        rel = lambda col: (g[col] - g[col].iloc[0]).clip(lower=0).to_numpy(dtype=float) if col in g and g[col].notna().all() else np.nan  # noqa: E731
        temp = g["temperature"].where(g["temperature"].between(-40, 100)).to_numpy(dtype=float) if "temperature" in g else np.nan
        return pd.DataFrame({
            "dataset_id": "calce", "cell_id": cell, "cycle_index": k, "sample_index": np.arange(len(g), dtype="int64"),
            "elapsed_time_s": t - t[0], "voltage_V": g["voltage"].to_numpy(dtype=float), "current_A": i, "temperature_C": temp,
            "step_type": step, "charge_capacity_Ah": rel("charge_cap"), "discharge_capacity_Ah": rel("discharge_cap"),
        })

    @staticmethod
    def _fix_time_order(cycles: pd.DataFrame) -> pd.DataFrame:
        t = cycles["test_time_s"].to_numpy(dtype=float)
        running = -np.inf
        for j, x in enumerate(t):
            if np.isnan(x):
                continue
            if x < running:
                cycles.loc[j, "test_time_s"] = np.nan
                cycles.loc[j, "quality_flag"] |= int(QualityFlag.TIME_DISCONTINUITY)
            else:
                running = x
        return cycles

    @staticmethod
    def _capacity_checks(cycles: pd.DataFrame, qc: CalceQC) -> None:
        cap = cycles["discharge_capacity_Ah"]
        full = (cycles["quality_flag"] & int(QualityFlag.PARTIAL_CYCLE)) == 0
        ref = cap.where(full)
        med = ref.rolling(7, center=True, min_periods=3).median()
        out = full & ((cap - med).abs() > OUTLIER_FRAC * NOMINAL_CAPACITY_AH)
        for j in np.flatnonzero(out.to_numpy()):
            qc.capacity_outliers.append(int(cycles.loc[j, "cycle_index"]))
            cycles.loc[j, "quality_flag"] |= int(QualityFlag.CAPACITY_OUTLIER)
        prev = None
        for j in range(len(cycles)):
            c = ref.iloc[j]
            if not np.isfinite(c):
                continue
            if prev is not None and c - prev > RECOVERY_FRAC * NOMINAL_CAPACITY_AH:
                qc.recoveries.append({"cycle_index": int(cycles["cycle_index"].iloc[j]), "delta_Ah": round(float(c - prev), 4)})
            prev = c

    def _read(self, include_timeseries: bool) -> CellBundle:
        cells, cycles, res, ts = [], [], [], []
        self.excluded_cells: dict[str, str] = {}
        for cell in self.cells:
            try:
                c, cy, r, t, qc = self.convert_cell(cell, include_timeseries)
            except CalceFormatError as e:  # bir hücrenin okunamaması veri setinin geri kalanını durdurmaz
                group = self.groups[cell]
                self.qc[cell] = CalceQC(cell_id=cell, group=group, main_experiment=GROUPS[group].main, cell_excluded=str(e)[:2000])
                self.excluded_cells[cell] = str(e)[:300]
                continue
            cells.append(c)
            cycles.append(cy)
            res.append(r)
            if t is not None:
                ts.append(t)
            self.qc[cell] = qc
        if not cells:
            raise CalceFormatError(f"hiçbir CALCE hücresi okunamadı: {self.excluded_cells}")
        return CellBundle(cells=pd.DataFrame(cells), cycles=pd.concat(cycles, ignore_index=True),
                          resistance=pd.concat(res, ignore_index=True),
                          timeseries=pd.concat(ts, ignore_index=True) if include_timeseries else None)


# --------------------------------------------------------------------------- rapor ve komut satırı


def _md(df: pd.DataFrame) -> str:
    fmt = lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else (f"{v:.4g}" if isinstance(v, float) else str(v))  # noqa: E731
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    return "\n".join([head, sep, *("| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False))])


def write_report(adapter: CalceAdapter, bundle: CellBundle, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = pd.DataFrame([adapter.qc[c].summary_row(bundle.cycles[bundle.cycles["cell_id"] == c]) for c in adapter.cells])
    summary.to_csv(out_dir / "calce_summary.csv", index=False)
    bundle.cycles[["cell_id", "cycle_index", "source_cycle_id", "discharge_capacity_Ah", "discharge_current_A", "quality_flag"]].to_csv(
        out_dir / "calce_capacity.csv", index=False)
    by_group = summary.groupby(["main_experiment", "group"], sort=False).agg(
        cells=("cell_id", ", ".join), cycles=("cycles", "sum"), full=("full_cycles", "sum"), partial=("partial_cycles", "sum"),
        median_current_A=("median_discharge_current_A", "median")).reset_index()
    lines = ["# CALCE CS2 adaptörü kalite raporu", "",
             "Ana deney: sabit akımlı tam döngüler (0,5C ve 1C). Diğer gruplar ayrı analiz içindir.", "",
             "## Protokol grupları", "", _md(by_group), "", "## Hücre özeti", "", _md(summary), ""]
    for c in adapter.cells:
        q = adapter.qc[c]
        lines += [f"## {c} ({q.group}, {'ana deney' if q.main_experiment else 'ayrı analiz'})", "",
                  f"Arşiv SHA-256: `{q.archive_sha256}`", "", "**Kullanılan dosyalar (kronolojik)**", "",
                  _md(pd.DataFrame(q.files_used)), "", "**Dışlanan dosyalar**", "",
                  _md(pd.DataFrame(q.files_excluded)) if q.files_excluded else "yok", "",
                  f"- Kronoloji çelişkileri: {q.chronology_conflicts or 'yok'}",
                  f"- Zaman çakışması nedeniyle dışlanan döngüler: {q.overlapping_cycles_dropped or 'yok'}",
                  f"- Dosya içinde sıfırlanan döngü numarası: {q.cycle_resets_within_file or 'yok'}",
                  f"- Deşarjsız döngüler (dışlandı): {len(q.cycles_without_discharge)}",
                  f"- Kapasite kaynağı: {q.capacity_source}; integral uyuşmazlığı: {q.capacity_integral_mismatch or 'yok'}",
                  f"- Birim notları: {q.unit_notes or 'yok'}",
                  f"- Aykırı kapasite: {q.capacity_outliers or 'yok'}; toparlanmalar (düzeltilmedi): {q.recoveries or 'yok'}",
                  f"- Sıcaklık sütunu: {'var' if q.has_temperature else 'yok (null)'}; direnç: {'var' if q.has_resistance else 'yok (null)'}", ""]
    path = out_dir / "calce_qc.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def inspect(adapter: CalceAdapter, cell: str) -> str:
    """Gerçek dosyaların sütunlarını ve eşlemesini gösterir (özellikle .txt biçimi için)."""
    qc = CalceQC(cell, adapter.groups[cell], GROUPS[adapter.groups[cell]].main)
    out = []
    for name, raw in adapter._members(cell, qc):
        if Path(name.lower()).suffix not in DATA_SUFFIXES:
            continue
        try:
            df = _read_table(name, raw)
            out.append(f"{name}: {len(df)} satır; sütunlar {list(map(str, df.columns))}; eşleme {map_columns(df.columns)}")
        except CalceFormatError as e:
            out.append(f"{name}: HATA {e}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.data.adapters.calce", description="CALCE CS2 verisini ortak şemaya çevir")
    p.add_argument("command", choices=["report", "convert", "inspect"])
    p.add_argument("--data-root", default=None)
    p.add_argument("--cells", nargs="*", default=None)
    p.add_argument("--main-only", action="store_true", help="yalnız ana deney (0,5C ve 1C tam döngü) hücreleri")
    p.add_argument("--out", default="reports/data/calce")
    p.add_argument("--no-verify", action="store_true")
    a = p.parse_args(argv)
    ad = CalceAdapter(a.data_root, a.cells, main_only=a.main_only, verify_checksums=not a.no_verify)
    if a.command == "inspect":
        for c in ad.cells:
            print(f"== {c}\n{inspect(ad, c)}")
        return 0
    bundle = ad.load(include_timeseries=a.command == "convert")
    out = Path(a.out)
    if a.command == "convert":
        out.mkdir(parents=True, exist_ok=True)
        for name, df in bundle.tables().items():
            df.to_csv(out / f"{name}.csv", index=False)
        print(f"Tablolar yazıldı: {out}")
    else:
        print(f"Rapor: {write_report(ad, bundle, out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
