# 数据集说明

本项目只使用公开数据，不下载到仓库内。

| 名称 | OpenML data_id | 任务 | 目标列 | 来源 |
|---|---|---|---|---|
| bank-marketing | 44126 | 分类（二分类） | `Class` | OpenML，Grinsztajn et al. (2022) 基准使用的版本 |
| cpu_act | 44132 | 回归 | `usr` | OpenML，同上 |

- 下载命令：`python -m realmlp_repro.cli download --config configs/default.yaml`
- 缓存位置：`data/raw/<name>.csv`（已在 `.gitignore` 中排除）
- 预处理规则（对应论文 §2.2 与附录 C.3.3）：删除数值缺失的行；类别缺失单独编码为 `__missing__`；
  每个重复独立抽取 60/20/20 的随机划分；所有统计量只在训练集上估计。
- 许可证：两个数据集均通过 OpenML 公开分发，使用时请在报告中引用原数据集页面与
  Grinsztajn et al. (2022)。
