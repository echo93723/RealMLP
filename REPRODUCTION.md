# 复现卡（REPRODUCTION）

> 指导书 9.1 要求的"复现卡"：论文、代码版本、数据、目标、差异与关键命令摘要。
> 每完成一次阶段闸门，更新对应字段。

## 1. 论文

- 题目：Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data
- 作者：David Holzmüller, Léo Grinsztajn, Ingo Steinwart
- 发表：NeurIPS 2024；arXiv:2407.04491（v3, 2025-01-15）
- DOI：10.48550/arXiv.2407.04491

## 2. 代码版本

| 项目 | 值 |
|---|---|
| 官方仓库 | <https://github.com/dholzmueller/pytabkit> |
| 许可证 | Apache-2.0 |
| 上游最新提交（记录时） | `d232eecd47b1`（2026-11-01） |
| 本项目实际使用的版本 | `pytabkit==1.8.0`（完整快照见 `requirements.txt`） |
| 运行环境 | Python 3.12.5 / torch 2.15.0+cpu / scikit-learn 1.9.1 / pandas 3.1.2 |
| 本项目仓库 | <https://github.com/echo93723/RealMLP> |
| 本项目 commit | 每次运行写入 `results/raw/runs.csv` 的 `git_commit` 列，不在此处硬编码 |

> 本项目**不修改**作者源码；所有模型通过 `pytabkit` 的 scikit-learn 接口调用。

## 3. 数据

| 数据集 | OpenML data_id | 任务 | 目标列 | 实际规模（清洗后） |
|---|---|---|---|---|
| bank-marketing | 44126 | 分类 | `Class` | 10578 × 8（7 数值特征 + 目标，无缺失无重复） |
| cpu_act | 44132 | 回归 | `usr` | 8192 × 22（21 数值特征 + 目标，无缺失无重复） |

- 获取命令：`python -m realmlp_repro.cli download --config configs/default.yaml`
- 校验值：`data/raw/*.csv` 的 sha256 由 `download` 命令打印并记录到 `data/README.md`
- 预处理：删除数值缺失行；类别缺失编码为 `__missing__`；不跨划分拟合统计量

## 4. 复现目标

一句话：在与论文一致的 60/20/20 随机划分（10 次）下，检验 **RealMLP-TD 的误差不高于默认
GBDT 且与 CatBoost-TD 相当**（C1），并检验**组件贡献**（C2）与**CPU 时间-精度位置**（C3）。

- 主方法：RealMLP-TD
- 基线：XGB-TD、LGBM-TD、CatBoost-TD
- 指标：分类错误率、nRMSE、SGM₀.₀₁
- 判定标准：见 `docs/claim_evidence_map.md`（实验前冻结）

## 5. 关键命令

```bash
# 0. 环境
python -m venv .venv && .venv\Scripts\Activate.ps1
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e ".[dev]"

# 1. 冒烟（E0）
python -m realmlp_repro.cli smoke --config configs/smoke.yaml

# 2. 正式矩阵（E2 + E3，80 次）
python -m realmlp_repro.cli train --config configs/default.yaml

# 3. 汇总与出图
python -m realmlp_repro.cli summary --runs results/raw/runs.csv --out results/summary
python scripts/make_figures.py          # 主结果图 2 张
python scripts/make_method_figure.py    # 方法流程图

# 4. 组件消融（E4-b，18 次）与消融图
python -m realmlp_repro.cli ablation --config configs/ablation.yaml --keep-going
python scripts/make_ablation.py

# 5. 可选扩展 E5（TD vs 库默认，6 次）
python -m realmlp_repro.cli train --config configs/e5.yaml --results-dir results/e5
python scripts/make_e5.py

# 6. 报告用表（含最好值标记）
python scripts/make_report_tables.py
```

## 6. 与原文的差异（摘要）

完整表见 `docs/differences.md`。最关键的四条：

1. 只覆盖 **2 个数据集**（原文 Grinsztajn 基准 46 个），因此不宣称复现"平均排名"。
2. 报时为**本机 CPU 相对比较**，不与原文绝对秒数对比。
3. 消融为**逐项移除**，非 Figure 1(c) 的累积消融。
4. 计时前对每个 `(数据集, 模型)` 组合的**首条**做 1 epoch 预热并丢弃，避免进程首条
   线程池未铺开导致计时偏大（详见 `docs/experiment_log.md` 的 E2-1 异常③）。

## 7. 当前状态

| 阶段 | 状态 |
|---|---|
| G1 选题 | ✅ 14/14（`docs/G1_选题审批表.md`） |
| G2 环境与冒烟 | ✅ E0 冒烟 + 环境表 `docs/environment.md` |
| G3 证据 | ✅ 主方法 + 3 基线 × 2 数据集 × 10 划分 = 80 次；消融 18 次；差异表与七阶段诊断齐备 |
| G4 交付 | ⏳ 报告正文（本人撰写）、`v1.0.0` 标签 |
