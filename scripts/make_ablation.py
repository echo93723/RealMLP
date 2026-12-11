"""Build the E4-b ablation table and figure from ``results/ablation/raw/runs.csv``.

Nothing is typed by hand: the table and the figure are both derived from the raw
run records.  The script also prints the paired comparison against the ``full``
variant, which is what the C2 judgement in ``docs/claim_evidence_map.md`` quotes.

Run ``python -m realmlp_repro.cli ablation`` first.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plot_style import MODEL_STYLE, apply_style  # noqa: E402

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


def plot(
    rows: list[dict[str, str]],
    table: list[dict[str, object]],
    out_dir: Path,
) -> Path:
    """Error along the removal chain, with the three splits drawn on top.

    A bar chart would need a truncated axis to make a 0.002-0.005 difference
    visible, which exaggerates it.  A line plus a min-max band keeps both the
    point estimate and the spread honest, and the three raw split points show
    that n = 3 is what it is.
    """
    datasets = sorted({str(row["dataset"]) for row in table})
    tasks = {str(row["dataset"]): str(row["task"]) for row in rows}
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(3.45 * len(datasets), 2.95), squeeze=False
    )
    color = MODEL_STYLE["realmlp"]["color"]
    for axis, dataset in zip(axes[0], datasets, strict=True):
        summary = {
            str(row["variant"]): row for row in table if str(row["dataset"]) == dataset
        }
        per_seed: dict[str, list[float]] = defaultdict(list)
        for row in rows:
            if str(row["dataset"]) != dataset:
                continue
            value = error_of(row)
            per_seed[str(row["variant"])].append(value)

        positions = list(range(len(VARIANT_ORDER)))
        means = [float(summary[name]["error_mean"]) for name in VARIANT_ORDER]
        stds = [float(summary[name]["error_std"]) for name in VARIANT_ORDER]

        axis.fill_between(
            positions,
            [m - s for m, s in zip(means, stds, strict=True)],
            [m + s for m, s in zip(means, stds, strict=True)],
            color=color,
            alpha=0.18,
            linewidth=0,
            zorder=1,
        )
        axis.plot(
            positions,
            means,
            color=color,
            marker="o",
            markersize=5.0,
            markerfacecolor="white",
            markeredgewidth=1.3,
            linewidth=1.7,
            zorder=3,
        )
        for name, values in per_seed.items():
            label_position = VARIANT_ORDER.index(name)
            axis.plot(
                [label_position] * len(values),
                values,
                linestyle="none",
                marker="o",
                markersize=2.6,
                color=color,
                alpha=0.55,
                zorder=2,
            )
        axis.axhline(
            means[0], color="#A0A0A0", linewidth=0.9, linestyle=(0, (4, 3)), zorder=0
        )
        for name, position, value in zip(VARIANT_ORDER, positions, means, strict=True):
            row = summary[name]
            if name == "full":
                text = f"{value:.4f}"
                axis.annotate(
                    text,
                    (position, value),
                    textcoords="offset points",
                    xytext=(0, 10),
                    ha="center",
                    fontsize=7.2,
                    color="#333333",
                )
                continue
            delta = float(row["delta_vs_full"])
            worse = f"{int(row['n_worse'])}/{int(row['n'])}"
            above = delta > 0
            axis.annotate(
                f"{delta:+.4f}\n({worse} worse)",
                (position, value),
                textcoords="offset points",
                xytext=(0, 10 if above else -12),
                ha="center",
                va="bottom" if above else "top",
                fontsize=7.0,
                color="#4A4A4A",
            )

        axis.set_xticks(positions)
        axis.set_xticklabels(
            [VARIANT_LABEL[name] for name in VARIANT_ORDER], fontsize=8.4
        )
        axis.set_xlim(-0.45, len(VARIANT_ORDER) - 0.55)
        title = {
            "bank-marketing": "(a) bank-marketing, classification",
            "cpu_act": "(b) cpu_act, regression",
        }.get(dataset, dataset)
        axis.set_title(title)
        axis.set_ylabel(
            "error (1 - accuracy)"
            if tasks.get(dataset) == "classification"
            else "nRMSE"
        )
        axis.margins(y=0.30)
    figure.tight_layout(w_pad=2.0)
    target = out_dir / "ablation_error.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target)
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

    apply_style()
    rows = load(args.runs)
    table = summarize(rows)
    write_table(table, args.table)
    figure = plot(rows, table, args.figures)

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
