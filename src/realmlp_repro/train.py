"""Run one (dataset, model, split) experiment and record the evidence."""

from __future__ import annotations

import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .config import ExperimentConfig
from .data import load_frame, prepare_splits
from .metrics import accuracy, log_loss, mae, nrmse, r2, rmse
from .models import build_estimator
from .utils import (
    append_result,
    configure_logging,
    experiment_id,
    git_commit,
    seed_everything,
    timestamp,
    write_json,
)

LOGGER = configure_logging()

RESULT_COLUMNS = ("accuracy", "cross_entropy", "rmse", "mae", "r2", "nrmse")


def _set_threads(n_threads: int) -> None:
    """Pin the CPU thread budget so timings stay comparable across runs."""
    try:
        import torch
    except ImportError:
        return
    torch.set_num_threads(max(1, int(n_threads)))


def _fit(estimator: Any, x_train: Any, y_train: Any, x_val: Any, y_val: Any) -> None:
    """Use the explicit validation split when the estimator accepts one."""
    try:
        estimator.fit(x_train, y_train, x_val, y_val)
    except TypeError:
        LOGGER.warning("Estimator rejects an explicit val split; fitting without it")
        estimator.fit(x_train, y_train)


def _classification_scores(
    estimator: Any, x_test: Any, y_test: Any
) -> dict[str, float]:
    predictions = estimator.predict(x_test)
    scores = {"accuracy": accuracy(y_test, predictions)}
    if hasattr(estimator, "predict_proba"):
        scores["cross_entropy"] = log_loss(y_test, estimator.predict_proba(x_test))
    return scores


def _regression_scores(estimator: Any, x_test: Any, y_test: Any) -> dict[str, float]:
    predictions = estimator.predict(x_test)
    return {
        "rmse": rmse(y_test, predictions),
        "mae": mae(y_test, predictions),
        "r2": r2(y_test, predictions),
        "nrmse": nrmse(y_test, predictions),
    }


def run_one(
    config: ExperimentConfig,
    dataset_name: str,
    model_name: str,
    seed: int,
    raw_dir: Path,
    results_dir: Path,
    repo_root: Path,
    variant: str = "full",
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute one run, persist raw evidence and return the recorded row."""
    run_id = experiment_id(config.name, dataset_name, model_name, seed, variant)
    row: dict[str, Any] = {
        "experiment_id": run_id,
        "timestamp": timestamp(),
        "config": config.name,
        "config_hash": config.fingerprint(),
        "git_commit": git_commit(repo_root),
        "dataset": dataset_name,
        "model": model_name,
        "variant": variant,
        "seed": seed,
        "status": "ok",
        "error": "",
    }

    LOGGER.info("Run %s", run_id)
    try:
        spec = config.dataset(dataset_name)
        row["task"] = spec.task
        seed_everything(seed)
        _set_threads(config.train.n_threads)

        dataset = load_frame(spec, raw_dir)
        splits = prepare_splits(dataset, config.split, seed)
        row.update(
            n_train=len(splits.x_train),
            n_val=len(splits.x_val),
            n_test=len(splits.x_test),
            n_features=splits.x_train.shape[1],
            n_classes=splits.n_classes,
        )

        estimator = build_estimator(
            model_name, spec.task, seed, config.train, overrides=overrides
        )

        start = time.perf_counter()
        _fit(
            estimator,
            splits.x_train,
            splits.y_train,
            splits.x_val,
            splits.y_val,
        )
        row["train_time_s"] = round(time.perf_counter() - start, 3)

        start = time.perf_counter()
        if spec.task == "classification":
            row.update(_classification_scores(estimator, splits.x_test, splits.y_test))
        else:
            row.update(_regression_scores(estimator, splits.x_test, splits.y_test))
        row["predict_time_s"] = round(time.perf_counter() - start, 3)

        LOGGER.info(
            "Finished %s in %.1fs (train segment %.1fs)",
            run_id,
            row["train_time_s"] + row["predict_time_s"],
            row["train_time_s"],
        )
    except Exception as exc:  # noqa: BLE001 - recorded as evidence, then reported
        row["status"] = "failed"
        row["error"] = f"{type(exc).__name__}: {exc}"[:400]
        LOGGER.exception("Run %s failed", run_id)

    write_json(
        Path(results_dir) / "raw" / "runs" / f"{run_id.replace('/', '_')}.json", row
    )
    append_result(Path(results_dir) / "raw" / "runs.csv", row)
    return row
