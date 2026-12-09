# E0 冒烟测试证据

对应指导书 5.1：E0 的最低要求是"小数据、少轮次、单次运行"，**必须保存命令、配置、完整日志**。

## 命令

```bash
for m in realmlp xgb lgbm catboost; do
  python -m realmlp_repro.cli train \
    --config configs/smoke.yaml \
    --model "$m" \
    --dataset bank-marketing \
    --seed 0 \
    --results-dir results/smoke
done
```

完整输出见 `results/smoke/smoke.log`（含每次运行的 `Matrix` / `Finished` 行与全部日志）。

## 配置

`configs/smoke.yaml`：4 epochs、batch 256、device cpu、n_threads 14、单数据集、单划分。
正式配置 `configs/default.yaml` 为 256 epochs，两者只差 epoch 与模型清单——这正是 E0 的目的：
用最小预算验证"数据 → 划分 → 拟合 → 指标 → 落盘"整条链路。

## 产物

| 文件 | 内容 |
|---|---|
| `smoke.log` | 四次运行的完整日志（stdout + stderr） |
| `raw/runs.csv` | 4 行汇总记录，字段与正式实验完全一致 |
| `raw/runs/<id>.json` | 每次运行的完整明细（含混淆矩阵、每类表现） |
| `raw/predictions/<id>.csv` | 测试集原始预测 |

## 结果（bank-marketing，4 epochs，seed 0）

| 模型 | accuracy | macro-F1 | train_time_s | peak_memory_mb |
|---|---|---|---|---|
| RealMLP-TD | 0.7821 | 0.7821 | 9.4 | 476.0 |
| XGB-TD | 0.8025 | 0.8024 | 12.9 | 456.7 |
| LGBM-TD | 0.8010 | 0.8010 | 7.1 | 447.4 |
| CatBoost-TD | 0.7987 | 0.7985 | 3.9 | 463.5 |

全部 `status=ok`，`data_sha256=2a6d7032a5e03e84`（两个数据集指纹一致，说明读的是同一份缓存数据）。

## 三条必须说明的边界

1. **4 个 epoch 的分数不代表最终性能**，仅用于证明链路可通。正式结论只取 `results/raw/` 的 256-epoch 结果。
2. **本次冒烟记录于电池供电状态**（`BatteryStatus=1`），`train_time_s` 比插电时偏慢约 1.7 倍。
   该列**不参与 E4-a 效率分析**，效率分析只用 `results/raw/runs.csv` 的插电数据。
3. XGB 在 4 epoch 预算下反而比 RealMLP 慢，原因是 GBDT 的预算是 1000 棵树（与 epoch 无关），
   而 RealMLP 只跑了 4 个 epoch。这不是真实的效率对比，效率结论见 E4-a。
