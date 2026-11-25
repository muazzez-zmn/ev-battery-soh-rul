"""Komut satırı.

Örnek::

    python -m src.cli run --config configs/smoke.yaml
    python -m src.cli run --config configs/smoke.yaml --set seed=7 --set model.name=mean
"""

from __future__ import annotations

import argparse
import json

from src.config import load_config
from src.pipeline import run_experiment


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="Bir yapılandırmayla deney çalıştır")
    run_p.add_argument("--config", required=True)
    run_p.add_argument("--set", action="append", default=[], metavar="ANAHTAR=DEĞER")
    args = parser.parse_args(argv)

    if args.command == "run":
        cfg = load_config(args.config, args.set)
        out = run_experiment(cfg)
        metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
        print(f"Deney klasörü: {out}")
        print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
