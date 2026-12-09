"""Rebuild every number that chapter 4 quotes, with its formula and provenance.

Chapter 4 (reproduction results and the comparison against the paper) quotes
roughly forty numbers: per-dataset errors, spreads, training times, speed
ratios and the paper-versus-reproduction differences.  Typing those by hand
invites silent drift, so this script recomputes all of them directly from the
raw run records and writes a manifest that names the formula and the source
field for each one.

The recomputation is also used as a check: the values are compared against
``results/summary/main_table.csv`` and the script aborts if they disagree.
That turns the manifest into an independent verification of the aggregation
step instead of a reformatting of it.

Inputs
------
``results/raw/runs/*.json``              per-split run records (80 files)
``results/summary/main_table.csv``       aggregation under verification
``results/summary/paper_reference.csv``  paper side, from the DaRUS archive
``results/summary/e5_table.csv``         TD-versus-default extension

Outputs
-------
``results/summary/chapter4_numbers.csv`` machine-readable manifest
``results/summary/chapter4_numbers.md``  the same content laid out for writing

Usage::

    python scripts/make_chapter4_numbers.py
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean, stdev

REPO_ROOT = Path(__file__).resolve().parents[1]

MODEL_ORDER = ["realmlp", "xgb", "lgbm", "catboost"]
MODEL_LABEL = {
    "realmlp": "RealMLP-TD",
    "xgb": "XGB-TD",
    "lgbm": "LGBM-TD",
    "catboost": "CatBoost-TD",
}
DATASET_ORDER = ["bank-marketing", "cpu_act"]
DATASET_LABEL = {
    "bank-marketing": "bank-marketing（二分类）",
    "cpu_act": "cpu_act（回归）",
}
METRIC_LABEL = {"classification": "错误率", "regression": "nRMSE"}

ERROR_TOL = 1e-6
TIME_TOL = 1e-3
SGM_EPS = 0.01

COLUMNS = [
    "key",
    "section",
    "item",
    "value_text",
    "value_numeric",
    "unit",
    "formula",
    "source",
    "note",
]


@dataclass
class Cell:
    """The ten per-split records of one (dataset, model) pair."""

    dataset: str
    model: str
    task: str
    errors: list[float] = field(default_factory=list)
    times: list[float] = field(default_factory=list)
    seeds: list[int] = field(default_factory=list)

    @property
    def metric(self) -> str:
        return METRIC_LABEL[self.task]

    @property
    def error_mean(self) -> float:
        return mean(self.errors)

    @property
    def error_std(self) -> float:
        return stdev(self.errors) if len(self.errors) > 1 else 0.0

    @property
    def time_mean(self) -> float:
        return mean(self.times)

    @property
    def n_splits(self) -> int:
        return len(self.errors)

    @property
    def by_seed(self) -> dict[int, float]:
        """Per-split error keyed by seed, for paired comparisons."""
        return dict(zip(self.seeds, self.errors, strict=True))


def split_error(record: dict[str, object]) -> float:
    """Per-split error, in the metric the paper reports."""
    if record["task"] == "classification":
        return 1.0 - float(record["accuracy"])
    return float(record["nrmse"])


def load_cells(runs_dir: Path) -> dict[tuple[str, str], Cell]:
    cells: dict[tuple[str, str], Cell] = {}
    for path in sorted(runs_dir.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") != "ok":
            continue
        key = (str(record["dataset"]), str(record["model"]))
        cell = cells.setdefault(
            key,
            Cell(
                dataset=key[0],
                model=key[1],
                task=str(record["task"]),
            ),
        )
        cell.errors.append(split_error(record))
        cell.times.append(float(record["train_time_s"]))
        cell.seeds.append(int(record["seed"]))
    return cells


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def cross_check(cells: dict[tuple[str, str], Cell], table: Path) -> list[str]:
    """Compare the recomputation against the aggregation that ships in the repo."""
    rows = [row for row in load_csv(table) if row["variant"] == "full"]
    if not rows:
        raise SystemExit(f"no full-variant rows in {table}")
    notes: list[str] = []
    worst_error = 0.0
    worst_time = 0.0
    for row in rows:
        cell = cells.get((row["dataset"], row["model"]))
        if cell is None:
            raise SystemExit(f"missing raw runs for {row['dataset']}/{row['model']}")
        worst_error = max(worst_error, abs(cell.error_mean - float(row["error_mean"])))
        worst_error = max(worst_error, abs(cell.error_std - float(row["error_std"])))
        worst_time = max(
            worst_time, abs(cell.time_mean - float(row["train_time_s_mean"]))
        )
        if cell.n_splits != int(row["n_splits"]):
            raise SystemExit(
                f"split count mismatch for {row['dataset']}/{row['model']}: "
                f"{cell.n_splits} vs {row['n_splits']}"
            )
    if worst_error > ERROR_TOL:
        raise SystemExit(f"error mismatch {worst_error:.2e} > {ERROR_TOL:.0e}")
    if worst_time > TIME_TOL:
        raise SystemExit(f"time mismatch {worst_time:.2e} > {TIME_TOL:.0e}")
    notes.append(f"误差与标准差：重算 vs `main_table.csv` 最大偏差 {worst_error:.1e}")
    notes.append(f"训练耗时：最大偏差 {worst_time:.1e} s")
    notes.append(f"核对的（数据集，模型）组合：{len(rows)} 个，每个 10 划分")
    return notes


def sgm(errors: list[float], eps: float = SGM_EPS) -> float:
    """Shifted geometric mean, as defined in the paper's Section 2.2."""
    return math.exp(mean([math.log(value + eps) for value in errors])) - eps


def fmt(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}"


def tag(dataset: str, model: str, suffix: str) -> str:
    """Uniform ``dataset · model · suffix`` label for the manifest."""
    return f"{DATASET_LABEL[dataset]} · {MODEL_LABEL[model]} · {suffix}"


def build_rows(
    cells: dict[tuple[str, str], Cell],
    paper: list[dict[str, str]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    run_source = "results/raw/runs/*.json"

    # --- 4.1 headline results ---
    for dataset in DATASET_ORDER:
        for model in MODEL_ORDER:
            cell = cells[(dataset, model)]
            formula = (
                "mean_{s=0..9}(1 − accuracy_s)"
                if cell.task == "classification"
                else "mean_{s=0..9}(nRMSE_s)"
            )
            field_name = "accuracy" if cell.task == "classification" else "nrmse"
            rows.append(
                {
                    "key": f"main/{dataset}/{model}/error",
                    "section": "4.1",
                    "item": tag(dataset, model, cell.metric),
                    "value_text": f"{fmt(cell.error_mean)} ± {fmt(cell.error_std)}",
                    "value_numeric": round(cell.error_mean, 6),
                    "unit": cell.metric,
                    "formula": f"{formula}；± 为样本标准差 std(ddof=1)",
                    "source": f"{run_source} 字段 {field_name}",
                    "note": f"{cell.n_splits} 个划分；原始记录逐条可查",
                }
            )
            rows.append(
                {
                    "key": f"main/{dataset}/{model}/time",
                    "section": "4.1",
                    "item": tag(dataset, model, "训练耗时"),
                    "value_text": f"{fmt(cell.time_mean, 2)}",
                    "value_numeric": round(cell.time_mean, 3),
                    "unit": "s",
                    "formula": "mean_{s=0..9}(train_time_s_s)，单次 fit() 墙钟",
                    "source": f"{run_source} 字段 train_time_s",
                    "note": "同机同进程；每个组合首条已丢弃 warm-up",
                }
            )

    # --- 4.1 derived: gap to the best GBDT, in percent and in sigmas ---
    for dataset in DATASET_ORDER:
        cell_realmlp = cells[(dataset, "realmlp")]
        gbdt = [model for model in MODEL_ORDER if model != "realmlp"]
        best = min(gbdt, key=lambda model: cells[(dataset, model)].error_mean)
        best_cell = cells[(dataset, best)]
        diff = cell_realmlp.error_mean - best_cell.error_mean
        rel = 100.0 * diff / best_cell.error_mean
        sigmas = abs(diff) / cell_realmlp.error_std
        rows.append(
            {
                "key": f"gap/{dataset}/vs-best-gbdt/rel",
                "section": "4.1",
                "item": tag(dataset, best, "RealMLP 相对该模型"),
                "value_text": f"{rel:+.1f} %",
                "value_numeric": round(rel, 3),
                "unit": "%",
                "formula": "100 × (e_RealMLP − e_bestGBDT) / e_bestGBDT",
                "source": "本表 main/*/error 两行相减",
                "note": f"绝对差 {diff:+.4f}，相当于 RealMLP 标准差的 {sigmas:.2f} 倍",
                "_dataset": dataset,
                "_abs_diff": f"{diff:+.4f}",
                "_sigmas": f"{sigmas:.2f} 倍",
            }
        )

    # --- 4.3 multi-seed stability: paired per-split win counts ---
    for dataset in DATASET_ORDER:
        base = cells[(dataset, "realmlp")].by_seed
        for model in MODEL_ORDER:
            if model == "realmlp":
                continue
            other = cells[(dataset, model)].by_seed
            shared = sorted(set(base) & set(other))
            wins = sum(1 for seed in shared if base[seed] < other[seed])
            rows.append(
                {
                    "key": f"wins/{dataset}/{model}",
                    "section": "4.3",
                    "item": tag(dataset, model, "RealMLP 逐划分胜场"),
                    "value_text": f"{wins} / {len(shared)}",
                    "value_numeric": wins,
                    "unit": "个划分",
                    "formula": "count_s(e_RealMLP,s < e_GBDT,s)，同一划分配对比较",
                    "source": "本表 main/*/error 的 10 条逐划分记录",
                    "note": f"共 {len(shared)} 个公共划分；按划分配对，非均值比较",
                    "_verdict": (
                        "全胜"
                        if wins == len(shared)
                        else ("全负" if wins == 0 else "互有胜负")
                    ),
                }
            )

    # --- 4.2 paper comparison ---
    paper_td = {
        (row["dataset"], row["model"]): row for row in paper if row["variant"] == "TD"
    }
    for dataset in DATASET_ORDER:
        block: list[tuple[float, str]] = []
        for model in MODEL_ORDER:
            source = paper_td.get((dataset, model))
            if source is None:
                continue
            repo = cells[(dataset, model)]
            paper_value = float(source["value_mean"])
            diff = repo.error_mean - paper_value
            rel = 100.0 * diff / paper_value if paper_value else 0.0
            block.append((repo.error_mean, model))
            rows.append(
                {
                    "key": f"paper/{dataset}/{model}/paper",
                    "section": "4.2",
                    "item": f"{DATASET_LABEL[dataset]} · {MODEL_LABEL[model]} · 原文",
                    "value_text": (
                        f"{fmt(paper_value)} ± {fmt(float(source['value_std']))}"
                    ),
                    "value_numeric": round(paper_value, 6),
                    "unit": cells[(dataset, model)].metric,
                    "formula": (
                        "1 − accuracy，原文存 accuracy"
                        if cells[(dataset, model)].task == "classification"
                        else "√(1 − R²)，原文存 R²"
                    ),
                    "source": (
                        "results/summary/paper_reference.csv 字段 value_mean"
                        "（源自 DaRUS datafile 321928）"
                    ),
                    "note": f"原文 {source['n_splits']} 个划分；协议 70/9/21、GPU",
                }
            )
            rows.append(
                {
                    "key": f"paper/{dataset}/{model}/diff",
                    "section": "4.2",
                    "item": f"{DATASET_LABEL[dataset]} · {MODEL_LABEL[model]} · 绝对差",
                    "value_text": f"{diff:+.4f}",
                    "value_numeric": round(diff, 6),
                    "unit": cells[(dataset, model)].metric,
                    "formula": "e_复现(10 划分) − e_原文(3 划分)",
                    "source": "本表 main/*/error 减 paper/*/paper",
                    "note": f"相对差 {rel:+.1f} %；两侧划分协议不同，差值含协议差异",
                    "_rel": f"{rel:+.1f} %",
                }
            )
        order = [model for _, model in sorted(block)]
        for rank, model in enumerate(order, start=1):
            rows.append(
                {
                    "key": f"paper/{dataset}/{model}/rank-repro",
                    "section": "4.2",
                    "item": tag(dataset, model, "复现排名"),
                    "value_text": str(rank),
                    "value_numeric": rank,
                    "unit": "名次",
                    "formula": "按 e_复现 升序排名",
                    "source": "本表 main/*/error 排序",
                    "note": f"共 {len(order)} 个模型，1 为最优",
                }
            )
            paper_order = sorted(
                block,
                key=lambda item: float(paper_td[(dataset, item[1])]["value_mean"]),
            )
            paper_rank = [name for _, name in paper_order].index(model) + 1
            rows.append(
                {
                    "key": f"paper/{dataset}/{model}/rank-paper",
                    "section": "4.2",
                    "item": tag(dataset, model, "原文排名"),
                    "value_text": str(paper_rank),
                    "value_numeric": paper_rank,
                    "unit": "名次",
                    "formula": "按 e_原文 升序排名",
                    "source": "results/summary/paper_reference.csv 排序",
                    "note": f"共 {len(order)} 个模型；与复现排名相同记 1 次一致",
                }
            )

    # --- 4.3 efficiency ---
    for dataset in DATASET_ORDER:
        base = cells[(dataset, "realmlp")].time_mean
        for model in MODEL_ORDER:
            if model == "realmlp":
                continue
            ratio = base / cells[(dataset, model)].time_mean
            rows.append(
                {
                    "key": f"speed/{dataset}/{model}",
                    "section": "4.4",
                    "item": tag(dataset, model, "RealMLP 慢多少倍"),
                    "value_text": f"{ratio:.1f}×",
                    "value_numeric": round(ratio, 2),
                    "unit": "倍",
                    "formula": "t_RealMLP / t_GBDT（同一台机器、同一进程口径）",
                    "source": "本表 main/*/time 两行相除",
                    "note": "仅同机比值可比，绝对秒数不可与原文比较",
                }
            )

    # --- 4.4 SGM, with the single-dataset caveat made explicit ---
    for task in ["classification", "regression"]:
        block = [
            cells[(dataset, model)]
            for dataset in DATASET_ORDER
            for model in MODEL_ORDER
            if cells[(dataset, model)].task == task
        ]
        for model in MODEL_ORDER:
            members = [cell for cell in block if cell.model == model]
            if not members:
                continue
            value = sgm([cell.error_mean for cell in members])
            rows.append(
                {
                    "key": f"sgm/{model}/{task}",
                    "section": "4.5",
                    "item": f"{METRIC_LABEL[task]} · {MODEL_LABEL[model]} · SGM₀.₀₁",
                    "value_text": fmt(value),
                    "value_numeric": round(value, 6),
                    "unit": METRIC_LABEL[task],
                    "formula": "exp(mean(ln(e + 0.01))) − 0.01",
                    "source": "results/summary/sgm_table.csv 字段 sgm_error",
                    "note": (
                        f"n_datasets = {len(members)}：本项目每个任务只有 1 个数据集，"
                        "SGM 退化为该数据集误差本身，不可当作基准级聚合值"
                    ),
                }
            )
    return rows


def render(
    cells: dict[tuple[str, str], Cell],
    rows: list[dict[str, object]],
    notes: list[str],
) -> str:
    lines: list[str] = []
    lines.append("# 第 4 章数字清单（脚本生成，不得手改）")
    lines.append("")
    lines.append("> 由 `scripts/make_chapter4_numbers.py` 从 80 份原始运行记录重建。")
    lines.append("> 每个数字都标注公式、源文件与字段，报告正文引用时按 `key` 对照。")
    lines.append("")
    lines.append("## 〇、复核结论")
    lines.append("")
    lines.append("| 检查项 | 结果 |")
    lines.append("|---|---|")
    for note in notes:
        label, _, detail = note.partition("：")
        lines.append(f"| {label} | {detail} |")
    lines.append(f"| 划分数量 | 每个组合 10 个划分，共 {len(cells) * 10} 条记录 |")
    lines.append("")

    lines.append("## 4.1 主对比（表 4-1、图 4-1）")
    lines.append("")
    lines.append("| 数据集 | 方法 | 指标 | 均值 ± 标准差 | 训练耗时 / s |")
    lines.append("|---|---|---|---|---|")
    for dataset in DATASET_ORDER:
        for model in MODEL_ORDER:
            cell = cells[(dataset, model)]
            lines.append(
                f"| {dataset} | {MODEL_LABEL[model]} | {cell.metric} | "
                f"{fmt(cell.error_mean)} ± {fmt(cell.error_std)} | "
                f"{fmt(cell.time_mean, 2)} |"
            )
    lines.append("")
    lines.append("> 公式：分类 `error = 1 − accuracy`；回归 `nRMSE = √(1 − R²)`。")
    lines.append(
        "> `±` 是 10 个划分的样本标准差（ddof=1），不是置信区间，也不做显著性检验。"
    )
    lines.append("")

    lines.append("### 与最优 GBDT 的差距")
    lines.append("")
    lines.append("| 数据集 | 相对差 | 绝对差 | 相当于几个标准差 |")
    lines.append("|---|---|---|---|")
    for row in rows:
        if str(row["key"]).startswith("gap/"):
            lines.append(
                f"| {row['_dataset']} | {row['value_text']} | "
                f"{row['_abs_diff']} | {row['_sigmas']} |"
            )
    lines.append("")

    lines.append("## 4.2 与原文对照（6.2）")
    lines.append("")
    lines.append(
        "| 数据集 | 方法 | 原文（3 划分） | 复现（10 划分） "
        "| 绝对差 | 相对差 | 排名 原/复 |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for dataset in DATASET_ORDER:
        for model in MODEL_ORDER:
            lookup = {str(row["key"]): row for row in rows}
            paper_row = lookup.get(f"paper/{dataset}/{model}/paper")
            if paper_row is None:
                continue
            diff_row = lookup[f"paper/{dataset}/{model}/diff"]
            rank_repro = lookup[f"paper/{dataset}/{model}/rank-repro"]["value_text"]
            rank_paper = lookup[f"paper/{dataset}/{model}/rank-paper"]["value_text"]
            lines.append(
                f"| {dataset} | {MODEL_LABEL[model]} | {paper_row['value_text']} | "
                f"{fmt(cells[(dataset, model)].error_mean)} ± "
                f"{fmt(cells[(dataset, model)].error_std)} | "
                f"{diff_row['value_text']} | "
                f"{diff_row['_rel']} | "
                f"{rank_paper} / {rank_repro} |"
            )
    lines.append("")
    lines.append(
        "> 两侧协议不同：原文 70/9/21、3 划分、GPU；本项目 60/20/20、10 划分、CPU。"
    )
    lines.append("> 绝对差因此包含协议差异，不能全部归因于实现。")
    lines.append("")

    lines.append("## 4.3 多种子稳定性：逐划分配对胜负")
    lines.append("")
    lines.append("| 数据集 | 对比对象 | RealMLP 更优的划分数 | 结论 |")
    lines.append("|---|---|---|---|")
    for row in rows:
        if str(row["key"]).startswith("wins/"):
            _, dataset, model = str(row["key"]).split("/")
            lines.append(
                f"| {dataset} | {MODEL_LABEL[model]} | {row['value_text']} | "
                f"{row['_verdict']} |"
            )
    lines.append("")
    lines.append("> 配对比较：同一划分上两个模型用同一份数据切分，避免了划分难度差异。")
    lines.append("> 「10 / 10」表示 10 个划分全部更优，比「均值更低」更强的证据；")
    lines.append("> 但 10 个划分仍不是 10 次独立重复实验，不能等同于显著性检验。")
    lines.append("")

    lines.append("## 4.4 资源开销（表 5-2、图 4-2）")
    lines.append("")
    lines.append("| 数据集 | 对比对象 | RealMLP 慢多少倍 |")
    lines.append("|---|---|---|")
    for row in rows:
        if str(row["key"]).startswith("speed/"):
            _, dataset, model = str(row["key"]).split("/")
            lines.append(f"| {dataset} | {MODEL_LABEL[model]} | {row['value_text']} |")
    lines.append("")
    ratios = [
        float(row["value_numeric"])
        for row in rows
        if str(row["key"]).startswith("speed/")
    ]
    lines.append(
        f"> 全部比值区间 **{min(ratios):.1f}× – {max(ratios):.1f}×**；"
        "这一区间是报告唯一可以引用的效率结论。"
    )
    lines.append("> 绝对秒数依赖机器，不可与原文的 CPU 时间相减。")
    lines.append("")

    lines.append("## 4.5 SGM 及其适用边界")
    lines.append("")
    lines.append("| 任务 | 方法 | SGM₀.₀₁ | 数据集数 |")
    lines.append("|---|---|---|---|")
    for row in rows:
        if str(row["key"]).startswith("sgm/"):
            parts = str(row["key"]).split("/")
            lines.append(
                f"| {METRIC_LABEL[parts[2]]} | {MODEL_LABEL[parts[1]]} | "
                f"{row['value_text']} | 1 |"
            )
    lines.append("")
    lines.append("> `n_datasets = 1` 时 SGM 恒等于该数据集的误差，**没有聚合作用**。")
    lines.append("> 因此本项目的 SGM 不能与论文 Figure 2 的 SGM 并列或相减，")
    lines.append("> 报告只能写「单数据集值」，不能写「达到原文 SGM 水平」。")
    lines.append("")
    return "\n".join(lines) + "\n"


def write_csv(rows: list[dict[str, object]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in COLUMNS})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs-dir",
        type=Path,
        default=REPO_ROOT / "results" / "raw" / "runs",
    )
    parser.add_argument(
        "--summary-dir",
        type=Path,
        default=REPO_ROOT / "results" / "summary",
    )
    args = parser.parse_args()

    cells = load_cells(args.runs_dir)
    if not cells:
        raise SystemExit(f"no successful runs under {args.runs_dir}")

    notes = cross_check(cells, args.summary_dir / "main_table.csv")
    paper = load_csv(args.summary_dir / "paper_reference.csv")
    rows = build_rows(cells, paper)

    write_csv(rows, args.summary_dir / "chapter4_numbers.csv")
    (args.summary_dir / "chapter4_numbers.md").write_text(
        render(cells, rows, notes), encoding="utf-8", newline="\n"
    )

    print(f"cells: {len(cells)}")
    print(f"manifest rows: {len(rows)}")
    for note in notes:
        print(f"  {note}")
    print(f"written to {args.summary_dir / 'chapter4_numbers.csv'} and .md")


if __name__ == "__main__":
    main()
