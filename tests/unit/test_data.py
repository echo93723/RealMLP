"""Unit tests for splitting and preprocessing.

These use synthetic frames only, so they run without network access.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from realmlp_repro.config import SplitSpec
from realmlp_repro.data import (
    CATEGORICAL_FILL,
    DatasetFrame,
    drop_missing_numeric,
    make_splits,
    prepare_splits,
)


def _frame(n_rows: int = 200) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "num_a": rng.normal(size=n_rows),
            "num_b": rng.normal(size=n_rows),
            "cat": rng.choice(["x", "y", None], size=n_rows),
            "target": rng.integers(0, 2, size=n_rows),
        }
    )


def test_make_splits_is_disjoint_and_complete() -> None:
    split = SplitSpec(test_size=0.2, val_size=0.2)
    idx_train, idx_val, idx_test = make_splits(1000, split, seed=0)
    combined = np.concatenate([idx_train, idx_val, idx_test])
    assert len(combined) == 1000
    assert len(np.unique(combined)) == 1000
    assert len(idx_train) == pytest.approx(600, abs=5)
    assert len(idx_val) == pytest.approx(200, abs=5)
    assert len(idx_test) == pytest.approx(200, abs=5)


def test_splits_are_not_shared_between_different_seeds() -> None:
    split = SplitSpec()
    first, _, _ = make_splits(500, split, seed=0)
    second, _, _ = make_splits(500, split, seed=1)
    assert not np.array_equal(first, second)


def test_drop_missing_numeric_removes_only_numeric_nan() -> None:
    frame = _frame(50)
    frame.loc[0:4, "num_a"] = np.nan
    cleaned = drop_missing_numeric(frame)
    assert len(cleaned) == 45
    assert not cleaned["num_a"].isna().any()


def test_prepare_splits_encodes_categories_and_targets() -> None:
    dataset = DatasetFrame(frame=_frame(), target="target", task="classification")
    splits = prepare_splits(dataset, SplitSpec(), seed=0)
    assert splits.cat_cols == ["cat"]
    assert set(splits.x_train["cat"].unique()) <= {"x", "y", CATEGORICAL_FILL}
    assert splits.n_classes == 2
    assert set(np.unique(splits.y_train)) == {0, 1}


def test_prepare_splits_rejects_too_few_rows() -> None:
    dataset = DatasetFrame(frame=_frame(20), target="target", task="classification")
    with pytest.raises(ValueError, match="Too few rows"):
        prepare_splits(dataset, SplitSpec(), seed=0)


def test_train_rows_and_test_rows_do_not_overlap() -> None:
    dataset = DatasetFrame(frame=_frame(300), target="target", task="classification")
    splits = prepare_splits(dataset, SplitSpec(), seed=3)
    train_index = set(splits.x_train.index)
    test_index = set(splits.x_test.index)
    assert train_index.isdisjoint(test_index)
    assert len(train_index) + len(splits.x_val) + len(test_index) == 300
