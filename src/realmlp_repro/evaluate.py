"""Aggregate raw runs into the tables quoted in the report.

Two outputs are produced:

* ``summary.csv``: mean / std / n for every metric of every dataset-model pair,
* ``main_table.csv``: the headline metric per dataset-model pair plus the
  shifted geometric mean (SGM) across datasets, as defined in the paper.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .metrics import sgm
from .utils import configure_logging

LOGGER = configure_logging()

METRICS_BY_TASK = {
    "classification": ("accuracy", "cross_entropy"),
    "regression": ("rmse", "mae", "r2", "nrmse"),
}


def load_runs(path: Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Result file not found: {path}")
    runs = pd.read_csv(path)
    numeric = [
        "accuracy",
        "cross_entropy",
        "rmse",
        "mae",
        "r2",
        "nrmse",
        "train_time_s",
        "predict_time_s",
        "seed",
    ]
    for column in numeric:
        if column in runs.columns:
            runs[column] = pd.to_numeric(runs[column], errors="coerce")
    return runs


def error_column(runs: pd.DataFrame) -> pd.Series:
    """Classification error (1 - accuracy) or nRMSE, matching the paper."""
    classification_error = 1.0 - runs["accuracy"]
    return classification_error.where(runs["task"] == "classification", runs["nrmse"])


def summarize(runs: pd.DataFrame, out_dir: Path) -> dict[str, Path]:
    ok = runs[runs["status"] == "ok"].copy()
    if ok.empty:
        raise ValueError("No successful runs to summarize")
    ok["error"] = error_column(ok)

    rows: list[dict[str, object]] = []
    for (config, dataset, model, variant, task), group in ok.groupby(
        ["config", "dataset", "model", "variant", "task"]
    ):
        metrics = METRICS_BY_TASK[task]
        for metric in metrics:
            values = group[metric].dropna()
            if values.empty:
                continue
            rows.append(
                {
                    "config": config,
                    "dataset": dataset,
                    "model": model,
                    "variant": variant,
                    "task": task,
                    "metric": metric,
                    "mean": round(float(values.mean()), 6),
                    "std": round(float(values.std(ddof=1)), 6)
                    if len(values) > 1
                    else 0.0,
                    "n": int(values.size),
                }
            )
        rows.append(
            {
                "config": config,
                "dataset": dataset,
                "model": model,
                "variant": variant,
                "task": task,
                "metric": "train_time_s",
                "mean": round(float(group["train_time_s"].mean()), 3),
                "std": round(float(group["train_time_s"].std(ddof=1)), 3)
                if len(group) > 1
                else 0.0,
                "n": int(group["train_time_s"].notna().sum()),
            }
        )

    summary = pd.DataFrame(rows)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "summary.csv"
    summary.to_csv(summary_path, index=False)

    main_rows: list[dict[str, object]] = []
    for (config, dataset, model, variant, task), group in ok.groupby(
        ["config", "dataset", "model", "variant", "task"]
    ):
        errors = group["error"].dropna()
        main_rows.append(
            {
                "config": config,
                "dataset": dataset,
                "model": model,
                "variant": variant,
                "task": task,
                "error_mean": round(float(errors.mean()), 6),
                "error_std": round(float(errors.std(ddof=1)), 6)
                if len(errors) > 1
                else 0.0,
                "train_time_s_mean": round(float(group["train_time_s"].mean()), 3),
                "n_splits": int(errors.size),
            }
        )
    main_table = pd.DataFrame(main_rows).sort_values(
        ["config", "dataset", "error_mean", "variant"]
    )

    sgm_rows: list[dict[str, object]] = []
    for (config, model, variant, task), group in main_table.groupby(
        ["config", "model", "variant", "task"]
    ):
        sgm_rows.append(
            {
                "config": config,
                "model": model,
                "variant": variant,
                "task": task,
                "sgm_error": round(sgm(group["error_mean"].tolist()), 6),
                "n_datasets": int(len(group)),
            }
        )
    sgm_table = pd.DataFrame(sgm_rows).sort_values(["config", "task", "sgm_error"])

    main_path = out_dir / "main_table.csv"
    main_table.to_csv(main_path, index=False)
    sgm_path = out_dir / "sgm_table.csv"
    sgm_table.to_csv(sgm_path, index=False)

    LOGGER.info("Wrote %s, %s and %s", summary_path, main_path, sgm_path)
    return {"summary": summary_path, "main": main_path, "sgm": sgm_path}
