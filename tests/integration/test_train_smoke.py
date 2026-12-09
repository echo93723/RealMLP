"""End-to-end smoke test: build a real estimator and fit it on a tiny table.

Marked ``integration`` because it needs torch and pytabkit installed. It stays
small enough to run in CI (a few seconds, no network, no dataset download).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from realmlp_repro.config import TrainSpec
from realmlp_repro.models import available_models, build_estimator


@pytest.mark.integration
def test_registry_exposes_the_four_compared_models() -> None:
    assert set(available_models()) == {"realmlp", "xgb", "lgbm", "catboost"}


@pytest.mark.integration
@pytest.mark.parametrize("model", ["realmlp", "lgbm"])
def test_model_fits_tiny_synthetic_classification(model: str) -> None:
    rng = np.random.default_rng(0)
    features = pd.DataFrame(rng.normal(size=(150, 4)), columns=["a", "b", "c", "d"])
    labels = (features["a"] + features["b"] > 0).astype(int).to_numpy()

    train_spec = TrainSpec(n_epochs=2, batch_size=32, n_threads=2, device="cpu")
    estimator = build_estimator(model, "classification", seed=0, train=train_spec)
    estimator.fit(features.iloc[:120], labels[:120])

    predictions = estimator.predict(features.iloc[:120])
    assert len(predictions) == 120


@pytest.mark.integration
def test_model_fits_tiny_synthetic_regression() -> None:
    rng = np.random.default_rng(0)
    features = pd.DataFrame(rng.normal(size=(120, 3)), columns=["a", "b", "c"])
    targets = (features["a"] * 2.0 + features["b"]).to_numpy()

    train_spec = TrainSpec(n_epochs=2, batch_size=32, n_threads=2, device="cpu")
    estimator = build_estimator("realmlp", "regression", seed=0, train=train_spec)
    estimator.fit(features.iloc[:90], targets[:90])

    predictions = estimator.predict(features.iloc[:90])
    assert len(predictions) == 90
