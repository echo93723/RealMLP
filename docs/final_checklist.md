# 最终提交自查表（指导书附录 F + 规范第十一章）

> 提交前逐项自查，答辩时由教师复核。状态列：✅ 满足 / ⏳ 待完成 / ❌ 不满足（须说明补救）。
> 最后更新：2026-12-11（报告定稿、汇报材料与提交包齐备）

## 一、必备材料（指导书 9.1）

| 材料 | 要求 | 位置 | 状态 |
|---|---|---|---|
| 课程报告 | PDF，6000–9000 字，含参考文献与 AI 声明 | `REPORT/` | ✅ 31 页定稿，逐字核对完成 |
| 源代码 | 完整可运行 | `src/realmlp_repro/` | ✅ |
| README | 环境、数据、一键复跑、耗时、预期输出、已知问题、修改清单 | `README.md` | ✅ 耗时已回填实测值 |
| 环境文件 | 依赖版本 | `requirements.txt`、`pyproject.toml` | ✅ + `docs/environment.md` |
| 配置文件 | 每个正式实验独立 | `configs/{default,smoke,ablation,e5}.yaml` | ✅ |
| 原始结果 | CSV/JSON/日志，不筛选 | `results/raw/`、`results/ablation/raw/`、`results/e5/raw/` | ✅ 80 + 18 + 6 条，含逐样本预测 |
| 图表生成脚本 | 可重建 | `scripts/` 下 9 个：`make_figures`、`make_ablation`、`make_e5`、`make_method_figure`、`make_report_tables`、`make_error_analysis`、`extract_paper_reference`、`make_comparison`、`make_chapter4_numbers` | ✅ |
| 误差分析（5.3） | 混淆矩阵、每类指标、误差分箱 | `results/summary/error_analysis.md` + `confusion_matrices.png`、`error_by_bin.png` | ✅ 由 80 条运行记录自动汇总 |
| 原文数值对照（6.2） | 逐项绝对差与趋势 | `results/summary/paper_vs_repro.md` | ✅ 取自作者 DaRUS 归档，非估读 |
| 复现卡 | 论文/代码/数据/目标/差异/命令 | `REPRODUCTION.md` | ✅ 已回填实测状态 |
| 第 4 章数字清单 | 正文每个数字带公式与字段级出处 | `results/summary/chapter4_numbers.md` | ✅ 从 80 份 JSON 重算，与 `main_table.csv` 偏差 4.6e-07 |
| 第 4 章写作素材 | 分节素材、论证顺序、禁止写法 | `docs/chapter4_materials.md` | ✅ 供本人撰写，非成稿 |
| 表述审计 | 推断/口径/出处/措辞四类逐条核对 | `docs/statement_audit.md` | ✅ 11 项已修，7 项限制已声明 |
| 分工与 AI 声明 | 按 12.4 模板 | `DECLARATION.md` | ✅ |

## 二、规范第十一章验收清单

| 检查项 | 验收标准 | 结果 |
|---|---|---|
| 仓库入口 | README 完整，5 分钟内找到安装与最小运行命令 | ✅ |
| 项目结构 | `src`/`tests`/`configs`/`docs` 职责清楚，无根目录脚本堆积 | ✅ |
| 环境 | 干净环境可按文档安装，Python 与依赖范围明确 | ✅ `requirements.txt` + `pyproject.toml` |
| 运行 | 最小示例、训练、评估入口可执行 | ✅ 5 个子命令，均支持 `--help` |
| 质量 | Ruff 格式与检查通过，无死代码与调试残留 | ✅ `All checks passed!` |
| 测试 | pytest 通过，关键逻辑与主流程有测试 | ✅ 48 个测试（含 4 个换行符回归） |
| 复现 | 数据、种子、配置、环境、指标、结果可追溯 | ✅ `runs.csv` 记 commit/指纹/种子/耗时 |
| 数据合规 | 来源、许可证、划分、隐私已说明 | ✅ `docs/data_card.md` |
| 安全 | 无密钥、隐私、绝对路径、大文件 | ✅ `SECURITY.md` + `.gitignore` |
| Git 历史 | 提交清楚，使用分支和 PR，贡献可追踪 | ✅ 每个任务一个分支一个 PR，均过 CI 后合并（截至 #26） |
| CI | main 最新提交的格式、静态检查、测试全部通过 | ✅ 绿 |
| 版本冻结 | 最终标签对应的代码、文档、配置、结果一致 | ✅ `v1.0.0` 已打并推送 |

## 三、学术诚信红线（指导书 12.3）

| 禁止行为 | 本项目做法 | 状态 |
|---|---|---|
| AI 代写报告正文 | 报告由本人撰写；AI 仅用于代码与文档结构 | ✅ |
| 编造/修改实验数据 | 所有数字出自 `results/raw/runs.csv`，脚本可重建 | ✅ |
| 使用无法解释的代码 | `docs/architecture.md` 逐模块说明；答辩前逐文件自查 | ⏳ 答辩前复核 |
| 测试集反复调参 | 判定标准实验前冻结于 `claim_evidence_map.md`；测试集只用于最终汇总 | ✅ |
| 上传隐私数据 | 仅两个公开基准数据集，不含个人信息 | ✅ |

## 四、四道闸门

| 闸门 | 判据 | 状态 |
|---|---|---|
| G1 选题 | 7 个问题答完，评分 ≥11/14；代码、数据、计算三项均不为 0 | ✅ 14/14 |
| G2 链路 | 数据下载成功、预处理完成、E0 冒烟通过、固定 commit/版本 | ✅ 见 `docs/experiment_log.md` |
| G3 证据 | 主方法 + ≥2 基线、≥3 种子、差异表、`results/raw` 完整 | ✅ 主矩阵 80 次 + 消融 18 次 + E5 扩展 6 次 |
| G4 交付 | 六张表、三层汇报、复跑核对、AI 声明、诚信声明 | ⏳ 六表已备（`results/summary/report_tables.md` + `docs/`），报告正文待本人撰写 |

## 五、复跑核对（提交前执行一遍）

```bash
# 1. 干净环境
python -m venv .venv && .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps

# 2. 质量门禁
ruff check . && ruff format --check . && pytest -q

# 3. 最小运行（1 次拟合，确认链路）
python -m realmlp_repro.cli smoke --config configs/smoke.yaml

# 4. 从原始结果重建汇总与图表（不需要重训）
python -m realmlp_repro.cli summary --runs results/raw/runs.csv --out results/summary
python scripts/make_figures.py
python scripts/make_ablation.py
python scripts/make_e5.py
python scripts/make_report_tables.py

# 5. 核对报告中的每个数字与 results/summary/*.csv 一致
```

## 三、答辩准备

| 检查项 | 位置 | 结果 |
|---|---|---|
| 三层汇报材料（5/10/15 分钟） | `REPORT/slides/{README,5min,10min,15min}.md` | ✅ |
| 3 个口述问答预案 | `docs/oral_qa.md` | ✅ |
| 提交包清单与核对顺序 | `docs/SUBMISSION.md` | ✅ |
| 版本冻结与标签 | `v1.0.0`，`git tag -l` 可查 | ✅ |
