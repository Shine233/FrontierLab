---
type: paper-analysis
title: "World4Drive: End-to-End Autonomous Driving via Intention-aware Physical Latent World Model"
short_name: "World4Drive"
year: 2025
venue: "ICCV 2025"
arxiv: "2507.00603"
paper_url: "https://arxiv.org/abs/2507.00603"
pdf_url: "https://arxiv.org/pdf/2507.00603"
code: "https://github.com/ucaszyp/World4Drive"
github: "https://github.com/ucaszyp/World4Drive"
open_source: true
license: "Apache-2.0"
training_open_source: "true"
oss_last_checked: 2026-08-03  # 2026-08-03 复核：ucaszyp/World4Drive，默认分支 master（非 main），Apache-2.0，101 stars，最后 push 2025-12-31，450 blobs，docs/train_eval.md 提供完整训练与评测流程。注意该文档仍写「Train VAD with 8 GPUs」并引用 projects/configs/VAD/VAD_base.py，即从 VAD 代码库改造而来未完全改名，复现时需自行核对配置路径。venue 由 arXiv Comments 确认为 ICCV 2025
direction: [world-models]
method_family: [latent-world-model, intention-aware-planning, perception-annotation-free, vision-foundation-model-prior, multi-modal-trajectory]
tasks: [end-to-end-planning, world-modeling, trajectory-selection]
datasets: [nuScenes, NAVSIM, OpenScene]
metrics: [L2-displacement-error, collision-rate, PDMS, NC, DAC, TTC, Comf, EP]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [University of Chinese Academy of Sciences, Institute of Automation CAS]
key_idea: "不做显式感知标注，也不像 LAW 那样直接把相机特征当世界潜表示：先用视觉基础模型给潜表示注入物理先验（Metric3D v2 的度量深度前投影成 3D 位置图做位置编码 + Grounded-SAM 伪语义标签做辅助监督），再让世界模型在 K 个驾驶意图下分别想象未来潜表示，用「预测潜表示与真实未来潜表示的特征距离」自监督地选出最合理的那条轨迹。世界模型从「生成器」变成了「多模态轨迹的评分器」。"
supersedes: []
builds_on: []
prerequisites: [basics-deep-learning#attention, basics-deep-learning#vit, basics-deep-learning#training-paradigms, basics-3d-geometry#camera-model, basics-3d-geometry#point-map]
updated: 2026-08-03
---

# World4Drive: End-to-End Autonomous Driving via Intention-aware Physical Latent World Model

<!--SECTION:prereq-->

## 前置知识

读这篇之前，下面几件事最好先有概念。仓库里已有的基础页可以直接跳：

- [相机模型](../../learning/basics-3d-geometry.md#camera-model)：本文 3D 空间编码要把像素 $(u,v)$ 配上深度反投影成 3D 点，用的就是最基础的针孔内参逆变换。
- [深度图 vs 点图](../../learning/basics-3d-geometry.md#point-map)：本文的「3D 位置图」 $P_t$ 本质就是一张 per-pixel 的点图，只不过它不是最终输出，而是拿去做位置编码的中间量。
- [注意力机制](../../learning/basics-deep-learning.md#attention)：全文五个核心公式里四个是 self-attention 或 cross-attention。
- [ViT](../../learning/basics-deep-learning.md#vit)：理解「可学 query + cross-attention 当解码器」这套范式的来源。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：本文的卖点是自监督，需要知道自监督与监督的分界在哪。

下面这些概念仓库里没有独立页，这里内联讲清，不必外跳：

**端到端自动驾驶（end-to-end autonomous driving）**：传统自动驾驶栈是「感知 → 预测 → 规划 → 控制」四段流水线，每段独立训练、独立标注。端到端把它们合成一个可微网络，从原始传感器数据（本文是 6 路环视 RGB）直接输出规划轨迹。好处是全局最优、误差不逐段累积；代价是可解释性差，而且大多数端到端方法仍然在中间层用感知监督来「教」网络看懂场景。

**感知标注（perception annotation）**：3D 检测框、HD 地图、占据栅格这类需要人工（或激光雷达 + 人工校验）标出来的中间监督信号。成本极高，是端到端方法规模化的主要瓶颈。UniAD / VAD / SparseDrive 都依赖它。本文的核心卖点就是**完全不用**这类标注——注意这里有个微妙之处：它用了 Grounded-SAM 产的**伪**语义标签，那是模型自动产的、不需要人标，所以仍算「perception annotation-free」，但严格说不算「无任何监督」。

**BEV（bird's-eye view）表示**：把多视图图像特征投影到俯视网格上，得到一张自车周围的鸟瞰图特征。BEVFormer 一系的主流做法。本文**不走 BEV**，世界潜表示始终保持在每个相机视图的 $h\times w$ 特征图上（形状 $M\times h\times w\times D$ ），只是通过 3D 位置编码把空间信息注入进去。这是个值得注意的选择：省掉了 BEV 投影的算力和分辨率损失，但也放弃了 BEV 天然的多视图对齐能力。

**开环（open-loop）vs 闭环（closed-loop）评测**：开环是把模型放在数据集的真实历史轨迹上，让它预测未来几秒的轨迹，再和人类专家轨迹比距离——模型的输出不会影响后续输入。闭环是让模型的输出真的驱动车辆，环境随之演化。开环便宜但有严重的分布偏移与「抄近路」问题（BEV-Planner 那篇证明了光靠 ego status 就能在开环刷高分），闭环更接近真实但通常需要仿真器。本文两个都跑：nuScenes 是开环，NAVSIM 是闭环。

**L2 位移误差与碰撞率（CR）**：nuScenes 开环的两个标准指标。L2 是预测轨迹路点与专家轨迹对应路点的欧氏距离（单位米），按 1s/2s/3s 分别报再取平均；碰撞率是把预测轨迹上的自车框与场景中其他物体做碰撞检测，统计发生碰撞的帧占比（单位 %）。两者**不是同向的**——轨迹越贴近专家不代表越安全，本文的实验里多处出现「L2 略涨、碰撞率大降」的情况，这是理解全文实验的关键。

**PDMS（PDM Score）**：NAVSIM 的综合闭环分，由五项加权算出：NC（no at-fault collision，无过错碰撞）、DAC（drivable area compliance，可行驶区域合规）、TTC（time-to-collision，碰撞时间余量）、Comf.（comfort，舒适度）、EP（ego progress，自车进度）。比单一 L2 更全面，也更难靠拟合专家轨迹刷分。

**多模态轨迹（multi-modal trajectory）**：同一个场景下人类的合理开法不唯一——路口既可以左转也可以直行，前方有车既可以减速跟车也可以变道超车。「多模态」指模型输出多条候选轨迹而不是一条，再由某个机制挑一条。本文的 $K=6$ 就是每个驾驶命令下输出 6 条候选。

**轨迹词表（trajectory vocabulary）**：VADv2 提出的做法——把训练集里所有专家轨迹聚成一个固定的、离散的轨迹集合（本文 $N=8192$ 条），规划问题从「回归连续轨迹」变成「在词表里分类/打分」。本文对词表做了一步 k-means，只取端点聚类中心当「意图点」，用来初始化意图 query。

**cross-attention query 机制**：Transformer 解码器里的一种范式——用一组（往往随机初始化、可学习的）query 向量去 attend 一堆特征（key/value），把分散的特征聚合成固定数量的输出 token。DETR 系检测器的 object query、BEVFormer 的 BEV query 都是这个套路。本文的 $Q\_{ego}$、 $Q\_{future}$ 都是这类可学 query，而 $\hat{F}\_{t-1}$ 被当 key/value 用——**保留上一帧真实特征而不是用随机 query**，是本文相对 LAW 的一个具体改动。

**度量深度（metric depth）**：单目深度估计通常只能给出相对深度（有尺度不确定性，见 [尺度不确定性](../../learning/basics-3d-geometry.md#scale-ambiguity)）。度量深度模型（如 Metric3D v2）经过跨数据集训练 + 内参归一化，能直接输出以米为单位的绝对深度。这对本文至关重要——反投影出的 3D 位置必须在真实 ego 坐标系的米制尺度上，位置编码才有物理意义。

**开放词表分割（open-vocabulary segmentation）**：给一段文本 prompt（如 "car. pedestrian. road."）就能分割出对应区域，不受固定类别表限制。Grounded-SAM = Grounding DINO（文本 → 2D 框）+ SAM（框 → 掩码）。本文用它产伪语义标签，好处是不需要人工标注、类别可按需指定。

**focal loss**：为类别极不平衡的分类设计的损失，在标准交叉熵前乘一个 $(1-p_t)^\gamma$ 因子，压低已经分对的容易样本的权重。本文用它做 K 选 1 的模态分类——6 个模态里只有 1 个是正样本，属于典型的不平衡分类。

<!--SECTION:conclusion-->

## 结论先行

1. **【证据】最重要的设计不是「世界模型」而是「世界模型当评分器」。** 世界模型在这里不生成像素、不生成占据栅格，它只做一件事：在 $K=6$ 个驾驶意图下各想象一份未来潜表示，然后训练时拿真实未来潜表示当裁判，选出距离最小的那一个模态，它对应的轨迹就是输出。世界模型从生成器退化成了排序器——但正因为退化了，它才能在没有任何感知标注的情况下端到端训起来。

2. **【证据】train/test 存在结构性不对称，这是理解全文的钥匙。** 训练时选模态靠「预测潜 vs 真实未来潜」的 MSE 距离，推理时拿不到真实未来潜，改由一个 ScoreNet 直接从预测潜里回归分数、取 argmax。ScoreNet 用 focal loss 对齐训练时的选择结果，本质是把「有裁判时的选择能力」蒸馏进一个「无裁判时也能用」的分类头。论文没有单独消融过这个蒸馏的保真度，这是我认为最需要补的实验（见第 5 节）。

3. **【证据】与 LAW 的本质差别在于「世界潜表示里有什么」。** LAW 直接把相机 backbone 特征当世界潜表示，缺空间与语义。本文往里注入两类视觉基础模型先验：Metric3D v2 giant 的度量深度**前投影**成 3D 位置图做正弦位置编码（公式 3），Grounded-SAM 的伪语义标签做交叉熵辅助监督（公式 2）。再加时序聚合时保留上一帧真实特征 $\hat{F}_{t-1}$ 当 key/value 而不是用随机 query（公式 4）。三个改动都不新奇，但组合起来把收敛速度拉快 3.75 倍。

4. **【证据】nuScenes 开环：碰撞率 0.16% 是全表最低，L2 0.50m 在免标注方法里最好，但对比有明显折扣。** 相比 LAW perception-free（0.61 / 0.30）L2 降 18.0%、碰撞降 46.7%；相比 LAW perception-based（0.49 / 0.19）L2 只差不到 2% 而碰撞更好。**折扣项**：LAW 用 Swin-Tiny backbone、本文用 ResNet-50，且 LAW 未开源、这两组 LAW 数字都是本文作者自行复现的。

5. **【证据】NAVSIM 闭环 PDMS 85.1，超过所有需要感知标注的方法——除了 DiffusionDrive 的 88.1。** 差 3.0 分，而且 DiffusionDrive 多了一路 lidar 输入。论文正文明确写了这个例外，没有藏。本文赢在 DAC（94.3 vs LAW 93.3）和 EP（79.9 vs 78.8），即可行驶区域理解和推进效率，这与「注入空间先验」的叙事对得上。

6. **【推断】Table 3 的关键结论不是「每个组件都涨」，而是「意图必须配世界模型才有用」。** ID 5（有深度、有语义、有意图、**无**世界模型）L2 0.61 / 碰撞 0.36，比 ID 1 的 LAW 基线（0.61 / 0.30）**更差**。这说明多模态候选本身不带来收益，收益全在「有没有一个东西能给候选排序」。这是本文最扎实的一条消融。

7. **【推断】但 4→6 那一步被论文说过头了。** ID 4（无意图）L2 0.49 / 碰撞 0.26，ID 6（完整）L2 0.50 / 碰撞 0.16。论文写「substantially improves planning quality」，实际是**用 0.01m 的 L2 换 0.10 个百分点的碰撞率**，是取舍而非全面提升。同样地，Table 4 里论文写「consistently outperforms LAW across almost all environmental scenarios」，但夜间 L2 是 0.76 vs LAW 的 0.67，明确更差，而且夜间恰恰是最难的场景。

8. **【推断】方法的天花板受限于两个外部大模型，这是论文完全没讨论的成本项。** Metric3D v2 giant 和 Grounded-SAM 都不是小模型。语义分支只在训练时用（伪标签当监督目标，推理时不需要），但**深度分支的 3D 位置编码在推理时也需要**——这意味着部署时链路上挂着一个 giant 级深度模型。论文的 3.75× 收敛加速是按 epoch 数算的，没算单 epoch 的额外开销，也没报端到端延迟。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

### 1.1 出发点：端到端规划的标注成本困局

端到端自动驾驶把「感知 → 预测 → 规划」压成一个可微网络，理论上应该省掉中间标注。但现实是反过来的：UniAD、VAD、SparseDrive 这些代表性工作虽然结构上端到端，训练时仍然需要 3D 检测框、HD 地图这类感知标注来监督中间层——不这么做，网络学不到「场景里有什么」，规划头就只能拟合专家轨迹的统计规律。近两年更极端的一支（DriveVLM、TOKEN、DriveLM）还额外要 QA 标注。

标注是规模化的硬瓶颈。3D 框和 HD 地图的成本比图像高一到两个数量级，而端到端方法要靠数据量吃饭。所以问题变成：**能不能只用原始图像、不要任何人工感知标注，仍然让网络理解场景并做出合理规划？**

### 1.2 前一代答案（LAW）与它的两个缺口

LAW（ICLR 2025）给了一个漂亮的答案：**潜世界模型 + 时序自监督**。它从原始图像抽一组潜特征当「世界潜表示」，用当前潜表示和动作去预测下一时刻的潜表示，再拿下一帧真实抽出来的潜表示当监督目标。整条链路只需要图像序列和专家轨迹，不需要任何标注。这个自监督信号迫使潜表示编码「场景会怎么演化」，间接就学到了场景理解。

但 LAW 有两个缺口，本文的整篇工作都是在补这两个缺口：

**缺口一：潜表示是「单模态」的，只有一份。** 一个场景对应一份潜表示、一条轨迹。但驾驶意图本质上是不确定的——路口可以左转也可以直行。用一份潜表示去承载多种可能，结果是往所有可能的平均值上塌陷。

**缺口二：潜表示直接来自相机特征，缺空间和语义。** LAW 的世界潜表示就是 backbone 出来的图像特征（经随机 query 聚合）。图像特征里有纹理有语义相关性，但没有「这个像素在自车前方多少米」这样的显式几何，也没有「这块区域是行人还是路面」这样的显式类别。让网络自己从时序自监督里悟出这些，收敛极慢——Figure 1 里 LAW 的曲线震荡剧烈、24 个 epoch 都没稳定收敛。

![Figure 1 收敛曲线对比](../../assets/world-models/2025-world4drive/convergence.png)

*图：nuScenes 上 World4Drive（橙色实线）与 LAW（灰色虚线）的收敛曲线对比。横轴是训练 epoch（相同 iteration 数），纵轴是归一化性能（本文最低 L2 误差与各 epoch L2 误差之比）。World4Drive 第 2 个 epoch 就到 ~83%，第 9 个 epoch 到 100% 峰值；LAW 一路剧烈震荡（第 8、16 epoch 附近两次掉到 50-55%），到第 19 epoch 才追平 World4Drive 第 4-5 epoch 的水平，峰值也只到 ~87%。论文由此宣称 3.75× 更快收敛、1.18× 更高峰值性能。来源：arXiv 2507.00603, World4Drive: End-to-End Autonomous Driving via Intention-aware Physical Latent World Model（Figure 1）*

这张图值得多看两眼：LAW 曲线那种「涨—崩—涨—崩」的形状，是纯时序自监督缺少稳定归纳偏置的典型症状。潜表示的语义没被锚定住，训练过程中它可以漂到任何能预测下一帧的表示上去，而能预测下一帧的表示不一定利于规划。本文注入的空间-语义先验，作用就是把这个漂移锚住。

### 1.3 本文的问题陈述

概括成一句话：**如何在不使用人工感知标注的前提下，构建一个信息量足够的驾驶世界模型，使它既能表达多模态驾驶意图、又能理解物理世界的空间与语义结构，从而支撑端到端规划。**

拆成两个子问题，正好对应方法的两个模块：

| 子问题 | 本文的答案 | 对应模块 |
|---|---|---|
| 世界潜表示里该有什么信息？ | 从视觉基础模型借空间（度量深度 → 3D 位置编码）与语义（开放词表分割 → 伪标签监督）先验，再叠时序聚合 | Driving World Encoding（3.2 节） |
| 多条候选轨迹该怎么选？ | 让世界模型在每个意图下想象未来，用「想象 vs 真实」的距离当评分依据，蒸馏进一个推理时可用的 ScoreNet | Intention-aware World Model（3.3 节） |

### 1.4 为什么这个思路值得看

本文有一个我认为被低估的观念转变：**世界模型的价值不必来自它的生成质量，可以来自它的判别能力。**

驾驶世界模型的主流做法是往生成方向卷——DriveDreamer、Vista、GAIA-1、Epona 都在追求生成更长更真、更可控的视频。生成路线有个绕不开的效率问题：为了规划一条 3 秒的轨迹，你要先渲染出一段未来视频，绝大部分算力花在了与决策无关的像素细节上。

本文换了个角度：既然只是要给候选轨迹排序，那「想象」根本不需要可视化。在潜空间里算一个 MSE 距离就够了， $K=6$ 个模态并行做一次 cross-attention 就完事。这条路在算力上比生成路线便宜一到两个数量级，代价是失去了可解释性和可视化能力（论文自己在 Figure 5 的图注里承认：因为不预测显式感知结果，可视化时只能拿 ground truth 标注凑）。

这是一个清晰的取舍，而不是全面的进步。取舍在哪值得后面详细展开（第 6 节会把它和 Epona、GeoDrive 拉开对比）。

<!--SECTION:overview-->

## 2. 方法概览

一句话：**6 路环视图 + 一个固定轨迹词表进去，K 条候选轨迹和一份被选中的轨迹出来；中间的世界模型在潜空间里为每条候选各想象一份未来，谁想象得最接近真实未来，谁就被选中。**

整个系统只有两个模块，紧耦合：

**模块一：Driving World Encoding（3.2 节）** —— 造两样东西。
- 从轨迹词表里造 **意图 query** $Q_{plan}$：词表端点做 k-means 得每个命令下 $K=6$ 个意图点，编码成 query，和随机初始化的 ego query 相加后过 self-attention。
- 从图像里造 **世界潜表示** $L_t$：backbone 出图像特征，叠上 Metric3D v2 深度反投影得到的 3D 位置编码，用 Grounded-SAM 伪标签做语义辅助监督，再与上一帧特征做 cross-attention 聚合时序。

**模块二：Intention-aware World Model（3.3 节）** —— 做三件事。
- 让 $Q\_{plan}$ 去 attend 世界潜表示 $L\_t$，解出 $K$ 条候选轨迹 $T$，再编码成动作 token $A$。
- 把 $A$ 和 $L\_t$ 拼起来，用一组随机初始化的 $Q\_{future}$ 做多层 cross-attention，预测出 $K$ 份未来潜表示 $L\_{t+n}$。
- **World Model Selector**：训练时逐模态算 $L\_{t+n}$ 与真实未来潜 $\hat{L}\_{t+n}$ 的 MSE，最小的那个模态 $j$ 被选中——它的距离当重建损失，它的轨迹 $T^j$ 当最终输出；同时训一个 ScoreNet 用 focal loss 对齐索引 $j$，供推理时独立使用。

「不需要感知标注」这个性质，是这两个模块耦合的结果：模块二的自监督重建损失提供了学习信号，模块一注入的先验让这个信号高效可用。

<!--SECTION:arch-->

### 2.1 架构解析

![Figure 2 World4Drive 总体流程](../../assets/world-models/2025-world4drive/architecture.png)

*图：World4Drive 总体流程。左侧 Physical Latent Encoder（Context Encoder + Temporal Aggregation）从当前帧 $I\_t$ 抽世界潜表示 $L\_t$；上方 Intention Encoder 从轨迹词表 $V$ 与 ego query $Q\_{ego}$ 抽意图 query $Q\_{plan}$；Planning Decoder Head 输出 K 条候选轨迹 $T$；World Model Dreamer 预测未来潜 $L\_{t+n}$，与从未来帧 $\hat{I}\_{t+n}$ 抽出并 detach 的真实潜 $\hat{L}\_{t+n}$ 送入 World Model Selector 算 $\mathcal{L}\_{recon}$，选出的轨迹 $T^j$ 与专家轨迹 $\hat{T}$ 算 $\mathcal{L}\_{traj}$。来源：arXiv 2507.00603, World4Drive: End-to-End Autonomous Driving via Intention-aware Physical Latent World Model（Figure 2）*

#### 2.1.1 模块分解表

| 模块 | 输入 | 输出（形状） | 内部结构 | 训练时/推理时 |
|---|---|---|---|---|
| Intention Encoder | 轨迹词表 $V \in \mathbb{R}^{N\times S\times 2}$，随机初始化 $Q\_{ego}$ | $Q\_{plan}$ | 端点 k-means 得意图点 $P\_I \in \mathbb{R}^{3\times K\times 2}$ → 正弦位置编码得 $Q\_I$ → 与 $Q\_{ego}$ 相加 → 一层 self-attention | 都用 |
| Image Backbone | 6 路环视图 $I\_t \in \mathbb{R}^{M\times H\times W\times 3}$ | $F\_t \in \mathbb{R}^{M\times h\times w\times D}$ | ResNet-50（nuScenes）/ ResNet-34（NAVSIM） | 都用 |
| Metric Depth Model | $I\_t$ | $D\_t \in \mathbb{R}^{M\times h\times w}$ | Metric3D v2 giant，冻结 | **都用** |
| 3D Spatial Encoding | $D\_t$ + 相机内参 | $E\_t \in \mathbb{R}^{M\times h\times w\times D}$ | 逐像素前投影得 3D 位置图 $P\_t \in \mathbb{R}^{M\times h\times w\times 3}$ → 正弦编码 SPE → 可学 MLP | 都用 |
| Semantic Head | $F\_t$ | 语义预测（对齐伪标签） | 轻量分割头，监督目标是 Grounded-SAM 产的 $S\_t \in \mathbb{R}^{H\times W\times C}$ | **仅训练时** |
| Temporal Aggregation | $\hat{F}\_t = F\_t + E\_t$，缓存的 $\hat{F}\_{t-1}$ | $L\_t \in \mathbb{R}^{M\times h\times w\times D}$ | cross-attention（Q 来自 $\hat{F}\_t$，K/V 来自 $\hat{F}\_{t-1}$ ） | 都用 |
| Planning Decoder Head | $Q\_{plan}$、 $L\_t$ | $T = \{T^1,...,T^K\} \in \mathbb{R}^{K\times S\times 2}$ | cross-attention + MLP | 都用 |
| Action Encoder | $T$ | $A \in \mathbb{R}^{K\times D}$ | MLP | 都用 |
| World Model Dreamer | $\text{Concat}(A, L)$、随机初始化 $Q\_{future}$ | $L\_{t+n} = \{L^1\_{t+n},...,L^K\_{t+n}\}$ | 多层 cross-attention | 都用 |
| World Model Selector | $L\_{t+n}$、 $\hat{L}\_{t+n}$ （detach） | 索引 $j$、 $\mathcal{L}\_{recon}$、分数 $S$ | 逐模态 MSE 取 argmin；ScoreNet $\mathcal{C}$ + Softmax 出 $S$ | 选 $j$ **仅训练时**；ScoreNet 推理时独立用 |

#### 2.1.2 数据流（训练时）

```
轨迹词表 V (N=8192)                    环视图 I_t (M=6, 360×640)
      │                                       │
   k-means 端点                    ┌──────────┼────────────┐
      │                            │          │            │
  意图点 P_I (3×K×2)          ResNet-50   Metric3D v2   Grounded-SAM
      │                            │      (giant,冻结)   (冻结)
   正弦编码 → Q_I                   │          │            │
      │                          F_t      深度 D_t     伪语义 S_t
   + Q_ego (随机初始化)              │          │            │
      │                            │    前投影 → P_t        │
   SelfAttention  ── 公式1          │    SPE+MLP → E_t      │
      │                            │          │            │
    Q_plan                         └───(+)────┘            │
      │                                 │                  │
      │                              F̂_t ────── 语义头 ──── L_sem (交叉熵)
      │                                 │
      │                    CrossAttention(F̂_t, F̂_{t-1}) ── 公式4
      │                                 │
      │                              L_t (M×h×w×D)
      │                                 │
      └──── CrossAttention ─────────────┘
                    │
                   MLP  ── 公式5
                    │
        多模态轨迹 T (K×S×2)
                    │
          MLP action encoder
                    │
          动作 token A (K×D)
                    │
        Concat(A, L) ← 沿通道维
                    │
    CrossAttention(Q_future, ·) ── 公式6      未来帧 Î_{t+n}
                    │                              │
        预测未来潜 L_{t+n} (K份)          同一 Context Encoder
                    │                              │
                    │                     真实未来潜 L̂_{t+n} (detach)
                    │                              │
                    └────── 逐模态 MSE ─────────────┘
                                │
                    ┌───── argmin → 索引 j ─────┐
                    │                            
             L_recon (第 j 个距离)          T^j → L_traj (L1, vs 专家 T̂)
                    │
        ScoreNet C(L_{t+n}) → Softmax → S ── 公式7
                    │
             L_score (focal loss, vs 索引 j)
```

推理时右半边整条（真实未来潜、argmin、三个自监督损失）全部砍掉，直接 `argmax(S)` 取轨迹。

#### 2.1.3 设计理由

**为什么用前投影而不是 PETR 的后投影？**

PETR 的做法是**后投影**：不需要深度，直接在相机视锥里生成一个 3D meshgrid（沿每条射线撒一串预设深度的采样点），把这串点的坐标编成位置编码给该像素。这么做的好处是不依赖任何深度模型；坏处是**每个像素拿到的都是「这条射线上可能的一串位置」，而不是「这个像素实际在哪」**。PETR 是检测器，它有 3D 框标注可以监督 object query 去解析这个歧义，所以后投影够用。

本文没有 3D 框标注。如果沿用后投影，位置编码里的深度歧义没有任何监督信号去消解——世界潜表示会拿到一堆「可能在 1 米也可能在 60 米」的模糊几何。所以本文改成**前投影**：用 Metric3D v2 直接估出每个像素的度量深度 $D_t$，配内参把 $(u,v)$ 一对一地投到 ego 坐标系的确定 3D 点 $p=\{x,y,z\}$。每个像素只对应一个位置，歧义没了。

这个改动的实质是**把「需要标注来消解的歧义」换成「用预训练模型的先验来消解」**。这是全文的核心手法：凡是缺标注的地方，就找一个视觉基础模型来顶。代价是精度上限被外部模型锁住，且推理时链路上必须挂着这个 giant 模型（见第 5 节）。

**为什么保留 $\hat{F}_{t-1}$ 而不用随机初始化的 query？**

LAW 的时序模块用随机初始化的可学 query 去 attend 图像特征，把场景压成一组潜 token。这是 DETR 系的标准套路，但它有个副作用：query 是学出来的、和具体帧无关的「槽位」，所以聚合出的潜表示是**帧不变的抽象**——它编码了「场景里有几个重要的东西」，但丢掉了「上一帧的这块区域现在移到哪了」这种逐位置的时序对应关系。

本文改成把上一帧的真实特征 $\hat{F}\_{t-1}$ 直接当 key/value，让当前帧特征 $\hat{F}\_t$ 当 query 去 attend 它。这是标准的**特征级时序对齐**：每个当前位置去上一帧找自己的对应位置，聚合到的是真正的运动信息。而且因为 $\hat{F}\_{t-1}$ 已经带了 3D 位置编码，这个匹配是在带几何的特征空间里做的，天然偏向匹配物理上同一处。

代价是需要缓存上一帧特征（显存开销）、只看一帧历史（时序窗口很短， $t-1$ 到 $t$ ）。论文没消融更长的历史窗口。

**为什么 $Q_{future}$ 反而用随机初始化？**

这两个选择看起来矛盾——时序聚合放弃随机 query，未来预测又用回随机 query。但目标不同：时序聚合是**对齐已知的两帧**，随机 query 会丢对应关系；未来预测是**生成未知的 K 份未来**，此时并没有一个「未来的真实特征」可以当 anchor（真实未来潜只在损失里出现，不能喂进 predictor，否则信息泄漏）。所以只能用可学 query 从 $\text{Concat}(A, L)$ 里解码。这里 $A$ 携带的意图信息才是区分 K 份未来的关键，query 本身只是解码槽位。

**为什么世界潜表示不做成 BEV？**

论文没有明确论证，我的推断是两条：一是 BEV 投影需要准确的深度或者可学的 lift 操作，前者依赖的正是本文引入的 Metric3D，后者（如 LSS 的 depth distribution）通常需要感知监督来学好；二是本文的自监督信号是「预测未来的世界潜表示」，如果潜表示在 BEV 网格上，那么自车运动会导致整个 BEV 网格平移，未来预测任务会退化成大量的坐标搬运。保持在图像视图上、把几何塞进位置编码，让自监督任务更多聚焦在「内容如何变化」而不是「网格如何平移」。

<!--SECTION:principle-->

### 2.2 核心原理

#### 2.2.1 为什么这套东西能 work

核心逻辑链是这样的：

**第一步：找一个不需要标注的监督信号。** 「预测未来」天然自带标签——未来那一帧就在数据集里。这是 LAW 已经证明可行的部分。

**第二步：让这个信号变得对规划有用。** 但「能预测未来潜表示」和「能规划好」之间有一条鸿沟。一个只学会预测「相机会怎么平移」的潜表示也能把重建损失压得很低，却对规划毫无帮助。本文的做法是在潜表示的构造上强加两个约束：位置编码必须来自真实的米制 3D 坐标，语义分支必须能分出车/人/路。这两个约束把潜表示的解空间**收缩到「必须包含空间与语义信息」的子集里**，重建损失只能在这个子集里找解。这就是 Figure 1 里收敛加速的来源——不是优化更快，是搜索空间小了。

**第三步：把「预测未来」变成「选择动作」。** 这一步是本文的原创。既然世界模型能预测「在动作 $a$ 下未来会是什么样」，那反过来：对 K 个候选动作各预测一次，谁预测的未来最接近真实发生的未来，谁就是**最接近专家实际采取的动作**——因为真实未来正是专家动作导致的。

这最后一步的逻辑很干净：**「哪条轨迹更好」这个问题，被转化成了「哪条轨迹的想象后果与真实后果最一致」，而后者有免费标签。**

#### 2.2.2 关键归纳偏置

| 归纳偏置 | 具体实现 | 它在假设什么 | 什么时候会失效 |
|---|---|---|---|
| 米制 3D 位置可从单目恢复 | Metric3D v2 giant 前投影 | 预训练深度模型在 nuScenes/NAVSIM 域上足够准 | 深度模型域外场景（极端天气、反光面、无纹理区）出错时，位置编码直接给错，且没有下游信号能纠正 |
| 语义类别可从文本 prompt 得到 | Grounded-SAM 伪标签 + 交叉熵 | 关心的物体能被文本描述并被开放词表模型检出 | 长尾物体（异形障碍、施工设施）检不出；prompt 之外的类别完全不在监督里 |
| 时序对应可通过特征级 cross-attention 学到 | 公式 4， $\hat{F}_{t-1}$ 当 K/V | 相邻帧（0.5s，2Hz）间的运动足够小，特征可匹配 | 高速场景、快速转向时相邻帧重叠区少 |
| 驾驶意图可被 K=6 个离散模态覆盖 | 词表端点 k-means | 每个命令下的合理开法可聚成 6 类 | 需要精细横向控制的场景（窄道避让、加塞）；6 类的分辨率不够 |
| 真实未来潜是可靠的模态裁判 | argmin MSE | 「潜距离小」等价于「动作接近专家」 | 多条轨迹导致相似未来观测时（比如都是直行，只是速度略差）距离难分辨；专家本身开得不好时 |
| 「有裁判时的选择」可蒸馏成「无裁判时的分类」 | ScoreNet + focal loss | 从预测潜 $L_{t+n}$ 里可以判断哪个模态更可信，无需看真实未来 | 这是全文最强的假设，论文没单独验证（见 2.2.4 和第 5 节） |

#### 2.2.3 与 LAW 的本质差别

表面上本文相对 LAW 的改动是「加了深度、加了语义、加了意图」，但这三条不在同一个层次上。**本质差别只有一条：世界模型的角色变了。**

LAW 的世界模型是一个**前向预测器**。它的存在意义是提供一个自监督损失来训好共享的视觉表示。规划头是搭在这个表示上的一个独立分支——世界模型训完就退场，推理时它对具体输出哪条轨迹没有发言权。所以 LAW 里世界模型是**表示学习的脚手架**。

本文的世界模型是一个**决策组件**。它不只训表示，它在推理时（通过 ScoreNet 这个代理）直接决定输出哪条轨迹。所以本文里世界模型是**规划回路的一部分**。

这个角色变化解释了后面所有的实验现象：

- 为什么 Table 3 里 ID 5（有意图无世界模型）会**退化到比 LAW 基线更差**（碰撞 0.36 vs 0.30）：因为没了世界模型，K 条候选没有任何选择依据，只能瞎选或用某个简单启发式，多模态从优势变成噪声源。
- 为什么本文的主要增益在**碰撞率**而不是 L2：世界模型选的是「后果最接近真实」的轨迹，而「后果」里天然包含「有没有撞上东西」这类物理信息。L2 只是拟合专家轨迹的几何形状，那不是选择器优化的目标。
- 为什么 NAVSIM 上涨的是 **DAC 和 EP**：这两项分别衡量可行驶区域理解与推进效率，都是「后果」层面的度量。

深度和语义先验则是**使能条件**而不是核心创新：如果潜表示本身没有空间语义信息，「谁的想象更接近真实」这个判据就退化成了「谁的图像特征更接近」，那和规划质量的相关性就弱了。所以三个改动是有依赖顺序的——先把潜表示做实，选择器才有意义。

#### 2.2.4 Selector 的 train/test 不对称（本文最需要展开的地方）

这是全文最容易被读漏、但影响最大的设计。

**训练时**，Selector 手里有两样东西：K 份预测未来潜 $L\_{t+n}$，以及从真实未来帧 $\hat{I}\_{t+n}$ 抽出来的真实未来潜 $\hat{L}\_{t+n}$ （注意 Figure 2 标了 **Detach**——真实未来潜不回传梯度，它只当靶子）。它做三件事：

1. 逐模态算 $\|L^k_{t+n} - \hat{L}_{t+n}\|^2$，取 argmin 得索引 $j$。
2. 用第 $j$ 个距离当 $\mathcal{L}_{recon}$ 回传（**只有被选中的模态在重建损失上被优化**，其余 K-1 个模态在这一项上不受监督）。
3. 把 $j$ 当分类标签，训 ScoreNet： $S = \text{Softmax}(\mathcal{C}(L_{t+n}))$，用 focal loss 对齐。

**推理时**，未来帧根本不存在， $\hat{L}\_{t+n}$ 拿不到。Selector 只能靠 ScoreNet：直接 $\arg\max\_k S\_k$，输出对应的 $T^k$。

所以真正在部署时做决策的，**不是世界模型的比较机制，而是一个被训练来模仿这个比较机制的分类头**。世界模型的比较能力在训练结束的那一刻就永久离线了。

这个设计有三层值得说清：

**第一层：为什么必须这样？** 没有别的选择。任何依赖真实未来的判据在推理时都不可用。这是所有「用未来当监督、但要在当下决策」的方法的共同结构性约束——本文的处理方式是标准的教师-学生蒸馏，教师是「有未来信息的 argmin 比较器」（无参数、无法部署），学生是「只看预测潜的 ScoreNet」（可部署）。

**第二层：这个蒸馏能成立的前提是什么？** ScoreNet 的输入是 $L_{t+n}$，也就是 K 份**想象的**未来。它要从这 K 份想象里判断哪一份「更可能是真的」——这本质上是一个**内在质量评估**任务：真实的未来潜应该有某些统计特征（比如物体位置连贯、语义分布合理），而错误意图导出的未来潜会偏离这些特征。ScoreNet 学的就是这套「什么样的想象看起来真」的判别式。这在原理上是可行的（类似 GAN 判别器或者 self-critique），但可行性有上限。

**第三层：论文没验证这一层的保真度。** 我认为这是本文最大的实验缺口。可以做的、但论文没做的消融至少有两个：

- **Oracle 上界**：如果推理时也给它真实未来潜（作弊），用 argmin 选，性能是多少？这个数和 ScoreNet 的实际数之间的差距，就是蒸馏损失掉的部分。这个数应该很容易跑，不跑说不过去。
- **ScoreNet Top-1 准确率**：ScoreNet 的 argmax 有多少比例和训练时 argmin 选的 $j$ 一致？如果这个准确率只有 30%，那么「世界模型评分」这个卖点在推理时基本没兑现，性能提升可能主要来自表示质量而非选择机制。

补充一个观察：Table 3 的 ID 5（有意图、无世界模型）恰好可以侧面说明选择机制确实起了作用——如果 ScoreNet 完全失效，ID 6 应该退化到接近 ID 5 的水平（碰撞 0.36），实际 ID 6 是 0.16。所以选择机制**确实有效**，只是我们不知道它离上界有多远。

还有一个细节值得留意： $\mathcal{L}_{recon}$ 只优化被选中的那一个模态。这意味着 K 个模态的未来预测能力是**不均衡训练**的——常被选中的模态（大概对应最常见的驾驶行为，比如直行）预测得更准，长尾模态的预测头几乎不被训。这可能反过来强化了 ScoreNet 的偏置：常见模态的想象质量更高，于是更容易被 ScoreNet 打高分，形成正反馈。论文没讨论这个。Table 5 的数据似乎和这个推断一致——直行提升最大（L2 -0.10，碰撞 -0.15），左转提升最小（L2 -0.04）。

<!--SECTION:formula-->

### 2.3 关键公式解析

全文一共 8 个公式，其中 1-7 是结构、8 是损失。下面逐个拆。

#### 公式 1：意图 query 的构造

$$Q_{plan} = \text{SelfAttention}(Q_{ego} + Q_I)$$

| 符号 | 含义 | 形状 / 取值 |
|---|---|---|
| $V$ | 轨迹词表，训练集专家轨迹聚出来的离散候选集合（VADv2 的做法） | $\mathbb{R}^{N\times S\times 2}$， $N=8192$ |
| $N$ | 词表里的轨迹条数 | 8192（默认） |
| $S$ | 每条轨迹的路点数 | nuScenes 3 秒 @2Hz，NAVSIM 4 秒 @2Hz |
| $P_I$ | 意图点，对 $V$ 的**端点**做 k-means 得到的聚类中心 | $\mathbb{R}^{3\times K\times 2}$ |
| $3$ | 驾驶命令类型数：left / right / straight | 固定 3 |
| $K$ | 每个命令类型下的意图数 | 6（默认） |
| $Q\_I$ | 意图 query， $P\_I$ 过正弦位置编码得到 | 与 $Q\_{ego}$ 同维 |
| $Q_{ego}$ | 随机初始化的可学 ego query | — |
| $Q_{plan}$ | 意图感知的多模态规划 query | $K$ 个 token（当前命令下的） |

**逐步读**：先把 8192 条轨迹的终点位置聚成 $3\times 6 = 18$ 个代表点——注意只用**端点**而不是整条轨迹，因为端点最能区分意图（「往哪去」），中间路点更多是运动学细节。这 18 个 2D 点按命令分成 3 组，每组 6 个。正弦编码把 2D 坐标变成高维向量得 $Q_I$ （这一步和 Transformer 的位置编码是同一手法：让相近的空间位置有相近的编码）。

$Q\_{ego} + Q\_I$ 这个加法是关键： $Q\_{ego}$ 是所有意图共享的、可学的「我是自车」的表示， $Q\_I$ 是每个意图特有的「我想往这个方向去」。相加后每个 token 都是「自车 + 某个具体意图」。再过一层 self-attention，让 6 个意图之间互相看见——这样它们可以学到互补而不是冗余（比如避免 6 个意图挤在同一个方向上）。

**注意一个实现细节**：论文说「For each command, we predict 6 planning trajectories」，所以运行时是根据当前驾驶命令（导航给的 left/right/straight）取对应那一组的 6 个意图， $K=6$ 而不是 18。命令是外部输入，不是模型预测的。

#### 公式 2：语义伪标签

$$S_t = \text{GroundedSAM}(F_t)$$

| 符号 | 含义 | 形状 |
|---|---|---|
| $F\_t$ | 图像特征（论文这里写的是 $F\_t$，但 Grounded-SAM 实际吃原图，见下面注） | $\mathbb{R}^{M\times h\times w\times D}$ |
| $S_t$ | 伪语义掩码 | $\mathbb{R}^{H\times W\times C}$ |
| $C$ | 语义类别数（由 prompt 决定） | 未给具体值 |
| $M$ | 相机视图数 | 6（nuScenes）/ 3 拼 1（NAVSIM） |

**逐步读**：给 Grounded-SAM 一段感兴趣物体的文本 prompt，它先用 Grounding DINO 出 2D 框，再用 SAM 把框变成像素级掩码，得到 $S\_t$。论文明确说「we only keep labels with high confidence to reduce incorrect labeling」——这是必要的降噪措施，但也意味着**低置信度区域没有监督**，覆盖率是打折的。然后用交叉熵 $\mathcal{L}\_{sem}$ 训一个语义头（Figure 3 里的 Semantic Head），让图像特征能预测出这些伪标签。

**一处符号问题**：公式写的是 $S\_t = \text{GroundedSAM}(F\_t)$，但 $S\_t$ 的形状是 $H\times W\times C$ （原图分辨率）而 $F\_t$ 是 $h\times w\times D$ （下采样后的特征）。而且 Grounded-SAM 作为独立预训练模型，输入必然是 RGB 图像而非某个 backbone 的中间特征。Figure 3 的画法也是从 Input Image 分支出去做 Semantic Prediction。所以这里应该是 $\text{GroundedSAM}(I\_t)$，论文写错了或者用了宽松记法。不影响理解，但复现时按 $I\_t$ 走。

**这一项在推理时不需要**： $\mathcal{L}_{sem}$ 只是个辅助监督，训完后 Grounded-SAM 和语义头都可以扔掉（语义头留着也不影响，反正不用它的输出）。这点和深度分支不同。

#### 公式 3：3D 空间位置编码

$$E_t = \text{MLP}(\text{SPE}(P_t))$$

| 符号 | 含义 | 形状 |
|---|---|---|
| $D_t$ | Metric3D v2 giant 估的多视图度量深度（米制） | $\mathbb{R}^{M\times h\times w}$ |
| $P_t$ | 3D 位置图，每个像素在 ego 坐标系下的 $\{x,y,z\}$ | $\mathbb{R}^{M\times h\times w\times 3}$ |
| $\text{SPE}(\cdot)$ | 正弦位置编码 | — |
| $E_t$ | 位置嵌入 | $\mathbb{R}^{M\times h\times w\times D}$ |
| $\hat{F}\_t$ | 语义-空间感知视觉特征， $= F\_t + E\_t$ | $\mathbb{R}^{M\times h\times w\times D}$ |

**逐步读**：三步。第一步 Metric3D v2 giant 出深度 $D\_t$ （度量、米制，不是相对深度）。第二步用相机内参把像素 $(u,v)$ 加深度 $d$ 反投影：先到相机坐标系 $[X\_c, Y\_c, Z\_c]^T = d\cdot K^{-1}[u,v,1]^T$，再用外参转到 ego 坐标系得 $p=\{x,y,z\}$ （详见 [相机模型](../../learning/basics-3d-geometry.md#camera-model)）。逐像素做完得 $P\_t$ ——这就是一张 [点图](../../learning/basics-3d-geometry.md#point-map)。第三步对 $P\_t$ 的三个坐标分量各做正弦编码，再过一个可学 MLP 融成 $D$ 维的 $E\_t$。

最后 $\hat{F}_t = F_t + E_t$，直接相加。这个相加是 PETR 的原始做法（位置编码加到特征上），本文沿用。

**为什么正弦编码后还要 MLP？** 正弦编码把连续坐标变成高频基函数的组合，好处是保留了距离的连续性（相近位置编码相近）、坏处是各频率分量的重要性是固定的。可学 MLP 让网络自己决定该重视哪些频段——比如近距离可能需要高频（厘米级精度），远距离只需要低频（米级足够）。

**与 PETR 的对照**（这一段是理解设计意图的关键）：PETR 的 $P\_t$ 不来自深度，而是在视锥里沿每条射线撒 $N\_d$ 个预设深度采样点，所以 PETR 的 3D meshgrid 形状是 $M\times h\times w\times N\_d\times 3$ ——每个像素挂着一串候选位置。本文的 $P\_t$ 是 $M\times h\times w\times 3$，**每个像素一个确定位置**， $N\_d$ 维塌掉了。塌掉这一维就是「前投影」的意思，代价是全押在深度模型的准确性上。

#### 公式 4：时序聚合

$$L_t = \text{CrossAttention}(\hat{F}_t, \hat{F}_{t-1})$$

| 符号 | 含义 | 在 attention 里的角色 |
|---|---|---|
| $\hat{F}_t$ | 当前帧语义-空间感知特征 | **query** |
| $\hat{F}_{t-1}$ | 上一帧的同一种特征（缓存下来的） | **key / value** |
| $L_t$ | 世界潜表示 | 输出， $\mathbb{R}^{M\times h\times w\times D}$ |

**逐步读**：cross-attention 的写法约定是「第一个参数是 query 的来源，第二个参数是 key/value 的来源」，所以这里当前帧当 query 去查上一帧。输出形状和 $\hat{F}\_t$ 一样（ $M\times h\times w\times D$ ），**没有降维、没有 token 压缩**——世界潜表示保持在完整的视图特征图分辨率上。这一点和 LAW 用少量 query 压成紧凑 token 不同，也意味着本文的 $L\_t$ 相当大（6 视图 × $h\times w$ × D）。

**为什么这样能编码时序？** 每个当前位置的 query 去上一帧所有位置里找相似的，attention 权重高的地方就是「上一帧的这块内容现在在这」。这个过程和光流/特征匹配是同源的。因为 $\hat{F}$ 里已经含 3D 位置编码，匹配倾向于在物理上合理的位置对之间发生。

**局限**：只回看一帧。 $n=3$ 的预测跨度（往前 3 帧）比历史窗口（1 帧）更长——用 1 帧历史去预测 3 帧之后，运动状态的估计只能靠这一次差分，加速度信息基本没有。论文的补充材料里有 $n$ 的消融但正文没给，历史窗口长度则完全没消融。

#### 公式 5：动作编码

$$T = \text{MLP}(\text{CrossAttention}(Q_{plan}, L_t))$$

| 符号 | 含义 | 形状 |
|---|---|---|
| $Q_{plan}$ | 意图 query（公式 1 的输出） | $K$ 个 token，当 **query** |
| $L_t$ | 世界潜表示 | 当 **key / value** |
| $T$ | K 条候选轨迹 | $\mathbb{R}^{K\times S\times 2}$ |
| $A$ | 意图感知动作 token， $= \text{MLP}_{act}(T)$ | $\mathbb{R}^{K\times D}$ |

**逐步读**：意图 query 去 attend 世界潜表示——这一步是把「我想往那边去」和「场景里现在是什么情况」结合起来。每个意图 token 看到的场景是同一份，但因为 query 不同，attend 到的重点不同（想左转的 token 会更关注左侧路况）。MLP 把每个 token 解成 $S\times 2$ 的路点序列（BEV 平面 2D 坐标，不含 z）。

然后 $T$ 再过一个 MLP action encoder 变回 $K\times D$ 的动作 token $A$。**这个「轨迹 → 动作 token」的往返看起来冗余**（ $Q\_{plan}$ 本来就是 $K\times D$，为什么不直接用它当动作 token？），我的推断是： $Q\_{plan}$ 是**意图**（想去哪）， $A$ 是**动作**（实际会怎么走）——中间的 cross-attention 已经把场景约束进去了，比如意图是「左转」但左侧有车，解出的 $T$ 会是「先减速再左转」。 $A$ 编码的是这个场景约束后的实际轨迹，喂给世界模型才是对的。用 $Q\_{plan}$ 就丢了场景约束。

#### 公式 6：未来潜表示预测

$$L_{t+n} = \text{CrossAttention}(Q_{future}, \text{Concat}(A, L))$$

| 符号 | 含义 | 形状 / 说明 |
|---|---|---|
| $Q_{future}$ | 随机初始化的可学 query | 当 **query** |
| $A$ | 动作 token | $\mathbb{R}^{K\times D}$ |
| $L$ | 世界潜表示（ $L_t$，论文这里省了下标） | — |
| $\text{Concat}(\cdot,\cdot)$ | 沿**通道维**拼接 | — |
| $L\_{t+n}$ | K 份预测未来潜， $\{L^1\_{t+n},...,L^K\_{t+n}\}$ | — |
| $n$ | 时间间隔（往后几帧） | 3（默认） |

**逐步读**：动作 token 和世界潜表示沿通道维 concat——这是条件化的常见手法，让后续 attention 的每个 key/value 都同时携带「场景是什么」和「打算做什么」。predictor 是多层 cross-attention，query 是随机初始化的可学 $Q_{future}$。

**K 份未来是怎么出来的？** 论文写得不够清楚。 $A$ 有 K 个 token， $L$ 只有一份。按 concat 的语义，合理的实现是**广播**：把 $L$ 复制 K 份，第 $k$ 份和 $A^k$ 拼起来，得到 K 组不同的 key/value，同一个 $Q\_{future}$ 分别 attend K 次，得到 K 份 $L^k\_{t+n}$。这样 K 份未来的差异**完全来自 $A^k$ 的差异**——这个设计是自洽的（不同动作导致不同未来），但也意味着如果 action encoder 出的 K 个 token 区分度不够，K 份未来会趋同，Selector 就没法分辨。这是个潜在的模式塌陷风险，论文没讨论。

**$n=3$ 意味着什么？** nuScenes 关键帧 2Hz，所以 $n=3$ 是 **1.5 秒之后**。这个跨度的选择是个取舍：太短则不同意图导致的未来差别太小（都还没转过去），Selector 分不开；太长则预测本身不可靠。1.5 秒大致是「意图差异已显现但预测还准」的区间。论文说消融在补充材料里，正文没给数——这是一个我想看但看不到的数。

#### 公式 7：ScoreNet 打分

$$S = \text{Softmax}(\mathcal{C}(L_{t+n}))$$

| 符号 | 含义 |
|---|---|
| $\mathcal{C}$ | ScoreNet，一个分类网络 |
| $L_{t+n}$ | K 份预测未来潜（**注意：只有预测的，没有真实的**） |
| $S$ | K 个模态的分数 $\{S_1,...,S_K\}$，softmax 归一化 |
| $j$ | 训练时 argmin MSE 选出的模态索引，当 focal loss 的分类标签 |

**逐步读**：ScoreNet 吃 K 份预测未来潜，输出 K 个 logit，softmax 成分布 $S$。训练目标是 $\text{focal}(S, j)$ ——让 $S$ 在索引 $j$ 上取最大。

这个公式短，但它承载了 2.2.4 讲的全部不对称：**$\mathcal{C}$ 的输入里没有 $\hat{L}_{t+n}$**，所以它推理时可以独立工作。它学的是「从想象本身判断哪个想象更可信」，而不是「比较想象与现实」。

用 focal loss 而不是普通交叉熵，是因为 K 选 1 时正负样本比 1:5，且随着训练进行大部分样本会变得「容易」（ScoreNet 学会了常见模态），focal loss 的 $(1-p_t)^\gamma$ 因子能持续给难样本更多权重。论文没给 focal loss 的 $\gamma$ 和 $\alpha$ 超参。

#### 公式 8：总损失

$$\mathcal{L} = \alpha\mathcal{L}_{sem} + \beta\mathcal{L}_{recon} + \gamma\mathcal{L}_{score} + \eta\mathcal{L}_{traj}$$

| 项 | 形式 | 监督来源 | 默认权重 | 是否需要人工标注 |
|---|---|---|---|---|
| $\mathcal{L}_{sem}$ | 交叉熵 | Grounded-SAM 伪标签 | $\alpha = 0.2$ | 否（模型自动产） |
| $\mathcal{L}\_{recon}$ | MSE（只算被选中模态 $j$ ） | 真实未来帧抽出的 $\hat{L}\_{t+n}$ | $\beta = 0.2$ | 否（自监督） |
| $\mathcal{L}_{score}$ | focal loss | 训练时 argmin 得的索引 $j$ | $\gamma = 0.5$ | 否（自生成） |
| $\mathcal{L}_{traj}$ | L1（ $T^j$ vs 专家 $\hat{T}$ ） | 专家轨迹 | $\eta = 1.0$ | 否（专家轨迹本来就在数据里） |

**权重怎么读**： $\eta=1.0$ 最大，说明主任务仍然是模仿专家轨迹——世界模型那一套是辅助（ $\beta=0.2$ ）。 $\gamma=0.5$ 次高，比 $\beta$ 高一倍多，说明作者更看重「ScoreNet 学准」而不是「未来预测得准」。这个权重配比和 2.2.4 的分析一致：能部署的是 ScoreNet，未来预测只是造标签的工具。

**「不需要感知标注」的准确边界**：四项损失都不需要人工的 3D 框或 HD 地图，这点成立。但 $\mathcal{L}\_{traj}$ 需要专家轨迹（这是模仿学习的最低要求，所有端到端方法都有）， $\mathcal{L}\_{sem}$ 需要一个预训练好的开放词表分割模型（它本身是在人工标注上训出来的）。所以严谨的表述是「**不需要针对本任务/本数据集的额外人工感知标注**」，标注成本被转移到了通用视觉基础模型的预训练上——那部分成本已经被社区付过了，这是这套做法的真实经济价值所在。

<!--SECTION:training-->

### 2.4 训练与推理细节

![Figure 3 Context Encoder 细节](../../assets/world-models/2025-world4drive/context-encoder.png)

*图：Context Encoder 细节。上半支是 3D 空间编码——输入图像经 Metric3D v2 得度量深度 $D\_t$，re-project 成 3D 位置图 $P\_t$，过 SPE 得位置嵌入 $E\_t$，与 backbone 出的视觉特征图 $F\_t$ 相加得 $\hat{F}\_t$。下半支是语义理解——视觉特征过 Semantic Head 做语义预测，与 Grounded-SAM 产的伪语义标签 $S\_t$ 算 $\mathcal{L}\_{sem}$。源：arXiv 2507.00603, World4Drive: End-to-End Autonomous Driving via Intention-aware Physical Latent World Model（Figure 3）*

![Figure 4 World Model Selector 细节](../../assets/world-models/2025-world4drive/world-selector.png)

*图：World Model Selector 细节。K 份预测未来潜 $L\_{t+n}$ 与 repeat 成 K 份的真实未来潜 $\hat{L}\_{t+n}$ 逐模态算特征距离，argmin 得索引 $j$，对应距离当 $\mathcal{L}\_{recon}$；同时 $L\_{t+n}$ 经 ScoreNet $\mathcal{C}$ + Softmax 出分数，与索引 $j$ 算 $\mathcal{L}\_{focal}$。来源：arXiv 2507.00603, World4Drive: End-to-End Autonomous Driving via Intention-aware Physical Latent World Model（Figure 4）*

#### 2.4.1 损失权重

| 项 | 权重 | 说明 |
|---|---|---|
| $\mathcal{L}_{sem}$ （语义交叉熵） | $\alpha = 0.2$ | 辅助监督，推理时不需要 |
| $\mathcal{L}_{recon}$ （未来潜 MSE） | $\beta = 0.2$ | 只算被选中模态；论文提到在补充材料里消融过其他损失形式 |
| $\mathcal{L}_{score}$ （focal loss） | $\gamma = 0.5$ | 训 ScoreNet，推理时的实际决策者 |
| $\mathcal{L}_{traj}$ （轨迹 L1） | $\eta = 1.0$ | 主任务，模仿专家轨迹 |

#### 2.4.2 两个 benchmark 的配置对照

| 配置项 | nuScenes（开环） | NAVSIM（闭环） |
|---|---|---|
| 对齐的基线配置 | VAD-Tiny | NAVSIM 官方 baseline |
| 图像 backbone | ResNet-50 | ResNet-34 |
| 相机输入 | 6 路环视，各 $360\times 640$ | front / front-left / front-right 三路**拼接成一张**，resize 到 $256\times 1024$ |
| $M$ （视图数） | 6 | 3 路拼 1（实际当单张处理） |
| 训练 epoch | 12 | 60 |
| GPU | 8× NVIDIA 3090 | 8× NVIDIA 3090 |
| 总 batch size | 8 | 64 |
| 初始学习率 | 5e-5 | 未给 |
| 预测视野 | 3 秒 @2Hz | 4 秒 @2Hz，再经 LQR 控制器插值 |
| 评测指标 | L2（1s/2s/3s/Avg）+ 碰撞率 | PDMS（NC / DAC / TTC / Comf. / EP） |
| 数据规模 | 1000 段驾驶视频 | 1192 训练场景 + 136 测试场景，>100k 关键帧（建于 OpenScene） |

几点值得注意：

- **总 batch 8 配 8 卡 = 每卡 1 个样本**（nuScenes）。而每个样本要过 6 路 $360\times 640$ 图像加上 Metric3D v2 giant 的深度推理，显存压力可想而知。3090 是 24GB，这个配置基本是显存打满的状态。
- **NAVSIM 的 batch 是 64、epoch 是 60**，比 nuScenes 宽松得多——因为输入只有一张拼接图、backbone 也小（R34），单样本便宜。
- **驾驶命令 3 类（left / right / straight）对齐 UniAD 的定义**，是外部导航输入。
- 视觉基础模型：深度用 **Metric3D v2 的 giant 模型**，语义用 **Grounded-SAM**，两者都是冻结的现成权重。

#### 2.4.3 一个重要的可比性说明

论文明确写了：**「Since LAW is not open-sourced, we reimplement and evaluate it under settings identical to ours.」** 所以 Table 1 / 4 / 5 里所有 LAW 的数字都是本文作者的复现结果，不是 LAW 原论文的报告值（Table 1 里给 LAW 打了星号标注）。

同时 Table 1 的脚注说：**LAW 用 Swin-Tiny 当 backbone，其他方法（含 World4Drive）用 ResNet-50。** 这两条叠起来意味着：本文最核心的对照组（LAW）既是自己复现的、又用了不同的 backbone。这不是造假——作者把两件事都写清楚了，很诚实——但读数字时必须记住这个折扣。

#### 2.4.4 推理流程

推理时的完整链路（以 nuScenes 为例）：

1. 取当前帧 6 路环视图 $I\_t$，以及上一帧缓存的 $\hat{F}\_{t-1}$。
2. ResNet-50 出 $F\_t$；**Metric3D v2 giant 出深度 $D\_t$**（这一步推理时也要跑）。
3. 深度反投影 → $P\_t$ → SPE + MLP → $E\_t$； $\hat{F}\_t = F\_t + E\_t$。缓存 $\hat{F}\_t$ 供下一帧用。
4. $L_t = \text{CrossAttention}(\hat{F}_t, \hat{F}_{t-1})$。
5. 按外部导航命令（left/right/straight）取对应那组 6 个意图点，构造 $Q_{plan}$。
6. $Q\_{plan}$ attend $L\_t$ → K=6 条候选轨迹 $T$ → action encoder → $A$。
7. $\text{Concat}(A, L\_t)$， $Q\_{future}$ 多层 cross-attention → K 份预测未来潜 $L\_{t+n}$。
8. **ScoreNet $\mathcal{C}(L\_{t+n})$ → Softmax → $S$，取 $\arg\max\_k S\_k$，输出 $T^k$。**

推理时**不需要**：未来帧、真实未来潜 $\hat{L}_{t+n}$、argmin 比较、Grounded-SAM、语义头。

推理时**需要但常被忽略**：Metric3D v2 giant。这是链路上唯一的重量级外部依赖，而且它不能像语义分支那样在训练后扔掉——3D 位置编码是 $\hat{F}_t$ 的组成部分，没有它整个下游都不对。论文没报端到端延迟或 FPS，这是一个明显的信息缺口（对照 Epona 那篇是明确报了推理延迟的）。

**注意步骤 7-8 的一个开销**：为了打分，推理时**必须把 K=6 份未来潜都算出来**，也就是 predictor 要跑 6 次（或者一次 batch 成 6）。这部分算力纯粹花在选择上，最终只有 1 条轨迹被用。K 越大选择质量可能越好但开销线性增长，论文没消融 K。

<!--SECTION:contrib-->

## 3. 关键贡献

论文自陈三条贡献，我按「原创程度 × 影响」重排一下，并标注我的评价。

### 3.1 把世界模型从生成器改造成多模态轨迹的评分器（原创度高，影响最大）

论文原话：「we propose an intention-aware latent world model that innovatively uses the world model to generate and evaluate multi-modal trajectories under different intentions」。

**这是本文真正的创新点。** 此前的驾驶世界模型分两类：一类（DriveDreamer / Vista / GAIA-1 / Epona）在像素或 token 空间生成未来，用于数据增强或仿真；另一类（LAW / VaVAM）在潜空间预测未来，用于学表示。两类都把世界模型当「产生某种东西的东西」。

本文把它当**判别器**：世界模型的输出（K 份想象未来）不是最终产物，而是一个用来给候选轨迹排序的中间量。这个视角转换带来两个好处：一是完全绕开了生成质量问题（在潜空间算距离，不需要像素级保真）；二是把「无标注」和「多模态」两件事在同一个机制里解决了——评分信号来自自监督，评分对象是多模态候选。

**评价**：这个思路我认为是有普适性的，不限于驾驶。任何「候选动作多、评价标准难标注、但可以观测到真实后果」的决策任务都能套。轨迹优化、机器人操作、甚至推荐系统的候选排序都是候选场景。

### 3.2 用视觉基础模型先验构造物理潜表示（原创度中，工程价值高）

论文原话：「we design a novel driving world encoding module that leverages prior knowledge of vision foundation models to extract physical latent representations」。

**每个组成部分都不新**：用度量深度做 3D 位置编码是 PETR 家族的变体，用开放词表分割产伪标签是 2024 年以来的常见套路，特征级时序 cross-attention 也是标准操作。

**但组合起来解决了一个真问题**：纯自监督的潜世界模型收敛慢且不稳（Figure 1 里 LAW 那条震荡曲线），因为潜表示的语义没被任何东西锚住。本文的三个先验注入相当于给自监督学习加了三个正则化方向。3.75× 的收敛加速是实打实的收益。

**评价**：这条贡献的实质是「**用社区已经付过标注成本的通用模型，去替代针对本任务的专用标注**」。这个模式在 2024-2026 年已经变成了主流手法（本仓库里 GeoDrive 用 MonST3R 做几何引导也是同一逻辑）。本文的价值在于把它在「感知免标注端到端规划」这个具体设定上做通了，而不在于手法本身。

**一个我认为论文没讲透的点**：三个先验的贡献是不对称的。Table 3 显示深度先验（2→3）主要改善 L2（0.55→0.51）但碰撞率反而略涨（0.25→0.29），语义先验（3→6）主要改善碰撞率（0.29→0.16）。这说明两个先验各管一头，不是同质的增益。论文的叙述把它们并列成「spatial-semantic priors」，掩盖了这个分工。

### 3.3 在两个 benchmark 上取得免标注方法的 SOTA（工程结果，非方法创新）

论文原话：「Our method achieves SOTA planning performance without perception annotations on open-loop nuScenes and closed-loop NavSim benchmarks while significantly accelerating convergence speed」。

**成立，但需要限定**：

- nuScenes 上碰撞率 0.16% 是**全表最低**（含所有需要标注的方法），这条很硬。
- nuScenes L2 0.50m 在免标注方法里最好，但比 LAW perception-based 的 0.49m 略差（论文如实写了「less than 2% increase」）。
- NAVSIM PDMS 85.1 超过所有需标注方法**除了 DiffusionDrive 的 88.1**，差 3.0 分，且对手多一路 lidar。
- 3.75× 收敛加速是按 **epoch 数**算的，不含单 epoch 的额外开销（两个基础模型的推理）。

**评价**：作为一篇 ICCV 论文，实验的诚实度不错——三个折扣项（backbone 不对等、LAW 自行复现、DiffusionDrive 例外）都在正文或脚注里写明了。但正文措辞在两处偏乐观（Table 3 的 4→6、Table 4 的夜间），第 4.1 节会具体点出来。

### 3.4 一条我认为被论文低估的观察

Table 6 的可扩展性结论其实比论文自己说的更有意思。论文说「backbone 和 hidden dim 两条缩放路径收益相当，不同于以往方法」，归因于「潜表示直接用于规划」。

但更值得注意的是**碰撞率的缩放行为和 L2 完全不同步**：

- ResNet-50 + dim 384（ID 4）：L2 0.49，碰撞 **0.10**
- ResNet-101 + dim 256（ID 5）：L2 **0.47**，碰撞 0.14

放大 backbone 让 L2 更好，放大 hidden dim 让碰撞率更好。这说明**规划的「准」和「安全」吃的是不同的容量**：backbone 容量决定看得清多少（→ 轨迹拟合精度），潜表示维度决定世界模型能编码多少状态（→ 未来预测质量 → 选择质量 → 安全性）。这个分工与 3.2 里深度/语义先验的分工是同一条逻辑的延伸。论文没往这个方向解读。

<!--SECTION:experiments-->

## 4. 实验与证据

### 实验设定

**nuScenes 开环**：1000 段驾驶视频，覆盖多样环境。指标是 L2 位移误差（米）与碰撞率（%），轨迹 2Hz 采样、3 秒视野，按 1s / 2s / 3s 分别报再取平均。对齐 UniAD / VAD 的评测协议。

**NAVSIM 闭环**：建于 OpenScene 数据集，1192 训练场景 + 136 测试场景，总计超过 100k 关键帧。预测轨迹 2Hz / 4 秒视野，经 LQR 控制器插值成控制指令。指标是 PDMS，由 NC / DAC / TTC / Comf. / EP 五项算出。

**消融**全部在 nuScenes 上做，L2 与碰撞率都是 3 秒视野的平均值。

### Table 1：nuScenes 开环主结果

| 方法 | 标注需求 | L2 1s | L2 2s | L2 3s | **L2 Avg** | CR 1s | CR 2s | CR 3s | **CR Avg** |
|---|---|---|---|---|---|---|---|---|---|
| ST-P3 | 需要 | 1.33 | 2.11 | 2.90 | 2.11 | 0.23 | 0.62 | 1.27 | 0.71 |
| OccNet | 需要 | 1.29 | 2.13 | 2.99 | 2.13 | 0.21 | 0.59 | 1.37 | 0.72 |
| UniAD | 需要 | 0.48 | 0.96 | 1.65 | 1.03 | 0.05 | 0.17 | 0.71 | 0.31 |
| VAD | 需要 | 0.41 | 0.70 | 1.05 | 0.72 | 0.07 | 0.18 | 0.43 | 0.23 |
| PPAD | 需要 | 0.31 | 0.56 | 0.87 | 0.58 | 0.08 | 0.12 | 0.38 | 0.19 |
| GenAD | 需要 | 0.28 | 0.49 | 0.78 | 0.52 | 0.08 | 0.14 | 0.34 | 0.19 |
| LAW* (Perception-based) | 需要 | 0.24 | 0.46 | **0.76** | **0.49** | 0.08 | 0.10 | 0.39 | 0.19 |
| BEV-Planner | 需要 | 0.30 | 0.52 | 0.83 | 0.55 | 0.10 | 0.37 | 1.30 | 0.59 |
| LAW* (Perception-free) | **不需要** | 0.26 | 0.57 | 1.01 | 0.61 | 0.14 | 0.21 | 0.54 | 0.30 |
| **World4Drive (Ours)** | **不需要** | **0.23** | 0.47 | 0.81 | 0.50 | **0.02** | 0.12 | **0.33** | **0.16** |

\* LAW 用 Swin-Tiny 当 image backbone，其他方法（含 World4Drive）用 ResNet-50。且 LAW 未开源，两组数字均由本文作者复现。

论文自陈的三个数：相比 perception-free 基线 L2 降 18.0%、碰撞率降 46.7%；碰撞率全表最低；相比 perception-based 的 LAW，L2 增幅不到 2%。

验算： $(0.61-0.50)/0.61 = 18.03\%$ ✓； $(0.30-0.16)/0.30 = 46.67\%$ ✓； $(0.50-0.49)/0.49 = 2.04\%$ （论文说「less than 2%」，实际略超 2%，四舍五入到 2.0% 也说得过去，属可忽略的措辞松动）。注意摘要写 18.1%、正文 4.3 节写 18.0%、引言写 18.2%（引言用的是 0.61→0.50 的说法但算成了 18.2%），三处数字不一致——都在合理的四舍五入范围内，但内部不一致本身反映了写作的粗糙。

### Table 2：NAVSIM 闭环主结果

| 方法 | 输入 | NC ↑ | DAC ↑ | TTC ↑ | Comf. ↑ | EP ↑ | **PDMS ↑** |
|---|---|---|---|---|---|---|---|
| Ego-MLP | E | 93.0 | 77.3 | 83.6 | 100.0 | 62.8 | 65.6 |
| VADv2 | C&L | 97.2 | 89.1 | 91.6 | 100.0 | 76.0 | 80.9 |
| Hydra-MDP | C&L | 97.9 | 91.7 | 92.9 | 100.0 | 77.6 | 83.0 |
| UniAD | C | 97.8 | 91.9 | 92.9 | 100.0 | 78.8 | 83.4 |
| LTF | C | 97.4 | 92.8 | 92.4 | 100.0 | 79.0 | 83.8 |
| LAW (Perception-free) | C | 97.2 | 93.3 | 91.9 | 100.0 | 78.8 | 83.8 |
| PARA-Drive | C | 97.9 | 92.4 | 93.0 | 99.8 | 79.3 | 84.0 |
| Transfuser | C&L | 97.7 | 92.8 | 92.8 | 100.0 | 79.2 | 84.0 |
| **World4Drive (Ours)** | C | 97.4 | 94.3 | 92.8 | 100.0 | **79.9** | **85.1** |
| DiffusionDrive | C&L | **98.2** | **96.2** | **94.7** | 100.0 | **82.2** | **88.1** |

输入列：C = 相机，L = 激光雷达，E = ego status。

论文自陈：闭环指标超过所有需要感知标注的方法，**DiffusionDrive 除外**（论文正文原话「with the exception of DiffusionDrive」，如实标注了）。相对 LAW 基线，提升主要在 TTC 和 DAC 两项——论文归因于这两项衡量空间感知与可行驶区域理解，正是视觉基础模型先验带来的能力。

我的核对：相对 LAW（83.8 → 85.1，+1.3），DAC +1.0（93.3→94.3）、EP +1.1（78.8→79.9）、TTC +0.9（91.9→92.8）、NC +0.2（97.2→97.4）。所以论文说「TTC 和 DAC 提升显著」大体对，但**实际涨得最多的是 EP**（+1.1）而不是 TTC（+0.9）。EP 是自车推进效率，涨了说明模型更敢往前开而不是保守磨蹭——这个改善论文没提，但对闭环实用性其实很重要。

### Table 3：组件消融

| ID | Depth | Semantic | WM | Intentions | L2 | Collision | 说明 |
|---|---|---|---|---|---|---|---|
| 1 | | | ✓ | | 0.61 | 0.30 | baseline，即 LAW（单模态世界模型） |
| 2 | | | ✓ | ✓ | 0.55 | 0.25 | + 多模态意图 |
| 3 | ✓ | | ✓ | ✓ | 0.51 | 0.29 | + 深度（空间先验） |
| 4 | ✓ | ✓ | ✓ | | 0.49 | 0.26 | 全先验但**无意图** |
| 5 | ✓ | ✓ | | ✓ | 0.61 | 0.36 | 全先验 + 意图但**无世界模型** |
| 6 | ✓ | ✓ | ✓ | ✓ | 0.50 | **0.16** | 完整 |

论文的读法（1→2 加意图大降、2→3 空间先验提升位置感知、3→6 语义先验大降碰撞、4→6 意图建模提升规划质量、5 vs 6 证明意图离不开世界模型）在方向上都对，但两处需要更精确：

**第一，3→6 那一步不只加了语义。** 论文说「a comparison between rows 3 and 6 reveals that semantic priors significantly reduce collision rates」，3 和 6 的唯一差别确实是 Semantic 列，所以这个对比是干净的：碰撞 0.29 → 0.16（-45%），L2 0.51 → 0.50（几乎不变）。**语义先验几乎纯粹在买安全性**，这个结论很清楚且很有说服力——认得出行人和车，才知道不能往哪开。

**第二，2→3 的深度先验其实在碰撞率上是负的。** L2 0.55 → 0.51（改善），碰撞 0.25 → 0.29（**退化**）。论文只说「introducing spatial priors enhances positional awareness, thereby improving trajectory-fitting capabilities」——只提了 L2，回避了碰撞率的退化。这个回避是有选择性的。合理的解释是：3D 位置编码让模型更准地知道「路点该落在哪」，于是更贴合专家轨迹（L2 降），但「贴合专家轨迹」不等于「避开障碍」，甚至可能因为更激进地追求几何精度而牺牲了安全余量。语义先验补上后（3→6）才把安全性拉回来。

**第三，4→6 是取舍不是提升（这条最重要）。** ID 4（无意图）L2 0.49 / 碰撞 0.26，ID 6（完整）L2 0.50 / 碰撞 0.16。论文写「adding intention modeling **substantially improves planning quality**」，但实际是 **L2 退化 0.01、碰撞率改善 0.10**。这是一个明确的取舍：多模态意图 + 选择机制让模型选出更安全的轨迹，但那条轨迹不见得最贴合专家。

我认为这个取舍本身是**正确的方向**（安全 > 拟合专家），但论文用「substantially improves planning quality」来描述它是不准确的，读者会误以为两个指标都涨了。更诚实的表述应该是「trades marginal L2 for a 38% reduction in collision rate」。

顺带一提，ID 4 的 L2 0.49 已经和 LAW perception-based（0.49）持平了——也就是说**光靠深度+语义先验，不要多模态意图，L2 就已经追平了需要标注的 LAW**。这个数字论文没强调，但它其实说明先验注入的贡献比意图机制更大（在 L2 这个指标上）。

**第四，ID 5 是全表最有价值的一行。** 有深度、有语义、有意图，唯独没有世界模型：L2 0.61 / 碰撞 0.36 —— **比什么都没有的 ID 1 基线（0.61 / 0.30）碰撞率还差**。这说明：

- 多模态候选本身零收益，甚至负收益（没有选择机制时，多模态引入的是不确定性而非能力）。
- 空间语义先验在没有世界模型时也基本失效（ID 5 vs ID 1 的 L2 完全相同 0.61）——因为先验的价值要通过世界模型的自监督损失才能传导到表示上。

这一行把「世界模型不可替代」这个论点钉死了，比其他任何一行都硬。

### Table 4：不同驾驶条件

| 条件 | Ours L2 | Ours CR | LAW L2 | LAW CR | L2 相对变化 | CR 相对变化 |
|---|---|---|---|---|---|---|
| All | 0.50 | 0.16 | 0.61 | 0.30 | -18.0% | -46.7% |
| Day | 0.47 | 0.16 | 0.56 | 0.26 | -16.1% | -38.5% |
| **Night** | **0.76** | 0.08 | **0.67** | 0.22 | **+13.4%** ⚠️ | -63.6% |
| Sunny | 0.50 | 0.18 | 0.58 | 0.29 | -13.8% | -37.9% |
| Rainy | 0.49 | 0.05 | 0.54 | 0.16 | -9.3% | -68.8% |

论文自陈夜间碰撞率降 63.7%、雨天降 68.8%，归因于视觉基础模型先验让系统对夜间/雨天的光度不一致更鲁棒——这些条件下时序自监督最容易失效（LAW 的痛点），而深度/语义先验提供了不依赖光度一致性的信号。

验算：夜间 $(0.22-0.08)/0.22 = 63.64\%$ （论文写 63.7%，四舍五入吻合）；雨天 $(0.16-0.05)/0.16 = 68.75\%$ ✓。碰撞率上的改善确实很大，而且**在最难的条件下改善最大**（夜间 -63.6%、雨天 -68.8% 都超过 All 的 -46.7%），这个趋势很漂亮，支持论文的归因。

**但论文正文写「Our approach consistently outperforms LAW across almost all environmental scenarios」，这个措辞遮住了一个明确的失败：夜间 L2 是 0.76 vs LAW 的 0.67，本文差 13.4%。**

这是全表**唯一一个 L2 输的条件，而且恰好是最难的场景**。「almost all」这个限定词技术上没说谎（4/5 个条件的 L2 更好），但把最关键的那个反例藏在了限定词里，而正文完全没解释这个反例。

我的推断（标注为推断，论文未讨论）：夜间深度估计的可靠性显著下降——Metric3D v2 在低光照下的度量精度会退化，而本文的 3D 位置编码是**前投影、单点、无歧义容错**的。深度错了，位置编码就错，且没有任何下游信号能纠正（对比 PETR 的后投影，多个候选深度反而提供了一层容错）。这正是 2.1.3 里前投影设计的代价在最坏情况下的体现。

有意思的是碰撞率在夜间反而是全表最低之一（0.08）。这两个数放在一起可以这样解释：**夜间模型变得保守**——它选的轨迹更安全（碰撞率低）但偏离专家更多（L2 高）。世界模型选择器在深度信息不可靠时倾向于选保守模态，这其实是一个合理的失效模式（宁可开慢点），但它意味着夜间的实际行为与专家有明显差异。用 L2 来评价这种情况本身就有问题（见第 5 节）。

### Table 5：不同驾驶操纵

| 模型 | L2 Left | L2 Right | L2 Straight | L2 All | CR Left | CR Right | CR Straight | CR All |
|---|---|---|---|---|---|---|---|---|
| LAW | 0.67 | 0.71 | 0.58 | 0.61 | 0.54 | 0.23 | 0.29 | 0.30 |
| World4Drive | 0.63 | 0.69 | 0.48 | 0.50 | 0.40 | 0.20 | 0.14 | 0.16 |
| 改善 | -0.04 | -0.02 | **-0.10** | -0.11 | -0.14 | -0.03 | **-0.15** | -0.14 |

各操纵全面更好，没有反例。**直行提升最大**（L2 -0.10，碰撞 -0.15），转向提升小（右转 L2 只 -0.02）。

论文只说「generates significantly safer planning trajectories across a variety of driving maneuvers」，没解读这个不均衡。我的推断（与 2.2.4 的分析一致）： $\mathcal{L}_{recon}$ 只优化被选中模态，而直行在数据里占绝对多数，所以直行相关的模态被选中次数最多、未来预测训得最好、ScoreNet 对它的判别也最准。转向样本少，对应模态的预测头和判别都训不充分。这是一个**长尾问题**，而转向恰恰是安全关键场景（注意 LAW 和本文的左转碰撞率都是全表最高的 0.54 / 0.40，说明左转本来就最难）。

### Table 6：可扩展性

| ID | Backbone | Dim | L2 | Collision |
|---|---|---|---|---|
| 1 | ResNet-34 | 256 | 0.52 | 0.25 |
| 2 | ResNet-50 | 128 | 0.55 | 0.27 |
| 3 | ResNet-50 | 256 | 0.50 | 0.16 |
| 4 | ResNet-50 | 384 | 0.49 | **0.10** |
| 5 | ResNet-101 | 256 | **0.47** | 0.14 |

ID 3 是主表采用的配置。

论文自陈：两条缩放路径（backbone 1→3→5，hidden dim 2→3→4）**收益相当**，不同于以往方法（如 DriveTransformer，增 hidden dim 通常比放大 backbone 收益更大）；归因于潜表示直接用于规划，两种缩放都能引入直接有益于规划的场景信息。

方向上成立。但有两个论文没说的：

**ID 4 比主表结果全面更好，却没当主结果。** ResNet-50 + dim 384：L2 0.49（比主表 0.50 好）、碰撞 **0.10**（比主表 0.16 好 38%）。这个配置只改了 hidden dim，backbone 还是 R50，也就是说它和主表在「公平对比」的意义上是同一档。用它当主结果，本文的碰撞率会从 0.16 降到 0.10，L2 会追平 LAW perception-based 的 0.49 —— 那两个卖点都会更好看。

论文没这么做，我的推断是**为了配置对齐的严格性**：正文写「Following the VAD-Tiny configuration」，VAD-Tiny 的 hidden dim 大概就是 256，改成 384 就不再是严格对齐 VAD-Tiny 了。所以这个选择应该是主动的保守，属于加分而非减分——但把它写清楚会更好（比如在主表里加一行「Ours (dim 384)」并说明它偏离了对齐配置）。

**碰撞率的缩放行为很不规则。** 从 dim 128 → 256 → 384，碰撞率是 0.27 → 0.16 → 0.10（单调大幅改善）；从 R34 → R50 → R101，碰撞率是 0.25 → 0.16 → 0.14（R101 反而不如 dim 384）。所以在碰撞率这个指标上，**hidden dim 的收益明显强于 backbone**——恰恰是论文说「不同于以往方法」的那个规律，在碰撞率上其实仍然成立。论文的「收益相当」结论主要建立在 L2 上（R34→R50→R101 是 0.52→0.50→0.47，dim 128→256→384 是 0.55→0.50→0.49，两条曲线斜率确实接近）。

这个差异是可以解释的、而且和 3.4 的分析一致：hidden dim 就是世界潜表示的维度，它直接决定世界模型能编码多少状态信息，进而决定未来预测和模态选择的质量 → 安全性。backbone 容量决定视觉细节的解析度 → 轨迹几何精度。所以论文的结论应该收窄成「**在 L2 上两条缩放路径收益相当**」，在碰撞率上不成立。

### 定性结果与一个坦诚的自陈

Figure 5 的可视化展示两点：转向时比 LAW 更安全；world model selector 能在多种场景下从多模态意图里挑出最合理的。补充材料里有更多可视化和失败案例分析（正文未含）。

Figure 5 的图注有一句很坦诚的话：「**Since World4Drive does not predict explicit perception results, we render the ground truth annotations as the perception results.**」——因为本文不输出任何显式感知结果，画图时只能拿 ground truth 标注当背景凑。

这句话看似是个技术说明，实际点出了这条路线的一个根本代价：**免标注的另一面是免输出**。系统内部有一份包含空间语义信息的潜表示，但它不解码成人能看的东西。工程上这意味着出问题时很难定位——不知道是没看见障碍物，还是看见了但选错了轨迹。这一点第 5 节会展开。

<!--SECTION:performance-->

### 4.1 效果与性能解析

前面几节按表逐项核对了数字，这一节不再搬数字，只回答三个判断性问题：**这套方法真正强在哪、增益该归因给谁、以及数字该打多少折。**

#### 4.1.1 性能画像：它是一台「安全优先」的规划器

把所有实验放在一起看，本文的性能特征非常一致：**碰撞率的改善远大于 L2 的改善，而且越难的场景改善越明显。**

| 观察 | 数据 | 出处 |
|---|---|---|
| 碰撞率是全表最低（含需标注方法） | 0.16% vs 次低 0.19%（PPAD / GenAD / LAW-perception-based） | Table 1 |
| L2 只是免标注方法里最好，比需标注的 LAW 略差 | 0.50 vs 0.49 | Table 1 |
| 越难的条件，碰撞率改善越大 | All -46.7%，夜间 -63.6%，雨天 -68.8% | Table 4 |
| 闭环涨的是「后果类」指标 | DAC +1.0、EP +1.1、TTC +0.9，NC 只 +0.2 | Table 2 |
| 语义先验几乎纯买安全 | 碰撞 0.29→0.16，L2 0.51→0.50 | Table 3（3→6） |
| 表示维度缩放几乎纯买安全 | dim 128→256→384：碰撞 0.27→0.16→0.10 | Table 6 |

这个画像和 2.2.3 的机制分析完全对得上：世界模型选的是「想象后果最接近真实后果」的轨迹，而「后果」天然编码了物理可行性与碰撞信息；L2 衡量的是几何上像不像专家，那不是选择器优化的东西。

**所以对这篇论文的正确评价是：它不是一个「更准」的规划器，是一个「更安全」的规划器。** 如果你的 KPI 是 L2，本文的性价比会明显打折（毕竟要额外挂一个 giant 深度模型才换来 0.50 vs LAW-perception-free 的 0.61）；如果 KPI 是碰撞率或闭环 PDMS，它的收益才充分体现。

#### 4.1.2 增益归因：先验注入和选择机制各占多少

Table 3 允许做一次相对干净的归因（都以 LAW 基线 0.61 / 0.30 为起点）：

| 只加什么 | L2 | 碰撞 | 归因 |
|---|---|---|---|
| 只加意图（ID 2） | 0.55 | 0.25 | 多模态 + 选择机制单独贡献：L2 -0.06、碰撞 -0.05 |
| 只加深度+语义（ID 4） | 0.49 | 0.26 | 先验注入单独贡献：L2 **-0.12**、碰撞 -0.04 |
| 两者都加（ID 6） | 0.50 | **0.16** | 碰撞 -0.14，**超过两个单独贡献之和（-0.09）** |

三条判断：

1. **L2 的改善主要来自先验注入，不是选择机制。** ID 4 单靠深度+语义就把 L2 打到 0.49，已经追平需要标注的 LAW-perception-based。加了意图后 L2 反而退回 0.50。所以「L2 降 18%」这个卖点应该记在视觉基础模型先验的账上。
2. **碰撞率的改善来自两者的协同，且超线性。** 单独贡献 -0.05 和 -0.04，合起来 -0.14。这说明先验和选择机制是互补的：先验让潜表示里有物理信息，选择机制才能利用这些信息判断哪条轨迹安全。
3. **两个先验分工不同、不是同质的。** 深度先验（2→3）：L2 0.55→0.51 好、碰撞 0.25→0.29 **反而退化**；语义先验（3→6）：碰撞 0.29→0.16 大幅好、L2 几乎不变。论文把它们并称「spatial-semantic priors」，掩盖了这个分工，也回避了深度先验在碰撞率上的负作用。

#### 4.1.3 可比性折扣清单（读这篇数字前必须知道的六条）

这几条论文大多写了（诚实度不错），但分散在脚注和正文各处，容易漏。集中列一遍：

**折扣一：核心对照组的 backbone 不对等。** Table 1 脚注写明 **LAW 用 Swin-Tiny，其他方法（含 World4Drive）用 ResNet-50**。Swin-Tiny 与 ResNet-50 的容量和归纳偏置都不同，所以「World4Drive 0.50 vs LAW-perception-free 0.61」这个 18% 的差距里，有多少来自方法、有多少来自 backbone，无法拆开。

**折扣二：LAW 的所有数字都是本文作者自行复现的。** 论文 4.2 节明确写「Since LAW is not open-sourced, we reimplement and evaluate it under settings identical to ours」。Table 1 / 4 / 5 里的 LAW 全部如此。这不是作弊——作者写清楚了，而且「settings identical to ours」是负责任的做法——但它意味着**所有相对 LAW 的结论都无法被第三方独立验证**（见 7.5）。

**折扣三：夜间 L2 明确输给 LAW，而正文措辞遮住了它。** Table 4 里夜间 L2 是 **0.76 vs LAW 的 0.67**（本文差 13.4%），是全表唯一一个 L2 输的条件，而且恰好是最难的场景。正文写的是「Our approach **consistently** outperforms LAW across **almost all** environmental scenarios」——「almost all」技术上没说谎（4/5 个条件更好），但把唯一的反例藏进了限定词，且正文完全没解释这个反例。我在 4.5 节给了两个可能的归因（深度估计夜间失效 / 模型变保守导致偏离专家），论文没有提供能区分它们的证据。

**折扣四：Table 3 的 4→6 是取舍不是提升。** ID 4 → ID 6：L2 0.49 → 0.50（**退化**），碰撞 0.26 → 0.16（改善 38%）。论文写「adding intention modeling **substantially improves planning quality**」，这个表述会让读者以为两个指标都涨。诚实的表述应该是「以 0.01m 的 L2 代价取碰撞率降低 38%」。方向我认为是对的（安全 > 拟合专家），但描述不准确。

**折扣五：Table 6 里有一个全面更好的配置没当主结果。** ResNet-50 + dim 384（ID 4）：L2 0.49、碰撞 **0.10**，两项都优于主表的 0.50 / 0.16，而且 backbone 没变（还是 R50），在公平性上属同一档。用它当主结果，碰撞率会从 0.16 降到 0.10（-38%），L2 会追平 LAW-perception-based。

论文没这么做。我的推断是为了严格对齐 VAD-Tiny 配置（hidden dim 256），属于**主动的保守**，这一点应当算加分。但既然表里已经有这个数，主表加一行「Ours (dim 384)」并注明偏离对齐配置会更透明。反过来说，这也意味着**本文报的数字是这套方法的下界而非上界**。

**折扣六：闭环上 DiffusionDrive 仍然领先 3.0 PDMS，且多一个模态。** 85.1 vs 88.1。论文正文如实写了「with the exception of DiffusionDrive」，没有藏。要补充的是 DiffusionDrive 是 **C&L（相机 + 激光雷达）**，本文是纯相机——所以这 3.0 分里有多少来自 lidar、有多少来自方法，同样无法拆开。公平地说这对本文是有利的解释方向，但也不能反过来断言「同模态下本文会赢」，因为没有数据。

#### 4.1.4 一个论文没报、但影响结论的数

**收敛加速 3.75× 的口径是 epoch，不是墙钟时间。** Figure 1 横轴标明「same iterations」，所以这是「达到同等性能所需的 epoch 数之比」。但本文每个 iteration 里多了 6 路图像的 Metric3D v2 giant 推理 + Grounded-SAM 推理。

- 如果深度和伪语义**离线预计算并缓存**（在固定数据集上完全可行，大概率作者就是这么做的），那么额外开销是一次性的预处理，3.75× 基本站得住。
- 如果**在线跑**，实际墙钟加速会远小于 3.75×，甚至可能变成减速。

论文没说明是哪种。这个信息缺失直接影响「训练效率」这个卖点的可信度（见 5.1）。同样缺失的还有推理延迟、FPS、参数量、FLOPs —— 对一篇规划论文，不报实时性是明显的缺口。

#### 4.1.5 综合判断

**证据强度**：中上。两个 benchmark（开环 + 闭环）、6 张表、条件/操纵/可扩展性三个维度的消融，覆盖面是够的。Table 3 的 ID 5（有意图无世界模型反而退化）是全文最硬的一条证据，把「世界模型不可替代」钉死了。

**主要弱点**：不在数据本身，在**推理侧的核心机制缺少直接验证**。全文最重要的设计是 ScoreNet 在推理时替代真实未来潜做选择（2.2.4），而论文没报 Oracle 上界、没报 ScoreNet 与训练时 argmin 的一致率、没报模态选择频率分布。这三个数决定了「世界模型作为评分器」这个卖点在部署时兑现了多少，而它们都很容易测（见 5.6 / 7.6）。

**措辞倾向**：三处偏乐观（折扣三、折扣四，以及摘要/引言/正文里 18.1% / 18.2% / 18.0% 三个不一致的数字），但三个最硬的折扣项（backbone 不对等、LAW 自行复现、DiffusionDrive 例外）都主动写明了。整体属于**诚实但描述偶有拔高**，不属于误导。

<!--SECTION:limits-->

## 5. 局限与风险

**先说清楚证据来源**：这篇论文的 Conclusion 一节（5 节，正文最后 12 行）**完全没有写局限或 future work**——通篇是对贡献的复述。正文其他地方也没有 Limitations 小节。所以下面这一节几乎全部是**我的推断**，我会逐条标注，不把推断包装成论文的意思。

论文自陈的、勉强算局限的只有两处：一是 Figure 5 图注承认「不预测显式感知结果，可视化时用 ground truth 标注代替」；二是多次提到「ablation in supplementary material」（ $n$ 的选择、其他损失形式），也就是这些消融正文没给，读者看不到。

### 5.1 【推断】两个外部大模型：推理成本与误差传播

这是认为最实际的问题，而论文完全没提。

**Metric3D v2 giant 在推理时也必须跑。** 语义分支（Grounded-SAM）只在训练时产伪标签，训完可以扔；但 3D 位置编码 $E\_t = \text{MLP}(\text{SPE}(P\_t))$ 是 $\hat{F}\_t = F\_t + E\_t$ 的组成部分， $P\_t$ 来自 $D\_t$， $D\_t$ 来自 Metric3D v2。所以部署时的链路是「Metric3D v2 giant + ResNet-50 + 整个规划网络」，而不是论文实现细节里读起来的那个轻量 VAD-Tiny 级配置。

具体成本论文一个数都没给：没有 FPS、没有延迟、没有参数量、没有 FLOPs。这对一篇自动驾驶规划论文是个明显的缺口——规划要实时。对照本仓库的 [Epona](2025-epona.md)，那篇是明确报了推理延迟的（因为它的卖点之一就是 MST+TrajDiT 可当实时规划器）。

**3.75× 收敛加速的口径需要打折。** 论文的加速是按 epoch 数算的（Figure 1 横轴写明「same iterations」），但每个 iteration 里多了 6 路图像的 giant 级深度推理 + Grounded-SAM 推理。如果深度和语义可以离线预计算并缓存（这在固定数据集上完全可行，而且大概率作者就是这么做的），那么训练时的额外开销主要是一次性的预处理和磁盘 IO，3.75× 基本站得住；如果是在线跑，实际墙钟时间的加速会远小于 3.75×。论文没说是哪种，这个信息缺失影响了这个卖点的可信度。

**误差传播是单向且无纠错的。** 前投影的设计（见 2.1.3）把每个像素锁定到一个确定 3D 位置。深度错了，位置编码就错，而且下游没有任何机制能发现或纠正——不像 PETR 的后投影至少保留了一串候选深度让 object query 去选。Table 4 的夜间 L2 退化（0.76 vs LAW 0.67）我认为就是这个脆弱性的实证。

**这条链路上还有一个隐含的域适配风险**：Metric3D v2 的度量深度精度依赖内参归一化，nuScenes 和 NAVSIM 的相机内参都在它的训练分布里。换到内参差异大的车型或传感器配置上，深度精度会怎样，论文没测。

### 5.2 【推断】伪语义标签的噪声与覆盖

论文只写了一句降噪措施：「we only keep labels with high confidence to reduce incorrect labeling」。这句话背后有几个没说的：

- **置信度阈值是多少？** 没给。这个阈值直接决定了「噪声 vs 覆盖率」的取舍点，是个关键超参却完全没消融。
- **prompt 是什么？类别数 $C$ 是多少？** 都没给。这决定了语义监督覆盖哪些物体——prompt 之外的类别完全不在监督里。施工锥、倒下的树、异形障碍物这类长尾物体，Grounding DINO 大概率检不出或置信度低于阈值，于是**恰恰是最危险的障碍物最可能没有语义监督**。
- **低置信度区域怎么处理？** 按标准做法应该是 ignore（不算损失），但论文没说。如果是当背景类算损失，那就是在教模型「这里没东西」，比不监督更糟。

考虑到 $\mathcal{L}_{sem}$ 的权重只有 0.2，而 Table 3 显示语义先验带来了碰撞率从 0.29 到 0.16 的最大单项改善，这个模块的实际重要性和它的描述详细度严重不匹配。

### 5.3 【推断】K=6 意图的覆盖度，以及长尾模态的训练不足

**K 没有被消融。** $K=6$ 是默认值，论文既没解释为什么是 6，也没测 K=3 / 12 / 24 的效果。而 K 直接控制两件事：候选轨迹的多样性（覆盖度）和推理开销（predictor 要跑 K 次）。

**6 个意图对精细横向控制大概不够。** 意图点是词表端点的 k-means 中心，6 个点在一个命令类型下大概覆盖「不同速度 × 略微不同的横向偏移」。窄道避让、加塞、绕过路边停车这类需要厘米级横向决策的场景，最近的意图点可能偏差很大。虽然后续的 cross-attention 会用场景约束修正轨迹（见 2.3 公式 5 的分析），但意图点作为 query 的初始化，其分辨率仍然限制了输出的多样性。

**长尾模态训练不足的正反馈风险。** 这条我在 2.2.4 已经推过，这里归纳： $\mathcal{L}_{recon}$ 只优化被选中的那一个模态 → 常见行为（直行）对应的模态被选中最多、未来预测训得最好 → 想象质量高 → ScoreNet 更容易给它高分 → 更常被选中。Table 5 的数据和这个推断一致（直行 L2 -0.10 / CR -0.15，右转只有 L2 -0.02 / CR -0.03）。

如果这个正反馈确实存在，它的后果是模型在需要非常规操作的场景（紧急避让、非标准路口）里倾向于退回常见模态，而那正是最需要多模态能力的时候。验证方法很简单——统计各模态被选中的频率分布，看它有多集中。论文没做。

### 5.4 【推断】n=3 的选择缺少正文证据，且与历史窗口不匹配

$n=3$ （2Hz 下是 1.5 秒）的消融在补充材料里，正文读者看不到。这个超参对 Selector 的有效性至关重要：太短则不同意图的未来太相似、Selector 分不开；太长则预测不可靠。

更值得注意的是一个**不对称**：历史窗口只有 1 帧（公式 4 只用 $\hat{F}_{t-1}$ ），预测跨度是 3 帧。用 0.5 秒的历史差分去推 1.5 秒后的状态，加速度和更高阶的运动信息基本没有。历史窗口长度论文完全没消融——我认为这是比 $n$ 更值得测的一个维度。

### 5.5 【推断】开环 L2 / 碰撞率本身的度量缺陷

这不是本文独有的问题，但本文的实验结论受它影响很大，必须说清。

**L2 度量的是「像不像专家」，不是「开得好不好」。** 同一场景下多种开法都合理（这正是本文「多模态」的前提），但 L2 只有一个参考答案。这造成一个内在矛盾：**本文的多模态设计追求「选出最安全的」，L2 却奖励「选出最像专家的」**。Table 3 的 4→6（L2 +0.01、CR -0.10）和 Table 4 的夜间（L2 +0.09、CR -0.14）都是这个矛盾的直接表现——模型选了更安全但不那么像专家的轨迹，L2 就惩罚它。

所以我倾向于认为 Table 4 夜间那个 L2 退化，**部分是度量问题而非纯粹的能力退化**。但这个辩护只能到此为止：论文没提供任何能区分「保守但安全」和「真的开错了」的证据（比如夜间的 DAC、TTC，或者失败案例统计），所以我无法排除深度估计在夜间失效导致的真实能力下降。这也是我在 4.5 节把它同时归因于两个原因的原因。

**开环碰撞率也有已知问题。** BEV-Planner 那篇（本文 Table 1 里也在）证明了 nuScenes 开环存在严重的捷径：光靠 ego status（历史速度加速度）就能刷出很好的 L2。而且开环碰撞检测是把预测轨迹叠到**静态的**真实场景上——其他车辆不会对自车的动作做出反应，所以「碰撞率」既高估（真实场景里对方会避让）又低估（自车动作会引发连锁反应）。

本文跑了 NAVSIM 闭环，这是一个有力的补充。但要注意 NAVSIM 也是 non-reactive 的（数据驱动的非反应式仿真），只是比 nuScenes 开环更接近真实。真正的闭环（CARLA / Bench2Drive 这类反应式仿真）论文没测。

### 5.6 【推断】ScoreNet 的可靠性未被单独验证（我认为最重要的实验缺口）

2.2.4 已经详细展开了机制，这里只列缺失的实验：

1. **Oracle 上界缺失**：推理时也给真实未来潜、用 argmin 选，性能是多少？这个数减去实际的 85.1 / 0.50，就是蒸馏损失量。跑这个实验只需要改几行推理代码，不做说不过去。
2. **ScoreNet Top-1 一致率缺失**：ScoreNet 的 argmax 有多少比例和训练时的 argmin 索引 $j$ 一致？如果只有 30-40%，那「世界模型评分」这个卖点在推理时基本没兑现，性能提升主要来自表示质量。
3. **ScoreNet 分数分布缺失**：分数是尖锐的（明确偏好一个模态）还是平坦的（几乎随机）？

这三个缺失让「世界模型作为评分器」这个核心卖点在**推理侧**缺少直接证据。间接证据是有的——Table 3 的 ID 5 vs ID 6（碰撞 0.36 vs 0.16）说明选择机制整体有效——但这个对比里 ID 5 是「完全没有世界模型」，无法区分「ScoreNet 选得好」和「有世界模型的自监督让表示变好了」这两个贡献。

### 5.7 【推断】可解释性与工程可诊断性的代价

Figure 5 的图注坦承不输出显式感知结果。这带来的问题不只是画图麻烦：

- **出问题时无法定位。** 系统撞了一次，是没看见（潜表示里没编码那个障碍）？看见了但深度错了（位置编码偏了）？还是都对但 ScoreNet 选错了模态？没有中间输出，这三种情况无法区分。
- **无法做安全兜底。** 量产系统通常有独立的安全层（比如基于规则的碰撞检查）覆盖在学习模型之上，这需要显式的障碍物位置。本文的架构不提供这个接口。
- **法规与责任认定。** 事故分析需要能重建系统当时「认为」环境是什么样。潜表示不可读，这条路走不通。

需要说明的是，这些是**这条技术路线的固有代价**，不是本文的实现缺陷。而且它是可以缓解的——语义头本来就在训练时存在，推理时留着它就能输出语义分割图；深度也已经有了。所以本文其实有能力提供中间输出，只是没做（也没提）。这算是一个低成本的改进方向。

### 5.8 一个方法层面的开放问题

$\mathcal{L}_{recon}$ 只优化被选中的模态，这个设计在优化上是合理的（不想强迫所有模态都预测出同一个真实未来），但它导致 K-1 个模态的未来预测头训练信号极少。而 ScoreNet 的输入恰恰是这 K 份未来潜——它要从「1 份训得好 + 5 份训得差」的集合里做判别。

这里存在一个可能的**捷径风险**：ScoreNet 可能学到的不是「哪个未来更真实」，而是「哪个未来看起来训练得更充分」（比如特征范数更大、更结构化）。这两个信号在训练分布上高度相关，所以损失会降下去，但泛化性质完全不同。我没有证据支持这个猜测，只是指出它是一个未被排除的可能，而且第 5.6 节的 Top-1 一致率实验能部分回答它。

<!--SECTION:lineage-->

## 方法谱系

### 直接前驱

**LAW（ICLR 2025）—— 唯一的直接前驱，也是全文的对照基线。** 本文的每一个改动都是针对 LAW 的：LAW 提出「潜世界模型 + 时序自监督」实现免感知标注端到端规划，本文接受这个框架，改三处（潜表示注入空间语义先验、单模态改多模态意图、世界模型从表示学习脚手架改成轨迹评分器）。Table 3 的 ID 1 就是 LAW。LAW 未开源，本文自行复现。

**VADv2 —— 轨迹词表的来源。** 本文的 $V \in \mathbb{R}^{8192\times S\times 2}$ 和「把规划当词表上的分类/打分」的思路来自 VADv2。但 VADv2 需要感知标注，且它的打分是学出来的概率分布；本文只借词表这个数据结构，打分机制换成了世界模型。

**PETR —— 3D 位置编码的来源，也是本文明确对照的技术选择。** 本文 3.2.2 明确写「Inspired by this concept... In contrast to PETR, we adopt a forward projection approach」。后投影 vs 前投影的取舍见 2.1.3。

**Metric3D v2 / Grounded-SAM —— 两个被当作先验来源的视觉基础模型。** 都是冻结使用，不参与训练。

**VAD / VAD-Tiny —— 实现配置的对齐对象。** 本文 nuScenes 上「Following the VAD-Tiny configuration」，backbone、分辨率、hidden dim 都跟它对齐。开源代码也是从 VAD 代码库改造来的（见第 7 节）。

### 同期与旁支

**VaVAM** 走的是另一条免标注路线：训一个自回归视频生成模型，用它学到的表示直接出轨迹。本文和它共享「用生成/预测任务代替感知标注」的思路，但 VaVAM 的表示学习发生在像素级视频生成上（贵），本文在潜空间（便宜）。

**DiffusionDrive / GoalFlow** 用扩散/流匹配生成多模态轨迹。它们和本文都在做「多模态轨迹 + 选择」，但两点不同：一是它们需要感知标注；二是它们的多模态来自生成模型的随机性，本文的多模态来自离散意图点。DiffusionDrive 是本文在 NAVSIM 上唯一没超过的方法（88.1 vs 85.1）。

**Hydra-MDP** 用多目标蒸馏给轨迹打分——这个「打分」的思路和本文的 ScoreNet 有相似之处，但 Hydra-MDP 的教师是规则式的仿真评估器（需要环境模型），本文的教师是「真实未来潜表示」（自监督）。

**BEV-Planner** 是一个方法论警示：它证明了 nuScenes 开环有严重捷径。本文把它列进 Table 1（L2 0.55 / 碰撞 0.59），碰撞率是全表倒数第三，正好说明「L2 好不等于安全」。

### 本仓库内的对照

| 论文 | 关系 | 说明 |
|---|---|---|
| [Epona](2025-epona.md) | 同期，同为 ICCV 2025 驾驶世界模型 | 时间自回归 + 空间扩散，生成与规划双输出。和本文的对照是全仓库里最有信息量的一组（见第 6 节） |
| [GeoDrive](2025-geodrive.md) | 同期，纯生成路线 | 用 MonST3R 点云渲染引导视频扩散，做可控生成与场景编辑，不做规划 |
| [X-Foresight](2026-x-foresight.md) | 后续 | 未核实与本文的具体关系 |
| [Xiaomi Auto World Model](2026-xiaomi-auto-world-model.md) | 后续 | 未核实与本文的具体关系 |
| [DreamZero](2026-dreamzero.md) | 后续 | 未核实与本文的具体关系 |

一个跨方向的观察：本文的 3D 位置编码依赖单目度量深度，这和 3D 重建方向近两年的主线（DUSt3R 系的前馈点图预测）在技术上是邻居——[GeoDrive](2025-geodrive.md) 用 MonST3R 做同一件事的思路更直接。**「用 3D 基础模型给下游任务注入几何先验」正在成为 2025-2026 的通用手法**，本文和 GeoDrive 是这个手法在驾驶世界模型上的两个不同切入点（本文进位置编码、GeoDrive 进生成条件）。

### 本文的位置

放在世界模型的谱系里，本文占的是一个**分叉点**而不是延续点：

```
                驾驶世界模型
                     │
      ┌──────────────┴──────────────┐
   生成路线                      潜表示路线
（预测像素/token）              （预测抽象特征）
      │                              │
 DriveDreamer                      LAW
 Vista / GAIA-1                     │
 GeoDrive ─── 可控编辑        ┌──────┴──────┐
 Epona ─── 生成+规划双输出   表示学习    决策组件
      │                    （LAW：世界   （World4Drive：
  目标：仿真/数据增强/         模型训完     世界模型在推理
       可控生成                退场）      时参与选轨迹）
```

本文的独特性在最右下角那个位置：**世界模型不生成任何可视化产物、也不只是训练时的脚手架，它（通过 ScoreNet 这个代理）参与推理时的决策。** 据我目前看到的，这个定位在 2025 年是新的。

<!--SECTION:compare-->

## 6. 与相似方法对比

### 6.1 横向对比表

| 维度 | World4Drive | LAW | Epona | GeoDrive | DiffusionDrive | VADv2 |
|---|---|---|---|---|---|---|
| **世界模型的角色** | 轨迹**评分器**（推理时经 ScoreNet 参与决策） | 表示学习**脚手架**（推理时退场） | **生成器 + 规划器**（双输出，可拆开单独用） | 纯**生成器**（不做规划） | 无世界模型（扩散直接出轨迹） | 无世界模型（概率打分） |
| **预测空间** | 潜特征（ $M\times h\times w\times D$，视图空间） | 潜特征（紧凑 token） | 像素（VisDiT）+ 轨迹（TrajDiT），连续潜空间 | 像素（视频） | 轨迹空间 | 轨迹词表空间 |
| **是否需要人工感知标注** | **否** | 否（perception-free 版） | 否（自监督视频 + 轨迹） | 否（用 MonST3R 几何 + 2D 框做 dynamic editing） | **是** | **是** |
| **多模态机制** | K=6 离散意图点（词表端点 k-means）+ 世界模型选择 | 无（单模态） | 扩散采样的随机性 | 无（用户给定相机轨迹，属可控而非多模态） | 截断扩散采样 | 词表上的概率分布 |
| **几何先验来源** | Metric3D v2 giant 度量深度 → 3D 位置编码（前投影） | 无显式几何 | 无显式几何（隐含在视频生成里） | MonST3R 点云 → 渲染引导视频 | 无（靠感知标注） | 无（靠感知标注） |
| **语义先验来源** | Grounded-SAM 伪标签 + 交叉熵 | 无 | 无 | 无 | 感知标注 | 感知标注 |
| **主要输出** | 1 条规划轨迹（无可视化中间量） | 1 条规划轨迹 | 长视频（实测 120s/600 帧）+ 轨迹 | 可控驾驶视频 | 1 条规划轨迹 | 1 条规划轨迹 |
| **nuScenes L2 / CR** | 0.50 / **0.16** | 0.61 / 0.30（免标注版） | 未在本文对照表中 | 不做规划 | 未在本文 Table 1 中 | 未在本文 Table 1 中 |
| **NAVSIM PDMS** | 85.1（仅相机） | 83.8（仅相机） | 未在本文对照表中 | 不适用 | **88.1**（相机+lidar） | 80.9（相机+lidar） |
| **推理成本特征** | 中：需跑 Metric3D giant + K=6 次未来预测；论文未报延迟 | 低 | 高（视频生成）/ 中（只用规划分支） | 很高（视频扩散） | 中（截断扩散，步数少） | 低 |
| **训练资源** | 8× 3090，12 epoch（nuScenes） | 未核实 | 未核实（用 DeepSpeed） | 未核实 | 未核实 | 未核实 |
| **开源状态** | 全开源，Apache-2.0 | **未开源** | 全开源，MIT | **空壳仓库**（承诺未兑现） | 未核实 | 未核实 |

表中「未核实」的项我没有在本文或本仓库已有材料里找到可靠数据，不猜。

### 6.2 三个「驾驶世界模型」的目标完全不同

World4Drive、[Epona](2025-epona.md)、[GeoDrive](2025-geodrive.md) 都在 2025 年前后发表，都自称驾驶世界模型，但它们要解决的问题几乎没有交集。把这三篇拉开讲清，比任何单篇的细节都更有助于理解这个方向。

**World4Drive：世界模型是决策工具，越轻越好。**

目标是**规划**。「想象未来」这个动作纯粹为了给候选轨迹排序，所以想象的内容不需要人能看懂——在潜空间算个 MSE 就够了。它主动放弃了生成能力（换来算力）、放弃了可视化（换来简洁）、放弃了可解释性（这是代价）。评价它的指标是 L2 / 碰撞率 / PDMS。

**Epona：世界模型同时是生成器和规划器，解耦是核心。**

目标是**长时序高保真生成 + 顺带能规划**。它把「因果时序建模」（MST，自回归）和「细粒度未来生成」（DiT，扩散）解耦，好处是能自回归生成任意长的视频（实测 120 秒），而且因为轨迹分支（TrajDiT）和视觉分支（VisDiT）是独立的两个 DiT，MST+TrajDiT 可以单独抽出来当实时运动规划器用。评价它的指标是 FID / FVD（生成）+ L2 / PDMS（规划）两套。

和 World4Drive 的关键分野：**Epona 的世界模型生成像素，World4Drive 的不生成。** 这直接决定了两者的成本结构和用途——Epona 能做仿真、能做数据增强、能可视化；World4Drive 只能出一条轨迹。反过来，World4Drive 的规划链路便宜得多。

**GeoDrive：世界模型是可控的场景编辑器，几何正确性是核心。**

目标是**按用户指定的相机轨迹生成几何一致的驾驶视频**，完全不做规划。做法是先用 MonST3R 从首帧重建度量点云，按目标轨迹投影渲染出「几何对但画质破碎」的引导视频，再用冻结的 CogVideoX 精修。评价它的指标是 FID / FVD / LPIPS / PSNR（生成质量）+ ADE / FDE（轨迹跟随精度）。

和另两篇的关键分野：**GeoDrive 的输入里有一个「用户想要的轨迹」，输出是那条轨迹下的视频。** 它是从动作到观测；World4Drive 是从观测到动作（虽然中间过了一趟「想象观测」）；Epona 两个方向都做。

**一个有意思的交叉点**：GeoDrive 和 World4Drive 都用了一个 3D 基础模型来提供几何（MonST3R vs Metric3D v2），但用法完全相反——GeoDrive 把几何**渲染成图像**当生成条件（显式、可视化），World4Drive 把几何**编码成位置编码**注入特征（隐式、不可视化）。这两种「几何先验注入方式」的取舍值得单独琢磨：显式渲染保留了可解释性但引入了渲染伪影，隐式编码更紧凑但错误无法被发现（正是 5.1 讲的那个问题）。

**三者共同的时代特征**：都不需要人工感知标注，都靠某个预训练大模型顶掉了标注的位置（Metric3D v2 / 视频生成先验 / MonST3R + CogVideoX）。这不是巧合——2025 年的驾驶世界模型基本都在做同一件事：**把标注成本转移到通用基础模型的预训练上。**

### 6.3 适用区间判断

**选 World4Drive 的场景**：

- 目标明确是**规划**，不需要生成、仿真或可视化。
- 有专家轨迹数据但**没有（或不想花钱做）3D 框和 HD 地图标注**。这是它最大的优势场景。
- **安全性优先于轨迹拟合精度**。它的强项是碰撞率（0.16%，全表最低）而不是 L2（0.50m，比 perception-based LAW 略差）。如果 KPI 是 L2，它的性价比会打折。
- 计算预算能容纳一个 giant 级深度模型在推理链路上。如果不能，这套方法要么换个小深度模型（精度会掉，论文没测），要么走不通。
- **不要求中间感知输出**。如果有安全兜底层需要显式障碍物位置，这个架构不提供接口（虽然可以低成本改造，见 5.7）。

**选 Epona 的场景**：需要生成能力——做仿真环境、做数据增强、做长视频预测。或者需要一个能同时给出「未来会怎样」和「我该怎么开」的系统。也适合需要可视化中间结果的调试场景。

**选 GeoDrive 的场景**：需要按指定轨迹生成视频，比如做 counterfactual 分析（「如果当时向左避让会怎样」）、做闭环仿真的渲染器、做数据增强时精确控制视角。完全不适合直接用来规划。注意它目前是空壳仓库，不能复现。

**选 DiffusionDrive 类方法的场景**：如果标注不是瓶颈（已有成熟标注流程或愿意付费），而且想要最好的闭环性能，DiffusionDrive 的 88.1 PDMS 仍然领先本文 3.0 分。多一路 lidar 也提供了额外的鲁棒性。

**什么情况下都不选这三篇**：需要在**反应式闭环**里验证的场景。三篇都只在开环 nuScenes 或非反应式 NAVSIM 上评测过，CARLA / Bench2Drive 这类反应式仿真的表现全部未知。

### 6.4 如果要在本文基础上做改进，优先级排序

按「投入产出比」排：

1. **补 Oracle 上界和 ScoreNet Top-1 一致率**（5.6）。改几行推理代码，直接回答核心卖点在推理侧是否成立。
2. **推理时输出语义分割图**（5.7）。语义头训练时已经存在，推理时留着几乎不增加成本，换来可诊断性。
3. **消融 K 和历史窗口长度**（5.3 / 5.4）。K 关系到多模态覆盖度和成本，历史窗口只有 1 帧看起来太短。
4. **报延迟和 FLOPs**（5.1）。规划论文不报实时性是硬伤。
5. **换更轻的深度模型试试**（5.1）。giant → base/small，看性能掉多少。如果掉得不多，部署可行性大幅改善。
6. **让 $\mathcal{L}_{recon}$ 覆盖所有模态**（5.8）。比如加权而非硬选，缓解长尾模态训练不足和 ScoreNet 的潜在捷径。

<!--SECTION:repro-->

## 7. 复现判断

**总体判断：可复现，但有三个需要提前处理的坑。** 在本仓库追踪的驾驶世界模型里，这篇的开源完整度是靠前的（对比 [GeoDrive](2025-geodrive.md) 的空壳仓库、LAW 的完全未开源）。

### 7.1 开源状态（2026-08-03 已核实）

| 项 | 状态 |
|---|---|
| 仓库 | `ucaszyp/World4Drive` |
| 默认分支 | **master**（不是 main） |
| License | Apache-2.0 |
| Stars | 101 |
| 最后 push | 2025-12-31 |
| 仓库规模 | 450 blobs |
| 训练代码 | 有 |
| 评测代码 | 有 |
| 文档 | `docs/train_eval.md` 提供完整训练与评测流程 |

默认分支是 `master` 这一点值得注意——`git clone` 后直接就在 master 上，但任何写死 `main` 的自动化脚本（CI、submodule 引用、`git checkout main`）都会失败。

### 7.2 坑一：文档和配置路径仍是 VAD 的（最需要注意）

`docs/train_eval.md` 里仍然写着「**Train VAD with 8 GPUs**」，并引用 `projects/configs/VAD/VAD_base.py`。

这说明代码库是**从 VAD 直接改造而来、没有完全改名**。这不是致命问题（VAD-Tiny 本来就是本文对齐的配置基线，见 2.4.2），但复现时必须：

1. **自己核对配置文件路径**：文档里的 `VAD_base.py` 大概率不是本文实际用的配置（本文对齐的是 VAD-**Tiny**，且改了 hidden dim、加了新模块）。要在 `projects/configs/` 下找真正对应 World4Drive 的配置文件，或者读配置里的模型定义确认是不是含 world model selector / intention encoder。
2. **确认命令里的模型名**：文档的训练命令可能还是 VAD 的入口，需要核对它实际加载的 config 和网络类名。
3. **警惕残留的 VAD 依赖**：VAD 需要感知标注（地图、检测框），如果配置里还留着这些 head 或 dataloader 字段，可能会要求 nuScenes 的标注文件——而本文的卖点恰恰是不需要它们。这里要分清「代码需要的」和「方法需要的」。

### 7.3 坑二：外部大模型权重

需要自己准备两个视觉基础模型：

| 模型 | 版本 | 用途 | 是否推理时需要 |
|---|---|---|---|
| Metric3D v2 | **giant** | 多视图度量深度 → 3D 位置编码 | **是**（不可省） |
| Grounded-SAM | 未指定具体版本 | 伪语义标签 | 否（只在训练时产标签） |

两个都是公开可获取的，但要注意：

- **Metric3D v2 giant 的权重较大**，且推理时也要挂在链路上（见 5.1）。如果只想快速验证 pipeline，可以先试小一号的模型，但结果不会对齐论文。
- **Grounded-SAM 的 prompt 和置信度阈值论文没给**（见 5.2）。如果仓库代码里没硬编码这两个值，就需要自己猜——这会直接影响 $\mathcal{L}_{sem}$ 的质量，进而影响碰撞率（Table 3 显示语义先验的碰撞率贡献最大）。**这是我认为最可能导致复现结果对不上的地方**，clone 后应该优先去代码里找这两个值。
- **强烈建议离线预计算并缓存深度和伪语义**。6 路图像 × 每帧跑两个大模型，在线做会让训练慢到不可接受（也与 3.75× 收敛加速的口径有关，见 5.1）。

### 7.4 坑三：硬件

论文配置是 **8× NVIDIA 3090（24GB），nuScenes 上总 batch 8**，即**每卡 1 个样本**。这个配置的含义：

- 显存基本打满。单卡或 batch 更小的复现大概会 OOM 或需要梯度累积 + 调 lr。
- 如果用更大显存的卡（A100 80G / H100），可以增大 batch，但要相应调学习率（原始 lr 5e-5 是配 batch 8 的），否则结果不可比。
- NAVSIM 那边宽松得多（总 batch 64，输入只有一张拼接图 + ResNet-34），单卡也许可行。

### 7.5 预期能复现的与不能的

**大概能复现**：nuScenes 的主结果（L2 0.50 / CR 0.16）——前提是配置对上、两个基础模型对上、prompt 和阈值对上。NAVSIM 的 85.1 PDMS 同理，而且资源要求更低，适合先跑通这一路。

**大概不能直接复现**：Table 1 / 4 / 5 里所有 **LAW 的数字**。LAW 未开源，那些数字是本文作者自己复现的（且用 Swin-Tiny backbone），你要么信任论文报的值，要么自己再复现一遍 LAW（成本很高）。这意味着**「相比 LAW 提升多少」这类相对结论无法独立验证**，只能验证 World4Drive 自身的绝对数值。

**论文没给、需要自己补的**： $n$ 的消融、其他损失形式的消融（论文说在补充材料，正文没有）、focal loss 超参、语义类别数 $C$、置信度阈值、NAVSIM 的学习率、任何延迟/FLOPs 数据。

### 7.6 一个低成本的高价值复现路径

如果时间有限，我建议这个顺序：

1. **先跑 NAVSIM**（资源要求低、epoch 虽多但单步便宜），验证 pipeline 能通、PDMS 能到 85 左右。
2. **跑 5.6 那两个缺失实验**（Oracle 上界 + ScoreNet Top-1 一致率）。这是全文最重要的未回答问题，而在已有代码上加这两个 metric 的工作量很小——推理时把真实未来帧也过一遍 context encoder，然后一边 argmin 一边 argmax，比一下。
3. **统计各模态被选中的频率分布**（5.3 的长尾正反馈假设）。同样只是加个计数器。
4. 有余力再上 nuScenes 主结果。

这个顺序的好处是：前三步的产出（回答论文没回答的问题）比第四步（复现已知数字）信息量更大。

<!--SECTION:next-->

## 8. 后续动作

### 8.1 需要读的论文

按优先级：

1. **LAW（ICLR 2025, Enhancing End-to-End Autonomous Driving with Latent World Model）—— 必读。** 本文所有对照的基线，不读它无法判断本文三个改动各自的分量。未开源，只能读论文。
2. **VADv2 —— 读轨迹词表那部分。** 本文的 $N=8192$ 词表和意图点构造直接来自它。
3. **PETR —— 读 3D 位置编码那节。** 本文明确对照的技术选择（后投影 vs 前投影），理解它才能理解 2.1.3 那个取舍的分量。
4. **DiffusionDrive（CVPR 2025）—— 本文在 NAVSIM 上唯一没超过的方法（88.1 vs 85.1）。** 值得搞清那 3.0 分差在哪，以及有多少来自 lidar。
5. **Metric3D v2 —— 至少读它的度量深度是怎么做到跨数据集的**（内参归一化那套），因为本文的几何精度上限完全由它决定。
6. **BEV-Planner（Is Ego Status All You Need?）—— 方法论必读。** 它解释了为什么 nuScenes 开环 L2 不可全信，直接影响怎么读本文的 Table 1 / 3 / 4。

本仓库内可以立刻交叉对照的：[Epona](2025-epona.md)（同期，生成+规划双输出）、[GeoDrive](2025-geodrive.md)（同期，纯生成，同样用 3D 基础模型注入几何）。这三篇的对照已经写在第 6.2 节。

### 8.2 需要验证的技术点

**最高优先级（能改变对本文核心卖点的判断）**：

- **ScoreNet 的 Oracle 上界与 Top-1 一致率**（5.6）。这是全文最大的实验缺口。如果 Top-1 一致率很低，「世界模型作为评分器」在推理时基本没兑现，本文的贡献要重新归因到「表示质量」上。
- **各模态被选中的频率分布**（5.3）。验证长尾正反馈假设。如果分布极度集中在 1-2 个模态上，「多模态」这个卖点在实际运行时是打折的。

**中优先级**：

- $n=3$ 和历史窗口长度的敏感性（5.4）。历史只有 1 帧、预测跨 3 帧，这个不对称我怀疑不是最优。
- $K$ 的敏感性（5.3）。论文完全没测。
- Grounded-SAM 的 prompt 和置信度阈值（5.2）。先去代码里找，找不到就是复现的主要不确定性来源。
- Metric3D v2 换成小模型后性能掉多少（5.1）。决定这套方法的部署可行性。

**低优先级但有信息量**：

- 夜间 L2 退化的归因（4.5 / 5.5）。是深度估计在低光下失效，还是模型变保守导致偏离专家？测一下夜间的深度误差、和夜间轨迹的速度分布就能分开。
- dim=384 配置（Table 6 ID 4，L2 0.49 / CR 0.10）在 NAVSIM 上的表现。如果也更好，那本文的主结果确实是保守报的。

### 8.3 可以借用到自己工作上的想法

- **「用真实后果当裁判、把裁判能力蒸馏进一个可部署的评分头」这个模式**（2.2.1 第三步 + 2.2.4）。这个模式不限于驾驶。任何「候选动作多、好坏难标注、但真实后果可观测」的任务都能套：轨迹优化、机器人操作、甚至离线 RL 里的动作选择。关键约束是训练时能拿到后果、推理时拿不到，所以必须蒸馏。
- **前投影 vs 后投影的取舍逻辑**（2.1.3）。当你有标注可以消解歧义时用后投影（保留容错），没标注时用前投影 + 一个可信的先验模型（换来确定性，代价是脆弱）。这个判断规则在很多「几何注入」场景里通用。
- **保留上一帧真实特征当 K/V 而不是用随机 query 做时序聚合**（2.3 公式 4）。这个改动很小、很通用，凡是需要逐位置时序对应关系的任务都值得试。反过来，需要抽象、需要帧不变表示的任务仍然该用随机 query。
- **不对称的缩放收益**（3.4 / Table 6）。「backbone 容量买精度、表示维度买安全性」这个观察如果在别的任务上也成立，那么资源分配就有了依据。这个值得在自己的模型上验一下。

### 8.4 本文档待补的 unknown

以下项我没有可靠来源，明确标为未核实，不猜：

- 语义类别数 $C$、Grounded-SAM 的 prompt 内容、置信度阈值 —— 论文未给。
- focal loss 的 $\gamma$ / $\alpha$ 超参 —— 论文未给。
- $n$ 的消融数据、其他损失形式的消融数据 —— 论文说在补充材料，正文没有，本次未读补充材料。
- NAVSIM 的学习率 —— 论文未给。
- 端到端推理延迟、FPS、参数量、FLOPs —— 论文完全未报。
- 深度和语义是否离线预计算 —— 论文未说明，影响 3.75× 加速的口径解读。
- Table 6 中 dim 的具体含义确认（正文一处写「from 125 to 256 and 384」，表里是 128，应为笔误；本文档按表里的 128 采用）。
- [X-Foresight](2026-x-foresight.md)、[Xiaomi Auto World Model](2026-xiaomi-auto-world-model.md)、[DreamZero](2026-dreamzero.md) 与本文的具体谱系关系 —— 本次未核实，谱系表里已标注。
- Epona / GeoDrive / DiffusionDrive / VADv2 的训练资源与部分推理成本 —— 第 6.1 节表格里标为「未核实」。
