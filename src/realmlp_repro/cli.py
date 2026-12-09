"""Command line entry points: download, train, summary, smoke."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from .config import ExperimentConfig
from .data import load_frame, prepare_splits, save_split_indices
from .evaluate import load_runs, summarize
from .train import run_one
from .utils import configure_logging, file_sha256

LOGGER = configure_logging()

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "default.yaml"
SMOKE_CONFIG = REPO_ROOT / "configs" / "smoke.yaml"
ABLATION_CONFIG = REPO_ROOT / "configs" / "ablation.yaml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="realmlp-repro",
        description="Reproduce RealMLP (NeurIPS 2024) on tabular benchmarks.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    download = subparsers.add_parser(
        "download", help="fetch every configured dataset into data/raw"
    )
    download.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    download.add_argument("--raw-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    download.set_defaults(func=cmd_download)

    train = subparsers.add_parser("train", help="run the experiment matrix")
    train.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    train.add_argument("--dataset", action="append", default=None)
    train.add_argument("--model", action="append", default=None)
    train.add_argument("--seed", action="append", type=int, default=None)
    train.add_argument("--raw-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    train.add_argument("--results-dir", type=Path, default=REPO_ROOT / "results")
    train.add_argument(
        "--keep-going",
        action="store_true",
        help="keep running the matrix after a failed run",
    )
    train.set_defaults(func=cmd_train)

    splits = subparsers.add_parser(
        "splits", help="write the 60/20/20 row indices for every seed"
    )
    splits.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    splits.add_argument("--raw-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    splits.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "splits")
    splits.set_defaults(func=cmd_splits)

    summary = subparsers.add_parser("summary", help="aggregate raw runs into tables")
    summary.add_argument(
        "--runs", type=Path, default=REPO_ROOT / "results/raw/runs.csv"
    )
    summary.add_argument("--out", type=Path, default=REPO_ROOT / "results/summary")
    summary.set_defaults(func=cmd_summary)

    smoke = subparsers.add_parser(
        "smoke", help="end-to-end check on a tiny budget (one dataset, one model)"
    )
    smoke.add_argument("--config", type=Path, default=SMOKE_CONFIG)
    smoke.add_argument("--raw-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    smoke.add_argument(
        "--results-dir", type=Path, default=REPO_ROOT / "results" / "smoke"
    )
    smoke.set_defaults(func=cmd_smoke)

    ablation = subparsers.add_parser(
        "ablation",
        help="component ablation using the official RealMLP switches",
    )
    ablation.add_argument("--config", type=Path, default=ABLATION_CONFIG)
    ablation.add_argument("--variant", action="append", default=None)
    ablation.add_argument("--dataset", action="append", default=None)
    ablation.add_argument("--seed", action="append", type=int, default=None)
    ablation.add_argument("--raw-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    ablation.add_argument(
        "--results-dir", type=Path, default=REPO_ROOT / "results" / "ablation"
    )
    ablation.add_argument("--keep-going", action="store_true")
    ablation.set_defaults(func=cmd_ablation)

    return parser


def cmd_download(args: argparse.Namespace) -> int:
    config = ExperimentConfig.from_file(args.config)
    raw_dir = Path(args.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    for spec in config.datasets:
        dataset = load_frame(spec, raw_dir)
        target = raw_dir / f"{spec.name}.csv"
        dataset.frame.to_csv(target, index=False)
        print(
            f"{spec.name}: shape={dataset.frame.shape} "
            f"target={spec.target} sha256={file_sha256(target)[:12]} -> {target}"
        )
    return 0


def cmd_train(args: argparse.Namespace) -> int:
    config = ExperimentConfig.from_file(args.config)
    datasets = args.dataset or [spec.name for spec in config.datasets]
    models = args.model or list(config.models)
    seeds = args.seed or list(config.seeds)

    print(
        f"Matrix: {len(datasets)} datasets x {len(models)} models x "
        f"{len(seeds)} splits = {len(datasets) * len(models) * len(seeds)} runs"
    )
    failures = 0
    for dataset_name in datasets:
        for model_name in models:
            for seed in seeds:
                row = run_one(
                    config=config,
                    dataset_name=dataset_name,
                    model_name=model_name,
                    seed=seed,
                    raw_dir=Path(args.raw_dir),
                    results_dir=Path(args.results_dir),
                    repo_root=REPO_ROOT,
                )
                if row["status"] != "ok":
                    failures += 1
                    if not args.keep_going:
                        print("Stopping after failure; rerun with --keep-going")
                        return 1
    print(f"Done. failures={failures}")
    return 0 if failures == 0 else 1


def cmd_summary(args: argparse.Namespace) -> int:
    runs = load_runs(args.runs)
    paths = summarize(runs, Path(args.out))
    for name, path in paths.items():
        print(f"{name}: {path}")
    return 0


def cmd_splits(args: argparse.Namespace) -> int:
    """Persist split indices so the partition is auditable, not just repeatable.

    Guide section 4.4 asks the data card to name fixed split positions; guide
    5.2 requires every method to see the same partition. Both are only provable
    if the indices exist on disk.
    """
    config = ExperimentConfig.from_file(args.config)
    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out)
    written = 0
    for spec in config.datasets:
        dataset = load_frame(spec, raw_dir)
        for seed in config.seeds:
            frames = prepare_splits(dataset, config.split, seed)
            path = save_split_indices(frames, out_dir, spec.name, seed)
            print(f"{spec.name} seed={seed} -> {path}")
            written += 1
    print(f"Wrote {written} split index files to {out_dir}")
    return 0


def cmd_smoke(args: argparse.Namespace) -> int:
    config = ExperimentConfig.from_file(args.config)
    dataset_name = config.datasets[0].name
    model_name = config.models[0]
    seed = config.seeds[0]
    row = run_one(
        config=config,
        dataset_name=dataset_name,
        model_name=model_name,
        seed=seed,
        raw_dir=Path(args.raw_dir),
        results_dir=Path(args.results_dir),
        repo_root=REPO_ROOT,
    )
    print(json.dumps(row, indent=2, ensure_ascii=False))
    if row["status"] != "ok":
        print("Smoke test FAILED")
        return 1
    if not any(row.get(metric) not in (None, "") for metric in ("accuracy", "nrmse")):
        print("Smoke test produced no metric")
        return 1
    print("Smoke test PASSED")
    return 0


def load_variants(path: Path) -> dict[str, dict]:
    """Read the ``variants`` mapping used by the ablation command."""
    payload = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    variants = payload.get("variants") or {}
    if not isinstance(variants, dict) or not variants:
        raise ValueError(f"{path} must define a non-empty 'variants' mapping")
    return {str(name): dict(values or {}) for name, values in variants.items()}


def cmd_ablation(args: argparse.Namespace) -> int:
    config = ExperimentConfig.from_file(args.config)
    variants = load_variants(args.config)
    names = args.variant or list(variants)
    unknown = [name for name in names if name not in variants]
    if unknown:
        print(f"Unknown variant(s) {unknown}; choose from {sorted(variants)}")
        return 2

    datasets = args.dataset or [spec.name for spec in config.datasets]
    seeds = args.seed or list(config.seeds)
    model_name = config.models[0]
    if len(config.models) > 1:
        print(f"Ablation uses the first model only: {model_name}")

    print(
        f"Ablation: {len(datasets)} datasets x {len(names)} variants x "
        f"{len(seeds)} splits = {len(datasets) * len(names) * len(seeds)} runs"
    )
    failures = 0
    for dataset_name in datasets:
        for name in names:
            for seed in seeds:
                row = run_one(
                    config=config,
                    dataset_name=dataset_name,
                    model_name=model_name,
                    seed=seed,
                    raw_dir=Path(args.raw_dir),
                    results_dir=Path(args.results_dir),
                    repo_root=REPO_ROOT,
                    variant=name,
                    overrides=variants[name],
                )
                if row["status"] != "ok":
                    failures += 1
                    if not args.keep_going:
                        print("Stopping after failure; rerun with --keep-going")
                        return 1
    print(f"Done. failures={failures}")
    return 0 if failures == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
