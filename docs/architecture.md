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

## 关键设计约束

1. **单一事实来源**：指标只在 `metrics.py` 定义；配置只在 `config.py` 解析；命令只在 `cli.py` 暴露。
2. **可复现优先**：每次运行记录 git commit、配置指纹、种子、线程数、耗时；失败也记录 `status=failed` 与原因。
3. **公平比较**：四个模型共用同一 `prepare_splits` 结果与同一 `TrainSpec`；`n_threads` 固定，避免计时口径不同。
4. **不碰作者源码**：主方法与基线全部通过 `pytabkit` 的公开接口调用，升级或降级只改依赖版本。
5. **测试边界**：`data.py` 与 `metrics.py` 的逻辑用合成数据做单元测试；`models.py` 用极小合成表做集成冒烟，不依赖网络。
