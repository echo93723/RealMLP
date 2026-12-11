"""Generate the report figures from the summary tables and raw run records.

Every figure is rebuilt from ``results/summary`` or ``results/raw`` so no number
is typed by hand.  Run ``python -m realmlp_repro.cli summary`` first.

Two families of plots live here:

* ``main_error.png``  -- per-split error curves (one line per model), which show
  both the level and the split-to-split wobble.  A bar chart would hide the
  wobble and would need a truncated axis to make the GBDT differences visible.
* ``time_vs_error.png`` -- the accuracy/time plane of the original Figure 2,
  redrawn as a scatter with error bars and a "better" corner arrow.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter
from plot_style import (
    LINE_WIDTH,
    MARKER_SIZE,
    MODEL_LABELS,
    MODEL_ORDER,
    MODEL_STYLE,
    apply_style,
    better_arrow,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

# Where each model name is parked, in data coordinates, with a hairline leader
# to its point.  Three GBDTs sit inside 0.75-2.05 s on a log axis, so automatic
# offsets collide no matter what; these are layout choices, not data.
LABEL_POS = {
    "bank-marketing": {
        "lgbm": (0.52, 0.1930, "left"),
        "catboost": (1.70, 0.2016, "left"),
        "xgb": (2.70, 0.1986, "left"),
        "realmlp": (13.0, 0.2140, "left"),
    },
    "cpu_act": {
        "lgbm": (1.75, 0.1213, "center"),
        "xgb": (7.2, 0.1400, "left"),
        "catboost": (11.0, 0.1712, "left"),
        "realmlp": (17.0, 0.1210, "left"),
    },
}


def _split_errors(runs: pd.DataFrame) -> pd.DataFrame:
    """One row per (dataset, model, split) with a single comparable error."""
    frame = runs.copy()
    frame["error"] = frame.apply(
        lambda row: (
            1.0 - float(row["accuracy"])
            if row["task"] == "classification"
            else float(row["nrmse"])
        ),
        axis=1,
    )
    return frame


def plot_error_curves(runs: pd.DataFrame, out_dir: Path) -> Path:
    """Error of every model on each of the ten splits.

    The ten splits share one dataset, so the x axis is a split index and not an
    ordered quantity: the line is a reading aid that keeps one model's ten runs
    together, not an interpolation between them.
    """
    datasets = sorted(runs["dataset"].unique())
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(3.45 * len(datasets), 3.05), squeeze=False
    )
    titles = {
        "bank-marketing": "(a) bank-marketing, classification",
        "cpu_act": "(b) cpu_act, regression",
    }
    handles, labels = [], []
    for index, (axis, dataset) in enumerate(zip(axes[0], datasets, strict=True)):
        subset = runs[runs["dataset"] == dataset]
        for model in MODEL_ORDER:
            style = MODEL_STYLE[model]
            curve = subset[subset["model"] == model].sort_values("seed")
            if curve.empty:
                continue
            axis.plot(
                curve["seed"] + 1,
                curve["error"],
                color=style["color"],
                marker=style["marker"],
                markersize=MARKER_SIZE,
                linewidth=LINE_WIDTH,
                markerfacecolor="white",
                markeredgewidth=1.1,
                label=MODEL_LABELS[model],
                clip_on=False,
                zorder=3,
            )
        axis.set_title(titles.get(dataset, dataset))
        axis.set_xlabel("random split")
        axis.set_ylabel("error (1 - accuracy)" if index == 0 else "nRMSE")
        axis.set_xticks(range(1, 11))
        axis.set_xlim(0.4, 10.6)
        axis.margins(y=0.22)
        if index == 0:
            handles, labels = axis.get_legend_handles_labels()
    figure.legend(
        handles,
        labels,
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, -0.02),
        columnspacing=1.4,
        handletextpad=0.5,
    )
    figure.tight_layout(rect=(0, 0.09, 1, 1), w_pad=1.8)
    target = out_dir / "main_error.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target)
    plt.close(figure)
    return target


def plot_time_vs_error(main_table: pd.DataFrame, out_dir: Path) -> Path:
    """Reproduce the axes of Figure 2: error against CPU training time.

    RealMLP costs 40-100x the GBDT fits, so the x axis is logarithmic; the tick
    set is pinned to round values because the default log locator emits
    overlapping 2x10^3 style labels at this range.
    """
    datasets = sorted(main_table["dataset"].unique())
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(3.85 * len(datasets), 2.95), squeeze=False
    )
    titles = {
        "bank-marketing": "(a) bank-marketing, classification",
        "cpu_act": "(b) cpu_act, regression",
    }
    for axis, dataset in zip(axes[0], datasets, strict=True):
        subset = main_table[main_table["dataset"] == dataset]
        for _, row in subset.iterrows():
            style = MODEL_STYLE[str(row["model"])]
            axis.errorbar(
                float(row["train_time_s_mean"]),
                float(row["error_mean"]),
                yerr=float(row["error_std"]),
                fmt=style["marker"],
                color=style["color"],
                markeredgecolor=style["color"],
                markerfacecolor="white",
                markeredgewidth=1.2,
                markersize=MARKER_SIZE + 1.4,
                elinewidth=0.9,
                capsize=2.6,
                zorder=3,
            )
            anchor = LABEL_POS[dataset][str(row["model"])]
            axis.annotate(
                MODEL_LABELS[str(row["model"])],
                xy=(float(row["train_time_s_mean"]), float(row["error_mean"])),
                xytext=(anchor[0], anchor[1]),
                textcoords="data",
                ha=anchor[2],
                va="center",
                fontsize=7.0,
                color="#333333",
                arrowprops={
                    "arrowstyle": "-",
                    "color": "#B4B4B4",
                    "linewidth": 0.6,
                    "shrinkA": 1,
                    "shrinkB": 4,
                },
            )
        axis.set_title(titles.get(dataset, dataset))
        axis.set_xlabel("training time per fit [s, CPU]")
        axis.set_ylabel("error (lower is better)")
        axis.set_xscale("log")
        axis.set_xlim(0.45, 320)
        axis.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20, 50, 100]))
        axis.xaxis.set_major_formatter(ScalarFormatter())
        axis.xaxis.set_minor_formatter(NullFormatter())
        axis.margins(y=0.26)
        axis.grid(True, which="major", axis="x")
        if dataset == "cpu_act":
            better_arrow(axis)
    figure.tight_layout(w_pad=3.2)
    target = out_dir / "time_vs_error.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target)
    plt.close(figure)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Build report figures from summaries.")
    parser.add_argument(
        "--summary-dir", type=Path, default=REPO_ROOT / "results" / "summary"
    )
    parser.add_argument("--runs", type=Path, default=REPO_ROOT / "results/raw/runs.csv")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "figures")
    args = parser.parse_args()

    main_path = args.summary_dir / "main_table.csv"
    if not main_path.exists():
        raise FileNotFoundError(
            f"{main_path} not found; run `python -m realmlp_repro.cli summary` first"
        )
    apply_style()
    main_table = pd.read_csv(main_path)
    args.out.mkdir(parents=True, exist_ok=True)

    written = [plot_time_vs_error(main_table, args.out)]
    if args.runs.exists():
        written.insert(
            0, plot_error_curves(_split_errors(pd.read_csv(args.runs)), args.out)
        )
    else:
        print(f"skip per-split curves: {args.runs} not found")

    for path in written:
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
