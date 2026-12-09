# 论文研读记录（指导书 3.1–3.4）

> 指导书要求"每一轮都要产生可检查的输出"。本文件按 3.1 的三轮、3.3 的转化表、3.4 的目标句式
> 逐节落地；3.2 事实卡见 `paper_fact_card.md`，3.5 主张-证据映射见 `claim_evidence_map.md`。
>
> 论文：D. Holzmüller, L. Grinsztajn, I. Steinwart.
> *Better by Default: Strong Pre-Tuned MLPs and Boosted Trees on Tabular Data*.
> NeurIPS 2024. arXiv:2407.04491v3。
>
> 所有公式、数字均摘自已下载的论文原文（本地 `data/paper/2407.04491v3.pdf`），
> 括号内标注章节或表号，便于逐条回查。

---

## 第一轮 识别

阅读范围：标题、摘要、引言、结论、Table 1、Figure 1、Figure 2。

### 1.1 一句话问题

**能否用"一次元调优得到的默认超参"，让 MLP 在表格数据上与 GBDT 直接可比，从而免去逐数据集的
超参搜索？**（§1）

现有方法的不足（作者原话归纳）：深度表格模型往往需要大量调参才有效，而 GBDT 开箱即用；
已有基准（Shwartz-Ziv & Armon）存在"自家数据集上偏好自家方法"的偏差（§2.1）。

### 1.2 三条贡献

| 编号 | 贡献 | 原文依据 |
|---|---|---|
| **A** | 提出 **RealMLP**：一套可复用的表格 MLP 结构与训练技巧（预处理、数值嵌入、缩放层、参数化、调度、初始化） | §3；Figure 1(a)(b) |
| **B** | 在 **118 个元训练数据集**上元调优出 RealMLP 与 XGB/LGBM/CatBoost 的 **TD 默认超参**，并在 **90 个不相交的元测试数据集**上验证可迁移 | §4；Table 1 |
| **C** | 证明"对默认方法做算法选择/集成"比"单方法 HPO"具有更好的时间-性能权衡；部分技巧可迁移到 TabR（RealTabR-D） | §5；Figure 2 |

> 注意区分：贡献 **B** 是"给出默认超参"，不是"提出新算法"。本项目复现的是 **B + A**，
> 不涉及 HPO 搜索本身（差异见 `docs/differences.md`）。

### 1.3 一项核心主张

> 在固定 60/20/20 划分、每个数据集 10 次重复的协议下，**RealMLP-TD 的 SGM 误差不高于默认
> GBDT（XGB-TD / LGBM-TD），与 CatBoost-TD 相当；并且在 CPU 上处于更优的时间-精度位置。**

原文对该主张的限定（必须一并记住，否则会过度解读）：

- 在 **Grinsztajn 基准的分类**上，RealMLP **弱于 CatBoost**，作者明确承认（§5）；
- 在 **回归**上与 CatBoost-TD 相当（§5）；
- 用 AUROC 而非错误率作指标时，label smoothing 可能有害，结论会偏向 GBDT（§3、附录 B.5）。

### 1.4 主表主图定位

| 证据 | 内容 | 本项目的用法 |
|---|---|---|
| **Figure 1(a)** | RealMLP-TD 的预处理与网络结构示意 | 第二轮流程图的对照底稿 |
| **Figure 1(b)** | coslog₄ 与 flat_cos 两条调度曲线 | 说明"多周期 + 平坦尾部"的用意 |
| **Figure 1(c)** | 组件**累积**消融（逐步加入） | 本项目改为**逐项移除**（差异 D3） |
| **Figure 2** | 六个基准上 SGM 误差 vs **CPU 训练时间** | E4-a 的图形式复现 |
| **Table 1** | 各基准的数据集数、样本量、特征数、类别数 | E1 核验数据集规模的依据 |
| **Table C.1–C.3** | XGB-TD / LGBM-TD / CatBoost-TD 的完整超参 | 基线的 `overrides` 来源 |
| **Table C.24 / C.25** | Grinsztajn 基准的 OpenML data_id 清单 | 选数据集的依据（44126 / 44132） |

---

## 第二轮 理解

阅读范围：§2.2（协议与聚合）、§3（方法与公式）、附录 A（Table A.1 完整超参）、附录 C（基线超参）。

### 2.1 方法流程图

```mermaid
flowchart TD
    A["原始表格<br/>数值列 + 类别列"] --> B{"类别列基数"}
    B -->|"≤ 8（不含缺失）"| C["One-hot 编码<br/>二值列编码为 {-1, +1}"]
    B -->|"> 8"| D["类别嵌入层<br/>维度 8，N(0,1) 初始化"]
    B -->|"含缺失"| E["缺失 → 单独一类 / 0"]

    C --> F["数值预处理（逐列）<br/>s_j = 1/(q_3/4 − q_1/4)<br/>x ← f(s_j · (x − q_1/2))<br/>f(x) = x / sqrt(1 + (x/3)²)"]
    F --> G["PBLD 数值嵌入<br/>x_i ↦ [x_i, W·cos(2πw·x_i + b) + b] ∈ R⁴"]

    D --> H["拼接全部特征"]
    G --> H
    E --> H
    H --> I["缩放层（对角）<br/>x_out = s_i · x_in<br/>s_i 初始化为 1，lr 因子 6"]
    I --> J["线性层 ×4（3 个隐藏层 256）<br/>NTP: z = d_l^(−1/2) W x + b"]
    J --> K["参数化激活<br/>σ_α(x) = (1−α)x + ασ(x)<br/>SELU(分类) / Mish(回归)，α 初始化为 1"]
    K --> L["Dropout p=0.15<br/>flat_cos 调度"]
    L -->|"重复 3 次"| J
    L --> M["输出层<br/>分类: softmax + 交叉熵 + label smoothing 0.1<br/>回归: 单输出 + MSE（目标标准化，测试时裁剪到训练范围）"]

    M --> N["训练 256 epochs / batch 256<br/>AdamW β1=0.9, β2=0.95, wd 0.02<br/>lr 调度 coslog₄"]
    N --> O["不做早停：训练满 256 轮后<br/>回选验证误差最低的 epoch（并列取最后一个）"]
```

> **报告中使用的自绘图**：`results/figures/method_flow.png`，由 `scripts/make_method_figure.py`
> 生成（10 个节点 + 右侧参数旁注），内容与上面这张 mermaid 图一致，**不是**截取原论文 Figure 1。
> 实测确认「不做早停、跑满 256 轮」属实：一次完整训练的验证日志到 `Epoch 256/256` 为止，
> 最佳 epoch 出现在中途（例如 bank-marketing 的 s0 在第 67 轮取到最低验证错误），
> 之后继续训练到 256 轮再回选。

### 2.2 符号表

| 符号 | 含义 | 出处 | 本项目对应实现 |
|---|---|---|---|
| `x_1,…,x_n` | 某一列（特征）的 n 个取值 | §3 预处理 | `data.py` 的列向量 |
| `q_p` | 该列的 p 分位数，`p ∈ [0,1]` | §3 | 由 `pytabkit` 内部计算（只用训练集） |
| `s_j` | 该列的**稳健缩放因子**，三档：`1/(q_3/4−q_1/4)`；退化时 `2/(q_1−q_0)`；再退化取 0 | §3 | 同上；注意与缩放层的 `s_i` 同名但含义不同 |
| `f(·)` | **平滑裁剪** `f(x)=x/√(1+(x/3)²)`，把输入压进 `(−3,3)` | §3 | 同上 |
| `d_l` | 第 l 层输入的维度 | §3 NTP | 由输入特征数自动决定 |
| `W^(l), b^(l)` | 第 l 层的权重矩阵与偏置 | §3 | `torch.nn.Linear` |
| `s_i` | **缩放层**第 i 个可学习对角元 | §3 缩放层 | `add_front_scale=True` |
| `α_i` | **参数化激活**中第 i 个神经元的系数 | §3 | `use_parametric_act=True` |
| `σ` | 基础激活函数：分类 SELU，回归 Mish | §3 | 由 TD 默认值指定 |
| `w_emb^(1,i), b_emb^(1,i)` | PBLD 中第 i 个特征的周期项参数，`∈ R^16` | §3 | `num_emb_type="pld"` |
| `W_emb^(2,i), b_emb^(2,i)` | PBLD 第二层参数，`W ∈ R^{3×16}`，`b ∈ R^3` | §3 | 同上（输出 3 维 + 原值 = 4 维） |
| `t` | 归一化训练进度 `iteration / #iterations ∈ [0,1]` | §3 超参 | 内部 |
| `coslog_k(t)` | 多周期学习率调度 `½(1−cos(2π log₂(1+(2k−1)t)))`，取 `k=4` | §3 | `lr_sched="coslog4"` |
| `flat_cos(t)` | 正则强度调度 `½(1+cos(π(max{1,2t}−1)))`，前段平坦后段余弦衰减 | §3 | `wd_sched` / `dropout_sched` |
| `ε` | 两处用法：label smoothing `ε=0.1`；SGM 平移量 `ε=0.01` | §3 / §2.2 | `metrics.sgm(eps=0.01)` |
| `N_splits` | 每个数据集的随机划分数 `=10` | §2.2 | `configs/default.yaml` 的 `seeds: 0…9` |
| `err_ij` | 数据集 i 第 j 个划分上的误差 | §2.2 | `evaluate.error_column()` |
| `w_i` | 数据集 i 的聚合权重；在元测试集与 Grinsztajn 基准上取 `1/N_datasets` | §2.2 | `metrics.sgm()` 等权 |
| `SGM_ε` | 平移几何平均 `exp(Σ_i w_i · (1/N_splits) Σ_j log(err_ij+ε))` | §2.2 | `metrics.sgm()` |
| `nRMSE` | `RMSE / std(targets) = √(1−R²)` | §2.2 | `metrics.nrmse()` |

### 2.3 模块输入输出

| 模块 | 输入 → 输出 | 关键超参（Table A.1，RealMLP-TD） |
|---|---|---|
| 类别处理 | 类别列 → one-hot 块 / 8 维嵌入 | one-hot 上限 8（不含缺失）；嵌入维度 8，`N(0,1)` 初始化 |
| 数值预处理 | 数值列 → 稳健缩放 + 平滑裁剪后的同维向量 | 无超参（分位数由训练集算） |
| PBLD 数值嵌入 | 单个标量 `x_i` → `R^4`（原值 1 维 + 周期项 3 维） | 嵌入维度 4，隐藏维度 16，周期项初始化 std 0.1 |
| 缩放层 | `R^d → R^d` | 初始化为 1.0；学习率因子 6 |
| 线性层 ×4 | `R^{d_l} → R^{256}`（最后一层到输出维度） | 隐藏层 `[256,256,256]`；NTP；权重/偏置数据依赖初始化（bias 用 he+5） |
| 参数化激活 | `R^{256} → R^{256}` | SELU（分类）/ Mish（回归）；`α` 初始化为 1.0；lr 因子 0.1 |
| Dropout | `R^{256} → R^{256}` | 基础值 0.15，`flat_cos` 调度 |
| 输出层 | `R^{256} → R^{n_classes}` 或 `R^1` | 分类 label smoothing 0.1；回归目标标准化 + 测试时裁剪 |
| 优化器 | 参数 → 更新量 | AdamW，`lr` 基础 0.04（分类）/0.2（回归），`β=(0.9,0.95)`，`ε=1e-8`，`wd=0.02`（`flat_cos` 调度，bias 因子 0） |
| 训练循环 | 数据 + 配置 → 训练好的模型 | 256 epochs，batch 256，`coslog4`；按验证误差回选最佳 epoch（并列取最后） |

---

## 第三轮 复现

阅读范围：§2.2、§3、附录 A/C、官方仓库 `pytabkit` 的 README 与 TD 配置。

### 3.1 原文协议表

| 项目 | 原文设置 | 出处 | 本项目 |
|---|---|---|---|
| 基准构成 | 6 个：元训练/元测试 × {分类, 回归} + Grinsztajn {分类 18, 回归 28} | Table 1 | 只取 **Grinsztajn** 中的 2 个数据集 |
| 数据集规模范围 | 1K–500K 样本；Grinsztajn 基准限制训练集 ≤10K | §2、Table 1 | bank-marketing 10578 行、cpu_act 8192 行，均在范围内 |
| 划分 | 每数据集 **10** 个随机 **60/20/20** 划分 | §2.2 | 完全一致，`seeds 0–9` |
| 分类指标 | 分类错误率 `100%−accuracy`（或 `1−AUROC`） | §2.2 | 取**分类错误率**（与主张口径一致） |
| 回归指标 | `nRMSE = RMSE/std(y) = √(1−R²)` | §2.2 | 一致 |
| 聚合 | `SGM_{ε=0.01}`，`w_i = 1/N_datasets` | §2.2 | 一致（`metrics.sgm`） |
| MLP 预算 | 256 epochs，batch 256 | §3、Table A.1 | 一致 |
| GBDT 预算 | `n_estimators=1000`，`od_wait=300`（验证集早停） | Table C.1–C.3 | 由 TD 默认值给出，不额外覆盖 |
| 基线超参 | XGB-TD / LGBM-TD / CatBoost-TD 全量超参见附录 C | Table C.1–C.3 | 直接用 `pytabkit` 的 TD 默认（与表一致） |
| 调参预算 | **不做**逐数据集 HPO，全部用 TD 默认 | §1、§4 | 一致（这是本文的核心卖点，必须保持） |
| 数值缺失 | 删除含缺失数值的行 | §2.1 | `drop_missing_numeric()` |
| 类别缺失 | 编码为单独一类 | §2.1 | `__missing__` |
| 特征标准化统计量 | 只来自训练集 | 隐含于 §3 | `prepare_splits` 保证 |
| 计时口径 | CPU 训练时间，按每 1K 样本归一后作图 | Figure 2 横轴 | 记录绝对秒数，图注说明"本机相对比较"（差异 D2） |
| 随机性 | 未规定统一种子，仅规定 10 个划分 | §2.2 | 固定 `seeds 0–9` 并全部落盘 |

### 3.2 运行命令

| 目的 | 原文仓库（pytabkit） | 本项目 |
|---|---|---|
| 装环境 | `pip install pytabkit` | `pip install -e ".[dev]"`（含 CPU 版 torch） |
| 单模型拟合 | `RealMLP_TD_Classifier(**kwargs).fit(X, y, X_val, y_val)` | `python -m realmlp_repro.cli train --config configs/default.yaml` |
| 冒烟 | — | `python -m realmlp_repro.cli smoke --config configs/smoke.yaml` |
| 汇总 | 论文脚本（`dholzmueller/pytabkit` 的 benchmark 模块） | `python -m realmlp_repro.cli summary --runs results/raw/runs.csv --out results/summary` |
| 出图 | Figure 2 由 benchmark 结果生成 | `python scripts/make_figures.py` |

> 本项目**不修改**作者源码，只调用 `pytabkit` 的公开 scikit-learn 接口（差异 D1）。

### 3.3 预期结果与风险（实验前写下）

**预期（先写死，事后只填实测）**

1. 分类（bank-marketing）：RealMLP-TD 的错误率应**低于 XGB-TD 与 LGBM-TD**，但**可能略高于
   CatBoost-TD** —— 依据是原文 §5 明确承认在 Grinsztajn 分类上弱于 CatBoost。
2. 回归（cpu_act）：RealMLP-TD 的 nRMSE 应与 CatBoost-TD **相当**。
3. 效率：RealMLP-TD 训练时间应显著**短于** CatBoost-TD，与 LGBM-TD 同量级 —— 依据 Figure 2
   的时间轴位置。
4. 消融：去掉 PBLD 嵌入或去掉缩放层后，误差应**上升**（幅度可能小于 1%，因为二者都不是主导
   因素——原文附录 B 报告缩放层约带来 1.2% 改善）。

**风险登记**

| 风险 | 触发信号 | 预案 |
|---|---|---|
| pytabkit 版本行为与论文不一致 | 冒烟阶段 full 变体指标明显异常 | 固定版本并记录 `pip freeze`；不擅自改超参去"凑"结果 |
| CPU 时间不够（80 次拟合） | 单次 >10 min | 按指导书 13.2 顺序降级：减数据集 → 减非核心基线 → 缩模型 → 减轮次；**绝不取消基线或只留最好种子** |
| 覆盖了 TD 默认值 | `num_emb_type`/`add_front_scale` 被传成 `None` | `build_estimator` 只传运行必需参数；已在 `models.py` 规避并在单测中固定 |
| 消融无差异 | 移除组误差反而下降 | 如实报"不支持"，并先查 `overrides` 是否真的生效（配置指纹 + 落盘 JSON 可查） |
| 测试集被反复查看 | 调整判定标准或换种子 | 判定标准已在 `claim_evidence_map.md` 冻结；测试集只用于最终汇总 |
| bank-marketing 类别完全平衡 | 错误率接近 0 时 SGM 敏感 | 已按原文加 `ε=0.01`，不做额外处理 |

---

## 3.3 从论文主张到复现问题

指导书要求把"原文表述"翻译成"可检验的复现问题"，并给出"可观察证据"。逐行对照：

| 原论文表述 | 应转化成的复现问题 | 可观察证据 | 本项目是否检验 |
|---|---|---|---|
| 方法整体性能更好 | 在相同划分与预算下，主指标是否稳定优于所选基线？ | 均值、标准差、排名、训练时间 | **检验**（C1 / E2+E3，2 数据集 × 10 划分） |
| 某模块有效 | 移除或替换该模块后，指标是否出现一致变化？ | 消融表、学习曲线、误差条 | **检验**（C2 / E4-b，2 组件 × 3 划分） |
| 对噪声更鲁棒 | 在多个噪声水平下，性能下降是否更缓慢？ | 噪声-性能曲线、相对下降率 | **不检验**：原文未做加噪实验，其"鲁棒性"来自预处理对离群值的抵抗力，与"加噪"不是同一变量；本项目只在 `differences.md` 记录该边界 |
| 计算更高效 | 在相同硬件和目标性能下，时间、显存或参数量是否更低？ | 资源表、吞吐量、达到阈值的时间 | **检验**（C3 / E4-a，复用 `train_time_s`） |
| 泛化能力更强 | 在新数据、分布偏移或少样本条件下是否仍具优势？ | 跨数据集结果、置信区间、错误类型 | **部分检验**：只在 2 个数据集上跨数据集比较（1 分类 + 1 回归），**不做**分布偏移与少样本；因此结论限定为"在 Grinsztajn 基准的这两个数据集上" |

> 第五行的"部分检验"是必须写明的边界：原文的泛化证据来自 90 个元测试数据集，本项目只有 2 个，
> **不足以**支持"泛化更强"的结论。

## 3.4 核心复现目标（目标句式）

按指导书句式填写：

> 在 **【Grinsztajn 基准中的 bank-marketing（分类）与 cpu_act（回归），每个数据集 10 个随机
> 60/20/20 划分】** 上，按照 **【论文 §2.2 协议：TD 默认超参、不做逐数据集调参、MLP 256 epochs /
> GBDT 1000 棵树、SGM₀.₀₁ 聚合】** 比较 **【RealMLP-TD】** 与 **【XGB-TD、LGBM-TD、
> CatBoost-TD】**，检验 **【RealMLP 的数值预处理 + PBLD 数值嵌入 + 对角缩放层等组件，以及其
> CPU 训练开销】** 是否使 **【分类错误率 / nRMSE】** 产生 **【不劣于默认 GBDT、并处于更优
> 时间-精度位置】** 的变化，并分析 **【CPU 时间代价与组件移除后的性能下降】**。

对应的四条可检验子目标：C1（性能不劣）、C2（组件有贡献）、C3（时间-精度位置）、C4（TD 优于库
默认，可选）。判定标准见 `docs/claim_evidence_map.md`（实验前冻结）。
