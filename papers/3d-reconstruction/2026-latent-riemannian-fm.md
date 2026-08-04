---
type: paper-analysis
title: "Latent Riemannian Flow Matching for Geometry-Grounded 3D Foundation Models"
year: 2026
venue: "arXiv"
arxiv: "2607.19120"
paper_url: "https://arxiv.org/abs/2607.19120"
code: "https://lisaweijler.github.io/geometry-grounded-rfm/"
github: ""
open_source: false
license: ""  # 未核到：项目页 code 标 coming soon，无仓库
training_open_source: "false"
oss_last_checked: 2026-08-03  # 2026-08-03 核实：项目页 lisaweijler.github.io/geometry-grounded-rfm/ 的 code 入口标 coming soon，未找到对应 GitHub 仓库
direction: [3d-reconstruction]
method_family: [flow-matching, riemannian-generative-model, 3d-foundation-model]
tasks: [novel-view-synthesis, 3d-scan-generation, depth-generation]
datasets: []
metrics: []
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [TU Wien, Fondazione Bruno Kessler, Imperial College London]
key_idea: "在冻结 VGGT 编码器的潜空间里做黎曼流匹配：让生成过程沿几何结构诱导的流形而非欧氏直线插值，从稀疏无位姿 RGB 观测生成几何自洽的新视角与 3D 扫描。"
supersedes: []
builds_on: []
prerequisites: []
updated: 2026-08-03
---

# Latent Riemannian Flow Matching for Geometry-Grounded 3D Foundation Models

<!--SECTION:prereq-->

## 前置知识

本仓库 `learning/` 里已有的锚点：

- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 本文的条件之一就是目标相机位姿 $\pi \in SE(3)$ ，而且只需要**相对**位姿。不清楚外参/内参怎么把 3D 点打到像素上，就无法理解「为什么只给相对位姿就够」以及评测里 FoV 统一那一整套操作。
- [4. 深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — 生成出的 latent 是靠**冻结的 VGGT DPT 头**解成 depth map 与 point map 的，两套指标（RMSE/ARel/ δ 与 Acc/Comp/Chamfer）分别落在这两个表示上。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — VGGT 的深度与点图都是 up-to-scale-and-shift 的，所以评测前必须做最小二乘 scale-shift 拟合（深度）或 Umeyama 相似变换（点图）。不理解这一点会误读 Table 4 里 ETH3D 的绝对厘米数。
- [3. 三角化：两条视线交出一个 3D 点](../../learning/basics-3d-geometry.md#triangulation) — baseline DepthSplat 本质是 MVS + 3DGS，依赖三角化，所以在 one-sided（外推）设定下会崩。本文的对照逻辑建立在「三角化 well-posed 与否」这条轴上。
- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 可训练的部分就是一个交错 SA/CA 的 transformer：SA 在 latent token 内部做空间结构，CA 从 latent query 去查 context token。分不清 self 与 cross 的 Q/K/V 来源，读不懂 2.1 的 `SA-CA-SA⁴-CA-SA⁴`。
- [2. Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — VGGT encoder 是 ViT 家族，latent 是 per-patch token；「latent 落在超球面上」这个结论是 per-token 成立的（LayerNorm 是 per-token 归一化）。

`learning/` 里暂无锚点、但本文强依赖的三块，简述如下（不要去别处找锚点，本仓库确实没有）：

**Flow matching（流匹配）**：一类生成模型。设一条从噪声分布 $p\_0$ 到数据分布 $p\_1$ 的概率路径，训练一个神经网络去回归「在时刻 $t$ 、位置 $x$ 处，样本该往哪个方向走多快」这个速度场 $u\_t(x)$ ；推理时从噪声出发对这个速度场做数值积分（ODE 求解）就得到样本。和 diffusion 的差别主要在训练目标形式：flow matching 直接回归速度，路径可以自己指定（最常用的就是噪声与数据之间的**直线**插值）。关键点是：**直线插值这个默认假设，前提是数据所在空间是欧氏的**。

**黎曼流形与 Exp/Log 映射**：当数据不在整个 $\mathbb{R}^n$ 里、而是被约束在一个弯曲子集（流形）上时，「两点之间的直线」不再合法——直线会离开流形。取而代之的是**测地线**（流形上的最短路径）。两个工具把「切空间里的向量」与「流形上的点」互相翻译：指数映射 $\mathrm{Exp}\_x(v)$ 表示「从点 $x$ 出发、沿切向量 $v$ 走测地线，落在哪」；对数映射 $\mathrm{Log}\_x(y)$ 是它的逆，表示「从 $x$ 到 $y$ 该沿哪个切向量走多远」。黎曼流匹配（RFM）就是把 flow matching 里所有欧氏运算（加法、直线插值、Euler 步）替换成对应的流形运算（Exp、测地线插值、黎曼 Euler）。

**超球面（hypersphere）与零均值约束**：半径为 $r$ 的超球面是 $\{x : \lVert x \rVert\_2 = r\}$ 。本文用到的是它与「零均值超平面」 $\{x : \langle \mathbf{1}, x \rangle = 0\}$ 的交集——即「所有分量之和为 0、且模长固定」的点集，记作 $\mathcal{S}^{C-2}$ （维度比普通球面 $\mathcal{S}^{C-1}$ 再少 1，因为多了一个线性约束）。**为什么这和 LayerNorm 有关**：LayerNorm 先减去 per-token 均值（等价于正交投影到零均值超平面），再除以标准差（等价于把模长缩放到固定值 $\sqrt{C}$ ）。所以「过了 LayerNorm 的特征」在数学上就是「落在 $\mathcal{S}^{C-2}$ 上的点」。这一步是全篇的逻辑基石，务必在读 2.2 之前想清楚。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**：把 VGGT 从「确定性前馈重建器」改造成「生成器」，做法是在**冻结 VGGT encoder 的原始 latent 上**直接跑流匹配——不压缩、不换表示（不转 Gaussian、不转 mesh、不转 video-VAE latent）。可训练部分只有一个约 **50M 参数**的 transformer 速度场，几何解码头全部冻结复用。
- **最漂亮的一步是「几何先验来自归一化层」这个论证**。别的论文说「数据在低维流形上」只是**假设**（manifold hypothesis）；本文证明在 VGGT 这里流形是**显式已知**的：latent 定义为最后 DPT 头的输入，而每一路特征进头之前都要过一个 LayerNorm，LayerNorm = 减均值（投影到零均值超平面）+ 缩放到固定范数（投影到球面），于是 latent 精确地落在 $\mathcal{S}^{C-2}$ 上；四路特征拼接 ⇒ 四个超球面的**乘积流形**。因此在 $\mathbb{R}^{4C}$ 上做欧氏流匹配会强迫概率路径穿过这些球的**低密度内部**，导致 mode collapse 与解码歧义。修法就是把 flow matching 整体换成黎曼版本。
- **核心消融坐实了这个论证**（Table 5，ScanNet++ two-sided N=2 high overlap）：换回欧氏流匹配后**每一个指标都退化**，其中外观受损最重（LPIPS 恶化约 44%、RGB FID 约 29%），深度退化更温和但一致（约 11–18%）。也就是说「显式建模流形结构」不是可有可无的调参，是必要条件。
- **几何侧的证据很硬，而且是在用更少相机信息的前提下拿到的**。本方法接受**任意数量、无位姿、任意顺序**的 context，只要目标视角的相对位姿；Gen3R 需要带位姿 context **加上中间所有帧的相机矩阵**，DepthSplat 需要**至少 2 个带位姿** context。在这个不对称下：ScanNet++ 深度上本方法**在 low overlap 的表现好于两个 baseline 在 high overlap 的表现**；从 high→low 的 δ 相对退化最坏只掉 7.3%，而 DepthSplat 掉 14.9%、Gen3R 掉 18.1%。3D 扫描生成上，OOD 的 ETH3D（场景物理尺度约 ScanNet++ 的 7×）Gen3R 几乎崩掉（Chamfer 177.7cm），本方法 46.37cm。
- **但 RGB 侧要诚实：在 RE10K 上明显落后**。two-sided N=2 时 DepthSplat 24.61 dB / LPIPS 0.092 vs 本方法 17.53 / 0.290，Gen3R 也领先。论文自己承认 RGB 指标是「reported for completeness」、几何才是主目标，且 VGGT token 是为几何推理优化的、RGB 解码器只是「repurpose」这些特征。**推断：RE10K 是前向为主、运动平滑、overlap 极高（95%/88%）的 regime，正是几何先验帮不上忙、外观细节主导的场景；本方法把容量押在几何上，且 RGB 是靠外接 DPT 头解出来的二等公民。**
- **开源状态（2026-08-03 核实）**：项目页 <https://lisaweijler.github.io/geometry-grounded-rfm/> 的 code 入口标 **coming soon**，未找到对应 GitHub 仓库，故 `open_source: false`。训练成本是 **16× H100 / 320k steps**（主模型）**外加 20 GPU / 163k steps**（RGB 头），在无代码无权重的情况下基本不可复现。
- **不是 landmark，但方向判断值得记**：它给出的可迁移结论是「**预训练编码器的 latent 常有球面结构，直接当欧氏空间做生成会掉性能**」。论文引用的并行工作独立佐证了这条——VGGT-World 同样发现速度预测式流匹配在该空间不稳定，另有工作发现 DINOv2 embedding 也在超球面上、需要 RFM 才不 mode collapse。这条洞察的适用面远大于本文这一个任务。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **两个范式各缺一半**。论文的立论非常干净：几何基础模型（VGGT 一类）从无位姿图像给出强 3D 先验，但它们**纯前馈、确定性**——「cannot generate plausible geometry beyond what the input views directly support」，也就是观测覆盖不到的地方无话可说。反过来，3D 场景生成模型要从稀疏输入产出连贯结果，**必须依赖强几何先验**，否则多视角不一致。本文要做的是把这两半接上。
- **问题被显式建模成条件生成**。给定一组无位姿 RGB 图像抽出的 context token $c = \{c^{(1)}, \dots, c^{(N)}\}$ 与目标位姿 $\pi \in SE(3)$ ，在流形 $\mathcal{M}$ 上建模条件分布 $p(x\_1 \mid c, \pi)$ ，其中 $x\_1$ 是目标视角对应的 latent code。生成出的 $x\_1$ 再由 VGGT 的 DPT 头解成几何（点云、深度），并经一个额外训练的辅助头解成 RGB。
- **NVS 本质是 ill-posed，这一点被当作出发点**。论文指出前馈 NVS 方法「commonly treat NVS as a well-posed problem」，而一组局部观测可以对应多个合理的底层场景。承认这个歧义就要求生成式建模。
- **对现有生成式路线的三条批评**：(1) 依赖 2D/video 生成先验的方法**缺显式 3D 先验**，把 3D 重建当后处理，几何知识只能从大数据里隐式学、训练昂贵、易多视角不一致；(2) 显式注入 3D 结构的做法（深度条件、与重建管线紧耦合）**仍然训练昂贵**或需两阶段；(3) latent 空间方法直接生成 3D 基元（Gaussian 等），等于**提前 commit 到一种下游表示**。
- **对「压缩」的明确拒绝**。论文选择把 latent 定义为 VGGT encoder 输出（最后 DPT 头的输入），理由有两条：避免解码时昂贵的自/交叉注意力；以及「avoids the reconstruction loss of an additional compression stage」——不加 VAE 就没有压缩重建损失。代价是要面对 $x \in \mathbb{R}^{8192}$ 这种高维 latent，而高维 latent 用欧氏 diffusion/flow matching 出名地难建模。
- **naive 做法会直接崩**。论文写得很直接：把标准 flow matching 套到这个空间会导致「catastrophic mode collapse」。这是全文技术路线的触发点。
- **接口层面的能力声明**：完全 order-invariant（对 context 视角顺序不变）、可以只给**一个** context 视角、一次生成**一个**目标视角、只要相对目标位姿。论文强调这移除了 video-diffusion 类方法的**轨迹与邻接假设**、以及显式 3D 重建方法的**多 context 视角要求**。

### 我的理解

这篇论文真正解决的不是「怎么做 3D 生成」，而是一个更窄也更实用的问题：**已经有一个很强的冻结几何模型了，怎么在不破坏它的前提下给它加上「想象力」**。

这个问题的难点在于「不破坏」三个字。业界通行的做法是把基础模型当特征提取器，然后接一个新的生成空间（video VAE latent、Gaussian 参数、SDF 场），但每接一次就损失一次：新空间是为别的目标训的，几何先验在转换中被稀释，而且下游解码头也要重训。本文的选择是**根本不换空间**——生成的东西就是冻结 DPT 头本来要吃的那个 token。这样一来「几何先验有没有被保住」这个问题就不用回答了，因为解码路径一行没改。

于是问题被规约成了纯粹的技术问题：**能不能在这个 token 空间里稳定地做生成**。答案是不能——除非你先搞清楚这个空间长什么形状。这就是 2.2 的内容，也是本文唯一真正新颖的洞察。我认为把「latent 的形状」从假设降格为**可推导的事实**，比论文实验里任何一个数字都更有价值：它意味着这类分析可以机械地套到任何「latent 定义在某个 LayerNorm 之前」的基础模型上，而这几乎是所有现代 ViT。

另一个容易被忽略的贡献是**接口的解放**。论文把「不需要位姿、不需要轨迹、顺序无关、一个视角就行」放在 introduction 结尾单独一段，读起来像是 nice-to-have，实际上它是这套方法能成立的**结构性后果**而非附加特性：因为 context 只是通过 cross-attention 进来的一组 token，没有任何地方假设它们构成一条轨迹。相比之下 Gen3R 之所以要中间帧的相机矩阵，是因为它底层是 video diffusion——「视频」这个容器本身就把轨迹假设焊死了。

### 我的推断风险

- **「不压缩」的收益与代价论文只算了一半**。避免压缩重建损失是真的，但代价是 latent 维度 8192、且必须在这个高维空间里训生成模型。论文没有做「加一个轻量压缩阶段」的对照实验，所以「不压缩优于压缩」这个隐含主张**没有直接证据**——它只证明了「不压缩 + 黎曼」优于「不压缩 + 欧氏」。
- **catastrophic mode collapse 的证据是间接的**。论文引用并行工作 [31] 来支持这个说法，自己给的量化对照是 Table 5——但 Table 5 里的欧氏 baseline 并没有「崩掉」，只是每个指标退化 11–44%。**推断：论文正文里 "catastrophic mode collapse" 这个措辞比它自己的实验证据更强**，实测更像「一致但不致命的退化」。想引用「欧氏流匹配在此空间会崩」时应该谨慎，Table 5 支持的是「会显著变差」。
- **「一次一个目标视角」在问题定义层面就限制了它能声称的东西**。论文把这个列为局限，但我认为它同时影响了立论：如果目标是「从稀疏观测恢复完整 3D 场景」，那么逐视角生成 + 事后融合与「联合生成」在多视角一致性上不是同一个问题。3D 扫描实验（4.2）能看到融合后一致，但那是在 high overlap 两侧包夹的设定下测的，不能外推到自由轨迹。

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法一句话**：不换表示、不做压缩，直接在冻结 VGGT encoder 的 latent 上做生成；但因为这个 latent 空间实际上是**四个零均值超球面的乘积流形**，所以流匹配必须用黎曼版本——概率路径沿测地线走，积分步用指数映射，全程严格留在流形上。
- **完整 pipeline**：一组稀疏无位姿 RGB → **冻结 VGGT encoder** 抽 per-view latent token（即 context $c$ ）→ 从流形上的均匀噪声 $x\_0$ 出发，用学到的速度场 $v\_\theta(x\_t, t, c, \pi)$ 跑 **20 步黎曼 Euler** → 得到目标视角的 latent $x\_1$ → **冻结 DPT 头**解出 point map / depth，**另训的 RGB DPT 头**解出彩色图。
- **三个「冻结」与一个「训练」**：VGGT encoder 冻结、几何 DPT 头冻结、（用于对照的上界也是原生 VGGT）；训练的是 ①约 50M 参数的 flow transformer，②一个额外的 RGB DPT 头（独立训练 + 1k step 混合微调）。
- **条件化的两条通路**：context token $c$ 通过 **cross-attention**（作 K/V）进入；目标位姿 $\pi$ 通过 **ProPE**（Projective Positional Encoding）直接注入 cross-attention 操作；流时间 $t$ 通过 **AdaLN** 注入 self-attention 块。三种条件走三条不同通路，互不干扰。
- **为什么条件化在数学上极简**：训练目标场 $u\_t(x \mid x\_1)$ **只依赖端点** $x\_0, x\_1$ ；条件 $(c, \pi)$ 只影响「训练对从哪个联合分布里采」，既不改变测地线本身也不改变沿线速度。所以从无条件 RFM 到条件 RFM，损失函数唯一的变化是网络吃两个输入（详见 2.3）。

<!--SECTION:arch-->

### 2.1 架构解析

![Figure 1：方法总览。稀疏无位姿 RGB 经冻结 VGGT encoder 抽 per-view latent token；黎曼流匹配模型 $v\_\theta$ 以这些 token 与目标相机位姿为条件，在四个零均值超球面的乘积流形上生成目标视角 latent；冻结 DPT 头解出 point map（PM），另训的 RGB decoder 解出彩色图（图源：arXiv 2607.19120, Latent Riemannian Flow Matching for Geometry-Grounded 3D Foundation Models）](../../assets/3d-reconstruction/2026-latent-riemannian-fm/overview.png)

**模块分解表**：

| 模块 | 输入 | 输出 | 是否训练 | 职责 |
|---|---|---|---|---|
| VGGT encoder | 稀疏无位姿 RGB（本方法预处理到 294×518） | 每视角 latent token， $x = \bigoplus\_{i \in \{4,11,17,23\}} h\_i$ ， $C = 2048$ ，故 $x \in \mathbb{R}^{8192}$ | **冻结** | 提供 3D 先验。latent 定义为「最后 DPT 头的输入」，即绕开解码时昂贵的自/交叉注意力 |
| 四路输入投影（4 个独立 linear） | $x\_t$ 的四个球面分量，各 $\mathbb{R}^{2048}$ | 各投到 $\mathbb{R}^{D/4}$ ，拼成 $h \in \mathbb{R}^{D}$ ， $D = 512$ | 训练 | 把乘积流形上的点压到一个统一工作表示。**注意四路是分开投的**，与乘积结构对应 |
| flow transformer backbone | $h$ ；条件 $c$ 、 $\pi$ 、 $t$ | 内部 token 表示 | **训练（约 50M 参数）** | 交错模式 `SA-CA-SA⁴-CA-SA⁴`：SA 块用 **RoPE** 提供空间结构、用 **AdaLN** 注入时间 $t$ ；CA 块以 $h$ 为 query、context token $c$ 为 K/V，目标位姿 $\pi$ 经 **ProPE** 注入 CA |
| 四路输出投影（4 个独立 linear）+ 切空间投影 $\Pi\_{x\_t}$ | backbone 输出 token | 合法速度 $v\_\theta(x\_t,t,c,\pi) \in T\_{x\_t}\mathcal{M}$ | 训练（投影本身无参） | 先映回环境空间 $\mathbb{R}^{C}$ ，再用 $\Pi\_{x\_t}$ 强制零均值与正交，保证输出是**切向量**而不是任意向量 |
| 冻结几何 DPT 头 | 生成的 $x\_1$ （撤销 unit-radius 缩放后） | point map / depth map | **冻结** | 原生 VGGT 头，一行不改。这是「不换表示」的兑现处 |
| RGB DPT 头 | 冻结 aggregator token，形状 $[B, S, P, 4 \cdot 2 \cdot 1024]$ | 输入分辨率的 3 通道 RGB | **训练（独立训 + 混合微调）** | VGGT 本身不出 RGB，为了跟 NVS baseline 可比而外接 |

**数据流**（以 one-sided、N=2 为例）：

1. 两张 context RGB 各自过冻结 VGGT encoder，得 context token 集合 $c$ 。**顺序无关**——它们只是 cross-attention 的 K/V 集合。
2. 从流形上采初始噪声：采高斯噪声再投影到 $\mathcal{M}$ ，得 $x\_0 \sim \mathrm{Unif}(\mathcal{M})$ 。
3. 20 步黎曼 Euler：每步用 $v\_\theta$ 算切向量，再用 $\mathrm{Exp}\_{x\_t}$ 走一步（公式见 2.3）。 $t=0$ 是噪声端、 $t=1$ 是干净端。
4. 得到的 $x\_1$ 分别送冻结几何头（出 depth/point map）与 RGB 头（出彩色图）。
5. 3D 扫描任务里再把 context 与目标视角的 point map 融成一个场景点云。

**关键设计选择及理由**：

- **四路分开投影、分开输出映回，不是实现细节而是流形结构的直接映射**。乘积流形 $\mathcal{M} = (\mathcal{S}^{C-2})^K$ 上的 Exp / Log / $\Pi$ 全部 **blockwise** 作用，四块彼此独立。所以网络在入口与出口都必须尊重这个分块——若用一个大 linear 把 8192 维混起来再输出，输出就不再天然落在四块各自的切空间里。
- **为什么把 latent 取在 DPT 头的输入处（而不是更浅或更深）**。论文给的理由是避免解码期昂贵的自/交叉注意力；但这个位置还有一个更硬的约束（我的解读）：这个位置正好是**四层多尺度特征刚拼好、LayerNorm 还没作用**的地方，既保留了 DPT 头需要的完整多尺度信息，又让「latent 在球面上」这个结论成立。往前一点没有 LayerNorm 约束、往后一点就丢多尺度层级。
- **速度场输出必须过 $\Pi\_{x\_t}$** 。网络的原始输出是 $\mathbb{R}^C$ 里的任意向量，但流形上的速度必须是切向量。切空间投影把两个非法成分减掉： $\langle \mathbf{1}, p \rangle \mathbf{1}/C$ 去掉均值分量（保证零均值）， $\langle x, p \rangle x$ 去掉径向分量（保证与 $x$ 正交、即不试图改变模长）。这一步是「架构上强制合法性」而非「靠损失函数惩罚」。
- **约 50M 参数，相对 VGGT 是极小的附加物**。这是本方法最实用的性质：它不是重训一个大生成模型，而是给一个已有的 1B 级几何模型挂一个 50M 的采样器。对比 Gen3R 需要 finetune 整个 video diffusion 模型，参数量与训练成本的量级差异很大（虽然本文没直接列这个对比表）。
- **三种条件走三条通路的分工是有讲究的**：时间 $t$ 是全局标量 → AdaLN（调制归一化的 scale/shift 最合适）；位姿 $\pi$ 是几何量且需要与 context 建立空间关系 → ProPE 注入 CA（相机作为相对位置编码）；context $c$ 是变长 token 集合 → CA 的 K/V（天然处理变长与顺序无关）。

<!--SECTION:principle-->

### 2.2 核心原理

这一节是全篇的重点。论文的核心洞察可以拆成一条四步推理链，每一步都是可验证的事实，不是假设。

**第一步：latent 是什么。** 论文把 latent space 定义为 **VGGT 最后 DPT 头的输入特征**，即 encoder 的输出。具体形式是

$$x = \bigoplus_{i \in \{4, 11, 17, 23\}} h_i$$

其中 $\bigoplus$ 是拼接， $h\_i$ 是 VGGT 第 $i$ 个 encoder attention 层的输出。每个 token 的维度是 $4C$ ， $C = 2048$ ，所以 $x \in \mathbb{R}^{8192}$ 。**注意这里挑的四层 $\{4,11,17,23\}$ 就是 DPT 头消费的多尺度层级**——latent 的构造完全由下游解码契约决定，不是自由设计。

**第二步：流形不是「假设」而是「显式」的。** 高维 latent 难用欧氏 diffusion/flow matching 建模，这在文献里通常归因于 **manifold hypothesis**：数据落在环境空间内的一个低维流形上，欧氏概率路径会穿过大片 off-manifold 区域。论文的关键转折是：*在 VGGT 这里，流形结构不是假设出来的，是可以推导出来的*。

推导只用一个观察：**在 $x$ 被 DPT 头处理之前，每个 $h\_i$ 各自要过一个独立的 LayerNorm**。LayerNorm 做两件事：

1. 减去 per-token 均值 → 这在几何上是**正交投影到零均值超平面** $H = \{z \in \mathbb{R}^C : \langle \mathbf{1}, z \rangle = 0\}$ ；
2. 把结果缩放到固定范数 $\sqrt{C}$ → 这把点**投到超球面上**。

两步合起来，post-LayerNorm 的特征精确地落在嵌入于 $H$ 中的超球面

$$\mathcal{S}^{C-2} = \{x \in \mathbb{R}^{C} : \|x\|_2 = \sqrt{C},\ \langle \mathbf{1}, x \rangle = 0\}$$

上。指数写 $C-2$ 而不是 $C-1$ ，是因为除了「模长固定」这一个约束之外还多了「分量和为零」这第二个线性约束，维度再降 1。

**第三步：整个 latent space 是乘积流形。** 四路特征各过一个独立 LayerNorm，各自落在自己的球面上，所以完整 latent space 是

$$\mathcal{M} = \left(\mathcal{S}^{C-2}\right)^{K}, \quad K = 4$$

即**四个半径为 $\sqrt{C}$ 的零均值超球面的乘积流形**。乘积度量 $d\_\mathcal{M}$ 定义为各分块测地距离组成的向量的 $p=1$ 范数；Exp / Log / $\Pi$ 全部 blockwise 作用，四块完全独立。训练时把每块 rescale 到单位半径，解码前撤销这个缩放。

**第四步：所以欧氏流匹配必然出问题。** 如果在 $\mathbb{R}^{4C}$ 上做标准 flow matching，噪声与数据之间的**直线**插值会**强迫概率路径穿过这些超球的低密度内部**（球面上的两点连直线，中点在球内部）。后果有两条：**mode collapse**，以及**解码歧义**——因为冻结 DPT 头只在球面上的输入上训过，球内部的点对它来说是分布外的，解出来的几何没有保证。

**这条推理链最漂亮的地方在于它反过来还给出了一个正向收益**：既然 post-LayerNorm 表示就是 $\mathcal{S}^{C-2}$ 上的点，那么**直接在 $\mathcal{S}^{C-2}$ 上操作相对 post-LayerNorm 表示是零信息损失的**。这意味着不仅没损失，还能完整吃到 LayerNorm 学到的 affine 参数以及所有作用在这些归一化特征上的下游权重。换句话说，「尊重流形」不是为了避免坏处而付出的代价，而是**免费继承预训练几何先验的正确姿势**。

**这条洞察的适用范围比本文大得多**（我的判断）。整个论证只用到「latent 定义在某个 LayerNorm 之前」这一个条件，而这在现代 ViT 里几乎总成立。论文自己也引了并行工作作为独立佐证：一项工作发现 **DINOv2 embedding 同样在超球面上、需要 RFM 才不 mode collapse**；**VGGT-World** 在同一个 VGGT latent 空间里做世界建模，**独立地发现速度预测式流匹配在该空间不稳定**（它的应对是换成 $z$ -prediction 而非换几何）。三份工作从不同角度撞上同一个现象，这比任何单篇的消融都更有说服力。

**为什么外观比几何更依赖流形正确性**（推断，见 Table 5）：欧氏变体的深度指标只温和退化（约 11–18%），但 LPIPS 恶化约 44%。我的解释是——几何那一侧有两道保险：context token 通过 cross-attention 强约束了可见区几何，且冻结 DPT 头是在真实 VGGT token 上大规模训过的、有一定纠偏能力；而外观那一侧是新训的 RGB 头，它见过的输入分布更窄，latent 一旦偏离球面，解码直接失效。这个非对称性论文只报告了现象，没给解释。

<!--SECTION:formula-->

### 2.3 关键公式解析

#### (1) 流与概率路径：生成过程的定义

流形 $\mathcal{M}$ 上的时变流是一族微分同胚 $\{\psi\_t : \mathcal{M} \to \mathcal{M}\}\_{t \in [0,1]}$ ，由对时变向量场 $u\_t$ 积分得到：

$$\frac{d}{dt}\,\psi_t(x) = u_t(\psi_t(x)), \qquad \psi_0(x) = x$$

逐符号： $\psi\_t(x)$ 是「初始在 $x$ 的粒子在时刻 $t$ 走到哪」； $u\_t$ 是速度场，属于切丛的截面 $\Gamma(T\mathcal{M})$ ——**这个类型标注很重要**，它说的是「在流形上每一点，速度必须是该点的切向量」，这正是 2.1 里网络输出要过 $\Pi\_{x\_t}$ 的原因。 $\psi\_0(x) = x$ 是初值条件。这个流诱导出一条概率路径 $p\_t$ ，它是 $p\_0$ 沿 $\psi\_t$ 的推前测度（push-forward），连接参考分布 $p\_0$ 与数据分布 $p\_1$ ，并满足连续性方程 $\partial\_t p\_t + \mathrm{div}\_g(p\_t u\_t) = 0$ 。

直观理解：生成就是「把噪声分布连续变形成数据分布」，而 $u\_t$ 就是驱动这个变形的风场。训练即学这个风场，推理即在风场里放一个粒子看它飘到哪。

#### (2) 条件向量场的闭式解：为什么训练目标是可算的

真实的 $u\_t$ 不可计算（它依赖整个数据分布）。RFM 的做法是回归一个**可计算的条件场** $u\_t(x \mid x\_1)$ ——即「已知终点是 $x\_1$ 的情况下该往哪走」。对测地距离 $d\_g$ 与线性 schedule $\kappa(t) = 1 - t$ ，最小范数条件场有闭式解：

$$u_t(x \mid x_1) = \frac{1}{1-t}\,\mathrm{Log}_x(x_1)$$

逐符号： $\mathrm{Log}\_x(x\_1)$ 是「从当前点 $x$ 指向终点 $x\_1$ 的切向量，长度等于测地距离」——即**方向 + 剩余距离**。 $\frac{1}{1-t}$ 是时间归一化：剩余时间是 $1-t$ ，要在剩余时间内走完剩余距离，速度就得是距离除以时间。

**这个式子的欧氏对照**：在欧氏空间里 $\mathrm{Log}\_x(x\_1) = x\_1 - x$ ，于是式子退化成 $\frac{x\_1 - x}{1-t}$ ——正是标准 flow matching 的直线速度。所以**黎曼版本的唯一改动就是把「减法」换成「Log 映射」**。这是本文技术路线在实现层面如此轻的原因。

#### (3) 条件 RCFM 损失：条件如何进来（以及如何不进来）

$$\mathcal{L}^{\mathrm{cond}}_{\mathrm{RCFM}} = \mathbb{E}_{t,\, p(x_0),\, p(x_1, c, \pi)} \left\lVert v_\theta(x_t, t, c, \pi) - u_t(x_t \mid x_1) \right\rVert^2_{g_{x_t}}$$

其中测地线插值点为

$$x_t = \mathrm{Exp}_{x_0}\!\left(t\,\mathrm{Log}_{x_0}(x_1)\right)$$

逐符号： $v\_\theta$ 是待训网络； $\lVert \cdot \rVert^2\_{g\_{x\_t}}$ 是在 $x\_t$ 处的黎曼度量 $g$ 下取范数（不是欧氏范数——虽然对球面而言诱导度量就是环境空间内积限制到切空间，实际计算上一致）。 $x\_t$ 的含义是「从 $x\_0$ 出发，朝 $x\_1$ 方向沿测地线走完 $t$ 比例的路程所在的点」——即**测地线上的线性插值**，欧氏对照是 $x\_t = (1-t)x\_0 + t x\_1$ 。

**论文特别强调的一点，值得单独拎出来**：目标场 $u\_t(x \mid x\_1)$ **只依赖端点** $x\_0$ 与 $x\_1$ 。条件 $(c, \pi)$ 只塑造「训练对 $(x\_1, c, \pi)$ 从哪个联合分布里采」，**既不改变从 $x\_0$ 到 $x\_1$ 的测地线，也不改变沿线的速度**。

这一点的工程含义很实在：从无条件 RFM 升级到条件 RFM，**监督信号的计算代码一行不用改**——你照样按 $\frac{1}{1-t}\mathrm{Log}\_{x\_t}(x\_1)$ 算目标，唯一的改动是网络多吃两个输入 $c$ 与 $\pi$ 。所有的「条件生效」都发生在网络内部（cross-attention 与 ProPE），而不是在损失函数里。这解释了为什么这套方法的接口能做到那么灵活：条件的形态（几个 context、什么顺序、有没有位姿）对训练目标是完全透明的。

（论文附录还给了 optimal-coupling 变体：把 $(x\_0, x\_1)$ 的采样从独立改成按测地距离平方的最优传输耦合 $\gamma^\star\_{c,\pi}$ ，目标场相应写成 $u\_t(x\_t \mid x\_0, x\_1) = \frac{1}{1-t}\mathrm{Log}\_{x\_t}(x\_1) = P\_{x\_0 \to x\_t}\mathrm{Log}\_{x\_0}(x\_1)$ ，其中 $P$ 是平行移动。正文实际用的是把初始测地速度平行移动到 $x\_t$ 这个等价形式。）

#### (4) 单个球面上的 Exp / Log 与切空间投影：所有运算的落地形式

在 $x \in \mathcal{S}^{C-2}$ 处的切空间是 $T\_x \mathcal{S}^{C-2} = \{v \in \mathbb{R}^C : \langle v, x \rangle = 0,\ \langle \mathbf{1}, v \rangle = 0\}$ ——**同时**与 $x$ 正交、且零均值。指数与对数映射为

$$\mathrm{Exp}_x(v) = \cos(\|v\|)\,x + \frac{\sin(\|v\|)}{\|v\|}\,v, \qquad \mathrm{Log}_x(y) = \frac{\theta}{\sin\theta}\bigl(y - \langle x, y\rangle x\bigr)$$

其中 $\theta = \arccos(\langle x, y \rangle)$ 。切空间投影为

$$\Pi_x(p) = p - \langle \mathbf{1}, p\rangle \mathbf{1}/C - \langle x, p\rangle x$$

逐符号解读：

- **Exp**：这就是「在球面上沿大圆走 $\lVert v \rVert$ 弧长」的公式。 $\cos(\lVert v \rVert) x$ 是沿原位置方向的分量、 $\frac{\sin(\lVert v \rVert)}{\lVert v \rVert} v$ 是沿切方向的分量（除以 $\lVert v \rVert$ 是把 $v$ 归一化），两者的系数是 $\cos$ 与 $\sin$ 保证结果模长不变——**这就是「严格留在球面上」的机制**。
- **Log**： $y - \langle x, y \rangle x$ 是把 $y$ 投到 $x$ 的切空间（减去径向分量），得到方向； $\frac{\theta}{\sin\theta}$ 是把这个投影向量的长度校正成真实的**弧长** $\theta$ （投影长度是 $\sin\theta$ ，乘 $\theta/\sin\theta$ 就得 $\theta$ ）。所以 Log 的输出长度 = 测地距离，与 (2) 里「方向 + 剩余距离」的解读对上。
- **$\Pi\_x$ 的两项各管一个约束**： $\langle \mathbf{1}, p \rangle \mathbf{1}/C$ 减掉均值分量（强制零均值）， $\langle x, p \rangle x$ 减掉径向分量（强制与 $x$ 正交）。两个约束对应 $\mathcal{S}^{C-2}$ 的两个定义式，缺一不可。

**乘积结构下的落地**：以上全部 blockwise 作用， $\mathrm{Exp}\_x = (\mathrm{Exp}\_{x\_1}, \dots, \mathrm{Exp}\_{x\_K})$ ，Log 与 $\Pi$ 同理，所以四块可以完全并行、互不耦合。训练前每块 rescale 到单位半径（让上面这公式里的 $\lVert v \rVert$ 直接就是弧度），解码前撤销。

#### (5) 推理：黎曼 Euler 求解器

$$x_{t + \Delta t} = \mathrm{Exp}_{x_t}\!\left(\Delta t \cdot \tilde{v}_\theta(x_t, t)\right)$$

其中 $\tilde{v}\_\theta \in T\_{x\_t}\mathcal{M}$ 是时刻 $t$ 处修正后的速度场。逐符号：与标准 Euler 法 $x + \Delta t \cdot v$ 的唯一差别是**外面套了一个 Exp**。标准 Euler 的加法会把点推离球面（切向量加上去必然出球），而 Exp 把这一步「贴回」测地线上，**保证整条积分路径严格留在流形上**。

推理起点是 $x\_0 \sim \mathrm{Unif}(\mathcal{M})$ ，实现方式是采高斯噪声再投影到 $\mathcal{M}$ ；论文约定 $t=0$ 对应噪声先验、 $t=1$ 对应数据分布。实测用 **20 步**。

**这五个式子合起来其实只表达了一件事**：把标准 flow matching 里的四个欧氏运算——减法、直线插值、加法步进、任意向量输出——分别换成 Log、测地线插值、Exp、切空间投影。改动量之小与效果之明显（Table 5）之间的落差，正是这篇论文的说服力所在。

<!--SECTION:training-->

### 2.4 训练与推理细节

**主模型（flow transformer）**

| 项 | 取值 |
|---|---|
| 步数 | 320k steps |
| 优化器 | Adam，**无 weight decay** |
| 学习率 | 前 10k steps 线性 warmup → peak $10^{-3}$ → cosine 衰减到 $10^{-6}$ |
| EMA | decay 0.9999，**推理用 EMA 权重** |
| 梯度裁剪 | max norm 1.0 |
| 精度 | bfloat16 混合精度 |
| batch | global batch 256 frame sequences / step |
| 算力 | **16× H100** |
| 参数量 | 约 50M（仅 flow transformer） |

- **训练时随机采 context 数量 1–4**，同时随机采 context 与 target 视角。这是「支持任意视角数」这个能力的直接来源——不是架构上天然支持然后碰巧能泛化，而是显式在训练里覆盖了这些配置。
- **数据采样**：frame sequence 从 RE10K 与 ScanNet++ **等概率**抽取。两个数据集互补：ScanNet++ 是密集室内、相机运动丰富；RE10K 是室外与大尺度室内、运动更平滑、以前向视角为主。
- **timestep schedule 是非均匀的**。不用 vanilla flow matching 的 $t \sim U(0,1)$ ，而是先采 $\tau \sim U(0,1)$ 再做 shift：

$$t = \frac{\tau}{\tau + s\,(1 - \tau)}$$

论文约定 $t=0$ 是噪声、 $t=1$ 是干净， $s > 1$ 把样本偏向**噪声端**。全部实验用 $s = 6.0$ 。直观理解：噪声端的速度场最难学（此时离目标最远、方向最不确定），所以把监督预算多分给那一段。

**RGB DPT 头（单独训练）**

- 输入是冻结 aggregator 的拼接多层特征，形状 $[B, S, P, 4 \cdot 2 \cdot 1024]$ ；输出与 latent 对应输入图同分辨率的 3 通道 RGB。设计沿用 VGGT 其他头用的 DPT decoder，但为消除观察到的模糊与轻微 checkerboard 伪影做了三处改动：**两级 2× 上采样**替代单次 4×（每级各配一个 3×3 卷积，理由是单个 3×3 核无法完全覆盖 4× 插值网格）；**输出卷积从 1×1 换成 3×3**（原生分辨率的最后一层是唯一直接塑造 sub-pixel 结构的模块，1×1 没有空间上下文）；**去掉输出级的 UV 位置编码**（在输出分辨率上加网格对齐的加性信号会印上类 checkerboard 的网格偏置；resize 前的那次编码保留）。
- 损失是像素 + 感知 + 结构三项加权： $\mathcal{L} = \lambda\_{\mathrm{pix}} \mathcal{L}\_1 + \lambda\_{\mathrm{lpips}} \mathrm{LPIPS} + \lambda\_{\mathrm{ssim}} (1 - \mathrm{MS\text{-}SSIM})$ ，权重 $\lambda\_{\mathrm{pix}} = 1.0$ 、 $\lambda\_{\mathrm{lpips}} = 0.3$ 、 $\lambda\_{\mathrm{ssim}} = 0.1$ 。
- 训练配置：AdamW，初始 lr $10^{-4}$ ，weight decay 0.05，梯度裁剪 1.0，batch 12/GPU，bf16，**5 epochs = 163,440 steps，20 GPU**（global batch 240），15,000-step 线性 warmup 后 cosine 衰减到 $10^{-6}$ ，头权重的 EMA decay 0.999 用于评测与可视化。

**一处诚实但重要的工程补丁：distribution-matching finetune**

RGB 头是在**干净的真值 VGGT token** 上训的，但推理时它要解的是**流模型自己生成的 token**——这是明确的 distribution mismatch。论文的处理是：在训好的流模型上采 token，与干净 token **等概率混合**，再额外 finetune RGB 头 **1k steps**（重建目标两种情况下都是对应的真值 RGB）。论文的说法是这段短微调让头适应两种 token 分布之间的残余统计差异，且不损害它在干净 token 上的重建质量。

**这个补丁值得单独记一笔**（我的判断）：它承认了「latent → RGB」这条路并不干净。几何侧不需要任何这类补丁——冻结 DPT 头直接吃生成 token 就能出正确几何，这本身是「生成 token 确实落在有效流形上」的一个侧面证据；而 RGB 侧需要补丁，说明新训的头对分布偏移的容忍度低得多。这与 Table 5 里「欧氏变体外观退化远大于几何退化」的现象是同一个根因的两个表现。1k steps 相对 163k 的主训练量是很小的补丁，但它的存在意味着**这套 RGB 通路不是即插即用的**，任何复现或迁移都要复制这一步。

**推理**

- 黎曼 Euler ODE 求解器，**20 步**。
- **约 0.88 s / sample（单卡 RTX A6000）**。一次生成**一个**目标视角。
- 步数选择的依据见 4.1 的消融：5–100 步区间内指标极稳，20 步是「生成区外观够锐利」与「可见区几何不被多余积分扰动」之间的折中。

**数据**

- 训练：RE10K + ScanNet++ 训练集，共 **59,103 个场景**，每场景等距抽 **150 帧**。
- 测试：RE10K test split 随机 50 个场景 + ScanNet++ 全部 50 个 eval 场景。
- OOD：**ETH3D 的 13 个训练场景**用于 3D 扫描生成，场景物理尺度约为 ScanNet++ 的 **7×**。

<!--SECTION:contrib-->

## 3. 关键贡献

按「论文自陈」与「我认为的实际贡献权重」分开列。

**论文自陈的三条**：

1. 从生成式视角处理 3D 重建与 NVS，流匹配模型**直接作用在冻结基础模型（VGGT）的 latent 空间上**，借此吃到大规模预训练学到的 3D 先验。
2. 通过一个 **context 与位姿条件化的黎曼流匹配模型**实现，该模型专门针对 VGGT 的 latent 流形——即四个零均值超球面的乘积流形。
3. 在 RE10K / ScanNet++ / ETH3D 上的评测显示几何推理能力提升、同时保持高质量 RGB 推断。

**我按重要性重排后的判断**：

- **最重要的是「把流形从假设变成推导」这个论证本身**，而不是任一实验数字。「latent 定义在 LayerNorm 之前 ⇒ latent 精确落在 $\mathcal{S}^{C-2}$ 上 ⇒ 乘积流形 ⇒ 欧氏直线路径必然穿低密度内部」这条链每一步都可验证，且只依赖一个几乎普适的前提（现代 ViT 都有 LayerNorm）。这是可以机械套用到其他基础模型上的方法论，价值超出本文任务。
- **第二重要的是 Table 5 这个消融**。它是把上面的论证从「听起来对」变成「实测有效」的唯一证据：换回欧氏后每个指标一致退化，外观退化尤重。没有这张表，前面的论证只是一段漂亮的数学观察。
- **第三是「不换表示」这个工程选择被证明是可行的**。此前同类工作（包括并行的 Gen3R、GLD）都要把几何基础模型的 token 再转换到另一个生成 latent 空间（video diffusion latent 等）。本文证明这一步转换可以完全省掉——冻结 DPT 头直接吃生成 token 就出正确几何，不需要任何适配。ETH3D 上 Chamfer 46.37 vs Gen3R 177.7 是这个选择的最强证据。
- **第四是接口层面的解放，但它是结构性后果而非独立贡献**：无位姿、任意数量、顺序无关、单视角可行、只要相对目标位姿。它之所以成立是因为 context 只是 cross-attention 的 K/V 集合、没有任何轨迹假设。这一点在与 baseline 的可比性讨论里权重很大（见 4.1）。
- **一条论文没有明确列为贡献但实际有用的东西**：RGB DPT 头的三处改动（两级 2× 上采样、3×3 输出卷积、去掉输出级 UV 位置编码）是针对具体伪影（模糊、checkerboard）的诊断式修法，理由写得很清楚。对任何要给 VGGT 加 RGB 输出的人这是可直接复用的经验，尽管它与本文的核心主张无关。

**我认为被高估的一条**：贡献 3 里「保持高质量 RGB 推断」这个措辞。ScanNet++ 上 RGB 确实好，但 RE10K 上明显落后（见 4.1 与 Table 3），论文自己也在实验章节承认 RGB 指标是「reported for completeness」。合理的表述应该是「几何显著更好，外观在几何主导的数据集上更好、在外观主导的数据集上更差」。

<!--SECTION:experiments-->

## 4. 实验与证据

### 评测设置

| 项 | 内容 |
|---|---|
| 数据集 | ScanNet++（有 GT 深度，同时评 RGB + 深度）、RE10K（**无 GT 深度，只评 RGB**）、ETH3D（**OOD**，仅 3D 扫描生成） |
| 任务 | ① 新视角生成（深度 + RGB）② 3D 扫描生成（融合点云）③ 欧氏 vs 黎曼消融 ④ 预测目标与 ODE 步数消融 |
| baseline | **Gen3R**（生成式，同样基于 VGGT，但把 token 映到 video diffusion latent 再 finetune diffusion）、**DepthSplat**（确定性前馈，MVS + 3DGS，公开 `depthsplat-gs-large-re10k-256x256-view2` 权重） |
| 指标（RGB） | PSNR / SSIM / LPIPS / FID |
| 指标（深度） | RMSE / AbsRel / δ<1.25 / FID |
| 指标（点云） | Accuracy / Completeness / Chamfer distance（cm）+ 尺度归一化 Rel% |
| 视角设定 | one-sided（N∈{1,2,3,4}，context 在一侧、目标为外推）、two-sided（N∈{2,4}，context 两侧包夹、目标为插值） |
| overlap 分档 | high = ScanNet++ 约 60% / RE10K 约 95%；low = ScanNet++ 约 35% / RE10K 约 88% |

### 三条必须先讲清的口径问题

**(1) 三个方法的相机信息需求严重不对称，这是读所有数字的前提。**

| | 本方法 | Gen3R | DepthSplat |
|---|---|---|---|
| context 是否需要位姿 | **不需要** | 需要 | 需要 |
| 额外相机信息 | 只要**目标的相对位姿** | 还要 context 与 target 之间**所有中间帧的相机矩阵** | — |
| context 数量约束 | 任意（**含 1 个**） | one-sided 或 two-sided | **至少 2 个** |
| 顺序敏感 | **permutation-invariant** | 是（视频轨迹） | 是 |

为了能比，作者采用 Gen3R 的 one-sided / two-sided 设定并变化 N。**本方法用的相机信息严格少于两个 baseline**——论文原话是「despite using strictly less camera information than the baselines (no input poses and no intermediate trajectory)」。所以本方法领先的地方，实际优势比数字本身更大；本方法落后的地方，也不能简单归因为方法弱。

具体到 Gen3R 的适配：作者用 49 帧 anchor-based 轨迹，anchor 是 context 与 target 相机，anchor 位姿严格保持在其索引处，中间帧由插值填充（旋转 SLERP、平移线性），生成后在 target 索引处读出新视角；CFG scale 5.0，正/负 prompt 分别为 `"a realistic scene"` / `"bad detailed"`，bf16，固定 seed 42。

**(2) FID 的算法与其他指标不同，混读会得出错误结论。**

每个目标视角被切成 **visible / generated / unknown** 三类像素（掩码只依赖 GT 几何，因此跨方法完全相同）：visible 是把目标像素按 GT 深度反投再投到至少一个 context 视角、深度一致（相对阈值 $\tau = 0.05$ ）；generated 是目标深度有效但没被任何 context 看到；unknown 是目标深度无效。

- **PSNR / SSIM / LPIPS / RMSE / AbsRel / δ 只在 visible 区算**——它们衡量的是**重建**质量。
- **FID 只在 generated 区算**，方式是把预测的未观测区域 inpaint 回 GT 目标帧（`fake = gt·(1-m_gen) + pred·m_gen`，`real = gt`）——它衡量的是**幻觉**质量。

**所以「PSNR 输、FID 赢」不是矛盾，是在测两件不同的事。** 这一点在解读 Table 2 时是决定性的。

另外为跨方法可比，三个方法预测的 FOV 与分辨率不同，作者构造了**每数据集固定的公共网格**：取三个方法预测矩形的逐元素交集，并按最粗的原生采样密度采样（保证**没有任何方法被上采样**），ScanNet++ 与 ETH3D 得 215×256、RE10K 得 256×256；RGB 用 Lanczos 重采样、深度用最近邻（避免在深度断裂处混出虚假表面）。

**(3) 3D 扫描评测的融合与对齐口径。** 把 context 与被其夹住的**两个** target 的 point map 聚合成一个场景点云，用 Umeyama 相似变换对齐 GT（两遍拟合，中间做统计离群过滤：丢掉到 25 近邻平均距离超过 $\mu + 1.25\sigma$ 的点），再双方 5mm voxel 降采样 + FPS 到 **20k 点**后算指标。深度指标则用**第一个 context 帧**上的最小二乘 scale-and-shift 拟合，把仿射应用到目标帧。

**这个协议的一个重要性质**：因为 context 帧的 point map 与生成的 target 帧 point map 是**一起融合、一起对齐**的，所以它同时探测了「生成质量」与「生成帧与 context 帧之间的一致性」。Table 4 的数字不能只读成重建精度。

### 主要实验结果一览

| 实验 | 结论 |
|---|---|
| Table 1 ScanNet++ 深度 | 本方法**在所有配置上超过两个 baseline**，one-sided 增益最大；low overlap 下优于 baseline 在 high overlap 下的表现 |
| Table 2 ScanNet++ RGB | 趋势同深度，overlap 越低优势越明显；但 **DepthSplat 在 two-sided N=4 的 PSNR/SSIM/LPIPS 反超**，而**本方法 FID 全面领先** |
| Table 3 RE10K RGB | **本方法明显吃亏**：one-sided PSNR 略胜 Gen3R 但 LPIPS/FID 更差；two-sided 下 DepthSplat 与 Gen3R 均大幅领先 |
| Table 4 3D 扫描生成 | ScanNet++ Chamfer 降 40%+、**ETH3D 降 70%+**；Gen3R 在 ETH3D 上几乎崩掉 |
| Table 5 欧氏 vs 黎曼 | 换回欧氏后**每个指标都退化**，外观最重（LPIPS 约 +44%、RGB FID 约 +29%），深度约 11–18% |
| Table D.1 x-pred vs v-pred | 欧氏下 v-pred 明显更好；**黎曼下顺序反转**、x-pred 更好，且两者差距远小于欧氏情形 |
| Table D.2 ODE 步数 | 5–100 步全范围极稳；深度偏好**更少**步、RGB 偏好**更多**步，方向相反 |

### 定性证据

![Figure 3：ScanNet++ 与 ETH3D 上的 3D 扫描生成定性对比。给定 context RGB（左），依次展示 GT、VGGT（上界）、本方法、Gen3R 的融合点云。本方法在几何与跨帧一致性上都更接近 GT，Gen3R 有明显形变与帧错位（图源：arXiv 2607.19120, Latent Riemannian Flow Matching for Geometry-Grounded 3D Foundation Models）](../../assets/3d-reconstruction/2026-latent-riemannian-fm/scan-generation.png)

**这张图有一个容易被跳过但很关键的信息：VGGT 被显式标为 upper bound。** 这坦白了本方法的能力天花板——它的任务不是超越 VGGT，而是在 VGGT 覆盖不到的区域补上合理内容，同时不破坏 VGGT 已经做对的部分。任何期待「生成能提升已观测区几何精度」的读法都是误读（这一点与 Table D.2 里「多积分反而扰动可见区深度」的现象一致）。

<!--SECTION:performance-->

### 4.1 效果与性能解析

![Figure 2：ScanNet++ 与 RE10K 上的新视角生成定性对比。每组依次为 context 视角、GT、本方法、Gen3R、DepthSplat 的 RGB 与深度预测；左侧为 one-sided 单 context，右侧为 two-sided 双 context。DepthSplat 缺生成能力，目标超出其重建支撑处留下空洞与伪影；Gen3R 常渲染出略偏的视点、深度也不准（图源：arXiv 2607.19120, Latent Riemannian Flow Matching for Geometry-Grounded 3D Foundation Models）](../../assets/3d-reconstruction/2026-latent-riemannian-fm/nvs-qualitative.png)

#### 几何侧：最强的一组证据

论文自己点出的最有力结论是**跨 overlap 的鲁棒性**，而不是任何单点的最优值：

- **本方法在 low overlap 下的深度预测，好于 Gen3R / DepthSplat 在 high overlap 下的深度预测**。举个具体对照：本方法 one-sided N=1 在 low overlap 是 RMSE 0.283 / δ 0.841，而 Gen3R 在 **high** overlap 是 0.341 / 0.744、DepthSplat（N=2）在 high overlap 是 0.488 / 0.582。也就是说本方法在更难的设定下仍然领先。
- **从 high→low 的 δ 相对退化，本方法最坏只掉 7.3%**（one-sided N=4），而 DepthSplat 掉 14.9%（two-sided N=4）、Gen3R 掉 18.1%（two-sided N=2）。

**这两条为什么重要**：overlap 降低意味着目标视角里需要「凭空生成」的比例上升（附录里给了确切的覆盖率：ScanNet++ one-sided 的 union coverage 从 0.82 掉到 0.47、two-sided 从 0.92 掉到 0.79）。一个方法在 overlap 下降时退化得慢，说明它的几何不是靠视角重叠里的对应关系「拼」出来的，而是真的有先验。论文的解释是：**直接在几何基础模型的 latent 里操作、不做压缩，让大幅相机移动下几何仍然准**。我认同这个归因，因为对照组正好隔离了这个变量——Gen3R 用的是同一个 VGGT backbone，差别只在它把 token 转到了 video diffusion latent。

还有一个次级但有意思的读数：**本方法与 Gen3R 都稳定超过 DepthSplat，哪怕 DepthSplat 有 4 个 context 而它们只有 1–2 个**。论文把这读作「用 VGGT 当强几何先验是有益的」。我的补充解读：DepthSplat 是 MVS + 3DGS，它的深度来自 cost volume 三角化，在 one-sided（外推）下三角化本身就 ill-posed，所以 context 数量帮不上忙——它需要的不是更多视角而是**包夹**的视角，这也解释了它为什么在 two-sided 下突然变强。

#### 一致性与 OOD：ETH3D 是全文最有说服力的一组数

| 方法 | ScanNet++ Acc↓ | Comp↓ | CH↓ | Rel% | ETH3D Acc↓ | Comp↓ | CH↓ | Rel% |
|---|---|---|---|---|---|---|---|---|
| Gen3R | 17.31 | 22.74 | 20.03 | 2.756 | 171.5 | 183.8 | 177.7 | 8.560 |
| **本方法** | **11.33** | **11.07** | **11.20** | **1.471** | **56.67** | **36.06** | **46.37** | **1.233** |

（单位 cm）

- ScanNet++ Chamfer 降 40%+，**ETH3D 降 70%+**。更关键的是尺度归一化的 Rel%：本方法从 1.471 到 1.233 **几乎不变**（甚至更低），而 Gen3R 从 2.756 涨到 8.560。ETH3D 场景物理尺度约为 ScanNet++ 的 7×，绝对误差涨是正常的，但 **Rel% 涨 3 倍意味着 Gen3R 在这个 OOD 设定下真的崩了**（Chamfer 177.7cm 已经没有实用意义）。
- **注意本方法在 ETH3D 上 Comp（36.06）明显好于 Acc（56.67）**，这个非对称在 ScanNet++ 上不存在（11.07 vs 11.33 基本相等）。**推断：生成能力确实补上了覆盖（所以 Completeness 好），但外推区域的点位置精度下降（所以 Accuracy 差）**。附录给的 ETH3D overlap 统计支持这个解读——即使取两个 context 的并集，目标像素覆盖率中位数也只有 0.61，最差单 context 只有 0.29，所以 ETH3D 上「需要生成的比例」远高于 ScanNet++，生成区的精度损失被放大。论文没有讨论这个非对称。
- **别忘了这个协议同时在测一致性**：context 与两个 target 的 point map 是一起融合、一起用一个 Umeyama 变换对齐的。所以这些数字里包含「生成帧与 context 帧对不对得上」。Figure 3 的定性图里 Gen3R 表现出明显的形变与**帧错位**，这与 Table 4 的量化差距是同一回事。

#### RGB 侧：必须诚实分开讲两个数据集

**ScanNet++（Table 2）上趋势与深度一致，且 overlap 越低优势越明显**。但有两个需要解释的现象：

1. **DepthSplat 在 two-sided N=4 高 overlap 下 PSNR 反超**（20.31 vs 本方法 18.50；SSIM 0.730 vs 0.675、LPIPS 0.143 vs 0.180）。论文的解释是密集包夹 + 高 overlap 让重建问题变得 well-posed——我认同，这本质上是「当问题不再 ill-posed 时，确定性重建方法就该赢」。
2. **但同一格里本方法的 FID 全面领先**（two-sided N=4 high overlap：本方法 15.23 vs DepthSplat 20.45；low overlap 33.66 vs 44.62）。**这不是矛盾**：PSNR/SSIM/LPIPS 只在 **visible 区**算（衡量重建、且 PSNR 天然奖励模糊——输出平均值总是安全的），FID 只在 **generated 区**算（衡量幻觉的真实感）。所以这一格的正确读法是「DepthSplat 把它能看见的部分重建得更准，本方法把看不见的部分编得更真」——正是确定性方法与生成方法的分工差异。

**RE10K（Table 3）上本方法明显吃亏，这点必须写出来**：

- one-sided：本方法 PSNR 略胜 Gen3R（15.37 vs 14.66），但 **LPIPS 与 FID 更差**（0.397/75.74 vs 0.367/40.94）。
- two-sided N=2：DepthSplat 24.61/0.833/0.092/28.99、Gen3R 21.27/0.718/0.113/25.84，本方法 17.53/0.579/0.290/74.50——**三项指标都被大幅拉开，包括 FID**。
- two-sided N=4：DepthSplat 24.20/0.845/0.094/33.40 vs 本方法 17.89/0.592/0.275/72.97。
- 唯一稳定占优的地方是 one-sided 下对 DepthSplat（后者 PSNR 只有 10–11 dB，因为它被限制在预测 Gaussian 的可见支撑内插值，三角化 ill-posed 时急剧退化）。

**为什么在 RE10K 上会这样（推断）**：RE10K 是前向为主、运动平滑、overlap 极高的场景（high 约 95%、low 约 88%，且附录显示即使 low 档 union coverage 也 ≥0.87）。这正是**几何先验帮不上忙、外观细节主导**的 regime——几乎没有需要生成的区域，比的就是把看得见的东西画得多细。而本方法把容量押在几何上，且 RGB 是靠外接 DPT 头解出来的二等公民（还需要 1k step 混合微调打补丁）。论文自己的说法是 VGGT token representation 是为几何推理优化的，RGB 解码器必须 **repurpose** 这些特征去做外观预测，而竞争 baseline 是为此直接设计的（显式 3D 表示或 video 生成先验）。

**论文的自我定位要引用，但也要点明它的代价**：实验章节开头就写「The geometric structure of generated views is our method's primary focus; RGB metrics are reported for completeness and direct comparison.」这个定位是诚实的，但它同时意味着——**在以 RGB 质量为主要指标的 benchmark 上，这套方法目前不占优，而这类 benchmark 恰恰是 NVS 领域的主流**。

论文还报告了一条值得记的定性观察：**看起来令人信服的 RGB 预测并不保证几何正确**——有若干案例外观合理但底下的深度是错的，纹理有效地掩盖了缺失结构。这条观察反过来支持了本文「以几何为主指标」的选择。

#### 消融：哪些因素真正关键

**(a) 黎曼 vs 欧氏（Table 5，ScanNet++ two-sided N=2 high overlap）——这是本文的核心消融**

| 变体 | PSNR↑ | SSIM↑ | LPIPS↓ | RGB FID↓ | RMSE↓ | ARel↓ | δ↑ | Depth FID↓ |
|---|---|---|---|---|---|---|---|---|
| Euclidean flow | 16.20 | 0.585 | 0.235 | 61.24 | 0.225 | 0.100 | 0.902 | 33.48 |
| **Ours（Riemannian）** | **18.12** | **0.661** | **0.163** | **47.50** | **0.202** | **0.085** | **0.913** | **31.15** |

- **每一个指标都退化，没有例外。** 外观受损最重：LPIPS 恶化约 44%、RGB FID 约 29%；深度退化更温和但一致（约 11–18%）。论文的结论是「explicitly modeling the manifold structure of the latent space is beneficial rather than incidental」。
- **为什么外观比几何受损更重（推断）**：几何侧有两道保险——context token 经 cross-attention 强约束可见区几何，且冻结 DPT 头是在真实 VGGT token 上大规模训练过的、有一定纠偏容差；外观侧则是新训的 RGB 头，见过的输入分布更窄，latent 一旦偏离球面就直接解码失效。这与 2.4 里「RGB 头必须做 distribution-matching 微调、几何头不需要」是同一个根因的两个表现。
- **一个诚实的读法提醒**：论文正文用了「catastrophic mode collapse」这个措辞，但 Table 5 的欧氏 baseline 并没有崩——它只是一致地差 11–44%。要引用「欧氏在此空间会崩」时应当谨慎，本文实验支持的是「会显著变差」。

**(b) 预测目标 x-pred vs v-pred（Table D.1，同一协议）——一个反转现象**

- **欧氏下 v-pred 明显更好**：RMSE 0.225 vs 0.270、ARel 0.100 vs 0.133、δ 0.902 vs 0.855。
- **黎曼下顺序反转**，x-pred 在深度与外观上几乎全面更好（只有 FID 微弱偏向 v-pred）。
- **但绝对差距小得多**：黎曼下 RMSE 差 0.003，欧氏下差 0.045。论文的解释我认为很到点——**一旦流被约束在数据流形上，预测目标的选择就基本无关紧要了：主导因素是几何而非参数化**。第二个理由是端点预测直接定义在流形上，x-pred 的目标保证是合法流形元素，可能比回归切空间速度条件更好。最终模型采用 x-pred。
- **这个消融的价值超过它的数字**：它说明「换 x-pred」这类技巧在欧氏设定下之所以有效，很可能只是在**补偿几何建模的缺失**。VGGT-World 在同一空间遇到 v-prediction 不稳定、选择换 $z$ -prediction 来解决，本文这张表相当于给出了另一种诊断——问题的根在几何，参数化只是症状。

**(c) ODE 步数（Table D.2，high overlap two-sided ScanNet++）**

| Steps | PSNR↑ | LPIPS↓ | RGB FID↓ | RMSE↓ | δ1↑ | Depth FID↓ |
|---|---|---|---|---|---|---|
| 5 | 18.452 | 0.157 | 47.983 | 0.192 | 0.922 | 30.588 |
| 20（采用） | 18.119 | 0.163 | 47.499 | 0.202 | 0.913 | 31.194 |
| 50 | 18.046 | 0.164 | 47.802 | 0.209 | 0.907 | 31.352 |
| 100 | 17.971 | 0.165 | 47.310 | 0.206 | 0.912 | 30.973 |

- **首要观察是稳健性**：5→100 步全范围内 RMSE 变动 <0.02、PSNR <0.5 dB、δ1 <0.02。黎曼采样器不需要很多积分步就收敛。
- **但两个模态的最优方向相反**。深度的**可见区**指标偏好**更少**步（RMSE 0.192→0.209、δ1 0.922→0.907，5→50 步），论文的解释是可见区深度已被 context 约束好，多积分只会轻微扰动它而非改进它；RGB 的可见区指标同样偏平，但定性上**少步样本明显更平滑、缺细节，多步才恢复精细外观**；生成区 FID（不做像素对齐）基本不变。作者取 20 步作折中。
- **这个现象值得单独点评**（我的判断）：**同一个采样过程对两个模态的最优步数相反，意味着单一 latent 同时承载几何与外观时存在内在张力**。几何希望「少动」（因为它已经被观测钉住了），外观希望「多动」（因为细节要靠生成）。这不是可以靠调参消除的矛盾，而是「用一个共享 latent 表达两种性质不同的信息」的结构性后果。它也解释了为什么不存在一个全局最优的推理配置——部署时必须按下游用途选边。

#### 效率、显存、参数量

| 项 | 数值 | 备注 |
|---|---|---|
| 可训练参数 | **约 50M**（flow transformer） | 相对 VGGT 本体是很小的附加物；RGB 头另计 |
| 推理时延 | **约 0.88 s / sample**（20 步，单卡 **RTX A6000**） | 一次生成**一个**目标视角 |
| 训练算力（主模型） | **16× H100**，320k steps，global batch 256 | bf16 混合精度 |
| 训练算力（RGB 头） | **20 GPU**，163,440 steps（5 epochs），global batch 240 | 另加 1k steps 混合微调 |
| 显存 | **论文未报告** | 未核到峰值显存占用；只能从 batch 256 / 16 卡推出每卡 16 sequence，具体占用未知 |

**效率上的实际含义**：0.88 s/sample 且一次一个视角，意味着生成一段 N 帧轨迹的耗时是线性叠加（N × 0.88 s），做不到实时。对照 DepthSplat 这类前馈方法一次前向出整个 3DGS 表示、之后渲染任意视角几乎免费——**两者的成本结构完全不同**，在需要密集渲染的应用里本方法不占优。但反过来，50M 可训练参数 + 无需重训 backbone 的训练成本结构，比 finetune 整个 video diffusion（Gen3R 的路线）要轻得多（论文没给这个对比的具体数字，此处为结构性判断）。

<!--SECTION:limits-->

## 5. 局限与风险

### 论文自陈

- **一次只生成一个目标视角。** 论文明确把这列为当前框架的局限。它的辩护是：3D 扫描实验显示联合解码的帧**已经**互相一致，但**扩展到 joint multi-view generation 能进一步提升全局一致性**。
- **两条被列为 future work 的方向**（不是局限，但暴露了当前未兑现的能力）：① 采样这个流可以得到**场景分布**，因此是未观测区域**不确定性估计**的天然路径——但本文没有做这件事，只是指出可能性；② 学到的轨迹结构可用于**多视角对齐与场景编辑**。这两条都是「latent 上做生成」相对纯前馈模型的独有优势，论文有意识地把它们标记出来但没有实现。

### 我的推断

- **推断：RE10K 上 RGB 全面落后，意味着在外观主导、高 overlap 的场景不该选这套方法。** 见 Table 3——two-sided 下 DepthSplat 与 Gen3R 在 PSNR/SSIM/LPIPS/FID 四项上全面领先，差距不小（PSNR 差 6–7 dB）。论文用「RGB 指标 reported for completeness」来定位，这个定位诚实，但作为方法选型依据必须点明：**如果你的应用以渲染质量为主指标、且视角变化温和，本方法目前不是好选择**。
- **推断：RGB 通路本身不干净。** 它靠一个外接的 DPT 头 + 1k step 混合微调打补丁才能解自家生成的 token。几何头不需要任何补丁，RGB 头需要——这说明「VGGT latent → RGB」这条映射并不是自然存在的，是硬拟合出来的。任何想复用这条通路的人都要复制这个微调步骤，而它依赖已训好的流模型（有先后依赖，不能并行）。
- **推断：冻结 VGGT 意味着上限被 VGGT 锁死。** Figure 3 里 VGGT 被显式标为 **upper bound**，这是论文自己承认的。收益是几何先验免费继承、代价是本方法在已观测区永远做不到比 VGGT 更好（Table D.2 里「多积分反而扰动可见区深度」也是同一件事的表现）。若 VGGT 在某类场景上本身就弱（论文测的都是室内/房产场景），本方法会一起弱。
- **推断：训练成本在未开源的情况下几乎不可复现。** 主模型 16× H100 / 320k steps，RGB 头另外 20 GPU / 163k steps。这是两个独立的、量级不小的训练任务，而项目页的 code 入口标 coming soon、没有权重发布。即便只想验证核心主张（黎曼 vs 欧氏），也要把整个主模型训两遍。
- **推断：0.88 s/sample 且一次一个视角 → 不适合实时或密集渲染。** 生成一段轨迹要线性叠加。与 DepthSplat 那种「一次前向出 3DGS、之后渲染近乎免费」的成本结构相比，两者适用场景完全不同。
- **推断：深度与 RGB 的最优 ODE 步数相反（Table D.2），意味着不存在全局最优推理配置。** 深度偏好少步、RGB 偏好多步，作者取 20 步折中。部署时如果只要几何（比如机器人避障），应该考虑用更少步（5 步既更快又几何更准）；如果要看图，则需要更多步。这个 trade-off 没法靠调参消除，它是「单一 latent 同时承载几何与外观」的结构性后果。
- **推断：数据覆盖窄，泛化范围未验证。** 训练只用 RE10K + ScanNet++，都是室内/房产类静态场景。OOD 测试只有 ETH3D（也是静态场景，只是尺度更大）。**完全没有动态场景、室外驾驶场景、物体级场景的证据**。「7× 更大的场景」这个 OOD 维度只覆盖了尺度这一个变量。
- **推断：「catastrophic mode collapse」的措辞强于自己的证据。** 正文这么写，但 Table 5 的欧氏 baseline 只是一致退化 11–44%、没有崩掉。这条主张部分依赖引用的并行工作。引用本文这个结论时应降级为「显著退化」。
- **未核实：显存占用。** 论文没有报告训练或推理的峰值显存。从 global batch 256 / 16 卡可以推出每卡 16 个 frame sequence，但单卡占用未知，无法判断能否在更小的卡上复现。
- **未核实：与 Gen3R 的训练成本对比。** 我在正文里判断本方法的训练成本结构更轻（50M 可训练参数 vs finetune 整个 video diffusion），但**论文没有给 Gen3R 的训练成本数字**，这是结构性推断而非核到的数据。

<!--SECTION:lineage-->

## 方法谱系

**直接依赖（本方法的地基）**

- [VGGT](2025-vggt.md) — 不只是「builds on」，是**结构性依赖**。本方法的 latent 空间就是 VGGT encoder 的输出，几何解码头是 VGGT 原生的 DPT 头（冻结），性能上界也是 VGGT。更关键的是：**本文的核心洞察是对 VGGT 具体架构的分析结果**——「latent 由层 {4,11,17,23} 拼接、每路进 DPT 头前各过一个 LayerNorm」这个事实直接决定了流形是四个超球面的乘积。换一个 backbone， $K$ 与 $C$ 都会变，论证要重做（但方法论可迁移）。
- **黎曼流匹配（RFM）** — 论文明确基于 Chen & Lipman 的 "Flow matching on general geometries"（ICLR 2024）。本仓库暂无该篇条目，标准的欧氏 flow matching 出处是 Lipman et al. ICLR 2023。RFM 此前的应用集中在分子/蛋白/位姿/材料等低维流形（SO(3)、SE(3)、单纯形），本文是把它用到**高维超球面乘积 + 3D 场景生成**。

**间接谱系（本方法要超越或替代的路线）**

- [NeRF](2020-nerf.md) / [3D Gaussian Splatting](2023-3dgs.md) — 论文 related work 的起点：质量高但需大量带位姿图像、逐场景优化、对远离观测的视角泛化差。本方法要替换的正是「commit 到一种显式下游表示」这件事（Gaussian / mesh / video-VAE latent）。
- [DUSt3R](2023-dust3r.md) → [VGGT](2025-vggt.md) 这条线 — 论文把它概括为「treating 3D reconstruction as a direct inference problem rather than an iterative geometric optimization」，即免位姿前馈重建。本方法承认这条线的几何能力，攻击的是它的**确定性**（无法生成观测支撑之外的几何）。
- [前馈 3D 重建综述](2025-feedforward-3d-survey.md) — 本方法所处的大类背景（冻结/前馈几何基础模型），可用于定位它在整个前馈线里的位置：它不是新的重建器，而是给已有重建器加生成头。

**并行工作（同期、同一空间、不同选择）**

- [VGGT-World](2026-vggt-world.md) — **最有价值的独立佐证**。它同样在冻结 VGGT token 上做预测（世界模型方向，预测未来 latent），并**独立地发现速度预测式流匹配在该空间不稳定**。两篇的诊断不同：VGGT-World 归因于「高维 latent 里有效状态占低维流形、各向同性噪声把状态推到流形外」，应对是把 $v$ -prediction 换成 $z$ -prediction；本文归因于「流形是显式的超球面乘积」，应对是换成黎曼几何。**两篇撞上同一个现象、给出两种正交的修法**，这比任何单篇的消融都更能说明问题真实存在。本文的 Table D.1 其实同时覆盖了这两条修法：欧氏下 v→x-pred 有效（对应 VGGT-World 的思路），但黎曼下这个选择变得无关紧要——暗示参数化只是症状、几何是根因。
- **Gen3R**（arXiv 2601.04090, Huang et al. 2026）— 本文最直接的对手与最近的并行工作。同样利用 VGGT token，但**把 token 当欧氏向量**，需要训一个 adapter 把 VGGT latent 映到预训练 video diffusion 的 latent 空间，再 finetune diffusion 联合生成外观与几何 latent。本仓库暂无条目，故不建链接。
- **Geometry Latent Diffusion（GLD）**（arXiv 2603.22275, Jang et al. 2026）— 把 [Depth Anything 3](2025-depth-anything-3.md) 与 VGGT 的特征 repurpose 成多视角 diffusion 的 latent 空间。同样**当欧氏处理**。本仓库暂无 GLD 条目。
- **Representation Autoencoders 线 / DINOv2 超球面发现**（arXiv 2602.10099, Kumar & Patel 2026）— 发现 **DINOv2 embedding 也落在超球面上、需要 RFM 才不 mode collapse**。这条与本文合起来给出一条更普遍的洞察：**预训练编码器的 latent 常有球面结构，把它当欧氏空间做生成会掉性能**。这不是 VGGT 的特殊性，而是 LayerNorm 的普遍后果。

**谱系上的位置判断**：本方法不在「更强的重建器」这条主线上，它开的是一条侧支——**给冻结的几何基础模型挂生成头，且不改变其表示**。这条侧支在本仓库里目前只有它和 [VGGT-World](2026-vggt-world.md) 两个节点（后者是时间维度的预测、前者是视角维度的生成），加上未收录的 Gen3R 与 GLD。这四篇的共同前提是「几何基础模型的 latent 值得直接建模」，分歧在于「要不要换空间」与「要不要尊重几何」。本文是这条侧支里唯一给出**流形层面正确解**的。

<!--SECTION:compare-->

## 6. 与相似方法对比

### 6.1 三方对照：本方法 / Gen3R / DepthSplat

| 维度 | 本方法 | Gen3R（arXiv 2601.04090） | DepthSplat |
|---|---|---|---|
| 是否需要 context 位姿 | **不需要** | 需要，且要中间所有帧的相机矩阵 | 需要 |
| 目标视角相机信息 | 只要**相对**位姿 | 需要完整轨迹（anchor + 插值中间帧） | 需要位姿 |
| context 数量约束 | **任意，含 1 个** | one-sided / two-sided（受 video 轨迹结构约束） | **至少 2 个** |
| 顺序敏感性 | **permutation-invariant** | 敏感（视频有时序） | 敏感 |
| latent 空间处理方式 | **不换空间**，直接在 VGGT latent 上做**黎曼**流匹配，尊重超球面乘积结构 | 训 adapter 把 VGGT token 映到 **video diffusion latent**，再 finetune diffusion；**把 token 当欧氏向量** | 不涉及 latent 生成；MVS cost volume → **显式 3D Gaussian** |
| 生成能力 | 有（流形上的条件生成） | 有（video diffusion 先验） | **无**（确定性前馈） |
| 输出模态 | 冻结头出 depth / point map；外接训练头出 RGB | 联合生成外观与几何 latent | 3DGS 表示 → 渲染 RGB + z-buffer 深度 |
| 几何 vs 外观强项 | **几何强**（low overlap 与 OOD 尤其）；外观在几何主导数据集上好、在外观主导数据集上弱 | 两者均衡，但大幅相机运动下几何退化明显、OOD 崩溃 | **外观强**（在 well-posed 的 two-sided 高 overlap 下）；三角化 ill-posed 时急剧退化 |
| 典型失败模式 | RE10K 类高 overlap 场景 RGB 细节不足 | 渲染视点常略偏、深度不准、ETH3D 上几乎崩掉 | 目标超出重建支撑处留下**空洞与伪影** |
| 可训练规模 | **约 50M**（+ 一个 RGB 头） | finetune 整个 video diffusion（具体量论文未给） | 大 ViT + cost volume（用公开权重） |

**这张表最该记住的一行是「latent 空间处理方式」**。三个方法的所有其他差异基本都是这一行的下游后果：

- Gen3R 需要中间帧相机矩阵，不是因为设计者想要，而是因为它的生成容器是**视频**——视频天然要求轨迹连续。
- DepthSplat 需要至少 2 个位姿 context，是因为它的几何来自**三角化**——单视角无法三角化。
- 本方法能做到无位姿、任意数量、顺序无关，是因为 context 只是 **cross-attention 的 K/V 集合**，没有任何结构假设。

### 6.2 与 Gen3R 的核心差异（这是本文的立论对手）

两篇都用冻结 VGGT 的 token，所以差异被隔离得很干净：

- **Gen3R 多做了一次空间转换**：VGGT token → adapter → video diffusion latent → finetune diffusion。本方法**零转换**，生成的就是冻结 DPT 头要吃的那个 token。
- **Gen3R 把 VGGT token 当欧氏向量**，忽略其流形结构。论文的原话是它「overlooking their manifold structure, and therefore requires transforming VGGT's latent space to the latent space of a video generative model」——注意这个因果关系的表述：正因为不尊重流形，才**不得不**转到另一个空间去（在那个空间里欧氏假设是成立的，因为 video VAE latent 本来就是为欧氏 diffusion 训的）。
- **实测差距集中在几何与 OOD**：ScanNet++ Chamfer 20.03 → 11.20（降 40%+），ETH3D 177.7 → 46.37（降 70%+），ETH3D 的尺度归一化 Rel% 8.560 → 1.233。定性上 Gen3R 有明显形变与**帧错位**。
- **但 Gen3R 在 RE10K 的 two-sided 上 RGB 明显更好**（21.27/0.718/0.113/25.84 vs 本方法 17.53/0.579/0.290/74.50）。这与「它底层是 video diffusion、外观先验更强」完全一致。

**一句话总结这个对比**：Gen3R 换空间换来了外观，本方法不换空间保住了几何。哪个更好取决于下游要什么——但**只有本方法的选择能在 OOD 大场景下站住**。

### 6.3 与 VGGT-World 的关系：不是竞争，是互相佐证

[VGGT-World](2026-vggt-world.md) 与本文任务完全不同（前者预测**时间**上的未来 latent，后者生成**视角**上的新 latent），但它们在同一个 latent 空间里遇到了同一个障碍：**速度预测式流匹配在 VGGT latent 空间不稳定**。

- VGGT-World 的诊断：1024 维 latent 里有效状态占低维流形，各向同性高斯噪声主要把状态推到流形外，速度场估计因此病态。修法：换 $z$ -prediction（直接回归干净目标 latent）。
- 本文的诊断：流形是**显式**的四超球面乘积，欧氏直线路径必然穿低密度内部。修法：换黎曼几何。
- **本文的 Table D.1 恰好把两条修法放在一张表里**：欧氏设定下 v→x-pred（≈ VGGT-World 的思路）确实有效（RMSE 0.270→0.225）；但**在黎曼设定下这个选择变得几乎无关紧要**（差 0.003）。这个对照给出一个判断：**换预测目标是在补偿几何建模的缺失，把几何建对之后就不需要它了**。

值得注意的是两篇的 latent 层选择不同：VGGT-World 取**第 4 层**（「最早的可解码表示」），本文取**层 {4,11,17,23} 的拼接**（DPT 头的完整输入）。这个差异直接导致本文面对的是 $K=4$ 的乘积流形而不是单个球面，也是本文必须处理乘积结构的原因。

### 6.4 一条更普遍的洞察

把本文与其引用的两篇并行工作放在一起，浮现出一个超出 3D 领域的结论：

> **预训练编码器的 latent 空间常常有球面结构（因为 LayerNorm），把它当欧氏空间做生成会掉性能。**

证据链：本文（VGGT latent = 四超球面乘积）+ Kumar & Patel 2026（DINOv2 embedding 在超球面上、需要 RFM 才不 mode collapse）+ VGGT-World（同一空间里速度预测不稳定）。三份工作从三个不同任务撞上同一现象。

**这条洞察的实用价值**：任何打算「在冻结基础模型的 latent 上做生成」的工作，都应该先做一件廉价的检查——**看 latent 定义处的下一步是不是 LayerNorm**。如果是，那么先验就是球面的，欧氏 flow matching / diffusion 从一开始就用错了几何。这个检查不需要任何实验，读架构代码就能完成。

<!--SECTION:repro-->

**方向内横向定位**：本篇在 VGFM 对比里与 VGGT-World 同处**边界**一节（两者都在生成观测而非消费观测）—— 见 [visual-geometry-foundation-models.md §3.13](../../comparisons/3d-reconstruction/visual-geometry-foundation-models.md)。该节指出两篇构成一条完整的「现象 + 机制」证据链：VGGT-World 独立发现该空间的流匹配不稳定但未给机制，本篇给出机制（LayerNorm ⇒ 超球面乘积流形）并有 Table 5 消融支撑。**注**：这条串联是本仓推断，两篇互不引用。

## 7. 复现判断

### 开源状态：未开源（2026-08-03 核实）

- 项目页 <https://lisaweijler.github.io/geometry-grounded-rfm/> 的 **code 入口标注 coming soon**。
- **未找到对应的 GitHub 仓库**，无代码、无权重、无训练配置。
- 因此 `open_source: false`、`training_open_source: "false"`、`license` 空（未核到）。
- 论文正文除项目页外没有给其他代码链接。

### 训练成本：两个独立的大训练任务

| 阶段 | 算力 | 步数 | 备注 |
|---|---|---|---|
| flow transformer（主模型） | **16× H100** | 320k steps | global batch 256 frame sequences，bf16 |
| RGB DPT 头 | **20 GPU**（型号未指明） | 163,440 steps（5 epochs） | global batch 240，batch 12/GPU |
| RGB 头 distribution-matching 微调 | 同上 | +1k steps | **依赖已训好的流模型**，有先后顺序 |

数据侧还要准备 RE10K + ScanNet++ 训练集 59,103 个场景、每场景等距抽 150 帧（≈886 万帧），以及 ETH3D 用于 OOD 评测。

### 复现难度评估

**结论：当前不建议尝试完整复现。**

- **算力门槛硬**。16× H100 跑 320k steps 是数天到一周量级的作业，且 RGB 头还要另外 20 卡的独立训练。即便只想验证核心主张（黎曼 vs 欧氏），也要把主模型**训两遍**——这是 Table 5 唯一的产生方式。
- **没有代码意味着大量细节要猜**。虽然公式（Exp / Log / $\Pi$ / 黎曼 Euler）都是标准的、可以自己实现，但有几处论文没写清的地方会显著影响结果：flow transformer 的头数与 MLP 比例（论文只给了 $D=512$ 与「约 50M 参数」，未给 head 数、FFN 倍数、层归一化位置）；ProPE 的具体注入方式（引用了 "Cameras as Relative Positional Encoding" 但没写用的是哪个变体）；`SA-CA-SA⁴-CA-SA⁴` 里每个块的具体宽度是否一致；x-prediction 时的 v-loss reweighting 具体权重形式。
- **未核到显存需求**，无法判断能否在更小的卡上按比例缩小复现。
- **RGB 通路有顺序依赖**：必须先训好流模型才能采样生成 token 去做混合微调，不能与主训练并行。

### 如果一定要做，成本最低的验证路径（我的建议）

核心主张是「VGGT latent 在超球面乘积上，欧氏流匹配用错了几何」。这个主张里**有一半根本不需要训练就能验证**：

1. **零成本验证流形结构**（几小时）：拿公开 VGGT 权重，跑一批图像，取层 {4,11,17,23} 的输出，检查每路特征在过 LayerNorm 后是否满足 $\lVert x \rVert\_2 = \sqrt{C}$ 与 $\langle \mathbf{1}, x \rangle = 0$ 。这是纯前向推理，能直接确认「流形是显式的」这个论证的事实基础。**这一步应该先做**——它是整篇论文的地基，且验证成本几乎为零。
2. **小规模缩比消融**（若有 2–4 张卡）：只用 ScanNet++、只训 two-sided N=2、大幅缩小步数与模型宽度，跑黎曼 vs 欧氏两个变体，看退化方向是否一致。**注意此时应绕开 RGB 头**——只评深度指标（用冻结 DPT 头，零训练成本），避免掉进 RGB 头那套 163k steps 的独立训练。这样单次实验成本能压到很低，且几何指标恰恰是本文证据最强的部分。
3. **不建议复现的部分**：RGB 通路（20 GPU + 顺序依赖的微调，且这部分是本文最弱的一环）、RE10K 相关实验（本方法在这个数据集上本来就不占优）、ETH3D OOD（需要完整训好的主模型）。

### 迁移价值高于复现价值

即使不复现，本文有一个**可以立即拿来用的检查**：任何在冻结基础模型 latent 上做生成/预测的工作，先去读架构代码确认 latent 定义处的下一步是不是 LayerNorm。若是，则该空间的先验是球面的，欧氏 flow matching / diffusion 从一开始就用错了几何。这个检查零成本、结论明确，比复现本文的实验有用得多。

<!--SECTION:next-->

## 8. 后续动作

### 立刻可做（零到低成本）

- **验证「latent 在超球面上」这个事实**（几小时，只需一张卡）：用公开 VGGT 权重跑一批图，取层 {4,11,17,23} 输出，检查过 LayerNorm 后是否满足 $\lVert x \rVert\_2 = \sqrt{C}$ 与 $\langle \mathbf{1}, x \rangle = 0$ 。这是整篇论文的地基，验证成本几乎为零，且结论二值明确。
- **把这个检查推广到本仓库已收录的其他 latent 生成工作上**：凡是「在冻结编码器 latent 上做生成/预测」的条目，都读一遍其 latent 定义处的下一步是不是 LayerNorm。这是一条可以批量执行的审查动作，成本是读代码而非跑实验。

### 需要跟踪（等外部条件成熟）

- **盯项目页与 GitHub 的开源进度**。项目页 code 入口标 coming soon，本仓库的开源状态复审流程应把这一条挂上：一旦代码或权重发布，`open_source` / `license` / `oss_last_checked` 都要更新，且第 7 节的复现难度评估需要重写（有代码之后「细节要猜」这一大类障碍会消失）。
- **等 Gen3R 收录后补齐 §6 的双向链接**。目前 Gen3R（arXiv 2601.04090）是本文最直接的对手且是最近的并行工作，但本仓库没有条目，只能用 arXiv 引用。Gen3R 本身也值得独立收录——它代表「换空间换外观」这条路线。
- **同理关注 Geometry Latent Diffusion（GLD, arXiv 2603.22275）** 与 Kumar & Patel 2026（arXiv 2602.10099，DINOv2 超球面 + RFM）。后者尤其值得收录：它是「LayerNorm ⇒ 球面先验」这条洞察的另一半证据，且不局限于 3D 方向。

### 值得深挖的开放问题

- **「几何与外观共享单一 latent」这个张力能否被解决**。Table D.2 显示深度偏好少步、RGB 偏好多步，两者最优方向相反。这暗示一个研究问题：能否在同一个流形上做**分模态的采样调度**（比如几何分量少积分、外观分量多积分）？由于流形是四块乘积、Exp/Log 全部 blockwise 独立，技术上是有操作空间的——但这需要先知道哪些块承载几何、哪些承载外观，论文没有做这个分析。
- **联合多视角生成**（论文自陈的 future work）。当前一次一个视角，3D 扫描实验虽显示融合后一致，但那是 two-sided 高 overlap 的受限设定。自由轨迹下的全局一致性是未验证的。
- **不确定性估计**（论文自陈的 future work，且这是本方法相对纯前馈模型的**独有优势**）。采样这个流可以得到场景分布，理论上直接给出未观测区域的不确定性。这条论文只提了可能性、完全没做，但它可能是这套方法最有实用价值的下游能力——尤其对机器人与自动驾驶这类需要「知道自己不知道什么」的场景。
- **换 backbone 后论证要重做但方法论可迁移**。本文的 $K=4$ 、 $C=2048$ 完全由 VGGT 架构决定。换成 Depth Anything 3、 $\pi^3$ 、MapAnything 等， $K$ 与 $C$ 都会变，甚至可能不是超球面（若 latent 定义处不是 LayerNorm 而是 RMSNorm，那只有模长约束、没有零均值约束，流形是 $\mathcal{S}^{C-1}$ 而非 $\mathcal{S}^{C-2}$ ——这是个值得注意的细节）。**推断：RMSNorm 在新模型里越来越常见，所以「零均值超平面」这一半约束可能在很多 backbone 上并不成立，套用本文结论时必须逐个核对归一化层类型。**

### 与本仓库其他条目的联动

- 与 [VGGT-World](2026-vggt-world.md) 的对照已写入 §6.3，两篇互为独立佐证。**建议在 VGGT-World 那篇里补一条反向引用**——它自己的 $z$ -prediction 修法在本文 Table D.1 里得到了另一个角度的解释（欧氏下有效、黎曼下变得无关紧要），这对理解那篇的技术选择有帮助。
- 与 [VGGT](2025-vggt.md) 的关系是结构性依赖而非普通引用，值得在 VGGT 条目的下游影响里记一笔：**它的 LayerNorm 无意中给出了一个可用的几何先验**，这是原作者未必预期的性质。
