---
type: paper-analysis
title: "Trust It or Not: Evidential Uncertainty for Feed-Forward 3D Reconstruction with Trust3R"
short_name: "Trust3R"
year: 2026
venue: "ICML 2026"  # 2026-07-31 经 arXiv 2605.19539 摘要页 comments 字段独立核实："Accepted at ICML 2026. 10 pages main paper, with appendix"
arxiv: "2605.19539"
paper_url: "https://arxiv.org/abs/2605.19539"
pdf_url: "https://arxiv.org/pdf/2605.19539v1"
project_page: "https://trust3r-z.github.io/"
code: "https://github.com/phai-lab/Trust3R"
github: "https://github.com/phai-lab/Trust3R"
open_source: true
license: "CC BY-NC-SA 4.0"  # 2026-07-31 核实 LICENSE 文件正文：Creative Commons Attribution-NonCommercial-ShareAlike 4.0，继承自 MASt3R / DUSt3R / CroCo；GitHub sidebar 显示 NOASSERTION 是因为仓库同时 vendored 多份上游 license
training_open_source: "true"
oss_last_checked: 2026-07-31
weights_availability: "无官方 Trust3R 权重。README 明写 \"Trust3R checkpoints are not stored in git\"，只提供上游 MASt3R backbone 权重的 wget 链接（MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth）；Trust3R 的两个 add-on head 必须自行训练。"
data_availability: "训练用 ScanNet++ / ARKitScenes / Waymo / MegaDepth（据 README 的 dataset root 环境变量推断），均为公开数据集但需各自申请；评测集 ScanNet++ / KITTI / TUM RGB-D / ETH3D / Tricky24 公开可得。"
direction: [3d-reconstruction]
method_family: [feed-forward-3d-reconstruction, uncertainty-quantification, evidential-deep-learning, pointmap-regression]
tasks: [uncertainty-quantification, dense-3d-reconstruction, pointmap-regression, camera-pose-estimation]
datasets: [ScanNet++, KITTI, TUM-RGB-D, ETH3D, Tricky24, ARKitScenes, Waymo, MegaDepth]
metrics: [AURC, AUSE, Spearman-rho, MAE, RMSE, AUROC, FPR95, ATE, RPE, inference-latency, peak-GPU-memory]
status: analyzed
reproduction: none
confidence: medium-high
landmark: false
org: [Texas A&M University, University of Texas at Austin]
key_idea: "把前馈重建里当损失加权用的启发式 confidence head 换成有概率解释的证据分布头：冻结 MASt3R backbone，外挂一个 Normal-Inverse-Wishart 证据头（输出 κ、ν、Cholesky 因子 L）得到逐点闭式多元 Student-t 预测分布，再用门控残差头微调均值；不确定性可解析分解为 aleatoric 与 epistemic，单次前向即可给出可排序、可传播的可靠性信号。"
supersedes: []
builds_on: [2024-mast3r, 2023-dust3r, 2025-vggt]
prerequisites: [basics-3d-geometry#point-map, basics-deep-learning#attention]
updated: 2026-07-31
---

# Trust3R：给前馈 3D 重建装一个有概率解释的不确定性头

## 前置知识

- [深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — 本文的不确定性是**逐点图元素**（per-point pointmap）的，不是逐像素深度的。要理解「为什么协方差是 $3\times 3$ 而不是一个标量」，必须先清楚 pointmap 的每个元素是一个 $\mathbb{R}^3$ 向量、且带有参考坐标系语义。
- [Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — Trust3R 的两个新头都挂在 MASt3R 的 ViT encoder-decoder 之后，读取的是 decoder token（论文记作 $\mathbf{H}, \mathbf{H}'$ 两个视图的 token），再经 DPT adapter 上采样。不了解 cross-attention 双分支结构就无法定位这两个头插在哪。

## 结论先行

- **一句话定位**：Trust3R 不是一个更强的重建模型，而是给已有前馈重建 backbone（主实验用 MASt3R，泛化实验用 VGGT）**外挂的一个不确定性量化模块**。它的靶子非常具体：DUSt3R/MASt3R 那个 confidence map 本质是回归损失的**可学习加权项**，没有概率解释，因此无法回答「哪里、错多少」，也无法在多视图之间一致地传播。
- **核心方法**：冻结 backbone，加两个轻量头。**证据头**输出 Normal-Inverse-Wishart（NIW）先验的参数 $(\kappa, \nu, \mathbf{L})$ （ $\mathbf{L}$ 是 Cholesky 因子保证 $\boldsymbol{\Psi}=\mathbf{L}\mathbf{L}^{\top}$ 正定），边缘化后得到**闭式的多元 Student-t 预测分布**，推理时零采样；**门控残差头**用 $\mathbf{m}=\mathbf{X}\_0+\sigma(\mathbf{G})\odot\Delta\mathbf{m}$ 的形式微调均值，门控初始化接近 0 使其从恒等映射起步，避免破坏预训练几何。
- **关键机制**：NIW 的两个「证据强度」参数让不确定性可**解析分解**—— $\boldsymbol{\Sigma}\_{\text{alea}}=\boldsymbol{\Psi}/(\nu-4)$ 是观测噪声， $\boldsymbol{\Sigma}\_{\text{epi}}=\boldsymbol{\Psi}/(\kappa(\nu-4))$ 是模型自身的认知不足。这是启发式 confidence 给不出的东西，也是消融里 epistemic 排序效果最好的原因。
- **实验结论（论文报告，我未复现）**：ScanNet++ 上 AURC 相对 MASt3R confidence 降约 25%、AUSE 降约 41%、Spearman $\rho$ 从 0.2837 提到 0.4930；几何精度也顺带小幅改善（MAE 0.2164→0.1959）。代价是推理 49.35→80.92 ms/pair（约 +64%），但显著低于 MC dropout（1225.77 ms）和 deep ensembles（316.88 ms）。
- **开源状态（2026-07-31 已核实）**：仓库真实存在且**含训练代码**（`train.py` + `scripts/` 下 7 个 launcher，含 NIW/NIG/hetero/ensemble 各变体），许可 **CC BY-NC-SA 4.0（禁商用）**。但**没有发布任何 Trust3R 权重**——README 明写 checkpoints 不入 git，只给上游 MASt3R backbone 的下载链接。所以这是「代码全给、权重全无」的开源形态，复现必须自己训（好消息是只训两个轻量头，约 10.5 GPU·h）。

## 1. 这篇论文解决什么问题？

![上：室内弱纹理/杂乱场景的 RGB 输入。中：MASt3R 内置 confidence map 下的过度自信失败（红色像素 = 落在重建误差最高 q_err% 却被赋予最低 q_unc% 不确定性的点）。下：Trust3R 把同样场景的过度自信失败率从 6.22% 降到 0.00%、从 23.34% 降到 11.67%。红色区域的消失是本文的核心动机图示（来源：arXiv 2605.19539, Fig. 1）](../../assets/3d-reconstruction/2026-trust3r/overconfident-failures.png)

### 已确认的论文事实

- **问题定义**：几何基础模型（geometric foundation models）能从无标定图像做稠密几何预测，但现有前馈设计里的 confidence score 是**启发式的**（heuristic）、**缺乏概率解释**（lack probabilistic interpretation），常常无法指示「几何在哪里、能被信任到什么程度」（摘要原文）。论文对 MASt3R confidence 的定性是：它是「a learned reliability weight for the regression loss, rather than a predictive uncertainty with a clear probabilistic interpretation」。
- **「过度自信失败」（overconfident failure）的定义**：论文在 Fig. 1 图注里给出——那些落在重建误差 top-$q\_{err}\%$、同时被赋予最低 $q\_{unc}\%$ 不确定性的 3D 几何像素，即「模型既错又自信」的点，图中标红。这是一个**双分位数交集**的定义，度量的是排序失配而非绝对误差。
- **输入 / 输出**：输入与 backbone 一致（MASt3R 设定下是一对未标定图像 $I\_1, I\_2$ ）；输出在原 pointmap $\mathbf{X}\_0$ 之外，增加精化均值 $\mathbf{m}$ 与逐点 NIW 参数 $(\kappa,\nu,\boldsymbol{\Psi})$，由此得到逐点 $3\times 3$ 协方差与可排序的标量不确定性分数（取迹）。
- **为什么现有 UQ 方法不够用**（论文 Introduction 的三条排除论证）：
  1. **贝叶斯采样类**（MC dropout、deep ensembles）对「几十万个相关输出的稠密 pointmap」代价过高（prohibitively expensive）。
  2. **conformal prediction** 过于保守（overly conservative），且与细粒度的逐点几何目标错配。
  3. **朴素的证据回归**（vanilla evidential regression）是为低维、独立输出设计的，直接套到 pointmap 上会导致「unstable training and poorly estimated uncertainty」。
- **目标场景**：室内杂乱/频繁遮挡（ScanNet++）、弱纹理序列（TUM RGB-D）、大尺度且深度范围变化剧烈的室外（KITTI）、透明与反射表面（Tricky24），以及作为下游验证的 MASt3R-SLAM 位姿估计。

### 我的理解

这篇论文的问题设定，可以概括成一句「把副产物升格为一等公民」。DUSt3R 引入 confidence 的初衷是 **robust regression**：让网络对自己拿不准的像素降低损失权重，从而不被困难像素带偏。confidence 是训练技巧的产物，它恰好**在数值上**与「可靠性」相关，于是后续工作（包括各种 SLAM/BA 前端）就顺手拿它当置信度用了。Trust3R 指出这个借用是没有理论依据的：一个为了压低梯度而学出来的权重，与「预测分布的方差」之间没有任何保证的对应关系，尤其是在分布外区域，损失加权项完全可以给出错误的大值。

所以 Trust3R 的贡献层次不在「造新 backbone」，而在**把不确定性的语义补齐**：给它一个明确的生成式故事（NIW 先验 → Student-t 边缘），让它满足概率的可组合性（可以在多视图之间按协方差加权合并），并让它可分解（aleatoric vs epistemic）。这个定位使它天然是一篇「插件式」论文——也正是它能在 MASt3R 和 VGGT 两个 backbone 上都验证的原因。

值得注意的是，论文自己承认新颖性不在 NIW 先验本身，而在「pointmap-specific integration」：把多元证据回归稳定地嫁接到稠密 3D 预测上，同时不破坏预训练模型的几何能力。这是一个诚实但也降低了理论野心的自我定位。

### 我的推断风险

- 「confidence 是损失加权副产物所以不可靠」这个论断在**逻辑上**成立，但它的**实际严重程度**依赖场景。Fig. 1 挑的是弱纹理、暗光的困难室内场景（过度自信失败率 6.22% / 23.34%），这两个数字本身说明 MASt3R confidence 在容易场景下未必失效得这么厉害。我倾向认为「启发式 confidence 在 in-domain 简单场景够用、在 OOD/困难场景崩坏」才是更准确的描述，而这正是 Trust3R 在 VGGT 泛化实验（ $\rho$ 0.3162→0.6419，提升幅度远大于 MASt3R 上的）里表现出的模式。
- 过度自信失败率这个指标依赖 $q\_{err}$ 与 $q\_{unc}$ 两个分位数的取值，论文正文（我通过 HTML 版读取的部分）未给出所用的具体数值。因此 Fig. 1 上「6.22%→0.00%」这类数字**不能跨论文比较**，只能作为同一分位数设定下的相对改善看待。
- 我未能确认论文是否讨论过一个更本质的替代方案：既然 backbone 冻结，那么「不确定性变好」有多少来自证据建模本身、有多少只是来自多了一个专门训练的头（哪怕是 heteroscedastic 头也会比借用 confidence 好）。论文确实设了 heteroscedastic baseline 来回答这个问题，这个对照是必要且到位的（见 4.1）。

## 2. 方法概览

- **核心想法**：不动 backbone 的几何能力，只在其输出端接两个轻量头——一个把逐点预测从「点估计」升级为「NIW 证据分布」，一个用门控残差小步精化均值。两者共同得到一个「trust-aware pointmap」：既有精化后的均值 $\mathbf{m}$，也有逐点协方差 $\boldsymbol{\Sigma}$。
- **一句话 pipeline**： $(I\_1, I\_2)$ → 冻结的 MASt3R encoder-decoder → decoder token $[\mathbf{H},\mathbf{H}']$ 与 base pointmap $\mathbf{X}\_0$ → 并行两路：（a）DPT adapter → 证据头 → $(\kappa,\nu,\mathbf{L})$ → $\boldsymbol{\Psi}=\mathbf{L}\mathbf{L}^{\top}$ → 闭式 Student-t；（b）门控残差头 → $\sigma(\mathbf{G})$ 与 $\Delta\mathbf{m}$ → $\mathbf{m}=\mathbf{X}\_0+\sigma(\mathbf{G})\odot\Delta\mathbf{m}$ → 输出 $(\mathbf{m}, \boldsymbol{\Sigma})$ 组成的 trust-aware pointmap。

### 2.1 架构解析

![Trust3R 整体架构：冻结的 MASt3R backbone（蓝色雪花）输出 base pointmap X_0 与局部描述子 D；下方绿色的 Gated Residual Head（MLP_G / MLP_Δ → pixel-shuffle → 3×3 Conv / DW-3×3 post-smooth）产生门控 σ(G) 与残差 Δm，二者相乘后加到 X_0 上得到精化均值 m；橙色的 Evidential UQ Head 经 DPT adapter 输出证据参数（κ>0, ν>4）与下三角 Cholesky 因子 L，组装成 Ψ=LL^T 与 Σ=((κ+1)/(κ(ν-2)))Ψ，最终给出预测分布 Student-t(m, κ, Ψ, ν) 与逐点椭球形式的不确定性（来源：arXiv 2605.19539, Fig. 2）](../../assets/3d-reconstruction/2026-trust3r/arch.png)

- **模块分解**：

| 模块 | 输入 | 输出 | 职责 | 是否训练 |
|---|---|---|---|---|
| MASt3R backbone（encoder-decoder） | 图像对 $I\_1, I\_2$ | decoder token $\mathbf{H}, \mathbf{H}'$ | 提供预训练几何表征 | **冻结** |
| 3D Head（上游自带） | token | base pointmap $\mathbf{X}_0$ | 原 MASt3R 的 pointmap 预测，作为残差精化的基准 | 冻结 |
| Descriptor Head（上游自带） | token | 局部描述子 $\mathbf{D}$ | MASt3R 的匹配分支，本文不改动 | 冻结 |
| **Gated Residual Head** | token（两支 MLP： $\text{MLP}\_G$ / $\text{MLP}\_\Delta$ ） | 门控图 $\sigma(\mathbf{G})$、残差 $\Delta\mathbf{m}$ | 微调均值，同时用门控限制改动幅度 | 训练 |
| — pixel-shuffle + post-smooth | 低分辨率特征 | 全分辨率图 | 上采样后分别用 $3\times3$ Conv（门控支）与 depthwise $3\times3$ （残差支）做局部平滑，抑制 pixel-shuffle 的棋盘伪影 | 训练 |
| **Evidential UQ Head** | token → DPT adapter | $\kappa>0$、 $\nu>4$、下三角 $\mathbf{L}$ | 输出 NIW 证据参数，组装 $\boldsymbol{\Psi}=\mathbf{L}\mathbf{L}^{\top}$ 与预测协方差 | 训练 |

- **数据流**：图像对 → 冻结 backbone → token 分流。均值支： $\mathbf{X}_0 \oplus (\sigma(\mathbf{G})\odot\Delta\mathbf{m}) \rightarrow \mathbf{m}$。不确定性支：token → DPT adapter → $(\kappa,\nu,\mathbf{L})$ → $\boldsymbol{\Psi}=\mathbf{L}\mathbf{L}^{\top}$ → $\boldsymbol{\Sigma}=\frac{\kappa+1}{\kappa(\nu-2)}\boldsymbol{\Psi}$。两支汇合成 trust-aware pointmap $(\mathbf{m}, \boldsymbol{\Sigma})$，右侧渲染为逐点不确定性椭球。

- **关键设计选择及理由**：
  1. **冻结 backbone**。这是全篇最重要的工程决定，同时也是它能声称「lightweight」的前提。理由有两层：一是保住 MASt3R 已经很强的几何先验，不让 NLL 损失（对异常值敏感）把预训练权重带坏；二是把训练成本压到 10.5 GPU·h 量级，使得 deep ensembles（100.2 h）这类 baseline 的对照有意义。代价是不确定性只能是 backbone 表征的**读出**（readout），backbone 本身「不知道自己不确定」的地方，头也补不出来。
  2. **门控残差而非直接回归均值**。若让新头直接输出 $\mathbf{m}$，训练初期的随机输出会立刻破坏几何。 $\mathbf{m}=\mathbf{X}_0+\sigma(\mathbf{G})\odot\Delta\mathbf{m}$ 且门控初始化使 $\sigma(\mathbf{G})\approx 0$，等价于**恒等初始化**：训练从「完全信任 MASt3R」开始，逐步学会在哪里偏离。这是 ResNet/LoRA 系一脉的思路，用在此处是为了让 NLL 优化有一个安全的起点。
  3. **Cholesky 参数化 $\boldsymbol{\Psi}=\mathbf{L}\mathbf{L}^{\top}$**。 $3\times3$ 尺度矩阵必须正定，直接回归 9 个数无法保证。输出下三角 $\mathbf{L}$ （对角元过 softplus 保正）后相乘，**构造性地**满足正定，这是稠密预测下必须的稳定性措施——每个像素都要满足约束，不能靠投影或惩罚项事后修补。
  4. **$\kappa$、 $\nu$ 用 softplus 约束，且 $\nu>4$**。 $\nu>4$ 不是随手取的下界：只有 $\nu>4$ 时 Student-t 预测分布的二阶矩才存在（见 2.3），协方差与 aleatoric/epistemic 分解才有定义。
  5. **DPT adapter**。不确定性支需要全分辨率输出，沿用 DPT（DUSt3R/MASt3R 系一直在用的稠密头范式）而非另造上采样结构，降低实现风险并复用上游代码。
  6. **post-smooth（局部平滑）**。pixel-shuffle 上采样会产生高频伪影，不确定性图若带棋盘纹理会直接污染排序指标。门控支用普通 $3\times3$ Conv、残差支用 depthwise $3\times3$，是「够用就好」的轻量选择。

### 2.2 核心原理

**为什么「证据建模」能给出比 confidence 更好的不确定性。** 关键差别在于**监督信号的形状**。启发式 confidence 的训练目标是 $c \cdot \|\hat{\mathbf{X}}-\mathbf{X}\|-\log c$ 这类形式： $c$ 越大则误差项被放大、同时 $-\log c$ 项被压低，最优解让 $c$ 与误差倒数相关。这确实产生了「误差大处 $c$ 小」的倾向，但它是一个**无标度的相对量**——网络只需要把困难像素排到后面就能降低损失，没有任何机制要求 $c$ 的数值对应某个可解释的分布宽度。于是两个后果： $c$ 在不同图像、不同尺度间不可比； $c$ 在训练分布外没有校准保证。

证据建模换了一套目标：**直接对预测分布做极大似真**。模型输出的不是一个权重，而是一个完整分布的参数，损失是真值在该分布下的负对数似然。这带来一个本质约束——如果模型在某处输出了窄分布（高确定性）但真值落在尾部，NLL 会给出很大的惩罚；反之输出过宽的分布也会因为归一化常数被惩罚。**分布的宽度因此被真值的实际散布「钉」住了**，这是 confidence 没有的性质，也是校准指标（AUSE/AURC）能大幅改善的根本原因。

**为什么用 NIW（而不是直接回归高斯方差）。** 直接回归 $(\boldsymbol{\mu},\boldsymbol{\Sigma})$ 就是 heteroscedastic 回归，论文把它单列为 baseline。它的局限是**只能表达 aleatoric 不确定性**：网络说「这里噪声大」，但说不出「我对这个噪声估计本身有多没底」。证据学习的做法是把 $(\boldsymbol{\mu},\boldsymbol{\Sigma})$ 本身当成随机变量，让网络输出它们的**共轭先验**参数（这就是 NIW 对多元高斯的角色）。 $\kappa$ 与 $\nu$ 分别是「见过多少证据支持这个均值」和「见过多少证据支持这个协方差」，是虚拟样本量的角色。于是「证据少」= 先验平坦 = epistemic 不确定性大，这个量与观测噪声在数学上是分开的两项（见 2.3 公式 4）。

**归纳偏置：把「不知道」编码成「证据不足」。** 这是证据深度学习的核心归纳偏置，也是它的软肋。它假设 OOD 输入会让网络自然输出小 $\kappa,\nu$。但网络并没有被显式教会这件事——训练集里没有 OOD 样本， $\kappa,\nu$ 的行为在分布外是外推的。论文的 $\mathcal{L}_{\text{evi}}$ 正则项就是对这个软肋的补丁：它显式惩罚「误差大却证据强」的组合，把「误差—证据」的负相关关系从隐式期望变成显式监督。我认为这条正则项是本文能 work 的实际关键，而不是 NIW 先验的选择（消融里 NIW vs NIG 差距很小，恰好支持这个判断）。

**为什么 $3\times3$ 全协方差有意义。** pointmap 的每个元素是 $\mathbb{R}^3$ 向量，其误差在三个方向上高度**各向异性**：深度方向的不确定性通常远大于横向（这是三角化的基本几何事实，见 [尺度不确定性](../../learning/basics-3d-geometry.md#scale-ambiguity) 与三角化一节）。用一个标量 confidence 或一个对角方差去描述，会把「沿视线方向拉长的误差椭球」压成球，丢掉方向信息。NIW 给出全协方差，对应 Fig. 2 右侧画的那个**扁椭球**。不过要注意：消融显示 NIW 相对 NIG（对角/分解坐标）的增益很小（ScanNet++ AURC 0.1233 vs 0.1237），只在域外 ETH3D 上差距稍明显（0.3040 vs 0.3213）。也就是说方向性建模的价值主要体现在泛化上，而非 in-domain 排序。

**与前作在原理上的本质区别**：DUSt3R/MASt3R/VGGT 的 confidence 属于**判别式加权**——学一个权重服务于回归损失；Trust3R 属于**生成式分布建模**——学一个分布的参数并对真值做似然。前者的输出没有单位、不可传播；后者的输出是协方差，可以直接进入加权最小二乘/BA 的信息矩阵，这也是论文用 MASt3R-SLAM 做下游验证的动机。

### 2.3 关键公式解析

**(1) NIW 证据先验（论文 Eq. 3–4）**

网络不直接输出 $(\boldsymbol{\mu},\boldsymbol{\Sigma})$，而是输出它们所服从分布的参数：

$$ \boldsymbol{\mu} \mid \boldsymbol{\Sigma} \sim \mathcal{N}\!\left(\mathbf{m},\ \boldsymbol{\Sigma}/\kappa\right), \qquad \boldsymbol{\Sigma} \sim \mathcal{W}^{-1}(\boldsymbol{\Psi},\ \nu) $$

- 符号逐项：
  - $\mathbf{m}\in\mathbb{R}^3$ — 先验均值，即门控残差头精化后的 pointmap 预测（这条线把 2.1 的均值支接进了概率框架）。
  - $\kappa>0$ — **对均值的信念强度**。直观理解为「虚拟观测数」： $\kappa$ 越大， $\boldsymbol{\mu}$ 的条件分布方差 $\boldsymbol{\Sigma}/\kappa$ 越小，即越确信均值就在 $\mathbf{m}$ 处。
  - $\boldsymbol{\Psi}\in\mathbb{R}^{3\times3}$ — 逆 Wishart 的**正定尺度矩阵**，承载协方差的形状与大小，由 Cholesky 因子构造 $\boldsymbol{\Psi}=\mathbf{L}\mathbf{L}^{\top}$。
  - $\nu>4$ — **自由度**，即「对协方差估计的证据量」。 $\nu$ 越大， $\boldsymbol{\Sigma}$ 的分布越集中。
  - $\mathcal{W}^{-1}$ — 逆 Wishart 分布，是多元高斯协方差的共轭先验（一元情形退化为 inverse-Gamma，对应 NIG）。
- 作用：这是全文的建模起点。它把「一个点的 3D 位置」从确定的 $\mathbb{R}^3$ 向量升格为**一个分布之上的分布**，两层结构正是 aleatoric（内层 $\boldsymbol{\Sigma}$ 本身）与 epistemic（外层对 $\boldsymbol{\mu},\boldsymbol{\Sigma}$ 的不确定）得以分离的结构基础。

**(2) 边缘预测分布：闭式多元 Student-t（论文 Eq. 5–6）**

把 $\boldsymbol{\mu},\boldsymbol{\Sigma}$ 积掉（共轭性保证了解析可积），得到对观测 $\mathbf{X}$ 的边缘预测分布：

$$ p(\mathbf{X}\mid\boldsymbol{\theta}) = \mathrm{St}\!\left(\mathbf{X} \ \middle|\ \mathbf{m},\ \frac{(\kappa+1)}{\kappa(\nu-2)}\boldsymbol{\Psi},\ \nu-2\right) $$

- 符号逐项： $\boldsymbol{\theta}=\{\mathbf{m},\kappa,\boldsymbol{\Psi},\nu\}$ 是网络的逐点输出； $\mathrm{St}(\cdot\mid\text{loc},\text{scale},\text{dof})$ 是多元 Student-t；位置参数就是 $\mathbf{m}$；尺度矩阵是 $\boldsymbol{\Psi}$ 被 $(\kappa+1)/(\kappa(\nu-2))$ 缩放的结果；自由度为 $\nu-2$。
- 为什么是 Student-t 而不是高斯：因为协方差被当作随机变量积掉了，边缘分布**重尾化**。这在几何回归里是有利的——真值偶尔严重偏离预测（遮挡、镜面、重复纹理）时，重尾分布不会像高斯那样给出爆炸性的 NLL，训练更稳。这一点与论文 Introduction 说的「朴素证据回归会不稳定」形成呼应：分布族的选择本身就是稳定性措施。
- $\kappa$ 如何进入宽度： $(\kappa+1)/\kappa = 1+1/\kappa$。 $\kappa\to\infty$ 时该因子 $\to 1$ （均值完全确定，只剩观测噪声）； $\kappa$ 小时因子变大，分布被撑宽。**这一项就是 epistemic 部分对预测宽度的贡献**。
- 作用：这是「零采样」的技术核心。MC dropout 要 16 次前向、ensemble 要 5 个模型，而这里的不确定性是一个解析表达式，一次前向算完——对应 4.1 里 80.92 ms vs 1225.77 ms 的差距。

**(3) 训练损失：NLL + 证据正则（论文 Eq. 对应 $\mathcal{L}\_{\text{NLL}}$、 $\mathcal{L}\_{\text{evi}}$、 $\mathcal{L}\_{\text{UQ}}$ ）**

$$ \mathcal{L}_{\text{NLL}} = -\sum_{v}\sum_{j} \log p\!\left(\hat{\mathbf{X}}_{j}^{v,1} \ \middle|\ \boldsymbol{\theta}_{j}^{v}\right) $$

$$ \mathcal{L}_{\text{evi}} = \sum_{v}\sum_{i} \left\| \hat{\mathbf{X}}_{i}^{v,1} - \mathbf{m}_{i}^{v} \right\|_{2}^{2} \cdot \left( \kappa_{i}^{v} + \nu_{i}^{v} \right) $$

$$ \mathcal{L}_{\text{UQ}} = \mathcal{L}_{\text{NLL}} + \lambda_{\text{evi}} \, \mathcal{L}_{\text{evi}} $$

- 符号逐项： $v$ 索引视图， $i,j$ 索引像素；上标 $(v,1)$ 表示「第 $v$ 个视图的点、表达在第 1 个视图的坐标系下」，这是 DUSt3R 系的标准约定； $\hat{\mathbf{X}}$ 是真值 3D 点； $\lambda_{\text{evi}}=10^{-3}$。
- $\mathcal{L}_{\text{NLL}}$ 的作用：把 Student-t 的密度在真值处最大化。它同时驱动三件事—— $\mathbf{m}$ 向真值靠（这就是为什么几何精度会顺带改善）、宽度在误差大处放大、宽度在误差小处收紧。
- $\mathcal{L}\_{\text{evi}}$ 的作用与形式解读：这一项是**误差平方乘以证据总量**。当某点误差大时，要降低这一项就必须压小 $\kappa+\nu$ ，即「承认自己证据不足」。论文明确说它的目的是防止模型「expresses unjustified certainty by inflating evidence parameters」。注意它只惩罚「大误差 + 强证据」这个组合，对「小误差 + 强证据」几乎不施压（误差平方接近 0），所以不会一味压低所有点的置信度。 $\lambda\_{\text{evi}}=10^{-3}$ 这个较小的取值也说明它是**校正项**而非主驱动力。
- 一个我需要指出的风险： $\mathcal{L}\_{\text{evi}}$ 中 $\kappa$ 与 $\nu$ 是**简单相加**的，意味着两种证据被同等对待、可以互相替代。但二者的语义并不对称（一个关于均值、一个关于协方差），相加会让优化在两者之间任意分配压力。论文未讨论这一点，而 aleatoric/epistemic 分解的质量恰好依赖 $\kappa$ 与 $\nu$ 各自的准确性——这可能是消融中 epistemic 与 total 差距不大（AUSE 0.1318 vs 0.1341）的一个潜在原因。

**(4) 不确定性分解与标量读出**

$$ \boldsymbol{\Sigma}_{\text{alea}} = \frac{\boldsymbol{\Psi}}{\nu-4}, \qquad \boldsymbol{\Sigma}_{\text{epi}} = \frac{\boldsymbol{\Psi}}{\kappa(\nu-4)}, \qquad \boldsymbol{\Sigma}_{\text{tot}} = \boldsymbol{\Sigma}_{\text{alea}} + \boldsymbol{\Sigma}_{\text{epi}} = \frac{(\kappa+1)\boldsymbol{\Psi}}{\kappa(\nu-4)} $$

- 符号与量纲：三者都是 $3\times3$ 矩阵。 $\boldsymbol{\Sigma}\_{\text{alea}}$ 是**观测噪声**（数据本身的固有歧义：弱纹理、镜面、运动模糊导致的真实多解）； $\boldsymbol{\Sigma}\_{\text{epi}}$ 是**模型认知不确定**（训练数据没覆盖到、模型没学会）。
- 为什么 $\nu>4$ 必须成立：分母含 $\nu-4$。若 $\nu\le4$，逆 Wishart 的二阶矩不存在，这三个表达式全部失去意义。这解释了 2.1 中提到的 $\nu>4$ 硬约束（Fig. 2 里也标注了 `ν > 4`）。
- 两者的关系： $\boldsymbol{\Sigma}\_{\text{epi}} = \boldsymbol{\Sigma}\_{\text{alea}}/\kappa$ 。**epistemic 就是 aleatoric 被证据强度缩小的结果**。这个关系很干净，但也意味着二者在方向/形状上完全共线，只差一个标量倍数——所以「分解」实际只分出了大小、没有分出方向。这是 NIW 参数化的结构性后果，我认为是本文一个未被讨论的建模局限。
- 标量读出：排序时对 $\{x,y,z\}$ 取**迹**（三个方向方差之和）作为标量分数。消融显示用 $\mathrm{tr}(\boldsymbol{\Sigma}\_{\text{epi}})$ 排序效果最好（ETH3D AUSE 0.1318），优于 total（0.1341）与 aleatoric（0.1452），因此默认采用 epistemic 迹。
- 作用与一个反直觉的解读：epistemic 排序最好，说明**在这些 benchmark 上，「重建错在哪」更多由「模型没见过这类场景」决定，而不是由「这个像素本质上有歧义」决定**。换句话说，当前前馈重建模型的误差主要来源仍是覆盖不足而非几何不可解——这对「继续扩数据是否有效」这个问题给了一个侧面证据。注意 $\boldsymbol{\Sigma}\_{\text{epi}}$ 与 $\boldsymbol{\Sigma}\_{\text{tot}}$ 只差因子 $(\kappa+1)$，二者排序结果接近是预期的；真正有信息量的是它们都优于纯 aleatoric。

### 2.4 训练与推理细节

**已确认的论文事实：**

- **训练什么**：backbone 冻结，**只训两个轻量 add-on head**（gated residual head + evidential UQ head）。
- **损失**： $\mathcal{L}\_{\text{UQ}} = \mathcal{L}\_{\text{NLL}} + \lambda\_{\text{evi}}\mathcal{L}\_{\text{evi}}$ ， $\lambda\_{\text{evi}} = 10^{-3}$ 。
- **优化器**：AdamW，weight decay 0.05；学习率 $3\times10^{-4}$ （按 batch size 缩放）；cosine 调度、**无 warmup**；训练 **10 epoch**。
- **参数约束的实现**： $\kappa$、 $\nu$ 经 softplus 保正（并保证 $\nu>4$ ）； $\boldsymbol{\Psi}$ 经 Cholesky 因子 $\mathbf{L}$ 构造保证正定。
- **公平对比的设定**：所有不确定性 baseline（heteroscedastic、MC dropout、deep ensembles、NIG 变体）共享**同一 backbone、同一训练数据、同一调度**。这是本文实验设计里最重要的一条协议，让「UQ 方法之间的差异」不被训练配置差异污染。
- **两阶段训练**：仓库 README 描述训练是「environment-variable driven across two stages」，并提供多个 launcher 分别对应「NIW 带/不带 gated-residual 后处理」「NIG」「heteroscedastic」「ensemble」等变体（其中一个脚本名为 `run_gated_niw_train_grpost_uc_resume.sh`，含 resume 逻辑）。
- **推理流程**：单次前向。得到 $(\mathbf{m},\kappa,\nu,\mathbf{L})$ 后，按 2.3 公式 (4) 解析算出 $\boldsymbol{\Sigma}_{\text{epi}}$ 并取迹作为逐点不确定性分数。仓库 `infer.py` 支持单对图像推理，输出为「标准 MASt3R 预测 + Trust3R 的 NIW 张量（kappa, nu, Psi）」，逐像素预测方差由使用者从这三个张量自行计算。
- **训练成本**：Trust3R 10.5 GPU·h、峰值显存 3.16 GB；对照 heteroscedastic 9.4 h / 2.88 GB、deep ensembles 100.2 h / 13.60 GB。

**我的推断与未确认项：**

- **训练数据集**：论文正文把训练数据放在 Appendix B，我通过 HTML 版未能读到完整清单。但仓库 README 的训练环境变量要求指定 **ScanNet++、ARKitScenes、Waymo、MegaDepth** 四个 dataset root，这四个构成了室内（ScanNet++/ARKitScenes）+ 室外驾驶（Waymo）+ 互联网多视图（MegaDepth）的常规混合，与 MASt3R 系的训练配方一致。我把这四个写进 frontmatter 的 `datasets`，但标注来源是**仓库代码而非论文正文**。
- **注意 ScanNet++ 与 KITTI 既在训练也在评测出现**（论文 setup 提到训练数据池包含评测集同源数据）。这意味着 ScanNet++ 上的结果偏向 in-domain，**ETH3D 与 Tricky24 才是真正的域外测试**。读结果时要按这个区分来看（见 4.1）。
- **头的参数量**：论文未给出 add-on head 的参数量，只说 lightweight。从 10.5 vs 9.4 GPU·h 的训练时间差、以及 +31.57 ms 的推理开销反推，两个头合计的计算量大约相当于一个 DPT 稠密头的规模，但这是我的估算，不是论文数字。
- **epoch 数偏少（10）** 是冻结 backbone 场景下的合理选择——只训头收敛快。但这也意味着头的容量与训练量都不大，不确定性质量的上限受 backbone 表征限制，与 2.1 中「冻结的代价」呼应。

## 3. 主要贡献

1. **把前馈重建的不确定性从启发式升级为有概率解释的预测分布**。这是本文的主张核心：用 NIW 证据先验 + 闭式多元 Student-t 替换 DUSt3R/MASt3R 的 confidence map，使输出成为可解释、可排序、可在下游按协方差加权传播的量。
2. **一套让多元证据回归在稠密 pointmap 上稳定训练的具体做法**（论文自称贡献在「pointmap-specific integration」而非 NIW 本身）：Cholesky 参数化保正定、 $\nu>4$ 保二阶矩存在、门控残差恒等初始化保住预训练几何、pixel-shuffle 后局部平滑抑制伪影、证据正则项抑制无理由的高置信。
3. **逐点 aleatoric / epistemic 解析分解**，并通过消融确定 epistemic 迹是最好的排序读出（这条经验结论对后续工作直接可用）。
4. **单次前向的低开销**：推理 80.92 ms/pair、显存 3.16 GB，相对 MC dropout（1225.77 ms）快约 15 倍、相对 deep ensembles（316.88 ms / 13.60 GB）快约 4 倍且省 4 倍显存，同时校准指标更好。
5. **跨 backbone 的可迁移性验证**：同一框架挂到 VGGT 上，Spearman $\rho$ 从 0.3162 提到 0.6419、AURC 从 0.1084 降到 0.0841，说明它是一个方法而不是对 MASt3R 的一次性调参。
6. **下游任务验证**：把 Trust3R 的不确定性作为加权信号接入 MASt3R-SLAM，位姿 ATE/RPE 得到改善（Tab. 8），把「校准更好」落到了「系统更准」上。

## 4. 实验与结果

| 维度 | 内容 |
|---|---|
| 训练数据 | 论文 Appendix B（我未完整读到）；仓库 README 要求 ScanNet++ / ARKitScenes / Waymo / MegaDepth 四个 root |
| 评测数据集 | **室内**：ScanNet++（杂乱、频繁遮挡）、TUM RGB-D（弱纹理序列）；**室外**：KITTI（大尺度、深度范围变化大）；**域外/消融**：ETH3D；**专项**：Tricky24（透明/反射表面，32 个场景） |
| Baseline | MASt3R 内置 confidence（启发式）、Heteroscedastic（单次前向逐像素方差回归）、MC Dropout（ $T=16$ ）、Deep Ensembles（ $K=5$ ）、Trust3R-NIG 变体（分解坐标/对角） |
| 指标 | **排序/校准**：AURC、AUSE、Spearman $\rho$；**几何精度**：MAE、RMSE；**OOD 检测式**：AUROC、FPR@95%TPR（Tricky24）；**下游**：ATE、RPE（MASt3R-SLAM）；**开销**：训练时长、峰值显存、推理延迟 |
| 主要结果 | ScanNet++：AURC 0.1223（MASt3R 0.1649， $-26\%$ ）、AUSE 0.0444（0.0747， $-41\%$ ）、 $\rho$ 0.4930（0.2837， $+74\%$ ）；三数据集均值：AURC 0.3861 vs 0.4155、AUSE 0.1684 vs 0.5178、 $\rho$ 0.4898 vs 0.4057；几何精度 ScanNet++ MAE 0.1959 vs 0.2164、RMSE 0.2849 vs 0.3026 |
| 消融 | 不确定性读出（epistemic 0.1318 < total 0.1341 < aleatoric 0.1452，AUSE@ETH3D）；证据族（NIW vs NIG：ScanNet++ AURC 0.1233 vs 0.1237，ETH3D 0.3040 vs 0.3213）；门控残差（ScanNet++ AURC 0.1788→0.1349）；证据正则（去掉则模型「膨胀证据参数表达无理由的确定性」） |
| 失败案例 | 论文承认预测分布**逐点单峰**，无法表达重复纹理、强反射、大遮挡下的多个合理 3D 解释；且未建模跨像素空间协方差（mean-field 假设） |

### 4.1 效果与性能解析

![风险-覆盖曲线（上排 $\Delta R(c)$ ）与稀疏化误差曲线（下排 $\Delta E(s)$ ）在 ScanNet++ / KITTI / TUM RGB-D 上的对比。蓝实线 Trust3R、橙实线 MASt3R、绿虚线 Heteroscedastic；两排纵轴都是「与 oracle 排序的差距」，越低越好。ScanNet++（左列）上 Trust3R 的曲线整体明显低于两个 baseline 且更平坦；KITTI（中列）三者接近、优势很小；TUM RGB-D（右列）Trust3R 在中高覆盖区间稳定占优（来源：arXiv 2605.19539, Fig. 3）](../../assets/3d-reconstruction/2026-trust3r/results.png)

![定性对比：左起 RGB 输入、真实预测误差图（Prediction Error）、MASt3R 的误差-不确定性错配图（Mismatch）、Trust3R 的错配图。红框标出的区域里 Trust3R 的 mismatch 明显更暗（错配更少），即它的不确定性排序与真实误差分布更吻合；三行分别是浴室门框、卧室窗帘、厨房窗户等高误差结构处（来源：arXiv 2605.19539, Fig. 4）](../../assets/3d-reconstruction/2026-trust3r/qualitative.png)

**校准指标怎么算（这是读懂本文结果的前提）。** 本文的核心指标全部是**排序质量**指标，而非绝对误差指标，并且都以 oracle 为基准做差：

- **风险-覆盖（risk-coverage）**：按不确定性从低到高保留前 $c$ 比例的像素（coverage $c$ ），算这批像素的平均 3D 误差（risk）。论文报告的是与 oracle 的差 $\Delta R(c) = R\_{\text{unc}}(c) - R\_{\text{oracle}}(c)$ ，其中 oracle 是**按真实 3D 误差排序**得到的曲线。**AURC** 是 $\Delta R(c)$ 的曲线下面积。
- **稀疏化误差（sparsification error）**：反向操作，按不确定性从高到低移除 $s$ 比例像素，看剩余误差下降多快，同样与 oracle 作差 $\Delta E(s) = E\_{\text{unc}}(s) - E\_{\text{oracle}}(s)$ 。**AUSE** 是其曲线下面积。
- 两者的共同性质： $\Delta = 0$ 表示**排序与 oracle 完全一致**，即不确定性完美预测了误差顺序。因为减掉了 oracle，这个指标**不奖励「模型本身更准」**——一个误差更大但排序更好的模型 AUSE 依然可以更低。这一点很关键：它说明 Trust3R 的 AUSE 优势不是靠 MAE 顺带改善换来的，而是真的排序变好了。
- **Spearman $\rho$**：预测不确定性与真实 3D 误差的秩相关，是最直接的排序质量度量，且不依赖分位数切分。

**主要结果解读。** 三个观察，重要性递减：

1. **AUSE 的改善幅度（三数据集均值 0.1684 vs MASt3R 0.5178，约 $-67\%$ ）远大于 AURC 的改善（0.3861 vs 0.4155，约 $-7\%$ ）**。这个不对称很有信息量。AUSE 衡量「移除最不确定的点后误差下降得像不像 oracle」，它对**高不确定性端的排序**特别敏感；AURC 则由「保留最确定的点」主导，对**低不确定性端**敏感。结论是：MASt3R confidence 的主要毛病在于**它认不出最糟的点**——恰好就是 Fig. 1 那个「过度自信失败」的现象。Trust3R 修的正是这一端。这也解释了为什么均值 AURC 只改善 7%：在「最确信的那批点」上，MASt3R confidence 其实工作得还不错。
2. **数据集间差异明显：ScanNet++ 大幅领先、KITTI 几乎打平**。Fig. 3 中列（KITTI）三条曲线在 coverage 0.2–0.9 区间几乎重合。我的解读是两条：其一，ScanNet++ 是训练同源数据，in-domain 优势被放大；其二，KITTI 的误差结构更「几何性」（远处深度必然不准，这是 aleatoric 的、可由简单启发式捕捉的规律），而 ScanNet++ 的误差更「语义性」（遮挡、杂乱、反射），需要更强的表征才能预测。**换句话说，Trust3R 的价值在「误差来源不平凡」的场景才体现出来**——这与 2.3 中「epistemic 排序最好」的消融结论是自洽的。
3. **几何精度顺带改善但幅度不大**（ScanNet++ MAE $-9.5\%$、RMSE $-5.8\%$ ）。这符合预期：门控残差头只有很小的改动空间，且 NLL 对均值的驱动弱于纯 L1/L2 回归。论文用词是「generally improves geometric accuracy」，KITTI 上甚至出现 MAE/RMSE 略升（Tab. 7 消融中提到），所以**不该把 Trust3R 当作提精度的方法**——它是提可靠性的方法，精度改善是副作用。

**速度/显存开销。** 这是本文性价比论证的核心表格：

| 方法 | 训练时长 (h) | 峰值显存 (GB) | 推理 (ms/pair) | 是否单次前向 |
|---|---|---|---|---|
| MASt3R（内置 confidence） | — | 2.71 | 49.35 | 是 |
| Heteroscedastic | 9.4 | 2.88 | 70.14 | 是 |
| **Trust3R** | **10.5** | **3.16** | **80.92** | **是** |
| MC Dropout（ $T=16$ ） | — | 3.15 | 1225.77 | 否（16 次） |
| Deep Ensembles（ $K=5$ ） | 100.2 | 13.60 | 316.88 | 否（5 个模型） |

解读：Trust3R 相对裸 MASt3R 的推理开销是 $+31.57$ ms（约 $+64\%$ ），这不算「可忽略」，论文自己的措辞也是「moderate inference overhead」而非 negligible。真正的说服力来自横向对比——比 heteroscedastic 只多 10.8 ms 却拿到 aleatoric/epistemic 分解与明显更好的校准；相对采样类方法则是 4–15 倍的速度优势加上 4 倍显存优势。deep ensembles 的 100.2 h 训练时长（约 10 倍）尤其致命，这是「为什么稠密几何不能用 ensemble 做 UQ」的实证。

**消融揭示的关键因素**（按我判断的重要性排序）：

1. **门控残差是最大功臣**：去掉后 ScanNet++ AURC 从 0.1349 恶化到 0.1788（ $+33\%$ ）。这有点反直觉——一个「精化均值」的模块为什么对**不确定性排序**影响这么大？我的理解是：NIW 的 $\boldsymbol{\Psi}$ 是围绕 $\mathbf{m}$ 的散布，若 $\mathbf{m}$ 有系统性偏差，证据头就必须用「大方差」去覆盖这个偏差，从而把系统误差和随机误差混在一起，污染排序。门控残差先把系统偏差吃掉，让 $\boldsymbol{\Psi}$ 专注表达真正的不确定性。这是「均值与方差必须共同优化」的一个具体例证。
2. **NIW vs NIG 差距很小**：in-domain 几乎无差（0.1233 vs 0.1237），域外 ETH3D 才拉开（0.3040 vs 0.3213，约 $-5\%$ ）。**这条消融削弱了「全协方差」作为卖点的分量**，也支持我在 2.2 的判断：本文能 work 主要靠工程稳定化措施与证据正则，而不是先验族的选择。想复现的人可以先做 NIG（实现更简单），只在关心域外泛化时上 NIW。
3. **读出方式：epistemic > total > aleatoric**（ETH3D AUSE 0.1318 / 0.1341 / 0.1452）。差距不大但顺序稳定。前两者只差因子 $(\kappa+1)$，接近是必然；有意义的是纯 aleatoric 最差，说明 $\kappa$ 携带的「证据量」信息确实有用。
4. **证据正则不可省**：去掉后模型会「inflating evidence parameters」表达无理由的确定性——也就是退化回过度自信。论文未给出去掉后的具体数值（或我未读到），所以这条只有定性结论。
5. **Tricky24（透明/反射，32 场景）上优势很小**：AUROC 0.4786 vs MASt3R 0.4523。**注意两个数字都低于 0.5**，即在这个专项集上，两种不确定性作为「不可靠区域检测器」都基本等同于随机猜测甚至略差。论文的措辞是 Trust3R「showing better awareness of unreliable geometry near refraction-induced boundaries」，但我认为这个结论被数值本身削弱了：0.4786 的 AUROC 说不上「有意识」。这是全文我认为**最应该保留怀疑**的一处结果，也与论文承认的「单峰分布无法表达反射下的多解」这一局限直接对应——透明/反射恰恰是多峰问题，用单峰分布做不了。

**与 baseline 的可比性与协议一致性。**

- **强项**：所有 UQ baseline 共享同一冻结 backbone、同一训练数据、同一调度。这是本文实验设计最扎实的地方——UQ 方法对比最容易被「训练配置不同」污染，这里被控住了。MC dropout 的 $T=16$、ensemble 的 $K=5$ 都是文献常用设定，没有明显的削弱 baseline 迹象。
- **需要留意的**：（a）ScanNet++ 与训练数据同源，它同时也是论文摘要用来宣传「25% AURC / 41% AUSE」的数据集——**摘要的 headline 数字来自最有利的 in-domain 设定**，三数据集均值（AURC $-7\%$ ）才是更公允的概括。（b）oracle 归一化的指标在不同数据集间不可直接比较绝对值（KITTI 的 $\Delta R$ 量级本身就比 ScanNet++ 大一个档），只能同数据集内横向比方法。（c）几何精度对比只跟裸 MASt3R 比，没有跟其他「加了额外头并微调」的方法比，因此「精度也提升了」这一条的归因不够干净。
- **我未能核实的**：Appendix B 的完整训练数据配比、Tab. 8 的 MASt3R-SLAM 位姿数值细节、过度自信失败率所用的 $q\_{err}/q\_{unc}$ 具体分位数。这些都通过 HTML 版单次抓取未能覆盖。

## 5. 局限

### 论文明确承认

- **逐点单峰分布**：「The current predictive distribution is unimodal at each 3D point. It therefore cannot explicitly represent multiple plausible 3D explanations in cases such as repeated patterns, strong reflections, or large occlusions.」这是最本质的局限——重复纹理下「这个点在近处还是远处」是一个**多峰**问题，单峰 Student-t 只能用「一个很宽的分布」去近似，结果是不确定性数值变大但**说不出峰在哪**。
- **无跨像素空间协方差**：采用 mean-field 假设，逐点独立建模，不表达相邻像素误差之间的相关性。这限制了它在需要联合分布的下游（严格的 BA 信息矩阵、区域级风险评估）中的用法。

### 我推断的风险

- **不确定性质量受冻结 backbone 上限约束**。头只是对 backbone 表征的读出；如果 backbone 在某类输入上根本没有「我不熟悉」的内部信号，头也无法凭空造出来。Tricky24（透明/反射）上 AUROC 仅 0.4786 很可能就是这个天花板的体现——MASt3R 的表征里没有编码「这是镜面」这一信息。
- **aleatoric / epistemic 的分解只分大小、不分方向**。由 $\boldsymbol{\Sigma}\_{\text{epi}}=\boldsymbol{\Sigma}\_{\text{alea}}/\kappa$ （2.3 公式 4）可见两者严格共线。宣传语上的「principled decomposition」在数学上成立，但实际信息量比「两个独立的不确定性来源」要少。论文未讨论这一点。
- **证据正则中 $\kappa+\nu$ 简单相加**，两种语义不同的证据可互相替代，可能导致分解质量下降（见 2.3 分析）。
- **域外收益的证据偏薄**。真正的域外测试只有 ETH3D（消融用）和 Tricky24（优势微弱），而摘要 headline 数字来自训练同源的 ScanNet++。「Trust3R 在没见过的场景更可信」这个最有价值的主张，现有实验支持度不如 in-domain 结果那么强。
- **超参 $\lambda\_{\text{evi}}$ 的敏感性未见报告**。证据正则是我判断的 work 关键，但论文只给了 $10^{-3}$ 这个取值，没有敏感性分析。复现时这可能是最需要调的旋钮。

### 工程落地风险

- **没有官方权重**（见第 7 节）。想用必须自己训，虽然只训两个头（约 10.5 GPU·h），但还要先备齐 ScanNet++/ARKitScenes/Waymo/MegaDepth 四套数据（各自需申请），数据准备的成本远高于训练本身。
- **推理开销 +64%**（49.35→80.92 ms/pair）。对实时 SLAM 前端不是可忽略的量，需要权衡。
- **`infer.py` 只输出原始 NIW 张量**（kappa/nu/Psi），逐点方差要使用者自己按公式算。若实现时搞错 $\nu-4$ 与 $\nu-2$ （预测分布用 $\nu-2$、矩分解用 $\nu-4$，见 2.3 公式 2 与 4），会得到量级错误但看起来「合理」的不确定性图——这是一个安静的坑。

### 许可证 / 数据风险

- **CC BY-NC-SA 4.0，明确禁止商用**，且继承自 MASt3R / DUSt3R / CroCo（Naver 系）。ShareAlike 条款还要求衍生作品沿用同一许可。任何商业场景都不能直接用这套代码或其衍生权重。
- 上游 MASt3R backbone 权重同样受 Naver 的非商用条款约束，`CHECKPOINTS_NOTICE` 文件即为此而设。
- Waymo、ScanNet++ 等训练数据各有独立的使用条款与申请流程，需分别确认。

## 方法谱系

- **直接基于（backbone 与靶子）**：[MASt3R](2024-mast3r.md) — Trust3R 冻结 MASt3R 作为 backbone，其批评对象也正是 MASt3R 内置的 confidence map；主实验全部是 Trust3R vs MASt3R confidence 的对照。
- **范式源头**：[DUSt3R](2023-dust3r.md) — confidence-weighted pointmap 回归这一范式的起点，也是「confidence 作为损失加权项」这一做法的出处，即本文要替换的东西。
- **泛化验证的第二个 backbone**：[VGGT](2025-vggt.md) — 论文把同一框架挂到 VGGT 上验证方法可迁移（ $\rho$ 0.3162→0.6419）。
- **同期的「置信度当一等公民」路线**：[R³](2026-r3.md)（旋转/平移解耦置信度做聚合权重与 keyframe 效用）、[D4RT](2026-d4rt.md)（消融显示置信度监督对位姿贡献最大）。三者共同指向同一个判断：前馈重建的下一步增量有相当一部分在「可靠性建模」而非「精度堆叠」上。
- **非几何领域的理论来源**：evidential deep learning / NIW 共轭先验（Amini 等的 deep evidential regression 一脉），本文自称贡献不在先验本身而在稠密 pointmap 上的稳定嫁接。

## 6. 与相似方法对比

**本篇在本仓库的定位**：`3d-reconstruction` 方向已有 33 篇前馈方法分析，但**「不确定性建模」这条线此前是空白，Trust3R 是该分支首篇**。因此本节的重点不是比精度，而是把「置信度/不确定性」这条隐线在已入库方法中梳理出来。

**核心区分维度：confidence head 与 evidential uncertainty 的本质不同。**

| 维度 | DUSt3R / MASt3R / MoGe 式 confidence | Trust3R 式 evidential uncertainty |
|---|---|---|
| 训练目标 | 回归损失的**可学习加权项**（robust regression 的副产物） | 预测分布的**负对数似然**（分布本身是建模对象） |
| 概率解释 | 无。数值无单位、无标度 | 有。是 Student-t 的尺度矩阵，量纲与 3D 坐标平方一致 |
| 输出形式 | 逐像素标量 | 逐点 $3\times3$ 协方差（可取迹变标量） |
| 可分解性 | 不可分解 | 可解析分为 aleatoric / epistemic |
| 跨图像可比 | 不保证 | 有分布语义，原则上可比 |
| 能否传播到下游 | 只能当启发式权重用 | 可作为信息矩阵进入加权最小二乘 / BA |
| 校准保证 | 无（分布外可任意失效） | NLL 把宽度「钉」在真值散布上 |
| 额外开销 | 几乎为零（本就是训练的一部分） | +64% 推理时延、+0.45 GB 显存 |

具体方法对比：

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| [MASt3R](2024-mast3r.md) | 同一 backbone；都输出逐像素可靠性信号 | MASt3R 的 confidence 是回归损失加权项，无概率解释，论文实测其「认不出最糟的点」（AUSE 三集均值 0.5178 vs Trust3R 0.1684）；Trust3R 是外挂在其上的证据分布头 | 只要匹配/重建本身、不依赖可靠性数值时用裸 MASt3R；需要可排序、可传播的不确定性时加 Trust3R |
| [DUSt3R](2023-dust3r.md) | confidence-weighted pointmap 范式的共同祖先 | DUSt3R 首创 confidence 加权（用于 robust regression），Trust3R 指出这一用法被后续工作误当置信度借用 | DUSt3R 是范式起点，实际用应选其继 |
| [VGGT](2025-vggt.md) | Trust3R 的第二个验证 backbone | VGGT 自带 confidence 同属启发式；挂上 Trust3R 后 $\rho$ 0.3162→0.6419，**提升幅度大于 MASt3R 上**，说明 VGGT 的原生 confidence 校准更差 | 需要多视图/大规模前馈几何时用 VGGT；若下游依赖可靠性加权，Trust3R 在 VGGT 上收益更大 |
| [R³](2026-r3.md) | **都把置信度当一等公民**，都验证了置信度与真实误差的相关性，都是压在冻结 backbone 上的轻量控制层 | **建模范式不同**：R³ 是**判别式加权**——旋转/平移各出一个 softplus 标量，同一信号身兼损失权重、聚合 softmax 权重、keyframe 效用、离群门控四职；Trust3R 是**生成式分布**——输出完整 NIW 参数与 $3\times3$ 协方差。**验证方式也不同**：R³ 用等质量分箱证明置信度对误差单调（附录 D.2），Trust3R 用 AURC/AUSE/Spearman 与 oracle 作差。**粒度不同**：R³ 是逐帧对（位姿级），Trust3R 是逐点（几何级） | 关心相机轨迹的可靠性与流式装配选 R³；关心稠密几何逐点可信度、且需要概率语义传播给 BA 选 Trust3R。**两者正交、原则上可叠加** |
| [D4RT](2026-d4rt.md) | 都发现「知道自己哪里不确定」对几何质量有实质影响 | D4RT 的置信度是 13 维输出里的一个**辅助监督头**（ $-\log c$ 惩罚，Kendall & Gal 式异方差建模），其消融显示**去掉置信度监督对位姿 RPE-R 影响最大（+0.115）**——这是从反面为 Trust3R 的动机提供的独立证据：置信度不只是损失技巧，它实际塑造了几何一致性。但 D4RT 止步于「用它当辅助损失」，没有追问其概率语义 | 需要动态 4D 统一查询接口选 D4RT；需要把置信度本身做成可解释产品选 Trust3R。**D4RT 的消融结论正是 Trust3R 值得做的理由** |
| [MoGe](2024-moge.md) | 都输出逐像素可靠性相关量 | MoGe 系的 mask/confidence 面向单目仿射不变几何，同属启发式；Trust3R 目前只验证了 MASt3R/VGGT 两个双视图/多视图 backbone，未在单目 backbone 上验证 | 单目几何选 MoGe；Trust3R 能否迁移到单目 backbone 是开放问题 |
| Heteroscedastic 回归（论文 baseline，未单独建档） | 都是单次前向、都输出概率化方差 | heteroscedastic 直接回归 $(\boldsymbol{\mu},\boldsymbol{\Sigma})$，**只能表达 aleatoric**；Trust3R 多出 $\kappa,\nu$ 两个证据数因而能表达 epistemic。代价仅 +10.8 ms（70.14→80.92） | 只需「哪里噪声大」且要最省时选 heteroscedastic；需要区分「本质歧义」与「模型没学会」选 Trust3R |
| MC Dropout / Deep Ensembles（论文 baseline） | 都提供有概率依据的不确定性 | 采样类要多次前向（16 次 / 5 模型），推理 1225.77 / 316.88 ms，ensemble 训练 100.2 h、显存 13.60 GB；Trust3R 单次前向闭式解 | 稠密几何场景下采样类基本不可用，这是本文最有力的对照 |

**这条线的开放问题**（本仓库后续可追）：不确定性建模目前都挂在冻结 backbone 上做读出，尚无工作把「知道自己不确定」写进 backbone 的预训练目标；多峰几何不确定性（重复纹理、镜面）无人处理；R³ 的位姿级置信度与 Trust3R 的点级不确定性能否统一进一套框架也没人做。

## 7. 复现判断

- **Git 地址**：<https://github.com/phai-lab/Trust3R>（2026-07-31 核实存在，20 stars，4 commits）。
- **是否开源**：**是**。顶层含 `train.py`、`infer.py`、`requirements.txt`、`LICENSE`、`NOTICE`、`CHECKPOINTS_NOTICE`，目录 `dust3r/`、`mast3r/`（vendored 上游代码）、`scripts/`、`assets/`。
- **是否开源训练**：**是，且相当完整**。`train.py` + `scripts/` 下 7 个 launcher：`run_gated_niw_train.sh`、`run_gated_niw_train_grpost.sh`、`run_gated_niw_train_grpost_uc_resume.sh`、`run_gated_nig_train.sh`、`run_gated_nig_train_grpost.sh`、`run_hetero_train.sh`、`run_ens_parallel.sh`。**注意这套脚本覆盖了论文的全部消融变体**（NIW/NIG × 带不带 gated-residual 后处理，加上 heteroscedastic 与 ensemble 两个 baseline），意味着论文的消融表原则上可复现，而不只是主结果。训练由环境变量驱动，需指定 ScanNet++/ARKitScenes/Waymo/MegaDepth 四个 dataset root，分两阶段。
- **代码可用性**：好。环境要求明确（Linux、CUDA 12.1、PyTorch 2.x、Python 3.11、conda），依赖走 `requirements.txt`，CroCo 的 CUDA attention kernel 编译为可选项。`infer.py` 支持单对图像推理，输出标准 MASt3R 预测 + NIW 张量（kappa, nu, Psi）。
- **权重可用性**：**无 Trust3R 权重，这是最大的缺口**。README 明写「Trust3R checkpoints are **not** stored in git. Put your local checkpoints under `checkpoints/` and pass them through `PRETRAINED`, `OUT`, or `OUT_ROOT`」——即代码假定你自己训出权重。仓库提供的唯一下载链接是**上游 MASt3R backbone**：`wget https://download.europe.naverlabs.com/ComputerVision/MASt3R/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth -P checkpoints/`。README 中**没有** TODO 清单、没有「coming soon」、没有权重发布承诺，所以不宜期待后续补发。这也解释了仓库仅约 2.2 MB 的体积——纯代码，无任何二进制资产。
- **许可**：**CC BY-NC-SA 4.0，禁商用**。LICENSE 文件正文首句为「MASt3R, Copyright (c) 2024-present Naver Corporation, is licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 license」，README 声明 Trust3R 继承自 MASt3R / DUSt3R / CroCo。GitHub sidebar 的 license 字段显示 NOASSERTION，是因为仓库 vendored 多份上游 license 导致自动识别失败，**实际许可是明确的 CC BY-NC-SA 4.0**。
- **数据可获得性**：四个训练集（ScanNet++、ARKitScenes、Waymo、MegaDepth）均公开但需各自注册/申请，Waymo 与 ScanNet++ 的条款较严。评测集 ScanNet++/KITTI/TUM RGB-D/ETH3D/Tricky24 公开可得。**数据准备是本次复现的主要成本项**，远超训练本身。
- **预计环境成本**：训练 10.5 GPU·h、峰值显存 3.16 GB——**单张消费级 GPU（12 GB 起）一天内可完成**，是本仓库入库论文里复现门槛最低的之一（对比 D4RT 的 64 TPU × 2 天）。这个低门槛直接来自「冻结 backbone、只训两个轻量头」的设计。
- **最小复现路径**：
  1. 建环境（Python 3.11 / CUDA 12.1 / PyTorch 2.x），下上游 MASt3R backbone 权重，先跑 `infer.py` 确认前向通路（此时 NIW 头是随机初始化的，只验证管线不看数值）。
  2. **只准备 ScanNet++ 一个数据集**，跑 `run_gated_niw_train_grpost.sh` 训 10 epoch，在 ScanNet++ 上算 AURC/AUSE/Spearman $\rho$，与论文 Tab. 1 的 0.1223 / 0.0444 / 0.4930 对比。少了三个数据集，绝对值大概率对不上，但**相对 MASt3R confidence 的改善方向**应当复现。
  3. 跑 `run_hetero_train.sh` 得到 heteroscedastic 对照，验证「证据建模 > 单纯加一个方差头」这个关键论断——**这是最值得亲手验证的一条**，因为它决定了 NIW 这套复杂度是否必要。
  4. 跑 `run_gated_nig_train.sh` 对照 NIW vs NIG，验证「全协方差增益很小」的判断（预期 in-domain 几乎无差）。
  5. 消融门控残差（`run_gated_niw_train.sh` 不带 `grpost`），验证 AURC 0.1349→0.1788 这个我认为最有信息量的消融。
  6. 若要验证域外主张，加 ETH3D 评测（不需重训）。
- **是否值得复现**：**值得，优先级偏高**。理由：训练成本极低（一天单卡）、代码含全部消融变体、且它验证的是一个**可复用到其他 backbone 的通用机制**而非单个模型的数字。最有价值的两个验证点是「证据建模 vs heteroscedastic」（决定复杂度是否必要）和「门控残差消融」（揭示均值精化与方差估计的耦合）。主要阻力是四套数据集的准备工作和禁商用许可。

## 8. 后续动作

- [ ] 若开始复现，创建 `reproductions/3d-reconstruction/trust3r/README.md`，按第 7 节最小路径推进，重点记录 heteroscedastic 对照结果
- [ ] 创建 `comparisons/3d-reconstruction/uncertainty-in-feedforward-reconstruction.md` —— 本篇是本仓库不确定性建模分支的首篇，可把 DUSt3R/MASt3R/VGGT/MoGe 的 confidence、[R³](2026-r3.md) 的解耦置信度、[D4RT](2026-d4rt.md) 的辅助置信度监督与本篇的证据分布横向拉平（骨架已在第 6 节写好）
- [ ] 在 `comparisons/3d-reconstruction/visual-geometry-foundation-models.md` 中增设「不确定性/可靠性建模」维度列，把已入库前馈方法的置信度机制补齐
- [ ] 跟踪官方是否补发权重（当前 README 无任何发布承诺，倾向不会）；若发布则更新 `weights_availability` 与 `oss_last_checked`
- [ ] 待查：论文 Appendix B 的完整训练数据配比、Tab. 8 的 MASt3R-SLAM 位姿数值、过度自信失败率所用的 $q\_{err}/q\_{unc}$ 分位数取值（本次 HTML 抓取未覆盖，需读 PDF 附录）
- [ ] 开放问题记录：多峰几何不确定性（重复纹理/镜面）尚无工作处理，Tricky24 上 AUROC 0.4786 说明这是真实缺口，可作为选题方向

## Sources

- Paper (arXiv): <https://arxiv.org/abs/2605.19539>
- HTML 全文: <https://arxiv.org/html/2605.19539v1>
- Project page: <https://trust3r-z.github.io/>
- Code: <https://github.com/phai-lab/Trust3R>（2026-07-31 核实）
- README（权重与许可声明）: <https://raw.githubusercontent.com/phai-lab/Trust3R/main/README.md>
- LICENSE: <https://raw.githubusercontent.com/phai-lab/Trust3R/main/LICENSE>
