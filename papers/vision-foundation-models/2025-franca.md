---
type: paper-analysis
title: "Franca: Nested Matryoshka Clustering for Scalable Visual Representation Learning"
year: 2025
venue: "arXiv"
arxiv: "2507.14137"
paper_url: "https://arxiv.org/abs/2507.14137"
code: "https://github.com/valeoai/Franca"
github: "https://github.com/valeoai/Franca"
open_source: true
license: "代码 Apache-2.0；权重 Research-Only RAIL-AMS（明确禁止商用）；数据 ImageNet 非商用条款"
training_open_source: "true"
oss_last_checked: 2026-08-03  # 仓库三份许可证：LICENSE=Apache-2.0 只覆盖代码，LICENSE_MODEL=RAIL-AMS 开篇即「Commercial use is therefore prohibited」，LICENSE_DATASET=ImageNet 非商用。Release v1.0.0 实测仅 9 个资产，README 表格链 13 个；franca_vitg14_In21K_chunked.tar.gz.part_aa 仅 45 字节空占位且无 part_ab/ac，论文关键对照组 DINOv2† 重训权重完全缺失
direction: [vision-foundation-models]
method_family: [self-supervised-learning, clustering-based-ssl]
tasks: [image-classification, dense-prediction, linear-probing, semantic-segmentation, ood-detection]
datasets: [ImageNet-21K, ReLAION-2B, ImageNet-1K, ImageNet-v2, ADE20K, Pascal-VOC, COCO, NYUv2, SSB-Hard, NINCO, iNaturalist]
metrics: [k-NN, top-1, linear-probing, mIoU, AUROC]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Valeo, University of Amsterdam]
key_idea: "首个数据/代码/权重全开源且对标 DINOv2 的视觉基础模型：用嵌套 Matryoshka 表示构造参数高效的多头聚类投影器逐级细化簇语义，并显式解耦稠密特征中的位置偏置。"
supersedes: []
builds_on: []
prerequisites: []
updated: 2026-08-03
---

# Franca: Nested Matryoshka Clustering for Scalable Visual Representation Learning

<!--SECTION:prereq-->

## 前置知识

> 本篇是 DINOv2 的直接改进，读之前最好已经理解 DINOv2 的 teacher-student 自蒸馏、iBOT patch 目标与 Sinkhorn-Knopp 聚类分配。

- [DINOv2](./2023-dinov2.md) — Franca 的代码库、损失组合（DINO + iBOT + KoLeo）、multi-crop 与 SK centering 全部沿用 DINOv2，本文的两个创新都是「在 DINOv2 上换掉某一块」。
- [DINOv3](./2025-dinov3.md) — 论文把 DINOv3 视为并发工作，并声称 DINOv3 仍有位置偏置问题；读 §5/§6 时需要这个背景。
- Matryoshka Representation Learning（MRL，Kusupati et al. 2022，本仓库暂无独立笔记）— 「一个高维嵌入的前 $m$ 维本身就是一个可用的低维嵌入」这个嵌套思想，是 Franca 多头聚类投影器的基础。
- Sinkhorn-Knopp / 最优传输式伪标签 — teacher 输出如何被归一化成 batch 内均衡的簇分配；论文对「簇语义歧义」的批判正是针对这一步。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**：Franca 是「把 DINOv2 的配方在完全公开的数据上重跑一遍，并在聚类头和位置偏置两处做实质改动」的自监督视觉基础模型；卖点是**开放性 + 无需蒸馏**，而不是新的规模纪录。
- **两个技术创新**：(a) **嵌套 Matryoshka 多头聚类投影器**——把 ViT 输出沿特征维切成 5 个嵌套切片 $[d, d/2, \dots, d/16]$ ，每个切片挂一个独立的投影头和聚类目标，簇粒度随切片变细，从而把「簇语义本身是歧义的」这件事显式建模，而不是靠单个 131k 超大码本硬扛；(b) **RASA（Removal of Absolute Spatial Attributes）**——预训练后用一个线性位置预测头找出「能线性预测 patch 坐标」的二维子空间，再把特征在该子空间上的投影减掉，迭代 8–9 次，最终可折叠成一个矩阵吸收进 ViT 最后一层，推理零开销。
- **诊断证据最有说服力**：Figure 6 的「每簇 patch 位置熵」实验——把 COCO patch 用 k-means 分到 65k 簇，统计每簇内 patch 二维坐标的熵。DINOv2 有大量低熵簇（簇里的 patch 都来自固定位置），说明簇分配部分是被**位置**而非语义驱动的；RASA 后训练把熵抬上去。这是「位置偏置真实存在」的直接测量，而非猜测。
- **实验的真正看点是控制变量而非绝对榜位**：论文自己用同一套超参在 IN-21K 上重训了不加蒸馏的 DINOv2-B/L 作为 † 基线。Franca-B 对 † 基线在 VOC 线性分割上 89.4 vs 86.9、ADE20K 46.2 vs 41.3；而官方（蒸馏自 ViT-G、LVD-142M 预训练的）§ 版 DINOv2-B 是 90.2/49.7。**即 Franca 在同数据同设置下明确赢，但对官方 DINOv2 的「超过」主要出现在稠密/无监督任务上，分类上仍是「追平不超过」。**
- **稠密强、全局平**：稠密与无监督任务（in-context 分割、DAVIS VOS、TokenCut object discovery、overclustering、Feat2GS 几何探针）Franca 多处领先；ImageNet linear/k-NN 上 Franca-G 与 DINOv2-G 基本持平（83.0 vs 83.1 k-NN、86.0 vs 86.0 IN-val）。这个「稠密赢、全局平」的分布和它的两个创新（都主要作用于 patch 级）是自洽的。
- **算力上是明显便宜的一档**：Franca-G 约 20K H100 GPU-hours（论文 Table 5），与 DINOv2-G 的 22K 同量级，但比 MetaCLIP-G 的 368K 少一个多量级；且 ViT-B/L 不做 ViT-G 蒸馏，训练链条更短。
- **「全开源」名实核查结论：代码/权重侧成立，数据侧只成立到「配方可复现」而非「同一份数据可拿到」**。仓库确实给了完整训练代码、configs、启动脚本、RASA 训练代码与 `dataset_prep.md` 里的 LAION-600M 下载命令；但那 128 个 parquet shard 指向的 `laion/laion-coco` 已重定向到 `laion/relaion-coco`（HF 上 gated: auto），且 LAION 类数据集是 URL 列表——图片要自己从原始 URL 重爬，链接腐烂后拿不到同一份 599,187,600 张图。**详见 §7。**
- **许可证有陷阱**：仓库 `LICENSE` 是 Apache-2.0（代码），但 `LICENSE_MODEL` 是 **Research-Only RAIL-AMS，明确禁止商用**，`LICENSE_DATASET` 引用 ImageNet 的非商用条款。把 Franca 当「Apache-2.0 可商用 backbone」是误读。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

- **问题定义**：论文同时打两个靶子。
  1. **科学可复现性靶子**：当前最强的视觉基础模型（DINOv2、SEER、billion-scale MAE、SigLIP 2）都依赖私有数据、且常常不放训练代码，导致「性能到底来自方法还是来自数据」无法被拆开验证。论文 Table 1 用一张开放性矩阵把这件事量化：模型权重公开 ✓ 的有 9 家，但训练代码公开只剩 4 家，**中间 checkpoint 公开 + 训练数据可下载 + 去重代码公开 + NSFW/CSAM 过滤这四项同时 ✓ 的只有 OpenCLIP 和 Franca**。
  2. **方法靶子**：DINOv2 这类聚类式 SSL 把特征通过 Sinkhorn-Knopp 分配到一个很大的码本（131k prototypes），但**聚类语义本身是歧义的**——论文举的例子是车辆可以按厂商、颜色、年款分组，哪一种才是「正确」的簇？现有做法是把码本开得极大，靠容量硬吞这种歧义，而不是把「粒度」显式建模。第二个方法问题是稠密特征里混入了**位置偏置**：patch 表示部分由它在图上的位置决定，而不是它画了什么。
- **输入 / 输出**：输入无标签 RGB 图像；输出一个 frozen ViT，`[CLS]` 给全局特征、patch tokens 给稠密特征，且 patch tokens 额外经过一个已折叠进最后一层权重的 RASA 线性变换。Matryoshka 设计还额外给出一个附赠品：**取前 $m_j$ 维就是一个可用的低维嵌入**，k-NN 检索可以在 $d/16$ 甚至 $d/64$ 维上跑而不崩。
- **目标场景**：既要能当通用 frozen backbone（分类、鲁棒性、OOD 检测），又要在稠密与无监督任务（in-context 分割、线性分割、视频物体分割、无监督物体发现、overclustering、3D 感知探针）上强；同时要让算力有限的团队能真的从头训一遍。
- **与现有方法的差异**：
  - **vs DINOv2**：同一套代码库与损失骨架，但换掉了聚类头（单头 → 嵌套 Matryoshka 5 头）、换掉了 masking 策略（random/block → CyclicMask）、加了 RASA 后训练；并且**ViT-B/L 不从 ViT-G 蒸馏**，全部从头训 625K 迭代。
  - **vs Web-SSL**：Web-SSL 也主张公开数据（MetaCLIP-2B）+ 纯视觉 SSL，但论文指出它在视觉感知任务上仍不如 DINOv2；Franca 用**更小的**公开数据（600M）在多个任务上反超 Web-SSL，包括用 ViT-G 追平 Web-SSL-7B 的 linear 精度（85.9 vs 86.0，参数量 7×差）。
  - **vs OpenCLIP / SigLIP 2**：那一侧靠图文弱监督，强 zero-shot 与风格鲁棒性（SigLIP 2 在 IN-R 上 95.7 远超 Franca 的 75.8）；但空间定位差（SigLIP 2 ViT-B 在 VOC 线性分割只有 57.8 mIoU，落后 Franca 30 多个点）。定位互补，不是同一赛道。

论文的隐含论点其实是一个**归因论点**：官方 DINOv2 小模型之所以强，很大一部分来自「从 ViT-G 蒸馏 + LVD-142M 私有数据」，而不是配方本身；把这两个外挂拆掉重训（† 基线），DINOv2 会掉不少，而 Franca 在同等条件下更强。

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法**：不改 backbone，只改「监督信号怎么组织」和「特征空间事后怎么清洗」。前者是把单一粒度的聚类目标拆成一组嵌套粒度的聚类目标（Matryoshka 多头 + CyclicMask），后者是把线性可预测的位置成分从 patch 特征里投影掉（RASA）。
- **一句话 pipeline**：`公开数据（IN-21K 或 LAION-600M）→ multi-crop + CyclicMask → 共享 ViT（student/teacher，EMA）→ 输出沿特征维切 5 个嵌套切片，每片一个投影头 + SK 聚类 + 交叉熵 → 625K 迭代从头训 → 364²/518² 高分辨率 finetune → 在 VOC 上跑 8 轮 RASA 后训练，把位置子空间投影矩阵折进最后一层`。

<!--SECTION:arch-->

### 2.1 架构解析

**整体结构（模块分解）**

Franca 的 backbone 本身**没有任何新东西**——这是论文刻意的设计选择，改动全部落在 backbone 之外，这样才能把「改进来自新机制」和「改进来自更大模型」分开。

| 模块 | 配置 / 职责 | 与 DINOv2 的差异 |
|---|---|---|
| Patch embedding | patch size 14 | 相同 |
| ViT backbone | ViT-B（86M，dim 768，12 heads）/ ViT-L（0.3B，dim 1024，16 heads）/ ViT-G（1.1B，dim 1536，24 heads），FFN 用 SwiGLU | 与 DINOv2 同规格；**不用 register tokens** |
| 位置编码 | 可学习绝对位置嵌入（沿用 DINOv2） | 相同——注意这也正是位置偏置的来源之一 |
| Masking | **CyclicMask**：先取一个 block 作为可见区、反转成 mask，再沿两个空间轴做 `torch.roll` 环形移位 | DINOv2 用 random / block masking |
| 投影头 | **5 个独立投影头** $h\_\nu^{(j)}$ ，分别吃嵌套切片 $[d, d/2, d/4, d/8, d/16]$ ，prototype 数随切片维度按比例缩小 | DINOv2 是 1 个 DINO head（`[CLS]`）+ 1 个 iBOT head（patch），单一粒度、131k prototypes |
| teacher | 与 student 同架构，参数由 student 的 EMA 更新，输出经 Sinkhorn-Knopp 归一化成均衡目标分布 | 相同 |
| 后处理 | **RASA**：预训练结束后学一串位置子空间投影矩阵，乘积 $L=\prod\_t L^{(t)}$ 直接吸收进最后一层 ViT 权重 | DINOv2 无对应模块 |

**多头聚类投影器如何「在不增加模型规模的前提下逐级细化簇粒度」**

这是本篇最需要说清的机制，分三步看：

1. **切片不动 backbone**。设 ViT 输出 $Z\_s = f\_\theta(x) \in \mathbb{R}^{(n+1)\times d}$ （ $n$ 个 patch + 1 个 `[CLS]`）。定义嵌套维度集合 $\mathcal{M}=\{m\_1,\dots,m\_k\}$ ，满足 $m\_1 < \cdots < m\_k = d$ ，直接沿特征维取前缀： $Z\_s^{(j)} = Z\_s[:,\,1{:}m\_j]$ 。论文用 $k=5$ ，维度为 $[d,\ d/2,\ d/4,\ d/8,\ d/16]$ 。**切片是零参数、零计算的操作**，backbone 完全不变。
2. **每个切片挂自己的头和自己的码本**。第 $j$ 个切片过独立投影头 $h\_\nu^{(j)}$ ，prototype 数随 $m\_j$ 减小而按比例减少。因为**每个头有自己的一套 prototypes 和自己的分配结果**，同一张图在 5 个头上会得到 5 组彼此不同的伪标签。窄切片容量小、只能表达粗糙的分组；宽切片容量大、可以分得更细。粒度层级不是人为规定的，而是**由切片宽度这个容量约束自然逼出来的**。
3. **总损失是各层级等权求和**： $\mathcal{L}\_{\text{total}} = \sum\_{j=1}^{k}\mathcal{L}^{(j)}$ 。这一步是「不增加模型规模」的关键：所有 5 个目标共享同一个 backbone 的同一次前向，反传时窄切片的梯度会叠加到宽切片对应的前 $m\_j$ 维上——**低维部分被反复施压要求单独可聚类**，这才是嵌套结构真正写进特征里的方式。

论文明确点出它与原始 MRL 的差别：标准 Matryoshka 对所有 sub-embedding **复用同一个头**，Franca 给每个子空间**配专属的头和聚类目标**，这样各切片才能产出不同的 prototype 与不同的分配，从而「鼓励跨表示粒度的专门化」。论文还声称这样比 DINOv2 那种「单个 131k 超大码本」**参数更少**（Table 5：Franca-B 可训练参数 236M vs DINOv2-B 184M——注意这里 Franca 反而更多，我的理解是「参数更少」指的是相对于「若要用多个独立全维码本实现同等粒度多样性」的做法，而不是相对 DINOv2 单头；论文正文未给这个对比的具体数字，此处存疑）。

**数据流**

一张图 → multi-crop（global + local crops，沿用 DINO） → CyclicMask 遮住一部分 patch → student 与 teacher 各自过 ViT → 输出切成 5 个嵌套切片 → `[CLS]` 侧走 DINO-style 头（3 层 MLP + softmax over prototypes）、patch 侧走 iBOT-style 头 → teacher 侧输出经 Sinkhorn-Knopp 得到均衡目标 → student 用交叉熵对齐，5 层损失等权相加 → 反传只更新 student，teacher 走 EMA。

**关键设计选择及理由**

- **不用 register tokens**：这是一个值得注意的选择。DINOv2 后期与 DINOv3 都靠 register 吸收高范数 artifact 来净化 dense feature map；Franca 明确「without registers」，转而用 RASA 从另一个角度（去掉位置成分）清理特征空间。Figure 8 的 PCA 可视化里 DINOv2 出现的「少数高方差散点 outlier」正是 artifact 的表现，Franca 没有——**论文没有直接把这归因于 RASA vs register 的对比实验，这个因果链是我的推断**。
- **ViT-B/L 不做蒸馏**：全部从头训 625K 迭代。这既是「可访问性」主张的一部分（不需要先训一个 ViT-G），也是它能拿 † 基线做干净归因的前提。
- **RASA 做成后训练而非训练目标**：因为它是纯线性操作，可以整体折成一个矩阵吸收进最后一层，**架构零改动、推理零开销**，并且原则上可以套用到任何已有的预训练 ViT 上（论文在 related work 里明确强调这点，仓库里也有 `rasa/experiments/configs/rasa_dito.yml`，说明他们试过套到别的模型上）。

<!--SECTION:principle-->

### 2.2 核心原理

两个机制解决的是**两个完全独立的问题**，可以分开理解，也可以分开取用（RASA 甚至可以套到别人的模型上）。

#### (a) 嵌套 Matryoshka 多头：把「簇语义的歧义」从缺陷变成结构

**问题是什么。** 现代聚类式 SSL（DINOv2、SwAV、SeLa 一系）的监督信号是「teacher 把这张图/这个 patch 分到码本里的哪个 prototype」。但「分到哪一类」这件事**没有唯一正确答案**——论文的例子：一堆车可以按厂商分、按颜色分、按年款分，这三种分法都合理。单一码本迫使模型在训练中隐式地选一种粒度，而这个选择既没被显式建模，也没被显式暴露给下游任务。现有的应对方式是把码本开到 131k 这么大，指望容量足够时不同粒度的概念能各占一批 prototype——但这是**用容量掩盖歧义，不是处理歧义**：所有 prototype 仍然处在同一个平坦的分配空间里，谁比谁粗、谁比谁细，模型无从表达。

**嵌套多头怎么缓解。** Franca 把「粒度」变成一个显式的、有序的轴：切片越窄，容量越小，能表达的分组必然越粗。5 个切片 = 5 套 prototypes = 5 组同时成立的伪标签，粗到细排成一列。同一张图在 $d/16$ 头上可能只被分到「车辆」这一档，在 $d$ 头上被分到「某个厂商某个年款的车」这一档。这样做的三个后果：

1. **歧义被表达而非被压抑**：不再需要模型在训练中裁决「厂商还是颜色」，因为不同粒度各有自己的头去承担。论文把这称作 hierarchical learning——「coarse heads capture global semantics, while fine heads focus on local structure」。
2. **低维子空间被强制自足**。这是最实用的副产品：因为窄切片自己要能完成聚类，前 $m\_j$ 维不能只是高维表示的任意一角，它本身必须是一个语义完整的表示。Figure 4 直接测了这件事：ViT-L 在 ImageNet-v2 上做 k-NN，把嵌入截断到不同维度，**Franca 在所有切片宽度上都高于 DINOv2，且在 $\text{dim}/64$ 这种远超训练时最窄切片（ $\text{dim}/16$ ）的强压缩下仍然没崩**。DINOv2 从未针对截断训练，信息均匀铺满整个特征空间，一截就掉——论文自己主动声明了这一点作为公平性说明。
3. **省下游内存**：k-NN 检索、memory bank 这类任务可以只存 $d/16$ 维，同等内存下能存更多样本，因此论文说「higher performances at equal memory」。

![图：跨 Matryoshka 切片的 PCA 可视化——不同特征切片 $m\_j$ 的前三个 PCA 分量。Franca 只训练到 $\text{dim}/16$ ，却在更小的特征维度上依然保持连贯的部件结构，而 DINOv2 的语义对齐随维度下降迅速丢失（来源：arXiv 2507.14137, Franca: Nested Matryoshka Clustering for Scalable Visual Representation Learning, Figure 3）](../../assets/vision-foundation-models/2025-franca/matryoshka-pca.png)

**CyclicMask 的位置。** 它是一个配角但方向一致：随机/块状 masking 会产生碎片化或空间偏斜的可见区域，模型容易学到「哪些位置通常可见」这种与语义无关的规律。CyclicMask 先取一个连续 block 当可见区（保住上下文连贯性），再对整个 mask 做环形移位（`torch.roll`），使可见区在空间上均匀游走，**防止模型偏向特定空间位置**。注意它和 RASA 攻击的是同一个敌人（位置捷径）的不同环节：CyclicMask 在输入端不让位置线索稳定可用，RASA 在输出端把已经学进去的位置成分减掉。

#### (b) 位置解耦：为什么减掉位置子空间能改善语义编码

**位置偏置从哪来。** ViT 有固定的 patch 网格和（Franca 沿用的）可学习绝对位置嵌入。位置信息会一路混进最后一层的 patch 表示里，与语义内容纠缠。这本身不是 bug——分割等任务需要知道空间关系——但当**聚类分配被位置驱动**时就是问题：同一个物体出现在图像不同位置会落到不同簇，不同物体出现在同一位置会落到同一簇，稠密特征的语义一致性就被破坏。related work 里给的直觉例子是「草地上的牛 / 沙漠里的骆驼」——模型学到的是背景与位置的关联，遇到沙滩上的牛就会错。

**熵实验证明了什么（Figure 6，本篇最关键的诊断）。** 这是全篇最硬的一个证据，因为它把一个抽象指控变成了可测量的量：

- **做法**：取一个 frozen 模型，在 COCO 图像上抽 patch 特征，用 $k$ -means 分成 $65k$ 个簇；对**每一个簇**，收集所有被分到它的 patch，计算这些 patch 的**二维坐标的熵**。
- **读法**：如果一个簇是语义驱动的（比如「车轮」），它的成员 patch 应该散布在各张图的各个位置，坐标熵高。如果一个簇是位置驱动的（比如「图像左上角」），成员 patch 坐标集中，熵低。
- **结果**：DINOv2 存在**大量低熵簇**，且这些簇在固定位置反复激发（Figure 6-A 左上），平均空间熵偏低（Figure 6-B）。RASA 后训练把熵分布整体抬高。
- **它证明了什么、没证明什么**：它**直接证明**了「DINOv2 的 patch 簇分配有相当比例是被位置而非语义决定的」——这不是推测，是对簇成员坐标分布的直接测量。它**不直接证明**「熵越高下游越好」；这个链条要靠 in-context 分割、TokenCut、overclustering 上的增益来间接闭合。论文也把这个诊断用在了 DINOv3 上，声称位置偏置在 DINOv3 里依然存在，作为「RASA 仍然相关」的论据。

**RASA 为什么 work。** 核心洞察是：**位置信息在最后一层特征里是「线性可读」的**。既然一个 $2\times D$ 的线性头 $W$ 就能从 $Z\_i$ 预测出 patch 的归一化坐标，那么位置信息主要就住在 $W$ 的两行所张成的那个**二维子空间**里。于是做法非常直接：把 $W$ 的两行用 Gram-Schmidt 正交化成 $u\_r, u\_c$ ，然后把每个特征在这个二维平面上的投影 $p\_i$ 减掉，得到与位置平面正交的残差。迭代 8–9 次直到 $\mathcal{L}\_{\text{pos}}$ 饱和——因为减掉一个平面后，残差里可能还残留新的线性可预测方向。

这个设计的三个精妙之处：

- **只切掉线性可预测的部分**。 $D$ 维空间里减掉一个二维子空间，语义容量几乎无损（ $D$ 是 768–1536），但线性 probe 能利用的位置捷径被切断。换句话说它是**外科手术式**的，不是把位置信息「压制」而是把它「摘除」。
- **全线性 ⇒ 可折叠、零开销**。整个 $T$ 步变换是一串矩阵的乘积 $L=\prod\_t L^{(t)}$ ，可以直接乘进 ViT 最后一层权重，架构不变、推理不加一次乘法。
- **后训练 ⇒ 极便宜且可迁移**。只在 Pascal VOC 的 17,125 张图上、8 次迭代、每次训 5 epoch 就够了。这也意味着它原则上能加到任何现成的预训练 ViT 上（包括 DINOv3）。

**效果的定性证据。** Figure 8 把 patch 特征的前三个 PCA 分量当 RGB 画出来：DINOv2 只有少数高方差散点被点亮（artifact 主导），物体覆盖破碎；Franca 给出连贯的色块，轮廓清晰，而且**语义相同的部件跨实例得到相同颜色**（末行不同的骑车人和自行车配色一致）。关键是这些可视化用的是 SA-1B 的子集，两个模型都没在上面训过，所以这些分割模式完全是自监督特征的涌现属性。

![图：稠密特征的语义一致性——patch 特征的前三个 PCA 分量作为 RGB 可视化。Franca 的特征在姿态、风格甚至物体身份变化下仍把相同语义部件映射到相同颜色（来源：arXiv 2507.14137, Franca: Nested Matryoshka Clustering for Scalable Visual Representation Learning, Figure 8）](../../assets/vision-foundation-models/2025-franca/dense-consistency.png)

**与前作在原理上的本质区别**

- **vs DINOv2**：v2 的思路是「码本足够大 + 数据足够干净」；Franca 的思路是「把粒度做成显式的结构，并事后清洗特征空间」。前者是容量路线，后者是结构路线。
- **vs DINOv3**：v3 的 Gram anchoring 也是在保护稠密特征，但它保护的是**patch 之间的相似结构不随长训退化**（时间维度的稳定性问题）；RASA 处理的是**特征里混入了不该有的位置成分**（表示内容的纯净度问题）。两者不冲突，论文自己也说把 RASA 整合进 DINOv3 是有前景的方向。
- **vs Wang et al. 的内容/风格正交分解、IRM 等**：那些方法在训练时就设计不变性或环境稳定性；RASA 是纯后处理，代价小、可插拔，但也因此只能移除**线性可读**的位置成分，非线性纠缠部分动不了（见 §5）。

<!--SECTION:formula-->

### 2.3 关键公式解析

**公式 (1) 嵌套切片的定义（论文原文）**

$$ \mathcal{M}=\{m_1,\dots,m_k\},\quad m_1 < \cdots < m_k = d, \qquad Z_s^{(j)} = Z_s[:,\,1{:}m_j],\ \ \forall m_j \in \mathcal{M} $$

- 符号： $Z\_s = f\_\theta(x) \in \mathbb{R}^{(n+1)\times d}$ 是 student ViT 的完整输出（ $n$ 个 patch embedding + 1 个 `[CLS]`）； $d$ 是 backbone 的嵌入维度（768 / 1024 / 1536）； $\mathcal{M}$ 是嵌套维度集合，论文取 $k=5$ ， $\mathcal{M}=\{d/16,\ d/8,\ d/4,\ d/2,\ d\}$ ； $Z\_s^{(j)}$ 是取前 $m\_j$ 个通道得到的子嵌入。
- 作用：定义「嵌套」的全部含义——**切片是特征维度上的前缀截断，不是新的投影**。所以 $Z\_s^{(1)} \subset Z\_s^{(2)} \subset \cdots \subset Z\_s^{(k)}$ 在通道意义上层层包含，这也是「俄罗斯套娃」的来源。这个操作零参数、零 FLOPs，是「不增加模型规模」的字面依据。

**公式 (2) 多头聚类总损失（论文原文）**

$$ \mathcal{L}_{\text{total}} = \sum_{j=1}^{k} \mathcal{L}^{(j)} $$

- 符号： $\mathcal{L}^{(j)}$ 是第 $j$ 个切片经其专属投影头 $h\_\nu^{(j)}$ 后与 teacher 目标分布之间的交叉熵；各项**等权**（论文明确 "equal weights"）。
- 作用：把 5 个粒度的聚类目标同时施加到同一个 backbone 上。关键在梯度：由于切片是前缀，第 $j$ 项的梯度只回流到前 $m\_j$ 个通道，因此**越窄的通道被越多项损失反复约束**（前 $d/16$ 维承受全部 5 项，最后 $d/2$ 维只承受 1 项）。这个不均衡的梯度压力正是低维子空间被逼成语义自足表示的机制。
- 展开形式（**非原文公式，为本文归纳**）：把 preliminaries 里的交叉熵写开，单项为

$$ \mathcal{L}^{(j)} = -\sum_{c} \operatorname{SK}\!\left(\bar{h}_{\bar\theta}^{(j)}(Z_t^{(j)})\right)_{c} \log \operatorname{softmax}\!\left(h_{\nu}^{(j)}(Z_s^{(j)})\right)_{c} $$

其中 $c$ 遍历第 $j$ 个头的 prototype（数量随 $m\_j$ 按比例缩小）， $\operatorname{SK}(\cdot)$ 是 Sinkhorn-Knopp 归一化，把 teacher 输出变成 batch 内跨 prototype 均衡的目标分布， $Z\_t^{(j)}$ 是 teacher 对应切片的输出。`[CLS]` 侧的头是 DINO-style（3 层 MLP + softmax over prototypes），patch 侧是 iBOT-style，两者结构不同但都按这个式子算损失。论文正文只给了 $\mathcal{L}\_{\text{total}}=\sum\_j \mathcal{L}^{(j)}$ 与文字描述，没有把单项展开，也**没有写出 KoLeo 项的权重**（代码仓库里存在 `franca/loss/koleo_loss.py`、`mrl_dino_loss.py`、`mrl_ibot_patch_loss.py` 三个文件，说明实际实现里 KoLeo 仍在，但论文正文未列其系数）。

**公式 (3) RASA 的位置预测头（论文原文）**

$$ \mathcal{L}_{\text{pos}} = \frac{1}{n}\sum_{i=1}^{n} \bigl\lVert \sigma(W Z_i) - y_i \bigr\rVert_2^2 $$

- 符号： $Z\_i \in \mathbb{R}^{D}$ 是第 $i$ 个 patch 的（teacher）特征， $D$ 是最后一层维度； $W \in \mathbb{R}^{2\times D}$ 是双线性位置预测头（一行预测 x 坐标、一行预测 y 坐标）； $\sigma(\cdot)$ 是 sigmoid，把输出压到 $[0,1]$ ； $y\_i \in [0,1]^2$ 是 patch $i$ 的归一化二维坐标； $n$ 是一张图的 patch 数。
- 作用：这是**探针也是手术刀**。 $\mathcal{L}\_{\text{pos}}$ 能降到很低本身就是「位置信息线性可读」的证据；而训练出的 $W$ 的两行则直接给出位置信息所在的方向。注意它只用一个**线性**头——这是有意的限制，因为后面要靠线性代数把这个子空间整体摘掉；用非线性头就没法折叠成矩阵了。

**公式 (4) 位置子空间投影与减除（论文原文 Eq.1–3）**

$$ p_i = \langle Z_i, u_r\rangle u_r + \langle Z_i, u_c\rangle u_c $$

$$ Z_i^{(t+1)} = Z_i^{(t)} - p_i^{(t)} $$

$$ Z_i^{(t+1)} = Z_i^{(t)} L^{(t)} = Z_i^{(t)}\left(I - u_r u_r^{\top} - u_c u_c^{\top}\right),\qquad L = \prod_{t=1}^{T} L^{(t)} $$

- 符号： $u\_r, u\_c$ 是 $W$ 的两行经 Gram-Schmidt 正交化得到的单位正交基，张成「位置平面」； $\langle\cdot,\cdot\rangle$ 是内积； $p\_i$ 是 $Z\_i$ 在该平面上的正交投影； $I$ 是 $D\times D$ 单位矩阵； $t$ 是 RASA 的迭代轮次（论文正文说通常 9 轮内 $\mathcal{L}\_{\text{pos}}$ 饱和，实验设置用 8 轮）； $L$ 是全部轮次变换的乘积。
- 作用：第一式算出「特征里可归因于位置的那一份」，第二式把它减掉，得到与位置平面正交的残差；第三式说明整件事等价于右乘一个投影矩阵 $I - u\_r u\_r^\top - u\_c u\_c^\top$ （标准的正交补投影算子），因此 $T$ 轮可以合并成单个 $L$ 并吸收进 ViT 最后一层权重 → **零架构改动、零推理开销**。
- **原文一处笔误需注意**：arXiv HTML 版 Eq.(3) 写作 $I - u\_r u\_r^{\top} + u\_c u\_c^{\top}$ （第二项是加号），且把 $L^{(t)}$ 写成 $(I - p\_i^{(t)})$ 。前者与 Eq.(1)(2) 的语义矛盾（要减掉两个方向的投影，两项都该是负号），后者维度也不对（ $p\_i$ 是向量不是矩阵）。上面我按 Eq.(1)(2) 的定义修正为减号形式；**这是我的修正，不是原文写法**。

<!--SECTION:training-->

### 2.4 训练与推理细节

**训练目标 / 损失组成**

- 主损失是 5 层嵌套聚类交叉熵的等权和 $\mathcal{L}\_{\text{total}}=\sum\_{j=1}^{5}\mathcal{L}^{(j)}$ ，`[CLS]` 侧走 DINO-style 头、patch 侧走 iBOT-style 头，teacher 目标经 Sinkhorn-Knopp 均衡。
- teacher 由 student 的 EMA 更新，不反传。
- 论文正文未列 KoLeo 权重，但仓库有 `franca/loss/koleo_loss.py`，可推断 DINOv2 的 KoLeo 正则被保留（**这是我从代码结构推断，论文正文未确认系数**）。
- RASA 的目标是独立的 $\mathcal{L}\_{\text{pos}}$ （MSE，见 2.3 公式 3），不与预训练损失联合优化。

**训练数据（Table 6）**

| 阶段 | 架构 | 数据 | 图像数 |
|---|---|---|---|
| 预训练 | ViT-B（消融用） | ImageNet-21K | 13,153,000 |
| 预训练 | ViT-L / ViT-G | LAION-600M（LAION-COCO，ReLAION-2B 的子集） | 599,187,600 |
| 高分辨率 finetune | ViT-B / ViT-L | IN-1K + ADE20K + COCO + VOC + KITTI 训练集混合 | 1,444,270 |
| RASA 后训练 | ViT-B/L/G | Pascal VOC | 17,125 |

两点值得记住：**(1)** ViT-B 只有 13M 图像（IN-21K）却能对官方 DINOv2-B 打到接近，是本文最有说服力的数据效率论据；**(2)** LAION-600M 是从 ReLAION-2B（LAION-5B 的 research-safe 版本）取的子集，原数据是图文对，Franca **丢掉文本只用图像模态**——所以它是纯视觉 SSL，不存在任何文本弱监督。论文选 ReLAION 的理由是它是「最流行且安全的公开大规模视觉训练数据集」（已做 NSFW/CSAM 过滤）。

**模型规模与架构超参**

| 模型 | 参数 | dim | heads | patch | FFN |
|---|---|---|---|---|---|
| ViT-B | 86M | 768 | 12 | 14 | SwiGLU |
| ViT-L | 0.3B | 1024 | 16 | 14 | SwiGLU |
| ViT-G | 1.1B | 1536 | 24 | 14 | SwiGLU |

无 register tokens。精度配置（来自仓库 `training.md`）：backbone `fp16` + FSDP 混合精度，**投影头保持 `fp32`**——多头聚类的 softmax over prototypes 对数值精度敏感，这个细节值得注意。

**预训练超参要点**

- 625K 迭代，分辨率 $224\times 224$ ，**全部从头训、不做任何蒸馏**。
- batch size：2048（ViT-B）/ 3072（ViT-L、ViT-G）；GPU 数：32 / 64 / 128 张 H100（80GB, NVLink）。
- 优化器 AdamW；学习率 $1\times 10^{-3}$ （B）、 $3.5\times 10^{-4}$ （L/G）；cosine schedule，**warmup 100K 迭代**（占总步数 16%，比常规长得多，猜测是多头聚类早期不稳）。
- stochastic depth：0.1（B）/ 0.4（L、G）。
- LAION-600M 上 global crop scale $[0.48, 1.0]$ ，其余增强沿用 DINOv2 风格。
- Matryoshka 5 个嵌套头，维度 $[d,\ d/2,\ d/4,\ d/8,\ d/16]$ ；CyclicMask 见 Algorithm 1（取 block 可见区 → 反转 → `torch.roll` 随机环形移位）。

**高分辨率 finetune（cooldown 配方）**

两段递进，都用 batch size 1024、base lr $1.25\times 10^{-5}$ ：

1. $364\times 364$ （local crop $112^2$ ），30K 迭代；teacher 在前 10K 迭代走 warmup 稳住早期动态。
2. 以上一段的 checkpoint 初始化，升到 $518\times 518$ （local crop $168^2$ ），10K 迭代。

所有 schedule 保留但在时间上压缩。数据只用 IN-1K/ADE20K/COCO/KITTI/VOC 的训练集。**ViT-G 因算力限制跳过这一阶段**——这一点在读实验表时很重要：Franca-G 是「没做高分辨率适配」的版本，却仍在稠密任务上对住了 DINOv2-G。

**RASA 后训练配方**

在 frozen backbone 上做：Pascal VOC，crop $518\times 518$ ，batch size 128，AdamW，无 weight decay，初始 lr $2\times 10^{-3}$ 。8 次增量迭代，每次只训「最上层」那个双线性位置预测头 5 个 epoch，训完就把它吸收进 ViT 最后一层权重，然后进入下一轮。整个过程只用 17K 张图，是全 pipeline 里最便宜的一段。

**推理流程**

`forward_features(x, use_rasa_head=True)` 一次前向拿三样东西：`x_norm_clstoken`（全局）、`x_norm_patchtokens`（原始稠密）、`patch_token_rasa`（去位置偏置的稠密）。全局任务用 `[CLS]` 接 k-NN / logistic regression / linear；稠密任务用 patch tokens（RASA 版）接线性头或直接做最近邻检索。Matryoshka 的用法是**直接对特征做前缀截断**，无需任何额外操作。图像尺寸需为 14 的倍数，否则会被裁到最近的较小倍数。

**算力成本（Table 5，含超参搜索、断点重启、失败 run 的真实 wall-clock）**

| 模型 | GPU 数 | 可训练参数 (M) | 迭代（预训练 + HRFT） | GPU-hours |
|---|---|---|---|---|
| DINOv2-B | 32 | 184 | 625K + 20K | 1,324 |
| Franca-B | 32 | 236 | 625K + 40K | 1,504 |
| DINOv2-L | 64 | 404 | 625K + 20K | 5,677 |
| Franca-L | 64 | 457 | 625K + 40K | 5,952 |
| DINOv2-G | 128 | 1240 | 625K + 20K | 22,016 |
| Franca-G | 128 | 1295 | 625K（无 HRFT） | 19,992 |
| MetaCLIP-G | 256 | 1800 | 390K | 368,640 |

项目总计约 160K H100 GPU-hours。**注意 Franca 的可训练参数比同规模 DINOv2 多约 50M**（多头投影器的代价），单位迭代成本略高；Franca-G 总 GPU-hours 低于 DINOv2-G 是因为它跳过了高分辨率 finetune，不是因为更省。

<!--SECTION:contrib-->

## 3. 关键贡献

1. **首个把「data + code + weights + 中间 checkpoint + 去重代码 + NSFW/CSAM 过滤」全部公开的高性能视觉基础模型**（Table 1 的开放性矩阵里只有它和 OpenCLIP 达标，而 OpenCLIP 是图文弱监督不是纯视觉 SSL）。
2. **嵌套 Matryoshka 多头聚类投影器**：把聚类粒度做成显式有序的轴（5 个嵌套切片各配专属头与码本），在不动 backbone、不增加模型规模的前提下同时学粗到细的语义层级；副产品是低维截断嵌入依然可用（ $\text{dim}/64$ 下 k-NN 仍强），下游 memory 成本直降。
3. **RASA 位置解耦后训练**：用线性位置探针定位位置子空间并做正交补投影，8–9 轮迭代后折叠成单矩阵吸收进最后一层，**零架构改动、零推理开销、只需 17K 张图**，且原则上可插拔到任意预训练 ViT。
4. **把「位置偏置」从直觉变成可测量的诊断**：每簇 patch 坐标熵（Figure 6）给出了 DINOv2 簇分配被位置驱动的直接证据，并被用来指出 DINOv3 也存在同样问题。
5. **一个干净的归因实验**：用同一套超参在 IN-21K 上重训不加蒸馏的 DINOv2-B/L 作为 † 基线，把「官方 DINOv2 的强度有多少来自 ViT-G 蒸馏 + 私有数据」量化出来，并在这个公平设置下证明 Franca 更强。
6. **无需蒸馏的可访问性**：ViT-B/L/G 全部从头训，不需要先有一个大 teacher，训练链条短、门槛低；Franca-G 约 20K H100 GPU-hours，比 MetaCLIP-G 少一个多量级。

<!--SECTION:experiments-->

## 4. 实验与证据

| 维度 | 内容 |
|---|---|
| 数据集 | 预训练：ImageNet-21K（13.1M）、LAION-600M（599M）。评测：IN-1K val / ReaL / v2、IN-A / IN-R / Sketch（鲁棒性）、OpenOOD 五个数据集（SSB-Hard、NINCO、iNaturalist、OpenImage-O、Texture）、Pascal VOC 2012、ADE20K、COCO-Thing、DAVIS 2017、VOC07/12（TokenCut）、SPair-71K、NYUv2、Feat2GS 六数据集、11 个细粒度分类集 |
| Baseline | DINOv2（官方 § 蒸馏版 + 作者重训的 † 非蒸馏 IN-21K 版 + DINOv2-R registers 版）、Web-SSL（含 7B）、SigLIP / SigLIP 2、CLIP / EVA-CLIP / OpenCLIP、AIMv2、PE_core、iBOT、MAE、RADIOv2.5、C-RADIOv3 |
| 指标 | linear top-1、k-NN top-1、mIoU（线性分割 / in-context / overclustering）、 $\mathcal{(J+F)}\_m$ （DAVIS VOS）、CorLoc（TokenCut）、AuROC（OOD）、PSNR/SSIM/LPIPS（Feat2GS）、correspondence acc（SPair-71K）、SI-RMSE（NYUv2） |
| 主要结果 | 稠密与无监督任务多处领先：Franca-L in-context 分割 VOC 79.5 / ADE20K 39.6 均为最佳（DINOv2-L§ 74.6 / 38.6）；DAVIS VOS ViT-B 70.6（DINOv2§ 68.5）；TokenCut VOC12 ViT-B 59.1（DINOv2§ 48.3、DINOv2-R§ 56.9）；overclustering ViT-L VOC K=300 达 58.9；Feat2GS 的 Geometry 与 Geometry+Texture 两栏最佳。分类基本持平：Franca-G k-NN 83.0 / IN-val 86.0 对 DINOv2-G 的 83.1 / 86.0 |
| 消融 | Figure 2(a) 在 DINOv2-B/IN-21K 上逐项叠加 Matryoshka → 高分辨率 finetune → RASA，每步都涨（linear probing on IN-1K 外圈 + VOC in-context 分割内圈）；论文说 **Matryoshka 在稠密任务上收益最大**。Figure 2(b) 是同设置下 Franca vs DINOv2 的多任务对比。附录 D.5 系统消融 RASA 的数据量需求、学习率、epoch 数、迭代数 |
| 失败案例 | 图文监督模型在风格鲁棒性上碾压 Franca（SigLIP 2 ViT-L 的 IN-R 95.7 vs Franca-L 64.3）；Texture 探针上 Franca 不占优（SigLIP 2 略好）；ViT-G 因算力限制跳过高分辨率 finetune；论文正文**没有独立的 limitations 章节** |

<!--SECTION:performance-->

### 4.1 效果与性能解析

**先把可比性说清楚，否则所有数字都会被误读**

论文摘要写「matches—and in many cases surpasses—DINOv2, CLIP, SigLIPv2」，但表格里的 DINOv2 有三个不同的东西，混起来看会得出完全相反的结论：

| 记号 | 含义 | 训练数据 | 是否蒸馏 |
|---|---|---|---|
| DINOv2 † | **作者用自己的 setup 在 IN-21K 上重训的** | IN-21K（13M） | 否 |
| DINOv2 § | 官方发布的小模型 | LVD-142M（私有） | 是，蒸馏自 ViT-G |
| DINOv2（ViT-G，无上标） | 官方旗舰 | LVD-142M（私有） | 否（它自己是 teacher） |

于是「超过」要分三种情况讲：

1. **对 † 基线（同数据、同超参、都不蒸馏）：Franca 明确赢，且这是唯一干净的对照。** ViT-B 线性分割 VOC 89.4 vs 86.9、ADE20K 46.2 vs 41.3；k-NN 79.5 vs 77.0；IN-val 82.6 vs 81.2；IN-A 48.5 vs 44.1；Sketch 44.1 vs 40.8。**这部分增益可以归因于方法**（Matryoshka + CyclicMask + RASA + 高分辨率 finetune 的合计效果，Figure 2(a) 进一步把它拆到各组件）。
2. **对 § 基线（官方蒸馏小模型）：Franca-B 在分类上仍落后（k-NN 79.5 vs 82.1、IN-val 82.6 vs 84.5），在稠密任务上互有胜负（VOC 线性分割 89.4 vs 90.2 略输，但 DAVIS VOS 70.6 vs 68.5、TokenCut VOC12 59.1 vs 48.3 明显赢），in-context 分割 76.7 vs 77.1 基本持平。** 论文自己的解读是「官方 DINOv2-B 的强度很大程度来自蒸馏」，这个解读我认为成立——因为 † 版本掉得很明显，而 Franca-B 在没有 teacher 的条件下追到 § 版附近。
3. **对旗舰 DINOv2-G：分类完全持平（k-NN 83.0 vs 83.1、IN-val 86.0 vs 86.0、v2 77.9 vs 77.9），鲁棒性也基本持平（IN-A 75.6 vs 75.9、IN-R 75.8 vs 78.8、Sketch 60.6 vs 62.5，Franca 略输），稠密任务赢（in-context VOC 76.7 vs 73.7）。**

**所以「超过」有多少来自方法、多少来自数据/算力？我的判断是：**

- 方法侧的贡献是**实的**，因为 † 对照是同数据同超参的严格控制变量，且 Figure 2(a) 有逐组件消融支撑。
- 但**数据侧对 Franca 是不利的而非有利的**：Franca-L/G 用 LAION-600M（599M 公开图），DINOv2 用 LVD-142M（142M 精心检索筛过的私有图）。数据量上 Franca 多 4×，但**质量/覆盖均衡度上 LVD-142M 是专门 curated 的**，而 Franca 明确说自己用的是「large-scale, uncurated open-source internet data」。DINOv2 自己的最大结论就是「curation 比数量重要」，所以这不是「Franca 靠更多数据赢」，更像是「Franca 用更差的数据打平」。
- **算力上 Franca 也不占优**：Franca-G 约 20K GPU-hours vs DINOv2-G 约 22K，同量级；而 Franca-G 还**跳过了高分辨率 finetune**。
- 唯一需要打折的地方是**评测协议被作者改动过**：附录 C 明确说线性分割协议在 DINOv2 基础上改了训练方式（迭代制 → 50 epoch）、crop 512→518、augmentation、VOC 上把 AdamW 换成 SGD、ADE20K 用多尺度测试。作者声明「这些改动对我们测的所有模型都统一应用且普遍更好」——如果这句成立则横向可比性无损，但**这是作者的自我声明，无法从论文独立验证**。这是我对本篇实验最主要的保留。
- 另一个反向的公平性因素**对 Franca 有利**：论文指出 DINOv2 的 LVD-142M 里**包含 VOC 和 ADE20K**，而 Franca 只在有限的高分辨率 finetune 阶段用到它们，Franca-G 更是完全没碰过。所以 VOC/ADE20K 上的稠密结果对 Franca-G 其实是零样本级别的。

**Figure 4 的切片-精度曲线说明什么**

![图：ImageNet-v2 上不同嵌入切片层级的 k-NN 准确率（ViT-L backbone）。Franca 在所有子空间维度上都优于 DINOv2，即使在 $\text{dim}/64$ 的强压缩下仍保持高性能（来源：arXiv 2507.14137, Franca: Nested Matryoshka Clustering for Scalable Visual Representation Learning, Figure 4）](../../assets/vision-foundation-models/2025-franca/knn-slices.png)

读这张图要注意三层含义：

1. **是的，所有切片上 Franca 都更好**，论文用词是 "consistently outperforms DINOv2 across all subspace dimensions"。所以在这个特定指标（IN-v2 k-NN, ViT-L）上曲线是全程占优的，不存在「只在某些切片赢」的情况。
2. **但这个对比先天有利于 Franca，论文自己也承认**：DINOv2 从未针对维度截断训练，它的信息均匀铺在整个特征空间，截断必然破坏表示。所以曲线的差距**不能读成「Franca 表示质量全面更高」**，只能读成「Franca 的表示是嵌套组织的，DINOv2 的不是」。全维度端点（ $\text{dim}$ ）的差距才是可比的表示质量差异，压缩端的巨大差距主要是「训过截断 vs 没训过截断」。
3. **真正的技术卖点是外推**：训练时最窄只到 $\text{dim}/16$ ，但在 $\text{dim}/64$ （比训练过的最窄切片再窄 4×）上性能仍然优雅退化。这说明嵌套结构不只是在 5 个被监督的维度上打了 5 个点，而是**在整条维度轴上形成了连续的重要性排序**。这与 Figure 3 的 PCA 可视化一致——Franca 在未训练过的更小维度上仍保持连贯的部件结构。

**稠密任务与全局任务的增益是否一致？不一致，而且这个不一致本身是信息**

- **稠密/无监督任务：增益明显且随规模放大。** in-context 分割 ViT-L 上 Franca 79.5（VOC）/ 39.6（ADE20K）两项都是全表最佳，超过 DINOv2-L§ 的 74.6/38.6 与 Web-SSL 的 71.3/35.3；论文说这个增益「随模型容量从 B 到 L 增大」。TokenCut 物体发现 ViT-L VOC07 59.5 为最佳。overclustering ViT-L VOC K=300 达 58.9。
- **全局分类任务：基本只是持平。** Franca-G 与 DINOv2-G 在 k-NN / IN-val / v2 上几乎完全一样；Franca-B/L 对官方 § 版仍有 1–2 点差距。
- **鲁棒性：对 DINOv2 持平偏输，对图文模型大幅落后。** IN-R 上 SigLIP 2 ViT-L 95.7 vs Franca-L 64.3——这不是 Franca 弱，而是**IN-R/Sketch 测的是风格与艺术化变体，文本监督在这类分布偏移上有结构性优势**（CLIP 类模型见过大量插画、素描、渲染图的图文对）。同一张表里 Franca-G 在 IN-A（自然对抗样本）上 75.6，比 OpenCLIP-G 的 63.8 高 9 个点，而 OpenCLIP 训练数据多 30×。**所以正确的读法是：纯视觉 SSL 强在自然图像的困难样本，图文监督强在风格域偏移，两者互补。**
- **OOD 检测（Figure 9，OpenOOD 五数据集 AuROC）：Franca 在 L 和 G 规模上一致超过 DINOv2**，且论文强调 DINOv2-B/L 是蒸馏版而 Franca 不是。
- **3D 感知（Table 4，Feat2GS）：Geometry 与 Geometry+Texture 两栏 Franca 最佳（PSNR 19.58/19.53，SSIM 0.65/0.65），Texture 栏所有方法都差不多且 SigLIP 2 略好。** 这个分布很合理——几何感知依赖 patch 间的空间语义一致性，正是 RASA + Matryoshka 改善的东西；纹理感知更依赖低层外观，与本文的改动关系不大。

**这个「稠密赢、全局平」的分布与方法是自洽的**：Matryoshka 多头主要作用在 patch-level 的聚类粒度上（论文自己说 Matryoshka 在稠密任务上收益最大），RASA 只作用于 patch tokens，CyclicMask 也是 patch 级的。三个改动没有一个是专门冲全局分类的，所以分类持平是预期结果而非缺陷。反过来说，**如果你的下游任务是纯图像分类，Franca 相对 DINOv2 没有理由带来收益。**

**性能与效率**

- 参数量：ViT-B 86M / ViT-L 0.3B / ViT-G 1.1B，与 DINOv2 同规格。但**可训练参数**（含投影头）比 DINOv2 多约 50M（Franca-B 236M vs DINOv2-B 184M），这是多头投影器的开销，只影响训练不影响推理。
- 推理成本：与同规模 DINOv2 **完全相同**——多头只在训练时存在，RASA 折进最后一层权重。这是本文工程上最讨喜的一点。
- 下游内存：Matryoshka 允许 k-NN / memory bank 只存 $d/16$ 维，等内存下能索引 16× 的样本量，论文称之为「higher performances at equal memory」。
- 训练成本：见 2.4 的 Table 5。相对 MetaCLIP-G 的 368K GPU-hours，Franca-G 的 20K 少一个多量级；但对普通实验室，128 张 H100 跑 625K 迭代仍然遥不可及。
- 效率的隐含代价：**高分辨率 finetune 占了 Franca-B/L 相当一部分成本**（Franca 是 40K 迭代 HRFT，DINOv2 是 20K），论文明确提醒「需要在分辨率扩展与可用算力之间权衡」。

**消融揭示的关键因素（Figure 2(a)）**

在 DINOv2-B / IN-21K 基线上逐项叠加：+ Matryoshka → + 高分辨率 finetune → + RASA，每一步在 IN-1K linear probing（外圈）与 VOC in-context 分割（内圈）上都涨。论文给出的定性结论是 **Matryoshka 在稠密预测任务上收益最大**。但要注意两点局限：**(1)** 这个消融只在 ViT-B / IN-21K 上做，没有在 ViT-L/G 或 LAION-600M 上重复，规模外推性未验证；**(2)** CyclicMask 没有出现在这个逐项叠加序列里（它被写在方法的三个组件之一，但 Figure 2(a) 的三步是 Matryoshka / HRFT / RASA），**CyclicMask 的独立贡献在论文中缺少消融**。附录 D.5 单独系统消融了 RASA 的四个超参（训练数据量、学习率、epoch 数、迭代数），这部分做得比较扎实。

<!--SECTION:limits-->

## 5. 局限与风险

**论文明确承认（散落在正文，无独立 limitations 章节）**

- **ViT-G 因算力限制跳过高分辨率 finetune**，因此 Franca-G 与 Franca-L 不是同一套完整 pipeline 的产物，规模趋势的解读要小心。
- **高分辨率 finetune 占成本相当比例**，尤其 ViT-B/L，论文提醒需在分辨率扩展与算力之间权衡。
- **DINOv3 是并发工作**，论文承认它是重大进展，只主张「位置偏置在 DINOv3 里依然存在，所以 RASA 仍然相关」，并把「把 RASA 整合进 DINOv3」列为未来工作——**等价于承认 Franca 的 backbone 侧不是当前最强**。
- **评测协议被改动过**（附录 C 列了对 DINOv2 线性分割协议的多处修改），作者声明对所有被测模型统一应用。
- 承认所用数据是 uncurated 的开放互联网数据（README 原话），与 DINOv2 的 curated 路线相反。

**我推断的风险**

- **RASA 只能移除线性可读的位置成分。** 整个方法建立在「用 $2\times D$ 线性头能预测坐标」这个前提上，因此非线性纠缠的位置信息（比如需要两层 MLP 才能解码的位置模式）完全动不到。 $\mathcal{L}\_{\text{pos}}$ 饱和只意味着「线性通道被切干净」，不意味着位置偏置被消除。Figure 6 的熵是被抬高了，但论文没给「抬高到多少才够」的参照。
- **RASA 的位置子空间是在 Pascal VOC 上学的（17K 张图）。** VOC 是以物体为中心、构图相对规整的数据集，其位置统计未必代表其他域（航拍、显微、文档、驾驶场景的强透视）。**把在 VOC 上学到的 $L$ 用到分布差异很大的域上，切掉的可能不是位置成分而是有用的语义方向**——论文附录 D.5.1 讨论了「训 RASA head 需要多少数据」，但没讨论「换域是否需要重新训 RASA」。这是最需要实测的一点。
- **减掉 2 个维度是否总是无害？** 对 768 维的 ViT-B，减掉 8–9 轮 × 2 维意味着最多切掉 18 个方向（各轮子空间可能重叠，实际更少）。对稠密任务这大概无害，但对**明确需要绝对位置信息**的任务（比如从单张图判断「天空在上」这类先验、或某些依赖构图的分类）可能是净损失。论文全部评测都在「位置不该主导语义」的任务上，**没有报告任何一个位置信息有用的任务上的表现**——这是一个选择性评测的嫌疑。
- **Matryoshka 多头的粒度是隐式的，不可控。** 「窄切片学粗、宽切片学细」是靠容量约束逼出来的，不是设计出来的。论文没有验证各头学到的簇是否真的形成语义层级（比如第 1 头的簇是否真是第 5 头簇的并集）。Figure 3 的 PCA 是定性的。**「hierarchical learning」这个说法目前是解释而非证据。**
- **5 个头意味着 5 套 prototypes 与 5 次 softmax，训练开销与显存都增加**（可训练参数 +50M，且投影头保持 fp32）。切片数 $k$ 与维度序列 $[d,\dots,d/16]$ 是怎么选的、换成 3 头或 7 头会怎样，论文没有消融。
- **CyclicMask 缺独立消融**（见 §4.1），它的贡献目前无法与 Matryoshka 分离。
- **「无需蒸馏」是双刃剑。** 好处是链条短；代价是 ViT-B 只用 13M 图从头训，对官方蒸馏版在分类上仍差 2 点。如果你只要一个小模型且不在乎训练过程，官方 DINOv2-B（§）在分类上仍然更强。
- **规模上限未探**：Franca 停在 ViT-G/1.1B，而 DINOv3 已到 7B。本文没有回答「Matryoshka 多头在 7B 规模上是否还稳定」，也没有面对 DINOv3 发现的 dense feature degradation 问题（Franca 只训 625K 迭代，可能还没到退化区间）。

**工程落地风险**

- **权重发布不完整，README 有失效链接。** 我实测 GitHub Release v1.0.0 的资产列表只有 9 个文件，而 README 的表格里链了 13 个。可下载的是：`franca_vitb14_In21K.pth`（346MB）、`franca_vitb14_In21K_rasa.pth`、`franca_vitl14_Laion600M.pth`（1.2GB）+ 其 RASA head、`franca_vitg14_Laion600M_chunked.tar.gz.part_{aa,ab,ac}`（合计约 4.2GB）+ 其 RASA head。**缺失（实测 404）**：`franca_vitl14_In21k.pth`、`franca_vitl14_In21k_rasa.pth`、`franca_vitg14_In21k` 的 part_ab/part_ac（part_aa 存在但只有 **45 字节**，是个空占位）、`franca_vitg14_In21K_rasa.pth`。也就是说 **model_card 声称的 7 个模型里，IN-21K 的 ViT-L 与 ViT-G 实际拿不到，两个 DINOv2 † 重训基线权重也不在 release 资产里**（`torch.hub` 的 `weights='DINOV2_IN21K'` 分支会指向同批 404 的 URL）。这对复现 § 4.1 里最关键的 † 对照实验是硬阻塞。
- **`training.md` 的 logfile 表格也有 4 条死链**：表里列了 `Franca_L.txt`、`Franca_G.txt`、`Franca_L_LAION.txt`、`Franca_G_LAION.txt`，但仓库 `logfiles/In21K/` 实际只有 3 个文件（`Franca_B.txt`、`dinov2_B.txt`、`dinov2_L.txt`）。论文强调「中间 checkpoint 公开」是其开放性卖点之一，但 release 里我没看到任何 intermediate checkpoint 资产。
- **`dataset_prep.md` 的 LAION 下载命令已失效**：它循环 wget `laion/laion-coco` 的 128 个 parquet，我实测该 dataset 已重定向到 `laion/relaion-coco`，直接按原 URL 取 parquet 返回 **401**；`relaion-coco` 在 HF 上是 **gated: auto**（需登录接受条款）。见 §7。
- 依赖 xFormers / cuML（Franca）与 faiss-gpu（RASA），环境搭建比纯 PyTorch 麻烦；论文/仓库建议自行按 CUDA 版本装 torch。
- **代码是 DINOv2 的 fork**，`dataset_prep.md` 里还残留 `from dinov2.data.datasets import ImageNet` 这类未改完的示例代码，说明工程打磨程度不如 Meta 官方仓库。

**许可证 / 数据风险（这一节最容易踩坑）**

- **仓库有三个许可证文件，不是一个。** `LICENSE` = Apache-2.0（**只覆盖代码**）；`LICENSE_MODEL` = **Franca RESEARCH-ONLY RAIL-AMS**，开篇原话是「This model was trained on a non-commercial dataset. Commercial use is therefore prohibited.」；`LICENSE_DATASET` 复述 ImageNet 的条款（仅限非商业研究与教育用途、需签署、雇主同样受约束）。**把 Franca 权重用于任何商业产品是被明确禁止的。** frontmatter 里的 `license: Apache-2.0` 指代码；权重必须按 RAIL research-only 对待。这是它与 DINOv2（Apache-2.0，代码与权重都宽松）的一个实质差距——在可商用性上 Franca 反而比 DINOv2 更受限，尽管它更「开源」。
- **ReLAION 子集的数据合规是独立问题。** ReLAION-2B 已做 NSFW/CSAM 过滤（这是论文选它而非原始 LAION-5B 的理由，Table 1 里 Franca 在这一栏是 ✓），但 LAION 系列的根本性质是**图像 URL 列表而非图像本体**，版权归原始网站/作者，二次分发图片存在法律风险。此外 ImageNet-21K 本身也是非商用授权。
- **RAIL-AMS 是行为受限许可**（Responsible AI License, Application-Model-Source），除商用禁令外通常还附带使用场景限制条款。商用或再分发前需逐条法务审查，不能类比 Apache-2.0 处理。

<!--SECTION:lineage-->

## 方法谱系

- 基于：[DINOv2](./2023-dinov2.md)（代码库、DINO + iBOT + KoLeo 损失骨架、multi-crop、Sinkhorn-Knopp centering、ViT-B/L/G patch-14 规格全部沿用；Franca 换掉了聚类投影器与 masking，并去掉了蒸馏）
- 组件来源：Matryoshka Representation Learning（Kusupati et al. 2022，嵌套截断嵌入的思想，本仓库暂无独立笔记）；CAPI（CyclicMask 的灵感来源）；Web-SSL（「用公开数据训纯视觉 SSL + 透明训练管线」的路线来源）
- 并发/对照：[DINOv3](./2025-dinov3.md)（论文明确称其为 concurrent work，并主张 RASA 可与之互补——DINOv3 的 Gram anchoring 与本文的 RASA 是针对稠密特征两个不同病灶的方案）

<!--SECTION:compare-->

## 6. 与相似方法对比

> DINO v1 / v2 / v3 三者之间的横向对比已在 [comparisons/vision-foundation-models/dino-family.md](../../comparisons/vision-foundation-models/dino-family.md) 展开，本表只讲 **Franca 相对各方法的定位**，口径与该文件保持一致（该文件的结论是：通用 baseline 用 DINOv2、稠密上限用 DINOv3、教学用 v1）。

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| [DINOv2](./2023-dinov2.md) | 同一代码库、同一损失骨架（DINO+iBOT+KoLeo+SK）、同规格 ViT-B/L/G patch-14、都做 frozen feature | DINOv2：私有 LVD-142M curated 数据 + 单一 131k 码本 + ViT-G 蒸馏小模型，代码与权重均 Apache-2.0。Franca：公开 IN-21K/LAION-600M + 5 头嵌套 Matryoshka 码本 + RASA + 无蒸馏，权重 research-only 禁商用 | **要可商用、要分类最强、要成熟生态**选 DINOv2；要稠密/无监督分割/低维检索、或需要完全透明的训练管线选 Franca |
| [DINOv3](./2025-dinov3.md) | 都在保护稠密特征质量、都做大规模纯视觉 SSL | v3：ViT-7B、私有 LVD-1689M、patch-16 + axial RoPE + register tokens、Gram anchoring 修复长训退化、自定义 DINOv3 License。Franca：1.1B 上限、公开数据、patch-14 无 register、RASA 去位置偏置 | 要稠密性能上限 / 高分辨率外推 / 遥感分支选 DINOv3；要开放数据与可复现管线、或想把 RASA 作为一个可插拔组件选 Franca。**论文自己建议把两者结合** |
| Web-SSL | 都主张「公开数据 + 纯视觉 SSL」、都不用文本监督 | Web-SSL 用 MetaCLIP-2B（2B 图，比 Franca 多 3×+）但在视觉感知任务上仍不如 DINOv2；Franca 用 600M 就在多个任务上反超 Web-SSL，且 Franca-G 用 1/7 参数追平 Web-SSL-7B 的 linear 精度（85.9 vs 86.0） | Franca 基本可以视为 Web-SSL 路线的更优实现，除非你特别需要 MetaCLIP-2B 数据布 |
| SigLIP 2 / CLIP / OpenCLIP | 都是通用视觉编码器 | 图文弱监督 → 强 zero-shot、强风格域鲁棒（IN-R 95.7 vs Franca 64.3）；但空间定位差（SigLIP 2 ViT-B 在 VOC 线性分割仅 57.8 vs Franca 89.4）。Franca 在 IN-A 反超 OpenCLIP-G 9 点，且后者数据多 30× | 需要文本 zero-shot / 开放词表 / 抗风格偏移选 SigLIP 2 系；需要稠密语义与几何感知选 Franca |
| [C-RADIOv4](./2026-c-radiov4.md) 一系（RADIOv2.5 / C-RADIOv3） | 都追求通用 frozen backbone、都在同一批稠密 benchmark 上被评测 | RADIOv3 是**多 teacher 聚合蒸馏**（把 DINOv2/CLIP/SAM 等揉进一个 student）；Franca 是单一自监督目标从头训。Table 2(b) 上 Franca-B 的 DAVIS 70.6 / TokenCut VOC12 59.1 优于 C-RADIOv3-B 的 67.7 / 50.8 | 需要一个模型同时具备多种 teacher 的能力（含文本对齐）选 RADIO 系；需要单一干净的自监督表示、或要研究 SSL 机制本身选 Franca |
| iBOT | Franca 的 patch 侧头就是 iBOT-style | iBOT 是单一 patch-level MIM + 聚类方法；Franca 把它作为 5 层嵌套头里的一个组件 | 研究 patch-level MIM 机制本身时对照 iBOT |

<!--SECTION:repro-->

## 7. 复现判断

- **Git 地址**：<https://github.com/valeoai/Franca>
- **是否开源**：是。仓库公开，279 stars，最后推送 2026-07-31（核实于 2026-08-03）。git tree 139 个文件、`truncated: false`（即完整列表已取到）。**注意三份许可证**：`LICENSE` = Apache-2.0（代码）、`LICENSE_MODEL` = Research-Only RAIL-AMS（**权重禁商用**）、`LICENSE_DATASET` = ImageNet 非商用条款。
- **是否开源训练**：**是，训练侧是本篇最扎实的部分。** 训练相关文件共 12 条：`franca/train/train.py`、`franca/train/ssl_meta_arch.py`、`franca/configs/train/IN21K/vit{b,l,g}14.yaml`、`franca/configs/train/LAION/vit{l,g}14.yaml`、`franca/configs/finetune/vit{b,l}14_finetune.yaml`、`franca/configs/ssl_default_config.yaml`、`rasa/experiments/train_rasa.py`、`training.md`。另有启动脚本 `scripts/In-21K/franca-{B,L,G}.sh`、`scripts/LAION/franca-{L,G}.sh`，损失实现 `franca/loss/{mrl_dino_loss,mrl_ibot_patch_loss,koleo_loss}.py`，多头实现 `franca/layers/mrl_dino_head.py`，masking `franca/data/masking.py`，RASA 完整实现 `rasa/src/{rasa,rasa_head}.py`。**训练代码、配置、启动脚本、损失、后训练一应俱全，这一栏名实相符。**
- **代码可用性**：整体是 DINOv2 的 fork，结构熟悉、PyTorch 2.0+。评测侧有 `franca/eval/{knn,linear,log_regression,visualize_PCA}.py`；`hubconf.py` + `franca/hub/backbones.py` 支持 `torch.hub.load('valeoai/Franca', ...)` 一行加载。依赖 xFormers / cuML（Franca）与 faiss-gpu（RASA），需按本地 CUDA 自行装。小瑕疵：`dataset_prep.md` 里残留 `from dinov2.data.datasets import ...` 这类未改完的示例。
- **权重可用性**：**部分可用，比宣称的少。** 实测 GitHub Release v1.0.0 只有 9 个资产，而 README 表格链了 13 个。

  | 权重 | 状态 |
  |---|---|
  | Franca-B / IN-21K + RASA head | ✅ 346MB / 59KB |
  | Franca-L / LAION-600M + RASA head | ✅ 1.22GB / 77KB |
  | Franca-G / LAION-600M（3 分块）+ RASA head | ✅ 约 4.2GB / 127KB |
  | Franca-L / IN-21K（+RASA） | ❌ 404 |
  | Franca-G / IN-21K | ❌ `part_aa` 存在但仅 **45 字节**（空占位），`part_ab`/`part_ac` 与 RASA head 均 404 |
  | DINOv2-B / DINOv2-L † 重训基线 | ❌ release 资产里不存在（`torch.hub` 的 `weights='DINOV2_IN21K'` 分支指向同批失效 URL） |

  Hugging Face 上我没找到 valeoai 官方的 Franca 模型仓库（`api/models?search=franca&author=valeoai` 返回空），权重只走 GitHub Release。**论文强调的「intermediate checkpoints 公开」在 release 资产里我没看到对应文件**；`training.md` 里列的 7 个 logfile 也有 4 个是死链（仓库 `logfiles/In21K/` 实际只有 3 个文件）。
- **数据可获得性 —— 这是「全开源」宣称最需要打折的一栏**：
  - **ImageNet-21K**：可获得（需注册 image-net.org 账号、接受非商用条款）。类别与 winter release 版本明确，本质上可复刻。这部分**名实相符**。
  - **LAION-600M（ViT-L/G 的主训数据）**：**只能说「配方公开」，不能说「同一份数据可拿到」**。`dataset_prep.md` 给出的命令是循环 wget `laion/laion-coco` 的 128 个 parquet 分片，然后用 `img2dataset` 按 URL 下载图片。我逐项核实：
    1. 那 128 个 parquet 的**筛选清单本身确实是「公开且明确指定」的**——不是模糊的「数据集是公开的」，而是给出了精确的 shard 文件名列表（`part-00000-2256f782-...` 到 `part-00127-...`）与完整的 `img2dataset` 参数（image_size 512、resize_only_if_bigger、keep_ratio、skip_reencode 等）。**这一点比 DINOv2 的 LVD-142M 强一个档次：DINOv2 只描述了检索式 curation 方法论，索引本身不公开；Franca 至少把索引指到了具体的公开 shard。**
    2. **但 URL 已失效**：`laion/laion-coco` 在 HF 上已 307 重定向到 `laion/relaion-coco`，按 `dataset_prep.md` 里的原始 URL 直接取 parquet 返回 **401**。新仓库 `laion/relaion-coco` 存在（128 个 parquet 分片，与论文的 599,187,600 图数量级一致），但状态是 **gated: auto**——需登录 HF 并接受条款才能下载，且 `relaion2B-en-research-safe` 同样在线。所以清单是拿得到的，只是仓库要按 README 未更新的新地址 + 登录去取。
    3. **真正不可复刻的是图像本体**：LAION 系列存的是 URL + 元数据，图片要自己从原始网站重爬。链接腐烂（link rot）意味着**今天跑 `img2dataset` 拿到的绝不会是当初那 599,187,600 张**，随时间推移差距只会扩大。这不是 Franca 的过失（所有 LAION-based 工作都有这个问题），但它使「训练数据可下载 ✓」这一栏在**逐位复刻**的意义上不成立。
  - **结论：数据侧「全开源」的准确表述是「筛选清单与预处理参数完全公开且精确指定，但图像本体依赖第三方 URL、无法保证拿到同一份子集」。** 这仍然明显强于 DINOv2/DINOv3 的私有数据（那里连清单都没有），弱于「一个可直接下载的数据包」。论文 Table 1 里把自己在「Training Data Downloadable?」打 ✓ 是**站在「按公开流程可以自己构建出等价数据集」的意义上**，不是「可以下载到那一份数据」——读的时候要注意这个口径差异。
- **「首个 data/code/weights 全开源」名实相符度小结**：
  - **code：✅ 名实相符**，训练/评测/后训练全套俱全。
  - **weights：⚠️ 部分兑现**。Franca-B(IN21K)、Franca-L(LAION)、Franca-G(LAION) 三个主力可下载；但 IN-21K 的 L/G 和两个 † DINOv2 基线实际 404，intermediate checkpoints 未见对应资产，README/`training.md` 有多处死链。**关键影响：论文最有说服力的 † 控制变量对照，读者无法用官方权重直接验证。**
  - **data：⚠️ 口径需限定**。清单精确公开（这是真实的进步），但 URL 已迁移 + 图像依赖重爬 ⇒ 逐位复刻不可行。
  - **总评**：这个「首个全开源」的宣称**方向上是诚实的，程度上被高估了**，且发布工程的完成度跟不上宣称（死链比例不低）。相对 DINOv2/DINOv3 它确实是透明度上的实质进步；但如果按「拿到仓库能从零复刻出论文里的模型」这个严格标准，只有 Franca-B / IN-21K 这一条路径接近可行。
- **预计环境成本**：
  - 从零预训练：ViT-B 32×H100 约 1,504 GPU-hours；ViT-L 64×H100 约 5,952；ViT-G 128×H100 约 19,992（含超参搜索、重启、失败 run 的真实消耗）。项目总计约 160K H100 GPU-hours。**普通实验室不可行。**
  - RASA 后训练：Pascal VOC 17K 张图、8 轮 × 5 epoch、batch 128、518² crop。**单卡量级、几小时内可完成**——这是全篇性价比最高的可复现单元。
  - 推理 / linear probe：单张 24GB 卡跑 ViT-B/L 抽特征无压力；ViT-G（1.1B）需 40GB+ 或分块加载。
- **最小复现路径**（按性价比排序）：
  1. `torch.hub.load('valeoai/Franca', 'franca_vitb14', use_rasa_head=True)` 抽特征，先用 `franca/eval/visualize_PCA.py` 复现 Figure 8 的稠密 PCA 可视化——最快能肉眼确认「稠密特征更连贯」这个核心卖点。
  2. **复现 Figure 4 的 Matryoshka 切片曲线**：对同一批图抽 `[CLS]`，按前缀截断到 $d, d/2, \dots, d/64$ 各跑一次 k-NN，与 DINOv2 同规模模型对比。这个实验极便宜（无需训练）且直接验证本文最独特的性质。
  3. **验证 RASA 的可迁移性**：用 `rasa/experiments/train_rasa.py` 在**你自己的域**（而非 VOC）上重训 RASA head，套到 DINOv2 或 DINOv3 上，用 Figure 6 的每簇坐标熵作为诊断指标，看位置偏置是否下降、下游是否受益。这是本篇最值得独立验证的科学问题，成本只有单卡几小时。
  4. 稠密 benchmark：用 `open-hummingbird-eval` 跑 in-context 分割、用 Feat2GS 跑几何探针，与 DINOv2/DINOv3 同协议对比。
  5. 训练复现只建议走 `scripts/In-21K/franca-B.sh` 这一条（32 卡起步，且它是唯一有对应 logfile `logfiles/In21K/Franca_B.txt` 可对照的配置）。
- **是否值得复现**：
  - **作为 backbone baseline：值得，但不是默认选项。** 如果任务是稠密语义（分割、物体发现、跟踪）或几何感知，Franca 值得作为 DINOv2/DINOv3 之外的第三个 baseline 试；如果任务是纯分类，它相对 DINOv2 没有理由带来收益。**商用场景直接排除**（权重 research-only）。
  - **作为方法研究对象：RASA 高度值得复现**——它便宜、可插拔、有一个干净可测量的诊断指标（每簇坐标熵），而且论文自都说值得整合进 DINOv3。这是本篇最可能对本仓库其他方向（3D 重建、视觉定位的 backbone 选型）产生实际影响的部分。
  - **Matryoshka 多头值得复现的是「低维截断嵌入」这个工程收益**：如果有大规模检索/memory bank 场景，等内存下 16× 样本量是很实在的价值。
  - **不值得从零预训练**：128 卡 H100 级别，且 IN-21K 的 L/G 权重缺失使部分对照实验无法用官方产物验证。

<!--SECTION:next-->

## 8. 后续动作

- [ ] 把 Franca 补进 `comparisons/vision-foundation-models/dino-family.md`（或另起一篇 open-vs-proprietary VFM 对比），需要人判断的是：放进 DINO 家族对比表（因为它是 DINOv2 的直接 fork）还是单独开「开放数据视觉基础模型」专题（因为它的主张是开放性而非 DINO 谱系）。
- [ ] 决定是否创建 `reproductions/vision-foundation-models/franca-rasa/README.md`：只复现 RASA（单卡几小时）+ 每簇坐标熵诊断，套用到本仓库已有的 DINOv2/DINOv3 backbone 上。这是本篇性价比最高的复现单元。
- [ ] 待验证：RASA 在 VOC 之外的域（驾驶场景、航拍、室内 3D）上学出的位置子空间是否仍然有效，以及是否需要按域重训。论文未讨论换域问题。
- [ ] 待验证：Matryoshka 各头学到的簇是否真的构成语义层级（粗头簇是否近似细头簇的并集）。论文只给了定性 PCA。
- [ ] 若要引用论文里的 † 控制变量结论，需注意对应权重（DINOv2-B/L IN-21K 重训版）在官方 release 中缺失，无法用官方产物独立复核。

## Sources

- Paper: <https://arxiv.org/abs/2507.14137>
- HTML（本次分析主要信息源，v3）: <https://arxiv.org/html/2507.14137v3>
- GitHub: <https://github.com/valeoai/Franca>
- 训练细节: <https://github.com/valeoai/Franca/blob/main/training.md>
- 数据准备: <https://github.com/valeoai/Franca/blob/main/dataset_prep.md>
- Model card: <https://github.com/valeoai/Franca/blob/main/model_card.md>
- 权重 release（实测资产清单）: <https://github.com/valeoai/Franca/releases/tag/v1.0.0>
- LAION-600M 数据集（已迁移，gated）: <https://huggingface.co/datasets/laion/relaion-coco>
