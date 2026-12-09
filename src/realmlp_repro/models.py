"""Estimator factory.

Every model is created through pytabkit's tuned-default scikit-learn interface,
so all of them share preprocessing, budget and evaluation code. That is the
fairness condition the course guide asks for.
"""

from __future__ import annotations

import inspect
from collections.abc import Mapping
from typing import Any

from .config import TrainSpec
from .utils import configure_logging

LOGGER = configure_logging()

MODEL_REGISTRY: dict[str, dict[str, str]] = {
    "realmlp": {
        "classification": "RealMLP_TD_Classifier",
        "regression": "RealMLP_TD_Regressor",
    },
    "xgb": {"classification": "XGB_TD_Classifier", "regression": "XGB_TD_Regressor"},
    "lgbm": {
        "classification": "LGBM_TD_Classifier",
        "regression": "LGBM_TD_Regressor",
    },
    "catboost": {
        "classification": "CatBoost_TD_Classifier",
        "regression": "CatBoost_TD_Regressor",
    },
}


#: Library-default counterparts, used only by the optional E5 extension
#: (guide 7.2). ``pytabkit`` 1.8.0 ships no ``RealMLP_D_*`` class -- the
#: RealMLP interfaces are TD-only -- so E5 can only compare the three GBDTs.
DEFAULT_REGISTRY: dict[str, dict[str, str]] = {
    "xgb_default": {
        "classification": "XGB_D_Classifier",
        "regression": "XGB_D_Regressor",
    },
    "lgbm_default": {
        "classification": "LGBM_D_Classifier",
        "regression": "LGBM_D_Regressor",
    },
    "catboost_default": {
        "classification": "CatBoost_D_Classifier",
        "regression": "CatBoost_D_Regressor",
    },
}


def available_models() -> tuple[str, ...]:
    return tuple(MODEL_REGISTRY)


def _class_names(model: str) -> dict[str, str]:
    """Resolve both the main matrix and the E5 default-parameter models."""
    for registry in (MODEL_REGISTRY, DEFAULT_REGISTRY):
        if model in registry:
            return registry[model]
    known = sorted({*MODEL_REGISTRY, *DEFAULT_REGISTRY})
    raise ValueError(f"Unknown model {model!r}; choose from {known}")


def build_estimator(
    model: str,
    task: str,
    seed: int,
    train: TrainSpec,
    overrides: Mapping[str, Any] | None = None,
) -> Any:
    """Instantiate a model, passing only the kwargs its constructor accepts.

    ``overrides`` carries ablation settings (for example ``num_emb_type``) that
    the official interface already exposes, so no source code is patched.
    """
    try:
        class_name = _class_names(model)[task]
    except KeyError as exc:
        raise ValueError(f"Model {model!r} does not support task {task!r}") from exc

    import pytabkit

    estimator_class = getattr(pytabkit, class_name, None)
    if estimator_class is None:
        raise AttributeError(
            f"pytabkit does not expose {class_name!r}; check the installed version"
        )

    candidates: dict[str, Any] = {
        "device": train.device,
        "random_state": seed,
        "n_epochs": train.n_epochs,
        "batch_size": train.batch_size,
        "n_threads": train.n_threads,
        "verbosity": 0,
    }
    if overrides:
        candidates.update(dict(overrides))
    parameters = inspect.signature(estimator_class.__init__).parameters
    accepts_any_kwarg = any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD
        for parameter in parameters.values()
    )
    if accepts_any_kwarg:
        kwargs = dict(candidates)
    else:
        kwargs = {key: value for key, value in candidates.items() if key in parameters}
    dropped = sorted(set(candidates) - set(kwargs))
    if dropped:
        LOGGER.debug("%s ignores kwargs: %s", class_name, dropped)

    LOGGER.info("Building %s with %s", class_name, kwargs)
    return estimator_class(**kwargs)
