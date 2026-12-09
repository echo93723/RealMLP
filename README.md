# RealMLP 论文复现（课程期末项目）

在 CPU 上复现 *Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data*
（NeurIPS 2024）的核心主张：**在默认超参数下，RealMLP 相对默认 GBDT 具有更优的"精度-训练时间"权衡**。

## 功能与方法

- 主方法：**RealMLP-TD**（论文 §3 的 MLP 结构 + 元调优默认超参），通过官方代码 `pytabkit` 的
  scikit-learn 接口调用，不重写模型。
- 基线：**XGB-TD / LGBM-TD / CatBoost-TD**（论文 §4 与 Table C.1–C.3 的调优默认参数）。
- 数据：Grinsztajn et al. (2022) 基准中的 `bank-marketing`（分类）与 `cpu_act`（回归），
  通过 OpenML 的 data_id 精确对齐（44126 / 44132）。
- 协议：每个数据集 **10 个随机 60/20/20 划分**；分类报告错误率，回归报告 nRMSE；
  跨数据集用 **SGM₀.₀₁** 聚合（论文 §2.2）。
- 深入分析：**效率分析**（复现 Figure 2 横轴的 CPU 训练时间-精度关系）+ **组件消融**。

## 项目结构

```text
realmlp-repro/
├── .github/            CI 与 PR 模板
├── configs/            default.yaml（正式矩阵）、smoke.yaml（冒烟）
├── data/README.md      数据来源与放置说明（数据本身不入库）
├── docs/               架构、实验矩阵、G1 审批表、事实卡、主张-证据表
├── notebooks/          探索性分析（不承载核心实现）
├── scripts/            下载、批量运行、出图
├── src/realmlp_repro/  正式业务代码
├── tests/              单元测试 + 集成冒烟测试
├── results/            raw/ 原始记录，summary/ 汇总表，figures/ 图表
├── REPRODUCTION.md     复现卡
└── DECLARATION.md      贡献与 AI 使用声明
```

## 环境要求

| 项目 | 版本 / 说明 |
|---|---|
| 操作系统 | Windows 11（本机）或 Linux |
| Python | 3.11–3.12（本项目实测 3.12.5） |
| 计算设备 | **仅 CPU**（本机无 NVIDIA GPU，Intel Core Ultra 5 125H，18 线程，32 GB 内存） |
| PyTorch | CPU 版，`--index-url https://download.pytorch.org/whl/cpu` |
| 其他依赖 | 见 `pyproject.toml`（pytabkit、catboost、lightgbm、xgboost、pandas、scikit-learn） |

## 安装

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e ".[dev]"
```

## 数据准备

```bash
# 1) 下载并解析为 CSV（data/raw/，不入库）
python -m realmlp_repro.cli download --config configs/default.yaml

# 2) 落盘 10 个划分的行号索引（data/splits/，入库，供第三方逐行核对）
python -m realmlp_repro.cli splits --config configs/default.yaml
```

- 下载预计耗时：首次约 1–3 分钟（视网络），之后命中 `data/raw/*.csv` 缓存为秒级。
- 下载输出：`data/raw/bank-marketing.csv`、`data/raw/cpu_act.csv`（不入库）。
- 划分索引输出：`data/splits/<数据集>_s<种子>.csv`，共 20 个文件，列 `row_index,split`。
  这是指导书 4.4"划分固定索引位置"的落地物，**必须入库**。
- 若网络不可用，可手动从 OpenML 下载同版本数据放入 `data/raw/`。

## 快速开始（冒烟测试）

```bash
python -m realmlp_repro.cli smoke --config configs/smoke.yaml
```

- 预计耗时：约 1–3 分钟（4 个 epoch、单数据集、单划分）。
- 预期输出：打印 JSON 记录，末尾 `Smoke test PASSED`。
- 结果写入 `results/smoke/`（**独立目录**，不会与正式实验的 `results/raw/` 混淆）。

## 训练

```bash
# 完整矩阵：2 数据集 x 4 方法 x 10 划分 = 80 次拟合
python -m realmlp_repro.cli train --config configs/default.yaml

# 只跑某一个方法 / 某一个划分
python -m realmlp_repro.cli train --config configs/default.yaml --model realmlp --seed 0
```

- 耗时（本机实测，Intel Core Ultra 5 125H / 14 线程 / 纯 CPU）：
  - 冒烟 4 epoch：RealMLP 1.59 s，XGB 3.46 s，LGBM 3.35 s，CatBoost 2.44 s（bank-marketing，1 划分）
  - 正式 256 epoch，单次 `fit()` 墙钟（10 个划分均值）：RealMLP **73.7 s**（bank-marketing）/
    **58.8 s**（cpu_act）；XGB 2.05 / 5.43 s，LGBM 0.75 / 1.90 s，CatBoost 1.28 / 8.12 s
  - 80 次正式矩阵墙钟约 **25 分钟**；18 次消融约 **18 分钟**；6 次 E5 扩展约 **18 秒**。逐次实测值见
    `results/raw/runs.csv`、`results/ablation/raw/runs.csv` 与 `results/e5/raw/runs.csv` 的 `train_time_s` 列
- 每次运行都会把 commit、config 哈希、随机种子、训练/预测耗时写入 `results/raw/runs.csv`，
  失败运行也会记录原因。

## 评估与汇总

```bash
python -m realmlp_repro.cli summary \
  --runs results/raw/runs.csv --out results/summary
python scripts/make_figures.py
```

- 输出：`results/summary/summary.csv`（各指标 mean/std/n）、`main_table.csv`、
  `sgm_table.csv`（跨数据集 SGM），图表写入 `results/figures/`。

## 测试和代码检查

```bash
ruff check .
ruff format --check .
pytest -q
```

- 测试分两层：`tests/unit`（指标、配置、划分逻辑，秒级）与 `tests/integration`
  （真实拟合一个极小的 RealMLP/LGBM，约几秒）。
- CI（`.github/workflows/ci.yml`）在 push 到 main 和提交 PR 时执行格式检查与全部测试。

## 主要结果与指标口径

【E2 / E3 / E4 完成后回填：原文值、复现值、绝对差、趋势判定】

指标口径：

- 分类：错误率 = 1 − accuracy（越小越好）；交叉熵仅作辅助。
- 回归：nRMSE = √(1 − R²)（越小越好）。
- 聚合：SGM_ε = exp(mean(log(error + ε))) − ε，ε = 0.01。
- 耗时：`train_time_s` 为 `fit()` 墙钟时间，固定 14 线程；训练与预测分开计时。

## 团队分工

个人独立完成（详见 `DECLARATION.md`）。所有代码、实验记录与报告由本人负责。

## 已知限制

- 论文使用 **10 个划分**，本项目一致；但只覆盖 **2 个数据集**（原文 Grinsztajn 基准为 46 个），
  因此不宣称复现"基准平均排名"，只检验单数据集趋势与 SGM 方向。
- 论文的完整累积消融（Figure 1(c)）每一步重新调学习率；本项目做的是"逐项移除"的简化消融，
  差异记入 `docs/differences.md`。
- CPU 计时受后台负载影响，报告会给出多次运行的波动而非单次最好值。

## 数据与第三方代码来源

- 论文：Holzmüller D., Grinsztajn L., Steinwart I. *Better by Default: Strong Pre-Tuned MLPs
  and Boosted Trees on Tabular Data.* NeurIPS 2024. arXiv:2407.04491.
- 官方代码：<https://github.com/dholzmueller/pytabkit>（Apache-2.0）。
- 数据：OpenML `bank-marketing` (data_id 44126)、`cpu_act` (data_id 44132)，来自
  Grinsztajn et al. (2022) 基准；许可与引用见 `data/README.md`。
- 本项目不含原作者源码，仅依赖其发布包；复现流程与差异见 `REPRODUCTION.md`。

## 许可证

MIT，见 `LICENSE`。第三方组件保留各自许可证。
