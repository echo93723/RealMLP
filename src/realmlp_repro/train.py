"""Run one (dataset, model, split) experiment and record the evidence."""

from __future__ import annotations

import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import ExperimentConfig
from .data import load_frame, prepare_splits
from .metrics import (
    accuracy,
    binned_error,
    confusion_matrix,
    error_quantiles,
    log_loss,
    macro_f1,
    mae,
    nrmse,
    per_class_scores,
    r2,
    rmse,
)
from .models import build_estimator
from .utils import (
    append_result,
    configure_logging,
    experiment_id,
    file_sha256,
    git_commit,
    seed_everything,
    timestamp,
    write_json,
)

LOGGER = configure_logging()

RESULT_COLUMNS = (
    "accuracy",
    "cross_entropy",
    "macro_f1",
    "rmse",
    "mae",
    "r2",
    "nrmse",
)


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


_WARMED: set[tuple[str, str]] = set()


def _warmup(
    key: tuple[str, str],
    model_name: str,
    task: str,
    seed: int,
    train_spec: Any,
    splits: Any,
) -> bool:
    """Burn one throwaway epoch so the first timed fit is not a cold start.

    On Windows the first ``fit`` of a fresh process runs with a partially
    initialised OpenMP pool: ``bank-marketing/realmlp/s0`` took 188 s at
    197 % CPU utilisation, while the other nine splits took 63-87 s at
    1100-1340 %.  One untimed epoch triggers the same initialisation; the
    caller resets the seed afterwards so the timed fit starts from an
    identical random state.  Only neural models need this - GBDT fits take
    seconds and show no cold-start effect.

    Returns ``True`` when a warm-up fit actually ran.
    """
    if key in _WARMED:
        return False
    _WARMED.add(key)
    warm = build_estimator(
        model_name, task, seed, train_spec, overrides={"n_epochs": 1}
    )
    _fit(
        warm,
        splits.x_train.copy(),
        splits.y_train.copy(),
        splits.x_val.copy(),
        splits.y_val.copy(),
    )
    del warm
    return True


def _peak_memory_mb() -> float | None:
    """Peak resident memory of this process, when psutil is available.

    Guide section 5.4 asks each run to record resource usage next to the score,
    so an "efficient" model cannot be one that silently swapped to disk.
    """
    try:
        import psutil
    except ImportError:
        return None
    info = psutil.Process().memory_info()
    peak = getattr(info, "peak_wset", info.rss)
    return round(float(peak) / (1024**2), 1)


def _save_predictions(
    dest: Path, y_true: Any, y_pred: Any, proba: Any | None = None
) -> Path:
    """Store raw test-set predictions (guide 5.1: E3 must keep them)."""
    frame = pd.DataFrame(
        {
            "y_true": np.asarray(y_true).ravel(),
            "y_pred": np.asarray(y_pred).ravel(),
        }
    )
    if proba is not None:
        array = np.asarray(proba)
        if array.ndim == 2:
            for column in range(array.shape[1]):
                frame[f"proba_{column}"] = array[:, column]
        else:
            frame["proba"] = array.ravel()
    dest.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(dest, index=False)
    return dest


def _classification_scores(
    estimator: Any, x_test: Any, y_test: Any, n_classes: int | None
) -> tuple[dict[str, float], dict[str, Any], Any, Any]:
    predictions = estimator.predict(x_test)
    proba = (
        estimator.predict_proba(x_test) if hasattr(estimator, "predict_proba") else None
    )
    scores = {
        "accuracy": accuracy(y_test, predictions),
        "macro_f1": macro_f1(y_test, predictions),
    }
    if proba is not None:
        scores["cross_entropy"] = log_loss(y_test, proba)
    details = {
        "confusion_matrix": confusion_matrix(y_test, predictions, n_classes).tolist(),
        "per_class": per_class_scores(y_test, predictions),
    }
    return scores, details, predictions, proba


def _regression_scores(
    estimator: Any, x_test: Any, y_test: Any
) -> tuple[dict[str, float], dict[str, Any], Any, Any]:
    predictions = estimator.predict(x_test)
    scores = {
        "rmse": rmse(y_test, predictions),
        "mae": mae(y_test, predictions),
        "r2": r2(y_test, predictions),
        "nrmse": nrmse(y_test, predictions),
    }
    scores.update(error_quantiles(y_test, predictions))
    details = {"error_bins": binned_error(y_test, predictions)}
    return scores, details, predictions, None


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
        data_path = Path(raw_dir) / f"{dataset_name}.csv"
        if data_path.exists():
            row["data_sha256"] = file_sha256(data_path)[:16]
        splits = prepare_splits(dataset, config.split, seed)
        row.update(
            n_train=len(splits.x_train),
            n_val=len(splits.x_val),
            n_test=len(splits.x_test),
            n_features=splits.x_train.shape[1],
            n_classes=splits.n_classes,
        )

        if model_name == "realmlp" and _warmup(
            (dataset_name, model_name),
            model_name,
            spec.task,
            seed,
            config.train,
            splits,
        ):
            seed_everything(seed)

        estimator = build_estimator(
            model_name, spec.task, seed, config.train, overrides=overrides
        )

        cpu_start = time.process_time()
        start = time.perf_counter()
        _fit(
            estimator,
            splits.x_train,
            splits.y_train,
            splits.x_val,
            splits.y_val,
        )
        row["train_time_s"] = round(time.perf_counter() - start, 3)
        row["cpu_time_s"] = round(time.process_time() - cpu_start, 3)
        row["cpu_util_pct"] = round(row["cpu_time_s"] / row["train_time_s"] * 100, 1)
        row["peak_memory_mb"] = _peak_memory_mb()

        start = time.perf_counter()
        if spec.task == "classification":
            scores, details, predictions, proba = _classification_scores(
                estimator, splits.x_test, splits.y_test, splits.n_classes
            )
        else:
            scores, details, predictions, proba = _regression_scores(
                estimator, splits.x_test, splits.y_test
            )
        row.update(scores)
        row["predict_time_s"] = round(time.perf_counter() - start, 3)
        row.update(details)

        predictions_path = _save_predictions(
            Path(results_dir)
            / "raw"
            / "predictions"
            / f"{run_id.replace('/', '_')}.csv",
            splits.y_test,
            predictions,
            proba,
        )
        try:
            shown = predictions_path.resolve().relative_to(Path(repo_root).resolve())
        except ValueError:
            shown = predictions_path
        row["predictions_path"] = shown.as_posix()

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
