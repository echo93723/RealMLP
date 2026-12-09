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

> 本项目使用 **WorkBuddy（AI 编程助手）** 辅助完成 **代码骨架搭建、依赖排错、绘图脚本、
> 文档格式整理**。使用范围为 **`src/realmlp_repro/` 的初始脚手架、`scripts/make_figures.py`、
> `README.md` 与 `docs/` 的结构与措辞**。我们通过 **逐个运行测试（`pytest`）、对照论文原文与
> 官方仓库 README、人工复核每个数字的来源**验证输出。实验数据、结果筛选、结论和最终表述由
> 项目成员负责。

**未使用生成式 AI 的部分**：

- 论文核心方法的理解与复现范围判断（依据论文 §2–§5 与附录 A/C 原文）
- 判定标准（`docs/claim_evidence_map.md`）的设定
- 所有实验的实际运行与结果记录（`results/raw/`）
- 报告中所有定量结论与差异解释

## 3. 学术诚信自查

- [x] 论文、代码、数据链接均已核实并写入 `README.md` / `REPRODUCTION.md`
- [x] 未把作者代码改名后据为己有；本项目只调用公开发行包
- [x] 每个数字都能追溯到 `results/raw/` 下的原始记录
- [x] 未只保留最好一次运行；失败的运行同样保留并写明原因
- [x] 差异（数据集数量、消融方式、硬件）已在 `docs/differences.md` 主动声明
- [x] 未上传任何密钥、隐私数据或受限数据
