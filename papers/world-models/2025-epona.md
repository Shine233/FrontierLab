---
type: paper-analysis
title: "Epona: Autoregressive Diffusion World Model for Autonomous Driving"
short_name: "Epona"
year: 2025
venue: "ICCV 2025"
arxiv: "2506.24113"
paper_url: "https://arxiv.org/abs/2506.24113"
pdf_url: "https://arxiv.org/pdf/2506.24113"
code: "https://github.com/Kevin-thu/Epona"
github: "https://github.com/Kevin-thu/Epona"
open_source: true
license: "MIT"
training_open_source: "true"
oss_last_checked: 2026-08-03  # 2026-08-03 复核：Kevin-thu/Epona，默认分支 main，MIT，377 stars，最后 push 2025-07-22，69 blobs 含 LICENSE / requirements.txt / scripts/train_deepspeed.py / configs/dit_config_dcae_nuplan.py / configs/dit_config_dcae_nuscenes.py，推理与训练均开源。venue 由 arXiv Comments 字段确认为 ICCV2025
direction: [world-models]
method_family: [autoregressive-world-model, diffusion-transformer, rectified-flow, end-to-end-planning, latent-diffusion]
tasks: [driving-video-generation, trajectory-planning, world-modeling, long-horizon-video-prediction]
datasets: [nuScenes, NuPlan, NAVSIM, OpenDV]
metrics: [FID, FVD, L2-displacement-error, collision-rate, PDMS, NC, DAC, TTC, EP, inference-latency]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Tsinghua University, Xiaomi EV, University of Science and Technology of China]
key_idea: "把驾驶世界模型从「视频扩散一次生成固定长度未来」和「GPT 离散 token 逐 token 预测」两条路线之外拆成第三种：时间维自回归、空间维扩散。一个因果时空 Transformer（MST）把历史观测与轨迹压成紧凑潜表示 F，再由两个独立 DiT 分别在连续空间里预测下一帧图像（VisDiT）与未来轨迹（TrajDiT）。因为解耦了因果时序建模与细粒度未来生成，可自回归生成任意长视频（实测 120 秒 / 600 帧）；因为把轨迹规划从视觉生成里分解出来，MST+TrajDiT 可单独当实时运动规划器用。"
supersedes: []
builds_on: []
prerequisites: [basics-deep-learning#attention, basics-deep-learning#vit, basics-deep-learning#training-paradigms, basics-3d-geometry#camera-model]
updated: 2026-08-03
---

# Epona: Autoregressive Diffusion World Model for Autonomous Driving

<!--SECTION:prereq-->

## 前置知识

> 基础概念正文在 `learning/basics-*.md`，此处只说明「这篇论文哪里用到它」。仓库外的概念（扩散/rectified flow、DiT、DCAE、FID/FVD、PDMS）在下面就地解释，不另设锚点。

- [Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — **本篇的骨架**。MST 的全部机制就是「在时间维用带三角因果掩码的自注意力、在空间维用跨模态自注意力，两者交错堆叠」。不清楚 attention 的 mask 语义，就理解不了为什么加了 causal mask 之后第 $t$ 帧看不到未来、以及为什么这样能保住「历史→未来」的因果时序结构（2.2、2.3）。两个 DiT 的 dual-stream 阶段也是「各走各的 block、只在 attention 里互通」，同样是 attention 层面的设计。
- [Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — 图像被 DCAE 压成潜图后再展平成 $L = H \times W$ 个 patch token 送进 transformer， $L$ 的大小直接决定显存。本篇选 DCAE（下采样 32 倍）而不是常规 VAE（8 倍）的唯一动机就是把 $L$ 砍到 1/16，从而撑得起 10 帧历史条件（Table 7）。
- [训练范式：监督 / 自监督 / 对比学习](../../learning/basics-deep-learning.md#training-paradigms) — 本篇最关键的对外卖点是「零感知标注」：Table 3 里它的 Auxiliary Supervision 一栏是 None，规划能力完全来自「预测下一帧」这个自监督目标。要评估这个卖点的分量，需要知道自监督与 UniAD/VAD 那类需要 Map & Box & Motion 人工标注的监督范式在数据成本上差多少。
- [相机模型](../../learning/basics-3d-geometry.md#camera-model) — 弱依赖但影响解读。本篇只吃**单目前视**图像，动作 $a_{t-1\to t}$ 定义在 ego 坐标系里（朝向变化 + 平面位移）。没有多视角、没有显式 3D，所以它学到的「几何」是隐式的、并且受单目尺度不确定性影响；这解释了为什么它在 L2 上不如有 Box/Map 监督的方法（4.1）。

**就地补的外部概念**（后文直接用，不再解释）：

- **扩散模型 / rectified flow**：扩散模型学一条把高斯噪声搬运到数据分布的路径。Rectified flow 把这条路径**直接规定成直线** $x^{(t)} = (1-t)x^{(0)} + t\epsilon$，网络只需回归这条直线的速度 $x^{(0)} - \epsilon$，训练目标简单、采样步数可少（2.3 式 1-3）。
- **DiT（Diffusion Transformer）**：把扩散模型的去噪网络从 U-Net 换成 Transformer，条件信息通过 AdaLN 式的 modulation（scale & shift）注入。本篇 VisDiT 就是用这条 modulation 分支接收动作控制信号。
- **DCAE（deep compression autoencoder）**：一种把图像下采样 32 倍的自编码器，比常规 latent diffusion 用的 8 倍 VAE 少 16 倍 token。本篇用它的预训练 encoder，并额外微调一个「时序感知」decoder（Table 6）。
- **自回归漂移（autoregressive drift）**：训练时喂真实历史（teacher forcing），推理时喂自己生成的帧，两者分布不一致导致误差逐帧放大。这是 CoF 要解决的唯一问题（2.3、4.1）。
- **FID / FVD**：FID 比较生成帧与真实帧在 Inception 特征空间的分布距离，只看**逐帧画质**、对时序完全不敏感；FVD 换成视频特征网络，同时惩罚**时序不一致**（闪烁、结构跳变）。两者可以背离，本篇就是典型例子。
- **开环 vs 闭环评测**：nuScenes 的 L2 / 碰撞率是**开环**——喂真实历史、比预测轨迹与人类轨迹的差距，误差不会反馈进环境。NAVSIM 的 PDMS 是**非反应式闭环**——把预测轨迹在仿真里推演，用无责碰撞（NC）、可行驶区域合规（DAC）、碰撞时间（TTC）、舒适度（Comf.）、自车进展（EP）五项聚合打分，更接近实际驾驶质量。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**（证据：论文 3.2 节 + Fig. 3）：Epona 提出驾驶世界模型的**第三种建模范式**——时间维自回归、空间维整帧扩散。视频扩散式（Vista 等）建模「历史 + 固定长度未来」的全局时空联合分布，破坏了因果时序结构；GPT 式把图像离散化成 token 逐个预测，量化毁掉高频细节。Epona 保留连续潜表示、逐帧向前推，两头的毛病都绕开了。
- **结构上是「一个因果编码器 + 两个扩散解码器」**（证据：论文 4.1 实现细节）：2.5B 总参 = 12 层 multimodal spatiotemporal transformer（MST，1.3B，把历史压成紧凑潜表示 $F$ ）+ 12 层 next-frame prediction DiT（VisDiT，1.2B，画下一帧）+ 2 层 trajectory planning DiT（TrajDiT，仅 50M，出 3 秒轨迹）。两个 DiT 共享同一个 $F$、共享 rectified flow 目标、但各自异步去噪。
- **从零训练，不是微调视频大模型**（证据：论文 4.2 节明确对比）：Vista 那类方法微调在大规模数据上预训练过的视频扩散模型，Epona 的 next-frame DiT 是 from scratch 训的，训练数据只有公开的 NuPlan + nuScenes 700 场景。这条在读 Table 1 时是重要的可比性折扣项——它以更弱的数据/初始化拿到了更好的 FVD。
- **FVD 与生成长度大胜、FID 微输 Vista，且这个组合是有意义的**（证据：Table 1）：Ours FVD **82.8** vs Vista 89.4（-7.4%）、DrivingWorld 90.9；最长生成 **120s / 600 帧** vs Vista 15s / 150 帧、DrivingWorld 40s / 400 帧。但 FID **7.5** 略输 Vista **6.9**。FID 只看单帧画质、FVD 惩罚时序不一致，所以这组数字读作「单帧精细度略逊于微调过的大视频模型，时序连贯性和可持续长度显著更强」——正是世界模型该优先的方向。
- **零感知标注换来了全场最低碰撞率，但 L2 输给有监督方法**（证据：Table 3）：仅前视单目、辅助监督 None，L2 0.61/1.17/1.98/**1.25**，碰撞率 0.01/0.22/0.85/**0.36**（Avg 与 1s 两项都是表内最低）。GenAD 的 L2 更好（0.91 avg）但需要 Map & Box & Motion 三种标注，UniAD 的 1.03 需要五种。**推断**：碰撞率低而 L2 高，说明它学到的是「安全的、符合交通常识的行驶方式」，而不是「精确模仿这段录像里司机的具体走线」——这两件事在开环指标下是背离的。
- **NAVSIM 上纯相机 86.2 PDMS 超过含 lidar 的方法**（证据：Table 4）：Ours **86.2**（camera only）> DRAMA 85.5（camera+lidar）> PARA-Drive 84.6 = LAW 84.6 > TransFuser 84.0 > UniAD 83.4 > VADv2 80.9；人类 94.8。细项 NC 97.9 / DAC 95.1 / TTC 93.8 / Comf. 99.9 / EP 80.4，DAC（可行驶区域合规）是表内最高。
- **「世界模型帮规划」这件事有直接量化证据**（证据：Table 5）：关掉视频预测、只训轨迹分支，PDMS 从 86.2 掉到 **78.1**（-8.1），五个细项全跌（NC 97.9→94.5、DAC 95.1→89.7、TTC 93.8→88.1、EP 80.4→74.7）。这是本篇最有说服力的一张消融——共享潜表示 $F$ 里由视觉预测任务塞进去的世界知识，实打实转化成了规划质量。
- **Chain-of-Forward 抗漂移，且优势随时长单调扩大**（证据：Fig. 8）：自回归 40 帧内，w/ CoF 的 FID 从 9.05 涨到 18.54，w/o CoF 从 9.81 涨到 25.16；两条曲线差距从 0.76 单调扩大到 6.62。CoF 的技巧极便宜——不从纯噪声重采样，而用式 (7) 一步估出去噪潜表示当作自生成历史。
- **规划器可以真的实时，瓶颈全在画面**（证据：Table 2，单张 4090，3 秒轨迹 + 512×1024 图像）：MST ~0.02s（只跑一次）、TrajDiT 10 步 ~0.03s / 100 步 ~0.3s、VisDiT 10 步 ~0.3s / 100 步 ~2s。因为 TrajDiT 只有 50M，MST + TrajDiT 组合可到 ~0.05s（20 Hz 量级）；一旦要出图，VisDiT 就是唯一瓶颈。
- **开源状态好**（证据：2026-08-03 复核）：`Kevin-thu/Epona`，MIT，377 stars，含 `scripts/train_deepspeed.py` 与 nuScenes / NuPlan 两套 DiT config，**推理与训练均开源**。这是本仓库 world-models 方向里少见的可完整复现条目。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

**问题定义**。给定一段前视单目历史观测 $\{O\_t\}\_{t=1}^{T}$ 与对应的历史驾驶轨迹 $\{a\_{t-1\to t}\}\_{t=1}^{T}$，驾驶世界模型要预测未来动态。论文要求这个模型同时满足三件事，而已有方法总有一件做不到：

1. **可生成任意长度的未来**（做长时序 rollout、闭环仿真）；
2. **保住连续视觉细节**（不因量化损失高频结构）；
3. **能同时输出可用的多步轨迹规划**（而不是只出画面，或只能出下一步动作）。

**输入 / 输出**：

- 输入：10 帧连续前视图像（512×1024）+ 对应历史轨迹；可选地外部给定未来动作 $a_{T\to T+1}$ 做可控生成。
- 输出：下一帧图像 $\hat{O}_{T+1}$ （自回归重复即得任意长视频）+ 未来 $N$ 帧位姿轨迹（论文用 3 秒规划视野；NAVSIM 设定下是看 2 秒历史出 4 秒未来）。
- 动作定义： $a\_{t\_1 \to t\_2} := (\Delta\theta, \Delta x, \Delta y) \in \mathbb{R}^3$，即朝向变化加 ego 坐标系下的相对平面位移，并规定 $a\_{0\to 1} = (0,0,0)$。**注意这是 3 自由度的平面运动，没有高度、俯仰、滚转**。

**已有两条路线各自的死结**（论文 3.2 节，全文最重要的立论）：

- **视频扩散式**（Vista、Drive-WM、DriveDreamer 等）建模 $p(\{O_{T+i}\}_{i=1}^{n},\ \{O_t, a_t\}_{t=1}^{T})$，即历史与**固定长度**未来的全局时空联合分布。论文的批评是：这个分解**破坏了历史观测与未来预测之间的因果时序结构**，模型没有「逐时刻构造局部分布」的机制，因此既难建模真实世界的渐进动态，也生不出灵活长度的长视频；更要命的是它缺多模态预测机制，做轨迹规划无从下手。
- **GPT 式**（GAIA-1、DrivingGPT、DrivingWorld 等）把图像离散化成 token 序列 $O\_t = [t\_1, \ldots, t\_L]$ 后建模 $\prod\_{i=1}^{L} p(t\_i \mid t\_{<i}, \{O\_t, a\_t\}\_{t=1}^{T})$。论文的批评有两层：**逐 token 独立建模削弱了空间相关性**，**量化过程破坏高频细节**；此外自回归 transformer 的因果性天生只让它预测「下一个动作」，难以一次性规划长视野轨迹。

**Epona 的分解**：拆成一个策略和一个下一帧分布，

$$\pi\big(\{a_{T \to T+i}\}_{i=1}^{n} \mid \{O_t, a_{t-1\to t}\}_{t=1}^{T}\big), \qquad p\big(O_{T+1} \mid \{O_t, a_{t-1\to t}\}_{t=1}^{T},\ a_{T\to T+1}\big).$$

时间维仍是自回归（因果结构在），空间维是**整帧一次性扩散**（不逐 token、不量化，空间相关性和细节都在）。且下一帧的条件动作既可来自 TrajDiT 的预测，也可由外部给定——这一条同时买到了「动作可控仿真」和「模型自主 rollout」两种模式。

![图：三种世界模型建模范式对比。上：GPT 式先量化成离散 token 再逐 token 自回归；中：视频扩散式一次同时生成固定长度的 n 帧未来；下：Epona 在连续空间里逐帧自回归地扩散出精细未来。来源：arXiv 2506.24113, Epona: Autoregressive Diffusion World Model for Autonomous Driving（Figure 3）](../../assets/world-models/2025-epona/formulation-compare.png)

**目标场景**：长时序驾驶视频生成与闭环仿真、轨迹可控的极端场景合成（Fig. 6：直行/左转/右转指定轨迹生成对应画面）、端到端实时运动规划、以及作为副产品的交通世界知识验证（Fig. 1C：模型自己学会「红灯前减速停车、绿灯起步」）。

**与现有方法的本质差异**：不是把某个视频模型改得更长、更快，而是换了概率分解。论文自己也点出与 Diffusion Forcing / FIFO-Diffusion 的关系——那些工作也在视频扩散里做逐帧噪声调度和因果网络，但 Epona 把架构重定义成**两阶段端到端框架**，让运动规划与下一帧生成成为同一个潜表示上的两个并行解码任务。

<!--SECTION:overview-->

## 2. 方法概览

**核心想法一句话**：把「理解历史」和「生成未来」彻底分家——用一个带因果掩码的时空 transformer 把任意长历史压成一个**紧凑潜表示** $F$，然后让两个独立的 rectified-flow DiT 各自从 $F$ 出发、异步去噪，一个出下一帧图像、一个出未来 3 秒轨迹。历史的因果性由前者保证，未来的细粒度由后者保证，两者只通过 $F$ 这一个接口耦合。

**一句话 pipeline**：

10 帧历史图像 → DCAE encoder 压成潜图 $\{Z\_t\}$ （下采样 32 倍）→ 与历史动作序列沿空间维 concat、加时间位置编码 → MST（causal temporal layer 与 multimodal spatial layer 交错 12 层）→ 取**最后一帧**的潜嵌入 $F$ → 分两路：TrajDiT 以 $F$ 为条件去噪出 3 秒轨迹；VisDiT 以 $F$ + 动作控制 $a\_{T\to T+1}$ （来自 TrajDiT 或用户）为条件去噪出 $\hat{Z}\_{T+1}$ → temporal-aware DCAE decoder 解出 $\hat{O}\_{T+1}$ → 把 $\hat{O}\_{T+1}$ 接回历史窗口，重复。

**三个必须一起看的设计选择**：

1. **为什么要 DCAE 而不是常规 VAE**：常规 latent diffusion 的 VAE 下采样 8 倍，DCAE 下采样 32 倍，潜 token 少 16 倍。少 token 直接换来「能条件在 10 帧历史上」（Table 7 显示 10 帧比 2 帧的 FVD40 好 28.8 个点），这是论文明说的动机——不是为了省钱，是为了买历史长度。代价论文也承认（补充材料 B）：MagicDriveDiT 用专门的 3D-VAE 画质稍好，他们把差距归因于 DCAE 的高压缩带来的额外视觉伪影。
2. **为什么 TrajDiT 只给 50M**：轨迹是 $N \times 3$ 的低维信号，不需要大容量；小模型换来的是「MST + TrajDiT 可当独立实时规划器」这条产品级能力（Table 2）。
3. **为什么两个 DiT 要分开而不是一个多模态 DiT**：分开才能**按需关掉一路**。做规划就只跑 TrajDiT（省掉 VisDiT 的 0.3~2s）；做可控仿真就只跑 VisDiT（动作由人给）。论文把这一点称作 asynchronous multi-modal generation。

<!--SECTION:arch-->

### 2.1 架构解析

![图：Epona 方法总览。DCAE encoder 把条件帧编码成潜表示，与历史轨迹一起进入 multimodal spatiotemporal transformer 得到 compact latent，再由 next-frame prediction DiT 与 trajectory planning DiT 分别生成下一帧与未来轨迹；chain-of-forward 把自生成帧接回条件窗口。来源：arXiv 2506.24113, Epona: Autoregressive Diffusion World Model for Autonomous Driving（Figure 2）](../../assets/world-models/2025-epona/overview.png)

**模块分解表**（参数量与耗时来自论文 4.1 与 Table 2）：

| 模块 | 层数 / 参数 | 输入 | 输出 | 职责 | 每步耗时（4090） |
|---|---|---|---|---|---|
| DCAE encoder（预训练，冻结） | 外部 | 512×1024 图像 | 下采样 32 倍的潜图 $Z_t$ | 把图像压成紧凑连续潜表示，token 数比 8 倍 VAE 少 16 倍 | 未报告 |
| MST（multimodal spatiotemporal transformer） | 12 层 / 1.3B | $\{Z\_t\}\_{t=1}^{T}$ + $\{a\_{t-1\to t}\}\_{t=1}^{T}$ | 紧凑历史潜表示 $F \in \mathbb{R}^{B\times (L+3)\times D}$ | 交错的因果时间注意力与跨模态空间注意力，把历史压成单帧宽度的表示 | ~0.02s（整轮只跑一次） |
| TrajDiT | 2 层 / 50M | $F$ + 噪声轨迹 | 未来 $N$ 帧位姿轨迹（3 秒） | 用 rectified flow 在连续空间里出多步轨迹 | 10 步 ~0.03s / 100 步 ~0.3s |
| VisDiT | 12 层 / 1.2B | $F$ + 噪声潜图 + 动作控制 $a\_{T\to T+1}$ | $\hat{Z}\_{T+1}$ | 整帧扩散出下一帧潜表示，动作经 modulation 分支注入 | 10 步 ~0.3s / 100 步 ~2s |
| Temporal-aware DCAE decoder | 微调（encoder 冻结） | $\hat{Z}\_{T+1}$ 及邻帧 | $\hat{O}\_{T+1}$ 图像 | 在 DCAE decoder 前插时空自注意力层，抑制逐帧解码造成的闪烁 | 未报告 |
| **合计** | **2.5B** | | | | 出图约 2.35s（100 步）；只规划约 0.32s（100 步）或 ~0.05s（10 步） |

**MST 的数据流**（论文 3.3 节，einops 记法，逐步说明）：

1. 把展平的视觉潜 patch $Z \in \mathbb{R}^{B\times T\times L\times C}$ 与动作序列 $a \in \mathbb{R}^{B\times T\times 3}$ 各自投影到嵌入空间；
2. 沿**空间维**（不是时间维）concat 两者，加时间位置编码，得 $E \in \mathbb{R}^{B\times T\times (L+3)\times D}$。注意 $L+3$ 里那个 3 就是动作的三个分量，动作是被当成 3 个额外的「空间 token」塞进去的；
3. `E ← rearrange(E, (b t) l c → (b l) t c)`，把时间放到序列维；
4. `E ← CausalTemporalLayer(E, CausalMask)`，每个空间位置沿时间做带三角因果掩码的注意力——第 $t$ 帧只能看 $\le t$；
5. `E ← rearrange(E, (b l) t c → (b t) l c)`，把空间放回序列维；
6. `E ← MultimodalSpatialLayer(E)`，帧内做跨模态（视觉 patch ↔ 动作 token）空间注意力；
7. 3-6 交错重复 12 层；
8. 取**最后一帧**的潜嵌入 $F \in \mathbb{R}^{B\times (L+3)\times D}$ 作为下一阶段唯一的历史接口。

**这套 rearrange 的三个设计理由**：

- **省显存**。full-sequence attention 的序列长度是 $T \times (L+3)$，复杂度 $O(T^2 L^2)$；拆成时间维（ $O(T^2)$，每个空间位置独立）与空间维（ $O(L^2)$，每帧独立）后是 $O(T^2 L + T L^2)$。论文明说这是相对 full-sequence attention 显著降低显存的原因，也是能吃下 10 帧历史的第二个前提（第一个是 DCAE）。
- **天然支持可变长历史**。因果掩码 + 时间位置编码意味着 $T$ 不必固定；Table 7 里 2 / 5 / 10 帧是同一架构的不同设定。
- **把历史压成「一帧宽」的表示**。只取最后一帧的 $F$ 交给下游，意味着两个 DiT 面对的条件长度与历史长度**无关**——历史再长，VisDiT 的计算量不变。这是长时 rollout 能便宜的关键。

**两个 DiT 的 Dual-Single-Stream 结构**（论文 3.3 + 补充材料 A / Fig. 9）：

- **dual-stream 阶段**：条件流（ $F$ ）与数据流（噪声轨迹或噪声潜图）各走各的 transformer block，**只在 attention 里互通**（各自 Norm → Scale & Shift → QK-Norm，然后共享一次带 2D RoPE 的 attention，再各自 Gate + MLP）。这样条件表示不会被噪声污染。
- **single-stream 阶段**：两路 concat 后进同一串 block，做彻底融合。
- **VisDiT 独有的 modulation 分支**：动作控制 $a_{T\to T+1}$ 被映射成 scale & shift 参数做自适应调制（DiT 的标准 AdaLN 式条件注入）。TrajDiT 没有这一支——它的输出**就是**动作，不需要动作条件。
- timestep 也走 modulation。TrajDiT 与 VisDiT「架构近乎一致」，差别只有层数（2 vs 12）与这条动作控制分支。

<!--SECTION:principle-->

### 2.2 核心原理

**为什么这套分解 work——把「时序」和「空间」交给各自擅长的机制**。

自回归 transformer 擅长建模「一个序列如何一步步演化」，但它只会在**离散符号**上工作，逼它处理图像就得量化，量化就毁细节。扩散模型擅长在**连续高维空间**里一次性生成结构一致的样本，但它没有天然的时间因果概念，把整段视频塞进一次联合去噪就等于宣布「未来的长度在建模时就定死了」。Epona 的做法是把两者按**维度**切开：

- **时间维交给因果自回归**：MST 的 causal temporal layer 保证第 $t$ 帧只依赖 $\le t$，这条链可以无限延长，所以生成长度不再是架构常数。这是 120s / 600 帧的**结构性**来源，不是靠 noise rescheduling 或 overlapped rollout 这类后处理凑出来的（论文 2.2 节明确批评了那类做法「无法解决模型固有约束，长视频里常出现不一致和突变」）。
- **空间维交给整帧扩散**：VisDiT 一次去噪整张潜图，帧内所有位置在同一个去噪过程里互相协商，空间相关性天然保住；又因为潜表示是**连续的**，不存在量化损失。

**三个关键归纳偏置**：

1. **「历史可压缩成定长表示」**。取 $F$ 为最后一帧的潜嵌入，等价于假设「所有该记住的历史，都能塞进一帧宽度的表示里」。这是效率的来源（下游计算与历史长度解耦），也是天花板的来源（Table 7 显示历史从 5 帧加到 10 帧仍有大幅收益，说明 $F$ 的容量还没饱和；论文说 10 帧是他们这个设定下的上限，那更像是算力约束而非表征约束——**这是我的推断**）。
2. **「动作与视觉是同一序列上的两种 token」**。动作被沿空间维 concat 成 3 个 token，和视觉 patch 一起过 spatial layer。这让「运动」和「画面」在编码阶段就相互条件化——车怎么动决定画面怎么变，画面里有什么决定车该怎么动。Table 5 的 8.1 PDMS 落差就是这个偏置的兑现。
3. **「未来轨迹应一次出多步，而不是逐步 rollout」**。TrajDiT 直接输出 $N \times 3$ 的整段轨迹。论文在补充材料 B 强调这一点是与 GAIA-1 / DrivingGPT / ADriver-I 的本质区别之一：那些方法交错生成单步图像与单步动作，Epona 一次出完整 $N$ 步。对实时规划来说这很关键——规划器不需要为了拿到 3 秒后的轨迹而先生成 3 秒的画面。

**与视频扩散式的本质区别**：不是「更长」而是「长度不再是建模变量」。视频扩散式把 $n$ 写进了概率分解里 $p(\{O\_{T+i}\}\_{i=1}^{n}, \cdot)$， $n$ 一变整个分布就变；Epona 的分解里只有 $p(O\_{T+1} \mid \cdot)$， $n$ 是推理时反复调用的次数。**推论**：这也解释了 FID 为什么会输给 Vista——Vista 在联合分布里可以「为了整段好看而牺牲某一帧」，也享有大规模预训练视频模型的画质底子；Epona 每一帧都是独立一次去噪、且 from scratch 训的，单帧精细度自然吃亏，但换来了时序上不会崩。

**与 GPT 式的本质区别**：不是「更大」而是「不量化 + 一次出整帧」。GPT 式的 $\prod_i p(t_i \mid t_{<i}, \cdot)$ 把一帧内部也做成了自回归链，这既引入 $L$ 倍的串行成本，又让空间相关性只能通过链式条件间接传递。Epona 把帧内变成一次并行扩散， $L$ 从串行长度变成并行宽度。

**与 Diffusion Forcing / Transfusion / JanusFlow 的区别**（论文自陈）：Diffusion Forcing 类工作也做逐帧噪声调度 + 因果网络，但没有把架构重定义成两阶段端到端框架，也不联合出运动规划。Transfusion / JanusFlow 是「token 级文本自回归 + 图像扩散」，Epona 是「**帧级潜表示**自回归 + 扩散」，且要解决视频输入输出的时序动态与连贯性，论文认为这更难。

<!--SECTION:formula-->

### 2.3 关键公式解析

**式 (1)：扩散过程的 ODE 形式**

$$dx^{(t)} = v_\Theta(x^{(t)}, t)\, dt, \quad t \in [0, 1].$$

- $x^{(t)}$：时刻 $t$ 的状态。**注意本文的时间约定是反的**： $t=1$ 是纯噪声（ $x^{(1)} \sim p_1 = \mathcal{N}(0, I)$ ）， $t=0$ 是数据（ $x^{(0)}$ 来自目标分布）。
- $v_\Theta$：由参数 $\Theta$ 的神经网络给出的速度场，即「在状态 $x^{(t)}$、时刻 $t$ 应该往哪个方向搬多快」。
- 含义：生成就是从 $t=1$ 沿这个速度场积分到 $t=0$。采样步数就是这条 ODE 的离散化步数（本文默认 100 步，Table 2 也报了 10 步）。

**式 (2)：rectified flow 的直线路径**

$$x^{(t)} = (1-t)\, x^{(0)} + t\epsilon, \quad \epsilon \sim \mathcal{N}(0, I).$$

- 不学路径、**直接规定路径是一条直线**：数据 $x^{(0)}$ 与噪声 $\epsilon$ 的线性插值。 $t=0$ 时全是数据， $t=1$ 时全是噪声。
- 这条直线的速度是常数： $\frac{d}{dt}x^{(t)} = \epsilon - x^{(0)}$。所以网络要回归的目标是已知的闭式量，不需要像 DDPM 那样推导复杂的方差调度。这是 rectified flow 「训练与采样都更高效」的来源。

**式 (3)：rectified flow 损失**

$$\mathcal{L}_{RF} = \mathbb{E}_{x^{(0)}, \epsilon, t}\big[\lVert v_\Theta(x^{(t)}, t) - (x^{(0)} - \epsilon)\rVert^2\big].$$

- 目标 $(x^{(0)} - \epsilon)$ 是式 (2) 那条直线速度的**反号**（本文用「从噪声指向数据」的方向约定，符号与 $\frac{d}{dt}x^{(t)}$ 相反，这只是约定不影响求解）。
- 期望对三样东西取：数据样本、噪声、以及**随机采到的时刻 $t$**。也就是说一次前向只训一个随机 $t$ 上的速度，网络必须对整段 $[0,1]$ 都学会。

**式 (4)：轨迹分支的 flow loss**

$$\mathcal{L}_{traj} = \mathbb{E}_{a, \epsilon, t}\big[\lVert v_{traj}(a^{(t)}, t) - (a - \epsilon)\rVert^2\big].$$

- $a \in \mathbb{R}^{B \times N \times 3}$：真值未来轨迹， $B$ 是 batch， $N$ 是规划视野的帧数，3 是 $(\Delta\theta, \Delta x, \Delta y)$。
- $a^{(t)}$：按式 (2) 给 $a$ 加噪后的轨迹。
- $v\_{traj}$ 隐式地以 $F$ 为条件（论文原文「predicts velocity $v\_{traj}$ conditioned on $F$ 」，条件项在符号里省略了）。
- **这里的关键观察**：轨迹和图像用了**完全相同**的目标函数形式，只是张量形状差了几个数量级（ $N \times 3$ vs $L \times C$ ）。论文把这称为「both streams share flow-matching objectives conditioned on the same temporal latent, ensuring alignment while preserving modality-specific optimizations」——共享目标保对齐，独立网络保各模态特性。

**式 (5)：视觉分支的 flow loss**

$$\mathcal{L}_{vis} = \mathbb{E}_{Z_{T+1}, \epsilon, t}\big[\lVert v_{vis}(Z_{T+1}^{(t)}, t) - (Z_{T+1} - \epsilon)\rVert^2\big].$$

- $Z_{T+1}$：**下一帧**（不是整段未来）的 DCAE 潜表示，就是这个下标 $T+1$ 让它成了 next-frame prediction 而非 video prediction。
- $v\_{vis}$ 同时以 $F$ 与动作 $a\_{T\to T+1}$ 为条件（后者经 modulation 分支）。

**式 (6)：总损失**

$$\mathcal{L} = \mathcal{L}_{traj} + \mathcal{L}_{vis}.$$

- **没有权重系数**，直接相加，整个世界模型端到端联合优化。这在实践上略反直觉——两项的量纲和梯度尺度未必匹配（轨迹是米/弧度量级的低维回归，潜表示是高维特征）。论文没有讨论是否做过归一化或调权重，**这是复现时第一个要盯的隐藏细节**（我的推断）。

**式 (7)：Chain-of-Forward 的一步去噪估计**

$$\hat{x}^{(0)} = x^{(t)} + t\, v_\Theta(x^{(t)}, t).$$

- 这是本篇最省钱的一个技巧。把式 (2) 与式 (3) 的目标代进去验证一下：若网络完美， $v_\Theta = x^{(0)} - \epsilon$，则 $x^{(t)} + t(x^{(0)} - \epsilon) = (1-t)x^{(0)} + t\epsilon + t x^{(0)} - t\epsilon = x^{(0)}$。**恰好精确**——这是 rectified flow 直线路径的特有便利，路径是直的，所以一步外推就能落到端点。换成 DDPM 那种弯曲路径就没这个性质。
- 用途：CoF 要拿「模型自己生成的帧」当历史续训，但如果老老实实从纯噪声跑 100 步采样，训练成本会炸。用式 (7) 一步估出 $\hat{x}^{(0)}$，成本只有一次前向。
- 代价（**我的推断，论文未讨论**）：一步估计的 $\hat{x}^{(0)}$ 与真正 100 步采样出的帧在分布上并不等同——前者更平滑、缺高频。所以 CoF 模拟的「推理噪声」与真实推理噪声只是近似匹配。这可能解释了为什么 Fig. 8 里 w/ CoF 的 FID 仍然随帧数上涨（9.05 → 18.54），只是涨得慢——漂移被压制而非消除。

**MST 数据流的形式化**（论文 3.3 节，einops 记法）：

$$
\begin{aligned}
E &\leftarrow \mathrm{rearrange}\big(E,\ (b\ t)\ l\ c \to (b\ l)\ t\ c\big) \\
E &\leftarrow \mathrm{CausalTemporalLayer}(E,\ \mathrm{CausalMask}) \\
E &\leftarrow \mathrm{rearrange}\big(E,\ (b\ l)\ t\ c \to (b\ t)\ l\ c\big) \\
E &\leftarrow \mathrm{MultimodalSpatialLayer}(E)
\end{aligned}
$$

- $E \in \mathbb{R}^{B \times T \times (L+3) \times D}$：视觉潜 patch 与动作 token 沿空间维 concat 后加了时间位置编码的序列。 $B$ batch、 $T$ 条件帧数、 $L = H \times W$ 单帧展平潜 token 数、 $D$ 嵌入维度、 $C$ 是投影前的潜通道数。那个 $+3$ 是三个动作分量各占一个 token。
- 第 1 行 `(b t) l c → (b l) t c`：把 batch 与时间的合并维拆开、把 batch 与空间合并，于是**序列维变成时间**。每个空间位置得到一条长度 $T$ 的独立时间序列。
- 第 2 行：在这条时间序列上做带三角 CausalMask 的注意力。三角掩码即 $\mathrm{mask}[i,j] = -\infty$ 当 $j > i$，保证第 $i$ 帧看不到之后的帧。
- 第 3 行：换回来，**序列维变成空间**。
- 第 4 行：帧内做跨模态空间注意力，视觉 patch 与动作 token 在同一个注意力里互相看。
- 交错重复 12 层后取 $F = E[:, T] \in \mathbb{R}^{B \times (L+3) \times D}$，即最后一帧的切片。
- **复杂度对比**：full-sequence attention 是 $O\big(T^2 (L+3)^2\big)$；这套拆分是 $O\big(T^2 (L+3) + T (L+3)^2\big)$。以 $T=10$ 为例约省一个数量级，且省的部分正是随历史长度平方增长的那块。

<!--SECTION:training-->

### 2.4 训练与推理细节

**训练配置表**（全部来自论文 4.1 节，未标注即论文原文）：

| 项 | 值 | 备注 |
|---|---|---|
| 总参数 | 2.5B | MST 1.3B / VisDiT 1.2B / TrajDiT 50M |
| 训练数据 | NuPlan 公开视频 + nuScenes 700 场景 | **from scratch**，不微调任何预训练视频扩散模型 |
| 图像分辨率 | 512×1024（统一 resize） | 前视单目 |
| 目标函数 | rectified flow， $\mathcal{L} = \mathcal{L}_{traj} + \mathcal{L}_{vis}$ | 无权重系数，端到端 |
| 硬件 | 48× NVIDIA A100 | |
| 训练时长 | 约两周 | 折算约 16000 GPU·小时（**我的估算**：48 × 14 × 24） |
| 迭代数 | 600k | |
| Batch size | 96 | 即每卡 2 |
| 优化器 | AdamW，lr $1\times 10^{-4}$，weight decay $5\times 10^{-2}$ | 未报告 warmup / 调度策略 |
| CoF 频率 | **每 10 步做一次**，每次做 **3 次前向** | 即约 10% 的迭代带 CoF，额外开销约 +20~30%（**我的估算**） |
| 条件帧数 | 10 | Table 7 的消融结论，论文称是该设定下的上限 |
| DCAE encoder | 预训练、**冻结** | |
| DCAE decoder | 微调（加时空自注意力层） | 「maximize pretrained parameters while minimizing architectural changes」 |
| 规划视野 | 3 秒（NAVSIM 设定下：看 2 秒历史出 4 秒未来） | |

**Chain-of-Forward 的执行流程**（论文 3.4 节 + Fig. 4）：

1. 正常一步：喂真值历史，按式 (2) 加噪、算式 (4)(5)(6) 的 loss、反传。
2. 每 10 步触发一次 CoF：连做 3 次前向。第 $k$ 次前向用式 (7) 一步估出 $\hat{x}^{(0)}$ （可以是图像潜表示，也可以是轨迹——论文 Fig. 4 的图注明确说「 $x$ can be either image latents or trajectories」）。
3. 把 $\hat{x}^{(0)}$ 与之前的条件帧拼成新的历史窗口，进入第 $k+1$ 次前向，自回归地生成后续帧。
4. 这样训练过程中模型就见过「以自己的输出为历史」的场景，teacher forcing 与推理采样之间的分布差被主动缩小。

论文把这个策略与 GameNGen / DrivingWorld 的做法对比：那两者用**噪声增强**和**随机 token dropout** 来近似推理误差，属于「人为造噪模拟」；CoF 是**让模型直接学真实的推理误差**，且不绑定特定架构（论文称其为 general strategy）。

![图：训练过程概念示意。Epona 输出经 rectified flow loss 监督，而 chain-of-forward 把模型自己的一步去噪估计接回输入，形成一条前向链。来源：arXiv 2506.24113, Epona: Autoregressive Diffusion World Model for Autonomous Driving（Figure 4）](../../assets/world-models/2025-epona/chain-of-forward.png)

**推理流程**（论文 3.3 末 + 4.1）：

1. 取最近 10 帧历史（首轮是真实条件帧，之后是自己生成的）+ 对应动作序列 → MST 前向一次 → 得 $F$。**MST 每轮只跑一次，~0.02s**。
2. TrajDiT：从高斯噪声出发，以 $F$ 为条件迭代去噪（默认 100 步）→ 3 秒未来轨迹。
3. VisDiT：从高斯噪声出发，以 $F$ 与动作 $a\_{T\to T+1}$ 为条件迭代去噪 → $\hat{Z}\_{T+1}$。动作**二选一**：TrajDiT 预测的（自主 rollout 模式）或用户给的（可控仿真模式，Fig. 6 的直行/左转/右转就是这么做的）。
4. temporal-aware DCAE decoder 解码 → $\hat{O}_{T+1}$。
5. 滑动历史窗口，回到 1。

**推理耗时表**（Table 2，单张 4090，生成 3 秒轨迹 + 一张 512×1024 图像，每模块单独计时）：

| DiT 采样步数 | MST | TrajDiT | VisDiT | 只规划（MST+TrajDiT） | 完整出图 |
|---|---|---|---|---|---|
| 10 | ~0.02s | ~0.03s | ~0.3s | **~0.05s（≈20 Hz）** | ~0.35s |
| 100 | ~0.02s | ~0.3s | ~2s | ~0.32s（≈3 Hz） | ~2.35s |

（末两列是我按论文数字相加得到的推断，论文只报了单模块耗时。论文正文声称规划可达 20 Hz，与 10 步那一行吻合。）

三条读法：**MST 的开销可以忽略**（0.02s，且与历史长度无关，因为它把历史压成了定长 $F$ ）；**TrajDiT 的 50M 参数量是 20 Hz 规划的直接原因**；**VisDiT 是唯一瓶颈**，100 步下占了 85% 的时间。论文所有实验用 100 步；如果只做规划，把 VisDiT 整个关掉即可，这正是模块化设计的收益。

<!--SECTION:contrib-->

## 3. 关键贡献

按「论文自陈 → 我的分量判断」两栏读：

1. **解耦时空分解（decoupled spatiotemporal factorization）** — 论文列为第一贡献。把时序动态建模从细粒度未来生成里剥出来：GPT 风格的因果注意力 transformer 在压缩潜空间里处理时序，双生 DiT 分别处理空间渲染与轨迹生成。**分量判断：这是全篇真正的立论**，3.2 节那三个概率分解式是理解本篇的钥匙。它不是一个 trick，而是重新回答了「驾驶世界模型该建模什么分布」。120s 生成长度是这个分解的**推论**，不是独立贡献。
2. **异步多模态生成（asynchronous multi-modal generation）** — 两个专用 DiT 通过并行去噪过程，异步生成 3 秒轨迹与单张下一帧；共享 flow-matching 目标与同一个时序潜表示保对齐，独立网络保各模态特性。**分量判断：这是最有产品价值的一条**。它买到了「同一个模型既是世界模型又是规划器、且规划路径可单独跑到 20 Hz」。Table 5 的 -8.1 PDMS 证明这不是简单的多任务拼装，而是共享 $F$ 确实在双向获益。
3. **Chain-of-Forward 训练策略** — 用式 (7) 的一步去噪估计把自生成帧接回历史，让模型在训练中直接学会应对推理误差。**分量判断：工程价值高、理论深度中等**。相比 GameNGen / DrivingWorld 的噪声增强与 token dropout，CoF 更「对症」（学真实误差而非模拟误差），且论文强调它不绑架构。但 Fig. 8 显示它只是**减缓**漂移（FID 仍从 9.05 涨到 18.54），没有解决。它也依赖 rectified flow 直线路径才有那个「一步外推恰好精确」的便利——在非直线路径的扩散上要重新设计。
4. **Temporal-aware DCAE decoder** — 论文列为次要贡献（3.5 节）。在冻结的 DCAE decoder 前插时空自注意力层，encoder 保持不动，缓解逐帧解码的闪烁。**分量判断：这是必要的补丁而非创新**。用图像自编码器解视频必然闪烁，这一步是把 DCAE 引入视频场景的代价。但 Table 6 的收益随视野**单调放大**（FVD10 -2.18 / FVD25 -15.00 / FVD40 -25.23）说明它在长时生成里的分量远超短时——如果只看 FVD10 会严重低估它。
5. **首个用扩散模型生成连续多步动作轨迹的驾驶世界模型**（补充材料 B 的自我定位）。相比 GAIA-1 / DrivingGPT / ADriver-I 的两点差异：一次出 $N$ 步而非交错单步、连续轨迹而非离散化 token。**分量判断：「首个」的声明需要打折**（同期工作多、且论文自己说是 to the best of our knowledge），但「多步 + 连续」这两条设计确实直接对应了 Table 4 里 86.2 vs DrivingGPT 82.4 的差距。
6. **一个论文没有当成正式贡献、但值得单列的经验发现**：模型**纯靠自监督未来预测**就学会了交通世界知识——红灯前停、绿灯起步（Fig. 1C）。这没有任何量化指标支撑，只是定性可视化，但它与 Table 3 的「零标注拿最低碰撞率」互为印证。**分量判断：证据强度弱（定性）但方向重要**，是「世界模型作为端到端驾驶基座」这条路线的存在性证据。

<!--SECTION:experiments-->

## 4. 实验与证据

**评测设定**（论文 4.1）：

- 视频生成：NuPlan test set 1628 段 + nuScenes val 1646 段。测试时条件在 **10 帧**连续历史上生成下一帧，然后自回归重复。指标 FID + FVD。
- 轨迹规划：nuScenes（开环 L2 + 碰撞率）与 NAVSIM（PDMS，看 2 秒历史出 4 秒未来）。
- 所有实验 DiT 采样步数 = 100。
- 对比方式：**大部分基线不公开，直接引用各自论文报告的数字**（论文明说 "Since most methods are not publicly available, we compare with the reported results from their respective papers"）。这是可比性的第一道折扣。

**Table 1 — nuScenes val 视频生成**：

| 指标 | DriveGAN | DriveDreamer | WoVoGen | Drive-WM | GenAD(OpenDV) | Vista | DrivingWorld | **Ours** |
|---|---|---|---|---|---|---|---|---|
| FID ↓ | 73.4 | 52.6 | 27.6 | 15.8 | 15.4 | **6.9** | 7.4 | 7.5 |
| FVD ↓ | 502.3 | 452.0 | 417.7 | 122.7 | 184.0 | 89.4 | 90.9 | **82.8** |
| 最长时长 / 帧数 | N/A | 4s / 48 | 2.5s / 5 | 8s / 16 | 4s / 8 | 15s / 150 | 40s / 400 | **120s / 600** |

（时长一栏论文注明是「能产生合理结果的视野」，沿用已有方法的口径——即这是**主观判定的**上限，不是某个阈值下的自动测量。）

**Table 2 — 推理耗时**（单张 4090，3 秒轨迹 + 512×1024 图像）：10 步 → MST ~0.02s / TrajDiT ~0.03s / VisDiT ~0.3s；100 步 → ~0.02s / ~0.3s / ~2s。详见 2.4。

**Table 3 — nuScenes 开环规划**：

| 方法 | 输入 | 辅助监督 | L2 1s | 2s | 3s | Avg | 碰撞 1s | 2s | 3s | Avg |
|---|---|---|---|---|---|---|---|---|---|---|
| ST-P3 | Camera | Map & Box & Depth | 1.33 | 2.11 | 2.90 | 2.11 | 0.23 | 0.62 | 1.27 | 0.71 |
| UniAD | Camera | Map & Box & Motion & Tracklets & Occ | 0.48 | 0.96 | 1.65 | 1.03 | 0.05 | 0.17 | 0.71 | 0.31 |
| OccNet | Camera | 3D-Occ & Map & Box | 1.29 | 2.13 | 2.99 | 2.14 | 0.21 | 0.59 | 1.37 | 0.72 |
| OccWorld | Camera | 3D-Occ | 0.52 | 1.27 | 2.41 | 1.40 | 0.12 | 0.40 | 2.08 | 0.87 |
| VAD-Base | Camera | Map & Box & Motion | 0.54 | 1.15 | 1.98 | 1.22 | 0.04 | 0.39 | 1.17 | 0.53 |
| GenAD | Camera | Map & Box & Motion | **0.36** | **0.83** | **1.55** | **0.91** | 0.06 | 0.23 | 1.00 | 0.43 |
| Doe-1 | Camera（前视） | QA | 0.50 | 1.18 | 2.11 | 1.26 | 0.04 | 0.37 | 1.19 | 0.53 |
| **Ours** | **Camera（前视）** | **None** | 0.61 | 1.17 | 1.98 | 1.25 | **0.01** | **0.22** | **0.85** | **0.36** |

（UniAD 的碰撞 Avg 0.31 低于 Ours 0.36，但它需要五种辅助监督与多视角输入；Ours 的 1s 碰撞 0.01 与 2s 0.22、3s 0.85 均为表内最低。）

**Table 4 — NAVSIM test（PDMS）**：

| 方法 | 输入 | NC ↑ | DAC ↑ | TTC ↑ | Comf. ↑ | EP ↑ | PDMS ↑ |
|---|---|---|---|---|---|---|---|
| Human | / | 100 | 100 | 100 | 99.9 | 87.5 | 94.8 |
| VADv2 | Camera & Lidar | 97.2 | 89.1 | 91.9 | 100 | 76.0 | 80.9 |
| UniAD | Camera | 97.8 | 91.9 | 92.9 | 100 | 78.8 | 83.4 |
| TransFuser | Camera & Lidar | 97.7 | 92.8 | 92.8 | 100 | 79.2 | 84.0 |
| PARA-Drive | Camera | 97.9 | 92.4 | 93.0 | 99.8 | 79.3 | 84.6 |
| LAW | Camera | 96.4 | 95.4 | 88.7 | 99.9 | 81.7 | 84.6 |
| DRAMA | Camera & Lidar | 98.0 | 93.1 | **94.8** | 100 | 80.1 | 85.5 |
| **Ours** | **Camera** | 97.9 | 95.1 | 93.8 | 99.9 | 80.4 | **86.2** |

补充材料 Table 8 另给一组：DrivingGPT PDMS 82.4（NC 98.9 / DAC 90.7 / TTC 94.9 / Comf. 95.6 / EP 79.7）vs Ours 86.2。

**Table 5 — 联合训练消融**（NAVSIM test）：`Ours w/o Joint Training`（关掉视频预测、只训轨迹）NC 94.5 / DAC 89.7 / TTC 88.1 / Comf. 99.9 / EP 74.7 / PDMS **78.1** → `Ours` PDMS **86.2**。**-8.1**，五项细指标里除 Comf. 外全跌。

**Table 6 — temporal-aware DCAE decoder 消融**（NuPlan test）：

| 变体 | FVD10 ↓ | FVD25 ↓ | FVD40 ↓ |
|---|---|---|---|
| w/o Temporal Module | 52.95 | 76.46 | 100.11 |
| Ours | **50.77** | **61.46** | **74.88** |
| 增益 | -2.18 | -15.00 | -25.23 |

**Table 7 — 条件帧数消融**（NuPlan test）：

| 条件帧数 | FVD10 ↓ | FVD25 ↓ | FVD40 ↓ |
|---|---|---|---|
| 2 | 59.85 | 81.58 | 103.70 |
| 5 | 55.46 | 71.28 | 86.76 |
| 10 | **50.77** | **61.46** | **74.88** |

论文称 10 帧是「given our model setting」下的上限（更长序列带来算力挑战），故最终选 10。

**Fig. 8 — Chain-of-Forward 消融**（NuPlan test，FID vs 自回归帧数）：

| 自回归帧数（约） | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35~40 |
|---|---|---|---|---|---|---|---|---|
| w/ CoF | 9.05 | 10.66 | 12.13 | 13.55 | 14.73 | 16.10 | 17.31 | 18.54 |
| w/o CoF | 9.81 | 11.97 | 14.15 | 16.17 | 18.12 | 20.37 | 22.60 | 25.16 |
| 差距 | 0.76 | 1.31 | 2.02 | 2.62 | 3.39 | 4.27 | 5.29 | **6.62** |

（横轴刻度是我按 Fig. 8 的 8 个配对读数与 0~40 的坐标范围推的近似对应，配对数值本身来自图上标注。）

![图：Chain-of-Forward 消融。NuPlan test set 上 w/ 与 w/o CoF 两条 FID-随自回归帧数曲线，差距随生成长度单调扩大。来源：arXiv 2506.24113, Epona: Autoregressive Diffusion World Model for Autonomous Driving（Figure 8）](../../assets/world-models/2025-epona/cof-ablation.png)

**定性证据**（无量化指标，仅可视化）：Fig. 5 与 Vista 的长视频对比（Vista 需 rollout 25 帧固定长度模型）；Fig. 6 轨迹可控生成（直行/左转/右转/左转按预定轨迹生成对应画面）；Fig. 7 w/ 与 w/o CoF 的长视频对比（w/o 在 10~20 秒后画质迅速崩坏）；Fig. 10 补充材料里的 140 秒生成；Fig. 1C 红绿灯行为。

<!--SECTION:performance-->

### 4.1 效果与性能解析

**FID 输给 Vista、FVD 与长度大胜，这个组合本身就是结论**。FID 7.5 vs Vista 6.9 差 0.6，FVD 82.8 vs 89.4 好 7.4%。这两个指标测的不是同一件事：FID 用 Inception 特征逐帧算分布距离，**对时序完全无感**（把视频帧顺序打乱 FID 不变）；FVD 用视频特征网络，闪烁、结构跳变、物体身份漂移都会被惩罚。所以这组数字读作「单帧的纹理精细度略逊，但画面在时间上的连贯性显著更好」。对世界模型来说后者才是刚需——一个 FID 完美但每帧的车都换了颜色的模型毫无用处。论文自己在补充材料里也给了 FID 差距的技术归因：MagicDriveDiT 用专门的 3D-VAE，Epona 用高压缩的 DCAE，压缩率换来的训练效率是以视觉伪影为代价的，他们计划后续改进 DCAE 组件。**另外别忘了初始化的不对等**：Vista 是微调在大规模数据上预训练过的视频扩散模型，Epona 的 next-frame DiT 是 from scratch 训的，训练数据只有 NuPlan + nuScenes 700 场景。在这个前提下 FID 只差 0.6 而 FVD 反超，含义比表面数字更强。

**120s vs 15s 不是「调参调出来的」，而是分解方式的直接后果**。Vista 是 25 帧固定长度视频扩散，要变长只能 rollout 拼接；论文 2.2 节列举了 noise rescheduling / overlapped generation / hierarchical generation 三类长视频技巧，并判断它们「无法解决模型固有约束，常导致长视频里的不一致和突变」。Epona 的时长上限根本不在架构里——它是自回归调用次数。所以 120s / 600 帧（补充材料 Fig. 10 甚至展示了 140 秒）应理解为「作者愿意展示到这里」而非物理上限。但**要打的折扣**：这个「最长时长」按论文注释是「能产生合理结果的视野」，沿用已有方法的主观口径，不是某个 FID/FVD 阈值下的自动测量。Fig. 8 显示 40 帧时 FID 已从 9.05 涨到 18.54（翻倍），所以「120 秒可用」与「120 秒画质不掉」是两件事。

**零监督换最低碰撞率、但 L2 输 GenAD，这个取舍的方向很明确**。Ours L2 Avg 1.25 vs GenAD 0.91，差 0.34 米；但碰撞 Avg 0.36 vs 0.43，1s 碰撞 0.01 vs 0.06。关键在于 GenAD 需要 Map & Box & Motion 三种标注、UniAD 需要五种，而 Ours 是 **None + 仅前视单目**。我的解读：**L2 度量「像不像录像里那个司机的具体走线」，碰撞率度量「会不会撞」**，这两者在开环评测里是可以背离的——一个保守居中行驶的策略 L2 会差（因为人类司机会有各种个性化偏移），但碰撞率会好。Epona 从「预测下一帧长什么样」这个任务里学到的是场景的物理与交通常识（Fig. 1C 的红绿灯行为是同一件事的定性版），而不是某位司机的操作习惯。**注意这条推断的证据边界**：Fig. 1C 只是可视化，没有任何量化的「交通规则遵守度」指标；碰撞率低也可以有更平庸的解释（比如预测轨迹整体偏保守、位移偏小），论文没有给轨迹统计量来排除这一点。

**NAVSIM 上纯相机超过含 lidar 的方法，DAC 是胜负手**。86.2 vs DRAMA 85.5（camera+lidar）。逐项看，Ours 并非全面领先：NC 97.9 略低于 DRAMA 98.0、TTC 93.8 低于 94.8、Comf. 99.9 低于 100。**真正拉开差距的是 DAC 95.1**（可行驶区域合规），比 DRAMA 93.1 高 2.0、比 UniAD 91.9 高 3.2，全表只有 LAW 的 95.4 更高。这很符合「靠预测画面学几何」的机制——模型天天在预测「路面在哪、路沿在哪」，对可行驶区域的隐式理解自然强。反过来 TTC 与 NC 略逊说明它对**其他交通参与者的动态**建模不如有 Box/Motion 监督的方法精细，这也合理：单目前视 + 无 box 监督，对远处车辆的距离与速度估计本就更弱。NAVSIM 比 nuScenes 开环更可信（PDMS 会把轨迹在仿真里推演），所以这张表比 Table 3 的分量更重。距离人类 94.8 还有 8.6 分，也就是说这仍是「比现有端到端规划器好」而非「接近人类」。

**Table 5 的 -8.1 PDMS 是全篇最硬的一条证据**。关掉视频预测、只训轨迹分支，PDMS 从 86.2 掉到 78.1，而且五项细指标里除舒适度（99.9，本来就饱和）之外全跌：NC -3.4、DAC -5.4、TTC -5.7、EP -5.7。这不是「多任务学习有点小帮助」的量级——78.1 会掉到 Table 4 里 VADv2（80.9）之下，也就是说**去掉世界模型部分，它就不再是一个有竞争力的规划器**。同时注意 DAC 掉 5.4 与上一段的分析闭合：可行驶区域的理解确实来自视觉预测任务。这条消融的价值在于它把「世界模型对下游规划有帮助」从一句口号变成了一个数字。**可以进一步质疑的地方**：w/o Joint Training 的变体规划器容量小了很多（只剩 MST + 50M TrajDiT，少了 1.2B 的 VisDiT 参与梯度），所以这 8.1 分里有多少来自「视觉任务提供的世界知识」、多少来自「更多参数参与训练带来的表示能力」，论文没有做参数量对齐的对照实验来分离。**这是我的推断而非论文结论**，但我倾向于认为前者是主因——因为掉分最多的 DAC/TTC/EP 都是明确依赖场景理解的指标，而纯容量效应通常会更均匀地影响所有指标。

**CoF 的差距单调扩大，形状比数值更重要**。0 帧时 0.76、40 帧时 6.62，差距扩大近 9 倍，且中间七个采样点严格单调。这个形状排除了「CoF 只是一个正则化、给了个恒定的小提升」这种解释——如果是那样，两条曲线应该近似平行。单调扩大意味着 CoF 直接作用在**误差累积的速率**上，这正是它设计要打的靶子（缩小 teacher forcing 与自回归采样的分布差）。Fig. 7 的定性版更直观：w/o CoF 在 10~20 秒后画质迅速崩坏，w/ CoF 能撑到分钟级。**但两条曲线都在涨**（w/ CoF 也从 9.05 到 18.54，翻了一倍），所以 CoF 是**减缓**而非解决漂移。我在 2.3 给了一个可能的原因：CoF 用式 (7) 一步估出的 $\hat{x}^{(0)}$ 与真正 100 步采样的帧分布不同（更平滑、缺高频），所以它模拟的推理误差只是真实误差的近似。

**Table 6 的增益随视野放大，说明它被短时指标严重低估**。FVD10 只改善 2.18（4.1%），FVD40 改善 25.23（25.2%）。逐帧解码的闪烁是**逐帧独立**的高频噪声，视频越长，累积的时序不一致越多，时序模块的价值越大。这条给出的方法论提示是：**评估长时生成的组件，不能只看短窗口指标**。反过来说，如果一篇论文只报 FVD16 之类的短窗口数字，它的时序组件收益可能被严重低估或高估。

**Table 7 的历史长度收益尚未饱和**。2→5 帧改善 FVD40 16.94，5→10 帧改善 11.88。收益在递减但**远未到零**，论文选 10 的理由是「given our model setting，10 是上限，更长序列带来算力挑战」——即这是**算力约束而非表征饱和**。**我的推断**：MST 的时空拆分把复杂度降到 $O(T^2 L + T L^2)$， $T$ 项仍是平方的，加上 CoF 每 10 步做 3 次前向的额外开销， $T$ 再往上确实吃紧。如果有人把这条放宽（比如给 temporal layer 加滑窗或线性注意力），FVD 应该还有可观空间。

**可比性折扣清单**（读上面所有数字时都要挂着）：

1. **基线数字全部引自各自论文**，论文明说大部分方法不公开。分辨率、评测子集、FID/FVD 实现细节（特征网络版本、帧数窗口）都可能不一致，FID 7.5 vs 6.9 这种 0.6 的差距**极可能落在实现噪声内**。
2. **初始化不对等**（对 Epona 不利）：基线多为微调预训练视频扩散模型，Epona from scratch。
3. **输入不对等**（对 Epona 不利）：Table 3 里 Ours 与 Doe-1 只用前视单目，其余方法用多视角。
4. **监督不对等**（对 Epona 不利）：Ours 辅助监督为 None。
5. **「最长时长」是主观判定**，非阈值测量。
6. **数据集重叠风险**：训练用了 nuScenes 的 700 个场景，在 nuScenes val 上测视频生成与规划。这是该领域惯例（train/val 官方划分），但 NuPlan 与 nuScenes 混训会不会带来某种领域优势，论文没有做跨数据集泛化实验。
7. **消融基本都在 NuPlan 上做**（Table 6/7、Fig. 8），主结果在 nuScenes 与 NAVSIM 上报。消融结论能否直接迁移到主结果的数据集上，未验证。
8. **单次运行**，全文未见任何方差/多种子报告。

<!--SECTION:limits-->

## 5. 局限与风险

**论文自陈的局限**：

1. **DCAE 的画质代价**（补充材料 B）：明确承认 MagicDriveDiT 视觉质量略好，归因于编码器差异——对方用专门的 3D-VAE，Epona 用高压缩 DCAE，「这个取舍可能引入额外视觉伪影」，并把「改进 DCAE 组件」列为 future work。
2. **条件帧数受算力限制在 10 帧**（4.4 节 / Table 7）：更长历史仍有收益但「poses computational challenges」，10 是当前设定下的上限。
3. **nuScenes 开环规划不是最好**（4.3 节）：明说 "our model does not achieve the best results"，定位为「无任何额外监督下的有竞争力表现」。
4. **DCAE 作为图像自编码器缺时序交互会闪烁**（3.5 节）：这是他们加 temporal-aware decoder 的动机，也等于承认底层 tokenizer 与视频任务不匹配。
5. **GAIA-1 / ADriver-I 无法直接对比**（补充材料 B）：因为对方没有公开代码或完整评测协议。

**我的推断（论文未讨论或未充分讨论）**：

1. **自回归漂移只被减缓，没有解决**。Fig. 8 两条曲线都单调上涨，w/ CoF 在 40 帧时 FID 也翻倍了。论文用 Fig. 7/Fig. 10 的定性图支撑「minute-long without noticeable drift」，但**没有给 40 帧以上的量化曲线**——120s / 600 帧的 FID/FVD 是多少，全文没有。所以「120 秒可用」这个卖点的量化证据只覆盖到约 40 帧（约 8 秒，按 5Hz 估）。这是本篇最大的证据缺口。
2. **式 (6) 的无权重相加是个隐藏风险**。 $\mathcal{L}\_{traj}$ 作用在米/弧度量级的 $N\times 3$ 张量上， $\mathcal{L}\_{vis}$ 作用在高维潜特征上，两者的梯度尺度差异可能很大。论文没报是否做过标准化，也没做权重敏感性分析。复现时如果两个任务一个学不动、一个主导，第一嫌疑就在这里。
3. **Table 5 的 -8.1 未做参数量对齐**。w/o Joint Training 变体少了 1.2B 参数参与训练，「世界知识」与「表示容量」两个因素没有分离。要严谨证明前者，应该做一个「参数量相同但视觉分支只做无意义辅助任务」的对照。
4. **3 自由度动作表示限制了适用场景**。 $(\Delta\theta, \Delta x, \Delta y)$ 是纯平面运动，没有俯仰、滚转、高度。对城市平坦路面够用，但坡道、颠簸、上下匝道时相机姿态的真实变化无法被动作条件表达，画面里的对应变化只能靠 VisDiT 自己「猜」。这可能是长时生成中漂移的一个来源。
5. **单目前视限制了它作为世界模型的完整性**。真正的驾驶世界模型需要环视一致性（其他方法用多视角，X-World 之类做 7 相机同步）。Epona 的分解在原理上不排斥多视角，但当前实现只有一路，无法用于需要环视的闭环仿真。
6. **规划的 20 Hz 是 10 步采样下的数字，画质档位下不成立**。所有实验用 100 步（TrajDiT ~0.3s）。10 步采样对轨迹质量的影响论文没有报——Table 2 只报了速度，没报 10 步时的 PDMS。所以「20 Hz 实时规划」与「86.2 PDMS」很可能不是同一个配置下同时成立的。**这是我认为最需要补的一个实验**。
7. **闭环能力未验证**。NAVSIM 是非反应式（non-reactive）仿真——其他交通参与者按录像回放，不会对自车反应。所以 86.2 PDMS 不能推出「在真闭环里能开」。论文提到世界模型适合闭环仿真与策略学习，但没有做任何真闭环实验。
8. **无方差报告、无跨数据集泛化实验**。全文单次运行；训练数据仅 NuPlan + nuScenes，未在未见城市/未见传感器配置上测试。对一个声称学到「world knowledge」的模型，泛化性证据偏弱。
9. **Fig. 1C 的交通知识是逸事级证据**。「红灯停绿灯行」只有一组可视化，没有任何量化的规则遵守率统计，也没有反例展示（比如它会不会闯红灯、频率多少）。作为存在性证据可以，作为能力声明不足。
10. **CoF 依赖 rectified flow 的直线路径**。式 (7) 的一步外推之所以精确，是因为路径是直的。想把 CoF 移植到 DDPM 类弯曲路径的模型上，需要重新设计估计式，误差会更大。论文称 CoF 是 general strategy，这个「general」应打折理解为「不绑定特定网络架构」，而非「不绑定特定扩散公式」。

<!--SECTION:lineage-->

## 方法谱系

- **基于（backbone）**：无仓内前置。图像 tokenizer 用预训练 DCAE（Chen et al. 2024，本库无单篇分析），DiT block 结构改自 FLUX 与 HunyuanVideo 的 dual-stream / single-stream 设计（均无仓内条目），训练目标用 rectified flow（Liu et al. 2022）。**next-frame DiT 本身 from scratch**，不继承任何预训练视频扩散权重。因此 `builds_on` 留空 `[]`。
- **它要取代的两条路线**（均无仓内条目，只提名字）：视频扩散式 —— Vista、Drive-WM、DriveDreamer、WoVoGen、MagicDrive / MagicDriveDiT、InfinityDrive；GPT 式 —— GAIA-1、DrivingGPT、DrivingWorld、Doe-1。论文 3.2 节把这两条路线的概率分解写成公式并逐条批评，是全篇的立论起点。
- **技术上的近亲**（无仓内条目）：Diffusion Forcing、History-Guided Video Diffusion、FIFO-Diffusion —— 同样在视频扩散里做逐帧噪声调度与因果网络设计；Transfusion、JanusFlow —— 同样混合自回归与扩散，但在 token 级而非帧级。论文补充材料 B 专门讨论了与后两者的区别。
- **同方向仓内条目**：
  - [X-World](../world-models/2026-x-world.md) —— 同为驾驶世界模型、同为自回归视频扩散，但走的是「工业内部数据 + 7 相机多视角 + 双向预训练转因果 + 两阶段蒸馏出 4 步生成器」的路线，强调闭环流式仿真。Epona 是公开数据、单目前视、from scratch、100 步采样。两者可以视作同一分解思路的**学术最小实现**与**工业规模实现**。
  - [小米自动驾驶世界模型 / JointWM](../world-models/2026-xiaomi-auto-world-model.md) —— 同为驾驶世界模型，但引入显式 4D Gaussian 重建先验来锚定几何、抑制漂移。Epona 完全不做显式 3D，抗漂移靠 CoF 这个训练策略。这是「用几何约束治漂移」与「用训练策略治漂移」的路线分叉。
  - [GeoDrive](../world-models/2025-geodrive.md) —— 同为驾驶视频生成 + 轨迹可控，但把几何显式喂给冻结的 CogVideoX；Epona 不用任何预训练视频模型、几何全隐式。
  - [World4Drive](../world-models/2025-world4drive.md) —— 同为「无感知标注的世界模型驱动规划」，但它把世界模型当**选择器**（在 K 个意图下想象未来潜表示、选最合理的），完全不生成像素。Epona 生成像素并把生成任务本身当作规划的监督来源。两者是「零标注规划」这个目标下的两种极端手段，值得对照读。
  - [X-Foresight](../world-models/2026-x-foresight.md) / [X-Mind](../world-models/2026-x-mind.md) —— 把预测式世界模型嵌进 VLA，用「脑补未来」提升规划。与 Epona 共享「预测未来能帮规划」这个命题（Epona 的 Table 5 是该命题在纯视觉世界模型上的量化证据），但落点在 VLA 而非独立世界模型。
  - [DreamZero](../world-models/2026-dreamzero.md) —— 同为「视频扩散 + 动作联合生成」的世界-动作模型，但面向机器人 manipulation，直接输出控制指令。Epona 输出的是驾驶轨迹与驾驶画面。
- **横向对比索引**：[XPeng X 系列世界模型对比](../../comparisons/world-models/xpeng-x-series-world-models.md)、[机器人世界-动作模型对比](../../comparisons/world-models/robot-world-action-models.md)。
- **在仓内的定位判断**：Epona 是本仓库 world-models 方向里**时间上最早、且唯一训练全开源**的驾驶世界模型条目（2025 ICCV，MIT 许可，含 train_deepspeed.py）。后面 2026 年的 X-World / JointWM 都是工业内部数据、不开源。所以它最适合作为**这条线的动手入口**，也是理解 2026 那批工作在解决什么遗留问题的基线（长时漂移、多视角一致性、采样步数）。

<!--SECTION:compare-->

## 6. 与相似方法对比

| 方法 | 建模范式 | 视觉表示 | 出轨迹？ | 视角 | 最长生成 | 开源（含训练） | 何时选它 |
|---|---|---|---|---|---|---|---|
| **Epona**（本篇） | 时间维自回归 + 空间维整帧扩散，from scratch | 连续 DCAE 潜表示（下采样 32×） | 是，一次出 3 秒 $N$ 步连续轨迹（TrajDiT） | 单目前视 | 120s / 600 帧（定性；量化曲线只到约 40 帧） | **是 / 是**（MIT，含 train_deepspeed.py） | 想动手跑一个完整可训的驾驶世界模型；想同时要世界模型和实时规划器；研究长时自回归漂移 |
| Vista | 视频扩散，微调预训练视频扩散模型 | 连续 VAE 潜表示 | 否 | 单目前视 | 15s / 150 帧 | 是 / 部分 | 只要单帧画质最高的驾驶视频生成（FID 6.9，表内最好） |
| DrivingWorld | GPT 式离散 token 自回归 | 离散 token（量化） | 是（逐步动作） | 单目前视 | 40s / 400 帧 | 是 / 未核实 | 研究离散 token 路线的长视频能力；关注 noise augmentation / token dropout 类抗漂移手段 |
| Drive-WM | 视频扩散（多视角） | 连续 VAE 潜表示 | 是（含规划评测） | 多视角 | 8s / 16 帧 | 是 / 未核实 | 需要多视角一致性且只做短时预测 |
| GenAD (OpenDV) | 视频扩散，大规模网络驾驶视频预训练 | 连续 VAE 潜表示 | 是（Table 3 中 L2 最好，但需 Map & Box & Motion） | 单目前视 | 4s / 8 帧 | 是 / 未核实 | 追求开环 L2 最优、且能承担三种感知标注成本 |
| [X-World](../world-models/2026-x-world.md) | 自回归视频扩散（双向预训练 → 因果 mask），两阶段蒸馏 4 步 | 连续潜表示（WAN 2.2 5B 基座） | 否（输出世界未来，不出机器人动作） | **7 相机多视角** | 约 1 分钟，0.19s/frame 单视角 | 否 / 否 | 需要环视一致的闭环流式仿真、可承受不可复现（工业内部数据） |
| [JointWM](../world-models/2026-xiaomi-auto-world-model.md)（小米） | 前馈 3DGS 重建 + 因果 DiT 生成，重建先验锚定生成 | 4D Gaussian + 视频潜表示 | 否（面向仿真与数据合成） | 多相机 | 81 帧，FVD 64.97 / FID 7.04 | 否 / 否 | 需要显式几何一致性与可 rasterize 的场景记忆 |
| [World4Drive](../world-models/2025-world4drive.md) | 世界模型作**选择器**，不生成像素 | 视觉基础模型潜表示（Metric3D v2 深度先验） | 是（在 K 个意图中选最优） | 多视角 | 不生成视频 | 见该条目 | 只要零标注规划、完全不需要可视化未来；算力预算紧 |

**适用区间判断**：

- **要「能跑起来的完整世界模型 + 规划器」**：选 Epona。它是这张表里唯一训练代码与配置齐全、许可宽松（MIT）、且训练数据全公开（NuPlan + nuScenes）的条目。48×A100×2 周虽贵，但架构与配置都在，小规模缩水复现可行。
- **只要单帧画质**：选 Vista（FID 6.9）或 MagicDriveDiT。Epona 这一项是明确劣势，且论文自己归因于 DCAE 的高压缩。
- **要环视多相机一致性**：Epona 当前实现做不到，去看 X-World 或 JointWM（但都不开源）。Epona 的分解在原理上不排斥多视角，把 MST 的 spatial layer 扩到跨相机是自然的下一步——这是一个明确的开放方向。
- **要显式几何、要可 rasterize 的场景记忆**：选 JointWM 这条重建-生成耦合路线。Epona 的几何完全隐式，也因此不能用于需要精确几何编辑的仿真。
- **要低延迟规划**：Epona 的 MST + TrajDiT 路径在 10 步采样下 ~0.05s（20 Hz），但注意 4.1 第 6 条局限——20 Hz 与 86.2 PDMS 很可能不是同一配置。如果只要规划器不要世界模型，World4Drive 那类不生成像素的方案在算力上更划算。
- **研究长时自回归漂移本身**：Epona 是最好的起点。Fig. 8 的双曲线消融给了干净的量化靶子，CoF 的实现只是式 (7) 一行，且代码开源可直接改动做对照实验。

<!--SECTION:repro-->

## 7. 复现判断

- **Git 地址**：<https://github.com/Kevin-thu/Epona>
- **是否开源**：**是**。MIT 许可，377 stars，最后 push 2025-07-22，69 blobs（2026-08-03 复核）。
- **是否开源训练**：**是**。仓库含 `scripts/train_deepspeed.py` 以及 `configs/dit_config_dcae_nuplan.py` / `configs/dit_config_dcae_nuscenes.py` 两套 DiT 配置，即 NuPlan 与 nuScenes 两条训练路径都有现成 config。这在本仓库 world-models 方向里是**唯一一个训练全开源**的条目。
- **代码可用性**：推理 + 训练齐全，含 `requirements.txt`。DeepSpeed 是必需依赖（脚本名即 `train_deepspeed.py`），说明官方训练走的是 ZeRO 类分片方案——这对缩水复现是好消息，单机多卡也能起。
- **权重可用性**：**未在本轮核实**。上述核查只确认了仓库文件清单，没有确认是否有 checkpoint 下载入口。**这是动手前第一件要查的事**——如果没有权重，所有验证都必须先自己训。
- **数据可获得性**：**好**。NuPlan 与 nuScenes 都是公开数据集（需注册），论文用的是 NuPlan 公开视频 + nuScenes 700 场景，没有任何私有数据。这是它比 X-World / JointWM 优越的关键一点。
- **预计环境成本**：
  - 论文原配置：48× A100、约两周、600k iterations、batch 96。折算约 **16000 GPU·小时**（我按 48×14×24 估算）。按公有云 A100 每卡时 1~2 美元估，**约 1.6 万~3.2 万美元**（我的估算，仅作数量级参考）。
  - 显存：2.5B 参数 + 512×1024 图像 + 10 帧历史条件。batch 96 / 48 卡 = 每卡 2，说明单卡 80GB 下 batch 2 就接近上限。若用 40GB A100 或 24GB 消费卡，必须降分辨率或降条件帧数。
  - **缩水复现建议**：先把分辨率降到 256×512、条件帧数降到 5（Table 7 给了 5 帧的参考 FVD）、iterations 降到 50~100k，先验证 loss 下降与短时生成质量，再决定是否投全量。
- **最小复现路径**（按投入递增排序）：
  1. 若有官方权重：先跑推理，复现 Table 2 的耗时（4090 上 MST ~0.02s / TrajDiT / VisDiT 10 步与 100 步），这是最便宜的 sanity check。
  2. 复现 Fig. 6 的轨迹可控生成：给定直行/左转/右转轨迹看画面是否跟随。这验证动作 modulation 分支是否真的起作用，也是判断权重是否正常的好探针。
  3. 复现 Fig. 8 的 CoF 双曲线。这是全篇最值得亲手验的实验——CoF 只是式 (7) 一行，关掉它重训一个小模型，看 FID-vs-帧数的差距是否单调扩大。
  4. 复现 Table 5 的 -8.1 PDMS。同时做我在第 5 节提的那个论文没做的对照：把 w/o Joint Training 变体的 TrajDiT 参数量补到与完整模型相当，看还剩多少差距。这能分离「世界知识」与「表示容量」。
  5. 补论文缺的那条量化曲线：**40 帧以上（到 600 帧）的 FID/FVD**。这是本篇最大的证据缺口，也是最容易做出增量贡献的地方。
  6. 补 10 步采样下的 PDMS。验证「20 Hz 实时规划」与「86.2 PDMS」能否同时成立。
- **需要注意的坑**（按风险排序）：
  1. **式 (6) 的无权重损失相加**。 $\mathcal{L}\_{traj}$ 与 $\mathcal{L}\_{vis}$ 量纲差异大，论文没说是否做过归一化。如果复现时出现「轨迹学不动」或「画面学不动」，先查这里。要确认官方 config 里是否藏了权重系数。
  2. **CoF 的触发时机与前向次数**。论文说每 10 步一次、每次 3 次前向。这个超参对显存峰值影响很大（一次 CoF 步要保留 3 次前向的图），实现上很可能需要梯度检查点或 detach 策略。要看官方代码怎么处理 CoF 内部的梯度流——**式 (7) 的 $\hat{x}^{(0)}$ 是否 detach，是一个会显著改变行为的实现细节，论文没写**。
  3. **DCAE 的两段式处理**：encoder 冻结、decoder 微调（加时空自注意力层）。要确认权重加载与冻结逻辑正确，否则 Table 6 的收益复现不出来。
  4. **动作归一化**。 $(\Delta\theta, \Delta x, \Delta y)$ 三个分量量纲不同（弧度 vs 米），论文没说归一化方式。这直接影响 TrajDiT 的收敛与 L2 指标。
  5. **NuPlan 数据处理**。NuPlan 体量巨大，「公开视频」的具体子集划分论文没细说；1628 段 test clips 的构造方式需要从代码里反查，否则 FVD 数字不可比。
  6. **FVD 实现差异**。FVD 对特征网络版本与帧窗口极敏感，跨实现对比 82.8 这个数字没有意义。要复现表内对比，必须用同一套 FVD 实现重算所有基线，而基线大多不公开——这一点实际上做不到，只能自己前后对照。
  7. **无方差报告**。论文单次运行，复现出的数字与 82.8 / 86.2 有一两个点差异属正常，不必当成失败。
- **是否值得复现**：**值得，优先级高**。理由：（a）这是本仓库 world-models 方向唯一训练全开源、数据全公开、许可宽松（MIT）的条目，可复现性上限最高；（b）它的三个核心机制（MST 的时空拆分、双 DiT 异步生成、CoF）都是可独立验证、可独立移植的小模块，实验设计干净；（c）它留下的证据缺口（40 帧以上量化曲线、10 步采样的 PDMS、Table 5 的容量-知识分离）都是小成本高价值的增量实验；（d）2026 年那批工业世界模型（X-World、JointWM）全部不开源，想真正动手理解这条线，Epona 是唯一入口。**建议路径**：先按缩水配置跑通训练闭环，再针对 Fig. 8 与 Table 5 做两组对照实验。

<!--SECTION:next-->

## 8. 后续动作

- [x] 创建 Epona 单篇论文分析
- [x] 深度重写（三种建模范式立论 / MST 数据流 / 7 组公式逐符号 / 训练推理细节表 / 8 张表逐条解读 / 相似方法对比表）
- [x] 复核开源状态（2026-08-03：`Kevin-thu/Epona`，MIT，377 stars，训练+推理全开源）
- [ ] 核实**权重是否公开**（本轮只核了仓库文件清单，未确认 checkpoint 下载入口）——动手前必查
- [ ] 更新 `indices/papers.md`
- [ ] 更新 `indices/directions.md`（world-models 方向的最早条目 + 唯一训练开源条目）
- [ ] 更新 `indices/methods.md`（新增 autoregressive-diffusion-world-model、chain-of-forward、rectified-flow 三条）
- [ ] 更新 `indices/prerequisites.md` 反向索引（本篇新增 4 个 basics 锚点引用）
- [ ] 补一个横向对比：`comparisons/world-models/driving-world-model-paradigms.md` —— 把「视频扩散式 / GPT 式 / 自回归扩散式 / 重建-生成耦合式」四条路线的概率分解、生成长度、是否出轨迹、开源状态并表。Epona 的 3.2 节是这张表最好的骨架。
- [ ] 与 [World4Drive](../world-models/2025-world4drive.md) 做一组「零标注规划的两种手段」对照笔记：生成像素当监督（Epona）vs 潜表示选择器（World4Drive），并把 Table 3 的 L2/碰撞率与 World4Drive 的对应数字并列
- [ ] 建立 `reproductions/world-models/epona/README.md`，按第 7 节的最小复现路径记录进展（优先做缩水配置跑通 + Fig. 8 的 CoF 对照）
- [ ] 跟踪：论文承诺改进 DCAE 组件（补充材料 B），关注后续版本或作者新工作是否补上 FID 短板与多视角扩展

## Sources

- Paper: <https://arxiv.org/abs/2506.24113>
- PDF: <https://arxiv.org/pdf/2506.24113>
- HTML（含公式/图）: <https://arxiv.org/html/2506.24113>
- Code: <https://github.com/Kevin-thu/Epona>
- Venue: ICCV 2025（由 arXiv Comments 字段确认）
