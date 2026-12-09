"""Build the E5 table (TD vs library-default D) from the raw run records.

TD numbers come from the main matrix at the same split (seed 0, variant
``full``); the D numbers come from ``results/e5/raw/runs.csv``.  Nothing is
typed by hand, so the table can be rebuilt after any rerun.

Run ``python -m realmlp_repro.cli train --config configs/e5.yaml
--results-dir results/e5`` first.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_ORDER = ["xgb", "lgbm", "catboost"]
MODEL_LABEL = {"xgb": "XGB", "lgbm": "LGBM", "catboost": "CatBoost"}
TD_COLOR = "#c0504d"
D_COLOR = "#3b6ea5"


def error_of(row: dict[str, str]) -> float:
    """Classification error rate, or nRMSE for regression."""
    if row["task"] == "classification":
        return 1.0 - float(row["accuracy"])
    return float(row["nrmse"])


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_table(
    td_rows: list[dict[str, str]], d_rows: list[dict[str, str]], seed: int = 0
) -> list[dict[str, object]]:
    td = {
        (row["dataset"], row["model"]): row
        for row in td_rows
        if row["seed"] == str(seed)
        and row["variant"] == "full"
        and row["model"] in MODEL_ORDER
    }
    table: list[dict[str, object]] = []
    for row in d_rows:
        model = row["model"].removesuffix("_default")
        key = (row["dataset"], model)
        if key not in td:
            continue
        base = td[key]
        td_error = error_of(base)
        d_error = error_of(row)
        table.append(
            {
                "dataset": row["dataset"],
                "task": row["task"],
                "model": model,
                "seed": seed,
                "td_error": td_error,
                "d_error": d_error,
                "delta_d_minus_td": d_error - td_error,
                "relative_pct": (d_error - td_error) / td_error * 100.0,
                "td_time_s": float(base["train_time_s"]),
                "d_time_s": float(row["train_time_s"]),
                "td_better": d_error > td_error,
            }
        )
    table.sort(
        key=lambda item: (str(item["dataset"]), MODEL_ORDER.index(item["model"]))
    )
    return table


def write_csv(table: list[dict[str, object]], target: Path) -> None:
    fields = [
        "dataset",
        "task",
        "model",
        "seed",
        "td_error",
        "d_error",
        "delta_d_minus_td",
        "relative_pct",
        "td_time_s",
        "d_time_s",
        "td_better",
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


def write_markdown(table: list[dict[str, object]], target: Path) -> None:
    """Markdown block ready to paste into the report."""
    lines = [
        "| 数据集 | 模型 | TD 误差 | D 误差 | D − TD | 相对变化 | "
        "TD 耗时 (s) | D 耗时 (s) | TD 更优 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in table:
        lines.append(
            "| {dataset} | {model} | {td:.4f} | {d:.4f} | {delta:+.4f} | {rel:+.1f}% "
            "| {tt:.2f} | {dt:.2f} | {win} |".format(
                dataset=row["dataset"],
                model=MODEL_LABEL[str(row["model"])],
                td=float(row["td_error"]),
                d=float(row["d_error"]),
                delta=float(row["delta_d_minus_td"]),
                rel=float(row["relative_pct"]),
                tt=float(row["td_time_s"]),
                dt=float(row["d_time_s"]),
                win="是" if row["td_better"] else "否",
            )
        )
    better = sum(1 for row in table if row["td_better"])
    datasets = {str(row["dataset"]) for row in table}
    lines.append("")
    n_models = len({str(row["model"]) for row in table})
    lines.append(
        f"TD 更优：{better} / {len(table)} 个（数据集 × 模型）组合；"
        f"覆盖 {len(datasets)} 个数据集、{n_models} 个 GBDT。"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def plot(table: list[dict[str, object]], out_dir: Path) -> Path:
    datasets = sorted({str(row["dataset"]) for row in table})
    figure, axes = plt.subplots(
        1, len(datasets), figsize=(5.2 * len(datasets), 3.6), squeeze=False
    )
    width = 0.36
    for axis, dataset in zip(axes[0], datasets, strict=True):
        subset = {str(row["model"]): row for row in table if row["dataset"] == dataset}
        positions = list(range(len(MODEL_ORDER)))
        for offset, (key, color, label) in enumerate(
            [("td_error", TD_COLOR, "TD"), ("d_error", D_COLOR, "D")]
        ):
            values = [float(subset[name][key]) for name in MODEL_ORDER]
            axis.bar(
                [p + (offset - 0.5) * width for p in positions],
                values,
                width=width,
                color=color,
                label=label,
            )
            for position, value in zip(positions, values, strict=True):
                axis.text(
                    position + (offset - 0.5) * width,
                    value,
                    f"{value:.4f}",
                    ha="center",
                    va="bottom",
                    fontsize=7,
                )
        axis.set_xticks(positions)
        axis.set_xticklabels([MODEL_LABEL[name] for name in MODEL_ORDER], fontsize=9)
        axis.set_title(f"{dataset} (lower is better)")
        axis.set_ylabel("error (1 - accuracy or nRMSE)")
        axis.grid(axis="y", alpha=0.25)
        axis.set_axisbelow(True)
        axis.set_ylim(
            0,
            max(
                float(subset[name][key])
                for name in MODEL_ORDER
                for key in ("td_error", "d_error")
            )
            * 1.22,
        )
        axis.legend(frameon=False, fontsize=8, loc="upper right")
    figure.tight_layout()
    target = out_dir / "e5_td_vs_default.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=200)
    plt.close(figure)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--td-runs", type=Path, default=REPO_ROOT / "results/raw/runs.csv"
    )
    parser.add_argument(
        "--d-runs", type=Path, default=REPO_ROOT / "results/e5/raw/runs.csv"
    )
    parser.add_argument(
        "--table", type=Path, default=REPO_ROOT / "results/summary/e5_table.csv"
    )
    parser.add_argument(
        "--markdown", type=Path, default=REPO_ROOT / "results/summary/e5_table.md"
    )
    parser.add_argument("--figures", type=Path, default=REPO_ROOT / "results/figures")
    args = parser.parse_args()

    table = build_table(load(args.td_runs), load(args.d_runs))
    write_csv(table, args.table)
    write_markdown(table, args.markdown)
    figure = plot(table, args.figures)

    print(f"{'dataset':<15}{'model':<10}{'TD':>8}{'D':>8}{'delta':>9}{'rel%':>8}  win")
    for row in table:
        print(
            f"{row['dataset']:<15}{row['model']:<10}{row['td_error']:>8.4f}"
            f"{row['d_error']:>8.4f}{row['delta_d_minus_td']:>+9.4f}"
            f"{row['relative_pct']:>+8.1f}  {'TD' if row['td_better'] else 'D'}"
        )
    better = sum(1 for row in table if row["td_better"])
    print(f"\nTD better in {better}/{len(table)} combinations")
    print(f"table    -> {args.table}")
    print(f"markdown -> {args.markdown}")
    print(f"figure   -> {figure}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
