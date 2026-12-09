"""Line up the paper's archived per-dataset scores with this reproduction.

Inputs
------
``results/summary/paper_reference.csv``  written by ``extract_paper_reference.py``
``results/summary/main_table.csv``       the 10-split main matrix
``results/summary/e5_table.csv``         the TD-vs-default extension (1 split)

Outputs
-------
``results/summary/paper_vs_repro.csv``   machine-readable comparison
``results/summary/paper_vs_repro.md``    the table that section 6.2 quotes

Both sides are already expressed as error rate (classification) / nRMSE
(regression), so the difference is a plain subtraction.  The two sides use
different split protocols (see ``docs/differences.md``); the markdown states
that explicitly instead of hiding it behind a number.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_ORDER = ["realmlp", "xgb", "lgbm", "catboost"]
MODEL_LABEL = {
    "realmlp": "RealMLP-TD",
    "xgb": "XGB-TD",
    "lgbm": "LGBM-TD",
    "catboost": "CatBoost-TD",
}
DATASET_LABEL = {
    "bank-marketing": "bank-marketing（二分类，错误率）",
    "cpu_act": "cpu_act（回归，nRMSE）",
}
# Baseline that the paper's claim C1 compares against: the best GBDT.
COLUMNS = [
    "dataset",
    "task",
    "model",
    "paper_value",
    "paper_std",
    "paper_n_splits",
    "repro_value",
    "repro_std",
    "repro_n_splits",
    "abs_diff",
    "rel_pct",
    "direction",
    "rank_paper",
    "rank_repro",
    "rank_same",
]


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _task_of(row: dict[str, str]) -> str:
    return "classification" if row["metric_converted"] == "error" else "regression"


def _direction(diff: float) -> str:
    if abs(diff) < 5e-4:
        return "一致"
    return "复现更优" if diff < 0 else "复现更差"


def _find(
    rows: list[dict[str, str]], dataset: str, model: str, variant: str
) -> dict[str, str] | None:
    """First row matching a (dataset, model, variant) triple."""
    return next(
        (
            row
            for row in rows
            if row["dataset"] == dataset
            and row["model"] == model
            and row["variant"] == variant
        ),
        None,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--summary-dir",
        type=Path,
        default=REPO_ROOT / "results" / "summary",
    )
    args = parser.parse_args()
    summary = args.summary_dir

    paper = [
        row for row in load(summary / "paper_reference.csv") if row["variant"] == "TD"
    ]
    main_rows = load(summary / "main_table.csv")
    e5_rows = load(summary / "e5_table.csv")

    repro: dict[tuple[str, str], dict[str, str]] = {
        (row["dataset"], row["model"]): row
        for row in main_rows
        if row["variant"] == "full"
    }

    comparison: list[dict[str, object]] = []
    for row in paper:
        key = (row["dataset"], row["model"])
        if key not in repro:
            continue
        reproduced = repro[key]
        paper_value = float(row["value_mean"])
        repro_value = float(reproduced["error_mean"])
        diff = repro_value - paper_value
        comparison.append(
            {
                "dataset": row["dataset"],
                "task": _task_of(row),
                "model": row["model"],
                "paper_value": paper_value,
                "paper_std": float(row["value_std"]),
                "paper_n_splits": int(row["n_splits"]),
                "repro_value": repro_value,
                "repro_std": float(reproduced["error_std"]),
                "repro_n_splits": int(reproduced["n_splits"]),
                "abs_diff": diff,
                "rel_pct": 100.0 * diff / paper_value if paper_value else 0.0,
                "direction": _direction(diff),
            }
        )

    # Rank within each dataset so that a shift in ordering is visible.
    for dataset in {row["dataset"] for row in comparison}:
        block = [row for row in comparison if row["dataset"] == dataset]
        by_paper = sorted(block, key=lambda item: float(item["paper_value"]))
        by_repro = sorted(block, key=lambda item: float(item["repro_value"]))
        paper_rank = {row["model"]: index + 1 for index, row in enumerate(by_paper)}
        repro_rank = {row["model"]: index + 1 for index, row in enumerate(by_repro)}
        for row in block:
            row["rank_paper"] = paper_rank[row["model"]]
            row["rank_repro"] = repro_rank[row["model"]]
            row["rank_same"] = paper_rank[row["model"]] == repro_rank[row["model"]]

    comparison.sort(
        key=lambda row: (row["dataset"], MODEL_ORDER.index(str(row["model"])))
    )

    target_csv = summary / "paper_vs_repro.csv"
    with target_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in comparison:
            writer.writerow({key: row.get(key, "") for key in COLUMNS})

    # --- markdown ---
    lines: list[str] = []
    lines.append("# 原文归档数值与本复现的逐项对照（指导书 6.2）")
    lines.append("")
    lines.append("> 原文侧：`data/external/grinsztajn_results.csv.gz`")
    lines.append("> （DaRUS doi:10.18419/DARUS-4555，datafile 321928）中 `sweep_name`")
    lines.append("> 以 `_default_0` 结尾的行——即作者用 TD 默认配置")
    lines.append("> 直接评估的结果，每个数据集 3 个划分。分类存 accuracy、回归存 R²；")
    lines.append("> 本表已统一换算为 `error = 1 − accuracy` 与 `nRMSE = √(1 − R²)`。")
    lines.append("> 复现侧：`results/summary/main_table.csv`，10 个划分。")
    lines.append("")

    for dataset in ["bank-marketing", "cpu_act"]:
        block = [row for row in comparison if row["dataset"] == dataset]
        if not block:
            continue
        lines.append(f"## {DATASET_LABEL.get(dataset, dataset)}")
        lines.append("")
        lines.append(
            "| 模型 | 原文（3 划分） | 复现（10 划分） | 绝对差（复现−原文） "
            "| 相对差 | 原文排名 | 复现排名 |"
        )
        lines.append("|---|---|---|---|---|---|---|")
        for row in block:
            lines.append(
                f"| {MODEL_LABEL.get(str(row['model']), row['model'])} | "
                f"{float(row['paper_value']):.4f} ± {float(row['paper_std']):.4f} | "
                f"{float(row['repro_value']):.4f} ± {float(row['repro_std']):.4f} | "
                f"{float(row['abs_diff']):+.4f} | "
                f"{float(row['rel_pct']):+.1f} % | "
                f"{row['rank_paper']} | {row['rank_repro']} |"
            )
        same = sum(1 for row in block if row["rank_same"])
        lines.append("")
        lines.append(f"> 排序一致：{same}/{len(block)}。")
        lines.append("")

    # --- TD vs D ---
    lines.append("## 三、TD 与库默认（D）的方向核对")
    lines.append("")
    lines.append("> 原文侧同样取 `_default_0`（TD）与 `_d_..._default_0`（D）两行；")
    lines.append("> 复现侧取 `results/summary/e5_table.csv`（单划分 seed 0）。")
    lines.append("> pytabkit 1.8.0 没有 `RealMLP_D`；XGB 的 D 版原文归档中")
    lines.append("> 也只有库默认一行，故本表只覆盖 LGBM 与 CatBoost。")
    lines.append("")
    lines.append(
        "| 数据集 | 模型 | 原文 TD | 原文 D | 原文方向 "
        "| 复现 TD | 复现 D | 复现方向 | 方向是否一致 |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")
    paper_all = load(summary / "paper_reference.csv")
    for dataset in ["bank-marketing", "cpu_act"]:
        for model in ["lgbm", "catboost"]:
            td_row = _find(paper_all, dataset, model, "TD")
            d_row = _find(paper_all, dataset, model, "D")
            e5 = next(
                (
                    row
                    for row in e5_rows
                    if row["dataset"] == dataset and row["model"] == model
                ),
                None,
            )
            if not (td_row and d_row and e5):
                continue
            paper_td_value = float(td_row["value_mean"])
            paper_d_value = float(d_row["value_mean"])
            repro_td_value = float(e5["td_error"])
            repro_d_value = float(e5["d_error"])
            paper_dir = "TD 更优" if paper_td_value < paper_d_value else "D 更优"
            repro_dir = "TD 更优" if repro_td_value < repro_d_value else "D 更优"
            agree = "✅ 一致" if paper_dir == repro_dir else "❌ 相反"
            lines.append(
                f"| {dataset} | {MODEL_LABEL[model]} | "
                f"{paper_td_value:.4f} | {paper_d_value:.4f} | {paper_dir} | "
                f"{repro_td_value:.4f} | {repro_d_value:.4f} | "
                f"{repro_dir} | {agree} |"
            )
    lines.append("")

    target_md = summary / "paper_vs_repro.md"
    target_md.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    for row in comparison:
        print(
            f"{row['dataset']:16s} {row['model']:9s} "
            f"paper={float(row['paper_value']):.4f} "
            f"repro={float(row['repro_value']):.4f} diff={float(row['abs_diff']):+.4f} "
            f"rank {row['rank_paper']}/{row['rank_repro']}"
        )
    print(f"written to {summary / 'paper_vs_repro.csv'} and .md")


if __name__ == "__main__":
    main()
