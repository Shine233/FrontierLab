---
type: paper-analysis
title: "RayDer: Scalable Self-Supervised Novel View Synthesis from Real-World Video"
short_name: "RayDer"
year: 2026
venue: "ECCV 2026"
arxiv: "2605.31535v1"
paper_url: "https://arxiv.org/abs/2605.31535"
pdf_url: "https://arxiv.org/pdf/2605.31535"
project_page: "https://compvis.github.io/rayder"
code: "https://github.com/CompVis/rayder"
github: "https://github.com/CompVis/rayder"
open_source: true
license: "非 OSI 开源：LICENSE.md 为 LMU/CompVis「个人与科研非商用研究」自定义许可（SPDX 标识 LicenseRef-LMU-CompVis-NC-Research-1.0），明确排除一切商用含商业研究；GitHub API 报 NOASSERTION。HuggingFace 权重同一许可（license_name: compvis-research-license），非 gated"
training_open_source: "true"  # 2026-08-04 核实：仓库根目录有可运行的 train.py（21KB，DDP + WebDataset/PyAV 视频 loader + RayDerTrainingWrapper，含 dynamic-state-dropout / 随机序自回归 target_mode），配套 rayder/data.py（232 行）。README 仍写 "training code coming soon"，与实际文件树矛盾——按文件树定性为 true，但它是「minimal 训练循环」而非论文全量配方（无 WSD 衰减、无 λ_perc 感知损失、无 576² 微调阶段）
weights_availability: "开放但非商用：HuggingFace CompVis/rayder 提供 rayder_l.pt（256²）与 rayder_l_576.pt（576²），均为 743M 的 RayDer-L，非 gated，可经 torch.hub 自动下载；XS/S/B 未发布，README 写「additional model variants and licensing available upon request」"
data_availability: "训练数据全部公开：SpatialVid（约 2.7M 视频）及其 HQ 子集、SA-V（Segment Anything-Video）、DL3DV-10K；仓库不分发数据也不提供 shard 制作脚本，需自行转 H.264 6fps 并打成 WebDataset shard"
oss_last_checked: 2026-08-04
direction: [3d-reconstruction]
method_family: [feed-forward-novel-view-synthesis, self-supervised-pose-learning, latent-scene-representation, plucker-ray-conditioning, scaling-law]
tasks: [novel-view-synthesis, camera-pose-estimation, intrinsics-estimation]
datasets: [SpatialVid, SA-V, RealEstate10K, DL3DV-10K, LLFF, DTU, CO3D, WildRGBD, Mip-NeRF-360, Tanks-and-Temples, uCO3D]
metrics: [PSNR, LPIPS, SSIM, MSE, R@alpha, t@alpha]
status: analyzed
reproduction: none
confidence: high
landmark: false
org: [CompVis, LMU Munich, MCML]
key_idea: "把自监督 NVS 的三网络流水线（相机估计 / 场景重建 / 渲染）合并进单个 transformer，再用一个「只在训练期存在」的动态状态向量吸收视频里的运动内容，从而能直接在无约束真实视频上稳定训练，使自监督 NVS 首次表现出干净的数据/算力幂律缩放"
builds_on: [2025-vggt, 2020-nerf, 2023-3dgs]
prerequisites: [basics-3d-geometry#camera-model, basics-deep-learning#attention, basics-deep-learning#vit, basics-deep-learning#training-paradigms, basics-llm#scaling-law]
updated: 2026-08-04
---

# RayDer: Scalable Self-Supervised Novel View Synthesis from Real-World Video

## 前置知识

- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 全文的输出是 camera-to-world 外参加逐视图焦距，且位姿以 Plücker 射线图（每像素编码射线原点与方向）的形式送进渲染分支，不熟悉外参/内参与射线参数化会读不懂「相机既是输出又是条件」这个双重身份。
- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 方法的全部技术含量集中在注意力掩码上：输入视图彼此互看、目标视图单向看输入（并行目标），再叠一层跨视图因果性实现随机序自回归。不懂 causal mask 与 KV cache 无法理解「为什么并行目标能省 7 倍算力」。
- [2. Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — 骨干是 patch 化的 ViT 变体（patch size $4^2$ + 邻域注意力局部层），且论文的「统一」正是把三个独立 ViT 合成一个。
- [3. 训练范式：监督 / 自监督 / 对比学习](../../learning/basics-deep-learning.md#training-paradigms) — 这篇的「自监督」是特指**不用位姿标注**，而非不用像素监督：损失仍是留出目标帧的像素 MSE。这个定义边界不清会误读它的贡献。
- [1. Scaling Law（缩放定律）](../../learning/basics-llm.md#scaling-law) — 论文的核心实证结果是一条 $L(C,D)=L_\infty+(AC^{-\alpha}+BD^{-\beta})^{\gamma}$ 形式的幂律拟合，读 4.1 需要先有「不可约误差项 + 分项幂律」的概念。

## 结论先行

- **一句话定位**：RayDer 不是新表示，而是把自监督 NVS 的**系统设计**换掉——三个 ViT（相机估计 / 场景重建 / 渲染）合并成一个 transformer，再加一个只在训练期存在的「动态状态」向量吸收视频里的运动内容。收益不是某个 benchmark 上多几个 dB，而是**这条路线第一次能在无约束网络视频上不发散地训练**，从而把它变成一个可缩放的单模型问题。
- **真正的瓶颈论断是「数据量 > 数据纯净度」，而且他们做了直接对照实验**：RayDer-L 在约 250k 静态场景数据混合（RE10K + DL3DV-10K + uCO3D）上训到 500k 步得 RE10K PSNR 28.68，换成 2.7M 部分动态的 SpatialVid 得 29.38；两者混合只到 29.42。**领域对齐的静态数据打不过十倍量的「脏」视频**，而且静态数据几乎被大语料吸收（证据：论文 Tab. 3）。
- **动态状态是个「泄压阀」而不是 4D 表示，论文自己也这么定性**：不加它，RayZer 在 SA-V / SpatialVid 上反复发散或停滞（梯度尖峰后 PSNR 断崖）；加了它，作者称**所有含此改动的运行无一发散**。附录 C.1 的状态移植实验（把第 $j$ 帧的状态配第 $i$ 帧的位姿去渲染）显示状态与位姿并未解耦、位姿差大时状态会盖过位姿，所以它不是可用的动态场景表示——它的唯一职责是别让动态信息挤进相机 token（证据：论文 §3.2、App. C.1、C.3）。
- **自监督位姿在这个数据量级上打赢了「伪标签监督」，而且便宜一个数量级**：同尺寸同步数下，用 MegaSaM 伪 GT 位姿训的 LVSM 在 RE10K 得 25.44 PSNR，RayDer-B 得 28.35（+2.9 dB）；而为 SpatialVid 跑出这批伪 GT 位姿花了约 69k GPU-h，训 RayDer-B 只需约 1.2k GPU-h。**在这个规模上，让模型自己学位姿比给它一个有噪声的位姿标注更好也更省**（证据：论文 Tab. 7 与 §4.5）。
- **关于本仓 §1「一致性分尺度」的判断，我的定性是：RayDer 属于第三层，既不在表示层也不在优化层，而在「渲染目标层」**，因此**没有 AMB3R 式的精度地板，但有一个新的地板——回归目标的低频均值坍缩**。理由与含义见 [2.2](#22-核心原理) 末段与 [4.1](#41-效果与性能解析)。这也意味着它和 AMB3R / Glob3R 那条线不构成竞争关系，不能放同一张表比。
- **开源状态是本仓少见的「反向陷阱」**：README 写着 "training code coming soon"，但仓库根目录**实际已有可运行的 `train.py`** 与配套视频 loader。按本仓「查文件树而非读 README」的规则定性为 `training_open_source: true`；但许可证是 LMU/CompVis 自定义**非商用研究**许可（连商业研究都排除），不是 OSI 开源，比 Apache/CC BY-NC 都更需要留意。

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **问题定义**：新视图合成（NVS）原则上是高度可缩放的学习问题——给一组带位姿的视图，学着预测另一些视图。但带位姿的多视图数据极其稀缺。自监督 NVS 通过**联合学习相机几何与视图合成**去掉位姿标注需求，然而现有方法（RayZer、Pensieve、Less3Depend、XFactor、E-RayZer 一线）都附带一个更硬的限制：**只能用静态场景视频**。论文的判断是：真正的障碍不是数据不够，而是现有系统的设计方式用不了那些数据。
- **输入 / 输出**：训练输入是一组无位姿、无标定的视频帧（每段 8 帧，约 0.5 s 间隔）；模型输出两类东西——逐视图的位姿 $\mathbf{p}\_i$ 加内参与一个动态状态 $\mathbf{s}\_i$ ，以及在给定目标位姿下合成的目标视图 $\hat{\mathbf{I}}\_j$ 。**推理时目标视图的状态被丢弃**（置零）。
- **目标场景**：静态场景 NVS。这一点论文反复强调且必须记清：训练用的是动态视频，但**目标任务始终是静态场景 NVS**，动态内容只被当作可缩放的监督来源，不被重建，与动态场景（4D）NVS 是两回事。
- **与现有方法的差异**：三条限制被同时解掉——(a) 静态数据天花板（现有静态 NVS 数据集合起来约 250k 视频，比可用网络视频小几个数量级）；(b) 多网络流水线导致的缩放不可预测（容量要在多个互相作用的网络间分配，扫描成本随模型增大变得不可承受）；(c) 依赖用 3D 监督预训练过的几何骨干（如从 DUSt3R / MASt3R bootstrap）。RayDer 从零单阶段训练，不用任何预训练基础模型权重。

### 我的理解

这篇论文攻击的是一个**系统工程问题伪装成的方法问题**。它的三个改动（合并网络、加动态状态、随机序自回归）单看都不惊艳，甚至可以说朴素；但它们串起来解掉的是「这条路线连训练都跑不起来」这个前置障碍。论文最诚实的一句话是对自己主结果的定性：`The insight here is not the unsurprising observation that "more data helps"`，而是**一旦移除多网络流水线的脆弱优化与动态内容对相机表示的污染，自监督 NVS 就变成一个行为规范的缩放问题**。

值得单独指出的是它对「自监督」的用法。这里的自监督**特指不用位姿标注**，像素监督照旧（留出帧的 MSE）。这个定义边界很容易被误读成「无监督」，但它恰恰是这篇论文的价值所在：位姿标签在真实视频上又贵又有噪声，去掉它才让海量无标注视频变成可用的训练数据——而且 Tab. 7 证明去掉它反而更好。

### 我的推断风险

- 「静态场景 NVS」这个目标任务的定义使评测集全部是静态场景，而训练数据（SpatialVid / SA-V）是部分动态的。**训练分布与测试分布之间有一道系统性的域间隙**，论文用零样本泛化的强表现绕过了它，但没有量化「训练数据里动态帧占比多少时性能开始退化」。
- 幂律拟合 $R^2 > 0.99$ 的说服力要打折看：拟合点是四个模型尺度 × 三个数据比例的 compute-optimal 前沿，样本点数量有限，且外推区间（比论文最大规模再大一个数量级）没有验证。论文自己只声称「在我们探索的区间内」。

## 2. 方法概览

- **核心想法**：把三件被前作拆成三个网络的事（相机估计、场景重建、渲染）塞进一个 transformer 骨干，让容量分配变成单模型缩放问题；再用一个**只在训练期存在的动态状态向量**当泄压阀，把视频里的运动内容从相机表示里挤出去，使训练在无约束真实视频上不发散。
- **一句话 pipeline**：无位姿视频帧 → 单骨干的「相机估计模式」输出逐帧位姿 $\mathbf{p}\_i$ 、内参与动态状态 $\mathbf{s}\_i$ → 位姿转成 Plücker 射线图与 RGB 拼接 → 同一骨干的「NVS 模式」以输入视图为条件、按并行目标注意力掩码合成目标视图 → 像素 MSE 端到端反传，梯度同时训练相机分支与渲染分支。

### 2.1 架构解析

![RayDer 最终架构：单个 transformer 骨干在「相机估计」(a) 与「新视图合成」(b) 两个模式下复用，轻量的帧内局部编码器/解码器层负责高分辨率细节（来源：arXiv 2605.31535v1, Fig. 8）](../../assets/3d-reconstruction/2026-rayder/arch.png)

**模块分解与数据流**：

| 模块 | 职责 | 论文中的关键信息 |
|---|---|---|
| 主骨干 $\mathcal{M}$ | 同一组权重跑两个模式：相机估计与 NVS | Llama 2 式 block（取自 HDiT）+ **VGGT 式帧内/全局注意力因子化**；每层两个注意力，帧内用 axial RoPE、全局不加位置编码 |
| 位姿头 / 内参头 / 状态头 | 从每帧的对应 token 读出 $\mathbf{p}\_i$ 、 $f\_i$ 、 $\mathbf{s}\_i$ | 各自一个 RMSNorm + **单个线性层**（把 RayZer 的多层 MLP 头简化掉，早期实验无性能损失） |
| 局部高分辨率层 | 提供高频容量 | 沿 HDiT 思路在主骨干外侧加低宽度浅层邻域注意力 block（ $[2,2]\cdot 2$ 层、宽度 $[128,256]\cdot 2$ 、核 $7^2$ ），带跨骨干 skip；**仅帧内**，因为多视图下邻域无定义。相机估计只用编码器侧，NVS 用全部 |
| 并行目标注意力掩码 | 让目标视图之间互相独立 | 输入 token 只互看，目标 token 看自己与输入 token；使推理可 KV cache、训练可并行预测所有目标 |
| Token 角色条件 | 让同一骨干知道自己在干哪件事 | 沿 nair2025scaling，但把角色扩到两个轴的乘积：{相机估计, NVS} × {视图 token, 相机 token, 状态 token}；通过**块输入端的 adaptive-scale RMSNorm** 注入，不用后调制 |
| Plücker 射线条件 | 把位姿喂回渲染 | 沿 RayZer，用 Plücker 射线图与 RGB 像素**拼接**输入（有 RGB 时） |

**关键设计选择及理由**：

- **不要 canonical view，位姿逐点预测**。RayZer 依赖一个 canonical 视图（用两个相机 token 经相对 MLP 头出位姿），RayDer 改成**从单个 token 直接出绝对位姿**，论文明说这是「similar to $\pi^3$ 」。理由是早期探索里这样训练更稳且看不出缺点。这一条与本仓 [R³](2026-r3.md) 的方向恰好相反（R³ 把位姿从绝对推向成对相对），对比价值见 [第 6 节](#6-与相似方法对比)。
- **外参用 6D twist 而不是 6D 连续旋转表示**。参数化为 $\xi=(\omega,v)\in\mathbb{R}^6$ 经指数映射到 $SE(3)$ 。论文给了一个很克制的说明：他们并**没有**观测到 RayZer 所用 $SO(3)\times\mathbb{R}^3$ 参数化直接导致的不稳定，换成 twist 只是因为更紧凑、更不容易出问题——而且专门指出这个选择**不能推广**到纯 $SO(3)$ 回归场景（那里 twist 的周期性会造成目标歧义，反倒是奇点不成问题）。这种把「我为什么这么选」和「这不是必需的」分开写的做法，比大多数论文诚实。
- **逐视图内参而非全序列共享**。作者检查训练数据时发现有一部分视频**在拍摄过程中变焦**，所以内参必须逐视图预测。焦距参数化为 $f=\exp(\theta\_f)+\epsilon\_f$ 并把预测层权重与偏置**初始化为零**，使初始 $f=1$ （接近训练数据上学到的典型均值约 2）。这是一个很小但很实的工程细节：它同时保证了焦距恒正与初始化落在合理量级。
- **patch size 从 $16^2$ 降到 $4^2$ 靠的是局部层，不是硬降**。直接降 patch 的代价按 $\mathcal{O}(p^4)$ 涨，不可承受；局部层在主骨干外侧以低宽度浅层补高频，且论文明确说这些层**不需要随主骨干一起缩放**（宽度、深度都不用），与 HDiT 的经验一致。

![网络合并：RayZer 的三个网络 (a) 被合成一个 (b)（来源：arXiv 2605.31535v1, Fig. 5）](../../assets/3d-reconstruction/2026-rayder/consolidation.png)

### 2.2 核心原理

- **为什么合并 work，而且不只是「省事」**。论文给的理由分两层：表层是缩放决策从「在多个互相作用的网络间分配容量」降为「一个模型加宽加深」；深层是位姿估计与视图合成**本来不是两个问题**（引 VGGT），拆开反而阻断特征共享、让训练信号变脏。这个论断有干净的实证支撑：Config C→D 在**参数量几乎不变**（134M→139M）的前提下，SA-V 上 NVS PSNR 从 23.01 涨到 24.93、SV-HQ 上从 23.02 涨到 26.98，相机估计 t@0.1 从 8.1 跳到 16.3（翻倍）。**同参数量下的双重提升**是这条设计最有说服力的一处。
- **动态状态为什么能治发散：把它当表示问题而不是优化问题**。这是全文最关键的机制论证。在动态视频里，目标视图 $j$ 相对输入视图 $i$ 的差异由两个因素解释：相机位姿变化 $\mathbf{p}\_i \to \mathbf{p}\_j$ 与动态状态变化 $\mathbf{s}\_i \to \mathbf{s}\_j$ 。如果**只把位姿暴露为条件**，模型为了降低重建误差就必须把动态信息「藏」进相机表示里，于是相机表示持续漂移，表现为梯度尖峰与发散。给它一条单独的通道（状态 token），这个压力就消失了。论文的经验断言很强：加入该改动后**没有一次运行发散**。
- **状态 dropout 是把「训练期拐杖」变成「推理期可丢」的关键一步**。目标状态 $\mathbf{s}\_{\text{target}}$ 在推理时是未知的（你要合成一个还没拍的视图，哪来它的动态状态），所以训练时以 0.5 的概率把它替换成零向量，迫使模型在有/无状态条件下都能合成合理视图。附带收益是**相机估计也变好了**（A→C：t@0.1 从 6.5 到 8.1，R@10° 从 59.8 到 62.4），这与「状态减轻了位姿表示编码动态信息的压力」这一解释一致。
- **随机序自回归解掉的是「时间轴捷径」**。在视频帧上训练时，如果输入视图很多，模型可以不学真几何、只靠**帧序当隐式时间轴**来编码位姿（论文 Fig. 7a）；稀疏视图才逼出真正的相对位姿（Fig. 7b）。做法是让注意力对输入视图因果化，并对 $|\mathcal{I}\_{\text{input}}|=1,2,\dots$ 全部视图数训练下一视图合成。**顺序自回归（Config F）虽然大幅提升相机估计（t@0.1 从 15.6 到 24.9）却制造了训练-测试差距**（标准 NVS 设置不按时间序给帧、也不按序生成），所以要**把自回归顺序随机化**（Config G），这才同时把 NVS 与相机估计都推上去（t@0.1 到 37.2、PSNR 到 25.45）。这是全文最漂亮的一处消融链：F 单独看是「有得有失」，只有 G 才把收益兑现。
- **与前作在原理上的本质区别**：RayZer 一线把「学相机」与「学渲染」分派给不同网络，因而必须靠课程（curriculum，如按预定 schedule 缩放帧间隔）稳住联合优化；RayDer **不用任何课程**，而且论文把这一点明确列为「降低缩放复杂度」的必要步骤——因为课程本身如何随数据复杂度、数据量、训练时长、模型尺寸缩放是不清楚的。**去掉课程不是简化，而是把一个不可缩放的自由度删掉。**

**这篇属于「一致性分尺度」的哪一层？我的判断：第三层，渲染目标层。**

本仓 [insights §1](../../comparisons/3d-reconstruction/insights.md) 把一致性的强制位置分成表示层（AMB3R：稀疏体素内特征强制平均，精度地板 = 体素边长）与优化层（Glob3R：匹配头 + 经典 BA）。RayDer 两层都不在——它**根本不产出显式几何**，没有点图、没有体素、没有 BA，多视图一致性只以「同一个 latent 场景表示能同时解释所有目标视图的像素」这种**隐式、由渲染损失施加**的形式存在。位姿只是渲染的条件，且射线参数化（Plücker）在这里是**条件编码手段**而非几何约束载体。

由此我的两条推断（**均为机制推断，非论文结论**）：

1. **它没有 AMB3R 式的离散化精度地板**，因为没有任何离散化容器——像素级重建损失的空间分辨率就是图像分辨率，这也解释了为什么把 patch 从 $16^2$ 降到 $4^2$ 能直接换到质量（Config G→H）。
2. **但它有一个不同性质的地板：回归目标导致的低频均值坍缩。** 论文自己在 §4.6 与 App. C.2 明确承认：任何输入视图都没看到的区域会被渲染成模糊的「均值估计」，且模型**不提供任何不确定性信号**；动态内容也退化为时间平均。也就是说，AMB3R 的地板是**空间尺度上的**（半个体素以内的误差不表达），RayDer 的地板是**信息论上的**（观测不足的区域不表达细节，只给条件均值）。前者可以靠减小体素缓解，后者只能换目标函数（生成式或不确定性感知解码器，论文把这列为 future work）。

**推论**：因此 RayDer 不能与 AMB3R / Glob3R 放同一张精度表比较——它们约束的量都不同（一个是像素，两个是几何）。可比的是[第 6 节](#6-与相似方法对比)里的 NVS 线。

### 2.3 关键公式解析

> 公式取自原文 §3、附录 B.1 与 §4.1，符号沿用原文写法。

**公式 (1)：动态状态的引入（相机估计与渲染两端同时改签名）**

$$\mathcal{E}_{\text{cam,state}}:\{\mathbf{I}_{i}\}\mapsto\{(\mathbf{p}_{i},\mathbf{s}_{i})\},\qquad \mathcal{D}_{\text{render,state}}:\mathbf{z},(\mathbf{p}_{\text{target}},\mathbf{s}_{\text{target}})\mapsto\hat{\mathbf{I}}_{\text{target}}$$

- 符号： $\mathbf{I}\_i$ 是第 $i$ 个输入视图； $\mathbf{p}\_i \in SE(3)$ 是该视图的相机位姿（含内参）； $\mathbf{s}\_i \in \mathbb{R}^{d\_{\text{state}}}$ 是**动态状态嵌入**， $d\_{\text{state}}=256$ （全部模型规模都用这个值，不随宽度缩放）； $\mathbf{z}$ 是 latent 场景表示； $\hat{\mathbf{I}}\_{\text{target}}$ 是合成的目标视图。
- 作用：这是全文**最小但最要紧的一处改动**。左式让相机估计器额外吐一个状态，右式让渲染器额外吃一个状态。关键在于 $\mathbf{s}\_i$ 是**逐视图**的，因此时变内容有了自己的通道，不必再挤进 $\mathbf{p}\_i$ 。论文特意声明这里**没有**运动场、没有时间损失、没有解耦项——「刻意最小」是它的设计主张，因为一旦要真解耦就得要多视图动态视频，那正是它想避开的稀缺数据。

**公式 (2)：统一模型的双模式签名**

$$\mathcal{M}:\quad \{(\mathbf{I}_{i},\varnothing,\varnothing)\}\mapsto\{(\mathbf{p}_{i},\mathbf{s}_{i})\} \quad\triangleright\ \text{Camera Estimation}$$

$$\mathcal{M}:\quad \underbrace{\{(\mathbf{I}_{i},\mathbf{p}_{i},\varnothing)\}}_{\text{input views}}\ \cup\ \underbrace{(\varnothing,\mathbf{p}_{j},\mathbf{s}_{j})}_{\text{target pose}}\ \mapsto\ \underbrace{\hat{\mathbf{I}}_{j}}_{\text{target view}} \quad\triangleright\ \text{Novel View Synthesis}$$

（第一行是相机估计模式；第二行是新视图合成模式，下标依次为输入视图、目标位姿槽位、目标视图。）

- 符号： $\varnothing$ 表示该位置的输入/输出**缺席**（原文用划掉的符号表示）。相机估计模式只给图像、不给位姿与状态，输出位姿与状态；NVS 模式给「图像 + 位姿」的输入视图与「只有位姿和状态、没有图像」的目标槽位，输出目标图像。
- 作用：这两行就是「合并」的全部含义——**同一组权重、两套输入模态组合**。注意第二行输入视图那一栏的状态是 $\varnothing$ ：输入视图**不喂状态**，只有目标槽位喂（且推理时置零）。区分这两个模式靠的是 [2.1](#21-架构解析) 提到的 token 角色条件（adaptive RMSNorm），而不是不同的权重或不同的头。所有重计算都在这个共享骨干里。

**公式 (3)：训练目标（留出目标帧的像素重建）**

$$\mathcal{L}=\frac{1}{|\mathcal{I}_{\mathcal{B}}|}\sum_{I_{j}\in\mathcal{I}_{\mathcal{B}}}\left[\mathrm{MSE}(I_{j},\hat{I}_{j})+\lambda_{\mathrm{perc}}\,\mathrm{Percep}(I_{j},\hat{I}_{j})\right]$$

- 符号：整组视图 $\mathcal{I}$ 被随机划分成互斥的上下文集 $\mathcal{I}\_{\mathcal{A}}$ 与目标集 $\mathcal{I}\_{\mathcal{B}}$ （ $\mathcal{I}\_{\mathcal{A}}\cup\mathcal{I}\_{\mathcal{B}}=\mathcal{I}$ 、 $\mathcal{I}\_{\mathcal{A}}\cap\mathcal{I}\_{\mathcal{B}}=\emptyset$ ，每步重采样）； $\mathrm{MSE}$ 是像素级均方误差（图像值域 $[-1,1]$ ）； $\mathrm{Percep}$ 是可选的 LPIPS 感知损失； $\lambda\_{\mathrm{perc}}\ge 0$ 是其权重。
- 作用：**这是整个方法唯一的损失**——没有位姿损失、没有深度损失、没有几何正则、没有光度一致性项。位姿之所以能学出来，纯粹是因为它是渲染正确目标视图的必要中间量。 $\lambda\_{\mathrm{perc}}$ 的取值是一个容易踩的口径坑：**主力模型 RayDer-L- $576^2$ 用的是 $\lambda\_{\mathrm{perc}}=0$**（纯 MSE），只有闭集 DL3DV 对照的 RayDer-B 用了 0.2。这直接解释了 4.1 里 LPIPS 相对偏弱而 SSIM 接近 SOTA 的现象——**没训感知损失却拿感知指标去比，这个不利条件是论文自己指出的**。
- 一处论文自己的脚注很重要：最终配方里其实**没有严格的上下文/目标集分离**（因为随机序自回归让同一视图既是输入也是目标），这个划分只是为了与 RayZer 记号一致而做的「隐式构造」。

**公式 (4)：注意力掩码（并行目标 + 跨视图因果）**

推理时，视图 $i$ 的 token $t\_{i,j}$ 能否看到视图 $i'$ 的 token $t\_{i',k}$ ：

$$\text{attend}(t_{i,j}\to t_{i',k})=\begin{cases}\text{yes},& i=i' \quad\triangleright\ \text{same view}\\ \text{yes},& i'<i \ \wedge\ I_{i'}\in\mathcal{I}_{\mathrm{input}} \quad\triangleright\ \text{earlier input view}\\ \text{no},&\text{otherwise}\end{cases}$$

（三行依次是：同一视图内互看；看序号更小的输入视图；其余一律不可见。）

训练时增加一条**角色感知**约束：同视图互看还要求角色相同（ $(I\_i\in\mathcal{I}\_{\mathrm{input}})=(I\_{i'}\in\mathcal{I}_{\mathrm{input}})$ ）。

- 符号： $\mathcal{I}\_{\mathrm{input}}$ 是**有序**输入视图集， $\mathcal{I}\_{\mathrm{target}}$ 是目标视图集。训练时二者大幅重叠：对随机排序的全体视图 $\mathcal{I}=\{I\_1,\dots,I\_K\}$ ，取 $\mathcal{I}\_{\mathrm{input}}=\mathcal{I}\setminus\{I\_K\}$ 、 $\mathcal{I}\_{\mathrm{target}}=\mathcal{I}\setminus\{I\_1\}$ ——**既是输入又是目标的视图在序列里以两份 token 出现**，靠角色区分。
- 作用：这一条掩码同时兑现三件事。**(a) 目标视图彼此完全独立**（第一行只允许同视图、第二行只允许看输入），于是训练可并行预测全部目标、推理可 KV cache，论文报每目标算力降约 $7\times$ （附录表记为 FLOPS/novel view 降约 81%）。**(b) 跨输入视图的因果性**（ $i'<i$ ）实现了自回归，即 [2.2](#22-核心原理) 讲的破除时间捷径。**(c) 训练与推理的唯一差别**是：训练时部分目标视图只看到输入视图的一个子集（为了拿到 1 到 $K-1$ 各种视图数下的训练信号），推理时每个目标视图看全部输入视图以最大化质量。
- 代价要记清：D→E 这一步是**拿质量换算力**，SA-V 上 PSNR 从 24.93 掉到 24.04、SV-HQ 从 26.98 掉到 25.91。论文称之为 minor trade-off，但按绝对值这是接近 1 dB 的让步，只有后面 F/G/H 三步补回来才划算。

**公式 (5)：算力-数据联合幂律**

$$\underbrace{L(C,D)}_{\text{test metric}}=\underbrace{L_{\infty}}_{\text{irreducible}}+\Bigl(\underbrace{AC^{-\alpha}}_{\text{compute term}}+\underbrace{BD^{-\beta}}_{\text{data term}}\Bigr)^{\gamma}$$

（左起依次为：测试指标、不可约误差项、算力项、数据项。）

拟合结果（RE10K 零样本，compute-optimal 帕累托前沿）：

$$\mathrm{MSE}(C,D)\approx 0.0033+\left(200\,C^{-0.40}+2.6\,D^{-0.60}\right)^{2.82},\qquad R^{2}=0.997$$

$$\mathrm{LPIPS}(C,D)\approx 0.11+\left(7000\,C^{-0.43}+14\,D^{-0.58}\right)^{1.82},\qquad R^{2}=0.997$$

$$1-\mathrm{SSIM}(C,D)\approx 0.076+\left(700\,C^{-0.35}+10\,D^{-0.47}\right)^{3.34},\qquad R^{2}=0.997$$

- 符号： $C$ 是训练算力（GFLOP）； $D$ 是数据集规模（视频条数）； $L\in\{\mathrm{MSE},\mathrm{LPIPS},1-\mathrm{SSIM}\}$ 是被拟合的测试指标（MSE 对应 PSNR，在 $[-1,1]$ 值域图像上计算）； $L\_\infty$ 是不可约误差； $A,B$ 是幅度系数； $\alpha,\beta$ 是算力/数据指数； $\gamma$ 是把两项之和整体再幂一次的指数（沿 kaplan2020scaling 的 Eq. 1.5 形式）。
- 作用与解读：这个函数形式的选择本身就是论断——**算力项与数据项各自捕捉「只能靠缩放那一个方面才能消掉的误差」，两者相加再整体取幂**，因此任一项不够都会卡住另一项。三条拟合里最值得注意的不是 $R^2$ ，而是 **$\beta > \alpha$ 在 MSE 与 SSIM 上都成立**（0.60 vs 0.40、0.47 vs 0.35）：数据项的指数更大意味着**在当前区间里加数据的边际收益比加算力更陡**，这与 §4.2「250k 静态数据打不过 2.7M 视频」的结论互为印证。 $L\_\infty>0$ 全部为正，论文归因于设定的根本限制（如被遮挡区域）——这正是 [2.2](#22-核心原理) 末段说的「信息论地板」的量化体现：**它不会随缩放消失**。
- 稳健性：论文在更难的零样本集（WildRGBD、CO3D）上重拟同一函数，精度相似，说明趋势不是单一测试集的拟合产物（附录 B.2.1）。

### 2.4 训练与推理细节

**损失**：只有公式 (3) 一项。主力模型 $\lambda\_{\mathrm{perc}}=0$ （纯 MSE），闭集 DL3DV 对照的 RayDer-B 用 $\lambda\_{\mathrm{perc}}=0.2$ 。**没有任何位姿/深度/几何监督。**

**数据与采样**：

| 项 | 取值 |
|---|---|
| 主训练集 | SpatialVid，约 2.7M 视频；缩放实验用 1%（约 27k）/ 10%（约 270k）/ 100% 三个**嵌套**子集（1% ⊂ 10% ⊂ 100%，HQ 与非 HQ shard 比例与全集一致） |
| 探索期数据集 | SA-V（Segment Anything-Video，高动态、有明确许可）与 SpatialVid-HQ（策划过、中等动态）**并行做两套**，以确认结论跨设定成立 |
| 预处理 | 统一编码为高码率 H.264 @ 6 fps。论文点明这是**必需的工程步骤**：前作常用的「整个数据集抽成单帧图片」在这个数据量级上不可行，会被数据加载卡住 |
| 帧采样 | 平均 2 fps，每段 8 帧（探索期 6 输入 / 2 输出；最终模型输入 1..7、输出 7）；采样时刻做均匀抖动 $t\_i' \sim \mathcal{U}(t\_i-\tfrac{1}{2}\Delta t,\ t\_i+\tfrac{1}{2}\Delta t)$ ；短于 4 s 的片段直接丢弃 |
| 课程 | **不用**。与 RayZer 相反（后者用按 schedule 缩放的数据集专属帧间隔），论文认为课程如何随数据/模型/时长缩放不清楚，是缩放复杂度的来源 |

**优化配置**（附录 Tab. B.2 / B.3）：

| 项 | 取值 |
|---|---|
| 优化器 | AdamW， $\beta=(0.9,0.95)$ ，weight decay 0.01 |
| 学习率 | $10^{-4}$ ，线性 warmup 1k 步 |
| 调度 | **WSD**（warmup-stable-decay，取自 MiniCPM）——不必预先承诺训练总长，对缩放实验是关键。缩放实验**省掉衰减段**以省算力（早期验证过相近训练时长下衰减带来的增益相似，故对照仍公平）；衰减段实测每 {5k, 10k} 步减半表现相近、1k 明显更差，最终取 10k |
| batch / 精度 | batch size 256，bf16 混合精度 |
| 分辨率 | 主体 $256^2$ ；最终模型额外做 $576^2$ 微调 |
| patch / 位置编码 | patch $4^2$ （探索期 A–G 为 $16^2$ ），帧内 axial RoPE，全局无位置编码 |
| 动态状态 | 维度 256，dropout 率 0.5（Config B 为 0，即不 dropout） |

**四个模型规模与卡时**（这是本仓少见的把 GPU-h 给全的论文）：

| 变体 | 层数 | 宽度 | 头数 | 参数量 | 训练硬件 | 每步 TFLOP (BS 1) | 步时（含通信） |
|---|---|---|---|---|---|---|---|
| RayDer-XS | 12 | 384 | 6 | 59M | 32 × (G)H200 | 5.93 | 0.23 s |
| RayDer-S | 18 | 512 | 8 | 145M | 32 × (G)H200 | 11.56 | 0.31 s |
| RayDer-B | 24 | 768 | 12 | 422M | 64 × (G)H200 | 27.79 | 0.34 s |
| RayDer-L | 24 | 1024 | 16 | 743M | 128 × (G)H200 | 48.37 | 0.32 s |

- 探索期 Config A–H 统一为 32 × H200、200k 步、batch 256、134M–145M 参数，因此 **A→H 的每一步都是同规模同步数的受控对照**，这是这篇消融可信的前提。
- 最终 RayDer-L- $576^2$ 的训练分三段：**500k 步（Scaling-L 配方）+ 100k 步 $576^2$ 微调 + 50k 步衰减**，128 × (G)H200，每步 304.08 TFLOP，步时 1.98 s。步时是在 4 × H200 节点、GPU **功率限制在 500 W**、NDR200 互连下测的，论文注明其他 H200 配置可能更快。
- RayDer-B 在 Tab. 7 对照中的训练成本约 **1.2k GPU-h**，用作与 MegaSaM 伪标签成本（约 69k GPU-h）的对比基数。

**推理流程**：

1. 把一组输入视图送进相机估计模式，一次前向拿到全部 $\{(\mathbf{p}\_i,\mathbf{s}\_i)\}$ 与逐视图焦距。仓库 API 为 `predict_cameras(x)`，README 注明**训练用 8 视图但模型外推得不错**。
2. 把预测位姿转 Plücker 射线图，与 RGB 拼接，进 NVS 模式；目标槽位给目标位姿、**状态置零**。
3. 按公式 (4) 的掩码，全部目标视图并行合成且每个目标看全部输入视图；输入侧 K/V 可缓存复用。仓库 API 为 `predict_views(x_in, cam_in, cam_target)`，README 注明**训练是 1–7 输入视图，输出视图数任意**。
4. 评测里 NVS 全部使用**模型自己预测的位姿**，不用数据集 GT 位姿——这是自监督 NVS 的标准做法，但也使 [4.1](#41-效果与性能解析) 的对比对 RayDer 更不利（见该节可比性说明）。

**我未能核到的**：单卡推理时延与显存、 $576^2$ 下的 FPS。论文给的是训练侧步时与 TFLOP，推理侧只有「可 KV cache、每目标算力降约 $7\times$ 」这类相对量。仓库有 Gradio demo 与视频生成脚本但未标注速度。

## 3. 关键贡献

1. **单网络统一架构替代多网络流水线**，让自监督 NVS 的模型尺寸与算力缩放变得可预测。关键证据是同参数量下 NVS 与相机估计**双双提升**（Config C→D），说明收益来自特征共享与训练信号变干净，不是容量变多。
2. **一个能在无约束动态视频上稳定训练的公式化方法**：把动态内容当 nuisance factor（动态状态 + 0.5 dropout），而不是去建模它。这条改动的价值不在指标而在**可行性**——RayZer 官方代码在同样数据上反复发散/停滞，作者甚至修了其 DDP 梯度不同步的 bug 后仍然如此。
3. **跨数据、模型尺寸、算力的缩放行为实证**，含 compute-optimal 趋势与 $R^2\approx0.997$ 的三指标幂律拟合，并在两个更难的零样本集上重拟验证。这是自监督 NVS 线**第一次**给出这种量级的缩放分析。
4. **两条容易被忽略但很实在的实证结论**：(a) 静态数据的「量」而非「纯净度」是瓶颈——250k 静态混合打不过 2.7M 一般视频（Tab. 3）；(b) 在这个数据量级上自监督位姿打赢伪 GT 位姿监督，且总成本低一个数量级（Tab. 7）。这两条对「该不该花钱跑 SfM 打伪标签」是直接的决策输入。
5. **位姿可迁移性问题被顺带解掉了**：XFactor 曾指出 RayZer 一线学到的是位姿捷径、跨场景不可迁移。RayDer 在**不加任何可迁移性目标**的前提下追平专门为此设计的 XFactor（R@10° 0.92 vs 0.93），作者归因于随机序自回归。

## 4. 实验与证据

| 维度 | 内容 |
|---|---|
| 数据集 | 训练：SpatialVid（2.7M，主）、SpatialVid-HQ 与 SA-V（探索期）、DL3DV-10K（闭集对照）、静态混合 = RE10K + DL3DV-10K + uCO3D（约 250k）。评测（**全部零样本**）：RE10K（pixelSplat 协议）、DL3DV-10K（位姿）、LLFF、DTU、CO3D、WildRGBD、Mip-NeRF 360、Tanks & Temples |
| Baseline | 监督前馈：MVSplat(12M)、DepthSplat(354M)、GS-LRM、LVSM；视频扩散系：ViewCrafter(1.4B)、SEVA(1.3B)、Kaleido(3.1B)；自监督：RayZer、E-RayZer(246M)、XFactor |
| 指标 | NVS：PSNR / LPIPS / SSIM（拟合用 MSE、LPIPS、 $1-\mathrm{SSIM}$ ）；位姿：R@ $\alpha$ （ $\alpha\in\{10°,20°,30°\}$ ）、t@ $\alpha$ （ $\alpha\in\{0.1,0.2,0.3\}$ ），两种读出方式——RayZer 式**逐场景探针**与 XFactor 式**跨场景迁移** |
| 主要结果 | 开集零样本 Tab. 5：RayDer-L- $576^2$ （743M、自监督）在多数设置上取得 SOTA 或接近 SOTA，压过 1.3B–3.1B 的视频扩散系统；Tab. 3 数据对照 28.68（静态混合）< 29.38（SpatialVid）≈ 29.42（两者混合）；Tab. 7 自监督 28.35 vs 伪 GT 监督 LVSM 25.44 |
| 消融 | Config A→H 八步受控消融，同规模（134M–145M）、同步数（200k）、同硬件（32×H200），且在 SA-V 与 SV-HQ **两个数据集上并行做两遍** |
| 失败案例 | (a) 未观测区域渲染为模糊均值且无不确定性信号；(b) 混合静动态场景中静态几何正确但动态内容退化为时间平均；(c) DTU 上明显不如监督方法，作者归因于纯净无结构背景的物体中心设定在训练分布之外 |

### 4.1 效果与性能解析

![数据与模型规模的联合缩放（RE10K 零样本）：左图固定模型看数据、右图固定数据看模型，1% 数据下所有规模收敛到同一天花板，小数据上大模型反而不如小模型（来源：arXiv 2605.31535v1, Fig. 10）](../../assets/3d-reconstruction/2026-rayder/scaling-data-model.png)

**这篇的主结果不是某个 PSNR，而是这两张图的形状。**读法有三处：其一，**1% 数据（约 27k 视频）下四个规模全部收敛到同一条天花板**——这直接把「小数据下模型不是瓶颈」钉死了。其二，**小数据 + 大模型会过拟合到不如小模型**，所以「加参数总归有用」在这条路线上是错的。其三，**收益在 10% 之后仍在继续**，而 10% 恰好等于常用静态 NVS 数据集加总的规模——这是论文整篇论证的支点：**现有静态数据集刚好卡在收益还没吃完的位置上**。

![算力-数据联合的 compute-optimal 帕累托前沿被单条幂律很好地描述（来源：arXiv 2605.31535v1, Fig. 11）](../../assets/3d-reconstruction/2026-rayder/scaling-power-law.png)

**幂律拟合里承重的不是 $R^2$ 而是两个指数的大小关系。** $R^2\approx0.997$ 只说明函数形式选对了；有决策价值的是 $\beta>\alpha$ （MSE：0.60 vs 0.40；SSIM：0.47 vs 0.35），即**当前区间内数据的边际收益比算力更陡**。三条拟合的 $L\_\infty$ 全为正（MSE 0.0033、LPIPS 0.11、 $1-$ SSIM 0.076），论文归因于遮挡等设定的根本限制——这就是 [2.2](#22-核心原理) 说的信息论地板，**它不随缩放消失**，是这类回归式 NVS 的结构性上限。

**消融链里哪一步是承重墙**：把 Config A→H 摊开看（SA-V / SV-HQ 双份，取「有状态」列的 PSNR 与迁移式 t@0.1）：

| 配置 | 稳定 | SA-V PSNR | SA-V t@0.1 | SV-HQ PSNR | SV-HQ t@0.1 | 我的读法 |
|---|---|---|---|---|---|---|
| A 基线（RayZer-like） | 勉强 | 22.53* | 6.5* | 22.69* | 7.7* | 带星号：这是**多次换种子后挑出的没发散的运行**，本身就不是可靠基线 |
| B + 动态状态 | 稳 | 24.01 | 7.0 | 24.67 | 6.0 | 稳定性解决，但**推理依赖 GT 状态**，无状态列只有 13.42（不可用） |
| C + 状态 dropout | 稳 | 23.76 | 8.1 | 24.10 | 8.2 | 解掉推理依赖；无状态列回到 23.01/23.02，代价可接受 |
| D + 单网络合并 | 稳 | 25.33 | **16.3** | 27.49 | **19.7** | **第一承重墙**：同参数量下 t@0.1 直接翻倍，PSNR 也大涨 |
| E + 并行目标注意力 | 稳 | 25.12 | 15.6 | 26.21 | 18.2 | 纯效率步，**掉约 1 dB**换每视图算力降约 81% |
| F + 顺序自回归 | 稳 | 24.49‡ | 24.9 | 25.78‡ | 25.2 | 位姿大涨但 NVS 掉；‡ 标注**不能泛化到标准 NVS 测试设定** |
| G + **随机序**自回归 | 稳 | 26.28 | **37.2** | 29.57 | **39.1** | **第二承重墙**：把 F 的位姿收益兑现同时修好 NVS |
| H + 局部高分辨层 | 稳 | 26.87 | 40.2 | 30.23 | 42.4 | 收尾增益，patch $16^2\to4^2$ 的高频补偿 |

两条结论：**承重墙是 D（合并）与 G（随机序自回归），各自把一个指标量级性地推上去**；而 B/C 的价值不在数字上——**它们的贡献是让 A 那一列的星号消失**，即把「能不能训」从概率事件变成确定事件。E 是唯一的负向交易，只有被 F/G/H 补回来才成立，这也说明这条消融链**不能任意截断**（例如只做 D+E 就停会比 C 更差）。另外注意 A 与 B/C 的对比在**两个数据集上方向不完全一致**（SV-HQ 上 B 的 t@0.1 反而从 7.7 掉到 6.0），所以「动态状态改善位姿」这条只有在 dropout 之后（C）才在两个数据集上同向成立。

![直接在动态视频上训 RayZer 会梯度尖峰、发散或停滞（来源：arXiv 2605.31535v1, Fig. 4）](../../assets/3d-reconstruction/2026-rayder/rayzer-instability.png)

**开集对比里真正说明问题的是参数量与监督条件的错配。** Tab. 5 中 RayDer-L- $576^2$ 是 743M、纯自监督、从零单阶段训练，对手 SEVA 1.3B、Kaleido 3.1B 且都靠大规模视频扩散预训练；再加上 **RayDer 用的是自己预测的位姿，而监督基线用数据集 GT 位姿**——论文明说这让设定「strictly harder」。在这个不对等下取得多数设置 SOTA/接近 SOTA，说明**数据规模换来的泛化能力可以顶掉一部分预训练与位姿标注**。同一张表里最能体现「训练数据决定能力边界」的是 LLFF 1 视图：RayDer 17.11 vs E-RayZer 10.44 vs SEVA 14.03——极稀疏输入正是自回归训练专门优化过的区间。

**弱项与其原因是自洽的，不是随机噪声**：(a) **DTU 全面偏弱**（1 视图 16.01，落后 SEVA 类），原因是纯黑白背景、无结构的物体中心设定完全不在真实视频训练分布内，作者附了失败图并指出**相机估计在大视角变换下先崩**——即失效链条是「位姿错 → 渲染错」，不是渲染能力不足。(b) **LPIPS 相对弱于 SSIM**，直接原因是主力模型 $\lambda\_{\mathrm{perc}}=0$，**根本没训感知损失**；论文在附录 D 主动点出这一点。这两条都属于「可解释的弱」，比一个说不出原因的弱项更让人相信其余数字。

**性能与效率**：参数量 59M–743M 四档；训练侧每步 5.93–48.37 TFLOP（BS 1），最终 $576^2$ 模型 304.08 TFLOP/步；并行目标注意力使每新视图算力降约 $7\times$ （附录记 FLOPS/novel view 降约 81%）并支持 KV cache。**RayDer-B 训练约 1.2k GPU-h**，而为同一数据集打 MegaSaM 伪 GT 位姿要约 69k GPU-h——**光是准备监督信号的成本就是训练成本的五十多倍**，这是 Tab. 7 里比 +2.9 dB 更值得记的数字。**推理时延与显存我没有核到**（论文未给，仓库未标）。

**可比性说明（读上面数字前必须先读）**：

- **直接可比**：Config A–H 消融（同参数量、同 200k 步、同 32×H200、同数据集，逐步只加一个变量，且 SA-V/SV-HQ 双份互为交叉验证）；Tab. 3 三种数据配方（同 RayDer-L、同 500k 步）；Tab. 7 的 LVSM 对照（论文声明 transformer 尺寸、视图数、训练步数匹配）；Tab. 6 的 DL3DV 闭集对照（同 RayZer 设定）。
- **不可直接比**：Tab. 5 的整张表——RayDer 用自预测位姿、基线用 GT 位姿；参数量差 2–4 倍；对手多数有视频扩散预训练；Kaleido 还是在 $512^2$ 而非 $576^2$ 评测（论文脚注标出）。**这张表只能读「在更受限条件下达到可比水平」，不能读成「压过 3.1B 模型」。**
- **口径坑**：主力模型 $\lambda\_{\mathrm{perc}}=0$ 而闭集 RayDer-B 用 0.2，跨表引用 LPIPS 会串。缩放实验的模型**省掉了 WSD 衰减段**，因此其绝对指标低于同规模带衰减的最终模型，两者数字不可混用（论文声明对照内部仍公平）。
- **训练-测试泄漏已自查**：对每个评测集的每个测试视图，先用 pHash/dHash 筛，再用 DINOv3 CLS 余弦相似度收窄到 191 个候选对，**逐对人工检查，零匹配**。这一步做得比多数论文扎实，使「数据涨了才好」的结论不易被泄漏解释掉。
- **我未能验证的**：Tab. 5 的 SSIM/LPIPS 完整数值（附录 Tab. D.5/D.6 的表体在我抓到的 HTML 里被截断，只核到定性描述与 PSNR 主表）；Fig. 13 位姿误差曲线的具体数值（只核到「探针与迁移误差在每个规模上同步下降」这一定性结论及其论证：若缩放只是强化捷径，迁移误差不会跟着探针一起降）；推理速度与显存。

## 5. 局限与风险

**论文明确承认**：

- **未观测区域坍缩为低频均值**，且**模型不给任何不确定性信号**。这是回归目标的已知后果（与 RayZer、GS-LRM、LVSM 共有），可观察到观测区与未观测区之间有清晰边界。论文把「生成式或不确定性感知解码器」列为 future work。
- **混合静动态场景中动态内容不忠实**：静态几何从正确视角渲出，运动内容退化为模糊与松散插值的混合。这是把动态状态当 nuisance factor 的直接代价；真要解耦就得要多视图动态视频，那正是它想避开的稀缺数据。
- **动态状态并未与位姿解耦**（App. C.1）：把第 $j$ 帧的状态配第 $i$ 帧的位姿去渲染，位姿差大时**状态会盖过位姿**；静态相机 + 动态场景时位姿几乎不起作用，遍历状态就能重建整段视频。作者据此把它定性为「编码原图像空间残差」而非真状态表示。
- **DTU 类实验室数据失效**，根因是训练分布只有真实世界视频。
- **细节与近景物体模糊**，与 RayZer 同源。

**我推断的风险**：

- **不产出显式几何是根本性的适用范围限制，不只是「没做」**。没有点图、深度图、位姿图，也没有可导出的 mesh/Gaussian。它是一个**图像到图像**的系统，不能直接接 SLAM/建图/机器人下游。想拿它当几何基础模型用需要额外加头并重训。
- **位姿质量的度量方式偏间接**。R@ $\alpha$ /t@ $\alpha$ 是通过**探针**（从冻结特征回归 GT 位姿）与**跨场景迁移**读出的，不是直接的 ATE/RPE。探针能读出的信息量与位姿本身可用性之间有间隙——探针好只说明信息在特征里，不等于模型输出的位姿数值可直接当轨迹用。**本仓的 ATE 系数字与这篇的位姿指不可互换。**
- **状态 dropout 率 0.5 与状态维度 256 全程未做敏感性分析**，两个都是写死的。dropout 太低会保留推理依赖、太高可能退回不稳定，这条边界没有数据。
- **幂律外推没有验证**。拟合区间内 $R^2$ 高不保证再放大一个数量级仍成立，尤其 $L\_\infty$ 的估计对前沿点分布敏感。
- **训练数据的动态比例是隐含超参**。SpatialVid 与 SA-V 的动态程度不同，论文用「两个数据集并行验证」证明结论稳健，但没给「动态帧占比多高时开始退化」的曲线。对想换自有视频数据的人来说，这是最缺的一条实用信息。

**工程落地风险**：

- **训练门槛高**：最终模型 128 × H200 跑 650k 步（500k + 100k + 50k）。这不是小实验室能复现的规模；能复现的是**小规模消融**（32 卡 200k 步一档）。
- **数据管线是隐性成本**：需要把 2.7M 视频转成 H.264 6fps 并打成 WebDataset shard，仓库不提供这套脚本。论文明说不能用「抽帧成图片」的老办法，这意味着数据准备本身要重写。
- **仓库训练码是「最小实现」而非论文配方**（见[第 7 节](#7-复现判断)）。

**许可证 / 数据风险（这条要单独重视）**：

- **仓库与权重均为 LMU/CompVis 自定义「个人与科研非商用研究」许可**（SPDX: `LicenseRef-LMU-CompVis-NC-Research-1.0`），**明确把商业研究也排除在外**（原文：`no rights of use for any commercial purposes (including commercial research) are granted`）。这比 Apache-2.0、也比 CC BY-NC 更需要注意——后者至少不特别点出商业研究。商用须单独联系 `license.compvis@ifi.lmu.de` 逐案审批。
- **GitHub API 报 NOASSERTION**，HuggingFace 报 `license: other` / `compvis-research-license`。**只看徽章或 API 的 spdx_id 会完全误判**，必须打开 LICENSE.md。
- 许可证还有**署名与传染性义务**：不得移除版权声明、分发（含衍生作品）须附指定格式的归属声明、且**必须让下游接收方先同意等效义务才能给他访问**（§3.5），发表论文须引用（§3.6）。这几条对把它塞进内部平台的做法不友好。
- 训练数据侧：SpatialVid、SA-V 各有自身许可（论文附录 H 列了数据集许可）。作者选 SA-V 的理由之一正是「许可清晰」。

## 方法谱系

- 基于：[VGGT](2025-vggt.md)（帧内/全局注意力因子化直接取自它；论文的整篇论证也类比 VGG-SfM→VGGT 的「用单 transformer 换掉分立组件从而换到可缩放性」）
- 任务前身：[NeRF](2020-nerf.md)、[3D Gaussian Splatting](2023-3dgs.md)（逐场景优化式 NVS，RayDer 属于把这类成本前馈摊销的路线）
- 同类前馈可渲染表示：[4D-LRM](2025-4d-lrm.md)（同为前馈式 NVS，但它做动态 4D 且用位姿监督；RayDer 明确不做 4D）
- 位姿参数化的近亲：[π³](2026-pi3.md)（RayDer 逐点预测绝对位姿、不用 canonical view，论文自述 similar to $\pi^3$ ）
- 相反方向的同期工作：[R³](2026-r3.md)（把位姿从绝对推向成对相对；RayDer 反过来放弃 canonical view 走绝对逐点，两篇给出相反的工程判断，见[第 6 节](#6-与相似方法对比)）

**谱系缺口（本仓尚无这些 slug，故只在正文提及）**：**RayZer**（ICCV 2025，本方法的直接前身，全文对照基线）、**LVSM**（潜渲染式前馈 NVS，RayZer 与本文的架构起点，也是 Tab. 7 的监督对照）、**XFactor**（位姿可迁移性的提出者与 Tab. 4 对照）、**E-RayZer**（Tab. 5 的自监督对照）、**SEVA / Kaleido / ViewCrafter**（视频扩散系 NVS 对照）、**HDiT**（block 设计与局部高分辨层来源）、**MegaSaM**（Tab. 7 里打伪 GT 位姿的 SfM 系统）。其中 **RayZer 与 LVSM 是这条线的承重节点，建议优先补**——没有它们，本仓「自监督 NVS」这一支缺起点。

## 6. 与相似方法对比

| 方法 | 位姿来源 | 输出形式 | 训练数据要求 | 网络结构 | 与 RayDer 的核心差异 |
|---|---|---|---|---|---|
| **RayDer** | 自学（无位姿标注） | 合成图像（latent 场景表示，无显式几何） | **无约束视频，允许动态** | 单 transformer（双模式） | — |
| RayZer（本仓缺 slug） | 自学 | 合成图像 | **必须静态场景视频** + 课程 | 三个 ViT | RayDer 合并网络、加动态状态、去课程；RayZer 在动态视频上反复发散 |
| LVSM（本仓缺 slug） | **外部 GT / 伪 GT** | 合成图像 | 带位姿多视图 | 单 decoder-only | 需要位姿标注；Tab. 7 同设定下用 MegaSaM 伪标签训反而落后 2.9 dB |
| [4D-LRM](2025-4d-lrm.md) | 外部 GT | **4D 高斯（显式可渲染表示）** | 带位姿 4D 数据（Objaverse4D） | 单 transformer | 目标任务就是动态 4D 重建；RayDer 刻意不重建动态，只借它当监督 |
| [VGGT](2025-vggt.md) | **回归输出**（有位姿监督） | 点图 + 位姿 + 深度（显式几何） | 大量 3D 标注数据 | 单 transformer（多任务） | 任务不同：VGGT 产几何、RayDer 产像素；RayDer 借用其注意力因子化，但不用任何 3D 监督 |
| [π³](2026-pi3.md) | 回归输出（有监督） | 显式几何，无 canonical 帧 | 3D 标注 | 单 transformer | RayDer 借其「逐点预测绝对位姿、不设 canonical view」的做法，但监督信号完全不同（像素 vs 几何） |
| [R³](2026-r3.md) | 回归输出（有监督） | 成对相对位姿 + 置信度 | 3D 标注（15 个公开集） | 冻结 DA3 + 薄头 | **判断相反**：R³ 认为绝对位姿是长序列的病根、要改成相对边；RayDer 认为逐点绝对更稳、把 canonical view 去掉就够 |

三条最值得记住的差异：

- **对 RayZer：改的是系统而非表示。**两者的表示（latent 场景 + Plücker 射线条件 + 像素损失）几乎一样，差别全在系统层：三网络→一网络、加动态状态、随机序自回归、去课程、位姿去 canonical view。**收益也相应地落在「能训 + 能缩放」而不是「表示更强」上。**
- **对 R³：同期给出了方向相反的位姿工程判断，且两篇场景不同因而可能都对。** R³ 的痛点是**长序列流式**下绝对位姿的平移随轨迹无界增长、跑出训练分布，所以要改成相对边；RayDer 的场景是**8 帧短片段的 NVS**，轨迹长度根本不是问题，它的痛点是训练稳定性与捷径，所以逐点绝对位姿反而更稳。**这条对照的价值在于说明「绝对 vs 相对」不存在普适答案，取决于序列长度尺度。**（**我的推断**，两篇互不引用。）
- **对整条几何基础模型线（VGGT / π³ / R³ / AMB3R / Glob3R）：任务不可比。** 那条线的产品是**几何**（点图、位姿、深度），评测是 ATE/RPE/Acc/Comp；RayDer 的产品是**像素**，评测是 PSNR/LPIPS/SSIM。RayDer 的位姿只有探针与迁移两种间接读出。**把它放进本仓的几何精度对比表会是一个类别错误**——它该进的是 NVS 对比（见[第 8 节](#8-后续动作)）。

## 7. 复现判断

- Git 地址：<https://github.com/CompVis/rayder>
- **是否开源：是。**代码 + 权重均已发布（54 stars，最近推送 2026-06-18）。
- **是否开源训练：`true`，但这是一个需要解释的 `true`。**判据是文件树而非 README：
  - README 明写 `This is a minimal, self-contained PyTorch re-implementation of RayDer (covering inference, training code coming soon)`；
  - **但仓库根目录实际已有 `train.py`（约 21 KB）**，内容是完整可运行的训练入口：DDP + `RayDerTrainingWrapper`（相机估计全片段 → 按 `target_mode` 切输入/目标 → 像素 MSE）、`--dynamic-state-dropout`（默认 0.5）、`--target-mode {next,heldout}`（对应自回归与留出划分）、warmup + linear/cosine 调度、梯度裁剪、checkpoint、wandb；
  - 配套 `rayder/data.py`（232 行）提供 `SmolVideoLoader`（WebDataset + PyAV 视频解码、帧抖动），即数据侧也齐了。
  - 仓库非 docs 文件共 10 个 blob（`train.py`、`app.py`、`generate_video.py`、`requirements.txt`、`README.md`、`LICENSE.md`、`.gitignore`、`rayder/{__init__,model,data}.py`），**不是 README 空壳仓库**。
  - **按本仓规则（查文件树、不信 README 措辞）定为 `true`。**这是本仓遇到的第一个**反向**案例：以往的坑是 README 声称有训练码而文件树没有，这次是 README 说没有而文件树有。
- **但「有训练码」≠「能复现论文数字」，差距具体在**：`train.py` 自称 minimal，缺论文配方的三样东西——(a) **WSD 调度的 stable/decay 三段结构**（脚本只有 linear/cosine）；(b) **感知损失 $\lambda\_{\mathrm{perc}}$ 项**（脚本损失只有 `F.mse_loss`）；(c) **$576^2$ 微调阶段与 650k 步的三段训练流程**。此外脚本默认值是小规模调试档（`--size 128 --num-frames 6 --batch-size 4 --model B`），默认数据路径还是作者内网的 DL3DV shard。**评测代码未发布**，Tab. 5 那套多数据集多设置协议要自建。
- 权重可用性：HuggingFace `CompVis/rayder`，`rayder_l.pt`（256²）与 `rayder_l_576.pt`（576²），**非 gated**，可经 `torch.hub` 自动下载。**XS/S/B 未发布**（README：其他变体与许可「available upon request」），所以**缩放曲线无法用官方权重复核**。
- 数据可获得性：SpatialVid / SA-V / DL3DV-10K 全部公开，**但仓库不分发数据也不提供 shard 制作脚本**。需自行转 H.264 6 fps 并打成 WebDataset shard——论文明说不能用抽帧成图片的老办法，这部分要自己写。
- 预计环境成本：**推理单卡可跑**（743M，`rayder/model.py` 单文件自包含，依赖只有 torch/torchvision/einops/jaxtyping）。**训练则分档**：论文最终模型 128 × H200 × 650k 步（不可复现档）；消融档 32 × H200 × 200k 步（大实验室档）；仓库默认配置的小规模验证（单机可跑，但不产出论文级结果）。
- **许可证是最大的落地障碍，比代码缺失更硬**：LMU/CompVis 非商用研究许可**排除商业研究**，且有署名与下游传染义务。学术复现无碍，任何公司内部用途都需先审批。
- 复现难度评估：**推理 = 低；小规模训练验证 = 中；论文数字精确复现 = 不可行**（缺 XS/S/B 权重、缺评测码、缺完整训练配方、算力量级 128 卡）。
- 最小复现路径：
  1. `pip install -r requirements.txt`，跑 `python app.py`（Gradio）或 `python generate_video.py --image_dir <dir>`，确认推理链通。
  2. 用自采的 6–8 张同场景照片调 `predict_cameras` 与 `predict_views`，**重点验两个 README 断言**：训练用 8 视图但外推更多视图是否真的可用、输出视图数任意是否成立。
  3. **专门构造未观测区域与动态物体两类输入**，复核 §4.6 的两个失效模式——这是判断「能不能用在你的场景」最快的一步，不需要训练。
  4. 拿一小批自有视频打成 shard，用 `train.py --model XS --size 128` 小步数跑通数据→模型→损失→反传，验证训练侧可用性。
  5. 若要研究动态状态机制：复现 App. C.1 的**状态移植矩阵**（渲染所有 $(\mathbf{p}\_i,\mathbf{s}\_j)$ 组合），这是性价比最高的机制级实验，单卡可做。
  6. 想验缩放结论则需自己训 XS/S 两档 × 两个数据比例，32 卡起步——**这是唯一需要大算力的一步，且它是这篇最核心的主张**。
- **是否值得复现：推理值得（成本极低、能直接判断可用性），训练侧只在做自监督 NVS 研究时值得。**若目标是拿几何（点图/位姿/深度）供下游用，**这篇不是候选**——它不产出显式几何。许可证也使它不适合作为商用管线的组件。

## 8. 后续动作

- [x] 创建 RayDer 单篇论文分析
- [ ] **补谱系承重节点：RayZer（ICCV 2025）与 LVSM**——本仓「自监督 NVS」这一支目前没有起点，RayDer 的所有对照都悬空
- [ ] **纳入 `comparisons/3d-reconstruction/scene-representation-paradigms.md`**：该文件已有「第四种范式：前馈式可渲染表示回归（4D-LRM）」一节，RayDer 属同一范式但**监督条件相反**（4D-LRM 要位姿标注、RayDer 自学位姿），且它给出了这条范式**唯一的缩放律实证**。建议在该节下增设「自监督分支」小节，把「位姿标注是否必需」作为该范式的第二个划分轴
- [ ] 不要放进 `visual-geometry-foundation-models.md` 或流式对比：任务与指标都不可比（详见[第 6 节](#6-与相似方法对比)末条）
- [ ] 向 `comparisons/3d-reconstruction/insights.md` §1 补一条：**一致性的强制位置除表示层/优化层外还有「渲染目标层」**，其地板性质从空间尺度（体素边长）变为信息论（未观测区域的条件均值），且**不随缩放消失**（有 $L\_\infty>0$ 的量化支撑）
- [ ] 考虑向 insights 增补一条独立判断：**「伪标签监督 vs 自监督」的成本-效果对照**——Tab. 7 是本仓目前唯一一处把「打伪 GT 的算力」与「训模型的算力」放在一起比的证据（69k vs 1.2k GPU-h，且自监督还更好）
- [ ] 跟踪仓库：等官方补齐完整训练配方（WSD 三段、 $\lambda\_{\mathrm{perc}}$ 、 $576^2$ 阶段）与评测码，以及 XS/S/B 权重发布；届时回填 4.1 未核到的 SSIM/LPIPS 表体与位姿曲线数值

## Sources

- Paper: <https://arxiv.org/abs/2605.31535>
- arXiv HTML v1: <https://arxiv.org/html/2605.31535v1>
- Project page: <https://compvis.github.io/rayder>
- GitHub: <https://github.com/CompVis/rayder>
- README: <https://raw.githubusercontent.com/CompVis/rayder/main/README.md>
- LICENSE: <https://raw.githubusercontent.com/CompVis/rayder/main/LICENSE.md>
- 训练脚本: <https://raw.githubusercontent.com/CompVis/rayder/main/train.py>
- 视频 loader: <https://raw.githubusercontent.com/CompVis/rayder/main/rayder/data.py>
- HuggingFace 权重: <https://huggingface.co/CompVis/rayder>
