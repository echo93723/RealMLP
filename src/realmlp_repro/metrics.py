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
    """Shifted geometric mean of per-dataset errors.

    ``SGM_eps = exp(mean(log(error + eps))) - eps``. The shift keeps the mean
    defined for a perfect (zero) error and damps the geometric mean's tendency
    to be dominated by very small values.

    Note two deviations from the formula printed in Section 2.2 of the paper:
    the paper averages ``log(err_ij + eps)`` over splits *and* datasets inside
    the exponential and does not subtract ``eps`` afterwards. Here the inputs
    are already per-dataset errors, and ``eps`` is subtracted so that a
    constant error is reproduced exactly. Both differences are declared in the
    report (Section 3.3 and Appendix D); SGM is recorded as a single-dataset
    readout and is not used for any conclusion.
    """
    values = np.asarray(errors, dtype=float)
    if values.size == 0:
        raise ValueError("sgm requires at least one error value")
    if np.any(values <= -eps):
        raise ValueError(f"Errors must stay above -eps={eps}, got {values.min()}")
    return float(np.exp(np.mean(np.log(values + eps))) - eps)


def confusion_matrix(
    y_true: ArrayLike, y_pred: ArrayLike, n_classes: int | None = None
) -> NDArray:
    """Confusion matrix with true labels on rows and predictions on columns.

    Guide section 5.3 requires a confusion matrix (or per-class scores) next to
    accuracy for classification tasks, so the main table cannot hide a model
    that only predicts the majority class.
    """
    true, pred = _as_arrays(y_true, y_pred)
    labels = np.unique(np.concatenate([true, pred]))
    if n_classes is not None and n_classes > labels.size:
        labels = np.arange(n_classes)
    position = {label: index for index, label in enumerate(labels.tolist())}
    matrix = np.zeros((labels.size, labels.size), dtype=int)
    for label_true, label_pred in zip(true.tolist(), pred.tolist(), strict=True):
        matrix[position[label_true], position[label_pred]] += 1
    return matrix


def per_class_scores(y_true: ArrayLike, y_pred: ArrayLike) -> list[dict[str, object]]:
    """Precision, recall, F1 and support for every class present in ``y_true``."""
    true, pred = _as_arrays(y_true, y_pred)
    rows: list[dict[str, object]] = []
    for label in np.unique(true).tolist():
        hits = true == label
        tp = float(np.sum(hits & (pred == label)))
        fp = float(np.sum(~hits & (pred == label)))
        fn = float(np.sum(hits & (pred != label)))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2.0 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        rows.append(
            {
                "label": label,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "support": int(np.sum(hits)),
            }
        )
    return rows


def macro_f1(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Unweighted mean of the per-class F1 scores."""
    rows = per_class_scores(y_true, y_pred)
    return float(np.mean([float(row["f1"]) for row in rows]))


def error_quantiles(y_true: ArrayLike, y_pred: ArrayLike) -> dict[str, float]:
    """Signed residual distribution ``pred - true`` for regression diagnostics.

    Guide section 5.3 asks for an error distribution on top of MAE/RMSE, which
    catches a model whose average error is small but whose tail is wide.
    """
    true, pred = _as_arrays(y_true, y_pred)
    residual = pred.astype(float) - true.astype(float)
    return {
        "err_mean": float(np.mean(residual)),
        "err_std": float(np.std(residual, ddof=1)) if residual.size > 1 else 0.0,
        "err_p05": float(np.percentile(residual, 5)),
        "err_p25": float(np.percentile(residual, 25)),
        "err_median": float(np.percentile(residual, 50)),
        "err_p75": float(np.percentile(residual, 75)),
        "err_p95": float(np.percentile(residual, 95)),
        "err_max_abs": float(np.max(np.abs(residual))),
    }


def binned_error(
    y_true: ArrayLike, y_pred: ArrayLike, n_bins: int = 10
) -> list[dict[str, object]]:
    """MAE / RMSE / bias grouped by predicted-value bin (equal-width bins)."""
    true, pred = _as_arrays(y_true, y_pred)
    true_f = true.astype(float)
    pred_f = pred.astype(float)
    if pred_f.min() == pred_f.max():
        return [
            {
                "bin_lo": float(pred_f.min()),
                "bin_hi": float(pred_f.max()),
                "n": int(pred_f.size),
                "mae": mae(true_f, pred_f),
                "rmse": rmse(true_f, pred_f),
                "bias": float(np.mean(pred_f - true_f)),
            }
        ]
    edges = np.linspace(pred_f.min(), pred_f.max(), n_bins + 1)
    rows: list[dict[str, object]] = []
    for index in range(n_bins):
        low, high = float(edges[index]), float(edges[index + 1])
        last = index == n_bins - 1
        mask = (pred_f >= low) & (pred_f <= high if last else pred_f < high)
        count = int(mask.sum())
        if count == 0:
            continue
        residual = pred_f[mask] - true_f[mask]
        rows.append(
            {
                "bin_lo": low,
                "bin_hi": high,
                "n": count,
                "mae": float(np.mean(np.abs(residual))),
                "rmse": float(np.sqrt(np.mean(residual**2))),
                "bias": float(np.mean(residual)),
            }
        )
    return rows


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
