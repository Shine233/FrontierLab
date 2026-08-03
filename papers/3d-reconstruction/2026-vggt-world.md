---
type: paper-analysis
title: "VGGT-World: Transforming VGGT into an Autoregressive Geometry World Model"
short_name: "VGGT-World"
year: 2026
venue: "arXiv"
arxiv: "2603.12655"
paper_url: "https://arxiv.org/abs/2603.12655"
pdf_url: "https://arxiv.org/pdf/2603.12655"
code: "https://github.com/SimonSun0810/VGGT-World"
github: "https://github.com/SimonSun0810/VGGT-World"
open_source: true
license: "仓库直接沿用上游 VGGT 的 LICENSE.txt（Meta「VGGT License / Research Materials」，非 OSI 许可，受 Acceptable Use Policy 约束）；README 声明新增代码同此许可"
training_open_source: "true"  # 2026-07-31 核实：training_fm/ 含 stage1/stage2 完整训练器与 4 套配置、eval/ 含 4 个复现主表的评测脚本；但配置引用的 data.datasets.kitti / data.dynamic_dataloader 等 data 包在仓库中缺失，训练开箱不可跑
weights_availability: "开放但托管在 OneDrive（非 HuggingFace）：README 提供 checkpoints 链接，PyTorch dict 含 model key，对应 default_kitti / default_cityscapes / default_cityscapes_stage2 三套配置"
data_availability: "KITTI / Cityscapes(leftImg8bit_sequence) / TartanAir 均为公开数据集；README 指向 DINO-Foresight 的组织方式，并额外提供 OneDrive 预处理包"
oss_last_checked: 2026-07-31
direction: [3d-reconstruction, world-models]
method_family: [autoregressive-geometry-prediction, geometry-world-model, feed-forward-3d-reconstruction]
tasks: [point-cloud-reconstruction, future-frame-geometry-prediction, camera-pose-estimation]
datasets: [KITTI, Cityscapes, TartanAir]
metrics: [AbsRel, delta1, Acc, Comp, CD, ATE, RTE, RRE, latency-per-frame, trainable-params]
prerequisites: [basics-deep-learning#attention, basics-3d-geometry#point-map, basics-3d-geometry#camera-model]
status: analyzed
reproduction: none
confidence: medium-high
landmark: false
org: [University of Queensland, Beijing Jiaotong University]
key_idea: "把 VGGT 从「观测到的多视图 → 几何」的重建器改造成自回归的几何世界模型，能对尚未观测的视图/时刻做几何预测"
builds_on: [2025-vggt]
updated: 2026-07-31
---

# VGGT-World: Transforming VGGT into an Autoregressive Geometry World Model

> ⚠️ **跨方向论文**：frontmatter 的 `direction` 同时含 `3d-reconstruction` 与 `world-models`，本篇是本仓库这两条线之间的桥接节点。§6 必须**双向对照**：一侧对 3D 重建线（VGGT / CUT3R / StreamVGGT 等流式与自回归变体），另一侧对 world-models 方向已有论文。两侧对照见 §6.1 与 §6.2。
>
> ✅ **开源状态已修正**：arXiv 摘要页与论文正文/脚注**均未给出**代码链接（这是骨架最初记 `open_source: false` 的原因），但 2026-07-31 复核时通过 GitHub 检索找到官方仓库 <https://github.com/SimonSun0810/VGGT-World>（作者 Xiangyu Sun，README 作者列表与 BibTeX 与论文完全一致，2026-03-13 建库即论文提交同日，最后推送 2026-07-13）。仓库含训练 + 评测 + demo 代码与 OneDrive 权重，故改记 `open_source: true`。**但有一处实打实的缺口**：训练配置引用的 `data.datasets.kitti` / `data.dynamic_dataloader` 等 `data` 包在仓库里不存在，训练不能开箱即跑（详见第 7 节）。

<!--SECTION:前置知识-->

## 前置知识

- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 全文的可训练部分就是一个 16 层的 flow transformer：前 8 层 double-stream 让噪声目标块**交叉注意**干净历史条件、后 8 层 single-stream 只在目标块内**自注意**。不清楚 Q/K/V 从哪来、cross 与 self 的区别，读不懂公式 (7)(8) 为什么能把「时序推理」与「空间去噪」分开。
- [4. 深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — 本文的输出侧完全复用冻结 VGGT 的 3D 头，预测出的 latent 最终解码成 depth map 与 point map，评测也就落在 AbsRel/ δ1 （深度）与 Acc/Comp/CD（点图）两套指标上。不熟悉点图这个表示，会分不清「预测几何」和「预测深度」在本文里是同一件事的两个读数。
- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 4.3 有一项「相机参数预测」实验：从生成的 latent 里读出相机位姿并与真值轨迹比 ATE/RTE/RRE。要理解「latent 里居然还残留相机运动线索」这个结论，得先知道位姿是被 VGGT 的 camera head 从 camera token 回归出来的。

> 补充一条本仓库 learning/ 暂无锚点的前置：**flow matching / rectified flow**。本文的转移函数就是一个 flow 模型，公式 (5)(9)(12) 全建立在「从噪声到干净样本的直线概率路径」这个设定上，且核心贡献之一是把 $v$ -prediction 换成 $z$ -prediction。想读透 2.3 建议先补这块（可从 Rectified Flow 与 Flux/DiT 的 adaLN 时间条件注入入手）。

<!--SECTION:结论先行-->

## 结论先行

- **一句话定位**：VGGT-World 把「世界模型」的状态空间从视频 VAE latent 换成**冻结 VGGT 第 4 层的几何 latent**，只训练一个 0.43B 的 flow transformer 去自回归预测这个 latent 的未来演化，再用**原封不动的冻结 VGGT 解码器与 3D 头**把预测 latent 解回深度/点云/相机。VGGT 本体（1.2B）全程冻结，不改一行。
- **核心方法**：几何状态 $\mathbf{z}\_t = \Phi\_{\mathrm{enc}}(I\_t) \in \mathbb{R}^{N \times 1024}$ ，以 chunk 为单位自回归： $p(\mathbf{z}\_{k+1:T} \mid \mathbf{z}\_{1:k}) = \prod\_{i=1}^{S} p(\mathbf{Z}\_i \mid \mathbf{c}\_i)$ ，每个 chunk 的转移 $p(\mathbf{Z}\_i \mid \mathbf{c}\_i)$ 由 flow matching 建模。推理时是**固定大小滑窗**（ $\mathbf{c}\_{i+1} = \hat{\mathbf{Z}}\_i$ ），上下文不增长，内存有界。
- **两个关键机制，都是被高维逼出来的**：(1) **$z$-prediction 取代 $v$-prediction**——1024 维几何 latent 里有效状态只占一个低维流形，各向同性高斯噪声主要把状态推到流形外，速度场估计因此病态；直接回归干净目标 latent 把训练 SNR 从约 13–15 dB 抬到约 22 dB（图 2）。(2) **两阶段 latent flow forcing 课程**——用模型自己 ODE **部分去噪**的中间态（停在 $\tau\_{\mathrm{mid}}$ ）作为结构化扰动，与真值按 $\lambda$ 插值构成条件，且 $\lambda$ 从 0 线性退火到 1，缓解 rollout 的 exposure bias。
- **实验结论（论文报告，我未复现）**：KITTI 深度预测 AbsRel 短/中期 0.065/0.098、 δ1 94.0/89.4，相对最强基线 DINO-Foresight 分别降 21%/15%；Cityscapes 提升最多 32%。TartanAir 点图预测 CD 2.845 vs Gen3R 无条件设置 2.781（1-view）——注意这里**并非全面领先**，Comp 明显更差（4.53 vs 2.54）。效率侧 1.90 s/frame vs Cosmos-12B 9.50、Gen3R 6.90，可训练参数 0.43B vs 12.0B / 8.8B。还有一条反直觉结论：**预测未来能反过来改善当下**（TartanAir 短程 CD 0.9705 vs 直接跑 VGGT 的 1.0416）。
- **开源状态（已核实，且与骨架初判相反）**：论文里**没有**代码链接，但官方仓库存在——<https://github.com/SimonSun0810/VGGT-World>，含 `training_fm/`（stage1/stage2 训练器 + 4 套 yaml）、`eval/`（4 个复现主表的评测脚本）、`demo/kitti_demo.py`、以及 OneDrive 上的权重与预处理数据。**缺口一处很硬**：所有 yaml 引用的 `data.datasets.kitti.kittiDataset` / `data.dynamic_dataloader` 等 `data` 包在仓库中不存在（上游 facebookresearch/vggt 也没有 KITTI/Cityscapes loader），训练需自己补 dataloader。许可证是 Meta 的 **VGGT License（Research Materials）**，不是 OSI 开源许可，商用需另行评估。
- **不是 landmark，但方向判断值得记**：论文自称「an early attempt」，规模只到 1 张 RTX Pro 6000、单数据集单独训练，无 action 条件、无跨数据集泛化验证。它的价值不在指标而在**把「世界模型的状态该是什么」这个问题给出了一个可度量的答案**：几何 latent 里做预测，误差直接以几何指标暴露，不会被像素级似真性掩盖。

<!--SECTION:1-->

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **问题定义**：几何基础模型（VGGT、 $\pi^3$ 、MapAnything）已能从单目 RGB 观测恢复整体 3D 结构，但论文指出它们「remain fundamentally observational」——**从已有视图推断几何，不预测几何如何随时间演化**。而 embodied agent 在动态环境里做规划与控制，需要的不只是感知，还有 foresight：预判未来场景状态，且该状态要与几何/物理动力学一致。
- **现有路线的两条毛病**（论文用 Fig. 1 立论）：把视频生成模型当世界模型（Wan、MovieGen、Cosmos）会把容量花在光度细节上——纹理、光照、外观变化——这些与 3D 结构只是松耦合。解码出的未来视频看起来合理，几何却可能崩：结构塌成碎片状薄片、动态物体错位（论文举的例子是骑车人被挪到自车正前方）。第二条是成本：Cosmos 报称需要千万级 GPU-hour，即使 Gen3R 也要 24 张 H20 训数天来 finetune 它的 VAE。
- **注入几何先验的变体仍不够**：Gen3R、GeoWorld、Geometry Forcing、GeoVideo 都往视频生成里塞几何先验，但论文的判断是它们「remain centered on future RGB reconstruction rather than direct prediction of 3D geometric evolution」——目标函数的重心还在像素上。
- **对 latent world model 一线的定位**：DINO-Foresight、DINO-World、LAW、WOTE 已经把 VAE latent 换成强视觉编码器特征（DINOv2/DINOv3）或 BEV latent，说明「预测性能更取决于 latent 表示的选择而非像素级重建」。但论文的反驳很具体：**DINO 表示是为语义不变性优化的，不是为显式 3D 几何优化的**；GFM 则内含多视图几何、空间一致性与度量结构。
- **输入 / 输出**：输入 $k$ 帧已观测 RGB（实验里 $k=2$ ，Cityscapes 如 [13,16]、KITTI 如 [9,11]）；输出未来时刻的深度图、点云与相机运动线索。中间产物是预测的 VGGT latent。**全程不需要真值深度或位姿监督**——训练目标只是「预测冻结 VGGT 自己会给出的 latent」，这是自监督的。
- **术语定位**：论文把这个视角命名为 **geometry world modeling**——世界建模被表述为**几何状态的演化**，而不是未来视频的构建。

### 我的理解

这篇的真正贡献是**把「世界模型的状态空间该选什么」这个问题从审美判断变成可度量的工程判断**。视频世界模型的困境是它的损失函数和它的用途错位：训练时优化像素重建，使用时却指望它给出几何正确的未来。中间隔着一个 VAE，几何误差在像素空间里既不被惩罚也不被暴露——一张几何全错但纹理合理的图，L2 损失可能很低。

VGGT-World 的做法等于把度量尺挪到了正确的位置。因为状态本身就是几何 latent，预测误差经冻结解码器一路传下去就直接体现为深度误差与点云 CD，**没有任何环节能让几何错误在似真的外观下蒙混过关**。这也解释了 Table 1 里那个刺眼的现象：Cosmos-4B/12B 的 AbsRel 竟然输给 Copy-Last（拿上一帧真值 RGB 过 VGGT 出深度）这种朴素基线。堆视频生成的规模不带 3D 先验，在几何指标上不但不涨，还不如什么都不做。

另一层我认为被论文低估的洞察是 §3.1 末尾的「3D Joint Decoding」：把预测出的未来 chunk 与稀疏当下观测**拼成一条完整 latent 轨迹再一起过解码器**。这不是工程细节，它把「预测」变成了「当下重建的时间正则项」——只给 2 帧时 VGGT 的几何本来是欠定的，补上 5 帧想象的未来，等于凭空造出多视图约束。Table 4 的 CD 0.9705 < 1.0416 就是这个机制的直接证据。这条路径在本仓库记录的流式重建线里是没有的：那一线全都在想办法**更好地消费观测**，没人想过用生成的观测来加固已有观测。

### 我的推断风险

- **规模极小，结论的外推性未知**。1 张 RTX Pro 6000（96 GB），每个数据集单独训练（KITTI 与 Cityscapes 是两套不同 checkpoint），最长评测视野是 Cityscapes 的 562.5 ms（约 9 帧）。论文自己在附录 0.D 承认「scalability to large, highly heterogeneous datasets is yet to be fully established」。把「几何 latent 优于像素 latent」当成普适结论是过度解读——目前只在小规模同分布设置下成立。
- **「世界模型」这个词用得比它交付的能力大**。世界模型的核心卖点通常包含**动作条件**（给定 action 预测后果），而本文完全没有 action 条件，也没有 pose 条件（论文明确把这些列为 future work，附录 0.D 承认「this minimal conditioning limits the degree of precise control」）。目前它更准确的描述是**无条件的几何视频延拓器**。
- **点图任务上的领先不完整，容易被读成全面碾压**。Table 3 里 VGGT-World 的 Acc 极好（1.16 vs Gen3R 2.28）但 Comp 明显更差（4.53 vs 1.66）。CD 是两者的平均，所以「CD 更好」掩盖了「补全能力更弱」。这个 pattern 我推断与只有 $k=2$ 帧上下文有关——预测得准的部分很准，但覆盖不到的区域就是空的。论文没有讨论这个非对称。
- **1-view 与 2-views 两列数字完全相同**（Acc/Comp/CD 均为 1.1604/4.5297/2.8451），我倾向于认为这是**该方法在这个协议下两个设置用了同一套推理配置**（其上下文固定为 chunk-size 4、2 帧条件），而非笔误；但论文没有解释，**这一点我未核到**。
- **图 2 的 SNR 定义未在正文给出**。它显然是在 layer-4 latent 空间里量的某种预测信噪比，但具体是对谁的比、如何归一化，论文没写公式。所以「22 dB vs 14 dB」只能当**相对趋势证据**用，不能跨论文引用。

<!--SECTION:2-->

## 2. 方法概览

- **核心想法**：把空间表示学习与时序动力学建模彻底分离——空间那半交给冻结的 VGGT，一行不改；只学时序那半，即「几何 latent 如何往前走一步」。
- **一句话 pipeline**： $k$ 帧观测 → 冻结 $\Phi\_{\mathrm{enc}}$ （VGGT 前 5 层）抽出几何状态 $\mathbf{z}\_{1:k}$ → flow transformer 以 chunk 为单位自回归预测未来 latent（滑窗，固定上下文）→ 预测 chunk 与观测拼成完整轨迹 → 冻结 $\Phi\_{\mathrm{dec}}$ （VGGT 第 5–47 层）+ 冻结 3D 头 → 深度 / 点云 / 相机参数。

### 2.1 架构解析

![VGGT-World 总览：上半是视频世界模型范式（VAE latent d=16，几何常崩、算力昂贵），下半是本文——冻结 VGGT 的 d=1024 几何 latent 作为世界状态，只训练中间那个 0.43B AR Flow Transformer，解码器与 3D 头全部冻结（来源：arXiv 2603.12655, Fig. 1）](../../assets/3d-reconstruction/2026-vggt-world/overview.png)

**模块分解表**：

| 模块 | 输入 | 输出 | 是否训练 | 职责 |
|---|---|---|---|---|
| $\Phi\_{\mathrm{enc}}$ ：DINO ViT patch embed + VGGT aggregator 第 0–4 层 | 单帧 RGB $I\_t$ （实测 crop 到 224×448 或 280×280） | 几何状态 $\mathbf{z}\_t \in \mathbb{R}^{N \times 1024}$ ， $N = 5 + N\_p$ | **冻结** | 把图像确定性地映到「最早的可解码几何表示」。5 个特殊 token = camera + register tokens |
| AR Flow Transformer $F\_\theta$ ：8 个 double-stream + 8 个 single-stream 块 | 噪声目标 chunk $\mathbf{Z}\_{i,\tau}$ 、flow 时间 $\tau$ 、条件 $\mathbf{c}\_i$ | 干净目标 chunk 的估计 $\hat{\mathbf{Z}}\_i$ | **训练（唯一可训练部分，0.43B）** | 学转移函数 $p(\mathbf{Z}\_i \mid \mathbf{c}\_i)$ 。前 8 层做时序（cross-attend 历史），后 8 层做空间精修（chunk 内 self-attn） |
| 3DRoPE 位置编码 | 条件 latent + 预测 latent 的拼接序列 | 带位置信息的 token | 训练（无参或极少参） | 编码时序顺序 + patch 空间位置，让模型知道「哪一帧、哪个位置」 |
| $\Phi\_{\mathrm{dec}}$ ：VGGT aggregator 第 5–47 层 | 拼好的完整轨迹 $\mathbf{z}^{\mathrm{full}}\_{1:T}$ | 多尺度特征层级 | **冻结** | 把预测 latent 传播成 3D 头需要的多尺度特征（层 {4,11,17,23} 两种 block 类型） |
| $\mathcal{H}\_{\mathrm{3D}}$ ：camera head / depth head / point head | 多尺度特征 | 相机参数、深度图 $\mathcal{D}\_{1:T}$ 、点图 $\mathcal{P}\_{1:T}$ | **冻结** | 复用 VGGT 原生零样本几何先验，不做任何适配 |

**数据流**（以 Cityscapes 中期设置为例，输入帧 [7,10]，目标帧 19）：

1. 帧 7、10 各自过 $\Phi\_{\mathrm{enc}}$ 得 $\mathbf{z}\_7, \mathbf{z}\_{10}$ ，拼成初始条件 $\mathbf{c}\_1$ 。
2. $F\_\theta$ 从纯噪声出发、以 $\mathbf{c}\_1$ 为条件、跑 Euler ODE 求解，输出 chunk $\hat{\mathbf{Z}}\_1$ （对应帧 13、16）。
3. **滑窗**：取刚生成的最近 $k$ 帧作为下一步条件 $\mathbf{c}\_2 = \hat{\mathbf{Z}}\_1$ ，再预测 chunk $\hat{\mathbf{Z}}\_2$ （帧 19、22）。上下文**不累积**，所以内存复杂度是常数。
4. 把 $[\mathbf{z}\_{1:k}; \hat{\mathbf{Z}}\_{1:S}]$ 整条拼起来，**一次性**过 $\Phi\_{\mathrm{dec}}$ 与 3D 头，得到全序列几何。评测只看帧 19。

**关键设计选择及理由**：

- **「自回归的到底是什么」——是几何 latent 的 chunk，不是 token、不是像素、不是点图**。粒度上有三个明确选择：(a) 单位是 **chunk**（长度 $m$ ，实测 4）而不是单帧，理由是一次预测多帧能让 chunk 内 self-attention 建模短时空一致性；(b) 内容是 **VGGT 第 4 层的 latent 全体**（ $N \times 1024$ ，含 camera token、register token、patch token 三类，见图 1 左下角），所以相机运动线索天然被一起预测了——这就是 4.3 那个「latent 里残留相机演化」结论的来源；(c) 每一步的**转移不是确定性回归而是一个生成过程**（flow ODE），所以同一条件可以采出不同未来。
- **为什么必须取第 4 层，不能更深**：这是全文最硬的架构约束。VGGT 的 3D 头消费的是层 {4,11,17,23} 的**多尺度层级**。若把预测状态放在更深的层（如 17），就等于丢掉了它依赖的浅层（4、11）表示，而前向网络**无法把浅层信息倒推回来**。所以第 4 层是「最早的可解码表示」——再浅就还没形成几何语义，再深就破坏解码器的输入契约。
- **VGGT 原本的双向注意力如何被改造——答案是没有被改造**。这一点非常关键，也最容易读错：**VGGT 的 48 层（24 自注意 + 24 全局注意）一层没动、一个权重没改，双向性完整保留**。因果性/自回归性被搬到了**外部**——放在新增的 flow transformer 与 chunk 级滑窗里。对比 [StreamVGGT](2025-streamvggt.md) 把 VGGT 的双向全局注意力改成因果注意力 + KV cache、[STream3R](2025-stream3r.md) 重构成 decoder-only 因果 Transformer，两者都是**动 backbone 换取因果消费能力**；VGGT-World 是**不动 backbone，在外面加一层生成器**。所以 $\Phi_{\mathrm{dec}}$ 在解码时依然是双向地看整条（观测 + 预测）轨迹，这也正是「3D Joint Decoding 能用未来加固当下」的前提——如果解码器是因果的，未来就无法反向影响当下。
- **双流 / 单流的非对称设计有理论背书**：论文引用了近期对 video diffuser 因果性的分析——时序注意力天然主导浅层（建立历史上下文），深层注意力矩阵趋于对角（几乎只做帧内精修）。所以早期 8 层做 asymmetric cross-attention（噪声目标查询干净历史，**且历史表示不被污染**——注意公式 (7) 里 K/V 是 $[\mathrm{adaLN}(\mathbf{Z}\_{i,\tau}); \mathbf{c}\_i]$ ，条件 $\mathbf{c}\_i$ 不过 adaLN、不加噪），后 8 层退化成纯 chunk 内 self-attention。
- **不做降维**：latent 维度全程保持 1024，不做特征压缩。论文说得很直白——DINO-Foresight 那种加降维模块的常见解法在这里会**破坏与冻结 VGGT 头的对齐、摧毁其零样本几何先验**。这是「必须在高维空间硬做」的根本原因，也直接催生了 2.2 的两个技术难题。
- **仓库实现的两处口径差异（我核到的）**：`vggt/models/fm.py` 的 `FMConfig` 里 `depth: int = 8`，而 double-stream 与 single-stream 各自都用 `range(self.cfg.depth)` 构造，所以**实际是 8 + 8 = 16 个块**，与论文 $L_d = L_s = 8$ 一致（不是总共 8 层，容易误读）。另外 `vggt/models/vggt.py` 里实例化时 `n_heads=16`，而 `FMConfig` 默认 `n_heads=8`——**生效值是 16**，论文正文两处都没给头数。

### 2.2 核心原理

**世界模型三要素落到几何空间上分别是什么**

这是理解本篇最有效的切口。经典世界模型是一个三元组「状态 / 动作 / 转移」，逐项对照：

| 三要素 | 主流视频世界模型 | VGGT-World | 我的评注 |
|---|---|---|---|
| **状态** $s\_t$ | 视频 VAE latent， $d = 16$ ，编码外观 + 隐含结构 | 冻结 VGGT 第 4 层 latent， $\mathbf{z}\_t \in \mathbb{R}^{N \times 1024}$ ，含 camera / register / patch token | 状态**直接可解码成几何**（深度、点云、位姿），无需额外 probe。代价是维度高 64 倍 |
| **动作 / 条件** $a\_t$ | text prompt、pose 序列、driving action、图像条件 | **只有历史状态本身** $\mathbf{c}\_i$ ；**无 action、无 pose、无 text** | 这是本文最大的空缺。论文承认「minimal conditioning limits precise control」，并把 action 条件列为 future work |
| **转移** $p(s\_{t+1} \mid s\_t, a\_t)$ | 扩散/自回归去噪，在 VAE latent 上；解码后再算几何 | chunk 级 flow matching： $p(\mathbf{Z}\_i \mid \mathbf{c}\_i)$ ，由 $z$ -prediction 参数化的 ODE 实现 | 转移是**随机的**（从噪声出发采样），不是确定性回归；但因为没有 action，它建模的是「这段视频最可能怎么继续」而非「若我这样动会怎样」 |

所以严格说，VGGT-World 目前是一个 **passive 的几何世界模型**（只有状态与转移，动作维度是空的）。用世界模型的标准衡量，它交付了「foresight」但没交付「controllability」。这个判断不是贬义——先把状态空间选对，再往上加条件，是合理的研究顺序，论文自己也是这么规划的。

**为什么在几何空间做自回归更/更不容易**

先说更容易的一面，也是论文的立论：

- **误差以正确的形式暴露**。像素空间的世界模型有一个结构性问题：损失函数（像素重建）与实际用途（几何一致性）之间隔着一个 VAE，几何错误可以藏在似真的纹理下面不被惩罚。几何 latent 里没有这个藏身处——预测偏了，解码出来就是深度错、点云 CD 大。Table 1 里 Cosmos-12B 输给 Copy-Last 就是这个错位的实证。
- **容量不被外观开销吃掉**。不需要建模光照变化、纹理细节、镜面反射这些与 3D 结构松耦合的东西，0.43B 参数就够了（对比 Cosmos 12B 全参训练）。
- **不需要真值几何监督**。目标就是冻结 VGGT 自己的输出，天然自监督，这让它能扩到任何有视频的数据上。论文特别强调 DINO-Foresight 的强表现「is largely driven by fine-tuning on ground-truth depth」，而本文没用任何真值深度。

再说更难的一面，这是论文花了两节篇幅解决的东西：

- **高维带来的优化病态**。这是核心矛盾：几何 latent 之所以有用（可直接解码）恰恰因为它**弱压缩**（ $d = 1024$ 而非 16），而弱压缩意味着有效几何状态只占据环境空间中一个**结构化的低维子集**。往这样的状态上加各向同性高斯噪声，绝大部分扰动方向都是**离开流形的方向**，于是速度场估计 ill-conditioned。更糟的是 $\Phi\_{\mathrm{dec}}$ 和 $\mathcal{H}\_{\mathrm{3D}}$ 会**放大**这些偏离（论文原话「further amplified by」）——一点点 latent 误差经 43 层传播 + 3D 头解码，会变成明显的几何畸变。
- **误差累积的形式与像素空间不同，而且更隐蔽**。像素世界模型 rollout 崩掉时肉眼可见（画面糊、物体消失）；几何 latent 崩掉时表现为**latent 漂出几何流形**，此时解码出的深度图可能还「像」深度图（平滑、有层次），但度量值已经错了。论文对这条链的描述很精确：预测 chunk 的一点偏差污染下一步条件 $\mathbf{c}_{i+1}$ ，「rapidly pushing the rollout trajectory off the true geometry manifold」。这是典型的 exposure bias，但因为状态空间维度高、流形薄，它比像素空间更容易失控。

**关于图 2（`snr-z-vs-v.png`）到底对比了什么、说明了什么**

![$z$-prediction 与 $v$-prediction 在冻结 VGGT 第 4 层 latent 空间上的训练 SNR 曲线： $z$-pred（红）约 2000 步后稳定在 22 dB 上方并持续微升， $v$-pred（蓝）在 13–15 dB 区间剧烈震荡且不再改善（来源：arXiv 2603.12655, Fig. 2 左）](../../assets/3d-reconstruction/2026-vggt-world/snr-z-vs-v.png)

- **对比的量**：同一模型、同一 latent 空间（layer-4）、同一任务，只换**预测目标的参数化方式**——网络输出是速度场 $\mathbf{v}$ （标准 flow matching）还是干净目标 latent $\mathbf{z}$ 。纵轴是训练 SNR（dB），横轴训练步数到 10k。
- **说明的结论有三层**。第一层是量级：稳定后 $z$ -pred 约 22.5 dB vs $v$ -pred 约 13.8 dB，差约 8.7 dB（约 7 倍功率比），这不是调参能补的差距。第二层，也是我认为更重要的一层：**方差**。 $v$ -pred 曲线全程剧烈抖动（多次掉到 10 dB 附近），而 $z$ -pred 曲线光滑且置信带窄——这正是「ill-conditioned」的直接指纹：速度场估计对噪声实现极度敏感。第三层是**是否收敛**： $v$ -pred 在约 3000 步后 SNR 不再上升（在 13–15 之间来回），说明它不是收敛慢，而是**卡住了**；而 $z$ -pred 2000 步就到 20 dB 并持续微增。
- **配合图 2 右侧的 PCA 可视化才完整**：论文报告 $v$ -pred 即使训到 4k 步，去噪结果依然是噪声态、结构性弱；而 $z$ -pred 逐步恢复出与目标 VGGT 特征图对齐的结构化 latent 模式。也就是说 SNR 的差距在下游是**可见的**，不只是一个训练指标好看。
- **必须打的折扣**：SNR 的精确定义论文未给（见 §1「我的推断风险」），所以这张图的正确用法是「在这个 latent 空间里 $z$ -pred 显著且稳定地优于 $v$ -pred」，而不是「本文的 SNR 是 22 dB」这种可跨论文引用的绝对断言。

**关键机制 / 归纳偏置总结**

- **归纳偏置一：空间与时间可分离**。冻结整个 VGGT 等于断言「几何的空间表示已经被预训练解决了，剩下要学的只有时间」。这个偏置很强，收益是 0.43B 参数 + 单卡训练；风险是若目标域的几何本身超出 VGGT 分布（VGGT 没见过的场景类型），冻结就成了天花板。
- **归纳偏置二：因果性与空间去噪可分离**。前 8 层管时序、后 8 层管空间，这是把 video diffuser 的经验性观察（浅层时序主导、深层趋对角）直接硬编码进架构。
- **与前作的本质区别**：DINO-Foresight 也预测冻结特征，但 DINO 特征是为语义不变性优化的，要得到深度必须**额外训一个 depth head 并用真值深度监督**；VGGT-World 的 latent 自带完整的几何解码链，预测完直接解码，零额外监督。这是「换个 backbone」与「换个状态空间」的区别。

### 2.3 关键公式解析

> 以下公式除注明外均来自原文 §3 与附录 0.A，符号沿用原文写法。

**公式 (1)(2)：几何状态与自回归分解**

$$\mathbf{z}_{t}=\Phi_{\mathrm{enc}}(I_{t})\in\mathbb{R}^{N\times d},\qquad N=5+N_{p},\quad d=1024$$

$$p(\mathbf{z}_{k+1:T}\mid\mathbf{z}_{1:k})=\prod_{i=1}^{S}p(\mathbf{Z}_{i}\mid\mathbf{c}_{i})$$

- 符号（这是全文的骨架，逐个说清）： $I\_t$ 是第 $t$ 帧 RGB； $\Phi\_{\mathrm{enc}}$ 是冻结 VGGT 的第 0–4 层（含 DINO ViT patch embed）； $\mathbf{z}\_t$ 是**该帧的几何状态**，注意它是**逐帧独立**抽取的、确定性的（同一张图永远给同一个 $\mathbf{z}$ ）； $N\_p$ 是空间 patch token 数，5 个特殊 token 为 camera 与 register token； $d = 1024$ 是 embedding 维度，全程不压缩。
- $k$ 是观测帧数（实验中 $k = 2$ ）； $T$ 是总视野； $m$ 是 chunk 长度（实测 4）； $S$ 是 chunk 数，满足 $T = k + S \cdot m$ ； $\mathbf{Z}\_i = \mathbf{z}\_{k+(i-1)m+1:\,k+im}$ 是第 $i$ 个目标 chunk（ $m$ 帧的 latent 堆叠）； $\mathbf{c}\_i$ 是预测该 chunk 所用的条件，定义为**轨迹中最近的 $k$ 个几何状态**。
- 作用：这个分解就是「自回归」在本文里的确切含义——**自回归的单位是 chunk，内容是几何 latent，条件是最近 $k$ 个几何状态**。对比任务描述里给的通用形式 $p(\mathbf{X}\_{1:T}) = \prod\_t p(\mathbf{X}\_t \mid \mathbf{X}\_{<t}, \mathbf{c}\_t)$ ，本文有两处收窄：(a) 下标从逐帧 $t$ 变成逐 chunk $i$ ；(b) 条件**不是全部历史 $\mathbf{X}\_{<t}$ 而是固定长度的最近 $k$ 帧**，即 $\mathbf{c}\_{i+1} = \hat{\mathbf{Z}}\_i$ 。论文明确说这是为了「maintain a constant context size and bound memory complexity」，代价是**长程记忆被主动丢弃**——它是滑窗马尔可夫近似，不是真正的全历史自回归。
- 一个容易忽略的推论：因为 $\mathbf{c}_{i+1} = \hat{\mathbf{Z}}_i$ **完全由上一步的预测构成**（不混入任何真实观测），rollout 到第 $i$ 步时条件里已经没有一帧真图了。这解释了为什么 exposure bias 在这里是生死问题，而不是一个可以将就的小瑕疵。

**公式 (3)(4)：3D Joint Decoding（预测反哺当下的机制）**

$$\mathbf{z}^{\mathrm{full}}_{1:T}=[\mathbf{z}_{1:k};\hat{\mathbf{Z}}_{1:S}],\qquad \mathcal{P}_{1:T},\,\mathcal{D}_{1:T}=\mathcal{H}_{\mathrm{3D}}\big(\Phi_{\mathrm{dec}}(\mathbf{z}^{\mathrm{full}}_{1:T})\big)$$

- 符号： $\mathbf{z}\_{1:k}$ 是真实观测抽出的 latent； $\hat{\mathbf{Z}}\_{1:S}$ 是全部预测 chunk； $[\,\cdot\,;\,\cdot\,]$ 是沿时间轴拼接； $\Phi\_{\mathrm{dec}}$ 是冻结的第 5–47 层； $\mathcal{H}\_{\mathrm{3D}}$ 是冻结的 camera/depth/point 三个头； $\mathcal{P}, \mathcal{D}$ 是点云与深度图。
- 作用：这是本文最容易被跳过但机制上最有意思的一步。**关键在于「一起过」而不是「各自过」**：观测与预测被拼成一条序列，一次性送入 $\Phi\_{\mathrm{dec}}$ ，而 $\Phi\_{\mathrm{dec}}$ 内部是**双向全局注意力**（VGGT 原样保留），于是预测出的未来帧能**反向影响观测帧的几何估计**。当 $k = 2$ 时 VGGT 的多视图约束严重不足（几何本就欠定），补进 $S \cdot m$ 帧「想象的观测」等于人工造出多视图约束，起到时间正则化的作用。Table 4 的 CD 0.9705（VGGT-World）vs 1.0416（直接 VGGT）就是这个机制的实证。
- **我的判断**：这条机制的成立**完全依赖解码器是双向的**。若像 StreamVGGT / STream3R 那样把 backbone 改成因果的，未来 token 就无法反哺当下 token，这个红利立刻消失。这也是「不动 backbone」这个设计选择的隐性收益，论文自己没点明这层因果关系。

**公式 (5)(6)：从 $v$-prediction 到 $z$-prediction**

标准 flow matching 定义概率路径 $\mathbf{Z}_{i,\tau} = (1-\tau)\mathbf{Z}_i + \tau\epsilon$ ，其 ODE 为

$$\frac{d\mathbf{Z}_{i,\tau}}{d\tau}=v_{\theta}(\mathbf{Z}_{i,\tau},\tau,\mathbf{c}_{i})$$

本文改为直接回归干净 latent，并把网络拆成两段：

$$\mathbf{Z}_{i}\approx F_{\theta}(\mathbf{Z}_{i,\tau},\tau,\mathbf{c}_{i})=F_{\mathrm{single}}\big(F_{\mathrm{dual}}(\mathbf{Z}_{i,\tau},\tau,\mathbf{c}_{i}),\,\tau\big)$$

- 符号： $\tau \in [0,1]$ 是**连续 flow 时间**（不是视频时间 $t$ ，两者务必分清—— $t$ / $i$ 走的是场景演化， $\tau$ 走的是去噪过程）； $\epsilon \sim \mathcal{N}(\mathbf{0}, \mathbf{I})$ 是噪声； $\mathbf{Z}\_{i,\tau}$ 是目标 chunk 在 flow 时间 $\tau$ 处的加噪态（ $\tau = 1$ 为纯噪声、 $\tau = 0$ 为干净）； $v\_\theta$ 是速度场网络； $F\_\theta$ 是本文的 $z$ -prediction 网络； $F\_{\mathrm{dual}}$ 是 8 个 double-stream 块、 $F\_{\mathrm{single}}$ 是 8 个 single-stream 块。
- 作用：这是本文技术贡献之一的落点。 $v$ -prediction 让网络输出**速度**（一个与噪声实现强相关的量）， $z$ -prediction 让网络输出**干净目标本身**（一个由数据分布决定的量）。在 1024 维弱压缩空间里后者的监督信号显著更强（图 2）。注意与像素空间 $x$ -prediction 的区别：论文强调「unlike pixel-space $x$-prediction, our model predicts the clean geometry latent state」——目标是 latent，不是图像。
- **仓库实现与论文的一处不一致（我核到的）**： `vggt/models/fm.py` 的 `loss_rectified_multilayer` 里，网络输出 `x_hat` 之后**又换算回速度** `v_hat = (x_hat - x_t) / ratios`，然后对 `v_hat` 与 `v_star` 做 MSE。也就是说**实现上是「网络头做 $z$-prediction、损失在 $v$ 空间用 $1/\tau$ 加权」**，而不是论文公式 (12) 那种直接对 $\mathbf{Z}$ 做 MSE。这与论文公式 (9) 的写法（分子分母都除 $1-\tau$ ）反而更一致，但公式 (9) 与 (12) 之间本身就存在这个不一致。**哪个是主表所用的口径，我未核到**，复现时需要注意这个加权项对训练稳定性影响很大。

**公式 (9)：Stage 1 teacher forcing 目标**

$$\mathcal{L}_{\mathrm{S1}}=\mathbb{E}_{\mathbf{Z}_{i},\epsilon,\tau}\left[\left\|\frac{F_{\theta}(\mathbf{Z}_{i,\tau},\tau,\mathbf{c}_{i})-\mathbf{Z}_{i,\tau}}{1-\tau}-\frac{\mathbf{Z}_{i}-\mathbf{Z}_{i,\tau}}{1-\tau}\right\|_{2}^{2}\right]$$

- 符号：条件取真值 $\mathbf{c}_i = \mathbf{Z}_{i-1}$ （oracle 历史，即 teacher forcing）；两项分别是**由 $z$-prediction 换算出的速度**与**真速度**，共同的 $1/(1-\tau)$ 因子是这个换算带来的加权。
- 作用：建立基础的连续时间向量场。这个写法揭示了论文的实际做法——**网络头是 $z$-prediction，但损失度量在速度空间**，与我在仓库里读到的实现一致（见上）。 $1/(1-\tau)$ 在 $\tau \to 1$ （接近纯噪声）时会放大误差，这是个需要小心的加权；论文提到「weighted $z$-prediction scheme to mitigate the extreme variance」，指的应该就是这里。

**公式 (10)(11)(12)：Stage 2 trajectory-consistent flow forcing**

$$\hat{\mathbf{Z}}_{i,\tau_{\mathrm{mid}}}=\mathrm{ODESolve}\big(F_{\theta},\,\mathbf{Z}_{i,1},\,\mathbf{c}_{i},\,\tau\in[1\to\tau_{\mathrm{mid}}]\big)$$

$$\mathbf{c}^{\mathrm{mix}}_{i+1}(\lambda,\tau_{\mathrm{mid}})=(1-\lambda)\mathbf{Z}_{i}+\lambda\hat{\mathbf{Z}}_{i,\tau_{\mathrm{mid}}}$$

$$\mathcal{L}_{\mathrm{S2}}=\mathbb{E}_{i,\lambda,\tau,\tau_{\mathrm{mid}}}\left[\big\|\mathbf{Z}_{i+1}-F_{\theta}\big(\mathbf{Z}_{i+1,\tau},\,\tau,\,\mathbf{c}^{\mathrm{mix}}_{i+1}(\lambda,\tau_{\mathrm{mid}})\big)\big\|_{2}^{2}\right]$$

- 符号： $\mathbf{Z}\_{i,1} \sim \mathcal{N}(\mathbf{0},\mathbf{I})$ 是纯噪声起点； $\tau\_{\mathrm{mid}} \in (0,1)$ 是**提前终止的 flow 时间**，Euler 求解器只积分到这里就停； $\hat{\mathbf{Z}}\_{i,\tau\_{\mathrm{mid}}}$ 因此是**部分去噪**的 rollout 态； $\lambda \in [0,1]$ 是混合系数； $\mathbf{c}^{\mathrm{mix}}\_{i+1}$ 是给下一 chunk 用的混合条件。
- 作用：这是全文第二个技术贡献。它要解决的是「怎么让模型提前适应自己的错误」，而论文明确否掉了两个常见做法：**加解析高斯噪声**不行（会把弱压缩的 1024 维 latent 推离几何流形，扰动方向不对），**完全用自生成历史**也不行（训练太慢）。折中方案是用模型自己 ODE 的中间态——它是「结构化的错误」，方向落在模型实际会犯错的子空间里，而 $\tau_{\mathrm{mid}}$ 与 $\lambda$ 两个旋钮共同控制错误强度。
- **两个旋钮的分工要说清**： $\tau\_{\mathrm{mid}}$ 控制**单次 rollout 错误的大小**（停得越早、去噪越少、错误越大）， $\lambda$ 控制**这个错误注入条件的比例**。展开可得 $\mathbf{c}^{\mathrm{mix}}\_{i+1} = \mathbf{Z}\_i + \lambda\mathbf{E}\_i$ ，其中 $\mathbf{E}\_i = \hat{\mathbf{Z}}\_{i,\tau\_{\mathrm{mid}}} - \mathbf{Z}\_i$ 是 rollout 误差——所以注入方差按 $\lambda^2 \mathbb{E}[\|\mathbf{E}\_i\|^2]$ 缩放。

**公式 (13)：Sequential ELBO（附录 0.A 的理论支撑）**

$$\log p_{\theta}(\mathbf{Z}_{1:S})\ \geq\ \sum_{i=1}^{S}\mathbb{E}_{q_{\lambda}}\big[\log p_{\theta}(\mathbf{Z}_{i}\mid\mathbf{c}^{\mathrm{mix}}_{i})\big]-\sum_{i=1}^{S}\mathbb{E}_{q_{\lambda}}\Big[D_{\mathrm{KL}}\big(q_{\lambda}(\mathbf{c}^{\mathrm{mix}}_{i}\mid\mathbf{Z}_{i-1},\mathbf{c}^{\mathrm{mix}}_{i-1})\,\|\,p_{\theta}(\mathbf{c}^{\mathrm{mix}}_{i}\mid\mathbf{c}^{\mathrm{mix}}_{<i})\big)\Big]$$

- 符号： $q\_\lambda$ 是由课程系数 $\lambda$ 参数化的**前向"腐蚀"过程**（即 ODE 部分积分 + 插值这套构造）； $\mathbf{C} = (\mathbf{c}^{\mathrm{mix}}\_1,\dots,\mathbf{c}^{\mathrm{mix}}\_S)$ 被当作辅助隐变量；不等式由 Jensen 不等式得到，再按因果结构分解（ $p\_\theta$ 逐步分解、 $q\_\lambda$ 满足一阶马尔可夫性）。
- 作用：证明 Stage 2 目标是在最大化**未腐蚀数据似然的一个下界**，而不是一个凭直觉设计的 trick。真正有用的是它的**推论**：第二项 KL 惩罚随注入方差 $\lambda^2\mathbb{E}[\|\mathbf{E}\_i\|^2]$ 增长，而训练早期 $\mathbb{E}[\|\mathbf{E}\_i\|^2]$ 极大（模型还在乱 rollout），此时若 $\lambda$ 取高值就会注入巨量方差、违反逐步 KL 惩罚、导致 ELBO 塌掉。**这就是 $\lambda$ 必须从 0 线性退火到 1 的理论理由**——不是调参经验，而是从界的紧致性推出来的。Table 2 底部 $\lambda$ 固定为 0.1/0.3/0.7 三档的结果（AbsRel 0.084/0.089/0.109，单调变差）与这个分析方向一致。

### 2.4 训练与推理细节

**损失：只有一项，而且不含任何几何监督**

总目标就是公式 (9)（Stage 1）与公式 (12)（Stage 2）的 flow matching 损失，**没有深度损失、没有点图损失、没有位姿损失、没有光度/重投影项**。这一点是本文与本仓库所有 3D 重建论文的根本差异：那些方法的损失都定义在几何输出上（深度 $L_1$ 、点图回归、位姿残差），本文的损失完全定义在 **latent 空间**，几何正确性靠冻结解码器"免费"继承。论文因此可以说「requires no ground-truth depth or point-cloud supervision」。

仓库实现印证了这一点但也留了个尾巴：`training_fm/loss.py` 里确实存在 `MultitaskLoss`（含 camera/depth/point/track 各项），配置 `default_kitti.yaml` 里也配了 `camera.weight: 5.0`、`depth.weight: 1.0`、`point: null`、`track: null`。但 `vggt/models/vggt.py` 的 `_forward_stage_1` / `_forward_stage_2` **返回的 `loss_dict` 只有 `loss_fm` 一项**，`loss_objective` 也就是 fm 损失。所以那套 MultitaskLoss 是从上游 VGGT 训练代码继承来的、在本文配置下**未被激活**的死代码。复现时别被 yaml 里的 loss 权重误导。

**训练配置（论文 §4 + 仓库配置，两者互补）**：

| 项 | 取值 | 来源 |
|---|---|---|
| 优化器 | AdamW，lr $2\times10^{-4}$ ，weight decay 0.05 | 论文 §4 与 `default_kitti.yaml` 一致 |
| 梯度裁剪 | $\ell_2$ norm 1.0，仅作用于 `fm` 模块 | 论文 §4 + `gradient_clip.configs.module_name: ["fm"]` |
| 硬件 | **1 张 RTX Pro 6000（96 GB）** | 论文 §4 |
| batch size | Stage 1 = 64，Stage 2 = 48 | 论文 §4 |
| chunk / stride | 初始 chunk 4，rollout stride 1 | 论文 §4 |
| flow transformer | $L\_d = 8$ double-stream + $L\_s = 8$ single-stream，latent dim 1024 不压缩 | 论文 §4 + 附录 0.B.1；仓库实测 `n_heads=16` |
| 位置编码 | 3D RoPE，加在「条件 latent + 预测 latent」的拼接序列上 | 附录 0.B.1 |
| LR schedule | warmup 0→5%（1e-6→2e-4）、plateau 5–90%、cosine decay 90–100%（→3e-5） | 仅见于仓库 yaml，论文未给 |
| epoch | Stage 1 = 60，Stage 2 = 30（Cityscapes 配置） | 仅见于仓库 yaml |
| 冻结列表 | `aggregator`、`camera_head`、`*point_head*`、`depth_head`、`*track_head*`——即**除 `fm` 外全冻** | `default_kitti.yaml` 的 `frozen_module_names` |
| EMA | 开启，decay 0.9999，仅对 `fm` 模块，且 `eval_with_ema: true` | 仓库 yaml；**论文完全未提**，但评测用 EMA 权重，这对复现数字有实质影响 |
| 精度 | bf16 AMP；`fm` 模块本身被 `.to(dtype=torch.bfloat16)` | yaml + `vggt.py` |

**训练数据规模**：Cityscapes 2,975 训练序列 / 500 验证序列（每序列 30 帧、16 FPS、原始 1024×2048，resize 短边后 center crop 到 224×448）；KITTI 143 训练序列 / 13 验证序列（10 FPS，原始 512×1382，center crop 到 224×448）；TartanAir 约 700k 帧，按 Gen3R 的划分随机 90/10 切分，center crop 到 280×280。**注意 KITTI 的 143 个训练序列是相当小的规模**，这是我对泛化性存疑的主要依据之一。

**两阶段 chunk 调度的具体机制（附录 0.B.3，这段很关键）**：

- **Stage 1（teacher forcing）**：采样长度 4 的 chunk，**前 2 帧当条件，预测后 2 帧**。所以「chunk size 4」实际是「2 条件 + 2 目标」，不是「预测 4 帧」。
- **Stage 2（flow forcing）**：用长度 5 的 chunk（如 [0,1,2,3,4]），分两步——先用真值 latent 帧 0、1 预测帧 2、3；再**把真值帧 1 与刚预测的帧 2 组合**作为条件去预测帧 3、4。
- **梯度只回传第二步**（原文：「gradients are backpropagated exclusively through this subsequent rollout stage」）。这个细节决定了 Stage 2 学到的究竟是什么——它专门优化「在被污染条件下的预测能力」，而不重复优化 Stage 1 已经学好的干净条件预测。
- 课程调度： $\lambda$ 随微调进程从 0 线性退火到 1。仓库里对应 `fm_mix_progress` 与 `fm_pred_weight`（默认 0.1）两个字段。

**推理 rollout 流程**：

1. 取最近 $k = 2$ 帧观测过 $\Phi_{\mathrm{enc}}$ 得条件。
2. 从 $\mathcal{N}(\mathbf{0},\mathbf{I})$ 采噪声，用 **Euler 求解器**积分 flow ODE 到 $\tau = 0$ ，得到预测 chunk。仓库 `sample_euler` 默认 `steps=20`（`vggt.py` 里 `fm_pred_steps=50` 但调用处该参数被注释掉，**实际生效 20 步**，这是我核到的又一处口径差异）。
3. 滑窗前进：条件换成刚生成的最近 $k$ 帧，重复第 2 步。推理保持 chunk-size-4 配置、stride 1。
4. 全部 chunk 生成完，与观测拼成 $\mathbf{z}^{\mathrm{full}}\_{1:T}$ ，**一次性**过 $\Phi\_{\mathrm{dec}}$ 与 3D 头出几何。

**rollout 长度与误差累积——论文给出了一个明确的甜点**：

4.3 的「How far into the future should we forecast?」（图 5，TartanAir）测的是「多预测一些未来，对当下几何估计是帮助还是伤害」。结论是**非单调**：视野延长初期几何变好（未来提供了互补的结构线索），**CD 在约第 7 帧取到最优**，再往后性能开始退化、几何出现畸变。所以：

- **可用 rollout 长度约为 7 帧**（TartanAir 协议下）。这与附录里「用前 7 帧重建的点云作为长程点云预测的评测目标」是对上的——评测协议本身就选在甜点上。
- **误差累积在这里的形式**：不是像素世界模型那种画面糊掉，而是 latent 漂出几何流形后解码出**结构扭曲**（论文用词 distortion）。累积路径很清楚：滑窗条件全部由预测构成 → 第 $i$ 步误差进入第 $i+1$ 步条件 → 无任何真值锚定可以纠正。flow forcing 只是让模型对这种污染更鲁棒，**并没有切断累积链**。
- 主表评测的视野其实都很短：KITTI 中期 600 ms（6 帧）、Cityscapes 中期 562.5 ms（9 帧）。**没有任何实验测到「几十帧以上」的 rollout**，所以本文对长程稳定性的证据是有限的。

## 3. 主要贡献

1. **提出 geometry world modeling 这个表述，并给出一个可跑的实例**：世界建模 = 几何状态演化，不是未来视频构建。具体实现是把冻结 GFM 的中间 latent 直接当世界状态，绕过 video VAE、绕过视频 backbone 适配。这个贡献的分量不在于技术难度，而在于它把「状态空间选择」这个此前靠直觉的决策变成了有对照实验支撑的判断（对照组：像素空间 Cosmos、DINO 语义 latent 的 DINO-Foresight、几何感知但仍在像素空间的 Aether/Gen3R）。
2. **$z$-prediction 参数化解决高维弱压缩 latent 上的 flow matching 崩溃**。这是被逼出来的技术贡献：不能降维（会破坏与冻结 3D 头的对齐），就只能换预测目标。图 2 给出了 SNR 与 PCA 两个维度的证据。这条经验**可迁移**——任何想在弱压缩基础模型特征上做生成的工作都会撞上同一个问题。
3. **两阶段 latent flow forcing 课程 + Sequential ELBO 分析**。用模型自己 ODE 的部分去噪中间态当结构化扰动，配 $\lambda$ 线性退火。理论侧证明这是在最大化未腐蚀似然的下界，并从 KL 项推出 $\lambda$ 必须退火（而非固定）的理由，Table 2 底部三档固定 $\lambda$ 的单调退化与之一致。
4. **「预测反哺当下」这条被论文轻描淡写但机制上很有意思的发现**：把预测的未来 chunk 与稀疏当下拼成完整轨迹再一起过冻结的**双向**解码器，等于为欠定的当下重建凭空造出多视图约束。TartanAir 短程 CD 0.9705 vs 直接 VGGT 1.0416。它把「感知」与「预测」的关系从单向变成双向。
5. **成本侧的可复现性**：0.43B 可训练参数、**1 张 96 GB GPU**、无需真值几何监督。对照 Cosmos 的千万级 GPU-hour 与 Gen3R 的 24×H20 数天，这条路径把「做世界模型」的门槛拉到了单卡学术组能承受的量级。这是论文自己强调的贡献，我认为也确实成立。

## 4. 实验与结果

| 维度 | 内容 |
|---|---|
| 数据集 | KITTI（深度预测）、Cityscapes（深度预测）、TartanAir（点图预测 + 长程分析 + 相机预测） |
| Baseline | 三类：**像素空间视频生成** Cosmos-4B/12B、VISTA(ft)；**latent 空间 2D 生成** DINO-Foresight；**几何感知生成** Aether、WVD、Gen3R。另加 **Copy-Last**（拿上一帧真值 RGB 过 VGGT 出深度）这个朴素基线 |
| 指标 | 深度：AbsRel↓、 δ1 ↑；点图：Acc↓/Comp↓/CD↓（Umeyama 相似变换对齐后 FPS 采 20k 点）；相机：ATE/RTE/RRE；效率：s/generated-frame、可训练参数量 |
| 主要结果 | KITTI 均值 AbsRel 0.065/0.098（短/中期）、 δ1 94.0/89.4，相对最强基线降 21%/15%；Cityscapes AbsRel 0.078/0.126、 δ1 93.8/87.3，提升至多 32%；TartanAir CD 2.8451（1-view）优于 Gen3R 最好设置 2.7809 之外的所有配置 |
| 消融 | (a) w/o Forcing（KITTI/Cityscapes/TartanAir 三处都有）；(b) $\lambda$ 固定 0.1/0.3/0.7 vs 线性退火；(c) $z$-pred vs $v$-pred（图 2，定性 + SNR）；(d) 预测视野长度扫描（图 5） |
| 失败案例 | 附录 0.D 承认：大规模异质数据上的可扩展性未验证；无外部条件（pose/action）导致可控性差。我另外读出：TartanAir 上 Comp 明显弱于 Gen3R；预测视野超过约 7 帧后几何出现畸变 |

### 4.1 效果与性能解析

**深度预测：领先幅度真实，但要看清它赢的是什么**

KITTI 均值 AbsRel 0.065/0.098、 δ1 94.0/89.4，相对 DINO-Foresight（0.082/0.115、91.6/85.1）分别降 21%/15%。这个领先我认为是可信的，理由是**它同时赢了三条不同技术路线**，而不是只赢一个对照组。但更值得解读的是**基线内部的排序**，那里的信息量比 VGGT-World 自己的数字大：

- **Cosmos-4B/12B（AbsRel 0.155/0.165 与 0.154/0.185）输给了 Copy-Last（0.137/0.144）**。Copy-Last 是「拿上一帧真值 RGB 过 VGGT 出深度」——一个完全不做预测的基线。一个 12B 的视频生成模型在几何指标上不如「假装时间没流动」，这是全文最有说服力的一条证据，而且它是**负面证据**，不受作者方法调优的影响。论文的归因是「scaling video generation without 3D priors prioritizes photometric realism over geometric consistency」，我认同。
- **Cosmos-12B 在中期反而比 4B 更差**（AbsRel 0.185 vs 0.165， δ1 71.5 vs 74.1）。放大规模不但没帮助，还可能有害。这进一步支持「问题在表示而不在容量」的立论。
- **Aether（0.096/0.124）虽注入几何监督但仍不及 DINO-Foresight（0.082/0.115）**，论文归因为它仍在像素空间。
- **DINO-Foresight 是最强基线，但它的强有条件**：论文指出其表现「is largely driven by fine-tuning on ground-truth depth」，且它的深度是 Depth Anything 的尺度（所以可视化外观都不一样）。VGGT-World **不用任何真值深度**就超过它——这才是这条对比真正的意义所在，光比 AbsRel 数字会漏掉这层。

Cityscapes（Table 2）的模式一致但更严峻：所有方法的短期→中期落差都更大，论文解释为该数据集的挑战不只是外推，还要**在连续自车运动与大幅透视变化下保持度量稳定的深度**。VGGT-World 0.078/0.126，最好提升 32%。

**重建能力有没有退化——这是本篇最该问的问题，答案是「没有，反而略好」**

改造有没有损害 VGGT 原本的能力？这里要先说清一件事：**VGGT 的权重一个都没改，所以"退化"在参数层面不可能发生**。真正的问题是「用预测 latent 替代/补充真实 latent 去驱动解码器，几何会不会变差」。Table 4（TartanAir 短程）直接回答：

| 指标 | VGGT（直接跑当下输入） | VGGT-World | 判读 |
|---|---|---|---|
| Acc ↓ | 0.8672 | 0.8764 | **略差**（+1.1%），基本打平 |
| Comp ↓ | 1.2159 | 1.0646 | **明显更好**（−12.4%） |
| CD ↓ | 1.0416 | 0.9705 | **更好**（−6.8%） |

解读：Acc 几乎不变说明**预测的 latent 没有污染已有几何的精度**；Comp 明显改善说明**想象的未来帧补全了当下看不到的区域**。这个 Acc/Comp 的非对称正好是 3D Joint Decoding 机制该有的指纹——它加的是覆盖，不是精度。所以「改造损害原能力」这个担心在短程上不成立，**但只在短程被验证过**（长程超过约 7 帧就退化，见图 5）。

**点图预测：领先不完整，别读成碾压**

Table 3（TartanAir）需要小心读。VGGT-World（1-view）Acc 1.1604 / Comp 4.5297 / CD 2.8451，对手最好的是 Gen3R 在 **text-free + pose-conditioned** 设置下的 3.0250/2.5367/2.7809：

- **Acc 上 VGGT-World 大幅领先**（1.16 vs 2.28–3.65，是全表最好的一档，好近 2 倍）。
- **Comp 上明显落后 Gen3R 的无 pose 配置**（4.53 vs 2.54 / 1.66）。
- **CD（两者均值）因此互有胜负**：1-view 下 Gen3R 2.7809 略优于 VGGT-World 2.8451；2-views 下 Gen3R 1.9734 明显优于 2.8451。

**所以「significantly outperforms」这个说法在点图任务上要打折**：论文原话限定在「pose/text-free setting」（即对手不给条件时），并承认「remaining competitive even when it is aided by explicit pose conditions」。这个措辞是准确的，但摘要里的「significantly outperforms the strongest baselines」实际只对**深度预测**成立。我的判断是这个 Acc 高 / Comp 低的 pattern 来自 $k=2$ 的极稀疏上下文——预测到的地方很准，预测不到的地方就是空的。论文没有讨论这个非对称。

另有一处需要标注：**VGGT-World 的 1-view 与 2-views 两列数字完全相同**（1.1604/4.5297/2.8451），w/o Forcing 变体也是（1.2200/5.0435/3.0818）。合理解释是该方法在这个协议下两种设置用同一套推理配置（上下文固定 chunk-size 4 / 2 帧条件），但**论文未解释，我未核到**。

**Forcing 课程的增益：小但方向一致，且在长程才显形**

- Cityscapes（Table 2）：w/o Forcing 0.079/0.131 → 完整 0.078/0.126， δ1 93.7/86.8 → 93.8/87.3。**短期几乎无差别（0.079→0.078），中期才拉开（0.131→0.126）**。这完全符合机制预期——flow forcing 治的是 rollout 累积误差，rollout 越长收益越大，短期只走一步 chunk 自然没差。
- TartanAir（Table 3）：1.2200/5.0435/3.0818 → 1.1604/4.5297/2.8451，三个指标一致改善约 5–10%，幅度大于 Cityscapes。
- $\lambda$ 固定档（Table 2 底部）：0.1 → 0.084/0.142、0.3 → 0.089/0.148、0.7 → 0.109/0.165，**单调变差且全都不如线性退火的 0.078/0.126**。论文的解释分两层：固定 $\lambda$ 让模型学到一个「固定且有偏的扰动分布」；而**固定大 $\lambda$ （如 0.7）会引起对 Stage-1 分布的灾难性遗忘**。注意 $\lambda=0.1$ （0.084）甚至不如完全不用 forcing（0.079）在短期上的表现——说明错误注入这件事**做错了比不做更糟**，退火调度不是可选优化而是必要条件。

**效率：这是本文最干净的一组对照**

![效率对照：(a) 归一化推理延迟——Cosmos 9.50 s/frame、Gen3R 6.90、本文 1.90，即 5.0× / 3.6× 加速；(b) 参数足迹——Cosmos 可训练 12.0B、Gen3R 可训练 8.8B（DiT+adapter）、本文可训练 0.4B（冻结 1.2B VGGT），即 27.7× / 20.3× 更少（来源：arXiv 2603.12655, Fig. 7）](../../assets/3d-reconstruction/2026-vggt-world/efficiency.png)

- **延迟口径是「每生成帧秒数」（归一化后的）**，论文明确说这样做是因为各方法的输入与 rollout 视野不同，需要一个 scale-invariant 的比较。1.90 vs 9.50（Cosmos-12B）vs 6.90（Gen3R）。
- **参数足迹是「可训练 vs 冻结」的拆分**，不是总参数量：本文 0.43B 可训练 + 1.2B 冻结（VGGT）；Cosmos-12B 是 12.0B 全部可训练；Gen3R 是 8.8B 可训练（2.7B DiT + geometry adapter）+ 1.3B 冻结（VGGT + VAE）。所以「20–28× fewer」说的是**训练成本**而非推理成本。
- **值得注意的是 1.90 s/frame 并不快**（绝对意义上）。它是「比同类视频世界模型快 3.6–5 倍」，不是实时。对照本仓库流式重建线的 R³ 20+ FPS、WinT3R 17 FPS，差了两个数量级——因为那些是**判别式单次前向**，而这里每个 chunk 要跑 20 步 Euler ODE。**这两组数字绝对不能互相引用**。

**可比性说明（读上面任何数字前先读这段）**

- **论文内可比**：Table 1 / Table 2 同表内各行（同数据集、同短/中期协议、同 crop 224×448）；Table 3 同表内各行（同 Umeyama 对齐 + FPS 20k 点协议）；消融各档（同模型只换一个变量）。
- **不可直接比的**：
  - **DINO-Foresight 的深度在 Depth Anything 尺度上**，与 VGGT 尺度不同（论文在 Fig. 3/8 的图注专门说明可视化外观因此不同）。AbsRel 是尺度相对指标所以尚可比，但**可视化图不能对照着看**。
  - **Gen3R 的不同 condition 行之间不可混用**：text-free/pose-free、text+pose-free、text+pose 三种设置差异巨大（CD 从 2.78 到 5.75）。引用「Gen3R 的成绩」必须指明哪一行。
  - **KITTI 与 Cityscapes 是两套独立训练的 checkpoint**（`default_kitti.yaml` / `default_cityscapes.yaml`），**没有跨数据集泛化的证据**。不能说「VGGT-World 在驾驶场景上如何」，只能说「在各自数据集上训练后如何」。
  - **短期与中期用的也可能是不同 checkpoint**：Cityscapes 有独立的 `default_cityscapes_stage2.yaml`（mid-sequence, stage 2 autoregressive roll-out）。所以「短期 0.078 / 中期 0.126」很可能来自两个权重，不是一个模型的两个读数。
  - **本文的 s/frame 与判别式重建方法的 FPS 不可比**（见上）。
- **我未能核到的部分**：图 2 的 SNR 定义；Table 3 中 1-view/2-views 数字相同的原因；损失究竟按公式 (9) 的 $1/(1-\tau)$ 加权口径还是公式 (12) 的裸 MSE 口径（仓库实现偏向前者，论文两处写法不一致）；Euler 采样步数（论文未给，仓库默认 20 而 `fm_pred_steps=50` 被注释掉）；EMA 对主表数字的贡献（论文完全未提 EMA，但仓库 `eval_with_ema: true`）。

## 5. 局限

**论文明确承认（附录 0.D）**：

- **大规模异质数据上的可扩展性未建立**。原话「its scalability to large, highly heterogeneous datasets is yet to be fully established, requiring further validation of long-term generalization」。当前每个数据集单独训练，跨域泛化零证据。
- **可控性差是设计选择的代价**。为保持简洁刻意不用外部监督（真值深度/位姿），但「this minimal conditioning limits the degree of precise control over the generation process」。走向完全可控的世界建模必须引入显式条件信号。
- 论文自我定位为「an early attempt」，这个措辞是诚实的。

**我推断的风险**：

- **「世界模型」名不副实的那一半：没有动作**。世界模型的核心用途是回答反事实问题（「若我这样动，世界会怎样」），这需要 action 条件。本文只有状态与转移，动作维度是空的，实际能力是**无条件的几何视频延拓**。对下游 planning 的价值因此受限——你不能用它来评估候选动作。
- **rollout 视野实测上限约 7 帧**。图 5 显示 CD 在约第 7 帧最优、之后退化并出现几何畸变。主表最长评测也只到 9 帧（562.5 ms）。**误差累积链没有被切断**：滑窗条件全部由预测构成，无真值锚定、无闭环、无重定位机制，flow forcing 只提升了鲁棒性而非消除累积。这与 [R³](2026-r3.md) 的局限同构（相对边逐段相乘也会累积），但本文更严重，因为它连真实观测都没有。
- **冻结 backbone 是天花板**。几何质量的上限完全由 VGGT 决定。VGGT 分布外的场景（极端光照、非常规相机、水下/医学等）无法通过本文的训练改善——你只能换 backbone 重训 flow transformer。反过来说这也是好事：GFM 进步能直接继承（换 $\pi^3$ / DA3 / MoGe-3 理论上都可以）。
- **第 4 层这个约束把方法钉死在特定 backbone 结构上**。选层的理由是 VGGT 的 3D 头消费层 {4,11,17,23}。换一个多尺度契约不同的 GFM，「最早可解码层」在哪需要重新确定，且**如果某个 GFM 的头只消费深层特征，这套方法直接不成立**。可迁移性没有论文声称的那么自然。
- **点图任务上 Comp 明显弱**（4.53 vs Gen3R 1.66–2.54）。 $k=2$ 的稀疏上下文使得未覆盖区域无法补全。对需要完整场景重建的下游（如导航地图）这是硬伤。
- **随机性未被评估**。转移函数是生成式的（从噪声采样），意味着同一条件可以采出不同未来。但论文**所有实验都只报单次采样的点估计**，没有多次采样的方差、没有多样性度量、也没有「多个采样里最好的一个」这类分析。对一个生成式世界模型来说这是个明显的空缺——我们不知道 0.065 的 AbsRel 是稳定的还是运气好的一次。
- **动态物体的处理未被单独考察**。KITTI/Cityscapes 都含运动车辆行人，图 1 也拿「骑车人被错位」当反例，但论文没有任何针对动态区域的分解评测。全局 AbsRel 里动态物体只占少数像素，很容易被静态背景的良好表现掩盖。
- **两处论文与实现的口径差异需要注意**：损失是否带 $1/(1-\tau)$ 加权（公式 (9) 与 (12) 自相矛盾，仓库偏向 (9)）；EMA 在论文中完全未提但仓库 `eval_with_ema: true`。这两处都直接影响能否复现主表数字。

**工程落地风险**：

- **1.90 s/frame 不是实时**。任何需要闭环控制的场景（自动驾驶、机器人）都用不了当前实现。加速空间在于减少 Euler 步数（现在 20 步）或做蒸馏，但论文未做这方面探索。
- **每个数据集要单独训一个 checkpoint**，且短/中期可能还是不同权重。部署时的模型管理成本比看起来高。
- **训练代码缺 `data` 包**（详见第 7 节），开箱不可跑。

**许可证 / 数据风险**：

- 仓库直接沿用上游 **VGGT 的 LICENSE.txt**，这是 Meta 的「VGGT License / Research Materials」协议——**不是 OSI 认证的开源许可**，受 Acceptable Use Policy 约束、须随分发附带协议副本、受 Trade Control Laws 约束。README 说新增代码「subject to the same license unless otherwise noted」。**商用前必须逐条读这份协议，不能按 Apache/MIT 的心态处理。**
- 权重托管在 **OneDrive** 而非 HuggingFace/模型仓库。这是个持久性风险——个人网盘链接失效的概率远高于 HF repo，且没有版本管理、没有下载校验。建议下到即备份。
- 数据侧风险较低：KITTI / Cityscapes / TartanAir 都是标准学术数据集，各自的注册与非商用条款照常适用（Cityscapes 需注册并同意其非商用研究条款）。

## 方法谱系

- 基于：[VGGT](2025-vggt.md)（**全冻结**复用：第 0–4 层当几何编码器、第 5–47 层 + camera/depth/point 三个头当解码器；仓库代码也直接 fork 自 facebookresearch/vggt，连许可证一起继承）
- 架构借用（非本仓库论文）：**FLUX** 的 double-stream / single-stream transformer 块与 adaLN 时间注入（仓库 `vggt/models/flux_modules/` 是 FLUX 代码的移植）；**JiT** 与 **Rectified Flow** 的 flow matching 框架；**DINO-Foresight** 的数据组织与短/中期评测协议（仓库 README 直接指向它做数据准备）
- 同代对照（3D 重建线，流式/因果消费观测）：[StreamVGGT](2025-streamvggt.md)、[STream3R](2025-stream3r.md)、[CUT3R](2025-cut3r.md)、[TTT3R](2025-ttt3r.md)、[WinT3R](2025-wint3r.md)、[R³](2026-r3.md)
- 同代对照（world-models 方向，像素/隐空间生成）：[X-Foresight](../world-models/2026-x-foresight.md)、[X-Mind](../world-models/2026-x-mind.md)、[X-World](../world-models/2026-x-world.md)、[Xiaomi Auto World Model](../world-models/2026-xiaomi-auto-world-model.md)、[DreamZero](../world-models/2026-dreamzero.md)
- 直接竞争基线（非本仓库论文）：Cosmos-4B/12B（像素空间）、VISTA、DINO-Foresight（DINO latent）、Aether / WVD / Gen3R（几何感知但仍在像素空间）

<!--SECTION:6-->

## 6. 与相似方法对比

本篇是本仓库两条线的桥接节点，所以要做两侧对照。两侧各有一句总纲：对 3D 重建线，差别是**消费观测 vs 生成观测**；对 world-models 方向，差别是**在几何空间预测 vs 在像素/隐空间预测**。

### 6.1 对 3D 重建线：消费观测 vs 生成观测

| 方法 | 时序机制 | 处理的是哪些帧 | backbone 是否被改 | 上下文/内存 | 与 VGGT-World 的核心差异 |
|---|---|---|---|---|---|
| **VGGT-World** | chunk 级自回归 flow ODE（外挂） | **未观测的未来帧** | **完全不改**（全冻结，双向性保留） | 固定滑窗 $k=2$ ，常数内存 | — |
| [VGGT](2025-vggt.md) | 无（一次性双向） | 已观测全部帧 | — | 全上下文，长序列 OOM | 是本文的 backbone；纯观测型，无时序预测能力 |
| [StreamVGGT](2025-streamvggt.md) | 因果注意力 + KV cache，双向 VGGT 蒸馏 | 已观测帧，逐帧到达 | **改**（双向 → 因果） | KV cache 单调增长 | 改 backbone 换因果**消费**；VGGT-World 不改 backbone、外挂**生成** |
| [STream3R](2025-stream3r.md) | decoder-only 因果 Transformer | 已观测帧，逐帧到达 | **重构** | 因果上下文 | 同上；且它是判别式单次前向，无采样过程 |
| [CUT3R](2025-cut3r.md) | 循环持久状态 | 已观测帧流 | 重构为循环 | 隐状态（需学会不遗忘） | 隐状态是为**累积已见几何**，VGGT-World 的 latent 是为**外推未见几何** |
| [TTT3R](2025-ttt3r.md) | 测试时训练更新状态 | 已观测帧流 | 在 CUT3R 上加 TTT | 隐状态 | 都在测试时做优化，但 TTT3R 优化的是「如何更好记住过去」，本文优化的是「如何采样出未来」 |
| [WinT3R](2025-wint3r.md) | 滑动窗口 + camera token 池 | 已观测帧 | 改 | 滑窗 + 全局池 | **都用滑窗，但滑的东西不同**：WinT3R 滑真实观测帧、本文滑自己生成的 latent |
| [R³](2026-r3.md) | frame-causal attention + keyframe bank | 已观测帧流 | 冻结 DA3 大部分 + 薄控制层 | 有界 keyframe bank | **最接近的方法论亲戚**（都是"冻结 GFM + 加薄层"），但 R³ 换的是**位姿监督目标**，本文加的是**时间维生成器**；两者正交、可叠加 |

**三条最值得记住的差异**：

- **消费 vs 生成，是任务定义层面的区别，不是程度差别**。流式重建那一线（StreamVGGT / STream3R / CUT3R / TTT3R / WinT3R / R³）解决的全是同一类问题：**帧陆续到达时，如何因果地、在有界内存下、把已经看到的东西装配成一致的几何**。它们的输入永远是真实像素，输出是对**已观测内容**的几何解释；误差来源是估计误差与漂移。VGGT-World 的输入在 rollout 第二步之后**就没有真实像素了**，它输出的是对**从未观测内容**的几何猜测；误差来源是外推误差与分布漂移。这决定了两者的评测指标都不一样：那一线比 ATE / Acc / Comp（重建质量），本文比 AbsRel / δ1 在**未来帧**上的值（预测质量）。**把 VGGT-World 放进流式重建的排行榜里是范畴错误。**
- **改 backbone 还是不改，直接决定了「预测能否反哺当下」**。StreamVGGT 与 STream3R 为了因果消费把 VGGT 的双向注意力改掉了，代价是未来 token 无法影响过去 token。VGGT-World 把因果性外置、backbone 保持双向，于是 §2.3 公式 (3)(4) 的 3D Joint Decoding 才能成立——预测的未来与观测的当下一起过双向解码器，未来反过来加固当下（Table 4 的 CD 0.9705 < 1.0416）。**这个红利是「不动 backbone」这个选择的隐性收益**，那一线拿不到。
- **和 R³ 的关系最值得展开，因为它们是同一套工程哲学的两个正交应用**。两篇都是「冻结一个 GFM，只训一个薄层」：R³ 冻 DA3、训 110M 的成对位姿头 + 置信度；本文冻 VGGT、训 0.43B 的 flow transformer。但作用维度完全不同——R³ 改的是**空间维的监督目标**（绝对位姿 → 相对边 + 置信度），本文加的是**时间维的生成能力**（观测 → 未观测）。理论上可以叠加：用 R³ 式的相对参数化处理长序列漂移，再挂本文的 flow transformer 做未来外推。**这是我认为本仓库这两篇合起来指出的最有意思的空白点。**

### 6.2 对 world-models 方向：几何空间预测 vs 像素/隐空间预测

| 方法 | 预测发生在哪个空间 | latent 维度/形态 | 条件信号 | 是否需要重建外观 | 误差如何暴露 |
|---|---|---|---|---|---|
| **VGGT-World** | **冻结 GFM 几何 latent** | $N\times 1024$ ，弱压缩 | **仅历史状态**（无 pose / action / text） | **完全不需要**（无 VAE、不出图） | 直接体现为深度/点云误差，无处藏匿 |
| [X-Foresight](../world-models/2026-x-foresight.md) | 视觉 latent + 动作空间联合 | 视频 latent + 轨迹 | 动作、多相机 | 需要（diffusion vision renderer 图） | 视觉似真性与几何正确性解耦，需另设指标 |
| [X-Mind](../world-models/2026-x-mind.md) | **BEV sketch 抽象空间**（DC-AE 压到 96 token） | 极度压缩的抽象表示 | 驾驶先验、规划目标 | 不需要出 RGB，但也不出度量几何 | 抽象表示的误差与几何误差无直接映射 |
| [X-World](../world-models/2026-x-world.md) | 像素空间多相机视频 | 视频 latent | **动作条件、可控生成** | 需要 | 靠 FID/FVD 等生成指标 + 闭环评测 |
| [Xiaomi Auto World Model](../world-models/2026-xiaomi-auto-world-model.md) | **重建（3DGS）+ 生成（视频）联合** | 3D Gaussian + 视频 latent | 稀疏场景 query、重建条件 | 需要（NVS 与视频生成都要出图） | 几何有 3DGS 侧的显式表示，但生成侧仍在像素空间 |
| [DreamZero](../world-models/2026-dreamzero.md) | 视频扩散 latent（世界-动作模型） | 视频 latent | **语言 + 动作**（零样本策略） | 需要 | 靠任务成功率（下游策略指标） |

**这个差别带来什么——三个具体后果**：

- **可度量性：几何空间的预测误差是直接可读的，像素空间的不是**。这是 VGGT-World 最实在的优势。在像素/隐空间做预测，要评估「几何对对」必须外挂一个几何估计器（本文的基线们就是这么被评的：生成未来帧 → 送 VGGT → 算深度 → 比 AbsRel），这条链上的误差归因是混淆的——分不清是世界模型预测错了还是几何估计器解读错了。VGGT-World 的状态本身就是几何，一条 decode 就出指标。**Table 1 里 Cosmos-12B 输给 Copy-Last 这个反直觉结果，正是「像素空间的优化目标与几何目标错位」的量化体现**：视频生成模型在自己的目标（似真性）上无疑很强，但那个目标不惩罚几何错误。
- **可控性：这一侧是 VGGT-World 明显弱于 world-models 方向的地方，必须诚实说清**。X-World 主打 action-conditioned 可控生成与反事实 rollout、X-Mind 用规划目标条件化 BEV sketch、X-Foresight 联合预测视觉与动作、DreamZero 用语言 + 动作条件做零样本策略——**它们都有动作维度，VGGT-World 没有**（论文把 pose/action 条件明确列为 future work）。所以在「世界模型」这个词的完整含义下，本文只交付了 foresight（预见），没交付 controllability（可控）。想用它做 planning 目前不行：你没法问它「如果我左转会怎样」。这不是实现缺陷，是当前版本的能力边界。
- **误差累积的形式不同，且几何空间的形式更不宽容**。像素空间世界模型 rollout 崩坏时是渐进的、有中间态的：画面先变糊、细节先丢失，物体位置慢慢飘——人眼能看出退化程度，且「糊但大体对」在很多下游里还能用。几何 latent 崩坏的形式是**漂出流形**：论文的描述是「rapidly pushing the rollout trajectory off the true geometry manifold」，注意 rapidly 这个词。一旦漂出，解码出的深度图可能表面上还像深度图（平滑、有层次感），但度量值已经系统性错了——**没有中间态，也没有视觉警报**。这就是为什么本文必须专门设计 flow forcing 课程（而不是像视频世界模型那样靠加噪或直接自回归训练就能凑合），也是为什么图 5 显示超过约 7 帧就退化。另外还有一个放大项：latent 误差要经 43 层 $\Phi_{\mathrm{dec}}$ 与 3D 头传播，论文明确说会被「further amplified」。
- **另一个维度的对比（成本）**：本文 0.43B 可训练 / 单卡 96 GB，而 world-models 方向那几篇基本都是工业规模（XPeng、小米的车厂体量，多卡集群 + 内部数据）。这一侧本文有明显优势，但也要注意**这个优势部分来自任务更窄**：不出 RGB、不做多相机、不做闭环仿真，自然便宜。

**一句话判断**：VGGT-World 与 world-models 方向那几篇不是替代关系而是**互补的两半**——它证明了「几何 latent 是个好的状态空间」，那几篇证明了「动作条件与可控性是世界模型的实际价值来源」。两者拼起来（几何 latent 上做 action-conditioned 预测）才是完整的形态，而这正是论文自己写在 future work 里的方向。

## 7. 复现判断

> **开源核查记录（2026-07-31）**：论文正文、脚注、摘要页**均未提供代码链接**——这是骨架最初记 `open_source: false` 的原因，那个判断在「按论文找」的范围内是正确的。复核时改用 GitHub 检索找到两个同名仓库：`SimonSun0810/VGGT-World`（2026-03-13 建库，与论文提交同日；README 作者列表、BibTeX、arXiv badge 均与论文一致；36 stars）与 `PANshuyi/VGGT-World`（2026-07-14 建库，README 里的 clone 命令仍指向 SimonSun0810，且多出 `bench2drive/`、`VGGT_WORLD_JOINT_FINETUNE_NOTES.md`、vkitti stereo dataset 等文件）。**判定前者为官方仓库、后者为下游二次开发**。

- Git 地址：<https://github.com/SimonSun0810/VGGT-World>
- **是否开源：是**。2026-03-13 创建，最后推送 2026-07-13。
- **仓库里实际有什么**（逐项核实，不是看 README 声称）：
  - `training_fm/`：**完整训练器**。`trainer.py`（47 KB）、`launch.py`、`loss.py`（30 KB）、`train_utils/`（checkpoint / distributed / freeze / gradient_clip / optimizer / normalization / tb_writer 等 11 个模块），以及 4 套配置 `default_kitti.yaml` / `default_cityscapes.yaml` / `default_cityscapes_stage2.yaml` / `default_dataset.yaml`。**Stage 1 与 Stage 2 都有**。
  - `eval/`：**4 个评测脚本**，正好对应主表的四个格子——`kitti_val_short.py`、`kitti_val_mid.py`、`cityscapes_val_short.py`、`cityscapes_val_mid.py`。这一点比 [R³](2026-r3.md)（评测代码至今未发）好。
  - `demo/kitti_demo.py` + 预处理好的 4 帧样本（224×448，与评测同 crop）+ 真值深度可视化。开箱能跑的最小闭环。
  - `vggt/models/fm.py`（17.9 KB）：**核心方法实现**，`Flowmatching` 类含 `forward` / `loss_rectified_multilayer` / `sample_euler`。`vggt/models/vggt.py` 含 `_forward_stage_1` / `_forward_stage_2` 两条训练路径。`vggt/models/flux_modules/`（约 90 KB）是 FLUX transformer 块的移植。
  - 完整的 VGGT 本体代码（heads / layers / aggregator / utils），fork 自上游。
  - **不是空壳 README**，是实打实可读的实现。
- **但有一处硬缺口**：所有 yaml 里的 `_target_` 指向 `data.dynamic_dataloader.DynamicTorchDataset`、`data.composed_dataset.ComposedDataset`、`data.datasets.kitti.kittiDataset`，而**仓库里没有 `data/` 目录**（我逐个 curl 验证过 404）。上游 `facebookresearch/vggt` 的 `training/data/` 有 `dynamic_dataloader.py` 与 `composed_dataset.py`（可搬），但**没有 KITTI / Cityscapes 的 loader**（404）。所以想跑训练必须**自己写这两个 dataset 类**（按 README 给的目录布局与 224×448 crop 协议），不算难但也不是零工作量。**推理与评测不受影响**（`eval/` 脚本直接吃 `--kitti_root` / `--cityscapes_dir`，不走这套 dataloader）。
- 权重可用性：**有，但托管在 OneDrive**（README 给链接），PyTorch dict 含 `model` key，对应三套配置。**不是 HuggingFace**——无版本管理、无校验、链接持久性风险高，下到手请立即备份。
- 数据可获得性：KITTI（需 `image_02/data/*.png` + `proj_depth/groundtruth` 用于评测）、Cityscapes（必须用 **leftImg8bit_sequence** 视频序列，不是单帧 leftImg8bit——这是个容易踩的坑）、TartanAir。README 指向 [DINO-Foresight](https://github.com/Sta8is/DINO-Foresight) 的组织方式，并另给一个 OneDrive 预处理包。数据准备成本低于 R³ 那种 15 数据集的量级。
- **许可证：最需要注意的一项**。仓库**没有自己的开源许可证**，直接保留上游 VGGT 的 `LICENSE.txt`，即 Meta 的 **VGGT License（v1, 2025-07-29）/「Research Materials」协议**。要点：非独占、全球、不可转让、免版税的**有限**许可；受 **Acceptable Use Policy** 约束（作为协议一部分并入）；再分发必须附带本协议副本并让第三方同其约束；须遵守包括 Trade Control Laws 在内的法规；Meta 可单方面修改协议。README 补一句「新增代码同此许可，除另有说明」。**结论：这不是 OSI 开源许可，按 Apache/MIT 的心态直接商用是有风险的，商用前必须逐条读原文并做法务评估。** 我在协议里没有检索到显式的 "non-commercial" 字样，但它也**不是**授予商用权利的许可——它是「研究材料」型协议，**具体商用可行性我未核到，不下结论**。
- 预计环境成本：**训练 1 张 96 GB GPU 即可**（论文用 RTX Pro 6000；Stage 1 batch 64 / Stage 2 batch 48，bf16 AMP）。这是本仓库记录过的世界模型类论文里门槛最低的一档。推理单卡即可，但 1.90 s/frame 不快（20 步 Euler ODE）。
- **复现难度评估**：**demo/推理 = 低**（有权重有脚本有样本）；**评测复现主表 = 中低**（脚本齐全，主要成本在数据准备；但注意 EMA 与采样步数的口径问题）；**训练复现 = 中**（要自己补 2 个 dataset 类，其余齐全）；**逐位复现论文数字 = 中高**（EMA 论文未提、损失加权口径论文自相矛盾、采样步数论文未给，这三处都可能造成偏差）。
- 还需要补什么：(a) `data/datasets/kitti.py` 与 `data/datasets/cityscapes.py` 两个 loader（自写，可参考上游 vggt 的 base dataset 风格）；(b) 从上游 vggt 搬 `training/data/dynamic_dataloader.py` 与 `composed_dataset.py`；(c) VGGT-1B 预训练权重（作为冻结 backbone，从 facebookresearch/vggt 取）；(d) `resume_checkpoint_path` 指向的 init checkpoint 语义需确认（README 写 Stage 1 需要 `/path/to/init.pt`，我未核到它指的是纯 VGGT 权重还是别的）；(e) TartanAir 的训练/评测脚本——**仓库 `eval/` 只有 KITTI 与 Cityscapes，Table 3/4/5 的 TartanAir 实验没有对应脚本**（这是第二个缺口，比 data 包那个更难补，因为点云评测协议要自己按论文描述重建：Umeyama 对齐 + FPS 20k 点）。
- 最小复现路径：
  1. 装环境（Python 3.10+，CUDA 12.8 测过），下 OneDrive 的 `kitti_checkpoint.pt`，跑 `python demo/kitti_demo.py --ckpt ...`。它用 bundled 的 4 帧：frame1/frame2 当条件、frame3/frame4 当解码上下文，输出 `pred_depth_frame3/4.png` 与 `vggt_depth_frame3/4.png` 两组对照。**这一步能同时验证「预测链通」与「预测 vs VGGT 基线」，性价比最高。**
  2. 准备 KITTI（含 `val_depth`），跑 `eval/kitti_val_short.py` 与 `kitti_val_mid.py`，看能否复现 AbsRel 0.065 / 0.098。**若数字对不，第一顺位怀疑 EMA 与 Euler 步数**（论文未给，仓库默认 `eval_with_ema: true` 与 20 步）。
  3. 自己做一次「rollout 长度扫描」：把 stride 1 的滑窗一路往后推，记录 AbsRel/CD 随视野的曲线，找自己环境下的甜点。论文图 5 在 TartanAir 上给的是约 7 帧，值得在 KITTI 上独立验一次——**这是论文没做的实验，且不需要训练**。
  4. 验证「预测反哺当下」：同一段视频分别跑「只给 2 帧的 VGGT」与「2 帧 + 预测未来一起解码」，比 Acc/Comp/CD。Table 4 声称 Comp 改善 12%，这条最值得独立确认，因为它是本文最有意思也最容易被质疑的结论。
  5. **消融 $z$-pred vs $v$-pred**：`fm.py` 的 `loss_rectified_multilayer` 里改一行（不做 `x_hat → v_hat` 的换算、直接让网络出 $v$ ）就能得到 $v$ -pred 版本，训几千步对比 SNR 与 PCA。这是复现图 2、也是检验本文核心技术论断最直接的实验。
  6. 若要完整训练：先补 dataset 类，用 `default_kitti.yaml` 跑 Stage 1（60 epoch），再用 stage2 配置微调（30 epoch），注意 $\lambda$ 的线性退火对应 `fm_mix_progress` 字段。
- **是否值得复现：值得，且切入成本低**。三条理由：(a) 单卡可训，是当前世界模型方向少见的可复现门槛；(b) 训练 + 评测 + demo + 权重齐全，缺口明确且都可补；(c) 核心技术论断（ $z$ -pred 优于 $v$ -pred、几何 latent 优于像素 latent）都是**可以用小实验独立检验**的，不需要复现全部指标就能得到有价值的结论。但**不要把复现目标定为逐位对上论文数字**——EMA、损失加权口径、采样步数三处未明会让这个目标很贵。TartanAir 那部分实验（Table 3/4/5、图 5）**缺评测脚本，优先级建议放最后**。

## 8. 后续动作

- [x] 创建 VGGT-World 单篇分析
- [x] 复核开源状态（论文无链接 → GitHub 检索到官方仓库，frontmatter 已从 `false` 改为 `true`）
- [ ] 建 `comparisons/` 跨方向对比文档：**「几何空间 vs 像素/隐空间的世界建模」**，把本篇与 world-models 方向的 X-World / X-Mind / X-Foresight / Xiaomi Auto World Model 同表。这是本仓库目前唯一跨这两条线的节点，值得单独立一篇对比
- [ ] 另建或扩充 `comparisons/3d-reconstruction/` 下的流式重建对比，把「消费观测（StreamVGGT / STream3R / CUT3R / TTT3R / WinT3R / R³）vs 生成观测（本篇）」这条轴写进去
- [ ] 在 `learning/` 补一节 **flow matching / rectified flow**（含 $v$ -pred vs $x$ / $z$ -pred 的参数化差异），当前 `learning/` 无此锚点，本篇与后续所有生成式方法都会依赖它；补完后回填本篇 frontmatter 的 `prerequisites`
- [ ] 跟踪三件事：(a) 作者是否补 `data/` 包与 TartanAir 评测脚本；(b) 是否发布 action/pose 条件版本（论文 future work 明确在做）；(c) 权重是否迁到 HuggingFace（OneDrive 链接有失效风险）
- [ ] 若做复现，创建 `reproductions/3d-reconstruction/vggt-world/README.md`，优先做第 7 节最小路径的第 3、4、5 步（都不需要完整训练，且能补上论文未给的证据）
- [ ] 评估「R³ 式相对参数化 + 本篇几何 latent 自回归」叠加的可行性（见 §6.1 第三条），这是两篇合起来指向的空白点

<!--SECTION:Sources-->

## Sources

- Paper: <https://arxiv.org/abs/2603.12655>
- PDF: <https://arxiv.org/pdf/2603.12655>
- arXiv HTML v1: <https://arxiv.org/html/2603.12655v1>
- GitHub（官方）: <https://github.com/SimonSun0810/VGGT-World>
- README: <https://raw.githubusercontent.com/SimonSun0810/VGGT-World/main/README.md>
- 许可证（上游 VGGT License）: <https://raw.githubusercontent.com/SimonSun0810/VGGT-World/main/LICENSE.txt>
- 核心实现 `fm.py`: <https://raw.githubusercontent.com/SimonSun0810/VGGT-World/main/vggt/models/fm.py>
- 模型装配 `vggt.py`: <https://raw.githubusercontent.com/SimonSun0810/VGGT-World/main/vggt/models/vggt.py>
- 训练配置 `default_kitti.yaml`: <https://raw.githubusercontent.com/SimonSun0810/VGGT-World/main/training_fm/config/default_kitti.yaml>
- 下游二次开发 fork（非官方）: <https://github.com/PANshuyi/VGGT-World>
- 数据组织参考 DINO-Foresight: <https://github.com/Sta8is/DINO-Foresight>
- 冻结 backbone 上游 VGGT: <https://github.com/facebookresearch/vggt>
