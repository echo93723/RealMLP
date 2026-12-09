"""Unit tests for the estimator factory, including the optional E5 models."""

from __future__ import annotations

import pytest

from realmlp_repro.config import TrainSpec
from realmlp_repro.models import (
    DEFAULT_REGISTRY,
    MODEL_REGISTRY,
    _class_names,
    available_models,
    build_estimator,
)


def test_available_models_are_the_four_main_matrix_entries() -> None:
    """E5 additions must not leak into the main matrix listing."""
    assert set(available_models()) == {"realmlp", "xgb", "lgbm", "catboost"}


def test_default_registry_maps_to_library_default_interfaces() -> None:
    assert set(DEFAULT_REGISTRY) == {"xgb_default", "lgbm_default", "catboost_default"}
    for values in DEFAULT_REGISTRY.values():
        assert values["classification"].endswith("_D_Classifier")
        assert values["regression"].endswith("_D_Regressor")


def test_class_names_resolves_both_registries() -> None:
    assert _class_names("xgb") == MODEL_REGISTRY["xgb"]
    assert _class_names("catboost_default")["regression"] == "CatBoost_D_Regressor"


def test_class_names_rejects_unknown_model() -> None:
    with pytest.raises(ValueError, match="Unknown model"):
        _class_names("tabpfn")


def test_build_estimator_rejects_unsupported_task() -> None:
    with pytest.raises(ValueError, match="does not support task"):
        build_estimator("xgb", "clustering", 0, TrainSpec())
