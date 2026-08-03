---
type: learning-basics
topic: deep-learning
maturity: draft
updated: 2026-07-31
---

# 基础：深度学习架构与训练范式

> 本文是**基础方向文档**，不挂在任何一个 `papers/` 方向下，供多个方向复用（3D 重建、世界模型、视觉基础模型、图像匹配都要用）。写法：**直觉 → 公式逐符号 → 在论文里怎么用**。
>
> 每个小节带 HTML 锚点，论文 frontmatter 用 `prerequisites: [basics-deep-learning#attention]` 引用，由 `scripts/build_indices.py` 校验锚点存在。
>
> 相邻基础文档：[三维几何数学](./basics-3d-geometry.md)、[大模型基础](./basics-llm.md)。

## 1. Transformer 与自注意力 <a id="attention"></a>

> Attention Is All You Need, Vaswani et al., 2017（arXiv 1706.03762）

**直觉**：给一组 token（可以是词、也可以是图像 patch），**自注意力**让每个 token 去「看」所有其他 token，按相关性加权地吸收它们的信息。没有卷积的局部窗口限制——任意两个 token 一步之内就能交互。这正是前馈重建需要的：让不同视图、不同像素的信息**全局互通**。

![Transformer 整体架构（来源：arXiv 1706.03762, Vaswani et al. 2017）](../assets/learning/3d-reconstruction-prereq/tf-arch.png)

*图：Transformer 编码器-解码器结构，核心是堆叠的多头自注意力 + 前馈层。（来源：arXiv 1706.03762）*

### 1.1 Q、K、V 到底是什么——一个「查字典」的类比

先别看公式。想象你在图书馆检索：

- 你心里有个**问题**（"我想找关于恐龙的书"）——这就是 **Query（查询，Q）**：「我这个 token 想要什么信息」。
- 每本书的书脊上有**标签/关键词**（"恐龙""化石""侏罗纪"）——这就是 **Key（键，K）**：「我这个 token 能提供什么、可以被谁匹配到」。
- 书里真正的**内容**——这就是 **Value（值，V）**：「如果你匹配上我，你实际拿走的信息」。

检索过程 = 拿你的 Query 去和每本书的 Key 比对相似度，越像的书给越高权重，然后按权重把这些书的 Value（内容）加权汇总成答案。**自注意力就是让每个 token 都做一次这样的检索**。

关键点:Q、K、V **不是三种不同的东西,而是同一个 token 用三个不同的线性层 $W\_Q,W\_K,W\_V$ 投影出来的三个「身份」**。同一个 token $x$：

$$
q = x W_Q, \qquad k = x W_K, \qquad v = x W_V
$$

- $q$：它作为「提问者」的样子。
- $k$：它作为「被检索的候选」的样子。
- $v$：它被选中后交出的实际内容。

为什么要拆成三个而不是直接用 $x$ 本身两两点积？因为「一个 token 该关注谁」和「它被关注时该交出什么」是两回事——拆成可学习的 $W\_Q,W\_K,W\_V$，模型才能分别学「怎么提问」「怎么被检索」「交出什么」。

### 1.2 缩放点积注意力（公式逐符号）

把上面「查字典」写成矩阵形式（ $n$ 个 token 一起算）：

$$
\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\!\left( \frac{Q K^{\top}}{\sqrt{d_k}} \right) V
$$

逐符号：

- $Q, K, V$：把 $n$ 个 token 的 $q/k/v$ 各自堆成矩阵，形状分别是 $n\times d\_k$ 、 $n\times d\_k$ 、 $n\times d\_v$ 。
- $Q K^{\top}$：**每个 query 和每个 key 做点积**，得到 $n\times n$ 的**相关性得分矩阵**。第 $i$ 行第 $j$ 列 = 「token $i$ 的问题」和「token $j$ 的标签」有多匹配。点积越大越相关——这就是「谁该关注谁」。
- $\sqrt{d\_k}$：缩放因子（ $d\_k$ 是 key 的维度）。维度越高点积数值越容易变得很大，会把 softmax 推到「几乎 one-hot」的饱和区、梯度接近 0；除以 $\sqrt{d\_k}$ 把方差拉回来，训练才稳。
- $\mathrm{softmax}(\cdot)$：对得分矩阵**逐行**归一化，让每个 token 分配给所有 token 的权重加起来 = 1（这就是「注意力权重」）。
- 右乘 $V$：用这组权重去**加权求和所有 token 的 value**。token $i$ 的输出 = 它最关注的那些 token 的内容的加权平均。

一句话:**注意力 = 用「问题-标签」的匹配度当权重,对「内容」做加权平均**。

### 1.3 自注意力 vs 交叉注意力——区别只在 Q 和 K/V 从哪来

公式一模一样，唯一区别是 **Q、K、V 的来源**：

![自注意力 vs 交叉注意力（自绘）](../assets/learning/3d-reconstruction-prereq/self-vs-cross-attn.png)

*图：左=自注意力，Q/K/V 都来自同一组 token（token 之间互相看）；右=交叉注意力，Q 来自序列 A，K/V 来自序列 B（A 去 B 里检索信息）。（自绘）*

- **自注意力（Self-Attention）**： $Q,K,V$ **都从同一组 token 算出来**。序列里的 token 互相看、互相吸收信息。ViT 里同一张图的所有 patch 互相看，就是自注意力。
- **交叉注意力（Cross-Attention）**： $Q$ 来自**序列 A**， $K,V$ 来自**另一组序列 B**。即「A 的每个 token 拿自己的 query 去 B 里检索、把 B 的内容取回来」。用于**两组信息之间的对齐/融合**。

这个区别是读前馈重建论文的关键：**DUSt3R 两个分支之间就是交叉注意力**——分支 1（图 A 的 token）的 query 去看分支 2（图 B 的 token）的 key/value，两张图的信息就在 attention 里隐式对齐了，**不需要显式做特征匹配**。这正是「无需匹配也能对齐两张图」的机制根源。

### 1.4 多头注意力——为什么要拆成多个头

单个注意力只能学**一种**「什么算相关」。但 token 之间的关系是多样的：几何上「空间相邻」是一种相关，语义上「同属一个物体」是另一种相关。用一个 softmax 权重矩阵，这些关系会被迫挤在一起、互相平均掉。

**多头注意力（Multi-Head Attention）** 的做法：把 $d$ 维的 Q/K/V **切成 $h$ 份**（每份 $d/h$ 维），每一份是一个「头」，**各自独立做一次上面的注意力**，最后把 $h$ 个头的输出**拼接**起来再过一个线性层：

$$
\mathrm{MultiHead}(Q,K,V) = \mathrm{Concat}(\mathrm{head}_1,\dots,\mathrm{head}_h)\,W_O,
\quad \mathrm{head}_i = \mathrm{Attention}(Q W_i^Q,\, K W_i^K,\, V W_i^V)
$$

- $h$：头的个数（如 8、16）。
- $W\_i^Q,W\_i^K,W\_i^V$：第 $i$ 个头**独立的**投影矩阵——每个头看的是 Q/K/V 的不同子空间，因此能学到**不同类型的相关性**。
- $W\_O$：把拼接后的结果投回原维度。
- 直觉:**每个头是一个独立的「关注视角」**。一个头可能专门学「相邻 patch」,另一个学「对称结构」,还有的学「同一物体的不同部分」——多头让模型同时抓多种关系,再综合。

![缩放点积注意力与多头注意力（来源：arXiv 1706.03762, Vaswani et al. 2017）](../assets/learning/3d-reconstruction-prereq/tf-attention.png)

*图：左为单个缩放点积注意力（ $QK^{\top}$ → 缩放 → softmax → 乘 $V$ ）；右为多头注意力（ $h$ 组独立投影并行做注意力，再拼接过 $W\_O$ ）。（来源：arXiv 1706.03762）*

**在论文里怎么用**：

- VGGT 的「**global attention**（跨所有视图的所有 token）与 **frame attention**（只在单帧内）交替」，就是把上面这个 attention 分别作用在「全部 token」和「单图 token」上。看懂 attention 才看得懂这个设计为何能聚合多视图信息。
- DUSt3R 两分支之间的 **cross-attention**：一个分支的 query 去看另一个分支的 key/value——这就是「无需显式匹配也能对齐两张图」的机制根源（信息在 attention 里隐式对齐）。
- 「任意两 token 一步交互」+「 $O(n^2)$ 复杂度」解释了为什么长序列 / 多视图前馈重建**贵**，以及为什么会出现各种「线性 attention / 流式」的效率变体（对应 efficient-training-inference 方向）。

## 2. Vision Transformer / ViT <a id="vit"></a>

> An Image is Worth 16×16 Words, Dosovitskiy et al., 2020（arXiv 2010.11929）

**直觉**：Transformer 本来吃词序列，ViT 让它吃图像——把图像切成固定大小的小块（patch，如 16×16），每块拉平后做线性投影当成一个「视觉词」，再加上位置编码告诉模型每块在图像哪里，然后照常喂进 Transformer。**几乎所有前馈重建的 backbone 都是 ViT。**

![ViT 结构（来源：arXiv 2010.11929, Dosovitskiy et al. 2020）](../assets/learning/3d-reconstruction-prereq/vit-overview.png)

*图：ViT。图像切 patch → 线性投影 + 位置编码 → 标准 Transformer 编码器。（来源：arXiv 2010.11929）*

**关键步骤（patch embedding）**：一张 $H\times W\times C$ 的图，用 $P\times P$ 的 patch 切成 $N=\frac{HW}{P^2}$ 块，每块展平投影成 $D$ 维 token：

$$
z_0 = [\,x_{\text{cls}};\; x^1_p E;\; x^2_p E;\; \dots;\; x^N_p E\,] + E_{\text{pos}}
$$

逐符号：

- $x^i_p$：第 $i$ 个 patch 展平成的向量（长度 $P^2 C$ ）。
- $E$：patch 投影矩阵（把每块投到 $D$ 维）。
- $x_{\text{cls}}$：可学习的分类 token（分类任务用；稠密几何任务里更关心每个 patch token 的输出）。
- $E_{\text{pos}}$：**位置编码**。至关重要——它告诉模型「这个 patch 在图像的哪个位置」，几何任务里位置信息直接关系到像素坐标 $(u,v)$。
- $z_0$：喂进 Transformer 的初始 token 序列。

**在论文里怎么用**：

- 前馈重建输出的 **point map 是逐 patch/逐像素**的——每个 patch token 经解码头回归出对应区域的 3D 坐标。理解「patch token ↔ 图像空间位置」的对应，才懂输出怎么和像素对齐。
- 「patch 是几何的最小单元」解释了这些模型的**分辨率-精度权衡**：patch 越小越精细但越慢。
- ViT 是 DINO 的**训练对象**——DINO 就是「用自监督方法训练一个 ViT」，所以必须先懂 ViT。

## 3. 训练范式：监督 / 自监督 / 对比学习 <a id="training-paradigms"></a>

**直觉**：为什么 DINO 不用标签也能学出有用特征？因为它用**自监督**——不靠人工标注，而是让模型从数据本身构造的任务里学。DINO 用的是**自蒸馏**：同一张图的两个不同增强视角，要求学生网络的输出去匹配教师网络的输出，逼模型学到「与视角/裁剪无关的语义与几何结构」。

- **监督学习**：有标签 $(x,y)$，最小化预测与标签的差距。三维重建里的合成数据（有 GT 深度/位姿）就是监督信号。
- **自监督**：无标签，用数据自身构造 pretext 任务（如 DINO 的多视角一致性、MAE 的掩码重建）。
- **对比学习**：让「正样本对」（同图不同增强）在特征空间靠近，「负样本对」推远。DINO 是它的一个「无显式负样本」变体。

**关键机制（DINO 自蒸馏损失，简化）**：

$$
\mathcal{L} = -\sum_{x} P_t(x)\,\log P_s(x)
$$

- $P_t,P_s$：教师、学生对同一图不同视角输出的概率分布（over 一组 prototype）。
- 教师参数是学生的 **EMA（指数滑动平均）**，不接收梯度——避免「师生输出同时坍缩成常数」。
- 配合 **centering + sharpening** 稳定训练，防坍缩。

**在论文里怎么用**：

- 这解释了 DINOv2 特征为何**空间稠密、几何一致**——正是前馈重建想要的性质（比 CLIP 的图文对齐特征更贴几何）。
- 「frozen DINO features」在 DUSt3R/VGGT 里几乎是标配：backbone 冻住，只训解码头。懂了自监督预训练，才懂为什么可以冻。
- 仓库已有三篇深度分析可直接接着读：[DINO](../papers/vision-foundation-models/2021-dino.md) → [DINOv2](../papers/vision-foundation-models/2023-dinov2.md) → [DINOv3](../papers/vision-foundation-models/2025-dinov3.md)；这条线的展开见 [自监督学习学习路线](./self-supervised-learning.md)。
