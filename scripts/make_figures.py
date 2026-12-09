"""Generate the report figures from the summary tables.

Every figure is rebuilt from ``results/summary`` so no number is typed by hand.
Run ``python -m realmlp_repro.cli summary`` first.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter

REPO_ROOT = Path(__file__).resolve().parents[1]
BAR_COLOR = "#3b6ea5"
ACCENT_COLOR = "#c0504d"


def plot_error_bars(main_table: pd.DataFrame, out_dir: Path) -> Path:
    """Error per dataset with the standard deviation across splits."""
    datasets = sorted(main_table["dataset"].unique())
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(5.2 * len(datasets), 3.8), squeeze=False
    )
    for axis, dataset in zip(axes[0], datasets, strict=True):
        subset = main_table[main_table["dataset"] == dataset].sort_values("error_mean")
        axis.bar(
            subset["model"],
            subset["error_mean"],
            yerr=subset["error_std"],
            capsize=4,
            color=BAR_COLOR,
        )
        axis.set_title(f"{dataset} (lower is better)")
        axis.set_ylabel("error (1 - accuracy or nRMSE)")
        axis.tick_params(axis="x", rotation=20)
        for position, (value, std) in enumerate(
            zip(subset["error_mean"], subset["error_std"], strict=True)
        ):
            axis.text(
                position,
                value + std,
                f"{value:.4f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )
        axis.margins(y=0.18)
    figure.tight_layout()
    target = out_dir / "main_error.png"
    figure.savefig(target, dpi=200)
    plt.close(figure)
    return target


def plot_time_vs_error(main_table: pd.DataFrame, out_dir: Path) -> Path:
    """Reproduce the axes of Figure 2: error against CPU training time.

    RealMLP costs 40-100x the GBDT fits, so the x axis is logarithmic; the
    tick set is pinned to round values because the default log locator emits
    overlapping 2x10^3 style labels at this range.
    """
    datasets = sorted(main_table["dataset"].unique())
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(5.8 * len(datasets), 3.8), squeeze=False
    )
    for axis, dataset in zip(axes[0], datasets, strict=True):
        subset = main_table[main_table["dataset"] == dataset].sort_values(
            "train_time_s_mean"
        )
        axis.scatter(
            subset["train_time_s_mean"],
            subset["error_mean"],
            color=ACCENT_COLOR,
            s=36,
        )
        for index, (_, row) in enumerate(subset.iterrows()):
            above = index % 2 == 0
            axis.annotate(
                row["model"],
                (row["train_time_s_mean"], row["error_mean"]),
                textcoords="offset points",
                xytext=(7, 6 if above else -10),
                va="bottom" if above else "top",
                fontsize=8,
            )
        axis.set_title(dataset)
        axis.set_xlabel("training time per fit [s, CPU]")
        axis.set_ylabel("error (lower is better)")
        axis.set_xscale("log")
        axis.set_xlim(0.4, 200)
        axis.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20, 50, 100]))
        axis.xaxis.set_major_formatter(ScalarFormatter())
        axis.xaxis.set_minor_formatter(NullFormatter())
        axis.margins(y=0.22)
    figure.tight_layout()
    target = out_dir / "time_vs_error.png"
    figure.savefig(target, dpi=200)
    plt.close(figure)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Build report figures from summaries.")
    parser.add_argument(
        "--summary-dir", type=Path, default=REPO_ROOT / "results" / "summary"
    )
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "figures")
    args = parser.parse_args()

    main_path = args.summary_dir / "main_table.csv"
    if not main_path.exists():
        raise FileNotFoundError(
            f"{main_path} not found; run `python -m realmlp_repro.cli summary` first"
        )
    main_table = pd.read_csv(main_path)
    args.out.mkdir(parents=True, exist_ok=True)

    for path in (
        plot_error_bars(main_table, args.out),
        plot_time_vs_error(main_table, args.out),
    ):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
