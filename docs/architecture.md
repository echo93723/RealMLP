# 架构说明

## 数据流

```text
OpenML (data_id 44126 / 44132)
        │  load_frame()
        ▼
  原始表格 DataFrame ──drop_missing_numeric()──► 清洗后表格
        │
        │  make_splits(seed)   60/20/20，分类任务分层
        ▼
 train / val / test ──prepare_splits()──► 目标编码 + 类别缺失填充（统计量仅来自 train）
        │
        ▼
 build_estimator(model, task, seed, train_spec)   # pytabkit 的 TD scikit-learn 接口
        │
        │  fit(X_train, y_train, X_val, y_val)      # 最佳 epoch/迭代在验证集上选
        ▼
   estimator ──predict()/predict_proba()──► metrics（accuracy / nRMSE / …）
        │
        ├─► results/raw/runs.csv          每次运行一行（含 commit、config 哈希、种子、耗时）
        ├─► results/raw/runs/<id>.json    单次运行明细
        └─► results/summary/*.csv         mean/std/SGM 汇总
                    │
                    └─► scripts/make_figures.py ─► results/figures/*.png
```

## 模块职责

| 模块 | 职责 | 不做什么 |
|---|---|---|
| `config.py` | 解析 YAML、校验字段、生成配置指纹 | 不读数据、不建模型 |
| `data.py` | 加载、清洗、划分、编码 | 不训练、不评价 |
| `models.py` | 按 `(model, task)` 实例化估计器，按签名过滤参数 | 不调参、不改超参 |
| `train.py` | 单次运行的编排、计时、落盘 | 不做汇总统计 |
| `evaluate.py` | 汇总 mean/std、跨数据集 SGM | 不出图 |
| `metrics.py` | 指标定义（唯一事实来源） | 不依赖模型库 |
| `utils.py` | 随机种子、日志、commit、CSV 追加 | 不写业务逻辑 |
| `cli.py` | 命令行入口（download / train / summary / smoke） | 不实现算法 |

## 作者代码定位（pytabkit 1.8.0）

指导书 4.5 要求"能定位作者代码中的数据处理、模型、训练与评价入口"。下表每一行都在
安装后的 `.venv/Lib/site-packages/pytabkit/` 中实际核对过，行号对应 pytabkit 1.8.0。

| 环节 | pytabkit 中的位置 | 本项目怎么用 | 是否改动 |
|---|---|---|---|
| 包入口 | `pytabkit/__init__.py`（导出 `*_TD_*` 类） | `models.MODEL_REGISTRY` 按名字取类 | 否 |
| 模型类 | `models/sklearn/sklearn_interfaces.py`：`RealMLP_TD_Classifier`(L347)、`RealMLP_TD_Regressor`(L377)、`LGBM_TD_Classifier`(L461)、`XGB_TD_Classifier`(L559)、`CatBoost_TD_Classifier`(L681) | `models.build_estimator()` 实例化 | 否 |
| TD 超参声明 | 同上文件的 `RealMLPConstructorMixin.__init__`(L43 起) 等 Mixin；参数默认值全为 `None`，由接口层填充 | 只传 `device/random_state/n_epochs/batch_size/n_threads/verbosity` | 否 |
| epoch 预算默认值 | `models/alg_interfaces/nn_interfaces.py:98` `n_epochs = self.config.get('n_epochs', 256)` | 显式传 `n_epochs`（正式 256 / 冒烟 4） | 否 |
| 网络结构 | `models/realmlp/model.py`：`RealMLPConfig`(L15)、`Scale`(L140)、`Activation`(L149)、`RealMLP`(L162) | 原样使用；消融通过 `num_emb_type` / `add_front_scale` 开关 | 否 |
| 训练循环 | `models/realmlp/train.py`，由 `fit()` 经 `alg_interfaces/nn_interfaces.py` 驱动 | 调 `estimator.fit(X_tr, y_tr, X_val, y_val)` | 否 |
| GBDT 接口 | `models/alg_interfaces/{xgboost,lightgbm,catboost}_interfaces.py` | 同一个 `fit()` 接口 | 否 |
| 数据加载 | `bench/data/{tasks.py,get_uci.py,paths.py}` | **不使用**：本项目按论文 §2.2 自建 OpenML ARFF 链路，见 `data.py` | 否 |
| 评价与聚合 | `bench/eval/evaluation.py`（`MultiResultsTable`/`TableAnalyzer`）、`bench/eval/runtimes.py` | **不使用**：本项目在 `metrics.py` 重实现论文口径（accuracy / nRMSE / SGM₀.₀₁） | 否 |
| 结果保存 | `bench/run/results.py` | **不使用**：本项目用 `utils.append_result` / `write_json`，字段见 `RESULT_FIELDS` | 否 |

两条必须交代的边界：

1. **数据与评价没有复用作者代码**，因为论文协议要求"每个数据集 10 个随机 60/20/20 划分"，
   而 pytabkit 的 bench 管线面向它自己的基准表。复用会导致划分不可控，故自建并在
   `docs/differences.md` 登记。
2. **模型与训练全部复用作者代码**，只经公开 scikit-learn 接口调用，不复制、不修改源码。

## 关键设计约束

1. **单一事实来源**：指标只在 `metrics.py` 定义；配置只在 `config.py` 解析；命令只在 `cli.py` 暴露。
2. **可复现优先**：每次运行记录 git commit、配置指纹、种子、线程数、耗时；失败也记录 `status=failed` 与原因。
3. **公平比较**：四个模型共用同一 `prepare_splits` 结果与同一 `TrainSpec`；`n_threads` 固定，避免计时口径不同。
4. **不碰作者源码**：主方法与基线全部通过 `pytabkit` 的公开接口调用，升级或降级只改依赖版本。
5. **测试边界**：`data.py` 与 `metrics.py` 的逻辑用合成数据做单元测试；`models.py` 用极小合成表做集成冒烟，不依赖网络。
