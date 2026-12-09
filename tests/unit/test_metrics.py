"""Unit tests for the metric definitions used in the report."""

from __future__ import annotations

import numpy as np
import pytest

from realmlp_repro.metrics import accuracy, log_loss, mae, nrmse, r2, rmse, sgm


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
