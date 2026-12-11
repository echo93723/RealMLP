# 分工与 AI 使用声明（DECLARATION）

| 项目 | 内容 |
|---|---|
| 姓名 | 区颖欣 |
| 学号 | 202425330217 |
| 项目 | 复现 *Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data* |
| 组队方式 | 个人独立完成 |

## 1. 成员贡献矩阵

个人独立完成，无合作成员。所有工作包由本人承担：

| 工作包 | 负责人 | 可核查证据 |
|---|---|---|
| 论文阅读与方法图 | 本人 | `docs/paper_fact_card.md`、`docs/architecture.md` |
| 环境与数据 | 本人 | `REPRODUCTION.md`、提交记录、`data/README.md` |
| 基线实验 | 本人 | `configs/default.yaml`、`results/raw/runs.csv` |
| 主方法实验 | 本人 | 同上 |
| 深入分析 | 本人 | `results/figures/`、消融配置 |
| 报告与图表 | 本人 | `REPORT/`、`scripts/make_figures.py` |
| 复跑与答辩 | 本人 | `README.md`、复跑命令自查表 |

## 2. 生成式 AI 使用声明

按指导书 12.4 模板填写：

> 本项目使用 **WorkBuddy（AI 编程助手）** 辅助完成 **代码骨架搭建、依赖排错、绘图与制表脚本、
> LaTeX 版式搭建、文档措辞润色**。使用范围为 **`src/realmlp_repro/` 的初始脚手架、
> `scripts/` 下 9 个绘图与制表脚本、`REPORT/` 的排版文件、`README.md` 与 `docs/` 的结构与措辞**。
> 项目成员通过 **运行完整测试（48 项全部通过）、从原始运行记录重算数字并与已提交表格对账（最大偏差
> 4.6×10⁻⁷）、逐条对照论文原文与作者归档、人工重写关键段落** 验证输出。实验数据、结果筛选、
> 结论判定与最终表述由项目成员负责。

**未使用生成式 AI 的部分**：

- 论文核心方法的理解与复现范围判断（依据论文 §2–§5 与附录 A/C 原文）
- 判定标准（`docs/claim_evidence_map.md`）的设定
- 所有实验的实际运行与结果记录（`results/raw/`）
- 报告中所有定量结论与差异解释

**AI 输出的人工核验记录**：`docs/statement_audit.md` 逐条列出 11 项已修表述与 7 项已声明限制；
`results/summary/chapter4_numbers.md` 给出正文每个数字的字段级出处。按指导书 12.3 的要求，正文在
提交前由本人逐段改写定稿，不以 AI 生成稿直接提交；文中每个定量结论都回查过原始记录。


## 3. 学术诚信自查

- [x] 论文、代码、数据链接均已核实并写入 `README.md` / `REPRODUCTION.md`
- [x] 未把作者代码改名后据为己有；本项目只调用公开发行包
- [x] 每个数字都能追溯到 `results/raw/` 下的原始记录
- [x] 未只保留最好一次运行；失败的运行同样保留并写明原因
- [x] 差异（数据集数量、消融方式、硬件）已在 `docs/differences.md` 主动声明
- [x] 未上传任何密钥、隐私数据或受限数据
