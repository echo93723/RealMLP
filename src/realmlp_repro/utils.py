"""Small shared helpers: seeding, logging, provenance, result records."""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import os
import random
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

LOGGER_NAME = "realmlp_repro"

RESULT_FIELDS = [
    "experiment_id",
    "timestamp",
    "config",
    "config_hash",
    "git_commit",
    "dataset",
    "task",
    "model",
    "variant",
    "seed",
    "n_train",
    "n_val",
    "n_test",
    "n_features",
    "n_classes",
    "data_sha256",
    "accuracy",
    "cross_entropy",
    "macro_f1",
    "rmse",
    "mae",
    "r2",
    "nrmse",
    "err_mean",
    "err_std",
    "err_p05",
    "err_p25",
    "err_median",
    "err_p75",
    "err_p95",
    "err_max_abs",
    "train_time_s",
    "predict_time_s",
    "cpu_time_s",
    "cpu_util_pct",
    "peak_memory_mb",
    "predictions_path",
    "status",
    "error",
]


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Attach one stream handler to the package logger and return it."""
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s")
        )
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger


def seed_everything(seed: int) -> None:
    """Fix every RNG we can reach; non-determinism is reported, not hidden."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
    except ImportError:  # torch is optional for pure-pandas tests
        return
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


def git_commit(repo_root: Path) -> str:
    """Return the short commit hash, or 'unknown' outside a git checkout."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (subprocess.SubprocessError, OSError):
        return "unknown"
    return out.stdout.strip() or "unknown"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def experiment_id(
    config_name: str, dataset: str, model: str, seed: int, variant: str = "full"
) -> str:
    return f"{config_name}/{dataset}/{model}/{variant}/s{seed}"


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)


def append_result(path: Path, row: dict[str, Any]) -> None:
    """Append one run to the raw CSV, creating the header when needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=RESULT_FIELDS, extrasaction="ignore", lineterminator="\n"
        )
        if is_new:
            writer.writeheader()
        writer.writerow({key: row.get(key, "") for key in RESULT_FIELDS})


def read_results(path: Path) -> list[dict[str, str]]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Result file not found: {path}")
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
