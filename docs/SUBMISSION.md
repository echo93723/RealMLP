# 提交包清单与核对（G4）

对应任务看板第 9 次课「冻结 v1.0.0 标签 + 提交」。提交包按指导书 9.1 组装，教师无需追问即可找到报告、核心代码、复跑命令和数字出处。

## 包位置

```
../202425330217_区颖欣_提交包.zip
```

ZIP 内顶层即为下列材料，`data/raw/` 的 92 MB 原始数据不打包，按 `data/README.md` 的 OpenML `data_id` 与 sha256 下载；逐样本预测已随 `results/raw/predictions/` 打包。

## 材料与位置

| 材料 | 指导书 9.1 要求 | 包内位置 |
|---|---|---|
| 课程报告 | 正文、参考文献、AI 声明完整 | `202425330217_区颖欣_课程报告.pdf`（31 页） |
| 源代码 | 含新增与修改代码，无缓存与权重 | `src/realmlp_repro/` |
| 测试 | 关键逻辑与主流程可测 | `tests/unit/`、`tests/integration/` |
| 绘图与制表脚本 | 图表可重建 | `scripts/` 下 9 个脚本 |
| README | 环境、数据、命令、耗时、预期输出、已知问题 | `README.md` |
| 复跑卡 | 一键复跑命令与逐项核对 | `REPRODUCTION.md` |
| 环境与依赖 | 关键版本与硬件 | `requirements.txt`、`pyproject.toml`、`docs/environment.md` |
| 配置 | 每个正式实验完整参数 | `configs/{default,smoke,ablation,e5}.yaml` |
| 原始结果 | CSV/JSON/日志，不筛选 | `results/raw/`、`results/ablation/raw/`、`results/e5/raw/`、`results/smoke/raw/` |
| 图表 | 由结果文件生成 | `results/figures/` 7 张 PNG |
| 数字出处 | 正文每个数字字段级溯源 | `results/summary/chapter4_numbers.md` |
| 提交自查 | 附录 F 十六条 + 版本冻结 | `docs/final_checklist.md`、报告附录 F |
| 汇报材料 | 答辩 PPT 单独交付 + 5/10/15 分钟三档讲稿 | 提交包内 `REPORT/答辩PPT/答辩PPT.pptx`；仓库内 `REPORT/slides/{README,5min,10min,15min}.md` |
| 口述问答 | 3 题预案与复跑核对点 | `docs/oral_qa.md` |
| 分工与 AI 声明 | 按 §12.4 模板 | `DECLARATION.md`、`docs/statement_audit.md` |
| 数据说明 | 来源、许可证、规模、下载与校验 | `data/README.md`、`docs/data_card.md` |
| 安全说明 | 无密钥、无隐私数据 | `SECURITY.md`、`.gitignore` |

## 版本冻结

- 标签：`v1.0.0`，指向报告定稿、图表重建与提交清单齐备后的提交。
- 标签推送：`git push origin v1.0.0`；本地可用 `git tag -l` 核对，远端可用 `git ls-remote --tags origin` 核对。
- 历史标签 `code-v0.1.0` 仅标记早期代码版本，不作为提交版本。

## 核对顺序

1. `unzip -l ../202425330217_区颖欣_提交包.zip` 核对文件齐全。
2. `md5sum -c md5.txt` 核对报告与关键产物。
3. 解压后 `pip install -r requirements.txt`，`pytest -q` 应 48 项通过。
4. 按 `REPRODUCTION.md` 在空目录复跑最小命令，对照 `results/summary/main_table.csv`。
5. 报告每个数字回查 `results/summary/chapter4_numbers.md`，正文引用回查报告第四章表 V 至表 VII。
