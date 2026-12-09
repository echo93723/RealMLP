"""Unit tests for configuration parsing and provenance."""

from __future__ import annotations

from pathlib import Path

import pytest

from realmlp_repro.config import ExperimentConfig


def _payload() -> dict:
    return {
        "name": "unit-test",
        "seeds": [0, 1, 2],
        "split": {"test_size": 0.2, "val_size": 0.2},
        "train": {"n_epochs": 8, "batch_size": 64, "n_threads": 2},
        "datasets": [
            {
                "name": "bank-marketing",
                "data_id": 44126,
                "task": "classification",
                "target": "Class",
            }
        ],
        "models": ["realmlp"],
    }


def test_from_dict_reads_every_field() -> None:
    config = ExperimentConfig.from_dict(_payload())
    assert config.seeds == (0, 1, 2)
    assert config.train.n_epochs == 8
    assert config.datasets[0].data_id == 44126


def test_fingerprint_is_stable_and_sensitive_to_changes() -> None:
    config = ExperimentConfig.from_dict(_payload())
    same = ExperimentConfig.from_dict(_payload())
    changed = _payload()
    changed["train"]["n_epochs"] = 16

    assert config.fingerprint() == same.fingerprint()
    assert config.fingerprint() != ExperimentConfig.from_dict(changed).fingerprint()


def test_dataset_lookup_rejects_unknown_name() -> None:
    config = ExperimentConfig.from_dict(_payload())
    with pytest.raises(KeyError):
        config.dataset("does-not-exist")


def test_empty_models_are_rejected() -> None:
    payload = _payload()
    payload["models"] = []
    with pytest.raises(ValueError, match="at least one model"):
        ExperimentConfig.from_dict(payload)


def test_invalid_task_is_rejected() -> None:
    payload = _payload()
    payload["datasets"][0]["task"] = "clustering"
    with pytest.raises(ValueError, match="Unsupported task"):
        ExperimentConfig.from_dict(payload)


def test_from_file_roundtrip(tmp_path: Path) -> None:
    config = ExperimentConfig.from_dict(_payload())
    path = tmp_path / "config.yaml"
    path.write_text(
        "name: unit-test\n"
        "seeds: [0]\n"
        "datasets:\n"
        "  - name: bank-marketing\n"
        "    data_id: 44126\n"
        "    task: classification\n"
        "    target: Class\n"
        "models: [realmlp]\n",
        encoding="utf-8",
    )
    loaded = ExperimentConfig.from_file(path)
    assert loaded.name == config.name
    assert loaded.seeds == (0,)


def test_missing_config_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        ExperimentConfig.from_file(tmp_path / "absent.yaml")
