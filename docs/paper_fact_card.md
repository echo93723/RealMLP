# 附录 B 论文事实卡

| 填写项目 | 内容 |
|---|---|
| 研究问题 | 表格数据上 GBDT 长期占优，深度方法往往需要大量调参且训练更慢。作者要回答：能否用**预调优的默认超参**让 MLP 与 GBDT 直接可比，而不必逐数据集调参？ |
| 输入与输出 | 输入：一张表格（数值列 + 类别列），样本量 1K–500K；输出：分类标签或回归目标。缺失数值行被删除，缺失类别编码为单独一类。 |
| 核心方法 | RealMLP：3×256 隐藏层的 MLP，加上（a）稳健缩放 + 平滑裁剪的预处理，（b）PBLD 数值嵌入，（c）对角缩放层，（d）神经正切参数化与参数化激活，（e）数据依赖初始化，（f）coslog₄ 学习率调度与 flat-cos 正则调度，（g）β₂=0.95 的 AdamW、label smoothing 0.1、256 epochs、按验证集选最佳 epoch。另有 RealMLP-TD-S 简化版。 |
| 哪部分是作者新提出、哪部分是已有组件 | **新提出/非标准**（作者自述 "novel or nonstandard"，§1）：稳健缩放 + 平滑裁剪的组合预处理、PBLD 数值嵌入（PL 的变体，加偏置）、对角缩放层、coslog_k 与 flat_cos 两条调度、数据依赖初始化（权重按预激活方差重标定、偏置用 he+5）。**沿用已有**：类别嵌入 [19]、PReLU 启发的参数化激活 [21]、SELU [35] / Mish [45]、dropout、AdamW [34,40]、β₂=0.95（借自 fastai 表格 MLP [25]）、label smoothing [62]、NTP [28]、按验证误差回选 epoch（沿用 Gorishniy et al. [15] 的 last-best-epoch）。 |
| 损失与优化 | 分类：softmax + 交叉熵 + label smoothing；回归：MSE + 目标标准化。AdamW（β₁=0.9，β₂=0.95），batch 256，256 epochs，不做 early stopping 而是回选验证最优 epoch。 |
| 三项主要贡献 | ① 提出 RealMLP，一套可复用的表格 MLP 结构与训练技巧；② 给出在 118 个元训练数据集上元调优的 RealMLP 与 GBDT 默认超参，在 90 个元测试数据集上验证其可迁移；③ 证明"默认方法的选择/集成"比单方法 HPO 具有更好的时间-性能权衡，且部分技巧可迁移到 TabR（RealTabR-D）。 |
| 一项核心主张 | 在固定 60/20/20 划分协议下，RealMLP-TD 的 SGM 误差不高于默认 GBDT、与调优后的 CatBoost 相当，并且在 CPU 上给出更优的时间-精度位置。 |
| 核心证据 | Figure 2（六个基准上的 SGM 误差 vs. CPU 训练时间）；Table 1（基准规模与数据集数）；Figure 1(c)（组件累积消融）；Table C.1–C.3（GBDT 的 TD 超参）；Table C.24/C.25（Grinsztajn 数据集清单与 OpenML task id）。 |
| 实验假设 | 数据集为中等规模表格（1K–500K）；无缺失数值（缺失行被删除）；类别基数有限；单机可完成，不依赖预训练；训练预算固定为 256 epochs / 1000 棵树。 |
| 论文局限 | ① 作者自述累积消融依赖组件加入顺序；② 大权重衰减使 RealMLP-TD 对 β₂ 等超参敏感；③ 在 Grinsztajn 基准上分类弱于 CatBoost（作者明确承认）；④ 指标选择影响结论：用 AUROC 会 favor GBDT；⑤ XGB 在部分数据集上受稀有类别处理 bug 影响。 |
| 复现所需信息 | 正文 §2.2 给协议与 SGM 定义；§3 与附录 A 给 RealMLP 结构与超参；附录 C.1–C.3 给各基线超参；附录 C.3.3 与 Table C.24/C.25 给数据集选择规则；官方仓库 pytabkit 提供 scikit-learn 接口与 TD 默认值。 |
