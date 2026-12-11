"""Draw the RealMLP data-flow / training diagram required by guide section 8.3.

Guide 8.3 forbids pasting the original paper's Figure 1, so the diagram is
generated from this project's own description of the pipeline. Node text is
kept in Chinese to match the report language.

Run: ``python scripts/make_method_figure.py``
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT = REPO_ROOT / "results" / "figures" / "method_flow.png"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

STAGE_COLOR = "#E8F1DD"
EDGE_COLOR = "#7C9F70"
NOTE_COLOR = "#6E7A6A"

# (节点文字, 右侧旁注)
NODES: list[tuple[str, str]] = [
    (
        "原始表格：数值列 + 类别列\nbank-marketing 10578×7 / cpu_act 8192×21",
        "OpenML 44126 / 44132",
    ),
    (
        "缺失处理\n删除含缺失数值的行；类别缺失编码为 __missing__",
        "两数据集缺失均为 0 行",
    ),
    (
        "固定划分 60/20/20\n10 个随机种子 0 至 9，索引落盘",
        "train 6346 / val 2116 / test 2116",
    ),
    ("稳健缩放 + 平滑裁剪\n统计量只取自训练集", "中位数 / IQR，裁剪边界平滑"),
    (
        "PBLD 数值嵌入 + 类别嵌入\n每个数值特征映射为周期嵌入",
        "num_emb_type=pbld；本数据无类别列",
    ),
    (
        "3×256 全连接主干\n对角缩放层 + 参数化 SELU + dropout",
        "hidden=[256,256,256]，p_drop=0.15",
    ),
    (
        "输出层\n分类：二类 softmax；回归：标准化后的单输出",
        "分类用 label smoothing 0.1",
    ),
    (
        "损失与优化\nCE / MSE；AdamW β2=0.95，lr=0.04，wd=0.02",
        "coslog4 学习率 + flat_cos 正则调度",
    ),
    (
        "训练 256 epoch，逐轮记录验证误差\n结束后回选验证集最优 epoch",
        "不做早停，实测跑满 256 轮",
    ),
    (
        "测试集评估\n错误率 / macro-F1 / 混淆矩阵 或 nRMSE / 分位误差",
        "测试集只在最终汇总时使用",
    ),
]


def build_figure() -> Path:
    """Render the vertical flow chart with side notes."""
    height = 0.66
    gap = 0.22
    top = len(NODES) * (height + gap)
    figure, axis = plt.subplots(figsize=(6.4, (top * 0.58 + 0.55) * 6.4 / 7.6))
    axis.set_xlim(0, 9.75)
    axis.set_ylim(0, top + 0.2)
    axis.axis("off")

    centers: list[float] = []
    for index, (text, note) in enumerate(NODES):
        y = top - index * (height + gap) - height
        centers.append(y + height / 2)
        box = FancyBboxPatch(
            (0.4, y),
            6.1,
            height,
            boxstyle="round,pad=0.06,rounding_size=0.08",
            linewidth=1.1,
            edgecolor=EDGE_COLOR,
            facecolor=STAGE_COLOR,
        )
        axis.add_patch(box)
        axis.text(3.45, y + height / 2, text, ha="center", va="center", fontsize=8.4)
        axis.text(
            6.72,
            y + height / 2,
            note,
            ha="left",
            va="center",
            fontsize=7.2,
            color=NOTE_COLOR,
            style="italic",
        )
        if index:
            arrow = FancyArrowPatch(
                (3.45, y + height + gap),
                (3.45, y + height),
                arrowstyle="-|>",
                mutation_scale=11,
                linewidth=1.1,
                color=EDGE_COLOR,
            )
            axis.add_patch(arrow)

    axis.text(
        0.4,
        top + 0.05,
        "RealMLP-TD 数据流与训练流程",
        ha="left",
        va="bottom",
        fontsize=9.5,
        fontweight="bold",
    )
    figure.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUT, dpi=260, bbox_inches="tight")
    plt.close(figure)
    return OUT


if __name__ == "__main__":
    print(f"wrote {build_figure()}")
