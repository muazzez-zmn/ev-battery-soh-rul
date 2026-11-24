"""Birim sözleşmesi ve dönüşümleri.

Ortak şemadaki tüm büyüklükler SI tabanlı tek bir birimde tutulur:

=============  =======  ==========================================
Büyüklük       Birim    Not
=============  =======  ==========================================
Kapasite       Ah       mAh kaynaklar 1000'e bölünür
Gerilim        V
Akım           A        Şarj **pozitif**, deşarj **negatif**
Süre / zaman   s
Sıcaklık       °C       K kaynaklar 273.15 çıkarılarak çevrilir
Direnç         Ω        mΩ kaynaklar 1000'e bölünür
Frekans        Hz
=============  =======  ==========================================
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# (kaynak birim, hedef birim) -> (çarpan, toplanan)
_LINEAR: dict[tuple[str, str], tuple[float, float]] = {
    ("mAh", "Ah"): (1e-3, 0.0),
    ("Ah", "Ah"): (1.0, 0.0),
    ("As", "Ah"): (1 / 3600, 0.0),
    ("C", "Ah"): (1 / 3600, 0.0),  # Coulomb
    ("mV", "V"): (1e-3, 0.0),
    ("V", "V"): (1.0, 0.0),
    ("mA", "A"): (1e-3, 0.0),
    ("A", "A"): (1.0, 0.0),
    ("ms", "s"): (1e-3, 0.0),
    ("s", "s"): (1.0, 0.0),
    ("min", "s"): (60.0, 0.0),
    ("h", "s"): (3600.0, 0.0),
    ("degC", "degC"): (1.0, 0.0),
    ("K", "degC"): (1.0, -273.15),
    ("mOhm", "Ohm"): (1e-3, 0.0),
    ("Ohm", "Ohm"): (1.0, 0.0),
    ("Hz", "Hz"): (1.0, 0.0),
    ("kHz", "Hz"): (1e3, 0.0),
}

CANONICAL_UNITS = {"Ah", "V", "A", "s", "degC", "Ohm", "Hz"}


def convert(values, from_unit: str, to_unit: str):
    """Doğrusal birim dönüşümü. Bilinmeyen bir çift için ``KeyError`` verir (sessiz geçiş yok)."""
    try:
        scale, offset = _LINEAR[(from_unit, to_unit)]
    except KeyError:
        raise KeyError(f"Tanımsız birim dönüşümü: {from_unit} → {to_unit}") from None
    if isinstance(values, pd.Series):
        return values.astype(float) * scale + offset
    return np.asarray(values, dtype=float) * scale + offset


def normalize_current_sign(current, discharge_is_negative: bool):
    """Akımı ortak işaret kuralına (şarj +, deşarj −) getirir.

    ``discharge_is_negative=False`` ise kaynak deşarjı pozitif kaydediyordur ve işaret çevrilir.
    """
    arr = current.astype(float) if isinstance(current, pd.Series) else np.asarray(current, dtype=float)
    return arr if discharge_is_negative else -arr
