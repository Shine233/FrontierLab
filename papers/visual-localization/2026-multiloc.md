---
type: paper-analysis
title: "MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization"
short_name: "MultiLoc"
year: 2026
venue: "arXiv"
arxiv: "2603.27170"
paper_url: "https://arxiv.org/abs/2603.27170"
pdf_url: "https://arxiv.org/pdf/2603.27170"
code: ""
github: ""
open_source: false
license: ""  # 未核到：摘要承诺 Code will be made publicly available，但 abs 页无链接、未找到仓库
training_open_source: "false"
oss_last_checked: 2026-08-03  # 2026-08-03 核实：arXiv abs 页（2603.27170）无 code 或项目页链接，摘要末句为「Code will be made publicly available」，属承诺未兑现；探测 nobeldang/MultiLoc 等候选仓库均 404。论文用 Springer LNCS 排版（疑投 ECCV），但 Comments 字段为空，venue 记 arXiv
direction: [visual-localization]
method_family: [relative-pose-regression, multi-view-guided, vggt-based, covisibility-retrieval]
tasks: [visual-relocalization, relative-camera-pose-estimation, absolute-camera-pose-estimation]
datasets: [Cambridge-Landmarks, WaySpots, Indoor6, MegaDepth-1500, ScanNet-1500, ACID, Co3D, DL3DV, VKITTI2, BlendedMVS, RealEstate10K, ARKitScenes]
metrics: [AUC@5, AUC@10, AUC@20, median-translation-error, median-rotation-error, latency, FPS]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Clemson University]
key_idea: "把 RPR 从「逐对回归」升级成「多视图联合回归」：一次前馈吃进 k 张带位姿的参考图 + 1 张 query，参考图外参经 MLP 编码成 camera token 并在每层 frame attention 后反复注入，让 query token 直接被全局几何上下文接地；参考图用共视性检索（MegaLoc）而非传统 VPR 选取，因为位姿估计要的是 3D 表面重叠而非地理相近。"
supersedes: []
builds_on: [2025-vggt, 2025-reloc3r]
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#triangulation, basics-3d-geometry#scale-ambiguity, basics-deep-learning#attention, basics-deep-learning#vit]
updated: 2026-08-03
---

# MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization

<!--SECTION:prereq-->

## 前置知识

- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 全篇的输入输出都是位姿：参考图的外参 $p\_i \in SE(3)$ 被展平成 $\mathbb{R}^{12}$ 喂进网络，camera head 同时吐出四元数、平移和焦距 $f\_x, f\_y$ 。不熟悉内参 $K$ 与外参 $[R \mid t]$ 的约定，2.1 与 2.3 读不动。
- [3. 三角化：两条视线交出一个 3D 点](../../learning/basics-3d-geometry.md#triangulation) — 2.2 恢复全局平移的那个最小二乘（最小化参考相机中心与反投影平移射线之间的平方距离），论文自己就说「类似多视图三角化」。这是把网络输出的归一化相对位姿变成世界系绝对位姿的关键一步。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — camera head 输出的平移是归一化尺度、且在第一张参考图的坐标系里，本身不含度量信息。度量尺度完全由参考图已知位姿之间的几何关系在推理时解算补回来，这个「网络不学尺度、几何后端给尺度」的分工是 RPR 一脉的共同设计。
- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 主干是 VGGT 式的 frame attention（帧内自注意力）与 global attention（跨全部 token）交替，重复 24 次。「query token 被全局 3D 上下文接地」这件事的物理实现就是 global attention 让 query 的 patch token 直接看到所有参考图的 patch token 与位姿 token。
- [2. Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — 图像用 patch size 14 tokenize 后过 DINOv2 得逐 patch 特征，位姿 token、register token、patch token 拼接成一条序列，这是全篇 token 组织方式的基础。

本篇还要用到几个 basics 里没有的概念，先在这里自足说明：

- **RPR（Relative Pose Regression，相对位姿回归）**：不为每个场景单独训网络，而是训一个通用网络回归两张图之间的相对位姿；定位时先检索出与 query 相似的参考图，回归相对位姿，再结合参考图的已知位姿换算成绝对位姿。代表方法 Reloc3r、GeLoc3r、Map-free。优点是换场景零成本、推理快；缺点是长期精度落后于显式匹配与结构化方法。
- **APR / SCR 的对照**：APR（绝对位姿回归）直接回归世界系位姿，但要每场景训练、泛化差；SCR（场景坐标回归）把地图隐式存进网络权重、输出像素的 3D 坐标再 PnP，精度高但同样每场景训练。RPR 是三者中唯一「训一次跨场景用」的。
- **VPR（Visual Place Recognition，视觉地点识别）**：给每张图算全局描述子，query 来了取最近邻 top-k 作为参考图。代表方法 NetVLAD、DINO-SALAD。它的训练目标是**地理接近**——同一个 GPS 位置的图应当在特征空间靠近。
- **共视性（co-visibility）**：两张图观测到**同一块 3D 表面**。它与地理接近不是一回事：站在同一个位置背对背拍两张图，地理上零距离，共视性为零。本文的核心洞察之一就是位姿估计要的是共视性而不是地理接近。
- **四元数（quaternion）**：用 4 个数 $q \in \mathbb{R}^4$ 表示 3D 旋转，避免欧拉角的万向节死锁、比 $3\times 3$ 旋转矩阵参数更少且更容易在网络里回归。camera head 的旋转输出就是四元数。
- **homoscedastic uncertainty（同方差不确定性）加权**：多任务学习里手工调各项损失权重很痛苦。Kendall 等人的做法是把每个任务的权重变成一个**可学习标量**，网络自己决定哪个任务该被降权，形式上等价于假设每个任务的观测噪声是与输入无关的常数（同方差）。本文用它同时平衡平移、旋转、焦距三项回归。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**：MultiLoc 把相对位姿回归从「逐对」升级成「多视图联合」——一次前馈吃进 k 张带位姿的参考图 + 1 张 query（推理默认 k=10），参考图的已知外参经 MLP 编码成 camera token 并**在每层 frame attention 之后反复注入**，让 query token 在网络内部就被全局 3D 几何上下文接地，而不是像 Reloc3r 那样在网络外做后处理平均。
- **第二条主线更容易被低估：把检索标准从「地理相近」换成「共视性」**。论文用 MegaLoc 替换 DINO-SALAD 做检索，而这两者**架构几乎相同、差别只在训练范式**（MegaLoc 在含 SfM 数据的多域融合上训练，挖掘共享几何重叠的图像组，而非 GPS 相近）。这是一个非常干净对照实验：同架构、不同训练目标 → 检索语义不同 → 下游位姿精度不同。论文的原话是「for feed-forward foundation models, the co-visibility criterion is more critical for optimal performance than traditional place recognition」。
- **重定位精度提升幅度很大**。Cambridge 平均从 GeLoc3r-512 的 0.51m/0.52° 到 **0.302m/0.334°**，其中最大场景 GreatCourt 从 1.07m 降到 **0.44m**（降幅最大，与「多视图给全局几何上下文」的动机吻合）；WaySpots 平均从 ReLoc3r 的 1.947m/11.927° 到 **0.639m/4.322°**；Indoor6 平均从 10.67cm(0.80°) 到 **3.5cm(0.42°)**。三个数据集都不在训练集里，是零样本。
- **参数量翻倍但延迟腰斩**。1.1B 参数（ReLoc3r 约 0.43B），却在 H100 上比 ReLoc3r 快约 2×（512²/518² 下 493.41ms → 308.11ms；512×384 / 518×378 下 444.42ms → 213.62ms）。原因是 ReLoc3r 要**穷举逐对**处理 k 张参考图，MultiLoc 对整个序列**单次联合前馈**——瓶颈从来不是模型大小而是前向次数。不过 3.25–4.68 FPS 距离论文自称的 "real-time" 还有距离（推断）。
- **最值得警惕的一条：相对位姿那张表（Table 1）不可直接比**。MultiLoc 在 ACID / MegaDepth-1500 上额外拿到了 10 张随机采样的**带位姿支撑图**，而 Efficient LoFTR / RoMa / DUSt3R / MASt3R 只有图对。论文对 VGGT 给了同样待遇作为部分补偿，但摘要里「surpassing feature matching」的说法仍需打折。
- **一条重要的因果分离论证**：VGGT-518（给了支撑图）vs VGGT-pair-518（只有图对）在 ACID 上 25.58 vs 22.59、MegaDepth 上 46.25 vs 40.93——说明「多给几张图」本身就有增益；但 MultiLoc 的 72.24 / 68.42 远超这个增量，所以位姿 token 注入 + 逐层重注这套架构改动确实有独立贡献，不只是「输入图更多」。
- **反过来也有个尴尬结论**：Indoor6 上的 MultiLoc\*（**冻结版**，直接用 VGGT 预训练权重与其 camera head，完全不微调）已经拿到 4.15cm(0.56°)，远好于 ReLoc3r 的 10.67cm(0.80°)；微调后只再进到 3.5cm(0.42°)。大部分增益来自「VGGT 主干 + 多视图输入 + 位姿注入」这个**推理范式**，1M 迭代 × 4×H200 的训练只贡献了剩下一小部分。这既是范式优雅的证据，也是自己训练价值有限的证据。
- **开源状态：未开源，且实际不可复现**。arXiv abs 页无 code 或项目页链接，摘要末句「Code will be made publicly available」属承诺未兑现，候选仓库探测 404。论文用 Springer LNCS 排版（疑投某视觉会议），但 arXiv Comments 字段为空，本篇一律记 arXiv。训练需 4×H200 跑 1M 迭代，无权重等于不可复现。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **任务定义**：给定一个场景的 k 张图 $I = \lbrace I\_i \rbrace\_{i=1}^{k}$ （ $I\_i \in \mathbb{R}^{H\times W\times 3}$ ）及其在共同世界坐标系下的绝对位姿 $P = \lbrace p\_1, \dots, p\_k \rbrace$ （ $p\_i \in SE(3)$ ），视觉重定位要求出 query 图 $I\_q$ 的绝对位姿。
- **三类现有方法的代价**（论文第 1、2 节）：结构化方法（Active Search、hLoc、InLoc 一脉）建显式 3D 地图、做 2D-3D 匹配再 PnP+RANSAC，精度是 SOTA 但推理速度受限；SCR 不建显式地图而把场景学进网络，但泛化差、每场景训练时间长、还要关键点真值监督；APR 直接回归绝对位姿，推理快但同样每场景训练且换场景就退化。RPR 是唯一「训一次跨场景用」的路线，Reloc3r / GeLoc3r 已经证明大规模训练能把它的泛化与速度推上去。
- **论文归因的两个具体缺陷**：
  1. **逐对训练导致缺乏全局空间感知**。原文说这类模型「merely approximate poses from pairwise relationships rather than capturing the broader scene context」，且通常在没有 3D 感知约束的情况下估相对位姿，忽略了对之间的几何与结构一致性。
  2. **依赖 VPR 做参考视图选择进一步放大了问题**。原文：「the retrieval of non-overlapping pairs lacking co-visibility leads to inaccurate pose estimates and reduced system robustness」。
- **本文的两个组件**：一是**多视图引导的位姿回归器**，在单次前馈里聚合 k 张参考图及其位姿真值的整体空间线索，把 query 锚定在论文称之为「3D sub-scene context」的已知 3D 上下文里；二是**尺度恢复阶段**，把归一化的相对位姿还原成全局一致的度量定位。
- **与现有 RPR 的关键区分**（论文自述）：现有 RPR 只在**每一个图像对内部**估相对位姿，而现有视觉定位管线只在**事后（post-hoc）**才把参考位姿拿出来，与容易出错的逐对相对估计合并。MultiLoc 把参考位姿提前到回归阶段本身。
- **四条贡献**：1）提出在位姿估计过程本身把 query 锚定进 3D sub-scene context 的新途径；2）提出 MultiLoc 这个两阶段重定位方法；3）研究参考视图选择问题，提出共视性感知检索作为传统 VPR 的几何一致替代；4）实验上在相对位姿估计任务上超过非位姿回归方法（含特征匹配）与 RPR 方法，在重定位任务上以高运行效率取得 RPR 类别的 SOTA。

![Figure 1：动机图。左边是标准的「只看图像」的逐对相对位姿回归——图对之间共视性极低时位姿估计会严重出错；右边是本文做法，把多视图图像与已有位姿数据一起纳入，构造一个 sub-scene context 把 query 图接地，即使直接共视性很低也能靠这些额外空间线索稳住位姿估计（图源：arXiv 2603.27170, MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization）](../../assets/visual-localization/2026-multiloc/motivation.png)

### 我的理解

这篇的问题意识可以拆成一个「什么时候用参考位姿」的时序问题。RPR 管线里参考图的真值位姿一直是有的——它就是「已知环境」的定义——但在 Reloc3r 这类方法里，这些位姿只在**网络之外**、在 motion averaging 那一步才被用到。也就是说网络自己在回归相对位姿时是「盲」的：它看到两张图，不知道这两张图在世界里的位置关系，也不知道场景里还有些别的视角。于是网络只能从外观相似度里凑出一个相对位姿，而当两张图共视区域极小时，这个约束本身就是病态的——后处理再怎么平均也只是在平均一堆病态估计。

MultiLoc 的回答是把参考位姿提前到网络内部，让它变成 attention 能看到的上下文。这个思路本身并不孤立（Reloc-VGGT 与 OmniVGGT 都在做类似的事，论文也把 OmniVGGT 列为 concurrent work），但 MultiLoc 把它推到了「每层都重注入」的程度，并且额外把检索准则这条相对独立的线也一起处理了。

第二条线其实更有意思。「检索到的图与 query 有没有共视」这件事在结构化定位里是常识（SfM 本身就是共视图的产物），但在 RPR 里长期被当成一个已解决的黑盒——大家都直接拿 VPR 现成的 top-k。论文指出这里有个准则错配：VPR 优化的是地理接近，位姿估计需要的是几何重叠，两者在小型室外兴趣点（雕像、标牌）这类场景会严重分叉。

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法**：把 RPR 的输入从「一个图像对」换成「k+1 张图 + k 个参考位姿」，让位姿先验作为 token 进入 transformer，与图像 patch token 在 attention 里交互，从而在回归相对位姿的**同时**就享有全局几何上下文；再用一套几何优化（多视图三角化式的平移最小二乘 + 旋转鲁棒中位数）把归一化相对位姿抬成世界系绝对位姿。
- **一句话 pipeline**：`用 MegaLoc 特征空间做共视性检索取 top-k=10 参考图 → 参考图外参展平成 R^12 过 MLP 成位姿 token y，与可学习 camera token l 相加成 g（query 的 y_q = 0）→ 图像过 DINOv2 得 patch token f，与 g、register token r 拼成 t=[g,r,f] → 24 层 frame attention / global attention 交替，每层 frame attention 后重注入 y → camera head 输出 query 相对每张参考图的归一化相对位姿与焦距 → 几何优化恢复尺度与世界系绝对位姿`。
- **两个阶段的分工**：第一阶段（网络）只负责相对位姿的**方向与相对结构**，输出在第一张图坐标系下的归一化尺度；第二阶段（几何优化）负责把度量尺度与世界系找回来。这个分工继承自 Reloc3r——网络不去学最难跨域泛化的度量平移，尺度由参考位姿之间已知的几何关系解算。
- **与 Reloc3r 的三处差别**：融合时机（网络内 vs 网络外）、输入形式（k+1 序列 vs 图对）、检索准则（共视性 vs VPR）。第三点是可以独立拆下来用在别的 RPR 上的。

<!--SECTION:arch-->

### 2.1 架构解析

![Figure 2：MultiLoc 架构总览。检索到的参考图外参经 MLP 编码成 camera token y，与可学习 camera token l 相加；所有图像过 DINOv2 得 patch token；全部 token 拼接后由交替注意力（AA）transformer 块处理 L 次；最后从 camera token 预测 query 与各参考图之间的相对位姿，再经几何优化恢复尺度、得到 query 的全局位姿。红色箭头表示 camera token 的流向（图源：arXiv 2603.27170, MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization）](../../assets/visual-localization/2026-multiloc/architecture.png)

**输入与位姿编码**。一次输入 k+1 张图与 k 个相对位姿。位姿作为 $SE(3)$ 流形上的元素**展平成 $\mathbb{R}^{12}$** （即 $3\times 4$ 的 $[R \mid t]$ ），再过一个小 MLP 编码：

$$\mathrm{MLP}: p_i \in \mathbb{R}^{12} \mapsto y_i \in \mathbb{R}^{d}$$

**位姿归一化**。以第一帧作为世界坐标系，按相机中心的平均距离归一化：

$$s = \frac{1}{k}\sum_{i=1}^{k}\lVert c_i \rVert$$

其中 $c\_i$ 是位姿 $p\_i$ 的平移分量。这一步把输入位姿的绝对尺度剥掉，网络看到的永远是一个尺度归一化的相对构型——这也是为什么输出必须靠第二阶段几何优化才能拿回度量尺度。

**图像编码**。图像 $I = \lbrace I\_1, \dots, I\_k, I\_q \rbrace$ 以 **patch size 14** tokenize，送入 **DINOv2** 得到逐 patch 特征 $f \in \mathbb{R}^{d}$ 。

**token 组装**。可学习 camera token $l = \lbrace l\_i \rbrace\_{i=1}^{k+1}$ 与位姿真值 token $y$ 相加，形成最终的 pose token：

$$g = l + y$$

对 query 图取 $y\_q = 0 \in \mathbb{R}^{d}$ ——它的位姿未知，所以只剩可学习部分。pose token 再与 register token $r$ 、图像 patch token $f$ 拼接成 transformer 输入：

$$t = [g, r, f]$$

**主干**。transformer 先做 frame attention（帧内自注意力），再做 global attention（跨全部 token 的注意力），与 VGGT 同构，重复 **L = 24** 次。global attention 是「query token 被场景 3D 空间上下文接地」的实际机制——逐对方法缺的正是这个。

**关键设计：位姿 token 每层反复注入**。每次 frame attention 之后做

$$g^{n} = g^{o} + y$$

其中 $g^{o}$ 是上一层的输出，第一层取 $g^{o} = g$ 。论文给的理由是「for long-term context」。这一条不是可选项：附录 A.1 的消融（Figure 7）显示，若只给最后一张图（即 query）用可学习 camera token，训练会不稳定、出现突然的梯度跳变；给序列里**所有**图都用可学习 token 才能平滑收敛。论文还提到并发工作 OmniVGGT 采用了类似的整体化 token 学习设计，并同样报告「可学习 token 与位姿真值一起用」时误差更低。

**camera head**。从第 L 层输出里取出可学习 camera token，送进一个四层 self-attention 的 camera head 再接一个线性层，**同时预测外参与内参**：

$$C(\cdot): g^{n} \mapsto o \in [q, c, f_x, f_y]$$

其中 $q \in \mathbb{R}^{4}$ 是四元数， $c \in \mathbb{R}^{3}$ 是**归一化尺度下**的平移， $f\_x$ 与 $f\_y$ 是焦距。因此**本方法不依赖输入图的内参**（与 VGGT 同），可以自己预测。外参是相对第一张图的。

**规模**：总计 **1.1B 参数**。这个数字值得单独点评——它比 ReLoc3r（约 0.43B）大了一倍多，但实测延迟反而更低（见 4.1）。原因是 RPR 管线的开销瓶颈不在单次前向的模型大小，而在**前向次数**：ReLoc3r 要对 k 张参考图逐对跑 k 次，MultiLoc 跑一次。

<!--SECTION:principle-->

### 2.2 核心原理

**为什么位姿 token 能救共视性低的情形**。逐对 RPR 在共视性低时是病态的：两张图几乎没有共同观测的 3D 表面，外观相似度提供的约束不足以定住六个自由度。MultiLoc 的做法不是去改善这一对的约束，而是**换掉约束的来源**——query 不再只与一张参考图对话，而是与 k 张参考图构成的整个 sub-scene 对话；同时这 k 张图之间的相对位置关系被作为已知条件（位姿 token）告诉了网络。于是即使 query 与某一张参考图共视很差，只要它与其中若干张有共视，全局构型就能把它定住。这与 SfM 里「单对退化但整体可解」的直觉是同一回事，只是这里由 attention 隐式完成而非式优化。

**为什么要每层重注入**。位姿 token 在第一层加进去之后，经过 24 层 attention 会被不断混合、稀释，原始的位姿先验信号可能在深层丢失。每层 frame attention 后做 $g^{n} = g^{o} + y$ 相当于一条恒等旁路，把干净的位姿信号持续送到深层。Figure 7 的消融从训练动力学侧给出了证据：梯度跳变消失、收敛平滑。这里有个值得注意的细节——消融对比的是「只有最后一张图用可学习 token」vs「所有图都用」，而不是「注入一次」vs「注入 24 次」，所以严格说 Figure 7 直接支持的是「全体可学习 token」这一点，「逐层重注入」的独立收益论文没有单独消融（推断：两者在实现上耦合在一起，难以单独拆）。

**为什么共视性检索比 VPR 更对**。这是本文最干净的一处论证。对比双方是 DINO-SALAD（VPR）与 MegaLoc（共视性）——论文明确写了 MegaLoc「architecturally grounded in DINO-SALAD, sharing a nearly identical structure, yet it differs in its training paradigm」：标准 VPR 模型按地理接近训练，MegaLoc 在含 SfM 数据的多域融合上训练，从而能挖掘**共享几何重叠的图像组**而非仅依赖粗糙的 GPS 邻近。也就是说这不是「换了个更强的编码器」，而是「同一个编码器架构、换了训练目标，检索出来的东西语义就不同」。附录 C.2 的结论句把这一点抬到了一般性主张：「for feed-forward foundation models, the co-visibility criterion is more critical for optimal performance than traditional place recognition」。

**尺度恢复与全局位姿**。camera head 输出的 $o\_q$ （更准确写作 $o\_{1,q}$ ）是归一化尺度、且在第一张图的坐标系里，要拿到世界系绝对位姿需要几何优化：

1. 先算出 query 与每张库图之间的相对位姿 $\lbrace o\_{i,q} \rbrace\_{i=1}^{k}$ 。
2. **平移**：解一个最小二乘，最小化参考相机中心与 $o\_{i,q}$ 反投影平移射线之间的平方距离。论文说这个过程「analogous to multi-view triangulation」——把每条相对平移方向当作一条射线，找一个点使它到所有射线的距离平方和最小。
3. **旋转**：取各候选朝向的**鲁棒中位数**， $\hat{R}\_q = R\_i\hat{R}\_{i,q}$ ，其中 $R\_i$ 是第 i 张参考图的旋转、 $\hat{R}\_{i,q}$ 是 query 与第 i 张的相对旋转。这与 Reloc3r 的 motion-averaging 模块同源。

附录 C.1 消融了两种尺度恢复方式（Cambridge，Table 8）。Umeyama 对齐是 7-DoF 相似变换（Sim(3)）解 Procrustes 问题，用 k 张参考帧把局部相对坐标系映到度量世界系；motion averaging 就是上面第 2、3 步。结果是：

| 方法 | GreatCrt | KingsClg | OldHosp | ShopFac | StMarys | Avg Rot (°↓) | Avg Trans (m↓) |
|---|---|---|---|---|---|---|---|
| Umeyama Align | 0.32 | 0.47 | 0.73 | 0.36 | 0.49 | 0.48 | 0.30 |
| Motion Avg | 0.21 | 0.33 | 0.48 | 0.31 | 0.34 | **0.33** | 0.30 |

（逐场景列为旋转误差，论文明确说明「for each scene, we report the rotation error because the difference between the two methods was found to be more significant than the translation component」。）

**这张表的信息量在于平移完全相同（0.30 = 0.30），差别全在旋转（0.48° → 0.33°，约 -31%）**。推断：两种方法在平移上很可能用的是同一套基于参考相机中心的最小二乘/三角化约束，差异只体现在旋转的聚合方式上——Umeyama 是把旋转塞进一个整体的 Sim(3) 拟合里一起解，motion averaging 则单独对旋转取鲁棒中位数，后者对个别离群的相对旋转更抗噪。论文没有解释这个不对称，这里只做推断。

<!--SECTION:formula-->

### 2.3 关键公式解析

**位姿编码与归一化**（已在 2.1 给出，这里补符号含义）：

$$\mathrm{MLP}: p_i \in \mathbb{R}^{12} \mapsto y_i \in \mathbb{R}^{d}, \qquad s = \frac{1}{k}\sum_{i=1}^{k}\lVert c_i \rVert$$

- $p\_i$ ：第 i 张参考图的位姿， $SE(3)$ 元素展平成 12 维向量（旋转矩阵 9 维 + 平移 3 维）。
- $y\_i$ ：编码后的位姿 token，维度 $d$ 与图像 patch 特征同维，才能与之拼接和相加。
- $c\_i$ ：位姿的平移分量，即相机中心。 $s$ 是 k 个相机中心到第一帧原点距离的平均值，用它除掉所有平移，得到尺度归一化的构型。

**token 组装与逐层注入**：

$$g = l + y, \qquad t = [g, r, f], \qquad g^{n} = g^{o} + y$$

- $l$ ：可学习 camera token，k+1 个，网络自己学出来的「相机槽位」；query 与参考图都有。
- $y$ ：位姿真值编码；query 处 $y\_q = 0$ ，因为它的位姿正是要求解的量。这个「置零」很关键——它让 query 的 pose token 只剩可学习部分，网络必须从 attention 里把它填满。
- $r$ ：register token（DINOv2 一脉的惯例，用来吸收 attention 中的高范数异常，稳定特征图）。
- $g^{o} \to g^{n}$ ：每层 frame attention 后把干净的 $y$ 再加一次。

**camera head 输出**：

$$C(\cdot): g^{n} \mapsto o \in [q, c, f_x, f_y]$$

- $q \in \mathbb{R}^{4}$ ：四元数形式的相对旋转，相对第一张图。
- $c \in \mathbb{R}^{3}$ ：归一化尺度下的相对平移。注意「归一化」三个字——这个量不带度量信息。
- $f\_x, f\_y$ ：焦距。预测内参意味着方法不需要输入图的标定信息。

**损失函数**。论文扩展 homoscedastic uncertainty 几何损失，同时回归外参与内参：

$$\mathrm{loss}_x = \lvert x^{\mathrm{pred}} - x^{\mathrm{gt}} \rvert$$

$$\mathrm{loss}(\cdot) = \sum_{x} \mathrm{loss}_x \cdot e^{-s_x} + s_x$$

逐符号解释：

- $x$ ：一个随机变量，取值为平移、旋转或焦距分量之一。 $\mathrm{loss}\_x$ 就是该分量的 L1 误差。
- $s\_x \in \lbrace s\_c, s\_q, s\_f \rbrace$ ：三个任务各自的**可学习**同方差不确定性标量（ $s\_c$ 对应平移 $c$ 、 $s\_q$ 对应旋转四元数 $q$ 、 $s\_f$ 对应焦距 $f$ ）。它们是网络参数，与权重一起被梯度更新。
- $e^{-s\_x}$ ：自动学出的任务权重。若网络判断某个任务噪声大、难学，就把 $s\_x$ 调大， $e^{-s\_x}$ 变小，该项损失被降权，不会拖累其他任务。
- $+s\_x$ ：正则项，防止权重塌到零。如果只有 $e^{-s\_x}$ 这一项，最优解是把所有 $s\_x$ 推到 $+\infty$ 让总损失趋于零——什么都不学。加上 $+s\_x$ 之后，降权是有代价的，网络必须在「降权省事」与「 $s\_x$ 本身的惩罚」之间权衡。

**机制上的意义**：这三项的量纲完全不同——平移是长度（归一化后无量纲但数值范围与旋转不同）、旋转是四元数分量、焦距是像素数。手工调这三者的比例是件极其枯燥且不可移植的事（换数据集就要重调）。同方差不确定性加权把这个超参搜索变成了网络自己的优化问题，这也是为什么这个 2018 年的技巧至今在多任务几何回归里被反复使用。

<!--SECTION:training-->

### 2.4 训练与推理细节

**训练配置**：

- 用 **VGGT 权重初始化**，在 **4× H200** 上微调，共 **1M 迭代**。
- 优化器 AdamW，学习率 **1e-5** 衰减到 **1e-8**，**bfloat16** 精度。
- transformer 块数 **L = 24**（每块含 frame + global attention）。
- 输入图长宽比随机化在 **0.33–1** 之间，宽边最长 **518** px。数据增强与输入图采样策略同 VGGT。
- 总参数 **1.1B**。

**训练数据**（7 个）：Co3D、DL3DV、VKITTI2、BlendedMVS、RealEstate10K、MegaDepth、ARKitScenes。

值得注意的是**评测用的三个重定位数据集（Cambridge Landmarks、WaySpots、Indoor6）与三个相对位姿基准（MegaDepth-1500、ScanNet-1500、ACID）全部不在训练集里**，所以论文报告的都是零样本结果。ScanNet-1500 这一项论文还专门点出对照的不公平方向对自己不利：ReLoc3r 显式在 ScanNet++ 上训过，而 MultiLoc 训练集里没有任何 ScanNet 派生数据。

**架构消融的训练设定**：附录 A.1 说明，由于全规模训练开销高、算力有限，Figure 7 的架构消融最初是在 **ScanNet++** 单数据集上做的，作为多数据集训练的代表。这意味着「全体可学习 token 更稳定」这个结论的证据强度是单数据集级别的，不是全量训练下的（推断：这是算力约束下的合理妥协，但严格说结论的外推需要打折）。

**推理配置**：

- 检索 top-**k = 10** 参考图（用 MegaLoc 特征空间做共视性检索），Figure 6 显示 k=10 是精度与延迟的最优折中。
- 定位时只取 camera head 输出里对应 query 图的最后一个 token 预测。
- 延迟测量在 **NVIDIA H100** 上，**float32 + AMP**（自动混合精度）。

<!--SECTION:contrib-->

## 3. 关键贡献

1. **把参考位姿从后处理提前进网络**。这是最主要的贡献。现有 RPR 管线里参考图的真值位姿只在 motion averaging 那一步被用到，网络回归时是「盲」的；MultiLoc 把位姿编码成 token 与图像 token 一起进 transformer，让 query 在回归阶段本身就被锚定在已知 3D 上下文（论文称 3D sub-scene context）里。
2. **k+1 张图单次联合前馈取代逐对穷举**。既是精度设计也是效率设计：精度上让 query 同时看到多个视角的几何约束，效率上把 k 次前向压成 1 次，实测比 ReLoc3r 快约 2× 尽管参数量大了一倍多。
3. **指出并修正 RPR 的检索准则错配**。提出用共视性感知检索（MegaLoc 特征空间）替代传统 VPR，并用「同架构不同训练范式」的 DINO-SALAD vs MegaLoc 对照给出干净证据。这一条可以独立拆下来用在任何 RPR 管线上，工程价值高于它在论文里的篇幅。
4. **逐层重注入位姿 token 的训练稳定性设计**。给序列里所有图（而非只给 query）配可学习 camera token，并在每层 frame attention 后重加位姿编码，附录 Figure 7 显示这消除了梯度跳变。
5. **同时回归内参**。camera head 输出焦距，方法因此不依赖输入图的标定信息——这对野外部署有实际意义，Map-free 一类方法就因为要已知内参做反投影而受限。
6. **零样本跨域实证**。六个评测基准全部不在训练集里，覆盖室外街景（Cambridge）、小型室外兴趣点（WaySpots）、室内含昼夜变化（Indoor6）、自然航拍（ACID）、互联网众包地标（MegaDepth）、室内扫描（ScanNet）。

<!--SECTION:experiments-->

## 4. 实验与证据

**评测口径**：相对位姿估计报 AUC@θ（θ 为旋转与平移角度误差取最大值的阈值内图像对的百分比），θ 取 5/10/20 度；视觉重定位报中位平移误差（m 或 cm）与中位旋转误差（度）。

**对手选择**：论文明确说主要对标 SOTA 的 RPR 方法（ReLoc3r、GeLoc3r），因为这反映自己的架构类别；VGGT 因为也能多图联合估位姿所以作为强基线（用 VGGT 的直接位姿预测而非从重建结果反推）。此外在相对位姿表上也列了特征匹配与非位姿回归方法（Efficient LoFTR、RoMa、DUSt3R、MASt3R、NoPoSplat）。

**基线数据来源是混合的，需要留意口径**：Table 7（ScanNet-1500）论文注明「while certain baseline results are cited from ReLoc3r, we performed an independent benchmarking of our primary baselines, ReLoc3r and VGGT, within our own evaluation framework to ensure a consistent comparison」。也就是说 ReLoc3r 与 VGGT 是作者自己在统一框架下重测的，其余部分引自 ReLoc3r 论文。Table 3（WaySpots）则因为 GeLoc3r 的 checkpoint 当时不可用而完全没测它，只对了 ReLoc3r 一个对手。

**四组核心实验**：

- **相对位姿估计**：ACID（航拍海岸线序列）、MegaDepth-1500（互联网众包地标）、ScanNet-1500（室内，附录）。
- **室外重定位**：Cambridge Landmarks（5 序列，含明显环境杂乱与光照/天气时序变化）、WaySpots（Niantic Map-free 的子集，10 个小型室外兴趣点如草坪、标牌、雕塑）。
- **室内重定位**：Indoor6（6 个场景，含昼夜转换与光照变化）。
- **消融**：检索策略 × 冻结/训练的 2×3 网格（Table 5）、推理速度（Table 6）、视角数 k 的影响（Figure 6）、架构可学习 token（Figure 7）、尺度恢复方式（Table 8）、共视性检索失败案例（Figure 8）。

<!--SECTION:performance-->

### 4.1 效果与性能解析

#### 先说 Table 1 的可比性问题

这一段必须放在所有数字之前，因为它决定了怎么读那张表。论文原文写得很清楚：「Since MultiLoc is trained to be guided by other views, in addition to a pair of image, we **inject additional supporting 10 images that are randomly sampled per pair along with their relative camera poses**. The AUC metric is computed only on the initial intended pair.」

也就是说在 ACID 与 MegaDepth-1500 上，MultiLoc 额外拿到了 **10 张带位姿的支撑图**，而 Efficient LoFTR / RoMa / DUSt3R / MASt3R / NoPoSplat 只有那个图像对。论文对 VGGT 给了同样的支撑图作为部分补偿（这就是表里 `VGGT-518` 与 `VGGT-pair-518` 两行的区别），所以 PR 组内部的比较是相对公平的；但**与 non-PR 的匹配类方法之间的比较仍然不对称**——摘要里「surpassing feature matching and non-regression-based techniques」的说法应当按「在额外获得 10 张带位姿参考图的条件下」来理解。

| | 方法 | ACID AUC@5/10/20 ↑ | MegaDepth-1500 AUC@5/10/20 ↑ |
|---|---|---|---|
| Non-PR | Efficient LoFTR | – | 52.80 / 69.19 / 81.18 |
| Non-PR | RoMa | 46.30 / 58.80 / 68.90 | 62.60 / 76.70 / 86.30 |
| Non-PR | DUSt3R | 21.50 / 35.95 / 49.70 | 27.90 / 46.00 / 63.30 |
| Non-PR | MASt3R | 52.12 / 64.54 / 73.61 | 42.40 / 61.50 / 76.90 |
| Non-PR | NoPoSplat | 48.60 / 61.70 / 72.80 | – |
| PR | Map-free (SN) | 1.32 / 5.82 / 16.28 | – |
| PR | Map-free (MF) | 2.57 / 9.96 / 24.50 | – |
| PR | ExReNet (SN) | 1.90 / 7.53 / 18.69 | – |
| PR | ExReNet (SUNCG) | 4.14 / 13.43 / 27.70 | – |
| PR | ReLoc3r-224 | 28.25 / 47.34 / 62.54 | 39.90 / 59.70 / 75.40 |
| PR | ReLoc3r-512 | 38.18 / 56.39 / 70.34 | 49.59 / 67.84 / 81.22 |
| PR | VGGT-pair-518（仅图对） | 22.59 / 40.83 / 59.04 | 40.93 / 60.81 / 76.61 |
| PR | VGGT-518（含支撑图） | 25.58 / 44.47 / 62.20 | 46.25 / 66.46 / 80.71 |
| PR | **MultiLoc-518** | **72.24 / 84.22 / 91.52** | **68.42 / 81.16 / 89.34** |

**一条重要的因果分离论证**。表里藏着一组对照可以把「多给几张图」与「架构改动」的贡献分开：VGGT-518 与 VGGT-pair-518 是**同一个模型**，唯一差别是前者拿到了支撑图。ACID 上 25.58 vs 22.59（+2.99），MegaDepth 上 46.25 vs 40.93（+5.32）。所以「多给几张带位姿的图」本身确实有增益，但只有 3–5 个点。而 MultiLoc 的 72.24 / 68.42 分别高出 VGGT-518 约 47 和 22 个点，远超这个增量。结论是：位姿 token 注入 + 逐层重注这套架构改动有独立且主导性的贡献，不能被「输入图更多」解释掉。这是全文最重要的一条内部对照，可惜论文自己没有强调。

**跨域强弱不均**。ACID 上 MultiLoc 的 72.24 相对 RoMa 的 46.30 是压倒性差距（+25.9 个点），但 MegaDepth-1500 上 68.42 相对 RoMa 的 62.60 只高出 5.8 个点，AUC@20 上 89.34 vs 86.30 更是只差 3 个点。推断：ACID 是无人机拍的连续海岸线序列，视角变化平滑、纹理是自然地貌（水面、植被），密集匹配方法在这种低纹理重复场景本来就吃力，而多视图先验帮助最大；MegaDepth 是互联网众包的地标照片，视角跨度极大但纹理丰富、结构清晰，正是 RoMa 这类密集匹配的主场。**换句话说 MultiLoc 的优势区间是「匹配困难 + 有可用参考构型」，而不是全场景压制。**

#### ScanNet-1500（室内，Table 7）

| 类别 | 方法 | AUC@5 | AUC@10 | AUC@20 |
|---|---|---|---|---|
| Non-PR | Efficient LoFTR | 19.20 | 37.00 | 53.60 |
| Non-PR | RoMa | 28.90 | 50.40 | 68.30 |
| Non-PR | DUSt3R | 23.81 | 45.91 | 65.57 |
| Non-PR | MASt3R | 28.01 | 50.24 | 68.83 |
| Non-PR | NoPoSplat | 31.80 | 53.80 | 71.70 |
| PR | ReLoc3r-224 | 28.34 | 52.60 | 71.56 |
| PR | ReLoc3r-512 | 34.78 | 58.31 | 75.52 |
| PR | VGGT-518 | 38.93 | 60.49 | 76.56 |
| PR | **MultiLoc-518** | **55.63** | **72.90** | **83.82** |

室内同样大幅领先（AUC@5 上 55.63 vs 次优 VGGT-518 的 38.93）。这个结果的说服力还额外强一层：ReLoc3r 显式在 ScanNet++ 上训练过，MultiLoc 训练集里没有任何 ScanNet 派生数据，方向上对 MultiLoc 不利。但仍要记住这里的支撑图待遇与 Table 1 相同（论文说「Both MultiLoc and VGGT are fed the same number of images」）。

#### Cambridge Landmarks（Table 2）

| 方法 | GreatCourt | KingsCollege | OldHospital | ShopFacade | StMarysChurch | Average(4) | Average ↓ |
|---|---|---|---|---|---|---|---|
| ExReNet (SN) | 10.97/6.52 | 2.48/2.92 | 3.47/3.90 | 0.90/3.27 | 2.60/4.98 | 2.36/3.77 | 4.08/4.32 |
| ExReNet (SUNCG) | 9.79/4.46 | 2.33/2.48 | 3.54/3.49 | 0.72/2.41 | 2.30/3.72 | 2.22/3.03 | 3.74/3.31 |
| Map-free (Match) | 9.09/5.33 | 2.51/3.11 | 3.89/6.44 | 1.04/3.61 | 3.00/6.14 | 2.61/4.83 | 3.90/4.93 |
| Map-free (Regress) | 8.40/4.56 | 2.44/2.54 | 3.73/5.23 | 0.97/3.17 | 2.91/5.10 | 2.51/4.01 | 3.69/4.12 |
| ReLoc3r-224 | 1.71/0.94 | 0.47/0.41 | 0.87/0.66 | 0.18/0.53 | 0.41/0.73 | 0.48/0.58 | 0.73/0.65 |
| ReLoc3r-512 | 1.22/0.73 | 0.42/0.36 | 0.62/0.55 | 0.13/0.58 | 0.34/0.58 | 0.38/0.52 | 0.55/0.56 |
| GeLoc3r-512 | 1.07/0.52 | 0.41/0.34 | 0.64/0.54 | 0.15/0.64 | 0.27/0.58 | 0.37/0.53 | 0.51/0.52 |
| **MultiLoc-518** | **0.44/0.21** | **0.34/0.33** | **0.41/0.48** | **0.09/0.31** | **0.23/0.34** | **0.27/0.365** | **0.302/0.334** |

（格式为 平移误差 m / 中位旋转误差 °，越小越好。）

**GreatCourt 是最能说明动机的一格**：从 GeLoc3r 的 1.07m 降到 0.44m（-59%），旋转从 0.52° 降到 0.21°（-60%）。GreatCourt 是 Cambridge 里最大的场景，也是所有 RPR 方法误差最高的场景——单对约束在大场景里最容易退化，而「多视图给全局几何上下文」的收益在这里最大。相比之下已经很容易的小场景（ShopFacade 0.13m → 0.09m）改善幅度就小得多。**这个「越难的场景收益越大」的模式比平均值更能支持论文的核心主张。**

![Figure 3：GreatCourt 序列上 MultiLoc 与 ReLoc3r 的轨迹误差对比。灰色虚线表示真值位姿与预测位姿之间的平移误差。MultiLoc 靠多图与位姿构成的 3D sub-scene context 取得明显更低的误差，而 ReLoc3r 依赖逐对图像导致更大漂移（图源：arXiv 2603.27170, MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization）](../../assets/visual-localization/2026-multiloc/trajectory-error.png)

#### WaySpots（Table 3）

论文口径下的列序是 Bears / Cubes / Insc / Lawn / Map / SqB. / Statue / Tendrils / Rock / Wintersign / Average（**注意这个顺序与其他 WaySpots 论文可能不同，引用时不要混用**）。

平均值：ReLoc3r **1.947m / 11.927°** → MultiLoc **0.639m / 4.322°**（平移 -67%，旋转 -64%）。

差距最大的几个场景：

| 场景 | ReLoc3r | MultiLoc |
|---|---|---|
| Statue | 8.95m / 17.94° | **2.20m / 4.83°** |
| Wintersign | 6.17m / 16.34° | **1.90m / 2.93°** |
| Lawn | 0.88m / 31.99° | **0.36m / 10.75°** |
| Tendrils | 1.00m / 33.15° | **0.97m / 13.58°** |

**Tendrils 是一个值得单独看的反例**：平移几乎没有改善（1.00 → 0.97，仅 -3%），但旋转从 33.15° 降到 13.58°（-59%）。这个不对称说明在某类场景里多视图上下文只能帮旋转、帮不上平移。推断：Tendrils（藤蔓）大概属于细长/重复结构，参考图之间的共视区域可能集中在同一片自相似的纹理上，这类几何对**朝向**的约束尚可（视线方向差异明显），但对**位置**的约束很弱（沿结构方向平移看起来几乎一样），所以三角化式的平移解算依然退化。Lawn 也有类似倾向（旋转仍剩 10.75°，是所有场景里最高的）。**这提醒我们 MultiLoc 并没有解决平移退化的根本问题，只是把它推到了更窄的场景类别里。**

同时要点名 **baseline 覆盖不足**：这张表只有 ReLoc3r 一个对手，论文注明「For now, GeLoc3r's checkpoint is not available, so we did not benchmark it」。而 Cambridge 上 GeLoc3r 是比 ReLoc3r 更强的，所以 WaySpots 上「67% 提升」这个数字的对照基准偏弱。

#### Indoor6（Table 4）——最耐人寻味的一张表

| 方法 | Scene1 | `Scene2a` | Scene3 | `Scene4a` | Scene5 | Scene6 | Avg cm (°) |
|---|---|---|---|---|---|---|---|
| ReLoc3r | 8.0 (0.60) | 11.0 (0.78) | 4.0 (0.44) | 9.0 (0.87) | 29.0 (1.60) | 3.0 (0.52) | 10.67 (0.80) |
| MultiLoc\*（冻结） | 3.1 (0.54) | 5.6 (0.49) | 2.5 (0.52) | 6.0 (0.61) | 5.8 (0.66) | 1.9 (0.53) | **4.15 (0.56)** |
| MultiLoc（训练后） | 2.6 (0.41) | 4.2 (0.31) | 2.3 (0.37) | 4.7 (0.53) | 5.7 (0.51) | 1.8 (0.38) | **3.5 (0.42)** |

MultiLoc\* 是论文定义的**冻结状态**：直接用 VGGT 预训练的 transformer 权重与其自带的 camera head，**完全不微调**，只是按 MultiLoc 的方式喂多视图输入与位姿。

**这一行是全文最重要的对照，也是论文自己没充分讨论的**。冻结版就已经拿到 4.15cm，把 ReLoc3r 的 10.67cm 甩掉 61%；而全量训练（4×H200 × 1M 迭代）只把它再推到 3.5cm，额外增益 15.7%。旋转上冻结版 0.56° vs 训练后 0.42°，额外增益 25%。逐场景最极端的是 Scene5：ReLoc3r 29.0cm (1.60°) → MultiLoc\* 5.8cm (0.66°) → MultiLoc 5.7cm (0.51°)——平移上训练几乎没贡献（5.8 → 5.7）。

两面都要说清：

- **正面**：这说明「VGGT 主干 + 多视图输入 + 参考位姿注入」这个**推理范式**本身就极其有效，甚至不需要专门训练。对工程落地是好消息——理论上可以拿现成 VGGT 权重搭一个近似 MultiLoc\* 的系统。
- **反面**：这也说明论文自己那 1M 迭代的训练贡献有限。论文的 headline 是「trained at scale」，但数据显示 scale training 只是锦上添花，主要功劳在 VGGT 的预训练与输入范式的重新组织。

#### Table 5：检索策略 × 冻结/训练的 2×3 消融

中位位姿误差 cm (°)，Cambridge 全 5 序列 / WaySpots 全 10 序列。

| 状态 | 检索 | Cambridge (5) | WaySpots (10) |
|---|---|---|---|
| Frozen | VPR (NetVLAD) | 42.4 cm (0.374°) | 134.1 cm (5.92°) |
| Frozen | VPR (SALAD) | 37.0 cm (0.33°) | 103.0 cm (5.85°) |
| Frozen | Covis. | 35.2 cm (0.35°) | 99.2 cm (4.82°) |
| Train | VPR (NetVLAD) | 31.3 cm (0.34°) | 75.2 cm (5.53°) |
| Train | VPR (SALAD) | 31.8 cm (0.33°) | 69.7 cm (5.32°) |
| Train | **Covis.** | **30.2 cm (0.33°)** | **63.9 cm (4.32°)** |

三条读法：

**其一，训练带来的增益远大于换检索器。** 同一检索器下 Frozen → Train：Cambridge 上分别降 11.1 / 5.2 / 5.0 cm，WaySpots 上降 58.9 / 33.3 / 35.3 cm。而 Train 行内部 SALAD → Covis 只有 Cambridge -1.6cm、WaySpots -5.8cm。所以论文标题里那个「trained at scale」在这张表上是有底气的——**注意这与 Indoor6 的 MultiLoc\* 结论表面矛盾，实际不矛盾**：Indoor6 的对照是「VGGT 原生 camera head 冻结」vs「训练后」，这里的对照也是同一组，只是数据集不同。推断：室内 Indoor6 上 VGGT 预训练已经覆盖得很好（训练集含 ARKitScenes、ScanNet++ 系室内数据），而 Cambridge/WaySpots 这类室外场景 VGGT 覆盖较弱，所以微调收益更大。

**其二，共视性检索在 WaySpots 上收益明显大于 Cambridge。** Train 行：WaySpots 69.7 → 63.9（-8.3%），Cambridge 31.8 → 30.2（-5.0%）；旋转上更悬殊——WaySpots 5.32° → 4.32°（-19%），Cambridge 0.33° → 0.33°（**完全没变**）。推断：Cambridge 是街景式密集覆盖的大型建筑，VPR 检索到的图本来就共视良好，共视性准则没什么可改进的；WaySpots 是小型室外兴趣点（雕像、标牌），同一地点的对向视角问题严重——站在雕像正面与背面地理上几乎同一点，共视性却是零。这与 Figure 5 的雕像例子完全对应。**所以共视性检索不是普遍收益，而是针对「小物体/兴趣点型场景」的定向修复。**

**其三，检索器质量与检索准则是两个独立的收益来源。** Frozen 行里 NetVLAD → SALAD 的改善（42.4 → 37.0，-5.4cm）比 SALAD → Covis（37.0 → 35.2，-1.8cm）更大。前者是「同一准则下更强的编码器」，后者是「同等强度编码器下更对的准则」。两者可以叠加，但量级不同——把编码器换强反而是更便宜的收益。

![Figure 5：参考视图选择策略对比。上排为 VPR 检索结果——雕像被从相反视角拍到，与 query 几乎零共视，相对位姿约束很差；下排为共视性检索，参考集与 query 有更高的 3D 表面重叠。紫色虚线长度代表位置误差，橙色为真值 query 位姿视锥、绿色为预测、蓝色为参考视图（图源：arXiv 2603.27170, MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization）](../../assets/visual-localization/2026-multiloc/covis-retrieval.png)

#### 延迟与参数量（Table 6）

H100，float32 + AMP。为公平比较，论文按各自架构的最优邻近分辨率选点（两者 patch size 不同：ReLoc3r 是 16，MultiLoc 是 14）。

| 分辨率（ReLoc3r vs MultiLoc） | ReLoc3r | MultiLoc |
|---|---|---|
| 512² vs 518² | 493.41 ms (2.03 FPS) | **308.11 ms (3.25 FPS)** |
| 512×384 vs 518×378 | 444.42 ms (2.25 FPS) | **213.62 ms (4.68 FPS)** |

约 **2× 加速**。**这里有个值得点明的反差：MultiLoc 有 1.1B 参数，是 ReLoc3r（约 0.43B）的两倍多，却更快。** 原因论文说得很直白——ReLoc3r 要对 k 张参考图做穷举逐对处理（k=10 就是 10 次前向），MultiLoc 对整个序列（query + 参考集）单次联合前馈。**RPR 管线的延迟瓶颈从来不是模型大小，而是前向次数。** 这个观察对系统设计有普适价值：当算法结构决定了 O(k) 次调用时，优化单次调用的收益上限很低。

**但要诚实指出**：3.25–4.68 FPS 距离论文反复强调的 "real-time efficiency" 有距离（推断）。对 AR 或自动驾驶的高频定位需求（通常 ≥10–30 Hz）来说，这个速度只适合做低频的全局重置（loop closure、初始化、漂移矫正），而这恰好是视觉重定位的典型定位——论文第 1 节自己也把 drift rectification 与 system initialization 列为主要用途。所以说法上打折，但用途上不矛盾。另外这个测量在 H100 上，消费级或嵌入式硬件上会更慢，论文没有报。

#### 视角数 k 的影响（Figure 6）

论文自陈最初的假设是「参考集密度 k 与位姿精度正相关」，实验证实了这个假设：平移与旋转误差都随 k 增加而下降，但推理时间同时上升；**k = 10 是精度与延迟的最优折中**。

![Figure 6：不同输入视角数 k 下的视觉定位精度与推理速度对比（图源：arXiv 2603.27170, MultiLoc: Multi-view Guided Relative Pose Regression for Fast and Robust Visual Re-Localization）](../../assets/visual-localization/2026-multiloc/views-vs-speed.png)

图中的具体数值我未逐点核实，这里只做定性描述。有一处论文没报但工程上很关键：**k=10 时的显存开销**。global attention 是跨全部 token 的，token 数随 k 线性增长而注意力成本近似平方增长，1.1B 参数 + 11 张 518px 图的峰值显存值得关注，但论文只提了用 AMP「for efficient speed and memory consumption」，没给数字。

<!--SECTION:limits-->

## 5. 局限与风险

### 论文自陈的局限

- **共视性检索仍会失败**（第 5 节 + 附录 C.2 + Figure 8）。论文承认「we observe occasional retrieval failures that negatively impact pose estimation」，并强调这暴露了 RPR 类方法对检索质量的敏感性。附录给了具体场景：**街道视线方向**检索不到合适的参考图。MegaLoc 本身的次优情形见 MegaLoc 原文。论文把「为前馈几何基础模型优化参考视图选择」列为 future work。
- **架构消融的证据强度有限**。附录 A.1 明确说因为全规模训练开销高、算力有限，Figure 7 的架构消融是在 ScanNet++ 单数据集上做的，作为多数据集训练的代表。

### 我判断的局限（推断）

- **推断：「real-time」的说法偏乐观**。1.1B 参数、H100 上 3.25–4.68 FPS，对 AR/自动驾驶的高频定位需求（≥10 Hz）不够。用途上它适合低频全局重置（初始化、回环、漂移矫正），与论文自己列的应用场景一致，但措辞上应打折。消费级/嵌入式硬件的延迟论文完全没报。
- **推断：依赖参考图位姿真值，且鲁棒性未验证**。位姿 token $y$ 是**真值**位姿的编码。实际部署里参考位姿来自 SfM、扫描仪或 GPS，都有噪声；SLAM 在线给出的位姿噪声更大。**位姿质量下降对精度的影响，论文没有任何消融**——这是最明显的缺口。相比之下，Reloc3r 的后处理式融合至少在结构上更容易插入鲁棒估计（RANSAC 式剔除离群参考帧），而 MultiLoc 把位姿灌进 attention 之后，一个错误的参考位姿会通过 global attention 污染所有 token，没有显式的剔除机制。
- **推断：Table 1 的可比性不对称削弱了 headline**。MultiLoc 额外拿到 10 张带位姿支撑图，而匹配类方法只有图对。摘要里「surpassing feature matching and non-regression-based techniques」需要按「在额外获得带位姿参考构型的条件下」来理解。这不是造假——论文如实写明了——但摘要的措辞没有传达这个条件。
- **WaySpots 只对了 ReLoc3r 一个 baseline**（GeLoc3r checkpoint 不可用），而 GeLoc3r 在 Cambridge 上是比 ReLoc3r 更强的。所以「WaySpots 67% 提升」的对照基准偏弱，实际相对最强 RPR 的提升幅度未知。
- **显存开销未报**。global attention 跨全部 token，k=10 时 token 数是 11 张 518px 图的 patch 总量，注意力成本近似平方增长。论文只提用 AMP 省显存，没给峰值数字。这对判断能否上边缘设备是硬信息缺口。
- **平移退化没有被根本解决**。Tendrils 场景平移几乎无改善（1.00m → 0.97m）而旋转大幅改善（33.15° → 13.58°），说明在某类场景（推断：细长/重复/自相似结构）多视图上下文帮不上平移。三角化式的平移解算在这种几何下依然病态。
- **共视性检索的收益是定向而非普适的**。Table 5 显示 Cambridge 上换成共视性检索旋转完全没变（0.33° → 0.33°）、平移只 -5%。这条贡献的适用范围是「小型兴趣点型场景」，不该被当作通用改进推销。
- **MultiLoc\* 冻结版已拿到大部分增益，反过来削弱「trained at scale」的叙事**。Indoor6 上冻结版 4.15cm 已超 ReLoc3r 的 10.67cm 61%，全量训练只再进 15.7%。两面性：范式本身优雅（好），自己的训练贡献有限（弱）。Table 5 的 Cambridge/WaySpots 上训练收益更大，所以这个结论有数据集依赖性，不能一概而论。
- **未开源等于不可复现**。摘要承诺「Code will be made publicly available」但至今无链接、无仓库；训练需 4×H200 跑 1M 迭代，无权重时从零复现的成本极高。
- **推断：两位作者的小团队 + 军方资助背景**。论文致谢来自 Clemson VIPR-GS 与 US Army DEVCOM GVSC，并带 DISTRIBUTION STATEMENT A / OPSEC 编号。这类项目的代码释放流程通常更长，开源时间表不可预期。

<!--SECTION:lineage-->

## 方法谱系

MultiLoc 站在两条线的交点上。

**第一条线：RPR 的演进。** [Reloc3r](2025-reloc3r.md) 是最直接的谱系父节点与主要对手——它确立了「大规模训练一个跨场景的相对位姿网络 + 极简几何后端（rotation averaging + camera-center triangulation）」这个范式，也确立了「网络不学度量尺度、尺度由参考位姿几何解算」的分工。MultiLoc 继承了这个分工（2.2 的旋转鲁棒中位数论文明确说「similar to the motion-averaging module as introduced in Reloc3r」），但把参考位姿的使用时机从**网络外**提前到了**网络内**。GeLoc3r 是 Reloc3r 的另一条改进线（几何一致性正则化），本库暂无条目，用引用。更早的 RPR 谱系包括 RelocNet、ExReNet、Map-free（后两者在实验表里作为弱基线出现，误差都在米级）。

**第二条线：前馈 3D 基础模型。** [DUSt3R](../3d-reconstruction/2023-dust3r.md) 用 pointmap 表示确立了「两张图直接前馈出 3D」的路线，[MASt3R](../3d-reconstruction/2024-mast3r.md) 把匹配接进这个框架；但逐对方法在多视角全局一致性上吃力。[VGGT](../3d-reconstruction/2025-vggt.md) 是本篇 `builds_on` 的直接对象——它的 frame/global 交替注意力（AA）架构、camera token 机制、同时预测内外参、518px 输入约定，MultiLoc 全部继承，并用 VGGT 权重初始化。MultiLoc 相对 VGGT 的增量就是：把参考图的**已知位姿**作为 token 注入并逐层重加，把任务从「无位姿多视图重建」改成「有位姿先验的重定位」。论文还把 [OmniVGGT](../3d-reconstruction/2025-omnivggt.md) 列为 concurrent work，指出它也采用整体化可学习 token 设计并报告了「可学习 token 与位姿真值一起用误差更低」的一致结论。

**第三条（较细的）线：检索。** NetVLAD 确立 VPR 的全局描述子范式，DINO-SALAD 用最优传输聚合把它推到新 SOTA，MegaLoc 则改训练范式引入共视性挖掘。这三者本库暂无条目，用引用。AlligatOR 是另一个把共视性引入相对位姿的工作（它估共视性 mask），但没有把这个先验用到**检索阶段**——MultiLoc 指出这一步「remains under-explored」。

**同代的兄弟工作。** [Reloc-VGGT](2026-reloc-vggt.md) 与本篇思路高度重叠（同样是把多视图与参考位姿注入 VGGT 做重定位），但两者显然是独立工作：Reloc-VGGT 的配套设计是 task-specific sparse mask attention（把注意力复杂度从 $O(N^2)$ 降到 $O(5N-5)$ ）以压低多帧成本，MultiLoc 的配套设计是逐层位姿重注入 + 共视性检索。[FastForward](2026-fastforward.md) 是另一条路线——把地图压成带 3D 锚点的特征集合、输出 2D-3D 对应再 PnP，与 MultiLoc 的直接回归形成对照。[MARePo](2024-marepo.md) 代表 map-relative APR 一脉，需要场景相关的中间表示。

<!--SECTION:compare-->

## 6. 与相似方法对比

| 维度 | MultiLoc | [Reloc3r](2025-reloc3r.md) | [Reloc-VGGT](2026-reloc-vggt.md) | [VGGT](../3d-reconstruction/2025-vggt.md)（原版） | [MASt3R](../3d-reconstruction/2024-mast3r.md) / [RoMa](../image-matching/2024-roma.md) |
|---|---|---|---|---|---|
| 融合时机 | 网络内（early），且**每层重注入** | 网络外（late，motion averaging） | 网络内（early，pose tokenizer/projector） | 网络内（多图联合，但无位姿先验） | 无多视图融合（逐对匹配） |
| 输入形式 | k+1 张图序列 + k 个参考位姿 | 图对（query 与每张参考图逐对） | query + K 张 posed source images | 多张无位姿图 | 图对 |
| 参考位姿是否进网络 | 是（编码成 token，逐层加） | 否（只在后处理用） | 是（pose token 注入） | 否 | 否 |
| 是否需要输入内参 | 否（camera head 同时预测 $f\_x, f\_y$ ） | 否（只出方向不出度量） | 否 | 否（预测内参） | RoMa 否；Map-free 一类需要 |
| 检索准则 | **共视性（MegaLoc）** | VPR | VPR（论文未强调检索改造） | 不适用 | 视管线而定，通常 VPR |
| 位姿聚合方式 | 平移最小二乘（三角化式）+ 旋转鲁棒中位数 | rotation averaging + camera-center triangulation | 直接回归 query pose | camera head 直接出多帧位姿 | 匹配 + PnP/RANSAC 或 essential matrix |
| 参数量 | 1.1B | 约 0.43B | VGGT 量级（未细报） | 约 1.2B | 各异 |
| 延迟（论文口径） | H100 上 213–308 ms（3.25–4.68 FPS） | H100 上 444–493 ms（2.03–2.25 FPS） | 未在统一口径下对比 | 未在本文口径下单列 | 匹配 + solver，通常更慢 |
| 是否开源 | **否**（承诺未兑现） | **是**（代码+权重+训练脚本，CC BY-NC-SA 4.0） | 否（仓库空壳） | 是 | 是 |
| Cambridge Average ↓ | **0.302m / 0.334°** | 0.55m / 0.56° | Average(4) 约 0.37m / 0.38° | 未报 | 不同口径，不直接可比 |

**几点解读**：

- **MultiLoc 与 Reloc-VGGT 是同一想法的两个独立实现**，且各自的配套设计正交：Reloc-VGGT 关心的是「多帧 attention 太贵」，用稀疏 mask 换近线性复杂度（代价是轻微精度损失）；MultiLoc 关心的是「位姿先验在深层被稀释」与「检索准则错配」，用逐层重注入与共视性检索回应。原则上两者可以合并——稀疏 mask 降本 + 逐层重注入提精 + 共视性检索改输入——这是一个明显的空档。
- **与 Reloc3r 的取舍不只是精度**。Reloc3r 的 late fusion 结构上更容易插鲁棒估计（可以剔除离群的参考帧或相对位姿），MultiLoc 把位姿灌进 attention 后没有显式剔除机制，一个坏参考位姿会污染全局。**在参考位姿质量可控（SfM/扫描仪）时 MultiLoc 明显更优；在参考位姿本身噪声大（在线 SLAM）时，Reloc3r 的可解释后端可能更安全**（推断，论文没做这个消融）。
- **与显式匹配类的比较要看场景类型**。MegaDepth-1500 上 MultiLoc 68.42 vs RoMa 62.60（AUC@5），差距只 5.8 点且 AUC@20 上更窄（89.34 vs 86.30）；而 ACID 上 72.24 vs 46.30 差距悬殊。纹理丰富、结构清晰的场景是密集匹配的主场；低纹理、自相似、视角连续的场景是多视图先验的主场。**加上 Table 1 的支撑图不对称，「超过特征匹配」这个说法只在特定条件下成立。**
- **唯一可跑的对照仍是 Reloc3r**。MultiLoc 与 Reloc-VGGT 都未开源，实际选型时能跑的只有 Reloc3r（完整开源，含训练）、MASt3R/RoMa 匹配管线、以及 ACE/MARePo 一类 SCR/APR。

<!--SECTION:repro-->

## 7. 复现判断

**结论：不可复现，短期内不建议投入复现资源。**

- **代码与权重**：无。arXiv abs 页（2603.27170）无 code 或项目页链接，摘要末句「Code will be made publicly available」属承诺未兑现；候选仓库探测 404。`open_source: false`，`reproduction: none`。
- **训练成本**：4× H200 跑 1M 迭代（AdamW，lr 1e-5 → 1e-8，bfloat16）。论文没给墙钟时间，但 1.1B 参数模型 1M 迭代在 4 卡上是数周量级的量（推断）。从零复现的成本远超一般课题组的边际投入。
- **数据可得性**：训练用的 7 个数据集（Co3D、DL3DV、VKITTI2、BlendedMVS、RealEstate10K、MegaDepth、ARKitScenes）都是公开的，且与 VGGT / Reloc3r 的训练集高度重叠，数据本身不是瓶颈。但论文没给数据配比、采样策略细节（只说「similar to VGGT」）、pair/tuple 构造方式，这些是复现精度的关键超参。
- **论文缺失的实现细节**：位姿编码 MLP 的层数与宽度、register token 数量、camera head 的具体维度、检索时 MegaLoc 的具体配置与阈值、平移最小二乘的求解器与离群处理、旋转鲁棒中位数的具体定义（几何中位数？Riemannian median？）。这些都需要猜。

**一条低成本的替代路径值得优先做**：论文的 MultiLoc\*（冻结版）**不需要任何训练**——它就是「拿 VGGT 预训练权重与其自带 camera head，按多视图 + 位姿注入的方式喂输入」。VGGT 完全开源，MegaLoc 也开源。所以可以用开源件搭一个近似 MultiLoc\* 的系统来验证核心主张。需要注意的是这个近似并不完全等价（**MultiLoc\* 用的是 VGGT 原生 camera head，它没有接受过「参考位姿 token 注入」的训练**，所以严格说 MultiLoc\* 的位姿注入路径是零样本使用的；论文没有澄清冻结状态下 $y$ 到底怎么进的、有没有用那个 MLP——这里存疑，标为未核实）。即便如此，Indoor6 上 4.15cm vs ReLoc3r 10.67cm 的落差值得一次验证性尝试。

**可跑的对照**：Reloc3r（完整开源含训练、CC BY-NC-SA 4.0）、VGGT（开源）、MASt3R / RoMa（开源）、ACE / MARePo（开源）。Reloc-VGGT 与 FastForward 同样未开源。

**追踪建议**：把 `nobeldang`、Clemson VIPR-GS 相关 GitHub 组织、以及可能的会议 camera-ready 版本（论文用 Springer LNCS 排版，若被接收正式版可能附代码）列入定期复查。考虑到军方资助与 OPSEC 流程，开源时间不可预期。

<!--SECTION:next-->

## 8. 后续动作

1. **搭近似 MultiLoc\* 验证核心主张**（优先级最高，成本最低）。用开源 VGGT + MegaLoc 检索，在 Indoor6 或 Cambridge 一个序列上跑「多视图 + 位姿注入、冻结权重」的配置，看能否复现「不训练就超 Reloc3r」这个最反直觉的结论。这个实验能同时验证论文最强的证据与最弱的叙事（trained at scale 到底贡献多少）。
2. **把共视性检索单独拆下来接到 Reloc3r 上**。这是本篇最可移植的一条贡献，且 Reloc3r 与 MegaLoc 都开源。若在 WaySpots 上单换检索器就能拿到可观提升，这个结论对整条 RPR 线都有价值，且不需要任何训练。Table 5 预示 Cambridge 上收益很小、WaySpots 上收益明显，可以先在 WaySpots 上做。
3. **补论文缺的位姿噪声消融**。给参考位姿注入不同强度的噪声（模拟 SfM 误差、在线 SLAM 漂移），比较 MultiLoc 式 early fusion 与 Reloc3r 式 late fusion 的退化曲线。这是本篇最明显的缺口，也是判断它能否上真实机器人系统的决定性实验。
4. **测 k=10 时的峰值显存**。论文完全没报。在近似 MultiLoc\* 上量一下 11 张 518px 图过 1.1B VGGT 的显存，判断边缘部署可行性。
5. **横向合并 Reloc-VGGT 的稀疏 mask attention**。两篇的配套设计正交，稀疏 mask 降本 + 逐层位姿重注入提精是一个明显空档。但两篇都未开源，只能在自建的 VGGT 基座上做。
6. **持续追踪开源状态**。按本库要求，每次询问时重新 review：检查 arXiv 是否有新版本或 Comments 字段变化、探测 `nobeldang` 与 Clemson 相关组织的仓库、检查是否出现会议 camera-ready。当前状态 `oss_last_checked: 2026-08-03`。
7. **若日后开源，重点复核两处数字**：一是 Table 1 在**不给支撑图**条件下的 AUC（判断「超过特征匹配」的真实幅度）；二是 Figure 6 里 k 与精度/延迟的具体数值（本篇正文只做了定性描述）。
