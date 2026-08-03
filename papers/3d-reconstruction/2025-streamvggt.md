---
type: paper-analysis
title: "Streaming 4D Visual Geometry Transformer"
short_name: "StreamVGGT"
year: 2025
venue: "arXiv"
arxiv: "2507.11539v2"
paper_url: "https://arxiv.org/abs/2507.11539"
pdf_url: "https://arxiv.org/pdf/2507.11539"
code: "https://github.com/wzzheng/StreamVGGT"
github: "https://github.com/wzzheng/StreamVGGT"
open_source: true
license: "CC BY-NC-SA 4.0（LICENSE.txt 正文为 Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International，版权行写 StreamVGT 2025–present）；HuggingFace 权重标 cc-by-nc-4.0。整链非商用"
training_open_source: "true"  # src/train.py（DistillLoss 蒸馏训练）+ src/finetune.py（微调 VGGT）+ config/train.yaml / finetune.yaml + datasets_preprocess/ 全量预处理脚本 + src/eval/ 四套评测（monodepth / video_depth / mv_recon / pose_evaluation）均已公开
weights_availability: "开放非 gated：HuggingFace lch01/StreamVGGT（checkpoints.pth + model.safetensors，cc-by-nc-4.0，2025-07-23 最后更新）；另有清华云盘镜像。教师权重需另下 facebook/VGGT-1B 的 model.pt"
data_availability: "14 个公开学术数据集，仓库不分发数据；训练数据按 CUT3R 预处理流程处理，评测数据按 MonST3R / Spann3R 流程准备"
oss_last_checked: 2026-07-31
direction: [3d-reconstruction]
method_family: [streaming-3d-reconstruction, causal-attention, feed-forward-3d-reconstruction, kv-cache]
tasks: [point-cloud-reconstruction, camera-pose-estimation, online-streaming-reconstruction, video-depth-estimation]
datasets: [7-Scenes, NRGBD, ETH3D, TUM-dynamics, Sintel, Bonn, KITTI, NYU-v2, ScanNet, CO3Dv2, BlendedMVS, ARKitScenes, MegaDepth, WildRGB-D, HyperSim, OmniObject3D, MVS-Synth, PointOdyssey, Virtual-KITTI-2, Spring, Waymo, ScanNet++]
metrics: [Acc, Comp, NC, abs-rel, "delta<1.25", ATE, RPE-T, RPE-R, inference-latency, peak-memory]
status: analyzed
reproduction: none
confidence: medium-high
landmark: false
org: [Tsinghua University]
key_idea: "把 VGGT 的双向全局注意力改成时序因果注意力 + KV cache 隐式记忆，并用双向 VGGT 当教师蒸馏补回丢掉的未来帧信息，实现流式 4D 几何重建"
builds_on: [2025-vggt]
prerequisites: [basics-deep-learning#attention, basics-3d-geometry#point-map, basics-3d-geometry#scale-ambiguity]
updated: 2026-07-31
---

# Streaming 4D Visual Geometry Transformer (StreamVGGT)

> ⚠️ **勿与 STream3R 混淆**：本篇 StreamVGGT = arXiv 2507.11539；本仓库另有 [STream3R](2025-stream3r.md) = arXiv 2508.10893，是不同论文。见第 6 节。

<!--SECTION:前置知识-->

## 前置知识

- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 这篇论文全部的技术含量都在「把 attention mask 从双向换成因果」这一件事上。必须先分清 Q / K / V 各自从哪来（1.1、1.3 两小节），才能理解为什么因果化之后历史帧的 K/V 可以缓存复用、而双向注意力做不到：双向下每来一帧，所有旧帧的注意力输出都会变，旧的中间结果全部作废。
- [4. 深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — 模型的主输出是逐帧 point map $P\_t \in \mathbb{R}^{3\times H\times W}$ 加逐像素置信度 $C\_t$ ，损失里的 $\mathcal{L}\_{\mathrm{pmap}}$ 与 $\mathcal{L}\_{\mathrm{depth}}$ 是两个分开的头。不清楚「point map 已经隐含了相机位姿与深度」这层关系，会看不懂为什么这套输出不需要显式全局对齐就能拼成点云。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — 评测里 video depth 与 point map 都要先做尺度（或尺度+平移）对齐再算指标，仓库 `losses.py` 里 `DepthScaleShiftInvLoss` / `ScaleInvLoss` / `closed_form_scale_and_shift` 这几个类就是干这个的。不懂尺度歧义会误读第 4 节里「谁的数字能和谁比」。

<!--SECTION:结论先行-->

## 结论先行

- **一句话定位**：StreamVGGT 是 [VGGT](2025-vggt.md) 的**因果化改写**，不是新架构。它把 VGGT 时序维度上的全局双向自注意力换成时序因果自注意力，于是历史帧的 K/V 可以缓存成「隐式记忆」，新帧到达时只算自己那一份，把「每来一帧重跑整段」变成「每来一帧只跑一帧」。
- **核心方法**：架构改动只有 attention mask 一处，但**光换 mask 会掉点**——因果化后每帧看不到未来帧，几何精度显著下降。论文的关键补丁是**用原版双向 VGGT 当教师做知识蒸馏**：教师在全序列双向注意力下产出相机参数、深度、point map、track 的稠密伪标签，学生（因果）去拟合这些伪标签。消融表 9 给出了这一步的分量：7-Scenes Acc 从 w/o KD 的 0.202 降到 w/ KD 的 0.129，NRGBD Acc 从 0.189 降到 0.084 —— **蒸馏挽回的差距比因果化本身造成的差距还大**，可以说这篇论文一半的贡献在教师而不在 mask。
- **关键机制**：KV cache 是效率来源，也是这篇论文的**阿喀琉斯之踵**。缓存是「不做压缩、不做遗忘」的全历史保留，所以显存随帧数**线性增长且无上界**——表 7 里 1→40 帧显存从 2.1 GB 涨到 6.6 GB、延迟从 63 ms 涨到 216 ms；200 帧不剪枝时峰值 25.3 GB。这跟 [CUT3R](2025-cut3r.md) 的固定尺寸循环状态是完全相反的取舍：StreamVGGT 用「不遗忘」换精度，代价是内存不封顶。论文附录 A.3 自己承认这是主要局限。
- **实验结论（论文报告，我未复现）**：在流式方法里普遍领先——7-Scenes Acc 0.129 / NRGBD Acc 0.084 优于 CUT3R（0.126 / 0.099，7-Scenes Acc 实际略逊、Comp 与 NC 更好）与 Spann3R；ETH3D Overall 0.577 是全表最好、**甚至优于离线 VGGT 的 0.686**；单帧与视频深度多数子集领先流式对手。但相机位姿上离线 VGGT 仍明显更强（ScanNet ATE 0.035 vs 0.048），Sintel 上 StreamVGGT 反而不如 CUT3R（ATE 0.219 vs 0.213、RPE-R 1.041 vs 0.621）。**「因果化几乎不掉点」这个说法在重建指标上成立，在位姿指标上不成立。**
- **开源状态（已核实）**：代码 + 训练 + 蒸馏 + 微调 + 四套评测脚本全部公开（`src/train.py`、`src/finetune.py`、`config/train.yaml`、`src/eval/{monodepth,video_depth,mv_recon,pose_evaluation}`），权重在 HuggingFace `lch01/StreamVGGT` 非 gated，教师权重直接用 `facebook/VGGT-1B`。**这是本仓库记录过的流式重建工作里开源完整度最高的一档**。但许可证是 **CC BY-NC-SA 4.0**（LICENSE.txt 正文核实过，不是只看 sidebar），权重标 `cc-by-nc-4.0` —— 整链非商用，且 ShareAlike 会传染到衍生作品。
- **训练成本低得反常**：4 张 A800、10 epoch、7 天，峰值学习率 1e-5（`config/train.yaml` 实测值；论文正文写 1e-6，两者不一致，见 2.4）。之所以这么便宜，是因为它从 VGGT-1B 权重初始化、只做因果化适配，而不是从头训 1B 模型。
- **不是 landmark**：思路清晰、执行干净、开源扎实，但「双向改因果 + KV cache + 蒸馏」这套组合拳在 LLM 领域是标准操作，迁到 3D 几何上属于高质量工程移植而非范式开创。同期 [STream3R](2025-stream3r.md) 独立做了同一件事的另一种版本（见第 6 节）。

<!--SECTION:1-->

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **问题定义**：VGGT 一类稠密视图前馈模型用**全局双向自注意力**让所有帧互相看，一次前向恢复整段序列的几何。这在离线设置下是优点，在流式设置下是致命的：每来一张新图，整个序列的注意力都要重算、整个场景要重建一遍。论文把这个开销写成 $\mathcal{O}(N^2)$ 显存（ $N$ 为序列 token 总量），因果化后降到 $\mathcal{O}(N)$ 延迟。
- **输入 / 输出**：输入一段**顺序到达**的图像流 $\{I\_1, \dots, I\_T\}$ ；每收到 $I\_t$ 立即输出该帧的 point map $P\_t \in \mathbb{R}^{3\times H\times W}$ 、逐像素置信度 $C\_t \in \mathbb{R}^{H\times W}$ ，以及相机内外参（平移、旋转四元数、FoV）、深度图、track 特征。已输出的帧**不再修改**。
- **目标场景**：交互式与实时在线应用——论文原话是 `enabling interactive and real-time online applications`，配合 FlashAttention-2 做推理加速。
- **与现有方法的差异**：论文用 Eq. 1–5 把已有范式排成一条谱系并逐个否掉。成对方法（[DUSt3R](2023-dust3r.md) 式，Eq. 2）需要昂贵的全局对齐；记忆增强方法（[Spann3R](2024-spann3r.md) / [CUT3R](2025-cut3r.md) 式，Eq. 3）把历史压进固定尺寸状态 $M\_{t-1}$ ，压缩即遗忘；全局交互方法（VGGT 式，Eq. 4）精度最好但离线。StreamVGGT（Eq. 5）取第三条路：**保留 attention 对历史的完整访问，只把访问方向限成单向**。
- **论文自陈的三点贡献口径**：(a) 时序因果注意力 + 缓存 K/V 作隐式记忆；(b) 双向教师蒸馏；(c) 兼容 LLM 侧的 attention 基建（FlashAttention-2），因而能直接吃到工程红利。

### 我的理解

这篇论文真正的取舍是**「记忆压缩」还是「记忆保留」**，而不是「因果」还是「双向」。因果化只是打开这个取舍的钥匙。

CUT3R 一线的逻辑是：流式意味着内存必须有界，所以历史必须被压缩进固定状态，代价是模型得学会「什么该忘」——这是个很难学好的任务，长序列上精度退化就来自这里。StreamVGGT 反过来说：既然 attention 本来就能索引任意历史 token，那就一个都不压缩、全存着，因果 mask 保证已算的 K/V 永远有效可复用。于是「学会不遗忘」这个难题被绕开了，精度自然更接近双向上限。

代价被明码标价了：内存不封顶。论文对此的回应也很坦诚——不装作解决了，而是在表 8 里把几种事后剪枝策略（滑窗 50/100、K-nearest 50/100）当作**工程补丁**摆出来，让读者自己选。有意思的是滑窗 50 反而是全表最好的一行（Acc 0.054 vs 不剪枝 0.058，显存 8.2 GB vs 25.3 GB），说明 200 帧尺度上远距离历史 token 不只是冗余、甚至可能是噪声。这条数据某种程度上削弱了「不遗忘更好」的立论。

蒸馏那一步我认为是这篇论文最被低估的部分。表 9 的差距（7-Scenes Acc 0.202 → 0.129）说明**丢掉未来帧信息的代价是真实且巨大的**，硬训因果模型会掉到比 CUT3R 还差（0.202 vs 0.126）。是教师把这个洞填回来的，而教师本身用的正是全序列双向信息。所以严格讲，StreamVGGT 的推理是因果的，但它的**知识来源不是因果的**——它把「看过未来」的能力以参数的形式蒸进了一个只能看过去的模型。

### 我的推断风险

- **蒸馏 ceiling**：学生的几何精度原则上被教师（VGGT-1B）封顶。ETH3D 上学生 0.577 反超教师 0.686 这条数据与此矛盾，我倾向于解释为该数据集协议下学生的因果偏置意外有利（或教师在该分布上有系统性失效），但**论文没有给出解释，我也没能核到 ETH3D 的评测细节**，这条属于我未解释的异常点。
- **「实时」的口径要打折**：表 7 是 40 帧内的数字，第 40 帧单帧延迟已达 216 ms（≈4.6 FPS）。表 8 的 200 帧不剪枝时第 200 帧要 733 ms。所谓实时只在**短序列 + 剪枝**的条件下成立，README 里「reconstructs a scene in under one second」讲的是整段场景而不是稳态帧率。
- **动态场景（4D）的成分我认为被标题夸大了**：题目叫 4D，但方法层面没有任何显式运动建模，「4D」实际指「逐帧输出随时间流式到达」。TUM-dynamics 上的表现更可能来自置信度对动态区域的自然降权，而非对运动的理解。这一点论文没有正面声明，属我的推断。
- **长序列漂移未被测**：最长实验是 200 帧（表 8）与 7-Scenes 70+ 帧曲线（Fig. 6）。因果单向、无闭环、无 BA，千帧级漂移几乎必然存在，但论文没测。[R³](2026-r3.md) 论文报告 StreamVGGT 在 48 GiB 预算下约 150 视角就 OOM、500 帧 OOM，这是第三方口径，与本篇附录 A.3 的自陈方向一致。

<!--SECTION:2-->

## 2. 方法概览

- **核心想法**：把 VGGT 时序维度上的双向全局注意力换成因果注意力，历史帧的 K/V 缓存下来当隐式记忆；因果化掉的精度用原版双向 VGGT 当教师蒸馏补回。
- **一句话 pipeline**：新帧 $I\_t$ → DINO 图像编码器出 patch token $F\_t$ → 时空解码器交替做「帧内空间注意力」与「跨帧时序**因果**注意力」（历史 K/V 从 cache 取，不重算）→ 多任务头（相机头出内外参、几何头经 DPT 出 point map / depth / conf / track）→ 该帧几何 token 写回 cache，供后续帧使用。

### 2.1 架构解析

![StreamVGGT 整体框架：图像编码器 → 时空解码器（空间注意力与时序因果注意力交替）→ 相机头 / 几何头 / track 头（来源：arXiv 2507.11539v2, 图 3 框架图）](../../assets/3d-reconstruction/2025-streamvggt/arch.png)

**模块分解**：

| 模块 | 输入 | 输出 | 是否训练 | 职责 |
|---|---|---|---|---|
| 图像编码器（DINO ViT） | 单帧 $I\_t$ ，长边 518 | 图像 token $F\_t \in \mathbb{R}^{N\times C}$ | **冻结**（论文写「可调参数约 950M，不含冻结的 image backbone」） | 逐帧独立提特征，与时序完全无关，所以天然可缓存、可流式 |
| 时空解码器（24 层） | $F\_t$ 与历史缓存 $\{M\_i\}\_{i<t}$ | 几何 token $G\_t \in \mathbb{R}^{N\times C}$ | 是（本文改动的全部所在） | 交替堆叠**帧内空间注意力**（细化单帧特征）与**跨帧时序因果注意力**（只看自己与前序帧） |
| 相机头 | $G\_t$ 的相机 token | 平移、旋转四元数、FoV | 是 | 逐帧回归内外参 |
| 几何头（DPT） | $G\_t$ 的图像 token | point map $P\_t$ 、depth $D\_t$ 、置信度 $C\_t$ 、track 特征 | 是 | 稠密预测，DPT 上采样回像素分辨率 |
| K/V 缓存（TokenCachedMemory） | 当前帧的 $G\_t$ | 追加到 $\{M\_i\}\_{i\le t}$ | 无参数 | 把已算的历史 K/V 存住，供后续帧的因果注意力直接索引 |

**数据流**（一段话）：帧 $I\_t$ 到达 → 编码器独立编码得 $F\_t$ （此步与历史无关，是流式的第一层保障）→ 进入解码器：空间注意力层在 $F\_t$ 内部做双向自注意力（同一帧内不存在因果关系，所以这一维**始终是双向的**），时序注意力层则让 $I\_t$ 的 token 只 attend 到 $\{I\_1,\dots,I\_t\}$ 的 token，其中 $\{I\_1,\dots,I\_{t-1}\}$ 的 K/V 直接从 cache 读 → 得 $G\_t$ → 多任务头解出该帧全部几何量并立即输出 → $G\_t$ 的 K/V 追加进 cache。**已输出的帧不会被后续帧修正**，这是因果性的直接后果，也是它与所有离线方法的分界线。

**关键设计选择及理由**：

- **因果化只作用于时序维，不动空间维**：一帧内部的 patch 之间没有时间先后，强加因果 mask 只会白白削弱单帧特征。所以「causal」在这篇论文里严格指跨帧那一维。这也解释了为什么单帧深度指标（表 4）几乎没有损失（Sintel 0.254 甚至优于 VGGT 的 0.276）——单帧能力主要由冻结的 DINO backbone 与空间注意力决定，两者都没被因果化碰到。
- **选「缓存全部 K/V」而不是「压缩成固定状态」**：这是本篇与 CUT3R / Spann3R 的根本分叉。压缩路线内存有界但要学会遗忘；缓存路线不需要学任何东西，历史访问是精确的。论文选后者，因为它想尽可能贴近双向教师的精度上限。代价（内存线性无界）被移到附录 A.3 承认，并在表 8 用事后剪枝做补丁。
- **从 VGGT 权重初始化而不是从头训**：`config/train.yaml` 里 `teacher` 与 `pretrained` 指向**同一个** `../ckpt/model.pt`（即 `facebook/VGGT-1B` 的权重）。也就是说学生的起点就是教师本身，训练做的是「因果化适配」而非重新学几何。这直接解释了 4×A800 / 10 epoch / 7 天这个反常低的成本。
- **蒸馏而不是只用真值**：可用的真值只覆盖数据集给的那些量，而教师能对**任意一帧的任意像素**给出稠密伪标签，包括没有真值标注的 track 与置信度。更重要的是教师的输出天然自带「看过未来」的信息，这正是学生因果化后丢失的部分。用真值做不到这件事——真值不知道「双向注意力会怎么答」。
- **对齐 LLM attention 接口以吃工程红利**：因果 attention + KV cache 是 LLM 推理的标准形态，于是 FlashAttention-2 可以直接挂上。表 10 显示这不是锦上添花：第 5 帧无 FlashAttn 无 cache 是 1135.860 ms，加 FlashAttn 降到 850.699 ms，再加 cache 直接降到 **88.193 ms**。**约 12.9 倍的总加速里，绝大部分来自 cache 而不是 FlashAttn**（850.699 → 88.193 是 9.6 倍）。这条消融值得单独记住：因果化的真正收益是「可缓存」，kernel 优化只是附带。

![流式推理机制：历史帧的 K/V 作为隐式记忆缓存复用，新帧只需计算自身并与缓存做因果交互（来源：arXiv 2507.11539v2, 图 4 高效推理机制）](../../assets/3d-reconstruction/2025-streamvggt/inference-cache.png)

### 2.2 核心原理

**为什么因果注意力在 3D 几何上仍然 work**。直觉上这件事应该不成立：多视图几何的经典求解是**全局**的（triangulation 要两条视线、BA 要所有观测联立），单向看历史似乎缺信息。但因果化实际只砍掉了一类信息，且这类信息在流式设定下本来就不该有：

1. **同一段共视关系里，「谁看谁」在几何上是对称的，但在信息量上不是。** 帧 $t$ 要定位自己，需要的是与**已见过**的、有共视重叠的帧之间的对应关系——这些帧全都在 $\{1,\dots,t-1\}$ 里。未来帧 $t+1,\dots,T$ 对帧 $t$ 的贡献只有一种：作为额外观测提高该帧几何的**冗余度与后验精度**。丢掉它损失的是精度，不是可解性。这就是为什么因果化后模型仍然能给出合理几何，只是**指标变差**（表 9 的 0.202 就是这个「变差」的量）。
2. **attention 对历史的访问是精确的，不是压缩的。** 这是本篇与 CUT3R 一线的关键差别。RNN 式状态压缩会让「第 3 帧的某个细节」在第 100 帧时不可恢复；因果 attention 只要 K/V 还在 cache 里，第 100 帧就能精确索引第 3 帧的任意 token。所以因果性带来的是**方向限制**而非**信息损失**——历史信息量与双向模型完全相同，差的只有未来那一半。
3. **单帧几何能力完全没被触及。** 编码器冻结、空间注意力仍是双向的，所以单帧深度这类不依赖跨帧信息的任务近乎无损（表 4，Sintel abs-rel 0.254 vs VGGT 0.276，甚至更好）。因果化的代价集中在**跨帧一致性与位姿**上。

**丢掉未来帧信息的代价具体落在哪**。把三张表并读，代价的分布非常清楚：

- **单帧深度：几乎无代价**（表 4，多数子集与 VGGT 持平或更优）。理由见上。
- **point map 重建：中等代价，且被蒸馏基本抹平**（表 9：Acc 0.202 → 0.129 vs 教师 0.088）。残差还在，但已经追到流式方法里最好那一档。
- **相机位姿：代价最大且蒸馏没抹平**（表 6：ScanNet ATE 0.048 vs VGGT 0.035，Sintel RPE-R 1.041 vs VGGT 0.474、甚至不如 CUT3R 的 0.621）。这符合几何直觉——位姿是个全局量，最受益于「看到后面的帧再回头修正自己」，而因果模型明确禁止这种回修。**这是我认为本篇最实在的一条局限，比论文自己承认的内存问题更影响下游可用性。**
- **视频深度：代价视场景而定**（表 5：Bonn 0.059 优于 CUT3R，但 KITTI 0.173 明显差于 CUT3R 的 0.118 与 VGGT 的 0.061）。KITTI 是前向行驶轨迹，共视基线窄、远景深度靠长程时序积累，因果模型在这类序列上吃亏最明显。

**与 VGGT 的本质区别**。只有一条，但它是接口级的：**VGGT 承诺「给我整段，我给你联立最优解」，StreamVGGT 承诺「给我一帧，我立刻给你一个不再修改的答案」**。前者的输出是序列的函数，后者的输出是前缀的函数。所有其他差异（KV cache、蒸馏、FlashAttention）都是为兑现后一个承诺而生的工程手段：cache 让前缀函数算得快，蒸馏让前缀函数的值尽量接近序列函数的值，FlashAttn 让 kernel 跑得快。反过来说，**StreamVGGT 不可能超过一个信息更全的自己**——它的天花板就是 VGGT，蒸馏是逼近这个天花板的方式。ETH3D 上反超教师是个我未能解释的例外（见 4.1）。

### 2.3 关键公式解析

> 公式 (1)(2)(3) 为原文 Eq. 4 / Eq. 5 / Eq. 6 的写法；公式 (4)(5) 对应原文 Eq. 8–10 的损失。原文的注意力公式写在算子层面（`GlobalSelfAttn` / `TemporalSelfAttn`）而没有展开到 softmax 形式，公式 (2') 的 mask 展开式是**我自己形式化的，非原文公式**，用于讲清因果 mask 与 KV cache 的关系。

**公式 (1)：VGGT 式全局双向交互（对照组，原文 Eq. 4）**

$$\{G_t\}_{t=1}^{T} = \mathrm{Decoder}\big(\mathrm{GlobalSelfAttn}(\{F_t\}_{t=1}^{T})\big)$$

- 符号： $F\_t \in \mathbb{R}^{N\times C}$ 是第 $t$ 帧的 $N$ 个图像 token（编码器输出）， $G\_t \in \mathbb{R}^{N\times C}$ 是对应的几何 token（解码器输出）， $T$ 是序列总帧数。
- 作用：注意左侧是**整个集合** $\{G\_t\}\_{t=1}^{T}$ ，右侧输入也是整个集合——这个写法本身就说明了问题所在：**输出是全序列的函数**。 $T$ 变成 $T+1$ 时左侧每一项都可能改变，所有中间结果作废，必须整段重算。这是 VGGT 无法流式的形式化根源，不是实现问题。

**公式 (2)：StreamVGGT 式时序因果交互（原文 Eq. 5）**

$$\{G_t\}_{t=1}^{T} = \mathrm{Decoder}\big(\mathrm{TemporalSelfAttn}(\{F_t\}_{t=1}^{T})\big)$$

- 符号同上， `TemporalSelfAttn` 与 `GlobalSelfAttn` 的唯一区别是加了因果约束：论文原话是每个 token `is restricted to attend only to the current and previous frames in the sequence`。
- 作用：形式上只换了一个算子名，实质是让 $G\_t$ 只依赖 $F\_{1..t}$ 。这带来的性质是**前缀不变性**： $G\_t$ 的值与 $T$ 无关，算过一次永久有效。KV cache、流式输出、FlashAttention 兼容三件事全都是这一条性质的推论。

**公式 (2')：因果 mask 的展开形式（非原文公式，我自己形式化）**

$$\mathrm{Attn}(Q_t, K_{1..T}, V_{1..T}) = \mathrm{softmax}\!\left(\frac{Q_t K_{1..T}^{\top}}{\sqrt{d}} + \mathbf{m}_t\right) V_{1..T}, \qquad (\mathbf{m}_t)_j = \begin{cases} 0, & \tau(j) \le t \\ -\infty, & \tau(j) > t \end{cases}$$

- 符号： $Q\_t$ 是第 $t$ 帧 token 的 query， $K\_{1..T}, V\_{1..T}$ 是全序列的 key / value， $d$ 是每个头的维度， $\tau(j)$ 表示第 $j$ 个 token 所属的帧序号， $\mathbf{m}\_t$ 是加性 mask。
- 作用：把 $-\infty$ 填在「未来帧」的位置上，等价于 $Q\_t$ 只与 $\{K\_j : \tau(j)\le t\}$ 做点积。**关键推论**：由于 $K\_j, V\_j$ 只由 $F\_j$ 决定（与 $t$ 无关），它们一旦算出就可以永久复用——这就是 KV cache 成立的全部理由。注意 mask 是**按帧**而非按 token 粒度：同一帧内部 $\tau(j)=\tau(j')$ ，互相都可见，这就是 2.1 里说的「空间维仍是双向的」。
- 训练与推理的关系：训练时把全序列一次喂入、用这个 mask 并行算（和 LLM 的 teacher forcing 完全同构）；推理时逐帧算，把已算的 $K\_j, V\_j$ 存起来。**同一套权重，两种执行方式，数学上完全等价**——这是本篇效率收益不付精度代价的原因。

**公式 (3)：流式推理的缓存记忆（原文 Eq. 6）**

$$G_T = \mathrm{Decoder}\big(\mathrm{CrossAttn}(F_T, \{M_t\}_{t=1}^{T-1})\big), \qquad M_T = \mathrm{TokenCachedMemory}(G_T)$$

- 符号： $M\_t$ 是第 $t$ 帧缓存下来的记忆 token（论文写作 $M \in \mathbb{R}^{T\times N\times C}$ ，即缓存的 K/V）， $\mathrm{TokenCachedMemory}(\cdot)$ 表示把当前帧的几何 token 转成缓存条目并追加。
- 作用：这是公式 (2) 在推理时的等价实现。新帧的 $F\_T$ 只与**历史缓存**做交互，自己不需要等未来。注意它写成 `CrossAttn` 而不是 `SelfAttn`：从新帧的视角看，历史已经固化成外部记忆，形式上就是交叉注意力。
- **显存的形式化后果**：缓存尺寸是 $T\times N\times C$ ，对 $T$ **线性且无上界**。表 7 的 2.1 GB → 6.6 GB（1→40 帧）与表 8 的 25.3 GB（200 帧）就是这个式子的直接读数。对比 CUT3R 式公式（原文 Eq. 3）的 $M\_{t-1}$ 是固定尺寸，这里 $\{M\_t\}\_{t=1}^{T-1}$ 是**逐帧增长的集合**——一个下标写法的差别，就是两条技术路线的全部分歧。

**公式 (4)：总损失与相机项（原文 Eq. 7、Eq. 8）**

$$\mathcal{L} = \mathcal{L}_{\mathrm{camera}} + \mathcal{L}_{\mathrm{depth}} + \mathcal{L}_{\mathrm{pmap}}, \qquad \mathcal{L}_{\mathrm{camera}} = \sum_{i=1}^{N} \|\hat{g}_i - g_i\|_{\varepsilon}$$

- 符号： $\hat g\_i$ 是学生预测的第 $i$ 帧相机参数（平移、旋转四元数、FoV 拼成的向量）， $g\_i$ 是**教师给出的伪标签**（不是真值）， $\|\cdot\|\_{\varepsilon}$ 是 Huber 范数（ $\varepsilon$ 为拐点，仓库 `CameraLoss` 默认 `delta=1e-1`，三项权重 `(1.0, 1.0, 0.5)`，即 FoV 项权重减半）。
- 作用：三项等权相加，没有可调的任务权重——这是蒸馏设定下的合理简化，因为所有目标都来自同一个教师、量级已经自然协调。Huber 而非 $L\_2$ 是为了抗教师伪标签里的离群值（教师也会错）。

**公式 (5)：深度与 point map 的置信度加权蒸馏损失（原文 Eq. 9、Eq. 10）**

$$\mathcal{L}_{\mathrm{depth}} = \sum_{i=1}^{N} \Big\| \hat{\Sigma}^{D}_i \odot (\hat{D}_i - D_i) \Big\| + \Big\| \hat{\Sigma}^{D}_i \odot (\nabla \hat{D}_i - \nabla D_i) \Big\| - \alpha \log \hat{\Sigma}^{D}_i$$

$$\mathcal{L}_{\mathrm{pmap}} = \sum_{i=1}^{N} \Big\| \Sigma^{P}_i \odot (\hat{P}_i - P_i) \Big\| + \Big\| \Sigma^{P}_i \odot (\nabla \hat{P}_i - \nabla P_i) \Big\| - \alpha \log \Sigma^{P}_i$$

- 符号： $\hat D\_i, \hat P\_i$ 是学生预测的深度与 point map， $D\_i, P\_i$ 是教师伪标签； $\hat\Sigma^{D}\_i, \Sigma^{P}\_i$ 是学生预测的逐像素置信度； $\odot$ 是逐元素乘； $\nabla$ 是空间梯度； $\alpha$ 是 $-\log$ 正则系数（论文正文未给数值，但仓库实验名 `StreamVGGT_alpha0.1_lr1e-5_nog` 显示实际用 $\alpha = 0.1$ ，与 `ConfLoss(alpha=...)` 对应）。
- 作用：三个成分各司其职。**置信度加权项** $\Sigma \odot (\hat X - X)$ 与 $-\alpha\log\Sigma$ 构成标准 Laplacian 似然对：残差大的像素优化器会压低 $\Sigma$ 以减损，而 $-\log\Sigma$ 阻止 $\Sigma$ 全体塌到零，于是 $\Sigma$ 学成「这个像素我有多可信」。**梯度项** $\nabla\hat X - \nabla X$ 惩罚一阶差异，学生匹配教师的**表面形状**而不只是逐点数值——这对 point map 尤其重要，因为点云的视觉质量（法向一致性 NC 指标）取决于局部梯度而非绝对位置。
- **蒸馏语义**：注意这里 $D\_i, P\_i$ 全部来自教师而非数据集真值。所以模型学的是「在只能看过去的条件下，尽可能复现一个能看全序列的模型会给出的答案」。这也意味着**教师的系统性错误会被完整继承**，学生无法通过真值纠正它。

### 2.4 训练与推理细节

**教师与学生的关系（这是理解训练配方的钥匙）**：`config/train.yaml` 里 `teacher: ../ckpt/model.pt` 与 `pretrained: ../ckpt/model.pt` 指向**同一个文件**，即 `facebook/VGGT-1B` 的官方权重。所以：教师 = 原版双向 VGGT（冻结）；学生 = 同一份权重换上因果 mask 后继续训。训练做的不是「学几何」，而是「在因果约束下重新组织已有的几何能力」。`train_criterion: DistillLoss()` 明确了监督全部来自教师。仓库还提供 `src/finetune.py` + `config/finetune.yaml` 走另一条路——直接微调 VGGT（不含 track 头），作为对照或起点。

**损失**：见 2.3 公式 (4)(5)，三项等权。仓库 `losses.py` 里可以对上号：`CameraLoss(delta=1e-1, weights=(1.0,1.0,0.5))` 对应 $\mathcal{L}\_{\mathrm{camera}}$ ，`DepthOrPmapLoss(alpha=0.01)` 与 `ConfLoss` 对应另两项（注意类默认值 `alpha=0.01` 与实验名里的 `alpha0.1` 不一致，配置覆盖了默认，**实际取值应以 `alpha0.1` 为准，但我没有核到覆盖它的那行代码**）。另有 `Regr3DPose` / `DepthScaleShiftInvLoss` / `ScaleInvLoss` 等尺度不变损失组件在库里，属 CUT3R 血统的既有代码，是否在本篇配方中启用我未核到。

**训练数据**：论文正文写 13 个数据集，README 写 14 个，`config/train.yaml` 实际定义了 **15 个 loader**（三处不一致）。以配置为准，含配额如下：

| 数据集 | 配额 | 数据集 | 配额 |
|---|---|---|---|
| CO3Dv2 | 4500 | WildRGB-D | 4500 |
| ARKitScenes | 4500 | ARKitScenes-HighRes | 2250 |
| ScanNet++ | 2250 | ScanNet | 4500 |
| HyperSim | 1200 | BlendedMVS | 2250 |
| MegaDepth | 2250 | Waymo | 2250 |
| Virtual KITTI 2 | 2250 | OmniObject3D | 1800 |
| Spring | 1800 | MVS-Synth | 450 |
| PointOdyssey | 2250 | — | — |

差异来源我的推测：论文把 ARKitScenes 与 ARKitScenes-HighRes 合并计数得 14，再合并某一对得 13。全部为公开学术数据，无内部数据集；预处理按 [CUT3R](2025-cut3r.md) 的 `docs/preprocess.md` 流程做，仓库自带 `datasets_preprocess/` 下约 30 个脚本。

**超参**（论文正文 vs `config/train.yaml`，**有一处实质冲突**）：

| 项 | 论文正文 | config/train.yaml | 备注 |
|---|---|---|---|
| 可训练参数 | ≈950M（不含冻结 image backbone） | — | 全模型继承 VGGT-1B 规模 |
| 解码器层数 | 24 层时空注意力模块 | — | — |
| epoch | 10 | `epochs: 10` | 一致 |
| 优化器 | AdamW | AdamW（`weight_decay: 0.05`） | 一致 |
| 峰值学习率 | **1e-6** | **`lr: 1e-5`**（`min_lr: 1e-7`） | **相差 10 倍，且实验名 `..._lr1e-5_nog` 支持配置侧口径。我倾向认为论文正文是笔误，但未核实** |
| warmup | 0.5 epoch 线性 → cosine 衰减 | `warmup_epochs: 0.5` | 一致 |
| 每次迭代帧数 | 10 帧 | `num_views: 10` | 一致；测试用 `num_test_views: 4` |
| batch | — | `batch_size: 1`, `accum_iter: 1` | 即每步 1 段 × 10 帧 |
| 分辨率 | 长边 518，多长宽比 | 10 档：518×392 / 336 / 294 / 266 / 210 / 154 及 4 档竖版 | 一致 |
| 精度 / 显存策略 | — | `amp: 1`，`gradient_checkpointing: False` | 未开 checkpointing |
| 硬件 / 时长 | 4× NVIDIA A800，7 天 | — | 极低成本，因为从 VGGT 权重起步 |

**KV cache 的具体推理流程与显存增长**：

1. 帧 $I\_t$ 到达 → 冻结编码器出 $F\_t$ （与历史无关，不涉及 cache）。
2. 进解码器逐层：空间注意力在帧内做（双向）；时序注意力层里，当前帧的 $Q\_t$ 与 **cache 中的 $K\_{1..t-1}, V\_{1..t-1}$ 加上自己的 $K\_t, V\_t$** 做因果注意力。历史部分**零重算**。
3. 多任务头解出 $P\_t, D\_t, C\_t$ 与相机参数，**立即输出，不再修改**。
4. 当前帧各层的 $K\_t, V\_t$ 追加进 cache，cache 尺寸从 $(t-1)\times N\times C$ 变成 $t\times N\times C$ 。
5. FlashAttention-2 在第 2 步的 kernel 层生效。

显存增长是**严格线性、无上界**的：表 7 实测（A800，518×392）1 帧 2.1 GB → 40 帧 6.6 GB，约每帧 +0.115 GB；同时**单帧延迟也线性增长**（63 ms → 216 ms），因为每帧要对越来越长的历史做注意力。表 8 把这条曲线推到 200 帧：峰值 25.3 GB、第 200 帧 733 ms。

**两种事后剪枝补丁**（表 8，都是**推理时**策略，不需重训）：**滑窗**（只保留最近 $W$ 帧的 cache）与 **K-nearest**（按相似度保留 $K$ 个最相关历史帧）。200 帧下滑窗 50 是全表最优：Acc 0.054 / 显存 8.2 GB / 第 200 帧 219 ms，**三项全面优于不剪枝的 0.058 / 25.3 GB / 733 ms**。K-nearest 50 则明显更差（Acc 0.157）。这两条结果的对照很有信息量：**近期帧比「看起来相似的帧」更有用**，说明相似度检索在这个任务上选不出真正提供几何约束的帧（相似 ≠ 有共视基线，极端情况下最相似的帧就是基线最窄的帧，三角化最不稳）。

<!--SECTION:3-->

## 3. 主要贡献

1. **把 VGGT 的时序全局注意力换成时序因果注意力，从而让「已算的历史 K/V 永久有效」这条性质成立**。改动小到只有一个 mask，但它把输出从「全序列的函数」变成「前缀的函数」，这是流式能力的形式化前提（见 2.3 公式 (1) vs (2)）。复杂度口径从 $\mathcal{O}(N^2)$ 显存降到 $\mathcal{O}(N)$ 延迟。
2. **用原版双向 VGGT 当教师做知识蒸馏，把因果化丢掉的未来帧信息以参数形式补回**。这是本篇真正的技术负重：表 9 显示无蒸馏的因果模型（7-Scenes Acc 0.202）连 CUT3R（0.126）都打不过，蒸馏后（0.129）才追进第一梯队。教师提供相机、深度、point map、track 四类稠密伪标签，比数据集真值覆盖更全。
3. **KV cache 作「不压缩、不遗忘」的隐式记忆，与 CUT3R 一线的固定尺寸状态形成明确的路线对照**。历史访问是精确索引而非有损压缩，代价是显存线性无界。论文把这条取舍摆明并在表 8 给出滑窗 / K-nearest 两种事后补丁，其中滑窗 50 在 200 帧上精度与效率双赢。
4. **主动对齐 LLM 侧的注意力基建，工程红利可量化**。因果 + KV cache 是 FlashAttention-2 的原生形态，表 10：第 5 帧 1135.860 ms → 88.193 ms（≈12.9×），其中 cache 贡献 9.6×、FlashAttn 贡献 1.3×。这条数字明确了「因果化的价值主要在可缓存性」。
5. **开源完整度**：训练 + 蒸馏 + 微调 + 四套评测 + 约 30 个数据预处理脚本 + 非 gated 权重全部公开，训练成本 4×A800 / 7 天。这不是论文声称的贡献，但在本仓库的评价体系里是实打实的一条（见第 7 节）。

<!--SECTION:4-->

## 4. 实验与结果

| 维度 | 内容 |
|---|---|
| 数据集 | 重建：7-Scenes、NRGBD、ETH3D、TUM-dynamics；深度：Sintel、Bonn、KITTI、NYU-v2；位姿：ScanNet、Sintel、TUM-dynamics；训练：15 个（见 2.4） |
| Baseline | 成对（DUSt3R-GA / MASt3R-GA / MonST3R-GA / Robust-CVD / CasualSAM）、离线稠密视图（VGGT，同时是教师）、流式（Spann3R / CUT3R / Point3R） |
| 指标 | Acc / Comp / NC（mean 与 median）、abs-rel 与 $\delta<1.25$ 、ATE / RPE-T / RPE-R、单帧延迟（ms）、峰值显存（GB） |
| 主要结果 | 流式档普遍领先；ETH3D Overall 0.577 为全表最优（含离线 VGGT 0.686）；位姿仍逊于 VGGT |
| 消融 | 表 8 剪枝策略、表 9 蒸馏、表 10 FlashAttn + cache |
| 附加鲁棒性 | 表 11 闭环、表 12 流中断（50 帧抽掉 25）、表 13 噪声帧（0/10/25%） |
| 失败案例 | 附录 Fig. 8：严重遮挡与剧烈自运动 |

### 4.1 效果与性能解析

![效率对照：1–40 帧的单帧延迟与峰值显存，StreamVGGT 呈温和线性增长，离线 VGGT 呈平方增长（来源：arXiv 2507.11539v2, 图 2 推理时间与显存对比）](../../assets/3d-reconstruction/2025-streamvggt/efficiency.png)

**核心叙事应该是「因果化在重建上几乎无损、在位姿上有损」，而不是笼统的「流式 SOTA」。** 把表 1、表 4、表 6 并读，三类任务的结论方向不同：

- **point map 重建（表 1）：追平流式第一梯队，但没有碾压 CUT3R。** 7-Scenes 上 StreamVGGT Acc 0.129 实际**略逊于** CUT3R 的 0.126，赢在 Comp（0.115 vs 0.154）与 NC（0.751 vs 0.727）；NRGBD 上则全面更好（Acc 0.084 vs 0.099、Comp 0.074 vs 0.076、NC 0.861 vs 0.837）。诚实的读法是「与 CUT3R 互有胜负、整体略优，且明显优于 Spann3R（0.298）」，而不是「大幅领先」。与教师 VGGT（0.088 / 0.091 / 0.787）仍有可见差距，符合 2.2 的蒸馏 ceiling 分析。
- **单帧深度（表 4）：反超教师，且是本篇最干净的一档。** Sintel abs-rel 0.254 优于 VGGT 的 0.276，NYU-v2 0.055 优于 0.060，Bonn 0.052 优于 0.055，KITTI 0.072 持平。**这不矛盾**：单帧深度不依赖跨帧信息，冻结的 DINO 编码器与双向的空间注意力都没被因果化触及，而蒸馏又额外提供了教师的稠密监督，等于在单帧任务上做了一次有效的自蒸馏。这一档解释了为什么「因果化几乎不掉点」的说法在部分指标上确实站得住。
- **相机位姿（表 6）：这是短板，且蒸馏没补上。** ScanNet ATE 0.048 vs VGGT 0.035（差 37%），Sintel ATE 0.219 **不如 CUT3R 的 0.213**、RPE-R 1.041 **明显不如 CUT3R 的 0.621 与 VGGT 的 0.474**。TUM-dynamics 上尚可（ATE 0.026，流式最优）。位姿是全局量、最依赖「看到后续帧再回头修正」，而因果模型明确禁止回修——**这条局限论文没有正面讨论，但它是选型时最该关心的一点**：要位姿精度就别用流式因果模型，或者外挂后端优化。

**ETH3D 上反超教师是个未解释的异常点。** Overall 0.577 vs VGGT 0.686 vs CUT3R 1.411，不只赢教师、还把 CUT3R 甩开一倍多。我给不出可靠解释——按 2.2 的分析学生的上限应该是教师。可能的方向：ETH3D 是高分辨率室外多视图，序列较短且视角分布特殊，教师在该分布上或许有系统性失效；也可能该表的评测协议（对齐方式、点云采样）对两者不完全等价。**论文未解释，我未核到评测细节，这条不宜当作「因果比双向更好」的证据。**

**效率是本篇最扎实的部分，但「实时」要按帧数打折。** 表 7（A800，518×392）StreamVGGT 从 1 帧的 63 ms / 2.1 GB 走到 40 帧的 216 ms / 6.6 GB。三点解读：

1. **对 CUT3R 的效率优势只在短序列成立。** CUT3R 的延迟几乎是常数（约 101 ms）、显存增长极缓（3.4 → 4.2 GB），因为它是固定尺寸循环状态。StreamVGGT 在 1–10 帧更快（63–120 ms vs 101–99 ms），**约第 10 帧交叉，之后越来越慢**；显存在约第 20 帧交叉（4.3 vs 3.8 GB）。也就是说 StreamVGGT 用「短序列更快 + 精度更好」换「长序列更慢 + 显存无界」。这个交叉点的位置（10–20 帧）比宣传给人的印象低得多，是选型时必须知道的数字。
2. **对离线 VGGT 的优势才是压倒性的**，因为 VGGT 每来一帧要整段重算，是平方增长（图 2）。这是本篇立论的基准对照，成立无疑。
3. **剪枝之后效率账才好看**：滑窗 50 在 200 帧上把 733 ms / 25.3 GB 压到 219 ms / 8.2 GB，与 CUT3R 的 102 ms / 7.6 GB 进入同一量级，同时 Acc 0.054 远好于 CUT3R 的 0.165。**所以工程上正确的用法是「因果 + 蒸馏 + 滑窗」，不剪枝的完整 cache 更像是论文的干净基线而非推荐配置。**

**消融揭示的关键因素，按重要性排序：**

- **蒸馏 > 一切（表 9）**。7-Scenes Acc：VGGT 教师 0.088，StreamVGGT w/ KD 0.129，w/o KD 0.202；NRGBD Acc 分别为 0.073 / 0.084 / 0.189。**w/o KD 的 0.202 比 Spann3R 之外所有流式方法都差**。这条消融的含义是：因果化本身是有实质代价的（不是「免费的午餐」），本篇的成绩主要由蒸馏兑换而来。任何想复用这个思路的工作，教师是必需品而非可选项。
- **cache > FlashAttn（表 10，第 5 帧）**：1135.860 ms（无二者）→ 850.699 ms（+FlashAttn，1.3×）→ 88.193 ms（+cache，再 9.6×）。显存则是 5.4 → 2.3 → 2.7 GB，注意**加 cache 后显存反而从 2.3 回升到 2.7 GB**——这是缓存本身的占用，第 5 帧就已可见，与表 7 的线性增长一致。
- **滑窗 > K-nearest（表 8，200 帧）**：滑窗 50 的 Acc 0.054 vs K-nearest 50 的 0.157，差距近 3 倍。窗口 100 与 K-nearest 100 反而都不如各自的 50 版本（0.062 / 0.054 vs 0.054 / 0.157 中的 50 档），说明**保留更多历史不等于更好**。我的解读：远距离历史 token 在注意力里会稀释近期帧的权重，成为噪声源；而 K-nearest 选相似帧恰好选中基线最窄、几何约束最弱的那些帧。
- **鲁棒性附录（表 11–13）**：闭环平移误差 0.0080 m vs CUT3R 0.0861 m（10 倍差距）、旋转 0.48° vs 1.39°——这是「不遗忘」路线的直接红利，闭环时早期帧的 K/V 还精确存在，而 CUT3R 的循环状态已经把它压缩掉了。流中断（50 帧抽掉 25）与噪声帧（25% 噪声下 Acc 从 0.034 退到 0.054）都表现平稳。**表 11 是全篇最能支持「精确记忆优于压缩记忆」立论的一条证据。**

**可比性说明（读上面数字前必须先看）：**

- **可直接比**：同一表格内同协议的行（表 1 / 2 / 3 / 4 / 5 / 6 各自内部）；消融表 9 与表 10（同模型只换一个变量）；表 7 与表 8 的效率数字（同 A800、同 518×392 分辨率、同在线设定）。
- **不可直接比**：**离线方法与流式方法放同表只是参照**——VGGT / DUSt3R-GA / MASt3R-GA 能看全序列或做全局对齐，输入信息量和后处理都不同；带 `-GA` 后缀的行还额外含全局对齐开销，其延迟与流式方法完全不是一个量级。
- **教师即 baseline 这一点要特别注意**：表 1 / 4 / 6 里的 VGGT 行既是对照组又是学生的监督来源。「接近 VGGT」在这里的含义是「蒸馏收敛得好」，不是「独立方法达到了同等水平」。
- **表 8 与表 7 不可混引**：表 7 是 1–40 帧，表 8 是 200 帧序列且第 200 帧单帧计时，两套数字的口径不同。
- **我未能核到的部分**：ETH3D 的评测协议细节；表 9 中 NC 等剩余列的完整数值；论文正文 13 个数据集 vs README 14 个 vs 配置 15 个的口径差异究竟怎么并的；论文正文 lr 1e-6 与配置 1e-5 哪个是实际训练值（我倾向配置侧，但没有证据坐实）；论文是否报告过 200 帧以上的结果（我只核到 200 帧）。

<!--SECTION:5-->

## 5. 局限

**论文明确承认（附录 A.3）**：

- **显存与算力随序列线性无界增长**。原话是缓存机制虽然有效保留了历史信息，但 `leads to a substantial increase in memory usage and computational overhead for long-term sequences`，并点明这对轻量或移动端部署是重大障碍，`addressing memory efficiency while preserving accuracy remains a critical area for future optimization`。这是论文自己排第一的局限。
- **失败案例**：附录 Fig. 8 给出严重遮挡与剧烈自运动下的失败重建。

**我推断的风险**：

- **相机位姿是真正的短板，而论文没有正面讨论**。表 6 里 Sintel ATE 0.219 不如 CUT3R 0.213、RPE-R 1.041 远不如 CUT3R 0.621，ScanNet ATE 也逊于教师 37%。因果模型不能回头修正已发射的位姿，而位姿是全局量——这个结构性缺陷不会被蒸馏消除（蒸馏只能让学生更像教师，不能让学生获得回修能力）。**这比内存问题更影响下游 SLAM / 导航类落地。**
- **精度天花板锁死在教师上**。学生的监督全部来自 VGGT-1B 的伪标签（2.3 公式 (5) 里 $D\_i, P\_i$ 均为教师输出），教师的系统性错误会被完整继承，且没有真值通道纠正。想提升 StreamVGGT 只有一条路：换更强的教师、重蒸一次。
- **「4D」名不副实**。方法层面零显式运动建模，4D 实指「输出随时间流式到达」。TUM-dynamics 上的表现我推测来自置信度对动态区域的自然降权，而非对运动的理解。做动态场景重建的读者不要被标题误导。
- **长序列漂移未被评测**。最长实验 200 帧（表 8）。因果单向 + 无闭环检测 + 无 BA，误差没有被消除的通道。第三方口径（[R³](2026-r3.md) 论文）报告 StreamVGGT 在 48 GiB 预算下约 150 视角 OOM、500 帧 OOM，与本篇附录 A.3 方向一致。
- **不剪枝配置在实用上是个陷阱**。表 8 显示滑窗 50 精度更好、显存少 3 倍、延迟快 3.3 倍，说明「保留全部历史」这个卖点在 200 帧尺度已经不成立。但滑窗一旦引入，「不遗忘」这条与 CUT3R 的路线差异就被削弱了——**本篇最强的实用配置恰好放弃了它最核心的立论**。这是我认为最值得记住的一处内在张力。

**工程落地风险**：

- **效率交叉点在 10–20 帧就到了**（表 7）。超过约 10 帧 StreamVGGT 就比 CUT3R 慢，约 20 帧显存反超。「实时」在 40 帧时是 216 ms（≈4.6 FPS），200 帧不剪枝是 733 ms。做实时系统必须配剪枝并自己量交叉点。
- **KV cache 显存对分辨率与层数敏感**。缓存尺寸是 $T\times N\times C$ ，24 层解码器 × 518 长边意味着 $N$ 与层数都不小。降分辨率是最直接的显存杠杆，但论文没给分辨率-显存曲线。
- **依赖教师权重才能训练**。复现训练必须先拿 `facebook/VGGT-1B`，多一层许可与可获得性依赖。
- **track 头在 finetune 路径里被排除**（README 明确写 `excluding the track head`），但蒸馏损失里含 track 伪标签，两条路径的输出能力不完全一致，选型时要确认自己走的是哪条。

**许可证 / 数据风险（这是本篇最需要注意的一块）**：

- **LICENSE.txt 正文是 CC BY-NC-SA 4.0**（已核实正文，非仅看 GitHub sidebar），版权行写 `StreamVGT, 2025–present`。两层含义：**NonCommercial** 禁商用，**ShareAlike** 要求衍生作品同许可发布——后者比 CC BY-NC 更具传染性，把这套代码改一改放进自家项目会连带约束整个衍生物。
- **HuggingFace 权重 `lch01/StreamVGGT` 标 `cc-by-nc-4.0`**（比代码少了 SA，但同样禁商用）。
- **教师权重 `facebook/VGGT-1B` 有独立许可**，我未核（VGGT 官方仓库的条款需自行确认）。蒸馏产物是否受教师权重许可约束是个法律灰区，商用场景必须先问法务。
- **数据侧**：15 个数据集全公开、仓库不分发，但走 CUT3R 预处理链意味着继承 DUSt3R / CroCo 的 CC BY-NC-SA 血统（仓库里 `src/croco/LICENSE` 与 `NOTICE` 都在）。
- **结论**：**整链非商用，且带 ShareAlike。** 研究复现完全没问题，商用一律不可用，且不存在「只换一层就合规」的路径。

<!--SECTION:谱系-->

## 方法谱系

- 基于：[VGGT](2025-vggt.md) —— 双重身份。既是被因果化改写的**架构母体**（学生从 VGGT-1B 权重初始化），又是提供全部伪标签的**教师**，同时还是表 1/4/6 里的主要离线对照。理解本篇的最短路径就是「VGGT 换 mask + 自蒸馏」。
- 血统与代码依赖：[DUSt3R](2023-dust3r.md)（`src/dust3r/losses.py` 等损失与数据基建）、[CUT3R](2025-cut3r.md)（数据预处理流程与评测协议，同时是主要流式对照）、[Spann3R](2024-spann3r.md)（评测数据准备与流式对照）、[MonST3R](2025-monst3r.md)（评测脚本来源）。README 的 Acknowledgements 列出 DUSt3R / MonST3R / Spann3R / CUT3R / VGGT / Point3R 六个仓库。
- 同门工作：Point3R（同作者组，README 里自荐的另一条流式路线，也是表 4/5/6 的对照）。
- 同期同构工作：[STream3R](2025-stream3r.md) —— 独立做了「因果 Transformer 做流式重建」的另一个版本，**是本篇最容易混淆的对象**，见第 6 节第一行。
- 后续对照者：[R³](2026-r3.md)、[TTT3R](2025-ttt3r.md)、[WinT3R](2025-wint3r.md) 均把 StreamVGGT 当流式 baseline；R³ 论文报告它在长序列上 OOM，是本篇局限被第三方独立确认的一次。

<!--SECTION:6-->

## 6. 与相似方法对比

> ⚠️ **先解决混淆点**：**StreamVGGT（本篇，arXiv 2507.11539，清华，2025-07）≠ [STream3R](2025-stream3r.md)（arXiv 2508.10893，NTU S-Lab，2025-08，ICLR 2026）**。两者名字近似、都在 2025 年夏天、都用因果注意力做流式重建，但是**不同团队的不同论文**。

**二者的机制差异（都用因果注意力，但落点不同）：**

| 对比项 | StreamVGGT（本篇） | STream3R |
|---|---|---|
| 出发点 | 从 **VGGT** 出发，把时序全局注意力换成因果 | 从 **DUSt3R 式 pointmap 回归**出发，重构成 decoder-only 因果 Transformer |
| 注意力结构 | 时空解码器交替「帧内空间双向 + 跨帧时序因果」 | 单一 decoder 内「帧内 self-attn + 对历史帧 causal cross-attn」 |
| 权重初始化 | 只有一条路：VGGT-1B | **两个版本**：STream3Rα（DUSt3R 初始化，≈23 FPS）/ STream3Rβ（VGGT 初始化，精度更高，≈13 FPS） |
| 因果化掉的精度怎么补 | **双向教师蒸馏**（本篇的技术负重所在，表 9 证明不可或缺） | **不做蒸馏**，靠直接训练 + 强 backbone 先验 |
| 坐标系定义方式 | 沿用 VGGT 的相机 token 机制 | 首帧注入 **register token** 显式定义 canonical 坐标系 |
| 记忆机制 | KV cache，不压缩不遗忘，显存线性无界 | 同为因果 attention，可用 KV cache 与滑窗 |
| 自我定位 | 「VGGT 的流式版本」 | 「把多视图重建类比成语言建模」，强调复用 LLM 训练/推理基建 |
| 许可证 | **CC BY-NC-SA 4.0**（代码）/ cc-by-nc-4.0（权重） | **NTU S-Lab License 1.0** |

**一句话区分**：STream3R 主张的是**范式类比**（帧即 token，重建即 next-token 式因果生成），架构是重构的；StreamVGGT 主张的是**具体模型的因果化改写**，架构基本不动、靠蒸馏保精度。所以 STream3R 提供两个 backbone 版本（说明它是 backbone-agnostic 的因果重排），而 StreamVGGT 只能有一个（它的教师和学生是同一份权重）。

**完整对照表：**

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| **StreamVGGT**（本篇） | — | 因果 mask + 全量 KV cache + 双向教师蒸馏 | 短-中序列（≲50 帧）在线重建，要 point map 质量与闭环表现，且能接受非商用 |
| [VGGT](2025-vggt.md) | 同一架构母体、同一套头 | **双向全局注意力，离线**；每来新帧整段重算，平方增长 | 离线批处理，帧数固定、要最高位姿精度 |
| [STream3R](2025-stream3r.md) | 都用因果注意力做流式、都可 KV cache | 从 DUSt3R 侧重构、有 α/β 双 backbone、**不用蒸馏**、register token 定坐标系 | 想要更快（α ≈23 FPS）或想在 DUSt3R 血统上做二次开发 |
| [CUT3R](2025-cut3r.md) | 都是流式在线、都做 point map + 位姿 | **固定尺寸循环状态**（压缩即遗忘）；延迟近常数、显存近有界 | 长序列（≳50 帧）、显存吃紧、要稳定帧率；闭环精度可放宽（表 11 差 10 倍） |
| [TTT3R](2025-ttt3r.md) | 流式、有界内存 | 用**测试时训练**更新状态来压低漂移斜率 | 长序列且关心累积漂移，愿付测试时更新的开销 |
| [WinT3R](2025-wint3r.md) | 流式 | **滑动窗口 + 全局 token 池**，窗口内重建再全局对齐 | 需要显式窗口控制与全局池化折中的场景 |
| [Spann3R](2024-spann3r.md) | 流式、记忆机制 | 更早的记忆 token 路线，精度明显落后（7-Scenes Acc 0.298） | 一般不推荐，作为历史对照 |

**三条最值得记住的差异：**

- **对 VGGT：是接口差别，不是能力差别。** VGGT 的输出是全序列的函数，StreamVGGT 的输出是前缀的函数（2.3 公式 (1) vs (2)）。后者永远不可能超过前者的信息量，蒸馏是逼近而非超越。ETH3D 上的反超是个未解释的异常。
- **对 CUT3R：精确记忆 vs 压缩记忆，交叉点在 10–20 帧。** StreamVGGT 不压缩历史所以闭环强得多（表 11 平移误差 0.0080 vs 0.0861 m），但显存线性无界；CUT3R 压缩历史所以长序列稳，但早期帧细节不可恢复。**这不是「更好」而是「序列多长」的问题**，短就选前者、长就选后者或前者加滑窗。
- **对 STream3R：蒸馏是不是必需的？** 两篇给出了相反答案——本篇表 9 证明在它的设定下蒸馏不可或缺（0.202 → 0.129），STream3R 不用蒸馏也拿到有竞争力的结果。我推测差别在于 STream3R 做了架构级重构并显式注入 register token 定义坐标系，而本篇尽量不动 VGGT 架构、于是因果化的失配只能靠蒸馏吸收。**这两篇放一起读，正好是「同一想法的两种成本结构」的对照实验**，比单读任何一篇都有信息量。

<!--SECTION:7-->

## 7. 复现判断

- Git 地址：<https://github.com/wzzheng/StreamVGGT>（2026-07-31 核实）
- **是否开源**：是，且完整度是本仓库流式重建线里最高的一档。
- **是否开源训练**：**是**。`src/train.py`（蒸馏训练，`train_criterion: DistillLoss()`）+ `src/finetune.py`（微调 VGGT，不含 track 头）+ `config/train.yaml` / `config/finetune.yaml` 全部公开。News 里明确记录 2025-07-13 放出训练/评测代码与蒸馏代码、07-14 放出 VGGT 微调代码。
- **是否开源评测**：**是**，四套齐全 —— `src/eval/monodepth`、`src/eval/video_depth`、`src/eval/mv_recon`、`src/eval/pose_evaluation`（含 `test_co3d.py` 与 pycolmap/pyceres/LightGlue 依赖说明），每套带 `run.sh`。**这是它比 [R³](2026-r3.md) 更好复现的关键差异**（R³ 评测代码至今未发布）。
- **数据预处理**：`datasets_preprocess/` 下约 30 个脚本覆盖全部训练集，另有 ARKitScenes / ScanNet / ScanNet++ 的 set 生成脚本与 DL3DV 合并脚本。流程对齐 CUT3R `docs/preprocess.md`。
- **权重可用性**：HuggingFace `lch01/StreamVGGT`（`checkpoints.pth` + `model.safetensors` + `config.json`，**非 gated**，2025-07-23 最后更新，543 次下载 / 13 likes），另有清华云盘镜像。**教师权重需另下** `facebook/VGGT-1B` 的 `model.pt`。在线 Demo：`huggingface.co/spaces/lch01/StreamVGGT`。
- **数据可获得性**：15 个数据集全部公开学术数据（无内部数据集），仓库不分发。训练数据按 CUT3R 流程预处理；评测数据（Sintel / Bonn / KITTI / NYU-v2 / ScanNet / 7-Scenes / NRGBD）按 MonST3R 与 Spann3R 的文档准备。**数据准备是整个复现里最重的一块**，估计比训练本身耗时。
- **许可证**：**CC BY-NC-SA 4.0（代码，已读 LICENSE.txt 正文核实）+ cc-by-nc-4.0（权重）**。非商用、且代码侧带 ShareAlike 传染性。教师权重 `facebook/VGGT-1B` 的许可我未核实，商用前必须单独确认。**结论：研究自由用，商用一律不行。**
- **预计环境成本**：
  - 推理：单卡即可，短序列显存约 2–7 GB（表 7）；建议装 FlashAttention-2（表 10 证明它是效率的必要组件之一）。
  - 训练：论文 4× A800 / 10 epoch / 7 天。**这是极低的门槛**，原因是从 VGGT-1B 权重起步、只做因果化适配。配置里 `gradient_checkpointing: False`、`batch_size: 1` × `num_views: 10`，显存需求以 A800（80 GB）为准；小显存卡需要开 checkpointing 或降分辨率档位。
  - 额外：教师推理要常驻一份 VGGT-1B，训练显存实际是「学生 + 教师」两份。
- **复现难度评估**：**推理 = 低；评测复现 = 中（脚本齐全，卡在数据准备）；训练复现 = 中（配方完整、成本低，卡在数据准备与教师权重）**。三档都不高，这在本仓库记录的前馈几何工作里少见。
- **已知的口径不一致（复现时会踩）**：
  1. **学习率**：论文正文 1e-6 vs `config/train.yaml` 的 `lr: 1e-5`，差 10 倍；实验名 `StreamVGGT_alpha0.1_lr1e-5_nog` 支持配置侧。**按配置走**。
  2. **数据集数量**：论文 13 / README 14 / 配置 15，按配置为准。
  3. **$\alpha$ 取值**：`DepthOrPmapLoss` 默认 `alpha=0.01`，实验名写 `alpha0.1`，配置应有覆盖但我未核到具体那行。
  4. **参数量**：论文写「约 950M 可训练（不含冻结 image backbone）」，与 VGGT-1B 的 1.26B 总量口径不同，自己 count 一次再引用。
- **最小复现路径**：
  1. 建 py3.11 环境，装 `requirements.txt`，下 `lch01/StreamVGGT` 权重放 `ckpt/checkpoints.pth`，跑 `python demo_gradio.py` 或直接用 HF Space 确认链路通。
  2. **先验证效率断言**（性价比最高的一步，不需要任何数据集）：自采一段 200+ 帧视频，逐帧喂入并记录单帧延迟与峰值显存曲线，验证表 7 的线性增长与表 8 的 25.3 GB @200 帧。同时量出**与 CUT3R 的交叉帧数**——这个数字直接决定选型。
  3. **复现表 10 的消融**：分别关掉 FlashAttention 与 KV cache 跑同一段 5 帧输入，自己确认「加速主要来自 cache 而非 kernel」。这一步只要改推理开关，不需数据。
  4. **复现表 8 的剪枝对照**：在同一段 200 帧上跑不剪枝 / 滑窗 50 / 滑窗 100 / K-nearest 50，验证「滑窗 50 精度与效率双赢」这个反直觉结论。这是本篇最有实用价值的一条结论，也最容易被漏掉。
  5. 准备 7-Scenes + NRGBD（Spann3R 文档流程），跑 `bash eval/mv_recon/run.sh` 对齐表 1 的 Acc/Comp/NC。仓库另有 `run_vggt.sh` 可同时跑教师，做学生-教师直接对照。
  6. 若要训练：先只挂 2–3 个已预处理好的数据集（CO3Dv2 + ScanNet 最省事）跑通 `accelerate launch --multi_gpu ./train.py --config-name train`，只验证 loss 下降与数据→模型→反传通路，不要把论文全量指标设为目标。
  7. **想做增量研究的方向**：换更强的教师重蒸一次（如 [π³](2026-pi3.md) 或 [DA3](2025-depth-anything-3.md)），因为 2.2 分析过学生上限锁在教师上——这是最短的改进路径，而且训练成本已被证明只有 4×A800×7 天。
- **是否值得复现**：**值得，且在流式重建线里优先级很高**。理由：(a) 训练 + 评测 + 预处理全公开，是本线里唯一能端到端复核的；(b) 成本低（4×A800）；(c) 它是 CUT3R 一线（压缩记忆）与因果 attention 一线（精确记忆）的分水岭样本，跑通它等于同时理解两条路线的取舍。**唯一硬约束是许可证——任何商用计划下直接放弃这条路。**

<!--SECTION:8-->

## 8. 后续动作

- [x] 完成 StreamVGGT 单篇深度分析
- [x] 核实开源状态（license / 训练代码 / 权重）：CC BY-NC-SA 4.0，训练+评测全开，权重非 gated
- [ ] 更新或创建 `comparisons/3d-reconstruction/streaming-3d-reconstruction.md`，把 StreamVGGT 与 STream3R / CUT3R / TTT3R / WinT3R / R³ 放同表，**并在表中显式标注「StreamVGGT ≠ STream3R」这个混淆点**
- [ ] 新建 `comparisons/3d-reconstruction/` 下一篇「记忆机制对照」：精确 KV cache（本篇）vs 循环压缩状态（CUT3R）vs 测试时更新（TTT3R）vs 显式 keyframe bank（R³），核心是表 11 闭环数据与表 7 交叉点
- [ ] 核实 `facebook/VGGT-1B` 教师权重许可，确认蒸馏产物的许可传导关系（本篇未核到）
- [ ] 回填未核到的项：ETH3D 评测协议、表 9 完整列、lr 口径（1e-6 vs 1e-5）、 $\alpha$ 覆盖位置
- [ ] 若做复现，创建 `reproductions/3d-reconstruction/streamvggt/README.md`，优先验证第 7 节路径 2–4（不需数据集的效率与消融验证）

<!--SECTION:Sources-->

## Sources

- Paper: <https://arxiv.org/abs/2507.11539>
- PDF: <https://arxiv.org/pdf/2507.11539>
- arXiv HTML v2: <https://arxiv.org/html/2507.11539v2>
- Project page: <https://wzzheng.net/StreamVGGT>
- GitHub: <https://github.com/wzzheng/StreamVGGT>
- README: <https://raw.githubusercontent.com/wzzheng/StreamVGGT/main/README.md>
- LICENSE（CC BY-NC-SA 4.0 正文）: <https://raw.githubusercontent.com/wzzheng/StreamVGGT/main/LICENSE.txt>
- 训练配置 `config/train.yaml`: <https://raw.githubusercontent.com/wzzheng/StreamVGGT/main/config/train.yaml>
- 损失实现 `src/dust3r/losses.py`: <https://github.com/wzzheng/StreamVGGT/blob/main/src/dust3r/losses.py>
- HuggingFace 权重: <https://huggingface.co/lch01/StreamVGGT>
- HuggingFace Demo Space: <https://huggingface.co/spaces/lch01/StreamVGGT>
- 教师权重 VGGT-1B: <https://huggingface.co/facebook/VGGT-1B>
