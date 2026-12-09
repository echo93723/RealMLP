"""Typed access to the versioned experiment configuration."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

VALID_TASKS = ("classification", "regression")


@dataclass(frozen=True)
class DatasetSpec:
    """One dataset entry: an OpenML data id plus the column to predict."""

    name: str
    data_id: int
    task: str
    target: str

    def __post_init__(self) -> None:
        if self.task not in VALID_TASKS:
            raise ValueError(f"Unsupported task: {self.task!r}")
        if not self.name:
            raise ValueError("Dataset name must not be empty")
        if int(self.data_id) <= 0:
            raise ValueError(
                f"data_id must be a positive OpenML id, got {self.data_id}"
            )


@dataclass(frozen=True)
class SplitSpec:
    """How the raw table is split into train / validation / test."""

    test_size: float = 0.2
    val_size: float = 0.2

    def __post_init__(self) -> None:
        for value in (self.test_size, self.val_size):
            if not 0.0 < value < 1.0:
                raise ValueError(f"Split fractions must be in (0, 1), got {value}")
        if self.test_size + self.val_size >= 1.0:
            raise ValueError("test_size + val_size must stay below 1.0")


@dataclass(frozen=True)
class TrainSpec:
    """Training budget shared by every model, so comparisons stay fair."""

    n_epochs: int = 256
    batch_size: int = 256
    device: str = "cpu"
    n_threads: int = 14


@dataclass(frozen=True)
class ExperimentConfig:
    """Full description of one experiment matrix."""

    name: str
    seeds: tuple[int, ...]
    split: SplitSpec
    train: TrainSpec
    datasets: tuple[DatasetSpec, ...]
    models: tuple[str, ...]
    output_dir: Path = field(default_factory=lambda: Path("results"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "seeds": list(self.seeds),
            "split": {
                "test_size": self.split.test_size,
                "val_size": self.split.val_size,
            },
            "train": {
                "n_epochs": self.train.n_epochs,
                "batch_size": self.train.batch_size,
                "device": self.train.device,
                "n_threads": self.train.n_threads,
            },
            "datasets": [
                {
                    "name": d.name,
                    "data_id": d.data_id,
                    "task": d.task,
                    "target": d.target,
                }
                for d in self.datasets
            ],
            "models": list(self.models),
            "output_dir": str(self.output_dir),
        }

    def fingerprint(self) -> str:
        """Stable hash of the config, stored next to every run."""
        payload = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]

    def dataset(self, name: str) -> DatasetSpec:
        for spec in self.datasets:
            if spec.name == name:
                return spec
        raise KeyError(f"Dataset {name!r} is not part of config {self.name!r}")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ExperimentConfig:
        if "name" not in payload:
            raise ValueError("Config must define a 'name'")
        seeds = tuple(int(seed) for seed in payload.get("seeds", (0,)))
        if not seeds:
            raise ValueError("Config must define at least one seed")

        split = SplitSpec(**payload.get("split", {}))
        train = TrainSpec(**payload.get("train", {}))

        datasets = tuple(
            DatasetSpec(
                name=item["name"],
                data_id=int(item["data_id"]),
                task=item["task"],
                target=item["target"],
            )
            for item in payload.get("datasets", ())
        )
        if not datasets:
            raise ValueError("Config must define at least one dataset")

        models = tuple(payload.get("models", ()))
        if not models:
            raise ValueError("Config must define at least one model")

        return cls(
            name=str(payload["name"]),
            seeds=seeds,
            split=split,
            train=train,
            datasets=datasets,
            models=models,
            output_dir=Path(payload.get("output_dir", "results")),
        )

    @classmethod
    def from_file(cls, path: Path) -> ExperimentConfig:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")
        with path.open("r", encoding="utf-8") as handle:
            payload = yaml.safe_load(handle) or {}
        if not isinstance(payload, dict):
            raise ValueError(f"Config root must be a mapping, got {type(payload)}")
        return cls.from_dict(payload)
