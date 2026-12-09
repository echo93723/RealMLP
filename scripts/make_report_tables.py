"""Render the report tables that the guide (section 8.4) requires verbatim.

The four result tables -- main results, efficiency, ablation and the optional E5
extension -- are rebuilt from ``results/summary/*.csv`` and ``results/raw/runs.csv``
so that every number in the report can be traced back.  The remaining tables
(environment, data, configuration, differences) live in ``docs/`` and are linked
from the output.

Marking rule, applied identically in every table:

* ``**bold**`` -- best value in the column group (lowest error, shortest time)
* ``*italic*`` -- second best

Run order: ``cli summary`` -> ``make_figures.py`` -> ``make_ablation.py`` ->
``make_e5.py``.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_LABEL = {
    "realmlp": "RealMLP-TD",
    "xgb": "XGB-TD",
    "lgbm": "LGBM-TD",
    "catboost": "CatBoost-TD",
}
VARIANT_LABEL = {
    "full": "完整版",
    "no_num_emb": "去 PBLD 嵌入",
    "no_scale_layer": "去缩放层",
}
METRIC_LABEL = {"classification": "错误率", "regression": "nRMSE"}
E5_LABEL = {"xgb": "XGB", "lgbm": "LGBM", "catboost": "CatBoost"}


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def rank_marks(values: list[float]) -> list[str]:
    """Return '', '**' or '*' depending on rank within the column group."""
    ordered = sorted(values)
    best = ordered[0]
    second = ordered[1] if len(ordered) > 1 else None
    marks: list[str] = []
    for value in values:
        if abs(value - best) < 1e-12:
            marks.append("**")
        elif second is not None and abs(value - second) < 1e-12:
            marks.append("*")
        else:
            marks.append("")
    return marks


def main_table(rows: list[dict[str, str]]) -> str:
    lines = [
        "### 表 4-1 主结果表（2 数据集 × 4 方法 × 10 划分）",
        "",
        "> 越低越好。**粗体** = 该数据集最优，*斜体* = 次优。"
        "耗时列为单次 `fit()` 墙钟均值（CPU、14 线程、同机同进程口径）。",
        "",
    ]
    for dataset in sorted({row["dataset"] for row in rows}):
        subset = [row for row in rows if row["dataset"] == dataset]
        subset.sort(key=lambda row: float(row["error_mean"]))
        task = subset[0]["task"]
        errors = [float(row["error_mean"]) for row in subset]
        times = [float(row["train_time_s_mean"]) for row in subset]
        error_marks = rank_marks(errors)
        time_marks = rank_marks(times)
        lines.append(
            f"| 数据集 | 方法 | {METRIC_LABEL[task]}（均值 ± 标准差） | 训练耗时 / s |"
        )
        lines.append("|---|---|---|---|")
        for row, error_mark, time_mark in zip(
            subset, error_marks, time_marks, strict=True
        ):
            value = f"{float(row['error_mean']):.4f} ± {float(row['error_std']):.4f}"
            time = f"{float(row['train_time_s_mean']):.2f}"
            lines.append(
                f"| {dataset} | {MODEL_LABEL[row['model']]} | "
                f"{error_mark}{value}{error_mark} | {time_mark}{time}{time_mark} |"
            )
        lines.append("")
    return "\n".join(lines)


def ablation_table(rows: list[dict[str, str]]) -> str:
    lines = [
        "### 表 5-1 组件消融（2 数据集 × 3 变体 × 3 划分）",
        "",
        "> 越低越好。Δ = 该变体与完整版的**配对差**（同一划分相减后取均值），"
        "正值表示移除组件后误差变大，即该组件在该数据集上有效。",
        "",
        "| 数据集 | 变体 | 误差（均值 ± 标准差） | Δ vs 完整版 | 变差的划分数 |",
        "|---|---|---|---|---|",
    ]
    for dataset in sorted({row["dataset"] for row in rows}):
        subset = [row for row in rows if row["dataset"] == dataset]
        order = {"full": 0, "no_num_emb": 1, "no_scale_layer": 2}
        subset.sort(key=lambda row: order[row["variant"]])
        for row in subset:
            delta = float(row["delta_vs_full"])
            delta_text = "—" if row["variant"] == "full" else f"{delta:+.4f}"
            lines.append(
                f"| {dataset} | {VARIANT_LABEL[row['variant']]} | "
                f"{float(row['error_mean']):.4f} ± {float(row['error_std']):.4f} | "
                f"{delta_text} | {row['n_worse']} / {row['n']} |"
            )
        lines.append("")
    return "\n".join(lines)


def e5_table(rows: list[dict[str, str]]) -> str:
    lines = [
        "### 表 5-3 E5 扩展：调优默认值（TD）与库默认值（D）",
        "",
        "> 单划分（seed 0），因此没有标准差，只作方向性核对，不作显著性判断。"
        "TD 误差取自主结果表同一切分；D 误差为 `XGB_D` / `LGBM_D` / `CatBoost_D`。"
        "pytabkit 1.8.0 没有 `RealMLP_D` 接口，故本表只覆盖三个 GBDT。",
        "",
        "| 数据集 | 模型 | TD 误差 | D 误差 | D − TD | 相对变化 | "
        "TD 耗时 (s) | D 耗时 (s) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for dataset in sorted({row["dataset"] for row in rows}):
        subset = [row for row in rows if row["dataset"] == dataset]
        subset.sort(key=lambda row: ["xgb", "lgbm", "catboost"].index(row["model"]))
        for row in subset:
            lines.append(
                f"| {dataset} | {E5_LABEL[row['model']]} | "
                f"{float(row['td_error']):.4f} | {float(row['d_error']):.4f} | "
                f"{float(row['delta_d_minus_td']):+.4f} | "
                f"{float(row['relative_pct']):+.1f}% | "
                f"{float(row['td_time_s']):.2f} | {float(row['d_time_s']):.2f} |"
            )
    lines.append("")
    better = sum(1 for row in rows if row["td_better"] == "True")
    lines.append(f"TD 更优的组合：{better} / {len(rows)}。")
    return "\n".join(lines)


def efficiency_table(rows: list[dict[str, str]]) -> str:
    lines = [
        "### 表 5-2 效率分析（复用主结果表，0 次新增拟合）",
        "",
        "> 越小越好的指标为耗时、CPU 时间、峰值内存；越接近 100 % 说明单核跑得越满。"
        "并行度 > 100 % 表示多线程同时工作。",
        "",
        "> **峰值内存一列区分度很低（478–509 MB）**：`psutil` 采的是整个进程的 RSS，"
        "两个数据集加载后的 DataFrame 与 torch / sklearn 依赖本身就占绝大部分，"
        '模型自身的增量被淹没。报告中只能写"未观测到数量级差异"，'
        "不能据这一列断言 RealMLP 更省或更费内存。",
        "",
        "| 数据集 | 方法 | 训练耗时 / s | CPU 时间 / s | 并行度 / % | 峰值内存 / MB |",
        "|---|---|---|---|---|---|",
    ]
    for dataset in sorted({row["dataset"] for row in rows}):
        for model in ["realmlp", "xgb", "lgbm", "catboost"]:
            subset = [
                row
                for row in rows
                if row["dataset"] == dataset and row["model"] == model
            ]
            if not subset:
                continue
            times = [float(row["train_time_s"]) for row in subset]
            cpus = [float(row["cpu_time_s"]) for row in subset]
            utils = [float(row["cpu_util_pct"]) for row in subset]
            peaks = [
                float(row["peak_memory_mb"]) for row in subset if row["peak_memory_mb"]
            ]
            peak_text = f"{sum(peaks) / len(peaks):.0f}" if peaks else "—"
            lines.append(
                f"| {dataset} | {MODEL_LABEL[model]} | {sum(times) / len(times):.2f} | "
                f"{sum(cpus) / len(cpus):.0f} | {sum(utils) / len(utils):.0f} | "
                f"{peak_text} |"
            )
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=REPO_ROOT / "results/summary")
    parser.add_argument("--raw", type=Path, default=REPO_ROOT / "results/raw/runs.csv")
    parser.add_argument(
        "--out", type=Path, default=REPO_ROOT / "results/summary/report_tables.md"
    )
    args = parser.parse_args()

    main_rows = read(args.summary / "main_table.csv")
    ablation_rows = read(args.summary / "ablation_table.csv")
    e5_path = args.summary / "e5_table.csv"
    e5_rows = read(e5_path) if e5_path.exists() else []
    raw_rows = [row for row in read(args.raw) if row["status"] == "ok"]

    sections = [
        main_table(main_rows),
        efficiency_table(raw_rows),
        ablation_table(ablation_rows),
    ]
    if e5_rows:
        sections.append(e5_table(e5_rows))

    document = "\n".join(
        [
            "# 报告用表（指导书 8.4 必备六表）",
            "",
            "> 本文件由 `scripts/make_report_tables.py` 从原始结果重建，**不得手改**。",
            "> 六表中另外三表不以数值为主，位置如下：",
            ">",
            "> | 表 | 位置 |",
            "> |---|---|",
            "> | 环境表 | `docs/environment.md` |",
            "> | 数据表 | `docs/data_card.md` |",
            "> | 配置表 | `docs/config_table.md` |",
            "> | 差异表 | `docs/differences.md` |",
            "",
            *sections,
            "## 图表清单",
            "",
            "| 编号 | 文件 | 内容 | 方向 |",
            "|---|---|---|---|",
            "| 图 3-1 | `figures/method_flow.png` | 数据流与训练流程 | — |",
            "| 图 4-1 | `figures/main_error.png` | 误差均值 ± 标准差 | 越低越好 |",
            "| 图 4-2 | `figures/time_vs_error.png` | 误差 vs 训练时间 | 左下为优 |",
            "| 图 5-1 | `figures/ablation_error.png` | 消融与配对差 | 越低越好 |",
            "| 图 5-2 | `figures/e5_td_vs_default.png` | TD 与库默认值对比 "
            "| 越低越好 |",
            "",
            "> 文件均在 `results/figures/` 下，由 `scripts/` 内的脚本重建。",
        ]
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(document, encoding="utf-8", newline="\n")
    print(f"written -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
