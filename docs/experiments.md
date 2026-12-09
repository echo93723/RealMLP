# 实验矩阵

对应指导书第 5 章的 E0–E4。每次正式实验前先写下目的、唯一变化因素、预期现象与判定标准。

| 编号 | 回答的问题 | 配置 | 规模 | 产物 |
|---|---|---|---|---|
| **E0** 冒烟 | 数据与代码链路能否跑通 | `configs/smoke.yaml`（4 epochs、1 数据集、1 划分、仅 RealMLP） | 1 次拟合 | `results/raw/runs.csv` 首行、环境清单、冒烟日志 |
| **E1** 数据与指标核验 | 输入与评价是否与论文一致 | 数据卡 + 手算核对 | 无需训练 | 实际行数/特征数/类别数；指标小样例单测 |
| **E2** 基线复现 | 参照结果是否可信 | `configs/default.yaml`，models=[xgb,lgbm,catboost] | 3 模型 × 2 数据集 × 10 划分 = 60 次 | 基线误差、耗时 |
| **E3** 主方法复现 | 核心性能主张是否成立 | 同上，models=[realmlp] | 1 模型 × 2 数据集 × 10 划分 = 20 次 | 主结果表、原文对照表 |
| **E4-a** 效率分析 | 收益是否值得时间代价 | 复用 E2/E3 的 `train_time_s` | 0 次新增 | `results/figures/time_vs_error.png` |
| **E4-b** 组件消融 | 组件是否真的贡献性能 | 完整 / 去 PBLD 嵌入 / 去缩放层，各 3 个划分 | 3 变体 × 2 数据集 × 3 划分 = 18 次 | 消融表与误差条图 |
| **E5** 可选扩展 | TD 调优默认值是否优于库默认值（D） | `configs/e5.yaml`（3 个 GBDT 的 D 版；TD 侧直接取主矩阵 seed 0 的同一切分） | 3 模型 × 2 数据集 × 1 划分 = 6 次 | `results/e5/`、`results/summary/e5_table.csv`、图 5-2 |

## 公平比较七项检查（逐条对照）

| 检查项 | 本项目做法 |
|---|---|
| 相同训练/验证/测试划分 | 四个模型共用 `prepare_splits` 的同一次输出；索引已落盘到 `data/splits/<数据集>_s<种子>.csv`，第三方可逐行核对 |
| 输入信息与预处理相同 | 同一 `SplitFrames`；方法特有处理由 pytabkit 内部统一完成 |
| 指标实现与平均方式相同 | 单一 `metrics.py`；汇总只用 `evaluate.summarize` |
| 调参预算相同 | 全部使用 TD 默认值，不做逐数据集调参；预算写入 `TrainSpec` |
| 效率比较同硬件同口径 | 同一台机器、固定 14 线程、`fit()` 墙钟时间、训练与预测分开计时 |
| 固定种子并保存全部运行 | 种子 0–9 全跑，`results/raw/runs.csv` 不筛选、不只留最好一次 |
| 协议变化进入差异表 | 全部差异见 `docs/differences.md` |

## 计时口径

- `train_time_s`：从调用 `fit()` 到返回的墙钟时间，包含内部预处理与验证集选 epoch。
- `predict_time_s`：测试集 `predict()` 的墙钟时间。
- 不把数据下载、进程启动算入训练时间；固定 `torch.set_num_threads(14)`。
- **预热**：RealMLP 在每个 `(数据集, 模型)` 组合的首条拟合前，先跑 1 个 epoch 并丢弃（不计入
  `train_time_s`），随后 `seed_everything(seed)` 重置随机状态再正式计时。原因见
  `docs/diagnosis.md` 阶段 6：未预热时首条拟合的并行度仅 197.5 %，预热后回到 1242.5 %，
  而误差不变（0.2150）。GBDT 不做预热，因其单次 0.75–8 s，无冷启动现象。
- 同一配置重复 10 次划分，报告 mean ± std，不用单次最好值。

## 指标与统计报告口径（指导书 5.3）

主指标之外，**必须补充的项**按下表落实，全部由脚本从 `results/raw` 生成，不手填：

| 任务 | 主指标 | 必须补充 | 本项目落地位置 |
|---|---|---|---|
| 分类 | accuracy | `macro_f1`、**混淆矩阵**、**每类 precision / recall / F1 / support** | `metrics.confusion_matrix` / `per_class_scores` → JSON 的 `confusion_matrix`、`per_class`；CSV 的 `macro_f1` |
| 回归 | nRMSE（主）、RMSE / MAE / R² | **误差分布**（`err_mean/std/p05/p25/p50/p75/p95/max_abs`）、**按预测值分箱的分组误差**（MAE / RMSE / bias） | `metrics.error_quantiles` / `binned_error` → CSV 的 8 个 `err_*` 列；JSON 的 `error_bins` |

配套规则：

- **种子数**：10 个固定种子（0–9），报告 **mean ± std**，并保留全部 10 次原始结果，不只留最好一次。
- **不平衡检查**：bank-marketing 两类各 5289 条（完全平衡），因此"只报 accuracy"在本数据集上不构成
  误导性报告；但仍报 `macro_f1` 与每类指标，使结论不依赖这一巧合。
- **量纲**：回归主指标用 nRMSE（无量纲），跨数据集聚合才可加；绝不对 RMSE 直接跨数据集平均。
- **显著性检验**：本项目 **不做** 显著性检验（10 个划分是同一数据的重复划分，不是独立样本），
  因此报告只陈述均值差与标准差，不下"显著优于"的判语。若后续要做，须同时报告效应量。

## 每次正式实验的标准动作（指导书 5.4）

| 阶段 | 动作 | 本项目落地 |
|---|---|---|
| 实验前 | 写下目的、唯一变化因素、预期现象、判定标准 | `docs/claim_evidence_map.md` 的 C1–C4 **实验前冻结**；`docs/experiments.md` 的矩阵表 |
| 运行前 | 确认代码 commit、配置、数据版本、种子、输出目录 | `run_one()` 自动写入 `git_commit`、`config_hash`、`data_sha256`、`seed`、`predictions_path` |
| 运行中 | 自动保存日志、资源占用、异常信息 | `results/raw/train.log`；`cpu_time_s` / `cpu_util_pct` / `peak_memory_mb`；失败也写 `status=failed` + `error` |
| 运行后 | 登记实验编号、主要结果、失败原因、下一步 | `docs/experiment_log.md`（附录 E 格式，E0 / E1 / E2-0 已登记） |
| 汇总时 | 由脚本读取原始 CSV / JSON 生成图表，禁止手工改数字 | `evaluate.summarize()` 与 `scripts/make_figures.py` |

## 资源预算与并行原则（指导书 5.5）

- **先估后跑**：E0 实测单次耗时 → 再算 `方法数 × 数据集数 × 种子数 × 设置数`。
  正式矩阵 = 4 方法 × 2 数据集 × 10 种子 = **80 次**；消融 = 3 变体 × 2 数据集 × 3 种子 = **18 次**。
- **不并行跑本次矩阵**：本机为 14 核 CPU，RealMLP 单次已占满约 7 核（实测 `cpu_util_pct ≈ 712%`）。
  再并行会互相抢核，**墙钟计时失去可比性**，而 E4-a 的效率分析正是用这一列。因此本项目
  **串行执行**，用"固定线程数 + 独占机器"换取计时可比，这比缩短总时长更重要。
- **独立输出目录**：正式矩阵写 `results/raw/`，消融写 `results/ablation/`，冒烟写 `results/smoke/`，
  E5 扩展写 `results/e5/`，四者在汇总时按 `config` 列或文件路径分组，互不稀释。
- **失败不吞**：任何一次 `status=failed` 都保留在 CSV 中，并在实验日志登记原因与下一步。
