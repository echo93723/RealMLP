# 两周任务看板（指导书附录 H）

> 按第 15–16 周排期，每格给出"交付物 + 验收人"。个人独立完成，验收人为任课教师。
> 状态：完成 / 进行中 / 未开始

## 第 15 周

| 时间 | 任务 | 交付物 | 状态 |
|---|---|---|---|
| 第 1 次课 | 读指导书与规范，确认硬性条件 | 选题审批表 14/14 | 完成 |
| 第 1 次课 | 论文初筛与难度排序（6 篇） | 排序对比 + 选择理由 | 完成 |
| 第 2 次课 | 论文三轮阅读 | `docs/paper_reading.md`、`docs/paper_fact_card.md` | 完成 |
| 第 2 次课 | 定位官方代码与数据 | `REPRODUCTION.md`、`docs/data_card.md` | 完成 |
| 第 3 次课 | 环境贯通 + 数据核验（G2） | `requirements.txt`、E0/E1 记录 | 完成 |
| 第 3 次课 | 确定核心主张与判定标准（实验前冻结） | `docs/claim_evidence_map.md` | 完成 |
| 第 4 次课 | 实现代码骨架与测试 | `src/`、`tests/`、CI 绿 | 完成 |
| 第 4–5 次课 | 跑正式矩阵 E2+E3（80 次拟合） | `results/raw/runs.csv` | 完成（80 条全部 `status=ok`） |
| 第 5 次课 | 汇总与主结果表 | `results/summary/` | 完成（`main_table.csv`、`sgm_table.csv`） |

## 第 16 周

| 时间 | 任务 | 交付物 | 状态 |
|---|---|---|---|
| 第 6 次课 | 深入分析：效率（E4-a）+ 组件消融（E4-b） | 分析表、`results/figures/` | 完成（`ablation_table.csv`、`e5_table.csv`、`time_vs_error.png`） |
| 第 6 次课 | 差异诊断（G3） | `docs/differences.md` 定稿 | 进行中（内容已齐，待本人复核定稿） |
| 第 7 次课 | 六张必备表格 + 三张图 | `results/summary/report_tables.md`、`results/figures/` | 完成（六表与图已生成，随正文入稿） |
| 第 7 次课 | 报告初稿（6000–9000 字） | `REPORT/` | 未开始（素材已备，正文待本人撰写） |
| 第 8 次课 | 三层汇报材料（5/10/15 分钟） | `REPORT/slides/` | 未开始 |
| 第 8 次课 | 复跑核对 + 3 个口述问答 | `docs/final_checklist.md` 全部打勾 | 未开始 |
| 第 9 次课 | 冻结 `v1.0.0` 标签 + 提交（G4） | GitHub tag + 提交包 | 未开始 |

## 关键路径与风险

```
环境贯通(G2) 完成 ──► 正式矩阵(E2/E3) 完成 ──► 汇总 完成 ──► 分析(E4) 完成 ──► 报告 未开始 ──► 冻结(G4) 未开始
```

- 已完成部分里最耗时的是正式矩阵（80 次拟合，约 1 小时），已跑完并落盘到
  `results/raw/runs.csv`。若日后需重跑，仍按指导书 13.2 顺序降级：减数据集 →
  减非核心基线 → 缩模型 → 减轮次；**不取消基线、不改判定标准**。
- 当前唯一的长耗时环节是报告正文（约 1 天）。数字与素材已全部备好
  （`results/summary/chapter4_numbers.md`、`docs/chapter4_materials.md` 等），
  分节落笔即可，避免最后一天赶稿。
