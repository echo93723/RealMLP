"""Build the error-analysis artefacts required by guide section 5.3.

Everything is derived from ``results/raw/runs/*.json`` and the per-split
prediction files under ``results/raw/predictions/``; no number is typed by hand.

Outputs
-------
``results/summary/error_analysis.csv``   per-class P/R/F1 and confusion counts
``results/summary/error_analysis.md``    human-readable tables for the report
``results/figures/confusion_matrices.png`` pooled, row-normalised confusion matrices
``results/figures/error_by_bin.png``     error rate vs confidence (classification)
                                         and RMSE vs target quintile (regression)

Run ``python -m realmlp_repro.cli main`` first so that the runs exist.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plot_style import CMAP_CONFUSION, MODEL_STYLE, apply_style  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_ORDER = ["realmlp", "xgb", "lgbm", "catboost"]
MODEL_LABEL = {
    "realmlp": "RealMLP-TD",
    "xgb": "XGB-TD",
    "lgbm": "LGBM-TD",
    "catboost": "CatBoost-TD",
}
MODEL_COLOR = {key: value["color"] for key, value in MODEL_STYLE.items()}
MODEL_MARKER = {key: value["marker"] for key, value in MODEL_STYLE.items()}
CONF_BINS = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0001]
CONF_EDGES = list(zip(CONF_BINS[:-1], CONF_BINS[1:], strict=True))
QUINTILES = 5


def read_json_runs(runs_dir: Path) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for path in sorted(runs_dir.glob("*.json")):
        with path.open(encoding="utf-8") as handle:
            payload = json.load(handle)
        if payload.get("status") != "ok":
            continue
        payload["_path"] = str(path.relative_to(REPO_ROOT))
        records.append(payload)
    return records


def read_predictions(rel_path: str) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """Return (y_true, y_pred, max_proba or None) from a prediction csv."""
    path = REPO_ROOT / rel_path
    with path.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames or []
    y_true = np.array([float(row["y_true"]) for row in rows])
    y_pred = np.array([float(row["y_pred"]) for row in rows])
    proba_cols = [name for name in fields if name.startswith("proba_")]
    if not proba_cols:
        return y_true, y_pred, None
    proba = np.array([[float(row[name]) for name in proba_cols] for row in rows])
    return y_true, y_pred, proba.max(axis=1)


def _stat(entries: list[dict[str, float]], key: str) -> tuple[float, float]:
    """Mean and sample std of one per-class field across splits."""
    values = [float(entry[key]) for entry in entries]
    return mean(values), (stdev(values) if len(values) > 1 else 0.0)


def per_class_table(records: list[dict[str, object]]) -> list[dict[str, object]]:
    """Mean/std of per-class precision, recall and F1 across splits."""
    grouped: dict[tuple[str, str, int], list[dict[str, float]]] = defaultdict(list)
    for record in records:
        if record["task"] != "classification":
            continue
        for entry in record.get("per_class", []):  # type: ignore[union-attr]
            key = (record["dataset"], record["model"], int(entry["label"]))  # type: ignore[index]
            grouped[key].append(entry)

    rows: list[dict[str, object]] = []
    for (dataset, model, label), entries in sorted(grouped.items()):
        precision, precision_sd = _stat(entries, "precision")
        recall, recall_sd = _stat(entries, "recall")
        f1, f1_sd = _stat(entries, "f1")
        rows.append(
            {
                "dataset": dataset,
                "model": model,
                "label": label,
                "n_splits": len(entries),
                "support": int(entries[0]["support"]),
                "precision_mean": precision,
                "precision_std": precision_sd,
                "recall_mean": recall,
                "recall_std": recall_sd,
                "f1_mean": f1,
                "f1_std": f1_sd,
            }
        )
    return rows


def confusion_table(records: list[dict[str, object]]) -> list[dict[str, object]]:
    """Pool confusion matrices over splits and normalise by row (true label)."""
    pooled: dict[tuple[str, str], np.ndarray] = {}
    for record in records:
        matrix = record.get("confusion_matrix")
        if record["task"] != "classification" or not matrix:
            continue
        key = (record["dataset"], record["model"])  # type: ignore[index]
        current = np.array(matrix, dtype=float)  # type: ignore[arg-type]
        pooled[key] = current if key not in pooled else pooled[key] + current

    rows: list[dict[str, object]] = []
    for (dataset, model), matrix in sorted(pooled.items()):
        row_sums = matrix.sum(axis=1, keepdims=True)
        normalised = matrix / np.where(row_sums == 0, 1, row_sums)
        for true_label in range(matrix.shape[0]):
            for pred_label in range(matrix.shape[1]):
                rows.append(
                    {
                        "dataset": dataset,
                        "model": model,
                        "true_label": true_label,
                        "pred_label": pred_label,
                        "count": int(matrix[true_label, pred_label]),
                        "row_fraction": float(normalised[true_label, pred_label]),
                    }
                )
    return rows


def confidence_bins(
    records: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Error rate inside each confidence bin, averaged over splits."""
    grouped: dict[tuple[str, str], list[tuple[np.ndarray, np.ndarray, np.ndarray]]] = (
        defaultdict(list)
    )
    for record in records:
        if record["task"] != "classification":
            continue
        rel = record.get("predictions_path")
        if not rel:
            continue
        y_true, y_pred, max_proba = read_predictions(str(rel))
        if max_proba is None:
            continue
        key = (record["dataset"], record["model"])  # type: ignore[index]
        grouped[key].append((y_true, y_pred, max_proba))

    rows: list[dict[str, object]] = []
    for (dataset, model), splits in sorted(grouped.items()):
        for low, high in CONF_EDGES:
            rates: list[float] = []
            counts: list[int] = []
            for y_true, y_pred, max_proba in splits:
                mask = (max_proba >= low) & (max_proba < high)
                if mask.sum() == 0:
                    continue
                rates.append(float((y_pred[mask] != y_true[mask]).mean()))
                counts.append(int(mask.sum()))
            if not rates:
                continue
            rows.append(
                {
                    "dataset": dataset,
                    "model": model,
                    "bin_low": low,
                    "bin_high": min(high, 1.0),
                    "n_splits": len(rates),
                    "mean_n_samples": mean(counts),
                    "error_rate_mean": mean(rates),
                    "error_rate_std": stdev(rates) if len(rates) > 1 else 0.0,
                }
            )
    return rows


def target_bins(records: list[dict[str, object]]) -> list[dict[str, object]]:
    """RMSE inside each quintile of the true target, averaged over splits."""
    grouped: dict[tuple[str, str], list[tuple[np.ndarray, np.ndarray]]] = defaultdict(
        list
    )
    for record in records:
        if record["task"] != "regression":
            continue
        rel = record.get("predictions_path")
        if not rel:
            continue
        y_true, y_pred, _ = read_predictions(str(rel))
        grouped[(record["dataset"], record["model"])].append((y_true, y_pred))  # type: ignore[index]

    rows: list[dict[str, object]] = []
    for (dataset, model), splits in sorted(grouped.items()):
        # Pool the residuals by quantile edges taken from the first split's targets.
        reference = np.concatenate([y_true for y_true, _ in splits])
        edges = np.quantile(reference, np.linspace(0, 1, QUINTILES + 1))
        edges[0] -= 1e-9
        edges[-1] += 1e-9
        for index in range(QUINTILES):
            low, high = edges[index], edges[index + 1]
            rmses: list[float] = []
            for y_true, y_pred in splits:
                mask = (y_true >= low) & (y_true < high)
                if mask.sum() < 2:
                    continue
                residual = y_pred[mask] - y_true[mask]
                rmses.append(float(np.sqrt(np.mean(residual**2))))
            if not rmses:
                continue
            rows.append(
                {
                    "dataset": dataset,
                    "model": model,
                    "quintile": index + 1,
                    "target_low": float(low),
                    "target_high": float(high),
                    "n_splits": len(rmses),
                    "rmse_mean": mean(rmses),
                    "rmse_std": stdev(rmses) if len(rmses) > 1 else 0.0,
                }
            )
    return rows


def residual_summary(records: list[dict[str, object]]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for record in records:
        if record["task"] != "regression" or not record.get("predictions_path"):
            continue
        y_true, y_pred, _ = read_predictions(str(record["predictions_path"]))
        residual = y_pred - y_true
        scale = float(np.std(y_true)) or 1.0
        rows.append(
            {
                "dataset": record["dataset"],
                "model": record["model"],
                "seed": record["seed"],
                "bias_over_std": float(np.mean(residual) / scale),
                "residual_std_over_std": float(np.std(residual) / scale),
                "p95_abs_over_std": float(np.quantile(np.abs(residual), 0.95) / scale),
            }
        )
    return rows


def write_csv(
    path: Path, rows: list[dict[str, object]], field_order: list[str]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=field_order, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in field_order})


def fmt(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}"


def fmt_bound(value: float, digits: int = 1) -> str:
    """Format a bin edge without the ``-0.0`` artefact of the epsilon nudge."""
    if abs(value) < 10 ** (-(digits + 1)):
        value = 0.0
    return f"{value:.{digits}f}"


def render_markdown(
    per_class: list[dict[str, object]],
    confusion: list[dict[str, object]],
    confidence: list[dict[str, object]],
    targets: list[dict[str, object]],
    residuals: list[dict[str, object]],
) -> str:
    lines: list[str] = []
    lines.append("# 误差分析汇总（指导书 5.3）")
    lines.append("")
    lines.append("> 本文件由 `scripts/make_error_analysis.py` 从")
    lines.append("> `results/raw/runs/*.json` 与 `results/raw/predictions/*.csv`")
    lines.append("> 自动生成，禁止手改。")
    lines.append("")

    # --- classification: pooled confusion ---
    lines.append("## 一、混淆矩阵（10 个划分合并，按真实类别行归一化）")
    lines.append("")
    datasets = sorted({str(row["dataset"]) for row in confusion})
    for dataset in datasets:
        labels = sorted(
            {int(row["true_label"]) for row in confusion if row["dataset"] == dataset}
        )
        model_columns = " | ".join(f"预测={label}" for label in labels)
        header = f"| 模型 | {model_columns} | 召回合计 |"
        lines.append(f"**{dataset}**")
        lines.append("")
        lines.append(header)
        lines.append("|" + "---|" * (len(labels) + 2))
        for model in MODEL_ORDER:
            cells = [
                row
                for row in confusion
                if row["dataset"] == dataset and row["model"] == model
            ]
            if not cells:
                continue
            by_true: dict[int, list[dict[str, object]]] = defaultdict(list)
            for cell in cells:
                by_true[int(cell["true_label"])].append(cell)
            rendered: list[str] = []
            for true_label in labels:
                row_cells = sorted(
                    by_true[true_label], key=lambda item: int(item["pred_label"])
                )
                rendered.append(
                    " / ".join(
                        f"{fmt(float(cell['row_fraction']), 3)} ({int(cell['count'])})"
                        for cell in row_cells
                    )
                )
            joined = " | ".join(rendered)
            lines.append(f"| {MODEL_LABEL.get(model, model)} | {joined} | 1.000 |")
        lines.append("")
        lines.append("> 单元格格式：行内占比（合并后的样本数）。对角线为正确分类。")
        lines.append("")

    # --- classification: per class ---
    lines.append("## 二、分类每类指标（10 个划分均值 ± 标准差）")
    lines.append("")
    for dataset in datasets:
        rows = [row for row in per_class if row["dataset"] == dataset]
        if not rows:
            continue
        labels = sorted({int(row["label"]) for row in rows})
        lines.append(f"**{dataset}**")
        lines.append("")
        lines.append("| 模型 | 类别 | 样本数 | Precision | Recall | F1 |")
        lines.append("|---|---|---|---|---|---|")
        for model in MODEL_ORDER:
            for label in labels:
                hit = [
                    row
                    for row in rows
                    if row["model"] == model and int(row["label"]) == label
                ]
                if not hit:
                    continue
                row = hit[0]
                precision = (
                    f"{fmt(float(row['precision_mean']))} ± "
                    f"{fmt(float(row['precision_std']))}"
                )
                recall = (
                    f"{fmt(float(row['recall_mean']))} ± "
                    f"{fmt(float(row['recall_std']))}"
                )
                f1 = f"{fmt(float(row['f1_mean']))} ± {fmt(float(row['f1_std']))}"
                lines.append(
                    f"| {MODEL_LABEL.get(model, model)} | {label} | "
                    f"{int(row['support'])} | {precision} | {recall} | {f1} |"
                )
        lines.append("")

    # --- classification: confidence bins ---
    lines.append("## 三、按置信度分箱的错误率（分类）")
    lines.append("")
    lines.append("> 置信度 = `max(proba)`。若高置信度箱的错误率仍明显高于 0，")
    lines.append("> 说明模型存在过度自信。")
    lines.append("")
    for dataset in datasets:
        rows = [row for row in confidence if row["dataset"] == dataset]
        if not rows:
            continue
        bins = sorted({(float(row["bin_low"]), float(row["bin_high"])) for row in rows})
        lines.append(f"**{dataset}**")
        lines.append("")
        bin_labels = " | ".join(f"[{low:.1f}, {high:.1f})" for low, high in bins)
        lines.append(f"| 模型 | {bin_labels} |")
        lines.append("|" + "---|" * (len(bins) + 1))
        for model in MODEL_ORDER:
            cells: list[str] = []
            for low, high in bins:
                hit = [
                    row
                    for row in rows
                    if row["model"] == model
                    and float(row["bin_low"]) == low
                    and float(row["bin_high"]) == high
                ]
                if not hit:
                    cells.append("—")
                    continue
                row = hit[0]
                cells.append(
                    f"{fmt(float(row['error_rate_mean']), 3)} ± "
                    f"{fmt(float(row['error_rate_std']), 3)}"
                    f"<br>n≈{int(float(row['mean_n_samples']))}"
                )
            if any(cell != "—" for cell in cells):
                joined = " | ".join(cells)
                lines.append(f"| {MODEL_LABEL.get(model, model)} | {joined} |")
        lines.append("")

    # --- regression: target bins ---
    lines.append("## 四、按目标值五分位的 RMSE（回归）")
    lines.append("")
    datasets_reg = sorted({str(row["dataset"]) for row in targets})
    for dataset in datasets_reg:
        rows = [row for row in targets if row["dataset"] == dataset]
        quintiles = sorted({int(row["quintile"]) for row in rows})
        edges = {
            int(row["quintile"]): (float(row["target_low"]), float(row["target_high"]))
            for row in rows
        }
        lines.append(f"**{dataset}**")
        lines.append("")
        header_cells = [
            f"Q{index}<br>[{fmt_bound(edges[index][0])}, {fmt_bound(edges[index][1])})"
            for index in quintiles
        ]
        lines.append("| 模型 | " + " | ".join(header_cells) + " |")
        lines.append("|" + "---|" * (len(quintiles) + 1))
        for model in MODEL_ORDER:
            cells = []
            for index in quintiles:
                hit = [
                    row
                    for row in rows
                    if row["model"] == model and int(row["quintile"]) == index
                ]
                cells.append(fmt(float(hit[0]["rmse_mean"])) if hit else "—")
            if any(cell != "—" for cell in cells):
                joined = " | ".join(cells)
                lines.append(f"| {MODEL_LABEL.get(model, model)} | {joined} |")
        lines.append("")
        lines.append("> 分箱边界由真实目标值的等频分位点确定；")
        lines.append("> 同一数据集内四个模型共用同一套边界，")
        lines.append("> 因此行间可直接比较。")
        lines.append("")

    # --- regression: residual bias ---
    if residuals:
        lines.append("## 五、回归残差的系统性偏差")
        lines.append("")
        lines.append("> 残差 = 预测 − 真实，全部除以真实目标的标准差，")
        lines.append("> 因此与 nRMSE 同量纲。")
        lines.append("")
        lines.append("| 数据集 | 模型 | 均值偏差 | 残差标准差 | |残差| 的 95% 分位 |")
        lines.append("|---|---|---|---|---|")
        grouped: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
        for row in residuals:
            grouped[(str(row["dataset"]), str(row["model"]))].append(row)
        for (dataset, model), rows in sorted(grouped.items()):
            bias = mean(float(row["bias_over_std"]) for row in rows)
            spread = mean(float(row["residual_std_over_std"]) for row in rows)
            tail = mean(float(row["p95_abs_over_std"]) for row in rows)
            lines.append(
                f"| {dataset} | {MODEL_LABEL.get(model, model)} | "
                f"{bias:+.4f} | {spread:.4f} | {tail:.4f} |"
            )
        lines.append("")
        lines.append("> 均值偏差接近 0 说明没有整体高估或低估；")
        lines.append("> 残差标准差与 nRMSE 同量级，")
        lines.append("> 说明误差主要由随机波动而非系统性偏移构成。")
        lines.append("")

    return "\n".join(lines) + "\n"


def plot_confusion(confusion: list[dict[str, object]], target: Path) -> None:
    """Row-normalised confusion matrices, one panel per model, one shared colour bar."""
    datasets = sorted({str(row["dataset"]) for row in confusion})
    models = [
        model
        for model in MODEL_ORDER
        if any(row["model"] == model for row in confusion)
    ]
    figure, axes = plt.subplots(
        len(datasets),
        len(models),
        figsize=(7.2, 2.45 * len(datasets)),
        squeeze=False,
    )
    image = None
    for row_index, dataset in enumerate(datasets):
        for column_index, model in enumerate(models):
            axis = axes[row_index][column_index]
            cells = [
                row
                for row in confusion
                if row["dataset"] == dataset and row["model"] == model
            ]
            labels = sorted({int(cell["true_label"]) for cell in cells})
            matrix = np.zeros((len(labels), len(labels)))
            for cell in cells:
                matrix[int(cell["true_label"]), int(cell["pred_label"])] = float(
                    cell["row_fraction"]
                )
            image = axis.imshow(matrix, cmap=CMAP_CONFUSION, vmin=0, vmax=1)
            for i in range(len(labels)):
                for j in range(len(labels)):
                    axis.text(
                        j,
                        i,
                        f"{matrix[i, j]:.3f}",
                        ha="center",
                        va="center",
                        fontsize=8.4,
                        color="white" if matrix[i, j] > 0.62 else "#26332A",
                    )
            axis.set_xticks(range(len(labels)))
            axis.set_yticks(range(len(labels)))
            axis.set_xticklabels([f"pred {label}" for label in labels], fontsize=7.4)
            if column_index == 0:
                axis.set_yticklabels(
                    [f"true {label}" for label in labels], fontsize=7.4
                )
            else:
                axis.set_yticklabels([])
            axis.set_title(f"{MODEL_LABEL.get(model, model)}")
            axis.grid(False)
            axis.tick_params(length=0)

    figure.subplots_adjust(
        left=0.055, right=0.900, bottom=0.115, top=0.880, wspace=0.26, hspace=0.30
    )
    if image is not None:
        colorbar_axis = figure.add_axes([0.915, 0.115, 0.009, 0.765])
        colorbar = figure.colorbar(image, cax=colorbar_axis)
        colorbar.ax.tick_params(labelsize=6.8, length=2)
        colorbar.outline.set_linewidth(0.6)
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target)
    plt.close(figure)


def plot_error_by_bin(
    confidence: list[dict[str, object]],
    targets: list[dict[str, object]],
    target: Path,
) -> None:
    """Two line panels: calibration by confidence bin, and RMSE by target quintile.

    Both are ordered axes (increasing confidence, increasing target), so lines
    are the honest encoding: they show the trend across the bins, which bars
    would break into unrelated columns.
    """
    figure, axes = plt.subplots(1, 2, figsize=(7.0, 2.85))

    axis = axes[0]
    datasets = sorted({str(row["dataset"]) for row in confidence})
    if datasets:
        dataset = datasets[0]
        rows = [row for row in confidence if row["dataset"] == dataset]
        for model in MODEL_ORDER:
            subset = sorted(
                [row for row in rows if row["model"] == model],
                key=lambda item: float(item["bin_low"]),
            )
            if not subset:
                continue
            centres = [
                (float(row["bin_low"]) + float(row["bin_high"])) / 2 for row in subset
            ]
            values = [float(row["error_rate_mean"]) for row in subset]
            errors = [float(row["error_rate_std"]) for row in subset]
            axis.errorbar(
                centres,
                values,
                yerr=errors,
                color=MODEL_COLOR.get(model, "#555555"),
                marker=MODEL_MARKER.get(model, "o"),
                markersize=4.2,
                markerfacecolor="white",
                markeredgewidth=1.1,
                linewidth=1.4,
                capsize=2.2,
                elinewidth=0.8,
                label=MODEL_LABEL.get(model, model),
            )
        axis.set_xlabel("max predicted probability (confidence)")
        axis.set_ylabel("error rate")
        axis.set_title(f"(a) error by confidence bin, {dataset}")
        axis.set_xticks([(low + high) / 2 for low, high in CONF_EDGES])
        axis.set_xticklabels([f"{low:.1f}–{high:.1f}" for low, high in CONF_EDGES])
        axis.set_xlim(0.50, 1.00)
        axis.margins(y=0.18)
        axis.legend(loc="upper right", fontsize=7.2)

    axis = axes[1]
    datasets_reg = sorted({str(row["dataset"]) for row in targets})
    if datasets_reg:
        dataset = datasets_reg[0]
        rows = [row for row in targets if row["dataset"] == dataset]
        positions = list(range(1, QUINTILES + 1))
        for model in MODEL_ORDER:
            subset = sorted(
                [row for row in rows if row["model"] == model],
                key=lambda item: int(item["quintile"]),
            )
            if not subset:
                continue
            values = [float(row["rmse_mean"]) for row in subset]
            axis.plot(
                positions,
                values,
                color=MODEL_COLOR.get(model, "#555555"),
                marker=MODEL_MARKER.get(model, "o"),
                markersize=4.2,
                markerfacecolor="white",
                markeredgewidth=1.1,
                linewidth=1.4,
                label=MODEL_LABEL.get(model, model),
            )
        axis.set_xticks(positions)
        axis.set_xticklabels([f"Q{index}" for index in positions])
        axis.set_xlabel("quintile of the true target")
        axis.set_ylabel("RMSE")
        axis.set_title(f"(b) RMSE by target quintile, {dataset}")
        axis.margins(y=0.18)
        axis.legend(loc="upper right", fontsize=7.2)

    figure.tight_layout(w_pad=2.0)
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs-dir",
        type=Path,
        default=REPO_ROOT / "results" / "raw" / "runs",
        help="directory holding the per-run json records",
    )
    parser.add_argument(
        "--summary-dir",
        type=Path,
        default=REPO_ROOT / "results" / "summary",
        help="directory for the generated tables",
    )
    parser.add_argument(
        "--figure-dir",
        type=Path,
        default=REPO_ROOT / "results" / "figures",
        help="directory for the generated figures",
    )
    args = parser.parse_args()
    apply_style()

    records = read_json_runs(args.runs_dir)
    if not records:
        raise SystemExit(f"no successful runs found under {args.runs_dir}")

    per_class = per_class_table(records)
    confusion = confusion_table(records)
    confidence = confidence_bins(records)
    targets = target_bins(records)
    residuals = residual_summary(records)

    write_csv(
        args.summary_dir / "error_analysis_per_class.csv",
        per_class,
        [
            "dataset",
            "model",
            "label",
            "n_splits",
            "support",
            "precision_mean",
            "precision_std",
            "recall_mean",
            "recall_std",
            "f1_mean",
            "f1_std",
        ],
    )
    write_csv(
        args.summary_dir / "error_analysis_confusion.csv",
        confusion,
        ["dataset", "model", "true_label", "pred_label", "count", "row_fraction"],
    )
    write_csv(
        args.summary_dir / "error_analysis_confidence.csv",
        confidence,
        [
            "dataset",
            "model",
            "bin_low",
            "bin_high",
            "n_splits",
            "mean_n_samples",
            "error_rate_mean",
            "error_rate_std",
        ],
    )
    write_csv(
        args.summary_dir / "error_analysis_target_bins.csv",
        targets,
        [
            "dataset",
            "model",
            "quintile",
            "target_low",
            "target_high",
            "n_splits",
            "rmse_mean",
            "rmse_std",
        ],
    )
    write_csv(
        args.summary_dir / "error_analysis_residuals.csv",
        residuals,
        [
            "dataset",
            "model",
            "seed",
            "bias_over_std",
            "residual_std_over_std",
            "p95_abs_over_std",
        ],
    )

    markdown = render_markdown(per_class, confusion, confidence, targets, residuals)
    (args.summary_dir / "error_analysis.md").write_text(
        markdown, encoding="utf-8", newline="\n"
    )

    plot_confusion(confusion, args.figure_dir / "confusion_matrices.png")
    plot_error_by_bin(confidence, targets, args.figure_dir / "error_by_bin.png")

    print(f"runs analysed: {len(records)}")
    print(f"classification per-class rows: {len(per_class)}")
    print(f"regression target-bin rows: {len(targets)}")
    print(f"written to {args.summary_dir} and {args.figure_dir}")


if __name__ == "__main__":
    main()
