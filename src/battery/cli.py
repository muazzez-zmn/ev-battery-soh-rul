import argparse
from .nasa import prepare
from .experiment import run


def main():
    parser = argparse.ArgumentParser(description="Batarya SOH/RUL araştırma hattı")
    sub = parser.add_subparsers(dest="command", required=True)
    convert = sub.add_parser("prepare-nasa")
    convert.add_argument("--input", required=True)
    convert.add_argument("--output", default="data/processed/nasa")
    experiment = sub.add_parser("benchmark")
    experiment.add_argument("--input", default="data/processed/nasa/cycles.csv")
    experiment.add_argument("--output", required=True)
    experiment.add_argument("--models", nargs="+", choices=["mean", "rf", "xgb"], default=["mean", "rf", "xgb"])
    experiment.add_argument("--seeds", nargs="+", type=int, default=[42, 123, 2026])
    experiment.add_argument("--threshold", type=float, default=80.)
    demo = sub.add_parser("train-demo")
    demo.add_argument("--input", default="data/processed/nasa/cycles.csv")
    demo.add_argument("--output", default="runs/demo-model")
    args = parser.parse_args()
    if args.command == "prepare-nasa":
        df = prepare(args.input, args.output)
        print(df.groupby("cell_id").agg(cycles=("cycle_index", "count"), capacity_min=("capacity_Ah", "min")))
    elif args.command == "benchmark":
        print(run(args.input, args.output, args.models, args.seeds, args.threshold).to_string(index=False))
    else:
        from .inference import train_demo
        print(train_demo(args.input, args.output))


if __name__ == "__main__":
    main()
