"""Unit tests for the metric definitions used in the report."""

from __future__ import annotations

import numpy as np
import pytest

from realmlp_repro.metrics import (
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
    sgm,
)


def test_accuracy_returns_one_for_identical_labels() -> None:
    labels = np.array([0, 1, 1])
    assert accuracy(labels, labels) == pytest.approx(1.0)


def test_accuracy_rejects_different_lengths() -> None:
    with pytest.raises(ValueError, match="same length"):
        accuracy(np.array([0, 1]), np.array([0]))


def test_accuracy_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="empty"):
        accuracy(np.array([]), np.array([]))


def test_rmse_matches_hand_computation() -> None:
    # errors 3 and 4 -> mean squared error 12.5
    assert rmse([0.0, 0.0], [3.0, 4.0]) == pytest.approx(np.sqrt(12.5))


def test_mae_matches_hand_computation() -> None:
    assert mae([1.0, 2.0], [2.0, 4.0]) == pytest.approx(1.5)


def test_r2_is_one_for_perfect_prediction() -> None:
    values = np.array([1.0, 2.0, 3.0])
    assert r2(values, values) == pytest.approx(1.0)


def test_nrmse_is_zero_for_perfect_prediction() -> None:
    values = np.array([1.0, 2.0, 3.0])
    assert nrmse(values, values) == pytest.approx(0.0)


def test_sgm_matches_the_paper_definition() -> None:
    errors = [0.2, 0.4]
    expected = np.exp(np.mean(np.log(np.array(errors) + 0.01))) - 0.01
    assert sgm(errors) == pytest.approx(expected)


def test_sgm_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="at least one"):
        sgm([])


def test_log_loss_matches_hand_computation() -> None:
    y_true = np.array([0, 1])
    proba = np.array([[0.9, 0.1], [0.2, 0.8]])
    expected = -np.mean([np.log(0.9), np.log(0.8)])
    assert log_loss(y_true, proba) == pytest.approx(expected)


def test_confusion_matrix_counts_true_on_rows_and_predicted_on_columns() -> None:
    truth = np.array([0, 0, 0, 1, 1])
    pred = np.array([0, 0, 1, 1, 1])
    matrix = confusion_matrix(truth, pred)
    assert matrix.tolist() == [[2, 1], [0, 2]]


def test_confusion_matrix_pads_to_the_declared_class_count() -> None:
    matrix = confusion_matrix(np.array([0, 0]), np.array([0, 0]), n_classes=3)
    assert matrix.shape == (3, 3)
    assert int(matrix.sum()) == 2


def test_per_class_scores_match_hand_computation() -> None:
    truth = np.array([0, 0, 1, 1])
    pred = np.array([0, 1, 1, 1])
    rows = per_class_scores(truth, pred)
    negatives = rows[0]
    assert negatives["label"] == 0
    assert negatives["precision"] == pytest.approx(1.0)
    assert negatives["recall"] == pytest.approx(0.5)
    assert negatives["support"] == 2


def test_macro_f1_is_the_unweighted_mean_of_per_class_f1() -> None:
    truth = np.array([0, 0, 1, 1])
    pred = np.array([0, 1, 1, 1])
    expected = np.mean([float(row["f1"]) for row in per_class_scores(truth, pred)])
    assert macro_f1(truth, pred) == pytest.approx(expected)


def test_error_quantiles_report_signed_residuals() -> None:
    stats = error_quantiles([1.0, 2.0, 3.0], [1.5, 2.0, 2.0])
    assert stats["err_median"] == pytest.approx(0.0)
    assert stats["err_max_abs"] == pytest.approx(1.0)
    assert stats["err_mean"] == pytest.approx((0.5 + 0.0 - 1.0) / 3)


def test_binned_error_keeps_every_row() -> None:
    rng = np.random.default_rng(0)
    truth = rng.normal(size=200)
    pred = truth + rng.normal(scale=0.1, size=200)
    rows = binned_error(truth, pred, n_bins=5)
    assert sum(int(row["n"]) for row in rows) == 200
    assert all(float(row["mae"]) >= 0.0 for row in rows)


def test_binned_error_handles_a_constant_prediction() -> None:
    rows = binned_error([1.0, 2.0, 3.0], np.full(3, 2.0))
    assert len(rows) == 1
    assert rows[0]["n"] == 3
