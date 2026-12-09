"""Build the E4-b ablation table and figure from ``results/ablation/raw/runs.csv``.

Nothing is typed by hand: the table and the figure are both derived from the raw
run records.  The script also prints the paired comparison against the ``full``
variant, which is what the C2 judgement in ``docs/claim_evidence_map.md`` quotes.

Run ``python -m realmlp_repro.cli ablation`` first.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import matplotlib.pyplot as plt

REPO_ROOT = Path(__file__).resolve().parents[1]
VARIANT_ORDER = ["full", "no_num_emb", "no_scale_layer"]
VARIANT_LABEL = {
    "full": "full",
    "no_num_emb": "w/o PBLD",
    "no_scale_layer": "w/o scale layer",
}
BAR_COLOR = "#3b6ea5"
ACCENT_COLOR = "#c0504d"


def error_of(row: dict[str, str]) -> float:
    """Classification error rate, or nRMSE for regression."""
    if row["task"] == "classification":
        return 1.0 - float(row["accuracy"])
    return float(row["nrmse"])


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def summarize(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str], list[tuple[str, float]]] = defaultdict(list)
    for row in rows:
        grouped[(row["dataset"], row["variant"])].append((row["seed"], error_of(row)))

    table: list[dict[str, object]] = []
    for (dataset, variant), pairs in sorted(grouped.items()):
        values = [value for _, value in pairs]
        full = dict(grouped[(dataset, "full")])
        deltas = [value - full[seed] for seed, value in pairs if seed in full]
        table.append(
            {
                "dataset": dataset,
                "variant": variant,
                "n": len(values),
                "error_mean": mean(values),
                "error_std": stdev(values) if len(values) > 1 else 0.0,
                "delta_vs_full": mean(deltas) if deltas else 0.0,
                "delta_std": stdev(deltas) if len(deltas) > 1 else 0.0,
                "n_worse": sum(1 for value in deltas if value > 0),
            }
        )
    return table


def write_table(table: list[dict[str, object]], target: Path) -> None:
    fields = [
        "dataset",
        "variant",
        "n",
        "error_mean",
        "error_std",
        "delta_vs_full",
        "delta_std",
        "n_worse",
    ]
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in table:
            writer.writerow(
                {
                    key: (f"{value:.6f}" if isinstance(value, float) else value)
                    for key, value in row.items()
                }
            )


def plot(table: list[dict[str, object]], out_dir: Path) -> Path:
    """Point estimates with error bars.

    Bars would encode the value by length, and the differences here (0.002-0.005)
    are far too small for a zero-based bar chart to show; truncating the axis of a
    bar chart would exaggerate them.  Points carry no length encoding, so the
    zoomed axis stays honest.
    """
    datasets = sorted({str(row["dataset"]) for row in table})
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(5.4 * len(datasets), 4.0), squeeze=False
    )
    for axis, dataset in zip(axes[0], datasets, strict=True):
        subset = {
            str(row["variant"]): row for row in table if row["dataset"] == dataset
        }
        for position, name in enumerate(VARIANT_ORDER):
            row = subset[name]
            value = float(row["error_mean"])
            std = float(row["error_std"])
            color = ACCENT_COLOR if name == "full" else BAR_COLOR
            axis.errorbar(
                position,
                value,
                yerr=std,
                fmt="o",
                color=color,
                markersize=8,
                capsize=5,
                linewidth=1.4,
            )
            axis.text(
                position,
                value + std,
                f"{value:.4f}",
                ha="center",
                va="bottom",
                fontsize=8,
                color=color,
            )
            if name != "full":
                delta = float(row["delta_vs_full"])
                worse = f"{int(row['n_worse'])}/{int(row['n'])} worse"
                axis.text(
                    position,
                    0.02,
                    f"delta {delta:+.4f}\n({worse})",
                    transform=axis.get_xaxis_transform(),
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    color=color,
                )
        axis.set_xticks(range(len(VARIANT_ORDER)))
        axis.set_xticklabels(
            [VARIANT_LABEL[name] for name in VARIANT_ORDER], fontsize=9
        )
        axis.set_xlim(-0.6, len(VARIANT_ORDER) - 0.4)
        axis.set_title(f"{dataset} (lower is better)")
        axis.set_ylabel("error (1 - accuracy or nRMSE)")
        axis.grid(axis="y", alpha=0.25)
        axis.set_axisbelow(True)
        axis.margins(y=0.28)
    figure.tight_layout()
    target = out_dir / "ablation_error.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=200)
    plt.close(figure)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs", type=Path, default=REPO_ROOT / "results/ablation/raw/runs.csv"
    )
    parser.add_argument(
        "--table", type=Path, default=REPO_ROOT / "results/summary/ablation_table.csv"
    )
    parser.add_argument("--figures", type=Path, default=REPO_ROOT / "results/figures")
    args = parser.parse_args()

    rows = load(args.runs)
    table = summarize(rows)
    write_table(table, args.table)
    figure = plot(table, args.figures)

    print(
        f"{'dataset':<15}{'variant':<16}{'n':>2}  {'mean':>8} {'std':>7} "
        f"{'d_full':>8} {'n_worse':>7}"
    )
    for row in table:
        print(
            f"{row['dataset']:<15}{row['variant']:<16}{row['n']:>2}  "
            f"{row['error_mean']:>8.4f} {row['error_std']:>7.4f} "
            f"{row['delta_vs_full']:>+8.4f} {row['n_worse']:>4}/{row['n']:<2}"
        )
    print(f"\ntable  -> {args.table}")
    print(f"figure -> {figure}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
