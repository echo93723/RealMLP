# 表述审计清单

> **目的**：把「推断写成事实」「口径过期」「数字无出处」「措辞过强」四类问题逐条清掉，
> 使报告与文档中的每一句断言都能追到一手依据。
>
> **审计时间**：2026-12-09
> **审计范围**：`docs/` 全部 17 个文档 + `results/summary/*.md` 生成物
> **依据层级**（由强到弱）：
> ① 论文原文（arXiv:2407.04491v3 / 指导书 PDF）
> ② 作者归档（DaRUS doi:10.18419/DARUS-4555）与官方代码
> ③ 本项目实测（80 份 JSON + 预测 CSV，可由脚本重建）
> ④ 由 ③ 推出的判断（必须标注「推测/可能」）

---

## 一、发现并已修正的问题（11 项）

| 编号 | 位置 | 原表述 | 问题类型 | 判定依据 | 处理 |
|---|---|---|---|---|---|
| A1 | `diagnosis.md` 阶段 4 | 「这条曲线**直接说明**……**而是**该方法在这个低维小数据上的容量过剩」 | 推断写成结论，且与同文件阶段 7「该机制仍未证实」自相矛盾 | 只做了 1 次逐轮记录，未做超参敏感性实验（缩小 hidden、提高 dropout、增强正则） | 改为「这组观测**提示**……容量过剩仍是**推测**，未做实验证实」；保留可排除「欠拟合」的结论 |
| A2 | `reproduction_comparison.md` C3 | 「快 **40–100 倍**」 | 数字范围错误 | 实测比值 36.0× / 57.6× / 98.2× | 改为「**36–98 倍**」并标注三个具体值 |
| A3 | `experiment_log.md` E6 ④ | 「`david_not_simple` 为 RealMLP 的作者内部代号……**非猜测**」 | 无一手证据却断言为事实 | 作者代码包 131 个文本文件全文检索 0 命中；pytabkit 1.8.0 源码无此名；仅超参空间吻合 | 改为「**高置信推断**」，列出 4 项吻合特征，并写明「若映射有误，6.2 中 RealMLP 一行不可用，三个 GBDT 行不受影响」 |
| A4 | `diagnosis.md` 阶段 4 表 | 「最小–最大」列 3 行为「—」 | 有数据却留空，等于放弃证据 | 80 份 JSON 可算 | 补齐实测：catboost/bank 0.1886–0.2046，realmlp/cpu 0.1166–0.1413，catboost/cpu 0.1495–0.1982 |
| A5 | `diagnosis.md` 阶段 4 | 「**1.6 倍**」「**0.6 倍**」 | 与清单精度不一致 | 1.65 / 0.61 | 统一为 1.65 / 0.61 |
| A6 | `diagnosis.md` 阶段 4 | 「说明它**不是**『靠某个幸运种子』」 | 由「自身 std 较小」推到「优势稳定」，跨了一步 | 配对胜负显示回归对 XGB 仅 4/10 | 改为「自身波动可控，不等于优势稳定」，并补 0/10、4/10、10/10 三组配对计数 |
| A7 | `reproduction_comparison.md` §四 | 「判定为『证据不足』的项目，正文只能写『未检验 / 原文未公开』」 | 口径过期：归档已补齐，无「证据不足」项 | 6.2 已是实数表 | 重写为三层来源（正文主张 / Figure 2 / 归档值）+ 唯一仍不可比的量（跨机器绝对耗时）+ SGM 退化提醒 |
| A8 | `experiment_log.md` E2-1 ②、E4-b ② | 「**证明**预热只修正计时」「**证明**消融走同一条训练路径」 | 单次观测用「证明」，过强 | 同一随机种子下重跑同值，是「一致」而非「证明因果」 | 改为「说明」，并补一句「仍未做『不加预热再跑一次』的 A/B 对照」 |
| A9 | `diagnosis.md` 阶段 7 | 「归档**证明**方向可重复」 | 同上 | 归档只显示方向，不构成因果证明 | 改为「归档**显示**方向可重复」 |
| A10 | `results/summary/chapter4_numbers.md`（脚本生成） | 「4.2 与原文对照（6.2、**表 4-3**）」 | 引用了不存在的表号 | `report_tables.md` 只有表 4-1 / 5-1 / 5-2 / 5-3 | 改为「（6.2）」，并修正脚本模板，避免重跑时再出现 |
| A11 | `claim_evidence_map.md` C1 | 只写「回归支持」，未提配对胜负 | 结论正确但证据不完整，易被质疑「用均值掩盖分歧」 | 配对计数：对 CatBoost 10/10、LGBM 6/10、XGB 4/10 | 补「补充限制」段：判定标准不变，但「回归支持」只在对比 CatBoost 时稳固 |

---

## 二、核对无误的关键表述（有据可查）

| 表述 | 依据（可复核路径） |
|---|---|
| 论文协议为 **10 个随机 60/20/20 划分** | 论文 §2.2 原文；`docs/differences.md` 对照行 |
| 论文 §5 自承分类上弱于 CatBoost | 论文 §5 原句；`docs/paper_fact_card.md` 局限③ |
| 原文侧为 **70/9/21、3 个划分、GPU** | 归档字段 `train_prop=0.7`、`test_scores` 三个值、`model__device=cuda` |
| `_default_0` 行即 TD 默认配置直接评估 | 归档中这些行超参列留空、仅记 `device`，与 HPO 行结构不同 |
| 归档 **91,446,250 字节**，解压约 350 MB | DaRUS 元数据 `filesize`；本地 gzip 全量解压校验通过 |
| 归档覆盖 **43 个数据集**；`cv_refit.tar.gz` 为 **97.13 GB** | DaRUS 元数据文件清单 |
| 归档中**没有** `david_xgboost_d`，也没有 RealMLP 的 D 版 | 两个数据集的 `model_name` 全量清单（22 个名称） |
| 全部误差数值 | `make_chapter4_numbers.py` 从 80 份 JSON 重算，与 `main_table.csv` 最大偏差 **4.6e-07**（阈值 1e-06） |
| 全部耗时数值 | 同上，最大偏差 **4.0e-04 s**（阈值 1e-03） |
| 消融 Δ 与「3/3、0/3」计数 | `results/summary/ablation_table.csv` |
| E5 的 TD/D 六个数值 | `results/summary/e5_table.csv` |
| pytabkit 实测 **1.8.0** | `pip show pytabkit`；`docs/environment.md` |
| 分类排名 4/4 一致、回归仅 CatBoost 位次一致 | `paper_vs_repro.csv` 的 `rank_paper` / `rank_repro` 列 |

---

## 三、仍然存在的限制（不能靠改措辞消除，只能声明）

| 编号 | 限制 | 影响 | 已写入位置 |
|---|---|---|---|
| L1 | 两侧协议不同（70/9/21 vs 60/20/20，3 vs 10 划分，GPU vs CPU） | 绝对差含协议差异，不能全归因于实现 | 6.2 表下注、`differences.md` |
| L2 | 未做显著性检验，10 个划分非独立重复 | 不能用「显著」，只能说「均值更低 / 配对更优」 | `chapter4_materials.md`、`diagnosis.md` |
| L3 | 「容量过剩」机制未实验证实 | 只能写作推测 | `diagnosis.md` 阶段 4、阶段 7 |
| L4 | `david_not_simple` → RealMLP 为推断映射 | 若映射错，6.2 的 RealMLP 行失效 | `experiment_log.md` E6 ④ |
| L5 | 每个任务只有 1 个数据集，SGM 退化为该数据集误差 | 不可称「基准级 SGM」，不可与 Figure 2 并列 | `chapter4_numbers.md` §4.5、`reproduction_comparison.md` §四 |
| L6 | 峰值内存采整进程 RSS，区分度低（478–509 MB） | 只能写「未观测到数量级差异」 | `report_tables.md` 表 5-2 注、`chapter4_materials.md` §4.4 |
| L7 | 原文 Figure 2 为新版基准的聚合 SGM，归档为旧版基准的逐数据集值 | 两套数不可互相替代，引用时须标明层级 | 6.2 开头说明、`claim_evidence_map.md` 补充段 |

---

## 四、如何复核这份清单

```bash
# 1. 数字：从 80 份原始记录重算，并与 main_table.csv 对账（不一致会直接退出）
python scripts/make_chapter4_numbers.py

# 2. 原文侧：从归档重新提取（需 data/external/grinsztajn_results.csv.gz）
python scripts/extract_paper_reference.py

# 3. 对照：生成 paper_vs_repro.csv / .md
python scripts/make_comparison.py

# 4. 残留扫描：以下命令应只剩「更正记录」类的命中
grep -rn "非猜测\|直接说明\|证明" docs/
```

> 说明：`grep` 命中「更正记录」是正常的——`experiment_log.md` 与
> `claim_evidence_map.md` 特意保留了「早期判断有误」的原文，用于追溯，不属于残留错误。
