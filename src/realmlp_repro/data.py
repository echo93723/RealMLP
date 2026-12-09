"""Dataset loading, splitting and preprocessing.

Protocol follows the paper (Section 2.2 and Appendix C.3.3):

* datasets are the OpenML versions used by the Grinsztajn et al. benchmark,
* rows with missing numerical values are removed,
* missing categorical values become a separate category,
* each repeat draws a random 60/20/20 train/validation/test split.

Preprocessing statistics are computed on the training split only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.io.arff import loadarff
from sklearn.model_selection import train_test_split

from .config import DatasetSpec, SplitSpec
from .utils import configure_logging

LOGGER = configure_logging()

CATEGORICAL_FILL = "__missing__"
MISSING_MARKER = "?"
OPENML_API = "https://www.openml.org/api/v1/json/data/{data_id}"
OPENML_ARFF = "https://www.openml.org/data/v1/download/{file_id}/{name}.arff"


@dataclass(frozen=True)
class DatasetFrame:
    """A raw table plus the column to predict."""

    frame: pd.DataFrame
    target: str
    task: str


@dataclass(frozen=True)
class SplitFrames:
    """The three disjoint splits, already feature-ready.

    The row indices are kept alongside the frames so the exact partition can be
    written to disk (guide section 4.4: fixed split positions, not "recompute
    it from the same seed and hope the library never changes").
    """

    x_train: pd.DataFrame
    y_train: NDArray
    x_val: pd.DataFrame
    y_val: NDArray
    x_test: pd.DataFrame
    y_test: NDArray
    cat_cols: list[str]
    n_classes: int | None
    idx_train: NDArray | None = None
    idx_val: NDArray | None = None
    idx_test: NDArray | None = None


def _resolve_file_id(data_id: int) -> int:
    """Ask the OpenML API which raw file belongs to a dataset id."""
    with urlopen(OPENML_API.format(data_id=data_id), timeout=60) as response:
        payload = json.loads(response.read().decode("utf-8"))
    file_id = payload["data_set_description"].get("file_id")
    if not file_id:
        raise ValueError(f"OpenML dataset {data_id} has no downloadable file")
    return int(file_id)


def download_arff(spec: DatasetSpec, dest: Path) -> Path:
    """Download the dataset's original ARFF file, once."""
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    file_id = _resolve_file_id(spec.data_id)
    url = OPENML_ARFF.format(file_id=file_id, name=spec.name)
    LOGGER.info("Downloading %s from %s", spec.name, url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url, timeout=300) as response:
        dest.write_bytes(response.read())
    return dest


def read_arff(path: Path) -> pd.DataFrame:
    """Parse an ARFF file into a DataFrame with decoded category labels.

    ``scipy.io.arff`` is used on purpose: scikit-learn 1.9 raises on ARFF files
    whose nominal attributes are integers (``rename_categories`` receives ints),
    which is exactly the case for these benchmark datasets.
    """
    data, _meta = loadarff(str(path))
    frame = pd.DataFrame(data)
    for column in frame.columns:
        if frame[column].dtype == object:
            frame[column] = frame[column].map(
                lambda value: (
                    value.decode("utf-8") if isinstance(value, bytes) else value
                )
            )
            frame[column] = frame[column].replace(MISSING_MARKER, np.nan)
    return frame


def load_frame(spec: DatasetSpec, raw_dir: Path) -> DatasetFrame:
    """Load a dataset, preferring the cached CSV over a fresh download."""
    raw_dir = Path(raw_dir)
    cached_csv = raw_dir / f"{spec.name}.csv"
    if cached_csv.exists():
        LOGGER.info("Loading cached dataset from %s", cached_csv)
        frame = pd.read_csv(cached_csv)
    else:
        arff_path = download_arff(spec, raw_dir / f"{spec.name}.arff")
        frame = read_arff(arff_path)
        frame.to_csv(cached_csv, index=False)
        LOGGER.info("Cached parsed dataset at %s", cached_csv)

    if spec.target not in frame.columns:
        raise ValueError(
            f"Target column {spec.target!r} not found; columns are "
            f"{list(frame.columns)[:12]}"
        )
    LOGGER.info("Loaded %s with shape %s", spec.name, frame.shape)
    return DatasetFrame(frame=frame, target=spec.target, task=spec.task)


def drop_missing_numeric(frame: pd.DataFrame) -> pd.DataFrame:
    """Remove rows with missing numerical values, as the paper does."""
    numeric = frame.select_dtypes(include=[np.number])
    if numeric.empty:
        return frame
    complete = ~numeric.isna().any(axis=1)
    removed = int((~complete).sum())
    if removed:
        LOGGER.info("Removed %d rows with missing numerical values", removed)
    return frame.loc[complete].reset_index(drop=True)


def make_splits(
    n_rows: int, split: SplitSpec, seed: int, stratify: NDArray | None = None
) -> tuple[NDArray, NDArray, NDArray]:
    """Return disjoint train / validation / test indices (60/20/20 by default)."""
    indices = np.arange(n_rows)
    idx_train_val, idx_test = train_test_split(
        indices,
        test_size=split.test_size,
        random_state=seed,
        stratify=stratify,
    )
    inner_stratify = None if stratify is None else stratify[idx_train_val]
    val_fraction = split.val_size / (1.0 - split.test_size)
    idx_train, idx_val = train_test_split(
        idx_train_val,
        test_size=val_fraction,
        random_state=seed,
        stratify=inner_stratify,
    )
    return np.sort(idx_train), np.sort(idx_val), np.sort(idx_test)


def _encode_target(
    y_train: pd.Series, y_val: pd.Series, y_test: pd.Series, task: str
) -> tuple[NDArray, NDArray, NDArray, int | None]:
    if task == "regression":
        arrays = tuple(part.to_numpy(dtype=float) for part in (y_train, y_val, y_test))
        return (*arrays, None)
    labels = sorted(pd.unique(y_train).astype(str).tolist())
    mapping = {label: index for index, label in enumerate(labels)}
    encoded = tuple(
        np.array([mapping[str(value)] for value in part], dtype=int)
        for part in (y_train, y_val, y_test)
    )
    return (*encoded, len(labels))


def prepare_splits(dataset: DatasetFrame, split: SplitSpec, seed: int) -> SplitFrames:
    """Split the table and fit all preprocessing on the training rows only."""
    frame = drop_missing_numeric(dataset.frame)
    if len(frame) < 100:
        raise ValueError(f"Too few rows left after cleaning: {len(frame)}")

    stratify = None
    if dataset.task == "classification" and frame[dataset.target].nunique() <= 20:
        stratify = frame[dataset.target].astype(str).to_numpy()

    idx_train, idx_val, idx_test = make_splits(len(frame), split, seed, stratify)
    train, val, test = frame.iloc[idx_train], frame.iloc[idx_val], frame.iloc[idx_test]

    y_train, y_val, y_test, n_classes = _encode_target(
        train[dataset.target], val[dataset.target], test[dataset.target], dataset.task
    )
    x_train = train.drop(columns=[dataset.target]).copy()
    x_val = val.drop(columns=[dataset.target]).copy()
    x_test = test.drop(columns=[dataset.target]).copy()

    cat_cols = [
        column
        for column in x_train.columns
        if not pd.api.types.is_numeric_dtype(x_train[column])
    ]
    for part in (x_train, x_val, x_test):
        for column in cat_cols:
            part[column] = (
                part[column].astype("object").fillna(CATEGORICAL_FILL).astype(str)
            )

    LOGGER.info(
        "Split: train=%d val=%d test=%d features=%d categorical=%d classes=%s",
        len(x_train),
        len(x_val),
        len(x_test),
        x_train.shape[1],
        len(cat_cols),
        n_classes,
    )
    return SplitFrames(
        x_train=x_train,
        y_train=y_train,
        x_val=x_val,
        y_val=y_val,
        x_test=x_test,
        y_test=y_test,
        cat_cols=cat_cols,
        n_classes=n_classes,
        idx_train=idx_train,
        idx_val=idx_val,
        idx_test=idx_test,
    )


def save_split_indices(
    splits: SplitFrames, dest_dir: Path, dataset_name: str, seed: int
) -> Path:
    """Persist the row indices of one split as CSV.

    Guide section 4.4 asks the data card to name fixed split positions. Storing
    the indices makes the partition verifiable years later even if a
    scikit-learn upgrade changes ``train_test_split`` internals.
    """
    if splits.idx_train is None or splits.idx_val is None or splits.idx_test is None:
        raise ValueError(
            "SplitFrames carries no indices; rebuild it with prepare_splits()"
        )
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"{dataset_name}_s{seed}.csv"
    parts = [
        pd.DataFrame({"row_index": splits.idx_train, "split": "train"}),
        pd.DataFrame({"row_index": splits.idx_val, "split": "val"}),
        pd.DataFrame({"row_index": splits.idx_test, "split": "test"}),
    ]
    table = pd.concat(parts, ignore_index=True).sort_values("row_index")
    table.to_csv(path, index=False)
    LOGGER.info("Saved %d split indices to %s", len(table), path)
    return path
