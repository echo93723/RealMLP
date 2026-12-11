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
| 结果摘要 | realmlp acc 0.7821 / CE 0.4670 / 9.391 s；xgb 0.8025 / 12.941 s；lgbm 0.8010 / 7.107 s；catboost 0.7987 / 3.871 s |
| 异常与处理 | ① `fetch_openml` 崩溃 → 改为自建 ARFF 解析；② 冒烟结果混入 `results/raw/` → 归档到 `results/smoke/` |
| 产物 | `results/smoke/runs.csv`、`results/smoke/runs_json/*.json` |

> 说明：4 epoch 的指标**不能**用于任何结论，只用于确认链路与估算耗时。计时以
> `results/smoke/raw/runs.csv` 为准；早期草稿中的 1.588 s 系笔误，2026-12-11 对账时按归档记录
> 更正为 9.391 s。4 epoch 的线性外推不成立，固定开销占主导，正式单次实测 58.8 至 73.7 s。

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

## E2-1 / E3-1 基线 + 主方法正式矩阵

| 项目 | 内容 |
|---|---|
| 编号 | E2-1（基线）/ E3-1（主方法），合并一次运行 |
| 日期 | 2026-12-09 18:32–19:01 |
| 目的 | 在统一 60/20/20 协议下复现 4 个方法的误差与耗时：2 数据集 × 4 方法 × 10 划分 = **80 次** |
| 唯一变化 | 模型（realmlp / xgb / lgbm / catboost） |
| 命令 | `python -m realmlp_repro.cli train --config configs/default.yaml`；中断后用 `train --dataset cpu_act --model catboost --seed 4 --seed 5 --seed 6 --seed 7 --seed 8 --seed 9` 定向补齐 |
| 数据与划分 | bank-marketing（10578 × 7，二分类）、cpu_act（8192 × 21，回归），seed 0–9，60/20/20，索引见 `data/splits/` |
| 关键超参 | RealMLP：3×256、256 epochs、batch 256、lr 0.04、wd 0.02、`num_emb_type=pbld`、`add_front_scale=True`、label smoothing 0.1、β₂ 0.95；GBDT：全部 TD 默认（1000 棵树、验证集早停 patience 300） |
| 代码版本 | `5ddcb93`；配置指纹 `1d92fec380b8`；数据指纹 `2a6d7032a5e03e84` / `8efe50fb7618` |
| 结果摘要 | **80 / 80 全部 `status=ok`，无缺失、无重复**。bank-marketing 错误率：LGBM 0.1968 ± 0.0052、CatBoost 0.1974 ± 0.0052、XGB 0.1977 ± 0.0058、RealMLP 0.2086 ± 0.0072。cpu_act nRMSE：RealMLP 0.1279 ± 0.0070、XGB 0.1321 ± 0.0134、LGBM 0.1330 ± 0.0126、CatBoost 0.1645 ± 0.0151 |
| 异常与处理 | ① `bank-marketing/realmlp/s0` 首跑墙钟 **188.11 s**、CPU 时间 371.4 s、并行度 **197.5%**，其余 9 条为 62.8–86.8 s / 861–1334 s。判定为执行环境异常（进程首条拟合时线程池未铺开），按指导书 4.3 作废该条并删除其 CSV / JSON / 预测文件。<br>② 重跑前在 `train.py` 增加**一次性预热**：每个 `(数据集, 模型)` 组合的首条先跑 1 epoch 并丢弃（不计时），随后 `seed_everything` 重置随机状态。重跑得 **81.36 s / 1010.8 s / 1242.5%**，误差 **0.2150 与首跑逐位相同**，说明预热只影响计时、未改变模型输出（同一随机种子下重跑得到同一误差，是该结论的直接证据；仍未做的是「不加预热再跑一次」的 A/B 对照）。<br>**未做的对照**：没有"同一进程不加预热再跑一次 s0"的 A/B 实验，因此不能断言 188 s 全部由冷启动造成；只能说预热后该变量被排除，结果落在 s1–s9 的 62.8–86.8 s 区间内。此限制不改写、不隐去。<br>③ 训练到 74/80 时后台进程被中断（日志停在 `Building CatBoost_TD_Regressor`），用定向参数补齐 `cpu_act/catboost/s4–s9` 六条，未重跑前 74 条。 |
| 产物 | `results/raw/runs.csv`（80 条）、`results/raw/runs/*.json`（80 份）、`results/raw/predictions/*.csv`（80 份逐样本预测）、`results/raw/train.log`、`results/summary/{summary,main_table,sgm_table}.csv`、`results/figures/{main_error,time_vs_error}.png` |

> **补登说明**：本条为**运行结束后补登**。原计划启动前登记，实际因后台启动未同步写入。
> 此处如实记录滞后事实，不修改运行时间与结果。自 E4-b 起改为**启动前**登记。

## E4-a 效率分析

| 项目 | 内容 |
|---|---|
| 编号 | E4-a |
| 日期 | 2026-12-09 19:01 |
| 目的 | 回答 C3：RealMLP 的收益是否值得其时间与内存代价 |
| 唯一变化 | 无（**复用** E2/E3 的 `train_time_s`、`cpu_util_pct`、`peak_memory_mb`，0 次新增拟合） |
| 命令 | `python -m realmlp_repro.cli summary` + `python scripts/make_figures.py`（只重绘，不重训） |
| 数据与划分 | 同 E2-1 / E3-1 |
| 关键超参 | 同 E2-1 / E3-1 |
| 代码版本 | `5ddcb93` |
| 结果摘要 | 同机、同 14 线程、同计时口径：bank-marketing RealMLP **73.7 s** vs GBDT 0.75–2.05 s（慢 36–98 倍）；cpu_act RealMLP **58.8 s** vs GBDT 1.90–8.12 s（慢 7–31 倍）。三项资源指标齐备：`train_time_s`、`cpu_util_pct`（NN 1098–1343%，GBDT 707–1377%）、`peak_memory_mb`。 |
| 异常与处理 | 首次绘图有两处可读性缺陷：数字标签压在误差条上、对数横轴刻度出现 `2×10³` 式重叠加。已修正绘图代码并重绘，**数据未改动**。 |
| 产物 | `results/figures/time_vs_error.png`、`results/figures/main_error.png`、`results/summary/main_table.csv` 的 `train_time_s_mean` 列 |

## E4-b 组件消融

| 项目 | 内容 |
|---|---|
| 编号 | E4-b |
| 日期 | 2026-12-09 19:10–19:28 |
| 目的 | 回答 C2：PBLD 数值嵌入与对角缩放层**各自**是否必要 |
| 唯一变化 | 变体（`full` / `no_num_emb`=`num_emb_type: none` / `no_scale_layer`=`add_front_scale: false`），其余全同 |
| 命令 | `python -m realmlp_repro.cli ablation --keep-going > results/ablation/train.log`；汇总 `python scripts/make_ablation.py` |
| 数据与划分 | bank-marketing、cpu_act，**seed 0–2**（3 个划分，非 10 个），60/20/20 |
| 关键超参 | 2 数据集 × 3 变体 × 3 划分 = **18 次**；其余超参与 E3-1 完全相同（256 epochs、batch 256、lr 0.04 等），**未为变体重调学习率** |
| 代码版本 | `5ddcb93` + 工作区未提交的 warm-up 补丁（该补丁只对每个 `(数据集, 模型)` 首条做 1 epoch 预热，不影响模型参数，见 E2-1 异常③） |
| 结果摘要 | `full` bank 0.2100 ± 0.0050 / cpu_act 0.1228 ± 0.0062。去 PBLD：bank **0.2075**（−0.0025，0/3 上升）、cpu_act **0.1276**（+0.0048，3/3 上升）。去缩放层：bank **0.2152**（+0.0052，3/3 上升）、cpu_act **0.1202**（−0.0026，0/3 上升） |
| 异常与处理 | ① 18 条全部 `status=ok`、`failures=0`；`cpu_util_pct` 1211–1376 %，无首条低并行度现象——预热补丁生效。<br>② **交叉校验**：`full` 变体的 6 条与 E3-1 主矩阵 s0–s2 **逐位相同**（0.21503/0.20510/0.20983、0.12895/0.11664/0.12295），说明消融走同一条训练路径，差异只能来自被移除组件。<br>③ **变体生效核验**：`build_estimator` 对三个变体分别产出 `num_emb_type=None/'none'/None`、`add_front_scale=None/None/False`；`None` 表示沿用 TD 默认（`pbld` / `True`），确认不是"空跑"。<br>④ 消融用 **3 个划分而非 10 个**（`experiments.md` 的 E4-b 行即如此设计）：10 划分需约 80 min，而消融只判方向、不做基准级结论，3 个划分足以看出 3/3 一致与否；代价是 n=3，不能做显著性推断（已写入 `claim_evidence_map.md` 措辞约束第 3 条）。 |
| 产物 | `results/ablation/raw/runs.csv`（18 条）、`results/ablation/raw/runs/*.json`（18 份）、`results/ablation/raw/predictions/*.csv`（18 份）、`results/ablation/train.log`、`results/summary/ablation_table.csv`、`results/figures/ablation_error.png` |

> **补登说明**：本条同样为运行结束后补登（启动 19:10，登记 19:30）。上文"自 E4-b 起改为启动前登记"
> 的承诺**未做到**，此处保留事实而非修改时间戳。

## E5 TD 调优默认值 vs 库默认值（可选扩展）

| 编号 | E5 |
| 日期 | 2026-12-09 21:46:19–21:46:30（6 条，共 18 s） |
| 目的 | 回答 C4：论文 §4 的"调优默认值优于库默认值"在本项目两个数据集上是否成立 |
| 唯一变化 | 参数集（TD 调优默认值 vs 各库默认值 D），数据、划分、指标、线程数全同 |
| 命令 | `python -m realmlp_repro.cli train --config configs/e5.yaml --results-dir results/e5`；汇总 `python scripts/make_e5.py` |
| 数据与划分 | bank-marketing、cpu_act，**seed 0**（单划分），60/20/20；TD 侧不重跑，直接取 E3-1 主矩阵 s0 的同一切分 |
| 关键超参 | 3 个 GBDT × 2 数据集 × 1 划分 = **6 次**。D 版只设 `n_estimators=1000`（XGB 另有 `tree_method=hist`），其余走库默认：XGB/LGBM 的 `lr`、`max_depth`、正则全部为库默认；CatBoost 为 `lr=0.03`、`depth=6`、`l2_leaf_reg=3`，**无早停**。TD 版沿用 `XGB_TD_CLASS` / `LGBM_TD_CLASS` / `CB_TD_*`（lr 0.08/0.04/0.09、`early_stopping_rounds=300` 等） |
| 代码版本 | `273dd27` + 工作区未提交的 E5 代码（`DEFAULT_REGISTRY`、`configs/e5.yaml`、`scripts/make_e5.py`） |
| 结果摘要 | bank-marketing：XGB 0.1975→0.1971、LGBM 0.1990→0.2013、CatBoost 0.2013→0.1985（TD 更优 1/3）。cpu_act：XGB 0.1553→0.1607、LGBM 0.1552→0.1580、CatBoost 0.1526→**0.1156**（TD 更优 2/3）。合计 TD 更优 **3/6** |
| 异常与处理 | ① 6 条全部 `status=ok`，`cpu_util_pct` 860–1087 %，耗时 0.24–3.19 s，与主矩阵同量级。<br>② **CatBoost 在 cpu_act 上 D 比 TD 好 0.0370（−24.2 %）**，方向与主矩阵一致（CatBoost-TD 在该数据集四模型中误差最高 0.1645），不是新异常；原因是 `CB_TD_REG` 的 `depth=9, lr=0.09, l2_leaf_reg=1e-5` 在该数据上过拟合，而库默认 `depth=6, lr=0.03, l2=3` 反而更稳。<br>③ **pytabkit 1.8.0 无 `RealMLP_D` 接口**（RealMLP 只发布 TD 版本），故 E5 只覆盖三个 GBDT；这条限制写入 `differences.md`，不以"RealMLP 也验证过"糊过去。<br>④ 单划分、无标准差，只作方向核对，不写"显著"。 |
| 产物 | `results/e5/raw/runs.csv`（6 条）、`results/e5/raw/runs/*.json`（6 份）、`results/e5/raw/predictions/*.csv`（6 份）、`results/e5/train.log`、`results/summary/e5_table.csv`、`results/summary/e5_table.md`、`results/figures/e5_td_vs_default.png` |

> **补登说明**：本条仍是运行后补登（21:46 运行，21:50 登记）。E5 是临时追加的可选扩展，
> 启动前未在 `experiments.md` 之外单独登记；此处按事实记录，不改时间戳。

## E6 原文归档逐数据集数值核对（非训练实验）

| 编号 | E6 |
| 日期 | 2026-12-09 22:30–22:56（下载 22:42 完成，校验通过后提取） |
| 目的 | 补上 6.2 缺失的"原文侧数值"。此前依据"论文只给聚合 SGM"判定绝对差不可计算，本次核查发现作者归档含逐数据集结果，需重新判定 |
| 唯一变化 | 不训练任何模型；只增加一份外部数据与两个提取/对照脚本 |
| 命令 | `curl -L -o data/external/grinsztajn_results.csv.gz "https://darus.uni-stuttgart.de/api/access/datafile/321928"`；`python scripts/extract_paper_reference.py`；`python scripts/make_comparison.py` |
| 数据与划分 | 作者归档 `grinsztajn_results.csv.gz`（91,446,250 B，gzip 校验通过，解压 350,572,008 B，sha256 `603e7671…92b4d74`）。官方描述："Results on the old version of the Grinsztajn et al. (2022) benchmark"，43 个数据集。取 `sweep_name` 以 `_default_0` 结尾的行 = TD 默认配置直接评估，**每数据集 3 个划分**；原文划分为 70/9/21（`train_prop=0.7`、`val_test_prop=0.3`），`model__device=cuda:0` |
| 关键超参 | 不适用（无训练）。口径换算：`error = 1 − accuracy`、`nRMSE = √(1 − R²)`；回归的 √(1−R²) 与归档自带 RMSE 列表自洽（四个模型反推 `std(y) ≈ 18.59` 一致） |
| 代码版本 | `a3136b0`（main）+ 工作区未提交的 `extract_paper_reference.py`、`make_comparison.py` |
| 结果摘要 | 分类：四模型排名 **4/4 一致**，三个 GBDT 绝对差 ≤ 0.0005，RealMLP 复现比原文低 0.0068。回归：RealMLP 原文 0.1273 vs 复现 0.1279（+0.0006），CatBoost 垫底两侧一致，前三名互换但最大差 0.0117 < 10 划分 std。TD/D 方向：**4/4 一致**，含 cpu_act CatBoost 反转（原文 D 低 0.0442、复现低 0.0370） |
| 异常与处理 | ① 首次下载中断（EOFError），断点续传后与元数据 `filesize=91446250` 完全一致，gzip 全量解压通过才使用。<br>② `std_test_score` 在回归里是**原始 RMSE 的标准差**（不是 R² 的），首版脚本按 R² 传播得出 ±0.18 的荒谬区间，已改为从 `test_scores` 的 RMSE 列表按 `std(y)` 归一。<br>③ `david_xgboost_regressor` 在 cpu_act 有两条 `_default_0`（2024-02 与 2024-03 两批），脚本按 `_timestamp` 取较晚一条并记录 `n_duplicate_defaults`。<br>④ 归档中 `david_not_simple` / `david_not_simple_regressor` 判为 RealMLP 的**高置信推断**，不是作者明示：依据是其超参空间逐项吻合 RealMLP 的特征（`hidden_sizes ∈ {[256,256,256], [512], [64×5]}`、`num_emb_type ∈ {pl, none, pbld, plr}`、`add_front_scale`、`ls_eps ∈ {0.1, 0.0}`），且 pytabkit 1.8.0 源码中已无此名（全文检索 131 个文本文件 0 命中），作者代码包亦无。命名本身无一手文档佐证，故不作「非猜测」表述；若该映射有误，6.2 中 RealMLP 一行（原文 0.2154 / 0.1273）即为不可用，其余三个 GBDT 行不受影响。<br>⑤ **不改变 C1–C4 的判定**：冻结标准只看本项目 10 划分结果，原文值只用于解释负结果是否合理 |
| 产物 | `data/external/grinsztajn_results.csv.gz`（不入库）、`results/summary/paper_reference.csv`、`results/summary/paper_vs_repro.csv`、`results/summary/paper_vs_repro.md`、`scripts/extract_paper_reference.py`、`scripts/make_comparison.py` |

> **更正声明**：`docs/diagnosis.md` 阶段 7 与 `docs/reproduction_comparison.md` 旧版 6.2
> 曾判定"原文未公开单数据集数值 → 绝对差不可计算"。该结论**有误**，已在本条与 6.2 一并更正；
> 原始判断保留在修订记录里，不删档。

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
