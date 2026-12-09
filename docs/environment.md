# 环境表（指导书 8.4 必备六表之一）

> 表中每一项都是本机实测值，不抄论文、不抄他人环境。查询命令写在「来源」列，任何人可在同一台机器上复现。
> 依赖的精确版本以 `requirements.txt` 为准；`pyproject.toml` 只声明区间。

## 一、硬件与操作系统

| 项目 | 实测值 | 来源 |
|---|---|---|
| 操作系统 | Windows 11 家庭版（中文版），版本 10.0.**26200** | `Get-CimInstance Win32_OperatingSystem` |
| CPU 型号 | Intel Core Ultra 5 125H | `Get-CimInstance Win32_Processor` |
| CPU 核心 / 线程 | **14 核 / 18 线程**（6 P-core + 8 E-core + 2 LP E-core） | 同上 |
| 标称基频 | 1.20 GHz（`MaxClockSpeed` 字段为标称值，非实测频率） | 同上 |
| 实测运行频率 | 4.31–4.34 GHz（`% Processor Performance` 359–362 %） | 性能计数器，见下方说明 |
| 内存 | 31.6 GiB（标称 32 GB） | `Win32_OperatingSystem.TotalVisibleMemorySize` |
| GPU | **无独立 GPU**（Intel 集成显卡，不参与计算） | 设备管理器 |
| CUDA / cuDNN | **不适用**：PyTorch 使用 CPU 轮子，未安装 CUDA | `torch.version.cuda is None` |
| 存储 | 本地 SSD，数据与结果均在本机 | — |

**关于频率的说明**：Windows 的 `Win32_Processor.MaxClockSpeed` 返回 1200 MHz，这是厂商写入的**标称基频**，不是运行时频率。实测需读性能计数器 `\Processor Information(_Total)\% Processor Performance`，其值除以基频得到实际频率；本项目测得 359–362 %，即约 4.31–4.34 GHz。这一点在排查"训练变慢是否由降频引起"时是必要证据（见 `docs/diagnosis.md` 阶段 6）。

## 二、软件栈

| 项目 | 实测值 | 说明 |
|---|---|---|
| Python | **3.12.5** | 虚拟环境 `.venv`，不污染系统 Python |
| 深度学习框架 | **PyTorch 2.15.0+cpu** | 必须是 CPU 轮子；若直接 `pip install torch` 会拉取 CUDA 版，多下载约 2 GB 且无法使用 |
| 论文官方实现 | **pytabkit 1.8.0** | 作者发布版，**未修改任何源码** |
| 科学计算 | numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1 | |
| 机器学习 | scikit-learn 1.9.1 | 划分、指标辅助 |
| 梯度提升基线 | xgboost 3.4.1 / lightgbm 4.7.0 / catboost 1.2.10 | 三者均用 pytabkit 的 TD 默认超参 |
| 绘图 | matplotlib 3.11.2 | 图表全部由脚本生成 |
| 测试与规范 | pytest 9.2.0 / pytest-cov 7.1.0 / ruff 0.17.6 | `pytest -q` → 39 passed；`ruff check` → clean |
| 系统监控 | psutil 7.2.2 | 记录 `cpu_util_pct`、`peak_memory_mb` |

## 三、并行与计时设置

| 项目 | 设置 | 理由 |
|---|---|---|
| torch 线程数 | `torch.set_num_threads(14)` | 14 个物理核，留出 4 个逻辑线程给系统 |
| 实验并发 | **串行**，同一时刻只跑 1 次拟合 | E4-a 用 `train_time_s` 做效率分析，并发会互相抢核、破坏计时可比性 |
| 预热 | RealMLP 每个 `(数据集, 模型)` 组合首条先跑 1 epoch 丢弃 | 消除 Windows 上进程首条拟合的线程池冷启动；实测 188.11 s → 81.36 s，误差不变 |
| 电源 | 全程交流电供电，待机/休眠超时设为 0，合盖不动作 | 首次尝试（E2-0）因电池 + 节电 + 现代待机导致计时失真，已作废 |

## 四、可复现性声明

1. **同一台机器内**：`cpu_util_pct`、`train_time_s` 可比较；相对关系（谁快谁慢、快多少倍）是本项目效率分析的唯一依据。
2. **跨机器**：绝对秒数**不可比**。原文 Figure 2 横轴按每 1K 样本归一，且硬件不同，因此本项目从不把绝对秒数与原文并列。
3. **版本漂移风险**：pytabkit 的 TD 默认值若在后续版本调整，数值会漂移。复跑一律用 `requirements.txt` 的精确版本。
4. **环境重建步骤**：见 `requirements.txt` 头部注释（建 venv → 装 CPU 版 torch → 装依赖 → `pip install -e . --no-deps`）。

## 五、与指导书 8.4「环境表」最低内容的对应

| 8.4 要求 | 本文件位置 |
|---|---|
| 操作系统 | 第一节 |
| Python | 第二节 |
| 框架 | 第二节（PyTorch / pytabkit） |
| CUDA | 第一节（明确写"不适用"及原因） |
| 硬件 | 第一节（CPU 型号、核心数、内存、GPU） |
| 关键依赖 | 第二节（含精确版本与锁定文件指向） |
