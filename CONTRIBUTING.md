# 贡献规范（CONTRIBUTING）

> 对应《Python 与 GitHub 工程代码规范》第七章与 8.2。本项目为**个人独立完成**，
> 但仍按多人协作标准执行，以保证每一步都可审查、可回滚。

## 1. 分支策略

从最新 `main` 创建短生命周期分支，分支名带 Issue 号：

| 前缀 | 用途 | 示例 |
|---|---|---|
| `feature/` | 新增功能 | `feature/1-data-pipeline` |
| `fix/` | 缺陷修复 | `fix/3-summary-config-grouping` |
| `docs/` | 文档修改 | `docs/2-reproduction-docs` |
| `experiment/` | 探索性实验，成熟后整理再合并 | `experiment/6-formal-matrix` |

禁止直接在 `main` 上开发。唯一的例外是空仓库的**首次骨架提交**（本仓库为 `511f76d`），
因为此时尚不存在可供 PR 比较的基线分支。

## 2. 提交信息

采用简化的 Conventional Commits：`type(scope): summary`。

- `type` 取 `feat` / `fix` / `docs` / `test` / `refactor` / `perf` / `ci` / `chore`
- `summary` 用中文或英文描述**结果**，不写"update""修改一下""final"
- 一次提交只解决一个逻辑问题；禁止把重构、新功能、全仓库格式化混在一个提交里
- 正文说明原因与验证方式

## 3. Pull Request 流程

1. 先建 Issue（背景、目标、验收条件、负责人、截止时间）
2. 从最新 `main` 建分支，小步提交
3. 推送后开 PR，标题表达结果，正文写 `Closes #<issue>`
4. 按 `.github/PULL_REQUEST_TEMPLATE.md` 填写变更内容、验证方法、结果影响、风险
5. 等 CI 变绿（`ci` 工作流的 `quality` job）
6. 用 **Squash merge** 合并，合并后删除分支

## 4. 提交前本地检查

```bash
ruff format .
ruff check .
pytest -q

# 模拟 CI 的只检查模式
ruff format --check .
ruff check .
pytest --cov=realmlp_repro --cov-report=term-missing
```

四项必须全部通过才能推送。

## 5. 标签约定

GitHub 新仓库自带标签有限，本项目使用如下映射（等价于课程建议的
`bug / feature / docs / experiment`）：

| 课程建议 | 本仓库实际标签 | 用于 |
|---|---|---|
| `bug` | `bug` | 缺陷修复 |
| `feature` | `enhancement` | 功能开发 |
| `docs` | `documentation` | 文档 |
| `experiment` | `enhancement` + 标题前缀 `[experiment]` | 实验运行 |
| `priority-high` | Issue 正文「优先级」字段 | 阻塞后续工作的问题 |

## 6. 实验类改动的额外要求

- 任何影响结果的改动（配置、预处理、模型参数、指标实现）必须在 PR 正文写明
  **"结果影响"**：改了哪个配置项、影响哪些结果、是否需要重跑
- 重跑前先更新 `docs/experiment_log.md` 的登记行
- 禁止只提交最好的那次运行；`results/raw/` 全量入库

## 7. 不可提交的内容

密钥、Token、`.env`、个人隐私、`data/raw/` 下的原始数据、`.venv/`、模型权重
（`*.pt`）、绝对路径。`results/raw/` 与 `results/summary/` 属于复现证据，**必须**入库。
