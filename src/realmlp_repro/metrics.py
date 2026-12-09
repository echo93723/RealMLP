"""Metric implementations used by every experiment.

Definitions follow the paper protocol: classification error for accuracy-based
scores and nRMSE = sqrt(1 - R^2) for regression, so numbers are comparable with
the reported benchmark scores.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def _as_arrays(y_true: ArrayLike, y_pred: ArrayLike) -> tuple[NDArray, NDArray]:
    true = np.asarray(y_true)
    pred = np.asarray(y_pred)
    if true.shape != pred.shape:
        raise ValueError(
            f"y_true and y_pred must have the same length, got "
            f"{true.shape[0]} and {pred.shape[0]}"
        )
    if true.size == 0:
        raise ValueError("Metrics are undefined for empty input")
    return true, pred


def accuracy(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Fraction of exactly matching labels."""
    true, pred = _as_arrays(y_true, y_pred)
    return float(np.mean(true == pred))


def rmse(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Root mean squared error."""
    true, pred = _as_arrays(y_true, y_pred)
    true = true.astype(float)
    pred = pred.astype(float)
    return float(np.sqrt(np.mean((true - pred) ** 2)))


def mae(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Mean absolute error."""
    true, pred = _as_arrays(y_true, y_pred)
    true = true.astype(float)
    pred = pred.astype(float)
    return float(np.mean(np.abs(true - pred)))


def r2(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Coefficient of determination, matching the usual 1 - SS_res / SS_tot."""
    true, pred = _as_arrays(y_true, y_pred)
    true = true.astype(float)
    pred = pred.astype(float)
    ss_tot = float(np.sum((true - true.mean()) ** 2))
    if ss_tot == 0.0:
        return 0.0 if np.allclose(true, pred) else float("-inf")
    return float(1.0 - np.sum((true - pred) ** 2) / ss_tot)


def nrmse(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """sqrt(1 - R^2), the regression score used in the paper's benchmark."""
    score = 1.0 - r2(y_true, y_pred)
    return float(np.sqrt(max(score, 0.0)))


def sgm(errors: ArrayLike, eps: float = 0.01) -> float:
    """Shifted geometric mean of per-dataset errors, as defined in Section 2.2.

    ``SGM_eps = exp(mean(log(error + eps))) - eps``. The shift keeps the mean
    defined for a perfect (zero) error and damps the geometric mean's tendency
    to be dominated by very small values.
    """
    values = np.asarray(errors, dtype=float)
    if values.size == 0:
        raise ValueError("sgm requires at least one error value")
    if np.any(values <= -eps):
        raise ValueError(f"Errors must stay above -eps={eps}, got {values.min()}")
    return float(np.exp(np.mean(np.log(values + eps))) - eps)


def log_loss(y_true: ArrayLike, y_proba: ArrayLike, eps: float = 1e-12) -> float:
    """Binary or multiclass cross entropy from predicted probabilities."""
    true = np.asarray(y_true)
    proba = np.asarray(y_proba, dtype=float)
    if proba.ndim == 1:
        proba = np.column_stack([1.0 - proba, proba])
    if proba.shape[0] != true.shape[0]:
        raise ValueError("y_true and y_proba must have the same length")
    classes = np.unique(true)
    index = {label: i for i, label in enumerate(classes)}
    rows = np.array([index[label] for label in true])
    picked = proba[np.arange(len(rows)), rows]
    return float(-np.mean(np.log(np.clip(picked, eps, 1.0))))
