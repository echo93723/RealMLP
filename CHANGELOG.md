# 变更记录（CHANGELOG）

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化版本。

## [Unreleased]

### 计划中
- E4-b 组件消融（去 PBLD 嵌入 / 去缩放层）
- 效率分析图（SGM 误差 vs CPU 训练时间）
- 课程报告与六张必备表格

### Fixed
- 产物写出的换行符统一为 LF（#23）。`make_ablation.py`、`make_e5.py`、
  `make_report_tables.py` 的 CSV/Markdown 与 `realmlp_repro.utils` 的
  CSV/JSON 此前在 Windows 上按平台默认写成 CRLF，重跑后 `git status` 显示已修改
  而 `git diff` 为空；现在四个文件的产物与已提交版本逐字节一致，并新增回归测试
  锁定换行符

## [0.1.0] - 2026-12-09

链路贯通版本（对应指导书 G2 闸门）。

### Added
- 项目骨架：`pyproject.toml`、`.gitignore`、`LICENSE`（MIT + 第三方许可清单）、
  `.env.example`、`.gitattributes`
- CI：`.github/workflows/ci.yml`（ruff check + ruff format --check + pytest，最小权限）
- 数据链路 `data.py`：OpenML API 查 `file_id` → 下载 ARFF → `scipy.io.arff` 解析，
  绕开 sklearn 1.9.1 在整数类别名上的解析缺陷；缺失数值行删除、随机 60/20/20 划分
- 模型工厂 `models.py`：通过 `pytabkit` 公开接口构建 RealMLP-TD / XGB-TD / LGBM-TD /
  CatBoost-TD，按构造函数签名过滤参数，不覆盖 TD 默认值
- 训练编排 `train.py`：单次运行的计时、指标、config 指纹、git commit 落盘；失败也记录
- 指标 `metrics.py`：accuracy / cross-entropy / RMSE / MAE / R² / nRMSE / SGM₀.₀₁
- 汇总 `evaluate.py`：按 `config` 分组的 summary / main_table / sgm_table
- 出图 `scripts/make_figures.py`：误差条图与时间-误差散点图
- 测试：27 个测试（单元 + 集成），含真实拟合的极小样本冒烟
- 文档：`README.md`、`REPRODUCTION.md`、`DECLARATION.md`、`docs/` 下 7 份说明
- 实验记录：`docs/experiment_log.md`、最终自查表、两周任务看板、配置表

### Fixed
- `sklearn.datasets.fetch_openml(data_id=44126)` 抛
  `TypeError: expected string or bytes-like object, got 'int'`（`_arff_parser.py`
  的 `strip_single_quotes` → 整数类别名）；改为自建解析链路
- 冒烟结果与正式结果共用一个 `runs.csv` 会稀释均值；汇总改为按 `config` 分组
- `data.py` 未通过 `ruff format --check`

### Verified
- 数据规模与论文 Table C.24/C.25 一致：bank-marketing 10578×8、cpu_act 8192×22
- E0 冒烟：4 epoch，`status=ok`，RealMLP accuracy 0.7821，单次 1.588 s
