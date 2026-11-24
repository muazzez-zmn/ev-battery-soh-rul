"""Tüm veri adaptörlerinin ortak temeli.

Adaptörler yalnızca :meth:`BaseAdapter._read` metodunu uygular. Kullanıcılar
:meth:`BaseAdapter.load` çağırır; bu metot her adaptör için **aynı** şema
uyarlama (:func:`conform`) ve doğrulama (:func:`validate_bundle`) adımlarını çalıştırır.
Böylece NASA (#5), CALCE (#6) ve Severson (#7) adaptörleri farklı doğrulayıcılar
kullanamaz.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.data.schema import TABLES, CellBundle, SchemaError, ValidationReport, conform, validate_bundle


class BaseAdapter(ABC):
    #: Alt sınıfın ürettiği tüm satırlardaki ``dataset_id`` değeri
    dataset_id: str = ""

    def __init__(self, data_root: str | Path | None = None):
        self.data_root = Path(data_root) if data_root is not None else None
        self.report: ValidationReport | None = None

    @abstractmethod
    def _read(self, include_timeseries: bool) -> CellBundle:
        """Kaynağı okuyup ortak şemadaki tabloları döndürür (doğrulama burada yapılmaz)."""

    def load(self, include_timeseries: bool = False, strict: bool = True) -> CellBundle:
        raw = self._read(include_timeseries)
        tables = {name: conform(df, TABLES[name]) for name, df in raw.tables().items()}
        bundle = CellBundle(**tables)
        report = validate_bundle(bundle)
        for name, df in bundle.tables().items():
            other = set(df["dataset_id"].unique()) - {self.dataset_id}
            if other:
                report.errors.append(f"{name}: adaptör {self.dataset_id!r} başka dataset_id üretti: {sorted(other)}")
        self.report = report
        if strict:  # strict=False yalnızca hata ayıklama içindir; deneylerde kullanılmaz
            report.raise_if_failed()
        if not include_timeseries and bundle.timeseries is not None:
            raise SchemaError("include_timeseries=False iken timeseries döndürüldü")
        return bundle
