# 报告 LaTeX 工程（IEEE 投稿初稿版式）

`main.pdf` 为当前编译产物（31 页）。版式按 IEEE 期刊投稿初稿的通行规格排版：
**单栏、12 pt、正文双倍行距、页脚页码、A4 纸、左右各 1 in 页边距**。表号与表名、图号与图名各排一行，图注只写图的主题，分析留在正文。正文图表用 `[H]` 就地放置：图表只排在段落结束处，段落不会被图表截断；放不下时整块移到下一页页首。附录表格改用 `\captionof` 就地排版，一个附录一页，表格不会被拆开。参考文献用单倍行距，其余正文仍为双倍。表内与题注一律单倍行距，不跟随正文的行距。摘要与关键词独占一页，正文从下一页起。复跑命令不进报告，见仓库 `REPRODUCTION.md`。
正式发表时撤掉这些设置即为双栏终稿，`archive/main-twocolumn.pdf` 是之前的双栏 13 页版本。

正文按指导书 8.1 的七部分组织，表格与图全部由 `results/` 下的脚本产物重建。

## 编译

```bash
build.bat            # Windows，连编两遍
# 或
xelatex main.tex && xelatex main.tex
```

需要 TeX Live（含 `ctex`、`booktabs`、`tabularx`、`setspace`、`float`）与 Windows 中文字体。

## 结构

| 文件 | 内容 |
|---|---|
| `main.tex` | 导言区、版式设置、标题、摘要、关键词、章序 |
| `sections/00_cover.tex` | 封面，按附件 1 模板重排（单倍行距，不带页码） |
| `sections/01_intro.tex` | 1 引言（Q1–Q3 与本文贡献） |
| `sections/02_paper.tex` | 2 原论文解读 |
| `sections/03_design.tex` | 3 复现设计（表 I–IV、图 1） |
| `sections/04_results.tex` | 4 复现结果（表 V–VII、图 2–3） |
| `sections/05_analysis.tex` | 5 深入分析（表 VIII–XI、图 4–7） |
| `sections/06_discussion.tex` | 6 讨论 |
| `sections/07_conclusion.tex` | 7 结论（逐条回答 Q1–Q3） |
| `sections/08_backmatter.tex` | 贡献说明、AI 声明、参考文献 |
| `sections/09_appendix.tex` | 附录 A–H：选题审批表、事实卡、主张证据表、差异表、实验记录、自查表、示例资源说明、任务看板 |
| `figures/` | 由 `scripts/` 生成的图，勿手改 |
| `archive/` | 双栏终稿版的 PDF 与当时的 `main.tex` 备份 |

## 版式开关

投稿版与终稿版的差别只有三处，改回去很快：

| 项 | 投稿初稿（当前） | 发表终稿 |
|---|---|---|
| 文档类 | `\documentclass[conference,a4paper,onecolumn,12pt]{IEEEtran}` | 去掉 `onecolumn,12pt` |
| 行距 | `\usepackage{setspace}` + `\setstretch{2.0}` | 删掉 |
| 跨栏浮动体 | `figure` / `table` | 改回 `figure*` / `table*` |

## 图表的数据来源

报告里每一张图都由本项目的运行记录重画，没有一张取自原论文或作者归档。

| 图 | 文件 | 生成脚本 | 数据来源 |
|---|---|---|---|
| 图 1 数据流与训练流程 | `method_flow.png` | `scripts/make_method_figure.py` | 本项目的流水线描述（自绘） |
| 图 2 逐划分误差折线 | `main_error.png` | `scripts/make_figures.py` | `results/raw/runs.csv`（80 次本地拟合，10 划分 × 4 模型 × 2 数据集） |
| 图 3 误差–耗时散点 | `time_vs_error.png` | `scripts/make_figures.py` | `results/summary/main_table.csv`（本地误差均值与本地实测耗时） |
| 图 4 组件消融 | `ablation_error.png` | `scripts/make_ablation.py` | `results/ablation/raw/runs.csv`（18 次本地消融拟合） |
| 图 5 TD 与库默认 | `e5_td_vs_default.png` | `scripts/make_e5.py` | `results/summary/e5_table.csv`（本地 E5 的 6 次拟合） |
| 图 6 混淆矩阵 | `confusion_matrices.png` | `scripts/make_error_analysis.py` | `results/raw/predictions/*.csv`（本地逐样本预测，10 划分合并） |
| 图 7 置信度/分位误差 | `error_by_bin.png` | `scripts/make_error_analysis.py` | 同上 |

原文数值只出现在**表 VI 的"原文"一列**，用于对照；该表不在任何图里参与绘图。

## 绘图风格

`scripts/plot_style.py` 统一了字体、网格、线宽与配色（Morandi 八色卡）。
四个模型的颜色与标记固定为：RealMLP-TD 玫红圆点、XGB-TD 琥珀方块、
LGBM-TD 湖蓝三角、CatBoost-TD 叶绿菱形——色相与形状双重编码，黑白打印也能区分。
改风格只改这一个文件，不要在各绘图函数里单独设色。

## 写作约定

- 所有数值只能来自 `results/summary/`，改数先改脚本，不要手改正文。
- 图表编号由 LaTeX 自动生成，正文用 `表~\ref{}`、`图~\ref{}` 引用。
- 表号用罗马数字、图号用阿拉伯数字，这是 IEEE 的惯例，不是笔误。
- 定稿前按指导书 12.3 逐段改写为本人表述，并同步更新 AI 声明中的"使用范围"。
