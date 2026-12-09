# 配置表（指导书 8.4 必备六表之一）

> 报告正文引用本表说明"每次实验实际用什么配置跑的"。配置只维护在 `configs/*.yaml`，
> 本表是说明文档，不重复定义参数值。

## 1. 配置文件一览

| 配置 | 用途 | 数据集 | 方法 | 划分 | 训练预算 | 拟合次数 |
|---|---|---|---|---|---|---|
| `configs/smoke.yaml` | E0 冒烟，验证链路 | bank-marketing | realmlp | 1（seed 0） | 4 epochs，batch 256 | 1 |
| `configs/default.yaml` | E2 + E3 正式矩阵 | bank-marketing、cpu_act | realmlp / xgb / lgbm / catboost | 10（seed 0–9） | 256 epochs，batch 256（GBDT 见下） | 80 |
| `configs/ablation.yaml` | E4-b 组件消融 | bank-marketing、cpu_act | realmlp × 3 变体 | 3（seed 0–2） | 256 epochs，batch 256 | 18 |
| `configs/e5.yaml` | E5 可选扩展（TD vs 库默认 D） | bank-marketing、cpu_act | xgb_default / lgbm_default / catboost_default | 1（seed 0） | GBDT 1000 棵，无 NN | 6 |

四个配置的 `split`、`train` 字段完全一致，**只有** 数据集、方法、变体、参数集、种子数不同，
以满足"唯一变化因素"要求。E5 的 TD 侧不重跑，直接复用 `configs/default.yaml` 在 seed 0
的同一切分（`results/raw/runs.csv`）。

## 2. 公共字段（`configs/default.yaml`）

| 字段 | 值 | 含义 |
|---|---|---|
| `split.test_size` | 0.2 | 测试集比例 |
| `split.val_size` | 0.2 | 验证集比例（从剩余 80% 中切） |
| `train.n_epochs` | 256 | 与论文 §3 一致 |
| `train.batch_size` | 256 | 与论文 §3 一致 |
| `train.device` | cpu | 本机无 NVIDIA GPU |
| `train.n_threads` | 14 | 物理核数，固定以保证计时可比 |
| `seeds` | 0–9 | 10 个随机划分，与论文 §2.2 的 N_splits=10 一致 |

## 3. 模型超参来源

**关键设计：本项目不手写任何模型的超参数。** 全部使用论文附录 C 给出的 TD 默认值，
由 `pytabkit` 的 `*_TD_*` 类内置；`models.py` 只传运行必需参数
（`device` / `random_state` / `n_epochs` / `batch_size` / `n_threads` / `verbosity`），
不传 `num_emb_type`、`add_front_scale` 等 TD 组件开关——因为 `pytabkit` 构造函数的
默认值是 `None`，显式传 `None` 会覆盖 TD 配置。

| 方法 | 类 | 关键 TD 超参 | 原文出处 |
|---|---|---|---|
| RealMLP-TD | `RealMLP_TD_Classifier` / `RealMLP_TD_Regressor` | 3×256、PBLD 嵌入（dim 4，hidden 16）、缩放层（lr 因子 6）、SELU/Mish、dropout 0.15、wd 0.02、AdamW β₂=0.95、lr 0.04/0.2、coslog₄ + flat_cos | Table A.1 |
| XGB-TD | `XGB_TD_Classifier` / `XGB_TD_Regressor` | `n_estimators=1000`、早停 patience 300、树深与 lr 见原表 | Table C.1 |
| LGBM-TD | `LGBM_TD_Classifier` / `LGBM_TD_Regressor` | 同上预算，叶子数/正则见原表 | Table C.2 |
| CatBoost-TD | `CatBoost_TD_Classifier` / `CatBoost_TD_Regressor` | `n_estimators=1000`、`od_wait=300`、`max_depth` 7/9、`one_hot_max_size` 15/20、`random_strength` 0.8/0.0 | Table C.3 |

> 若需核对某个具体值，直接查 `pytabkit` 对应类的源码默认参数，或论文附录 C 的表格。
> 本表不复制数值，避免与官方实现漂移后产生"文档说 A、代码跑 B"的不一致。

## 4. 消融变体（`configs/ablation.yaml`）

| 变体 | `overrides` | 检验什么 |
|---|---|---|
| `full` | `{}`（不覆盖） | 完整 RealMLP-TD，作为对照 |
| `no_num_emb` | `num_emb_type: none` | 移除 PBLD 数值嵌入的贡献 |
| `no_scale_layer` | `add_front_scale: false` | 移除对角缩放层的贡献 |

> 除被移除的组件外，其余超参与 `full` 完全相同（不重调学习率）。这是与原文
> Figure 1(c) 累积消融的关键差异，已记入 `docs/differences.md`。

## 5. E5 的参数集（`configs/e5.yaml`）

| 模型 | 类 | D 版实际生效的参数 | TD 版（对照，取自主矩阵） |
|---|---|---|---|
| XGB | `XGB_D_*` | 仅 `n_estimators=1000`、`tree_method=hist`，其余 XGBoost 库默认 | `lr=0.08`、`max_depth=6`、`subsample=0.65`、`colsample_bylevel=0.9`、`early_stopping_rounds=300` |
| LGBM | `LGBM_D_*` | 仅 `n_estimators=1000`，其余 LightGBM 库默认 | `lr=0.04`、`num_leaves=50`、`subsample=0.75`、`min_data_in_leaf=40`、`early_stopping_rounds=300` |
| CatBoost | `CatBoost_D_*` | 仅 `n_estimators=1000`，其余 CatBoost 库默认（`lr=0.03`、`depth=6`、`l2_leaf_reg=3`） | `lr=0.08/0.09`、`max_depth=7/9`、`l2_leaf_reg=1e-5`、`one_hot_max_size=15/20`、`early_stopping_rounds=300` |
| RealMLP | — | **不存在** `RealMLP_D_*`：pytabkit 1.8.0 只发布 TD 版本 | 同主表 |

> 「仅 X」是指该类的 `DefaultParams` 只覆盖这一个键；其余全部落到各库自身的默认值。
> 这一行差异本身是 C4 的判读依据：D 版不是"更少的树"，而是"不调参"。

## 6. 复现条件指纹

每次运行把配置的 12 位 sha256 指纹写进 `results/raw/runs.csv` 的 `config_hash` 列。
改了配置但没改文件名时，指纹会变——这可以防止"用 A 配置的结果冒充 B 配置"。
