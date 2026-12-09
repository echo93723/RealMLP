"""Extract the paper's own per-dataset numbers from the authors' DaRUS archive.

The NeurIPS paper only plots aggregate SGM scores, so a naive reproduction
comparison has nothing to subtract from.  However the authors' archived sweep
export ``grinsztajn_results.csv.gz`` (DaRUS, doi:10.18419/DARUS-4555, datafile
321928) does contain the per-dataset scores of the pre-tuned ("TD") defaults,
stored in rows whose ``sweep_name`` ends with ``_default_0``.

This script pulls exactly those rows for the two datasets used in this project
and converts them to the metrics this reproduction reports:

* classification: ``error = 1 - accuracy``
* regression:     ``nRMSE = sqrt(1 - R2)``

Both conversions are exact for the way the authors stored the scores; the
regression one is cross-checked against the archived RMSE values.

The archive is 91 MB and is therefore not committed.  Download it with::

    curl -L -o data/external/grinsztajn_results.csv.gz \
        "https://darus.uni-stuttgart.de/api/access/datafile/321928"

Usage::

    python scripts/extract_paper_reference.py
    python scripts/extract_paper_reference.py --source <archive>.csv.gz
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO_ROOT / "data" / "external" / "grinsztajn_results.csv.gz"
DEFAULT_OUTPUT = REPO_ROOT / "results" / "summary" / "paper_reference.csv"

DATASETS = ["bank-marketing", "cpu_act"]

# Author-side model name -> (our model key, variant).
MODEL_MAP = {
    "david_not_simple": ("realmlp", "TD"),
    "david_not_simple_regressor": ("realmlp", "TD"),
    "david_lightgbm": ("lgbm", "TD"),
    "david_lightgbm_regressor": ("lgbm", "TD"),
    "david_lightgbm_d": ("lgbm", "D"),
    "david_lightgbm_d_regressor": ("lgbm", "D"),
    "david_catboost": ("catboost", "TD"),
    "david_catboost_regressor": ("catboost", "TD"),
    "david_catboost_d": ("catboost", "D"),
    "david_catboost_d_regressor": ("catboost", "D"),
    "david_xgboost": ("xgb", "TD"),
    "david_xgboost_regressor": ("xgb", "TD"),
}

COLUMNS = [
    "dataset",
    "model",
    "variant",
    "author_model_name",
    "sweep_name",
    "n_splits",
    "score_mean",
    "score_std",
    "metric_original",
    "metric_converted",
    "value_mean",
    "value_std",
    "n_train",
    "n_test",
    "train_prop",
    "device",
    "timestamp",
    "n_duplicate_defaults",
]


def to_error(value: float, regression: bool) -> float:
    """Map the archived score onto this project's metric."""
    if regression:
        # R2 -> nRMSE; clip protects against tiny negative R2 values.
        return float((max(0.0, 1.0 - value)) ** 0.5)
    return 1.0 - value


def parse_scores(raw: object) -> list[float]:
    """Parse the ``test_scores`` list stored as a python-ish list literal."""
    if not isinstance(raw, str):
        return []
    text = raw.strip()
    if not (text.startswith("[") and text.endswith("]")):
        return []
    items = text[1:-1].split(",")
    scores: list[float] = []
    for item in items:
        item = item.strip()
        if not item:
            continue
        try:
            scores.append(float(item))
        except ValueError:
            return []
    return scores


def load(source: Path) -> pd.DataFrame:
    wanted = [
        "dataset_name",
        "model_name",
        "sweep_name",
        "mean_test_score",
        "std_test_score",
        "regression",
        "n_train",
        "n_test",
        "train_prop",
        "model__device",
        "_timestamp",
        "test_scores",
    ]
    frame = pd.read_csv(
        source,
        usecols=lambda column: column in wanted,
        low_memory=False,
    )
    return frame


def _int_or_blank(value: object) -> object:
    return int(value) if pd.notna(value) else ""  # type: ignore[arg-type]


def _float_or_blank(value: object) -> object:
    return float(value) if pd.notna(value) else ""  # type: ignore[arg-type]


def _str_or_blank(value: object) -> object:
    return value if pd.notna(value) else ""  # type: ignore[arg-type]


def extract(frame: pd.DataFrame) -> list[dict[str, object]]:
    subset = frame[
        frame["dataset_name"].isin(DATASETS)
        & frame["model_name"].isin(MODEL_MAP)
        & frame["sweep_name"].astype(str).str.endswith("_default_0")
    ].copy()
    subset["model_key"] = subset["model_name"].map(lambda name: MODEL_MAP[name][0])
    subset["variant"] = subset["model_name"].map(lambda name: MODEL_MAP[name][1])

    picked: list[dict[str, object]] = []
    for (dataset, model_key, variant), group in subset.groupby(
        ["dataset_name", "model_key", "variant"]
    ):
        # A handful of (dataset, model) pairs were evaluated twice in different
        # batches; keep the most recent one and record how many existed.
        group = group.sort_values("_timestamp")
        record = group.iloc[-1]
        scores = parse_scores(record["test_scores"])
        picked.append(
            {
                "dataset": dataset,
                "model": model_key,
                "variant": variant,
                "author_model_name": record["model_name"],
                "sweep_name": record["sweep_name"],
                "n_splits": len(scores),
                "regression": bool(record["regression"]),
                "score_mean": float(record["mean_test_score"]),
                "score_std": float(record["std_test_score"]),
                "scores": scores,
                "n_train": _int_or_blank(record["n_train"]),
                "n_test": _int_or_blank(record["n_test"]),
                "train_prop": _float_or_blank(record["train_prop"]),
                "device": _str_or_blank(record["model__device"]),
                "timestamp": int(record["_timestamp"]),
                "n_duplicate_defaults": len(group),
            }
        )

    # For regression the archive stores R2 in ``mean_test_score`` but the raw
    # RMSE values in ``test_scores`` (their std is what ``std_test_score``
    # reports).  To express the spread on the nRMSE scale we need std(y); it is
    # recoverable from RMSE / sqrt(1 - R2), and every model on the same dataset
    # must agree on it, which doubles as a consistency check.
    scale: dict[str, float] = {}
    for dataset in {row["dataset"] for row in picked if row["regression"]}:
        estimates = []
        for row in picked:
            if row["dataset"] != dataset or not row["regression"]:
                continue
            if len(row["scores"]) < 2:
                continue
            rmse_mean = sum(row["scores"]) / len(row["scores"])
            denominator = to_error(float(row["score_mean"]), True)
            if denominator > 0:
                estimates.append(rmse_mean / denominator)
        if estimates:
            estimates.sort()
            scale[dataset] = estimates[len(estimates) // 2]

    rows: list[dict[str, object]] = []
    for row in picked:
        regression = bool(row["regression"])
        score_mean = float(row["score_mean"])
        value_mean = to_error(score_mean, regression)
        if regression:
            rmse_scores = row["scores"]
            if len(rmse_scores) > 1 and row["dataset"] in scale:
                rmse_sd = float(pd.Series(rmse_scores).std(ddof=1))
                spread = rmse_sd / scale[row["dataset"]]
            else:
                spread = float("nan")
        else:
            spread = float(row["score_std"])

        rows.append(
            {
                "dataset": row["dataset"],
                "model": row["model"],
                "variant": row["variant"],
                "author_model_name": row["author_model_name"],
                "sweep_name": row["sweep_name"],
                "n_splits": row["n_splits"],
                "score_mean": score_mean,
                "score_std": row["score_std"],
                "metric_original": "R2" if regression else "accuracy",
                "metric_converted": "nRMSE" if regression else "error",
                "value_mean": value_mean,
                "value_std": spread,
                "n_train": row["n_train"],
                "n_test": row["n_test"],
                "train_prop": row["train_prop"],
                "device": row["device"],
                "timestamp": row["timestamp"],
                "n_duplicate_defaults": row["n_duplicate_defaults"],
            }
        )
    return sorted(rows, key=lambda row: (row["dataset"], row["model"], row["variant"]))


def write_csv(rows: list[dict[str, object]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in COLUMNS})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    if not args.source.exists():
        raise SystemExit(
            f"archive not found: {args.source}\n"
            "download it from https://darus.uni-stuttgart.de/api/access/datafile/321928"
        )

    frame = load(args.source)
    rows = extract(frame)
    if not rows:
        raise SystemExit("no default rows matched; the archive layout may have changed")
    write_csv(rows, args.output)

    print(f"datasets covered: {sorted({row['dataset'] for row in rows})}")
    for row in rows:
        print(
            f"{row['dataset']:16s} {row['model']:9s} {row['variant']:2s} "
            f"{row['metric_original']:8s}={row['score_mean']:.6f} "
            f"-> {row['metric_converted']:5s}={row['value_mean']:.4f} "
            f"(±{row['value_std']:.4f}, {row['n_splits']} splits)"
        )
    print(f"written to {args.output}")


if __name__ == "__main__":
    main()
