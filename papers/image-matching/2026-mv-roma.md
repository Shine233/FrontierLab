---
type: paper-analysis
title: "MV-RoMa: From Pairwise Matching into Multi-View Track Reconstruction"
year: 2026
venue: "CVPR 2026"
arxiv: "2603.27542"
paper_url: "https://arxiv.org/abs/2603.27542"
code: "https://icetea-cv.github.io/mv-roma/"
github: "https://github.com/IceTea-CV/MV-RoMa"
open_source: true
license: ""  # 2026-08-03 复核：仓库 72 个 blob 内无任何 LICENSE 文件，GitHub API license 字段为 null。**无许可证声明 = 默认保留全部权利**，商用前必须联系作者
training_open_source: "false"
oss_last_checked: 2026-08-03  # 2026-08-03 复核：IceTea-CV/MV-RoMa，分支 main，28 stars，2.2MB，最后 push 2026-06-01。72 blobs 含 demo.py / eval_hpatches.py / src/ / requirements.txt / hpatches_dataset —— **推理与 HPatches 评测开源，但全仓库无任何 train/finetune 脚本，也无 LICENSE**。故 open_source=true、training_open_source=false、license 空缺
direction: [image-matching]
method_family: [dense-matching, multi-view-matching]
tasks: [dense-correspondence, multi-view-track-reconstruction, structure-from-motion]
datasets: [HPatches, ETH3D, Texture-Poor-SfM, IMC-PhotoTourism]
metrics: [AUC, accuracy, completeness, Pose-AUC]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [KAIST, Seoul National University]  # 一作 Jongmin Lee 现属 KAIST，论文脚注注明「Work performed at Seoul National University」；另两位作者属 SNU
key_idea: "把成对稠密匹配升级为「一张源图对多张共视目标图」的联合估计：用成对匹配结果当几何先验的多视图编码器 + 像素级注意力精化器，避开全交叉注意力的算力代价，输出可直接当 SfM 高质量轨迹的一致多视图对应。"
supersedes: []
builds_on: [2024-roma]  # Table 4「无组件」行即原版 RoMa
prerequisites: [basics-3d-geometry#triangulation, basics-3d-geometry#camera-model, basics-3d-geometry#epipolar-geometry, basics-3d-geometry#bundle-adjustment, basics-deep-learning#attention, basics-deep-learning#vit]
updated: 2026-08-03
---

# MV-RoMa: From Pairwise Matching into Multi-View Track Reconstruction

<!--SECTION:prereq-->

## 前置知识

> 只列「不懂会卡住」的概念，每条说明这篇论文哪里用到它。

- [三角化：两条视线交出一个 3D 点](../../learning/basics-3d-geometry.md#triangulation) — 本文 4.3 节的核心评测（ETH3D）就是「用预测出的轨迹做三角化，量测点云的 accuracy / completeness」。**轨迹越长（被更多视图观测），三角化的条件数越好、点越准**——这正是 MV-RoMa 想改善的量。
- [相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 理解「同一个 3D 点在 V 个视图里的 2D 投影构成一条 track」需要这个映射；本文的 track token 本质就是把这 V 个投影坐标堆成一个向量。
- [对极几何：两张图之间的硬约束](../../learning/basics-3d-geometry.md#epipolar-geometry) — 成对匹配只受两视图约束，这是「链式串联导致几何不一致」的根因：每一对单独满足对极约束，串起来却不满足多视图的共同约束。
- [Bundle Adjustment（BA）](../../learning/basics-3d-geometry.md#bundle-adjustment) — 本文 3.5 节的 NMS + 置信度采样明确说是为了「提升 SfM（如 BA）的效率与稳定性」；轨迹数量直接决定 BA 的问题规模。
- [Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 全文三个核心模块（attentional sampling / track transformer / pixel-aligned attention）都是注意力的变体，尤其要清楚 Q 从哪来、K/V 从哪来。
- [自注意力 vs 交叉注意力](../../learning/basics-deep-learning.md#attention) — MV-RoMa 的效率主张完全建立在「用什么当 Q、什么当 K/V」的选择上：稀疏 track token 当中介、warp 后的像素当对齐单元，两处都是为了不做全交叉注意力。
- [Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — backbone 是 DINOv2，track-guided 模块插在其后半段的每个 transformer block 里。

另外两个概念本仓库暂无 basics 小节，这里一句话补足：

- **稠密匹配（dense matching）**：不是先检关键点再匹配，而是对源图**每个像素**都输出一个目标图坐标（称 warp $W^{A \to B}$ ）加一个置信度。RoMa 是这条线的代表：DINOv2 粗特征出粗匹配 → CNN 细特征逐级上采样精化。
- **轨迹（track）**：SfM 里同一个 3D 点在多张图上的 2D 观测集合。传统做法是把成对匹配「链」起来（A-B 匹配 + B-C 匹配 → A-B-C 轨迹），本文的整个立论就是：**这个链式操作是错误累积的来源，应该由网络一次性直出**。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**：MV-RoMa 把稠密匹配的问题设定从「1 张源图 → 1 张目标图」改成「1 张源图 → V-1 张共视目标图联合估计」，一次前向直接产出跨视图一致的稠密轨迹，省掉「成对匹配 + 链式合并 + 后处理修轨迹」这套流程。论文报告：**据其所知，这是第一个估计跨多视图稠密对应的工作**（推断：CoMatcher / End2End multi-view matching 走的是稀疏关键点路线，所以「稠密 + 多视图」这个组合确实是新的）。
- **方向正确，且切口选得准**。既有的多视图一致性方案（PixSfM、DF-SfM）是**后处理式**的：先拿到成对匹配，再逐条轨迹优化关键点位置。这套做法有两个结构性缺陷——(1) 逐轨迹精化的开销对稠密匹配器不可行；(2) 精度上界被初始成对匹配锁死。MV-RoMa 把一致性做进前向，两个缺陷同时消解。
- **但净增益比标题的野心小得多**。相对最强成对基线 **RoMa + Dense-SfM**，Texture-Poor SfM 位姿 AUC 只有 49.94→51.79 / 66.23→66.77 / 81.41→81.74（**@5° 仅 +0.54，@10° 仅 +0.33**）；IMC 上 2-3 点。反过来对前馈 3D 方法（VGGT 39.23/52.74/71.26、Pi3、Depth-Anything v3、Map-Anything）则领先明显。**我的判断：这组数字说明当前 SfM 的位姿精度上限主要由稠密匹配器的质量决定，而不是由「多视图 vs 成对」这个架构选择决定**——换掉架构只能吃到最后 1-3 点。
- **ETH3D Type B 暴露了一个明确的精度-密度权衡，论文没有正面讨论**。排除两视图轨迹后，MV-RoMa accuracy 最高（85.88 vs RoMa+Dense-SfM 84.79），但 **completeness 大幅落后（3.95/9.94/23.81 vs 7.38/17.06/36.35，5cm 处只有对手的 65%）**。推断：MV-RoMa 单组只覆盖 1 源 + 4 目标，能生成的长轨迹（≥3 视图）数量本身就少于「穷举所有成对再串联」，一旦把两视图轨迹排除掉，密度就掉下来了。**「更稠密的重建」这个摘要主张，只在 Type A（含两视图轨迹）下成立**。
- **可用性判断**：代码只有推理（demo.py + eval_hpatches.py，无训练代码），权重挂 Google Drive，**仓库无 LICENSE 文件 → 默认全权保留，法律上不可再分发也不可商用**。作为「读思路 + 本地跑 demo」可以，作为工程资产或二次开发基座目前不行。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

- **问题定义**：现有匹配器基本都是成对（1-to-1）的。要拿到 SfM 需要的多视图轨迹，只能把成对结果**链式串联**，而这个操作会产生「碎片化（fragmented）且几何不一致（geometrically inconsistent）」的轨迹，直接拖累重建质量。论文报告：这一现象在**用稠密匹配器时尤其严重**（Related Work 引 PixSfM / DF-SfM / Dense-SfM 三篇的观察）。
- **为什么现有补丁不够**：论文把既有方案分成两类，各有其结构性缺陷。
  - **一致性过滤类**（multi-view projection consistency check、cycle consistency fusion）：只能筛掉坏匹配，不能造出好匹配。
  - **后处理精化类**（PixSfM、DF-SfM、Dense-SfM）：优化轨迹内关键点位置以取得几何一致。论文的原话是两条批评——「**refinement should be performed on each individual track, which is computationally prohibitive for dense matchers**」（逐条轨迹优化，对稠密匹配器算力上不可行）以及「**heavily depends on the quality of the initial pairwise matches**」（精度天花板被初始成对匹配锁死）。
  - 还有一类端到端多视图匹配器（CoMatcher、End2End multi-view feature matching）已经在做联合推理，但**被限制在预检测的关键点上**，精度受检测器制约。
- **输入 / 输出**：
  - 输入：1 张源图 $I\_0$ + 一组共视目标图 $\{I\_v\}\_{v=1}^{V-1}$ （默认 1 源 + 4 目标，HPatches 评测里是 1 源 + 5 目标）。
  - 中间输入：由现成匹配器（默认 UFM）跑出的初始成对匹配，聚类采样成 $T=512$ 条 track token 当稀疏几何先验。
  - 输出：对**所有**目标视图的稠密 warp $\{W^{0 \to v}\}$ 与置信度 $\{p^{0 \to v}\}$ ，一次前向全出。
- **目标场景**：SfM / 三角化 / 多视图位姿估计的前端。特别指向**低纹理、稀疏视角**（Texture-Poor SfM 数据集是 object-centric 低纹理场景）与**大视角光照变化**（IMC PhotoTourism）这两类稀疏关键点会失效的场景。
- **与现有方法的差异**：一句话是「把一致性从后处理搬进前向」。更精确地说，MV-RoMa 不放弃成对匹配——它**用成对匹配当先验输入**，但把「如何利用多视图信息」交给网络学，而不是交给一个手工设计的后处理优化器。

![MV-RoMa 总览：给定一张源图与多张共视目标图，模型联合估计跨视图几何一致的稠密对应场（上），送入 SfM 后得到稠密且准确的点云（下）。图片来源：arXiv 2603.27542, Figure 1](../../assets/image-matching/2026-mv-roma/overview.png)

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法**：把从初始成对匹配中提炼出的**稀疏几何先验**嵌进网络，用它引导多视图特征学习。论文原话是 "The key insight is to embed sparse geometric priors—derived from initial pairwise matches—into the network to guide multi-view feature learning."
- **一句话 pipeline**：现成匹配器出初始成对匹配 → 聚类采样成 512 条 track token → track-guided 多视图编码器（DINOv2 + 沿轨迹交换信息）出跨视图对齐的稠密特征 → RoMa 的全局匹配器出粗匹配 → 多视图精化器（把目标特征 warp 到源图网格后做像素对齐注意力）逐级上采样 → 置信度选择 + 双向一致性过滤 + NMS 采样 → 轨迹送 COLMAP。
- **它保留了什么**：RoMa 的 coarse-to-fine 骨架（DINOv2 粗特征 + VGG19 细特征 + 全局匹配器 $G$ + 迭代精化）与 RoMa 的鲁棒损失，几乎原样沿用。**MV-RoMa 是 RoMa 的多视图化改造，不是新架构**。
- **它换掉了什么**：DINOv2 后半段每个 block 插入 track-guided 模块；RoMa 的单视图精化模块被替换为多视图精化器。Table 4 的「两个都不用」这一行论文明确说「corresponds to the original RoMa」——这个对照关系让消融特别干净。

<!--SECTION:arch-->

### 2.1 架构解析

![MV-RoMa 完整管线：(a) Building Tracks 从现成匹配器的初始成对匹配中采样构造稀疏多视图先验轨迹；(b) Multi-view Track Prediction 由 Multi-view Encoder（track-based cross-attention）产出几何一致稠密特征，再由 Multi-view Refiner（pixel-wise cross-attention）预测最终对所有目标视图的稠密对应。图片来源：arXiv 2603.27542, Figure 2](../../assets/image-matching/2026-mv-roma/arch.png)

整体是三段式。下面逐段拆，重点标出**每处的效率考虑**——因为「避开全交叉注意力」是这篇的核心工程主张。

#### (a) Building Tracks：把成对匹配压成 512 条 token

目标是把成对匹配结果**总结**成 $T$ 条多视图轨迹。论文明确否掉了随机采样：「A naive approach, such as random sampling, can result in spatially redundant samples and is sensitive to noisy matches」。采用的是三步聚类采样：

1. **跑成对匹配器**：源图与每个目标图各跑一次，得到初始多视图轨迹集合。注意这里只跑 $K$ 次（源到各目标），**不是组合数次**——附录 B.2 特意强调 "rather than combinatorially"。
2. **按可见性掩码分组（partition）**：可见于同一子集视图的轨迹归为一组。这一步是必要的，因为不同可见性模式的轨迹在坐标空间里不可比（缺失视图被填 -1 哨兵值）。
3. **组内 k-means 选代表**：每个 partition 分配的簇数与其规模成正比，总簇数等于目标 token 数 $T$ ；每簇取**坐标向量离质心最近的那条真实轨迹**作为代表（不是取质心本身——保证 token 对应真实匹配而非虚构坐标）。

一条 track token 是 $t\_i = (u\_i, m\_i)$ ：坐标向量 $u\_i \in \mathbb{R}^{2V}$ 堆叠 V 个视图的 2D 位置，二值可见性掩码 $m\_i \in \{0,1\}^V$ 标记哪些视图能观测到它（源视图恒为 1）。

#### (b) Track-Guided Multi-View Encoder：用稀疏 token 当信息中介

backbone 是 DINOv2 —— 它天生逐图独立处理、没有跨视图一致性。为注入多视图上下文，在 **DINOv2 后半段的每个 transformer block** 插入一个 track-guided 模块。设计灵感来自 Tracktention（视频领域的点跟踪注意力）。三段流程：

| 阶段 | Query | Key / Value | 作用 |
|---|---|---|---|
| **Attentional Sampling** | 由 track 的 2D 坐标 $P\_v$ 经小 MLP 得到（ $T$ 个） | 图像网格特征 $F\_v$ （ $HW$ 个） | 把图像网格上的信息**汇聚**到稀疏 track 上 |
| **Track Transformer** | 同一条轨迹在各视图上的特征 $\{Z_{v,i}\}$ | 同上（沿视图轴自注意力） | 跨视图**传播**信息，只在 V 个元素间做 |
| **Attentional Splatting** | 图像网格坐标（ $HW$ 个） | 更新后的 track 特征 $Z'_v$ （ $T$ 个） | 把多视图感知的信息**撒回**图像网格 |

**这就是避开全交叉注意力的第一处**。若直接做全跨视图交叉注意力，代价是 $O(V^2 (HW)^2)$ ；这里换成两次 $HW \times T$ 的注意力 + 一次 $V \times V$ 的注意力，且 $T = 512 \ll HW$ 。**稀疏 track 充当了信息的瓶颈中介**。

两个值得注意的设计细节：

- **空间偏置 $B_v$** ：sampling 与 splatting 阶段都加了负平方欧氏距离偏置，让 track 优先关注**空间邻近**的网格 token。这是把「匹配是局部现象」这个归纳偏置硬编码进注意力——没有它，稀疏 token 的注意力会散开，信息汇聚就失去空间意义。
- **视图序无关性**：track transformer 沿视图轴做自注意力时**不加 view-index embedding**，论文明确说这与 Tracktention 不同，目的是 view-order invariant。推断：这与 π³ 的置换等变动机同源——目标视图之间没有天然顺序，加位置编码是引入伪结构。

#### (c) Multi-View Matching Refiner：像素对齐注意力

粗匹配阶段直接把多视图对齐特征喂给 RoMa 原本的全局匹配器 $G$ 。精化阶段用 VGG19 的 stride $\{8,4,2,1\}$ 特征金字塔，**在 stride $2^{i-1}$ 的 level $i$ 上插入 $N$ 个多视图注意力块**，每块交替做 (i) 跨对齐视图的逐像素特征聚合，(ii) 视图内 ConvNeXt 空间传播。

![像素对齐多视图注意力：目标特征用 $W^{v \to 0}$ warp 到源图网格，随后在对齐后的视图间做逐像素注意力，避免全局交叉注意力的二次开销。图片来源：arXiv 2603.27542, Figure 3](../../assets/image-matching/2026-mv-roma/pixel-aligned-attention.png)

**这是避开全交叉注意力的第二处，也是更巧的一处**。关键操作：用**上一级 stride 的 warp 估计**把每个目标视图的特征图空间对齐到源视图坐标系。对齐之后，「源图像素 $u$ 的对应点在各目标视图里是哪个特征」这个问题已经被 warp 回答了——所以注意力**只需要在同一像素位置的 V 个特征之间做**，而不需要每个源像素去搜索每个目标像素。复杂度从 $O((HW)^2 V)$ 降到 $O(HW \cdot V^2)$ 。

代价是：**这个机制的有效性完全依赖上一级 warp 的正确性**。warp 错了，对齐就错，注意力聚合的是错误位置的特征。这解释了为什么它必须放在 coarse-to-fine 的**精化**阶段而不能替代粗匹配——粗匹配阶段还没有 warp 可用。

#### 关键设计选择的理由汇总

| 设计 | 备选方案 | 论文/推断的理由 |
|---|---|---|
| 稀疏 track token 当中介 | 全跨视图交叉注意力 | 算力（论文明确以 MV-DUSt3R+ / VGGT / π³ 为反例） |
| 聚类采样 | 随机采样 | 空间冗余 + 对噪声匹配敏感（Table 9 / Figure 6 验证） |
| warp 后逐像素注意力 | 全局交叉注意力 | 二次开销（Figure 3 的整个论点） |
| 不加 view-index embedding | 加位置编码 | 视图序无关（推断：目标视图无天然顺序） |
| 插在 DINOv2 后半段 | 全部 block 都插 | 论文未给理由。推断：浅层学的是低级纹理，跨视图交换意义不大且算力翻倍 |

<!--SECTION:principle-->

### 2.2 核心原理

#### 为什么「把稀疏几何先验塞进网络」有效

关键在于**它给网络提供了一个原本不存在的信息通道**。DINOv2 逐图独立编码，视图 A 的特征里没有任何关于视图 B 的信息；网络若要自己发现跨视图对应，就得在特征空间里做搜索——这正是全交叉注意力在干的事，也正是它昂贵的原因。

track token 的作用是**把搜索结果作为输入提供**。初始成对匹配已经（近似地）告诉了网络「A 图的这个点对应 B 图的那个点」，于是跨视图信息交换退化成「沿着一条已知的对应链传递特征」，不需要搜索。这是典型的**用先验换算力**：先验的质量决定了这笔交换值不值。

论文没有明说但值得点出的一层：**这个设计天然是「精化型」而非「发现型」的**。它能让已经大致对上的对应变得更一致、更准，但如果初始成对匹配在某个区域完全失效（比如极端低纹理），那个区域连 track token 都没有，多视图信息也就传不进去。第 5 节会展开这个风险。

#### 为什么 512 条稀疏 token 够用

这是我认为这篇最反直觉、也最有信息量的一点。**Table 5A 给出的答案是：512 与 256 结果几乎完全相同（41.8/69.9/78.8 vs 41.8/69.8/78.7），降到 64 依然是 41.8/69.9/78.6，降到 16 才轻微掉（41.6/69.7/78.7），降到 1 才崩（36.1/66.6/76.6）**。

也就是说，**token 数在 16-512 这个跨 32 倍的区间里几乎不影响性能**。我的解读有两层：

1. **track token 传的不是逐点对应，而是「视图间的相对几何关系」**。这个关系是低维的（本质上是相机相对位姿 + 场景粗略结构），十几条正确的对应就足以约束它。空间偏置 $B_v$ 保证了每条 token 的影响会向邻域扩散，所以少量 token 也能覆盖全图。
2. **反过来看，从 1 条到 16 条的巨大跃变（36.1 → 41.6）说明它确实是几何信息在起作用**，不是简单的正则化效应——1 条 token 无法约束任何几何关系。

Table 10 的空间覆盖实验从另一面确认了这个解读：**固定 512 条 token 不变，只把外围 5%/10%/15% 边界区域的 token 屏蔽掉，性能就单调下降（RANSAC @1px 42.5 → 42.2 → 41.7）**。数量不重要，**空间分布重要**。这也解释了为什么聚类采样必须存在——它的价值不是「选出好匹配」，而是「保证空间均匀」。

**工程含义很直接：如果要省算力，砍 token 数是安全的（512 → 64 几乎无损），砍空间覆盖是危险的。** 论文自己没把这条写成建议，但数据支持它。

#### 与 RoMa 的本质区别

| 维度 | RoMa | MV-RoMa |
|---|---|---|
| 问题设定 | $I^A \to I^B$ ，两图 | $I_0 \to \{I_v\}$ ，一源多目标联合 |
| 一致性来源 | 无（每对独立） | 前向内的 track-guided 交换 + 像素对齐注意力 |
| 特征编码 | DINOv2 逐图独立 | DINOv2 + 后半段 track-guided 模块，跨视图对齐 |
| 精化 | 单视图细特征 + ConvNet | warp 对齐后跨视图逐像素注意力 + ConvNeXt |
| 需要外部匹配器 | 否 | **是**（默认 UFM，用于构造 track token） |
| 输出 | 1 个 warp | V-1 个 warp，一次前向 |

最需要强调的差别是最后两行的组合：**MV-RoMa 不是 RoMa 的替代品，而是一个「以匹配器为输入的匹配器」**。它把 UFM（或 ALIKED+LightGlue）的输出当先验，再输出更好的匹配。这在系统上意味着多了一个依赖组件与一次额外前向（附录 B.2：每组 1.4 秒里有 0.25 秒是跑 UFM）。

<!--SECTION:formula-->

### 2.3 关键公式解析

> 编号沿用原文。RoMa 的基础式 (1)-(4) 只做背景交代，重点在 MV-RoMa 自己的式 (5)-(13)。

#### 背景：RoMa 的两段式（式 1）

$$W^{A \to B}_{coarse},\, p^A_{coarse} = G_\theta\big(\varphi^A_{coarse},\, \varphi^B_{coarse}\big)$$

$$W^{A \to B},\, p^A = R_\theta\big(W^{A \to B}_{coarse},\, p^A_{coarse},\, \varphi^A_{fine},\, \varphi^B_{fine}\big)$$

- **符号**： $W^{A \to B}$ 是把 $I^A$ 的坐标映到 $I^B$ 的稠密 warp（每像素一个 2D 目标坐标）； $p^A$ 是逐像素置信度； $\varphi\_{coarse}$ 是 DINOv2 的语义丰富但空间粗糙的特征， $\varphi\_{fine}$ 是 CNN 的高分辨率特征； $G\_\theta$ 是全局匹配器（transformer decoder，用 regression-by-classification 预测 anchor 概率）， $R\_\theta$ 是多尺度 ConvNet 精化器。
- **作用**：这是 MV-RoMa 的地基。**MV-RoMa 做的事就是给这两式各打一个多视图补丁**： $\varphi\_{coarse}$ 换成 track-guided 编码器输出的 $\tilde{F}$ （式 8）， $R\_\theta$ 换成多视图精化器（式 9-10）。理解这一点后，后面所有公式的位置都清楚了。

#### 式 (5)(6)：Attentional Sampling —— 把网格信息汇聚到稀疏 track

$$Q_v = \text{MLP}(P_v), \quad K_v = V_v = F_v$$

$$Z_v = \text{softmax}\left(\frac{Q_v K_v^\top}{\sqrt{D}} + B_v\right) V_v, \qquad [B_v]_{ij} = -\frac{\lVert p_{vi} - \text{pos}(F_{vj}) \rVert^2}{2\sigma^2}$$

- **符号**： $P\_v \in \mathbb{R}^{T \times 2}$ 是 $T$ 条 track 在视图 $v$ 里的 2D 坐标； $F\_v \in \mathbb{R}^{HW \times D\_f}$ 是视图 $v$ 的图像网格特征； $Z\_v$ 是汇聚到 track 上的特征； $B\_v \in \mathbb{R}^{T \times HW}$ 是空间偏置； $p\_{vi}$ 是第 $i$ 条 track 在视图 $v$ 的坐标， $\text{pos}(F\_{vj})$ 是第 $j$ 个网格 token 的 2D 中心； $\sigma$ 是固定的空间尺度超参。
- **作用**：注意 **Q 来自坐标（几何）、K/V 来自图像特征（外观）** ——这是整个 track-guided 机制的关键非对称性。查询「位置 $p_{vi}$ 附近有什么特征」，答案由外观决定。
- **$B_v$ 为什么重要**：它是负平方欧氏距离，除以 $2\sigma^2$ ，形式上就是一个未归一化的高斯核对数。加进 softmax 前的 logits 里，效果等价于**把注意力乘上一个以 track 坐标为中心的高斯窗**。没有它，一条 track 可能去关注图像另一端的相似纹理（重复结构场景下这是灾难）。 $\sigma$ 控制窗宽——论文说是 fixed，未给具体值（unknown）。

#### 式 (7)：Attentional Splatting —— 把多视图信息撒回网格

$$\tilde{F}_v = F_v + \text{softmax}\left(\frac{Q'_v K'^{\top}_v}{\sqrt{D}} + B_v + M'_v\right) V'_v W_{out}$$

- **符号**： $Q'\_v$ 由**图像网格坐标**得到（与式 5 的 Q 来源正好相反）， $K'\_v, V'\_v$ 由更新后的 track 特征 $Z'\_v$ 投影而来； $M'\_v$ 是可见性掩码在注意力分数上的体现（不可见的 track 被屏蔽）； $W\_{out}$ 是输出投影； $B\_v$ 与式 (6) 完全同一个偏置。
- **作用**：这是 sampling 的**转置操作**——Q 与 K/V 的角色互换。**残差形式 $F_v + \cdots$ 很关键**：它保证 track-guided 模块是一个可插拔的增量，即使多视图信息完全无用（比如先验全错），网络也能退化回原始 DINOv2 特征。这是把这个模块插到预训练 backbone 中间还不破坏它的前提。
- **$M'_v$ 的必要性**：track token 的坐标向量对缺失视图填的是 -1 哨兵值。若不屏蔽，这些无意义坐标会污染网格特征。可见性掩码在 track transformer 与 splatting 两处都用，是处理**部分可见轨迹**（只在视图子集里可见）的唯一机制。

#### 式 (8)：粗匹配的接口替换

$$W^{0 \to v}_{coarse} \leftarrow G\big(\tilde{F}(I_0),\, \tilde{F}(I_v)\big)$$

- **符号**： $G$ 是 **RoMa 原本的全局匹配器，未改动**； $\tilde{F}$ 是式 (7) 输出的多视图对齐特征。
- **作用**：这一式说明编码器的改造是**接口兼容**的——只换输入特征，不换匹配器。工程上这意味着可以直接复用 RoMa 的预训练 $G$ 。也解释了 Table 4 里「只用 MV-Encoder」这个变体为什么能单独成立（77.80/87.38/6.75/17.04，已优于 RoMa 基线 75.58/86.25/5.64/15.73）。

#### 式 (9)(10)：多视图精化的迭代融合

$$h_i^{(0)} = f_i\big(\varphi^0_i,\, \{\tilde{\varphi}^v_i\}_{v=1}^{V-1}\big), \qquad h_i^{(n)} = \text{MVFuse}^{(n)}\big(h_i^{(n-1)}\big)$$

$$\Delta W_i^{0 \to v},\, \Delta p_i^{0 \to v} = g_i\big(h_i^{(N)}\big)$$

- **符号**： $i$ 是金字塔级别（stride $2^{i-1}$ ，取 $\{8,4,2,1\}$ ）； $\varphi^0\_i$ 是源图细特征； $\tilde{\varphi}^v\_i$ 是**用上一级 warp 对齐到源图网格后**的目标视图特征（这个波浪号是全式最重要的符号）； $h\_i^{(n)}$ 是第 $n$ 次迭代的隐状态； $\text{MVFuse}$ = 像素对齐注意力 + ConvNeXt block； $g\_i$ 是输出头，产出 warp 残差与置信度残差。
- **作用**：与 RoMa 式 (3) 对照看差别最清楚——RoMa 的 $g\_i f\_i(\varphi^A\_i, \tilde{\varphi}^B\_i, corr\_i)$ 只有**一个**目标视图特征加一个相关体；这里是 **V-1 个已对齐的目标特征做逐像素注意力**。残差更新的形式（式 4 的 $W\_i = \text{Up}(W\_{i+1}) + \Delta W\_i$ ）沿用不变。
- **为什么必须是残差 + 迭代**：像素对齐依赖 warp，warp 又依赖对齐后的注意力结果——这是个鸡生蛋问题。coarse-to-fine + 残差是标准解法：每级的 warp 已经足够好，对齐误差在下一级被修正。**代价是误差会沿金字塔传递**（第 5 节展开）。

#### 式 (11)：跨组置信度选择

$$g^*(u) = \arg\max_{g \in \mathcal{G}_{a,b}} p^{a \to b}_{(g)}(u)$$

- **符号**： $\mathcal{G}\_{a,b}$ 是所有包含有序对 $(I\_a, I\_b)$ 对应关系的图像组； $p^{a \to b}\_{(g)}(u)$ 是组 $g$ 里像素 $u$ 的匹配置信度。
- **作用**：同一图像对可能出现在多个组里（因为 SfM 场景要拆成很多 1 源 + K 目标的组），同一源像素因此有多个候选对应。这一式选**置信度最高**的那一个。设计很朴素，但它揭示了一个系统层面的事实：**MV-RoMa 在 SfM 场景下并不是「一次前向解决所有」，而是「跑很多组然后合并」** ——组间的合并仍然是后处理式的。这是它的多视图性的一个边界（第 5 节）。

#### 式 (12)：双向一致性（cycle consistency）过滤

$$\big\lVert u - W^{b \to a}_*\big(W^{a \to b}_*(u)\big) \big\rVert_2 \le \epsilon_p$$

- **符号**： $u$ 是源图像素坐标；先用 $W^{a \to b}\_*$ 映到 $I\_b$ ，再用反方向 warp $W^{b \to a}\_*$ 映回 $I\_a$ ；两者之差的 L2 范数即 **cycle error**； $\epsilon\_p = 3$ 像素。
- **作用**：这是最经典的匹配过滤准则——一个正确的对应绕一圈应该回到原点。**它的必要性来自稠密匹配的特性**：稠密匹配器对**每个**像素都输出一个对应，包括被遮挡的、出画的、无对应的像素。这些像素的输出是几何上无意义的，但置信度不一定低。cycle check 是筛掉它们的主要手段。
- **它对系统结构的强约束**：要做这个检查，必须**双向都有稠密对应**。这直接导致附录 A 的两阶段组采样必须存在第二阶段——专门补组以保证每个图像对在两个方向上都被覆盖。**一个 3 像素的过滤阈值，反推出了整个组采样策略的形状**，这是我认为附录里最值得注意的因果链。

#### 式 (13)：轨迹采样的评分

$$S(u) = L(u) + C(u)$$

- **符号**： $L(u)$ 是**轨迹长度**（有多少个目标视图给出置信度 $> \tau$ 的有效对应， $\tau = 0.3$ ）； $C(u)$ 是这些有效视图上的**平均匹配置信度**；两者直接相加得到评分图 $S \in \mathbb{R}^{H \times W}$ ，随后在其上做 **2 像素半径的 NMS** 选最终关键点。
- **作用**：同时奖励轨迹的**长度**与**质量**。这一式是「MV-RoMa 的输出如何变成 SfM 输入」的最后一步，也是它区别于成对方法的地方——成对方法无法在采样时就知道轨迹长度，MV-RoMa 天然知道。
- **值得批评的一点**： $L(u)$ 是整数（0 到 V-1）， $C(u)$ 是 $[0,1]$ 的实数，**直接相加意味着长度完全支配评分**（差一个视图 = 差整整 1.0，而置信度最大只能差 1.0）。这实际上是「长度优先，置信度只用于同长度内排序」的字典序。论文没讨论这个隐含的权重选择，也没做加权系数的消融（unknown）。推断：这个偏向长轨迹的设计与 Type B 下 completeness 落后并不矛盾——它优先保留长轨迹，但长轨迹的**总量**受限于组结构。

#### 附录式 (14)-(18)：组采样（补充，理解 SfM 集成必需）

- **式 (14)** $o_{ij} = |N_{ij}| / |P_i|$ ：可见性重叠度 = 图 $i$ 中在图 $j$ 里有有效匹配的像素比例。
- **式 (15)** $o_{ij} = \langle f_i, f_j \rangle / (\lVert f_i \rVert \lVert f_j \rVert)$ ：低成本备选，用图像检索全局描述子的余弦相似度。
- **式 (16)(17)** $N\_i = \sum\_j \mathbb{I}[o\_{ij} > \tau]$ ， $g\_i \propto (N\_i + 1)^\beta$ ， $\beta = 0.75$ ：给每张图分配「当源图的次数配额」。 $\beta < 1$ 是**次线性**的，作用是抑制高重叠图被过度使用； $+1$ 保证每张图至少能当一次源图。
- **式 (18)** $\text{Score}(i,j \mid T\_{cur}) = \big(\alpha\_{src} o\_{ij} + \alpha\_{tgt} \sum\_{k \in T\_{cur}} o\_{kj}\big) \cdot \frac{1}{1 + \lambda c\_{ij}}$ ：贪心加目标图的评分——三项分别鼓励「与源图重叠」「与已选目标图连贯」「惩罚重复使用同一有序对」（ $c\_{ij}$ 是该有序对已被选中的次数）。
- **组预算**：附录 B.2 说 $G_{budget} \approx N\sqrt{N}$ （ $N$ 为场景图像数），即 $O(N\sqrt{N})$ 复杂度，对比穷举成对的 $O(N^2)$ 。

![置信度选择与互反性过滤：(a) 对每个像素 u，从多个组的预测中选置信度最高的对应；(b) 再做双向（前向-后向）一致性过滤，保留 cycle error 低于阈值 $\epsilon_p$ 的匹配。图片来源：arXiv 2603.27542, Figure 4](../../assets/image-matching/2026-mv-roma/confidence-reciprocity.png)

<!--SECTION:training-->

### 2.4 训练与推理细节

#### 训练配置（论文报告）

| 项 | 值 |
|---|---|
| 训练步数 | 200K steps |
| Batch size | 4 |
| 损失 | **直接沿用 RoMa 的 robust loss function**（论文未展开，需查 RoMa 原文） |
| 学习率 | 初始 $3 \times 10^{-5}$ ，20K 步后衰减 10 倍 |
| 训练数据 | MegaDepth + ScanNet 采样对，**排除测试保留场景（IMC 2021 PhotoTourism）** |
| 监督信号 | warp 与共视区域，由稠密深度图推导：MegaDepth 用 MVS 深度，ScanNet 用 RGB-D 传感器深度 |

**损失函数是一个明显的信息缺口**。论文只说 "using the robust loss function from RoMa"，没有说明多视图设定下损失怎么组织——是对 V-1 个 warp 各算一遍再求和？有没有跨视图一致性项？有没有对长轨迹加权？**从论文给的信息看不出来（unknown）**。推断：最可能是逐目标视图独立算 RoMa 损失再平均，因为若有显式的多视图一致性损失，论文不会不提（那会是一个卖点）。若这个推断成立，那么**跨视图一致性完全是靠架构（而非损失）隐式获得的** ——这一点对理解这篇的贡献边界很重要。

#### 训练数据的多视图组构造（附录 C）

- **MegaDepth**：直接用 **DF-SfM 提供的多视图图像组**（已保证组内共视充分），每组随机取 1 源 + 4 目标。
- **ScanNet**：从 LoFTR 的两视训练划分自行构建。流程是——由 LoFTR 训练对导出候选源-目标对 → 用 GT 深度/位姿/内参做几何 warp 与验证算稠密对应 → **只保留重叠率在 [15%, 80%] 区间的对**（剔除几乎无交集与几乎相同的视图）→ 目标图两两重叠 > 70% 时随机删一个（强制视图多样性）→ 每源选 4 个目标，每帧在训练集中最多出现一次。

这套数据构造值得注意的是**两处上界**：源-目标重叠上界 80%、目标-目标重叠上界 70%。**它们的存在说明模型对「视图太像」是敏感的** ——太像则多视图信息冗余，学不到东西。这也是一个隐含的部署提示：视频式的密集连续帧可能不是 MV-RoMa 的最佳输入。

#### 推理配置

| 项 | 值 |
|---|---|
| track token 数 | $T = 512$ （默认） |
| 构造 track token 的匹配器 | **UFM**（所有消融与评测统一用它；附录 D.1 证明换 ALIKED+LightGlue 结果相当） |
| 组结构 | 默认 1 源 + 4 目标；HPatches 评测 1 源 + 5 目标 |
| 基础分辨率 | $672 \times 672$ |
| 上采样目标分辨率 | HPatches / IMC： $1344 \times 1344$ ；ETH3D： $1200 \times 800$ ；Texture-Poor SfM： $840 \times 840$ |
| 消融设定 | **不做上采样**（所以 Table 5 的绝对数值低于 Table 1，两表不可直接比） |

#### SfM 后处理三步（论文明确的超参）

1. **双向一致性检查**： $\epsilon_p = 3$ 像素（式 12）。
2. **置信度过滤**： $\tau = 0.3$ ，剔除无效匹配。
3. **NMS**：2 像素半径，在式 (13) 的评分图上选最终关键点。

每个被选中的源图关键点 + 它在各目标视图的有效对应 = 一条最终多视图轨迹，送 COLMAP。

#### 运行时（附录 B.1 / B.2，论文报告）

- **单组前向对比**（448×448，RTX 6000 Ada）：RoMa 单对 1-to-1 需 85 ms，batch=5 并行处理五对需 340 ms；**MV-RoMa 一源五目标 1-to-5 只需 280 ms**。
- **端到端 SfM**（20 图场景，A6000）：DF-SfM w/ RoMa 总计 5.5 min（match 1.5 + select 2s + COLMAP 2.5 + refine 1.5）；MV-RoMa Full budget 6 min（match 3 + COLMAP 3，**无 refine 步骤**）；**Half budget 3.5 min**（match 1.5 + COLMAP 2）。
- **每组成本**：RoMa 每 1-to-1 对 0.25 秒；MV-RoMa 每 1-to-4 组 1.4 秒（**其中 0.25 秒是跑 UFM**）。

<!--SECTION:contrib-->

## 3. 关键贡献

按「真贡献 / 工程整合 / 顺带」三档分类。

### 真贡献

1. **把稠密匹配的问题设定从成对改成一源多目标，并给出可行的架构**。这是全篇的立论。论文声称是首个估计跨多视图稠密对应的工作，我核对了它引的两篇多视图匹配（CoMatcher、End2End multi-view matching）确实都是稀疏关键点路线，这个 first 的表述在「稠密 + 多视图」这个交叉点上站得住。
2. **track token 这个表示本身**。用现成匹配器的输出聚类采样成几百条稀疏轨迹，当作几何先验注入 backbone——这个设计的价值被 Table 5A 反证了：16 到 512 条几乎等效，说明它编码的是低维的视图间几何关系而非逐点对应。**这是一个可以脱离本文被复用的想法**（例如注入到任何逐图独立的 backbone 里做跨视图对齐）。
3. **像素对齐多视图注意力**。用上一级 warp 把目标特征对齐到源网格，然后只在同位置的 V 个特征间做注意力——把 $O((HW)^2 V)$ 降到 $O(HW \cdot V^2)$ 。这个 trick 在 coarse-to-fine 框架里是自然的，但据我所知在稠密匹配的精化阶段这么用是新的。

### 工程整合

4. **SfM 后处理策略（3.5 节）**：跨组置信度选择 + 双向一致性 + 长度-质量联合评分 + NMS。每一步都是已知技术（cycle consistency、NMS 都是老方法），价值在于**组织方式**——特别是式 (13) 把「轨迹长度」作为一等公民放进采样准则，这是成对方法做不到的。
5. **两阶段组采样（附录 A）**：贪心构组 + 补组保证互反性， $O(N\sqrt{N})$ 预算。这是让方法能在 SfM 规模上跑起来的必要工程，但也暴露了「MV-RoMa 处理的是小组，全局仍靠合并」这个结构限制。

### 顺带但有价值的结论

6. **track token 的匹配器无关性（附录 D.1，Table 8）**：换 ALIKED+LightGlue 与 UFM 结果相当（42.9/70.3/79.1 vs 41.8/69.9/78.8）。这说明先验不需要来自稠密匹配器，**稀疏关键点方法也能提供有效的几何先验** ——对降低部署成本有实际意义。
7. **空间覆盖比 token 数量重要（附录 D.2/D.3，Table 9/10 + Figure 6/7）**：这两组实验合起来给出了一条明确的工程规则。论文把它们放在附录，我认为它们的信息量高于正文 Table 5A。

<!--SECTION:experiments-->

## 4. 实验与证据

| 维度 | 内容 |
|---|---|
| 数据集 | **训练**：MegaDepth（MVS 深度）+ ScanNet（RGB-D 深度），排除 IMC 2021 测试场景。**评测**：HPatches（单应估计）、ETH3D 训练划分（三角化，13 个室内外场景，LiDAR 标定 GT）、Texture-Poor SfM（低纹理 object-centric，稀疏视角）、IMC 2021 PhotoTourism（大视角光照变化） |
| Baseline | **稀疏**：ALIKED+LightGlue、SIFT+NN、D2Net、R2D2、SP+SG（多数配 PixSfM）。**半稠密**：LoFTR（+PixSfM / +DF-SfM）。**稠密**：UFM、RoMa、RoMa+Dense-SfM（最强对手）。**点图/前馈 3D**：MASt3R、MASt3R-SfM、VGGSfM、VGGT、π³、Map-Anything、Depth-Anything v3 |
| 指标 | 单应四角重投影误差 AUC@1/3/5px（DLT 与 RANSAC 两种 solver）；三角化 Accuracy / Completeness @1/2/5cm；多视图位姿误差 AUC@3°/5°/10°（旋转与平移角误差取最大值） |
| 主要结果 | **HPatches**（Table 1）MV-RoMa 46.1/71.9/80.1（DLT）、47.2/73.2/81.8（RANSAC），均为最优，1px 处差距最大。**ETH3D Type A**（Table 2）81.91/90.45/96.93 acc + 7.52/18.50/41.22 comp，全面超 RoMa（75.58/86.25/94.95 + 5.64/15.73/38.60）。**ETH3D Type B** accuracy 最高 85.88/92.99/98.05，**但 completeness 3.95/9.94/23.81 显著落后 RoMa+Dense-SfM 的 7.38/17.06/36.35**。**Texture-Poor SfM 位姿**（Table 3）51.79/66.77/81.74 vs RoMa+Dense-SfM 49.94/66.23/81.41。**IMC** 51.31/62.92/75.92 vs 48.48/60.79/73.90 |
| 消融 | **Table 4** 组件消融：无（=原版 RoMa）75.58/86.25/5.64/15.73 → 仅 MV-Encoder 77.80/87.38/6.75/17.04 → 二者齐用 81.91/90.45/7.52/18.50。**Table 5A** token 数 512/256/64/16/1 → 41.8/41.8/41.8/41.6/36.1（@1px）。**Table 5B** 交互视图数 5 (41.8/69.9/78.8) vs 1 即成对 (41.2/69.7/78.7)。**Table 7** 组预算 Full vs Half：60.71/74.66/85.88 vs 59.97/74.60/86.23（scene 1000） |
| 附录实验 | **Table 6** 运行时（20 图场景）。**Table 8** 换匹配器构造 token（ALIKED+LG 42.9/70.3/79.1 ≈ UFM 41.8/69.9/78.8）。**Table 9** 聚类 vs 随机采样。**Table 10** 空间覆盖（屏蔽外围 5%/10%/15% → RANSAC@1px 42.5/42.2/41.7）。**Figure 6** 随机采样的空间聚集 vs 聚类的均匀分布。**Figure 7** 边界屏蔽可视化 |
| 失败案例 | **论文未提供任何失败案例分析、定性失败图或误差分布分析**。这是证据链上的一个明显缺口 |

三处评测协议要点，理解结果必须知道：

- **ETH3D 用的是 GT 内参与外参固定的纯三角化**，不做位姿估计。这是一个干净的「对应质量」探针——位姿固定后，点云精度只反映匹配精度。
- **Type A / Type B 的区别是是否包含两视图轨迹**。Type A 与成对匹配器比，Type B 与完整 SfM 流程（RoMa+DF-SfM、RoMa+Dense-SfM）比。这两个划分的边界正是本篇最关键的权衡所在（见 4.1）。
- **稠密方法统一用 balanced sampling 取可比数量的对应**（HPatches 协议，follow DKM / LoFTR / RoMa）。这一点很重要，因为稠密方法可以输出任意多匹配，不控制数量则 AUC 不可比。

<!--SECTION:performance-->

### 4.1 效果与性能解析

#### (1) 真正的对手只有一个，而且赢得很勉强

Table 3 是全篇最有说服力的表，因为多视图位姿估计是端到端指标。把它按「对手类型」重排后，结论一目了然：

| 对手类型 | 代表方法 | Texture-Poor AUC@3°/5°/10° | MV-RoMa 的领先幅度 |
|---|---|---|---|
| 经典稀疏 SfM | COLMAP (SIFT+NN) | 2.87 / 3.85 / 4.95 | **压倒性**（+49/+63/+77） |
| 稀疏 + PixSfM | SP+SG+PixSfM | 14.00 / 19.23 / 24.55 | **压倒性**（+38/+48/+57） |
| 前馈 3D | VGGT | 1.66 / 5.25 / 14.71 | **压倒性**（+50/+62/+67） |
| 前馈 3D（较强） | π³ / Depth-Anything v3 | 2.76 / 10.05 / 32.51 · 2.83 / 9.65 / 31.33 | **压倒性**（约 +49/+57/+49） |
| 点图 SfM | MASt3R-SfM | 7.10 / 18.08 / 42.44 | 大幅领先（+45/+49/+39） |
| 半稠密 + SfM 精化 | LoFTR + DFSfM | 26.07 / 35.77 / 45.43 | 大幅领先（+26/+31/+36） |
| **稠密 + SfM** | **RoMa + Dense-SfM** | **49.94 / 66.23 / 81.41** | **+1.85 / +0.54 / +0.33** |

**这张表读出来的第一件事，其实不是 MV-RoMa 有多强，而是「稠密匹配器 + SfM」这条路线整体有多强。** RoMa+Dense-SfM 单枪匹马就把所有前馈 3D 方法（VGGT 5.25、π³ 10.05、DA-v3 9.65 @5°）甩开了 6 倍以上。低纹理 + 稀疏视角这个场景对前馈 3D 方法是硬伤（推断：这类方法依赖大规模数据学到的形状先验，object-centric 低纹理场景恰好是先验最不可靠的地方，而稠密匹配 + 几何优化不依赖语义先验）。

**第二件事是 MV-RoMa 相对这条路线内部最强基线的增益极小**：@5° 只有 +0.54，@10° 只有 +0.33。IMC 上稍好（+2.83/+2.13/+2.02），但也在 2-3 点量级。

**我的判断：这组对照说明当前 SfM 位姿精度的瓶颈在稠密匹配器本身的质量上，而不在「成对 vs 多视图」这个架构选择上。** 依据是——如果多视图联合是关键，那么把 RoMa 换成 MV-RoMa 应该产生与「把 LoFTR 换成 RoMa」（26.07 → 49.94，+24 点）同量级的跃升；实际只有 1.85 点。换句话说，**这篇论文自己的实验证明了它试图证明的那件事只值 1-3 个点**。

需要为论文说句公道话的地方：Table 3 里 RoMa+Dense-SfM 这一行的 Dense-SfM 是一作 JongMin Lee 自己 CVPR 2025 的工作。**作者拿自己最强的前作当主对手，而不是选一个弱基线来放大增益，这在实验设计的诚实度上值得肯定**。附录 Table 7 单场景对比 DF-SfM w/ RoMa（45.22/63.54/80.54 → 60.71/74.66/85.88）增益要大得多，但那是 scene 1000 单场景，不能代表全集。

#### (2) Type B 的精度-密度权衡：论文没有正面讨论的那个洞

ETH3D Type B（排除两视图轨迹）是最能暴露方法边界的设定：

| 方法 | Accuracy 1/2/5cm | Completeness 1/2/5cm |
|---|---|---|
| RoMa + DF-SfM | 79.32 / 88.42 / 95.82 | 3.13 / 9.79 / 29.10 |
| RoMa + Dense-SfM | 84.79 / 92.62 / 97.77 | **7.38 / 17.06 / 36.35** |
| MV-RoMa | **85.88 / 92.99 / 98.05** | 3.95 / 9.94 / 23.81 |

**accuracy 最高，completeness 在 5cm 处只有对手的 65%（23.81 / 36.35）。** 论文正文对此的表述是 "MV-RoMa achieves the highest accuracy while remaining competitive in completeness"——"remaining competitive" 这个说法我认为撑不住：5cm 阈值下差了 12.5 个点，1cm 下差了近一半。

**我的推断（论文未讨论）**：根因是组结构。MV-RoMa 一次只覆盖 1 源 + 4 目标，一条轨迹的最大长度受限于组大小；而「穷举所有成对再链式串联」在原理上可以把一个点串到场景里所有观测到它的视图上。Type A 包含两视图轨迹时，MV-RoMa 的高质量两视图对应弥补了这个缺口（comp 7.52 > RoMa 5.64）；一旦 Type B 把两视图轨迹排除，**MV-RoMa 剩下的长轨迹数量本身就少于链式方法**，密度自然掉下来。

式 (13) 的评分设计强化了这个效应：如 2.3 节分析， $L(u) + C(u)$ 实际上是长度字典序优先，加上 2 像素 NMS 抑制，采样出来的是「少而长而准」的轨迹集合。**这解释了为什么 accuracy 最高与 completeness 最低会同时出现——它们是同一个设计选择的两面。**

**结论：摘要里 "substantially denser ... 3D reconstructions" 这个主张只在 Type A 下成立。** 需要长轨迹（≥3 视图）密度的场景（例如后续要做 MVS 稠密化、或场景本身视图很多需要充分连接），应当直接选 RoMa + Dense-SfM。

#### (3) 效率：省了，但没省到宣称的那么多

论文的效率主张分两个层次，需要分开评价。

**单组前向层次：主张成立。** 448×448 分辨率下，RoMa 五对并行 340 ms，MV-RoMa 一源五目标 280 ms——**一次前向做五对还更快**。这个数字直接支持了「避开全交叉注意力」的设计有效。

**端到端 SfM 层次：主张要打折。** Table 6 的 20 图场景：

| 配置 | Match | Select&Filter | COLMAP | Refine | Total |
|---|---|---|---|---|---|
| DF-SfM w/ RoMa | 1.5 min | 2 s | 2.5 min | 1.5 min | **5.5 min** |
| MV-RoMa (Full budget) | 3 min | 3 s | 3 min | — | **6 min** |
| MV-RoMa (Half budget) | 1.5 min | 2 s | 2 min | — | **3.5 min** |

**Full budget 比 DF-SfM 还慢（6 vs 5.5 min）。** 只有 Half budget 才快（3.5 min），而且论文说得很明白，省时间的主要来源是**不需要 DF-SfM 的 track refinement 步骤**（1.5 min）——也就是说，**效率优势来自「省掉后处理」这个架构选择，而不是来自匹配本身更快**。匹配阶段 MV-RoMa Full 是 3 min vs RoMa 1.5 min，慢一倍。

还有一笔隐性成本：每组 1.4 秒里有 0.25 秒是跑 UFM 构造 track token（占 18%）。**这是纯增量开销，RoMa 没有对应项**。

**关于 Half budget 的一个有意思的副产品**：Table 7 显示预算减半（ $N\sqrt{N} \to \frac{1}{2}N\sqrt{N}$ ）位姿精度只掉一点点（60.71/74.66/85.88 → 59.97/74.60/86.23，@10° 甚至更高）。论文的解读是「MV-RoMa 的增益主要来自多视图轨迹的一致性，而不是图像对的高密度」。**我认同这个解读，而且认为它比论文自己的主结论更有价值** ——它说明这套方法的正确用法是 Half budget（3.5 min，比 DF-SfM 快 36%），而不是 Full budget。但同时它也削弱了「更稠密」的叙事：既然减半图像对覆盖对精度无害，那么密度本身对位姿就不是关键量。

#### (4) 消融揭示的关键因素：不是模块，是空间分布

Table 4 的组件消融很干净（无组件 = 原版 RoMa 这一点论文明确声明），两个模块都有贡献且可叠加：

| 配置 | Acc 1cm | Acc 2cm | Comp 1cm | Comp 2cm | 相对基线的 acc@1cm 增益 |
|---|---|---|---|---|---|
| 都不用（= RoMa） | 75.58 | 86.25 | 5.64 | 15.73 | — |
| 仅 MV-Encoder | 77.80 | 87.38 | 6.75 | 17.04 | +2.22 |
| 二者齐用 | 81.91 | 90.45 | 7.52 | 18.50 | +6.33 |

**MV-Refiner 的边际贡献（+4.11）大于 MV-Encoder 的（+2.22）。** 这个次序值得注意：论文的叙事重心在 track token 与编码器（占了 3.3 节的大部分篇幅），但真正贡献更多的是精化阶段的像素对齐注意力。推断：三角化精度对**亚像素级**精度敏感，而精化阶段正是决定亚像素精度的地方；编码器改善的是粗匹配的正确率，对已经匹配对的点的定位精度改善有限。

但**最有信息量的消融在附录**，而且论文自己没有把它们的含义讲透：

- **Table 5A（token 数）**：512 / 256 / 64 / 16 / 1 → @1px 41.8 / 41.8 / 41.8 / 41.6 / 36.1。**32 倍的 token 数变化几乎无影响，掉到 1 才崩。**
- **Table 10（空间覆盖）**：token 数固定 512，只屏蔽外围 5% / 10% / 15% → RANSAC@1px 42.5 / 42.2 / 41.7，单调下降。
- **Table 9（聚类 vs 随机）**：UFM 先验下，聚类使中位误差 0.53 → 0.51，RANSAC@5px 80.7 → 81.0。差距很小但方向一致。

**把这三条并起来读，得到的规则是：token 的数量几乎不重要，token 的空间分布很重要。** 论文在 4.5 节写的是 "Using a sufficient number of track tokens yields noticeably better homography accuracy than sparser configurations"——这个表述有误导性，因为 Table 5A 自己的数据显示 16 条就已经 "sufficient" 了，只有 1 条才不够。真正的结论应该是 "spatial distribution matters more than count"，而这个结论要到附录 D.3 才被说出来。

**工程含义**：要省算力就砍 token 数（512 → 64 免费），要保精度就保证空间均匀（聚类采样不可省，边界区域不可丢）。

- **Table 5B（交互视图数）**：5 视图 41.8/69.9/78.8 vs 1 视图（即退化为成对）41.2/69.7/78.7。**这是全篇为「多视图联合优于成对」提供的最直接证据，而它只有 +0.6 / +0.2 / +0.1。** 需要注意这个消融是在同一套多视图训练权重下把交互视图数改成 1，所以它测的是「推理时是否用多视图」而非「架构是否多视图」；但即便如此，这个增益幅度与 Table 3 相对 RoMa+Dense-SfM 的 +1.85 是一致的量级。**两处独立证据指向同一个结论：多视图联合本身值大约 1 个点。**

#### (5) 可比性问题：三处需要交代的不对称

**a) baseline 逐对独立跑，MV-RoMa 单次前向。** 论文在 4.2 节明说 "Our model, MV-RoMa, produces matches to all five target images in a single forward pass, whereas baselines process each pair independently"，在 4.3 节也说 baseline 是「把多视图组拆成源-目标对分别跑」。这个协议对 MV-RoMa 是**公平但有利**的——公平在于两者用的是同一组图像、同一批对应关系；有利在于 MV-RoMa 天然获得了 baseline 拿不到的跨视图信息。这正是论文要论证的点，所以不算问题，但读数字时要记得**这不是控制变量实验，MV-RoMa 多了一个信息源**（而且这个信息源还包含一次额外的 UFM 前向）。

**b) 匹配数量：论文交代了。** 稠密方法统一用 balanced sampling 取可比数量的对应（follow DKM）。这一点必须做，否则稠密方法可以靠输出更多匹配刷 AUC。**论文交代了协议但没给具体数量（unknown）** ——理想情况下应该报出每种方法实际用了多少匹配。

**c) Table 5 的绝对值与 Table 1 不可比。** 4.1 节明说 "Ablation studies are conducted without upsampling"。所以 Table 5A 的 41.8（@1px）与 Table 1 的 46.1 差 4.3 点，纯粹是上采样带来的，不是配置差异。**这一点论文交代得很清楚，但表格本身没有标注，容易误读。**

**d) 一个真正的可比性缺口：Table 3 里没有「RoMa + MV-RoMa 的后处理」这一行。** MV-RoMa 的增益里有多少来自多视图架构、有多少来自 3.5 节那套后处理（跨组置信度选择 + cycle filter + 长度评分 NMS）？论文没有把后处理单独消融。Table 4 的组件消融只覆盖了架构的两个模块，不覆盖后处理。**推断：如果把同一套后处理套在 RoMa 的成对输出上，Table 3 的 +1.85 可能还会缩小。** 这是我认为这篇实验设计里最实质的缺失。

<!--SECTION:limits-->

## 5. 局限与风险

### 论文明确承认的

论文的 Conclusion 与正文**没有独立的 limitation 段落**，也没有失败案例分析。这本身是一个证据缺口。论文承认的内容只散落在方法描述里：

1. **无法在所有图像组上运行**（附录 A 开头）："it is computationally infeasible to run our model on all possible image groups in a scene"。这是承认了方法的适用范围是「小组 + 组间合并」，不是真正的全局多视图。
2. **依赖现成匹配器**（3.3.1 节的前提）：track token 必须由外部匹配器提供。论文把这当作灵活性（附录 D.1 证明换匹配器可行），但它同时是一个依赖。

### 我推断的风险

3. **精度-密度权衡（最实质的局限）**。如 4.1(2) 分析，Type B 下 completeness 在 5cm 处只有 RoMa+Dense-SfM 的 65%。这不是调参能修的，它源于两个结构性原因：(i) 组结构限制了轨迹最大长度（1 源 + K 目标）；(ii) 式 (13) 的长度优先评分 + 2px NMS 主动追求「少而准」。**影响：如果下游需要长轨迹密度（MVS 稠密化、大场景充分连接、需要冗余观测做鲁棒 BA），这个方法会比链式方法更差。**

4. **track token 是「精化型」先验，不是「发现型」的**。初始成对匹配在某区域完全失效 → 该区域没有 track token → 多视图信息传不进去 → 该区域的匹配质量退化回原版 RoMa 的水平。**Table 10 的空间覆盖实验实际上就是这个失效模式的人工模拟**：人为屏蔽边界区域的 token，性能单调下降。真实场景里这种「无 token 区」会出现在：极端低纹理、强反光/透明、大面积重复结构（先验匹配全错而非缺失，这种情况更危险）。**论文没有做「先验质量退化」的鲁棒性实验**（例如故意注入错误匹配），这是我最想看到而没有的实验。

5. **误差沿 coarse-to-fine 金字塔传播的风险被放大了**。像素对齐注意力用上一级 warp 做对齐，warp 错则聚合错误位置的特征。原版 RoMa 里一个错误的 warp 只影响该像素自己；MV-RoMa 里它会导致 V-1 个视图的特征被错误对齐后聚合进来——**错误的影响面从 1 变成 V**。论文没有分析这个失效模式。推断：在遮挡边界处（一个像素在部分目标视图可见、部分不可见）这个问题最严重，而遮挡边界恰好是重建质量的关键区域。

6. **视图数 V 的可扩展性未被验证**。全部实验都是 V=5（1 源 + 4 目标）或 1 源 + 5 目标（HPatches）。Table 5B 只对比了 5 vs 1，**没有 V=8/16/32 的曲线**。像素对齐注意力的复杂度是 $O(HW \cdot V^2)$ ，对 $V$ 是二次的——V 增大到几十时显存与时间会成为瓶颈，而这恰好是 track-guided 编码器路线（ $O(V^2)$ 只作用在 T 个 token 上）本来想避免的。**推断：这个方法的 V 有一个不大的实用上界，具体值未知（unknown）。** 附录 A 说 "up to K target images" 但没给 K 的上限。

7. **显存与分辨率的组合成本**。推理时基础分辨率 672×672，上采样到 1344×1344；同时要持有 V 个视图的多级特征金字塔（stride 8/4/2/1）。**论文完全没有报告显存占用（unknown）**。这对判断能否在消费级显卡上跑很关键，尤其是要提高 V 或分辨率时。

8. **组采样有 5 个未给值的超参**。式 (18) 的 $\alpha\_{src}$ 、 $\alpha\_{tgt}$ 、 $\lambda$ ，式 (16) 的重叠阈值 $\tau$ ，加上 $G\_{budget}$ 的具体常数——**论文只给了 $\beta = 0.75$** 。式 (6) 的空间尺度 $\sigma$ 也没给值。这些都是复现时必须自己定的，且会影响结果。

### 工程落地风险

9. **系统依赖链变长**。完整流程需要：外部匹配器（UFM）→ 图像检索模型（若用式 15 的 feature-based overlap）→ MV-RoMa → COLMAP。相比 RoMa + COLMAP 多了一到两个组件，每个都有自己的版本/权重/许可问题。

10. **Full budget 配置反而比 DF-SfM 慢**（6 vs 5.5 min）。要拿到效率优势必须用 Half budget，而这是论文放在附录的配置，主表用的是 Full。**默认配置不是最优配置，这是一个容易踩的坑。**

11. **无训练代码 → 无法在自有数据上微调**。这对工业落地是硬约束：如果目标域（例如工业检测、卫星影像）与 MegaDepth/ScanNet 分布差异大，只能用现成权重推理，不能适配。

### 许可证 / 数据风险

12. **仓库无 LICENSE 文件——这是最严重的落地障碍**。已核实：`IceTea-CV/MV-RoMa` 共 92 个文件，**无 LICENSE**。按 GitHub 与著作权默认规则，**未附许可证即视为作者保留全部权利**：法律上不可再分发、不可修改分发、不可商用，严格说连「clone 下来在公司内部项目里用」都是无授权的。

13. **权重托管在 Google Drive**（outdoor_final.pth / indoor_final.pth）。风险有三：链接可能失效、无版本管理与校验和、国内访问需代理。且**权重本身的许可与仓库同样不明**。

14. **继承的许可约束**。模型基于 DINOv2（Apache 2.0，但早期版本曾有非商用条款需确认具体版本）、VGG19、RoMa（RoMa 官方仓库为 MIT），推理时还依赖 UFM 权重。**这些上游许可与本仓库的「无许可证」叠加，使得商用路径完全不清晰。**

15. **训练数据的许可**。MegaDepth 与 ScanNet 都是研究用途数据集，ScanNet 需签署使用协议。若日后训练代码放出，训练复现仍需自行申请数据。

<!--SECTION:lineage-->

## 方法谱系

- **直系父辈（架构、损失、评测协议全部沿用）**：[RoMa](2024-roma.md) — 这条关系是全篇的骨架，需要写足。MV-RoMa 保留了 RoMa 的**全部**核心组件：DINOv2 粗特征编码器、全局匹配器 $G_\theta$ （式 8 明确写的是 "the global matcher $G$ of RoMa"，未改动）、VGG19 细特征金字塔（stride 8/4/2/1）、regression-by-classification 的粗匹配策略、残差式迭代精化（式 4 的形式沿用）、**以及 RoMa 的 robust loss（4.1 节：using the robust loss function from RoMa）**。改动只有两处：DINOv2 后半段每个 block 插入 track-guided 模块；精化器的单视图 ConvNet 换成多视图像素对齐注意力 + ConvNeXt。**Table 4 里「两个模块都不用」这一行论文明确声明 "corresponds to the original RoMa"** ——这句话把谱系关系钉死了：MV-RoMa = RoMa + 两个多视图补丁。连名字都是 RoMa 加前缀。**读这篇之前必须先读 RoMa**，否则式 (1)-(4) 与 2.1 节的「保留了什么」都无法理解。
- **一作的前作，也是最强对手**：**Dense-SfM**（本仓库暂无记录，CVPR 2025，JongMin Lee & Sungjoo Yoo，即本文同一批作者）— Table 3 里的 RoMa + Dense-SfM 是唯一与 MV-RoMa 同量级的基线（49.94/66.23/81.41 vs 51.79/66.77/81.74）。**本文与它的关系是「同一个团队对同一个问题的第二次尝试」**：Dense-SfM 走后处理式（拿成对匹配再优化轨迹），MV-RoMa 走前向式。作者拿自己最强前作当主对手，值得肯定。
- **技术来源（非同方向）**：Tracktention（视频点跟踪注意力，CVPR 2025，本仓库暂无记录）— track-guided 模块的三段式（attentional sampling → 沿轨迹传播 → attentional splatting）直接来自它。**MV-RoMa 的改动是去掉 view-index embedding 以获得视图序无关性，并加上可见性掩码处理部分可见轨迹。** 这是一次「从视频跟踪搬到多视图匹配」的跨领域移植。
- **先验提供者（运行时依赖，不是谱系父辈）**：UFM（统一宽基线匹配与光流，本仓库暂无记录）— 默认用它跑初始成对匹配构造 track token。附录 D.1 证明可换成 [LightGlue](2023-lightglue.md) + ALIKED（42.9/70.3/79.1 ≈ 41.8/69.9/78.8），所以这是**可替换的组件依赖**而非架构继承。
- **backbone 与下游**：DINOv2（编码器，本仓库暂无记录）、[COLMAP](../3d-reconstruction/2016-colmap.md)（SfM 后端，全部三角化与位姿实验都跑在它上面，第 3.5 节的后处理产物直接喂给它）。
- **被本文取代 / 竞争的路线**：
  - **后处理式一致性**：PixSfM、DF-SfM（本仓库暂无记录）— 论文的两条主要批评对象（逐轨迹精化算力不可行 + 依赖初始匹配质量）。Table 3 里 LoFTR+DFSfM 26.07/35.77/45.43 远落后。
  - **稀疏多视图协同匹配**：CoMatcher、End2End multi-view feature matching（本仓库暂无记录）— 同样做多视图联合推理，但**限制在预检测关键点上**，这是本文声称的 novelty 边界所在。
  - **半稠密路线**：LoFTR 系（LoFTR 本身本仓库暂无记录；这条半稠密线在本仓库以 [VMatcher](2025-vmatcher.md) 的 State-Space 变体记录）— Table 1/3 的基线，被稠密路线整体超越。
- **同期但未构成依赖的对照组（Table 3 的 Deep / Point-Based 类）**：[VGGT](../3d-reconstruction/2025-vggt.md)、[π³](../3d-reconstruction/2026-pi3.md)、[Depth Anything 3](../3d-reconstruction/2025-depth-anything-3.md)、[MapAnything](../3d-reconstruction/2025-mapanything.md)、[MASt3R](../3d-reconstruction/2024-mast3r.md)（论文比的是 MASt3R-SfM）— 全部是前馈 3D 路线。**它们在 Texture-Poor SfM 上被 MV-RoMa 与 RoMa+Dense-SfM 双双大幅超越（VGGT @5° 5.25 vs 66+），这个对照的信息量很大**：低纹理稀疏视角场景下，「稠密匹配 + 几何优化」仍显著优于「大模型直接回归几何」。论文也引 MV-DUSt3R+ / VGGT / π³ 作为「全交叉注意力代价高」的反例来支撑自己的效率设计。
- **同方向但无引用关系（本仓库记录，供横向对照）**：[RoMa v2](2025-romav2.md)（RoMa 原作者团队的正统续作，走「更强更快更稠密」的规模化路线）、[LoMa](2026-loma.md)（同团队的稀疏路线规模化）、[GIM](2024-gim.md)、[Zero-Shot DINOv3 Matching](2026-zeroshot-dinov3-match.md)。**值得注意的是 MV-RoMa 建立在 RoMa v1 而非 v2 上**，而 RoMa v2 已经在成对设定下提升了精度——**这意味着 MV-RoMa 相对「RoMa v2 + Dense-SfM」的增益可能比论文报告的 1-3 点更小，甚至可能为负。论文没有做这个对比（unknown）。**

<!--SECTION:compare-->

## 6. 与相似方法对比

### 先看一张「按解决一致性的位置」分类的地图

多视图一致性可以在四个不同位置解决，这是理解本篇定位的最有效框架：

| 一致性在哪里被处理 | 代表方法 | 优点 | 结构性缺陷 |
|---|---|---|---|
| **不处理**（每对独立） | [RoMa](2024-roma.md)、[RoMa v2](2025-romav2.md)、[LoMa](2026-loma.md) | 最简单、最快、组件独立 | 链式串联产生碎片化与几何不一致轨迹 |
| **后处理**（拿到匹配再修） | PixSfM、DF-SfM、Dense-SfM | 可套在任何匹配器上、模块化 | 逐轨迹优化对稠密匹配器算力不可行；精度上界被初始匹配锁死 |
| **前向 + 稀疏关键点** | CoMatcher、End2End MV matching | 联合推理、算力可控 | 精度受关键点检测器制约 |
| **前向 + 稠密（本篇）** | **MV-RoMa** | 一致性内生、无逐轨迹优化、亚像素精度 | 组结构限制轨迹长度 → 长轨迹密度低；依赖初始先验；V 的可扩展性未验证 |
| **绕开匹配**（直接回归几何） | [VGGT](../3d-reconstruction/2025-vggt.md)、[π³](../3d-reconstruction/2026-pi3.md)、[Depth Anything 3](../3d-reconstruction/2025-depth-anything-3.md)、[MapAnything](../3d-reconstruction/2025-mapanything.md) | 端到端、快、无需 SfM 后端 | 低纹理稀疏视角下精度差一个数量级（Table 3 实证） |

**我从这张地图读出的核心判断**：MV-RoMa 占的位置是空的、且填得合理，但**这个位置本身的收益上限不高**。理由在 4.1(1)：一致性处理位置从「后处理」换到「前向」只值 1-3 个 AUC 点，而从「稀疏」换到「稠密」值 24 点（LoFTR+DFSfM 26.07 → RoMa+Dense-SfM 49.94）。**稠密 vs 稀疏是主要矛盾，多视图 vs 成对是次要矛盾。**

### 逐方法对照

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| [RoMa](2024-roma.md) | **直系父辈**：DINOv2 粗特征 + VGG19 细特征 + 全局匹配器 $G$ + 残差迭代精化 + robust loss，全部沿用；Table 4 的「无组件」行就是原版 RoMa | RoMa 每对独立、无外部依赖、无组采样；MV-RoMa 需要 UFM 先验 + 组采样 + 组间合并。精度上 MV-RoMa 全面更好（HPatches DLT 41.0/67.9/76.9 → 46.1/71.9/80.1；ETH3D Type A acc 75.58 → 81.91）；单组前向也更快（五对 340ms → 280ms） | **需要通用两视图匹配器、需要成熟代码 + 明确许可（RoMa 为 MIT）、需要可微调**，选 RoMa。只在「多视图 SfM 前端」这一个用途上 MV-RoMa 更好 |
| [RoMa v2](2025-romav2.md) | 同为 RoMa 的后继，都想超越 RoMa v1 | **两条完全不同的轴**：RoMa v2 走规模化（更难数据、更快、更稠密），仍是成对；MV-RoMa 走多视图化，规模不变。**关键未知：论文没有与 RoMa v2 对比。** 推断 RoMa v2 + Dense-SfM 可能已经吃掉 MV-RoMa 的部分增益（因为 4.1 的分析显示瓶颈在匹配器质量而非架构） | 需要通用高质量成对匹配、需要速度与开源可用性，选 RoMa v2。**这两条轴原则上可叠加**——把 MV-RoMa 的两个模块搬到 RoMa v2 上是最直接的后续工作 |
| LoFTR + DF-SfM（本仓库无记录，半稠密路线可参考 [VMatcher](2025-vmatcher.md)） | 都以 SfM 为最终目标，都在 Texture-Poor SfM 与 ETH3D 上评测，都追求几何一致轨迹 | DF-SfM 是**后处理式**（逐轨迹优化关键点位置），LoFTR 是半稠密。数字差距巨大：Texture-Poor 26.07/35.77/45.43 vs 51.79/66.77/81.74。**但要注意这个差距主要来自 LoFTR → RoMa（半稠密 → 稠密），不是来自 DF-SfM → MV-RoMa** | 算力受限（LoFTR 比 RoMa 轻）、或需要能套在任意匹配器上的模块化后处理，选 DF-SfM 路线 |
| Dense-SfM（本仓库无记录，一作前作 CVPR 2025） | **同一团队、同一目标、Table 3 里唯一同量级的对手**；MV-RoMa 的 cycle consistency 过滤直接引用它 | Dense-SfM 是后处理式（RoMa 输出 + 稠密一致匹配优化），MV-RoMa 是前向式。**精度：MV-RoMa 微弱领先（+1.85/+0.54/+0.33）。密度：Type B 下 Dense-SfM 大幅领先（comp@5cm 36.35 vs 23.81）** | **需要长轨迹密度、需要模块化（可换匹配器）、需要更成熟的实现**，选 RoMa + Dense-SfM。这是我目前会推荐的默认选择 |
| [VGGT](../3d-reconstruction/2025-vggt.md) / [π³](../3d-reconstruction/2026-pi3.md) / [Depth Anything 3](../3d-reconstruction/2025-depth-anything-3.md) / [MapAnything](../3d-reconstruction/2025-mapanything.md) | 都做多视图联合推理、都用注意力做跨视图信息交换、都在多视图位姿上评测 | **本质不同**：它们直接回归 3D 几何（点图/深度/位姿），不输出像素级对应，不需要 SfM 后端；MV-RoMa 只输出对应，几何交给 COLMAP。**论文引它们作为「全交叉注意力代价高」的反例。数字上 Texture-Poor SfM 差距是数量级的（VGGT @5° 5.25、π³ 10.05 vs MV-RoMa 66.77）**，但 IMC 上差距小得多（VGGT 52.74 vs 62.92），说明这个差距是低纹理场景特有的 | **需要秒级速度、无需标定、任意视图数、需要完整 3D 输出（点云/深度/位姿一次出）**，选前馈 3D 方法。**需要极致几何精度、场景低纹理或视角稀疏、能接受分钟级 SfM**，选 MV-RoMa 路线。两者不是替代关系而是不同精度-速度档位 |
| [MASt3R](../3d-reconstruction/2024-mast3r.md) / MASt3R-SfM | 都提供像素级对应并接 SfM | MASt3R 在 3D 里做匹配（点图 + 局部特征头），是「几何优先」；MV-RoMa 是「匹配优先」。Table 3 MASt3R-SfM 7.10/18.08/42.44，Table 1 MASt3R 25.7/52.9/64.3（DLT），均明显落后 | 需要匹配 + 3D 一体化、需要成熟开源生态，选 MASt3R；纯追求匹配精度选稠密路线 |
| [LightGlue](2023-lightglue.md) + ALIKED | **在本篇里不是竞品而是可选组件**——附录 D.1 用它替代 UFM 构造 track token，结果相当（42.9/70.3/79.1 vs 41.8/69.9/78.8） | 稀疏 vs 稠密的根本差异。作为独立方法 Table 1 里 32.6/64.6/75.3（DLT），落后 MV-RoMa 13.5 点 | 需要毫秒级匹配、需要极低显存、需要成熟工程集成，选 LightGlue。**若已有 LightGlue pipeline，附录 D.1 说明可以直接用它的输出喂 MV-RoMa** |
| [Zero-Shot DINOv3 Matching](2026-zeroshot-dinov3-match.md) | 都用 DINOv2/v3 系自监督特征做匹配基础 | 那篇是**零样本、免训练**（多对多关联直接从预训练特征出匹配）；MV-RoMa 需要 200K 步训练。精度不可比（评测集不同） | 无训练资源、需要快速在新域上试，选零样本路线；追求精度选 MV-RoMa |

### 选型建议（我的结论）

- **多视图 SfM 前端，追求点云 accuracy**：MV-RoMa 有优势（ETH3D Type B acc 85.88 最高），但记住 completeness 的代价。
- **多视图 SfM 前端，追求点云 completeness 或长轨迹**：选 RoMa + Dense-SfM。
- **通用两视图匹配**：选 RoMa / RoMa v2（MV-RoMa 在 V=1 时退化，Table 5B 显示只有 41.2 vs 41.8，且多了 UFM 的开销）。
- **需要速度或完整 3D 输出**：选前馈 3D 方法，接受精度损失。
- **需要商用许可**：**不能选 MV-RoMa**（无 LICENSE），选 RoMa（MIT）或 MapAnything（Apache 2.0）。

<!--SECTION:repro-->

## 7. 复现判断

> **结论先说：可以「跑起来看效果」，不能「复现训练」，更不能「用在产品里」。** 三个层次的可行性差异极大，混在一起谈会误判。

- **Git 地址**：<https://github.com/IceTea-CV/MV-RoMa>；项目页 <https://icetea-cv.github.io/mv-roma/>
- **是否开源**：**是，但只有推理**（`open_source: true`）。已核实（2026-08-03）：仓库共 72 个 blob，含 `demo.py`、`eval_hpatches.py`、`src/`、`requirements.txt`、`hpatches_dataset`。
- **是否开源训练**：**否**（`training_open_source: "false"`）。2026-08-03 复核：全仓库 72 个 blob 内**无任何 train/finetune 脚本**。**后果**：200K 步的训练无法复现；无法在自有数据上微调；损失函数在多视图设定下的具体组织方式（2.4 节标记的 unknown）无法从代码反查。
- **代码可用性**：**中等**。有 demo 与 HPatches 评测脚本，说明「跑推理 + 复现 Table 1」路径是通的。但缺三块：(i) 训练代码；(ii) ETH3D / Texture-Poor SfM / IMC 三个 SfM 评测的完整脚本（Table 2/3 的复现路径不清楚）；(iii) 附录 A 的两阶段组采样实现（未确认是否包含，若无则 SfM 集成要自己写，而它有 5 个未给值的超参）。
- **权重可用性**：**有但脆弱**。`outdoor_final.pth` / `indoor_final.pth` 托管在 **Google Drive**。风险：链接失效、无校验和、无版本管理、国内访问需代理。**且权重许可与仓库一样不明。**
- **许可证**：**无 LICENSE 文件 —— 这是本篇最严重的问题。** 按著作权默认规则，未附许可证 = **作者保留全部权利**：不可再分发、不可修改后分发、不可商用。这不是「许可宽松」而是「无授权」。**任何商业用途或对外发布的衍生作品在法律上都不成立。** 学术使用（本地跑、写论文引用）通常被默许，但这是惯例而非法律许可。
- **数据可获得性**：
  - **推理数据：好**。HPatches 公开直下；ETH3D 公开（训练划分带 GT 位姿）；IMC 2021 PhotoTourism 公开；Texture-Poor SfM 来自 DF-SfM，需从其项目页获取。
  - **训练数据：中等且无意义**（既然无训练代码）。MegaDepth 公开但需 MVS 深度；ScanNet 需签署使用协议；MegaDepth 的多视图组来自 DF-SfM 提供的划分（需另外获取）。
- **额外依赖**：**UFM 权重**（构造 track token 的默认匹配器）。这是一个独立的外部模型，其可获得性与许可需单独确认（**本次未核实，unknown**）。若 UFM 不可得，附录 D.1 说明可换成 ALIKED + LightGlue（两者许可清晰，LightGlue 为 Apache 2.0）——**这条降级路径是有价值的备选**。
- **预计环境成本**：
  - **推理**：论文用 RTX 6000 Ada（48GB）与 A6000（48GB）。基础分辨率 672×672 上采样到 1344×1344 且要持有 5 个视图的多级金字塔，**显存需求未报告（unknown）**。粗估（未验证）：672 基础分辨率 + V=5 应该能在 24GB 卡上跑，1344 上采样可能需要 40GB+ 或分块。**这是复现前第一个要实测的量。**
  - **训练**：无代码，但可从论文估：200K 步 × batch 4，每步要前向 5 张图 + track 模块。**推断**是数百到一千 GPU 小时量级（未验证）。若日后放出训练代码，这个量级对学术小组是可承受的（远小于 VGGT 类预训练）。
- **最小复现路径**（按投入递增）：
  1. **跑 demo（半天）**：clone 仓库 → Google Drive 下权重 → 准备 1 源 + 4 目标的共视图像组 → `demo.py`。目标是先确认三件事：**显存占用、UFM 依赖能否满足、单组耗时是否与附录 B.1 的 280ms 量级一致**。
  2. **复现 Table 1（1-2 天）**：HPatches 直下，`eval_hpatches.py` 已提供。**这是唯一有官方脚本的评测，也是唯一能确认权重正确性的锚点。** 目标数字：DLT 46.1/71.9/80.1、RANSAC 47.2/73.2/81.8。
  3. **复现 Table 5A 的 token 数消融（1 天，投入产出比最高）**：把 T 从 512 降到 256/64/16，看是否复现「32 倍变化无影响」。**这是本篇最有工程价值的结论，且验证成本极低**（不需要训练，只改推理配置）。若成立，可直接把 T=64 作为默认省算力配置。
  4. **复现 Table 2 的 ETH3D 三角化（1-2 周）**：需要自己接 COLMAP、实现 3.5 节的后处理（三个超参论文给了）与附录 A 的组采样（**5 个超参未给，要自己调**）。**重点是自行验证 Type A / Type B 的精度-密度权衡** ——这是论文没有正面讨论的点，独立验证有价值。
  5. **不建议做**：复现训练（无代码）、复现 Table 3 的完整 SfM 位姿（需 Texture-Poor SfM 数据 + Dense-SfM 基线，工程量大且结论已明确）。
- **值得独立做的实验（论文缺失的）**：
  - **先验鲁棒性**：故意向 track token 注入 x% 的错误匹配，看性能退化曲线。这直接检验第 5 节风险 4。**论文完全没做，而这是这套方法最关键的失效模式。**
  - **V 的扩展曲线**：V = 2/5/8/16 的精度与显存。论文只有 5 vs 1（Table 5B）。
  - **后处理单独消融**：把 3.5 节的后处理套在原版 RoMa 的成对输出上，看 Table 3 的 +1.85 还剩多少。**这是 4.1(5) 指出的最实质的实验缺口。**
- **是否值得复现**：**值得跑推理与前三步，不值得投入 SfM 全流程复现。**
  - **值得的理由**：有推理代码 + 权重 + HPatches 脚本，第 1-3 步总成本不到一周，就能确认「显存 / 速度 / token 数可压缩」三个工程关键量。track token 这个设计可以脱离本文被复用，值得亲手验证一次。
  - **不值得的理由**：核心结论（相对 RoMa+Dense-SfM 只有 1-3 点，Type B 有密度代价）已经从论文数字读得很清楚，自己重跑不会改变判断；SfM 全流程要补 5 个未给超参 + 自写组采样，工程量大而信息增量小；**无许可证意味着做出来的东西不能用**，投入产出比差。
  - **正确用法**：把它当**思路资产**而非**工程资产**。三个可搬走的想法——(i) 用稀疏 track token 当跨视图信息中介（可插到任何逐图独立的 backbone 上）；(ii) warp 对齐后做逐像素注意力（任何 coarse-to-fine 精化都能用）；(iii) 式 (13) 把轨迹长度放进采样评分。这三点都不需要复现整篇就能用。

<!--SECTION:next-->

## 8. 后续动作

- [ ] **优先且低成本（一周内）**：跑 demo + 复现 Table 1 + 复现 Table 5A 的 token 数消融。三个目标量：**显存占用**（论文未报，第 5 节风险 7）、**单组耗时是否符合 280ms**、**T=64 是否真的无损**。若 T=64 无损，这是可以直接用的省算力结论。
- [ ] **补做论文缺失的先验鲁棒性实验**：向 track token 注入 5%/10%/20% 错误匹配，测性能退化。这检验第 5 节风险 4（「精化型先验」的失效模式），是这套方法最关键的未知量。若退化陡峭，则「依赖初始成对匹配」这条批评（论文用来批 PixSfM/DF-SfM 的）同样适用于它自己。
- [ ] **追踪许可证**：`IceTea-CV/MV-RoMa` 当前**无 LICENSE**。下次 review 重查是否补上，以及权重是否从 Google Drive 迁到 HuggingFace。**在补上明确许可之前，本篇不能进入任何工程选型清单。**
- [ ] **追踪训练代码**：README 是否新增训练脚本 / checklist。若放出，`training_open_source` 需从 `"\\"` 改为 `true`，且 2.4 节的「损失函数如何组织」这个 unknown 可以从代码确认。
- [ ] **确认 UFM 的可获得性与许可**（本次未核实）。它是默认先验提供者，若不可得则必须走 ALIKED+LightGlue 降级路径（附录 D.1 证明可行）。
- [ ] **补 3 篇谱系断点的记录**：**RoMa v2 已有记录**，但缺 (i) **Dense-SfM**（CVPR 2025，一作前作，Table 3 唯一同量级对手，是理解本篇定位的必需前作）；(ii) **DF-SfM**（CVPR 2024，本篇的主要批评对象 + MegaDepth 训练组的提供者）；(iii) **Tracktention**（CVPR 2025，track-guided 模块的直接来源）。这三篇缺失使本篇的谱系链有三处断点，其中 Dense-SfM 最关键。
- [ ] **追问一个关键对比缺口**：本篇建立在 RoMa v1 上，而 [RoMa v2](2025-romav2.md) 已在成对设定下提升精度。**「RoMa v2 + Dense-SfM」是否已经追平甚至超过 MV-RoMa？** 若答案是「是」，那么本篇的 1-3 点增益就被规模化路线吃掉了。这是我认为最值得跟进的开放问题，也是把 MV-RoMa 的两个模块移植到 RoMa v2 上这条后续工作的动机。
- [ ] **若建 comparisons 条目**，建议主题是「**多视图一致性可以在四个位置被处理**」（不处理 / 后处理 / 前向+稀疏 / 前向+稠密 / 绕开匹配），第 6 节的地图表可直接复用。核心论点：**稠密 vs 稀疏是主要矛盾（值 24 点），多视图 vs 成对是次要矛盾（值 1-3 点）**。这个论点跨越 image-matching 与 3d-reconstruction 两个方向，值得单独立一条。
- [ ] **单独记一条工程判断**：Table 6 显示 **Full budget 比 DF-SfM 慢（6 vs 5.5 min），只有 Half budget 才快（3.5 min）**，而 Table 7 显示预算减半几乎无精度损失。**这意味着论文的默认配置不是最优配置。** 若日后使用这套方法，起点应该是 Half budget。
- [ ] 关注是否有后续工作把 **V 推到更大**（本篇全部实验只有 V=5，像素对齐注意力对 V 是二次的）。这是「一源多目标」范式能否扩展到真正大规模多视图的关键，也是本篇与前馈 3D 方法（可吃几十上百视图）之间最大的能力鸿沟。

<!--SECTION:Sources-->

## Sources

- Paper: <https://arxiv.org/abs/2603.27542>（v1，2026-03-29 提交，cs.CV；CVPR 2026）
- Project page: <https://icetea-cv.github.io/mv-roma/>
- Code: <https://github.com/IceTea-CV/MV-RoMa>
- 全文与公式取自 `pdftotext -layout` 抽取的 arXiv PDF（含附录 A-D、Table 1-10、Figure 1-7）
- 开源核实（2026-08-03）：仓库 92 个文件，含 `demo.py` + `eval_hpatches.py`，**无训练代码、无 LICENSE 文件**；权重 `outdoor_final.pth` / `indoor_final.pth` 托管于 Google Drive
- 作者归属：Jongmin Lee\*† (KAIST)、Seungyeop Kang\* (SNU)、Sungjoo Yoo (SNU)；\* equal contribution，† Work performed at Seoul National University
