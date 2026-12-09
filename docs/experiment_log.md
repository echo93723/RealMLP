# 实验记录表（指导书附录 E）

> 每次正式实验前登记，不允许事后补记。字段：编号 / 日期 / 目的 / 唯一变化 / 命令 /
> 数据与划分 / 关键超参 / 代码版本 / 结果摘要 / 异常与处理 / 产物路径。
>
> 汇总统计不写在这里——本表只记录"跑过什么、当时是什么状态"，数字以
> `results/raw/runs.csv` 为准。

## E0 冒烟（链路贯通）

| 项目 | 内容 |
|---|---|
| 编号 | E0-1 ~ E0-4 |
| 日期 | 2026-12-09 |
| 目的 | 验证 数据下载 → 划分 → 拟合 → 指标 → 落盘 全链路可跑通，并测出单次耗时用于排期 |
| 唯一变化 | 模型（realmlp / xgb / lgbm / catboost） |
| 命令 | `python -m realmlp_repro.cli smoke --config configs/smoke.yaml`，以及三次 `train --config configs/smoke.yaml --model <基线>` |
| 数据与划分 | bank-marketing，1 个划分（seed=0），60/20/20 |
| 关键超参 | 4 epochs、batch 256、CPU、14 线程；基线用 TD 默认 |
| 代码版本 | `git init` 前的首次冒烟，`git_commit` 字段记录为 `unknown`（已知缺陷，正式实验已修复） |
| 结果摘要 | realmlp acc 0.7821 / CE 0.4670 / 1.588 s；xgb 0.8025 / 3.463 s；lgbm 0.8010 / 3.353 s；catboost 0.7987 / 2.440 s |
| 异常与处理 | ① `fetch_openml` 崩溃 → 改为自建 ARFF 解析；② 冒烟结果混入 `results/raw/` → 归档到 `results/smoke/` |
| 产物 | `results/smoke/runs.csv`、`results/smoke/runs_json/*.json` |

> 说明：4 epoch 的指标**不能**用于任何结论，只用于确认链路与估算耗时。按 1.588 s/4 epoch
> 线性外推，256 epoch 约 100 s/次，80 次正式拟合约 1 小时。

## E1 数据与指标核验

| 项目 | 内容 |
|---|---|
| 编号 | E1-1 |
| 日期 | 2026-12-09 |
| 目的 | 确认输入规模、缺失处理与指标实现与论文一致 |
| 唯一变化 | 无（不训练） |
| 命令 | `python -m realmlp_repro.cli download --config configs/default.yaml`；`pytest tests/unit/test_metrics.py -q` |
| 数据与划分 | 两个数据集全量 |
| 关键超参 | — |
| 代码版本 | 见 `results/raw/runs.csv` 的 `git_commit` 列 |
| 结果摘要 | bank-marketing 10578×8（目标 `Class`，两类各 5289）；cpu_act 8192×22（目标 `usr`，0–99，均值 83.97）；均无缺失、无重复行 |
| 异常与处理 | 无；规模与论文 Table C.24/C.25 完全一致 |
| 产物 | `docs/data_card.md`、`data/README.md`（sha256 前缀） |

## E2-0 正式矩阵首次尝试（作废，结果不采用）

| 项目 | 内容 |
|---|---|
| 编号 | E2-0 |
| 日期 | 2026-12-09 15:55–16:34 |
| 目的 | 启动 E2 正式矩阵（2 数据集 × 4 方法 × 10 划分 = 80 次） |
| 唯一变化 | 无（首次正式运行） |
| 命令 | `python -m realmlp_repro.cli train --config configs/default.yaml` |
| 数据与划分 | bank-marketing、cpu_act，seed 0–9，60/20/20 |
| 关键超参 | 256 epochs、batch 256、CPU、14 线程；基线用 TD 默认 |
| 代码版本 | 混合（`3820940` → `f9c7806` → `bfaf588`），因运行期间合并了 PR #2 |
| 结果摘要 | 完成 40 次后被主动中止。bank-marketing / RealMLP 的 s0–s4 为 71.0–82.7 s，s5–s9 为 958.7 / 227.3 / 135.6 / 131.4 / 204.9 s |
| 异常与处理 | **异常**：笔记本电脑全程由电池供电（`BatteryStatus=1`，电量 82%）并处于节电模式，CPU 被限频；同时系统反复进入新型待机（Modern Standby），`Microsoft-Windows-Kernel-Power` 事件日志显示 16:01:52、16:07:53、16:07:57、16:14:34 多次退出待机，其中 16:14:34 的原因为 `Lid`（合盖）。`time.perf_counter()` 把待机时间计入训练时长，故 s5 的 958.7 s 不代表模型耗时。<br>**判定**：环境问题，非代码缺陷。同一划分下 MLP 慢 1.7–3 倍而树模型几乎不变（XGB 2.7–4.9 s），符合 CPU 降频特征。<br>**处理**：① 终止训练，本批结果不用于任何结论；② 电源设置改为 AC/DC 下待机与休眠超时为 0、合盖不采取任何操作；③ 插电后整批重跑，新结果写入 `results/raw/runs.csv`。<br>**数据处置**：原始 CSV/JSON/日志共 40 条记录、236 KB，按要求删除以免与重跑结果混淆；删除依据与范围记录于本行，汇总数字一律以重跑后的 `results/raw/runs.csv` 为准。 |
| 产物 | 无（已删除）。本条记录为该次尝试的唯一留痕 |

## 模板（后续实验照此登记）

| 项目 | 内容 |
|---|---|
| 编号 | E?-? |
| 日期 | |
| 目的 | |
| 唯一变化 | |
| 命令 | |
| 数据与划分 | |
| 关键超参 | |
| 代码版本 | |
| 结果摘要 | |
| 异常与处理 | |
| 产物 | |
