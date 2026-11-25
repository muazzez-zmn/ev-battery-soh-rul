"""YAML yapılandırma yükleme ve komut satırı geçersiz kılmaları."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

REQUIRED_KEYS = ("seed", "experiment", "data", "split", "model", "output")


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def parse_override(item: str) -> dict[str, Any]:
    """``a.b.c=değer`` biçimini iç içe sözlüğe çevirir; değer YAML olarak çözülür."""
    if "=" not in item:
        raise ValueError(f"Geçersiz geçersiz kılma (anahtar=değer bekleniyor): {item!r}")
    key, raw = item.split("=", 1)
    value: Any = yaml.safe_load(raw)
    for part in reversed(key.strip().split(".")):
        value = {part: value}
    return value


def load_config(path: str | Path, overrides: list[str] | None = None) -> dict[str, Any]:
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    base = cfg.pop("extends", None)
    if base:
        cfg = deep_merge(load_config(path.parent / base), cfg)
    for item in overrides or []:
        cfg = deep_merge(cfg, parse_override(item))
    missing = [k for k in REQUIRED_KEYS if k not in cfg]
    if missing:
        raise KeyError(f"{path}: eksik yapılandırma anahtarları: {missing}")
    return cfg
