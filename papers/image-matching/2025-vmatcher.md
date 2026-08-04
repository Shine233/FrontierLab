---
type: paper-analysis
title: "VMatcher: State-Space Semi-Dense Local Feature Matching"
year: 2025
venue: "arXiv"
arxiv: "2507.23371"
paper_url: "https://arxiv.org/abs/2507.23371"
code: "https://github.com/ayoussf/VMatcher"
github: "https://github.com/ayoussf/VMatcher"
open_source: true
license: "MIT"
training_open_source: "true"
oss_last_checked: 2026-08-03  # 2026-08-03 复核：ayoussf/VMatcher，分支 main，MIT（LICENSE 文件真实存在），18 stars，1.3MB，最后 push 2026-06-01。推理与训练均开源，是本批 image-matching 三篇里唯一完全可复现的一篇
direction: [image-matching]
method_family: [semi-dense-matching, mamba-state-space]
tasks: [semi-dense-feature-matching, relative-pose-estimation, homography-estimation]
datasets: [HPatches, MegaDepth, ScanNet, Aachen-v1.1, InLoc, IMC-2020]
metrics: [AUC, Pose-AUC, runtime]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: []
key_idea: "用 Mamba 选择性状态空间模型（线性复杂度）与 Transformer 注意力做混合，替换半稠密匹配里成本二次增长的纯注意力主干，在保持精度的同时把长序列特征交互的开销压到实时可用。"
supersedes: []
builds_on: []
prerequisites: [basics-3d-geometry#epipolar-geometry, basics-3d-geometry#scale-ambiguity, basics-deep-learning#attention]
updated: 2026-08-03
---

# VMatcher: State-Space Semi-Dense Local Feature Matching

<!--SECTION:prereq-->

## 前置知识

仓库已有小节：

- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — VMatcher 的 DS-Transformer 分支就是标准缩放点积注意力（论文式 10）。更关键的是，本文全部立论都建立在「注意力对序列长度是二次复杂度」这一前提上；不清楚 Q/K/V 与复杂度从哪来，就看不出 Mamba 到底替掉了哪部分开销。
- [2. 对极几何：两张图之间的硬约束](../../learning/basics-3d-geometry.md#epipolar-geometry) — 论文所有精度指标都是间接的：先出匹配点，再用 RANSAC 估本质矩阵 / 相对位姿，最后报位姿误差 AUC。匹配质量是通过对极几何这层间接测出来的。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — 论文 5.2 节自己承认的 ScanNet 评测缺陷（1500 对里 139 对不可靠）根因就在这里：单目相对位姿的平移只有方向没有尺度，当真值平移范数很小时，方向角误差在数值上不稳定。

仓库暂无对应小节，需自备的概念：

- **状态空间模型（SSM）与 Mamba 的选择性扫描** — 本文 2.3 / 3.2 节的全部数学基础。要理解的最小闭环是：连续时间线性系统 → ZOH 离散化 → 展开成卷积核以便并行 → 引入输入相关的时变参数（selection）以获得「过滤无关信息」的能力。选择性扫描是 Mamba 相对经典 SSM 的唯一本质增量，也是本文声称「不需要前作那些精巧注意力技巧」的依据。
- **半稠密（semi-dense / detector-free）coarse-to-fine 匹配范式** — 即 LoFTR 那一套：不做关键点检测，直接在 1/8 分辨率特征图上算全对全相关得到粗匹配，再在细分辨率上做局部精化到亚像素。VMatcher 完全沿用这个骨架，只换主干。仓库内可从 [RoMa](2024-roma.md) 的稠密路线对照理解稀疏 / 半稠密 / 稠密三条线的差别。
- **dual-softmax + 互近邻（MNN）匹配** — 粗匹配从得分矩阵到离散匹配对的标准做法：得分矩阵双向 softmax 得到匹配概率，再取行列互为最大且超阈值 $\tau$ 的元素。VMatcher 的 Opt 变体就是把 dual-softmax 直接砍掉换速度。
- **RoPE（旋转位置编码）** — 论文在自注意力的 Q/K 上用了 RoPE，但消融（表 6 行 g）显示去掉它更快也更准。理解 RoPE 是「把绝对位置编码成相对旋转」才能看懂作者的解释：Mamba 的顺序扫描本身已隐含位置信息，再叠 RoPE 是冗余。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位：这是一篇效率论文，不是精度论文，而且作者自己讲得很清楚。** 论文 5.2 节原话是各模型差异 "minimal (≈1.2% in AUC@10°)"、"the primary distinction lying in computational efficiency"。所以评估 VMatcher 的正确姿势不是看它有没有刷榜，而是看它在同等精度下省了多少时间、这个「省」在什么条件下成立。
- **真正的技术主张是「混合是必要的」，而这一点被消融支撑得相当扎实。** 单靠 VGG 主干（61.8 AUC@5°）、只加 DS-Transformer（64.9）、只加 MambaVision+gMLP（65.4）三者都远不及完整模型（69.5）。也就是说 Mamba 与注意力不是二选一的替代关系，而是互补：SSM 的顺序扫描擅长长序列线性聚合，但匹配任务需要跨图双向全局交互，这部分只能靠（哪怕极少量的）注意力层顶上。
- **效率优势有明确的成立条件，低分辨率下会消失。** Mamba 每层有约 0.8ms 的常数开销（论文 5.4 节），所以在 480×640 上 VMatcher-B（24.52ms）实际比 ELoFTR（23.92ms）还慢一点；到 1200×1600 才拉开到 107.80ms（VMatcher-T_Opt）vs 222.46ms（ELoFTR）。这条「分辨率越高优势越大」的曲线，决定了它适合什么场景、不适合什么场景。
- **消融是全文信息量最大的部分，而且有两条反直觉结论。** 去掉自注意力的 RoPE 反而更快更准（69.7 vs 69.5 AUC@5°）；在注意力后加标准 MLP 反而掉点（67.7）。这两条都不是「加了更好」的常规叙事，值得单独记住。
- **精度证据的可信度需要打折，而且是作者自己打的折。** ScanNet 上 VMatcher 并不领先（AspanFormer 26.4/45.7/62.4 vs VMatcher-B 25.0/43.9/60.0，且与 ELoFTR 的 25.0/43.8/60.0 几乎完全重合）；两个视觉定位实验作者自述 "statistically insignificant"；相对位姿平移误差在 139/1500 对上不可靠。结论：把它当「与 ELoFTR 同档精度、更省时间」来看是稳的，当「新 SOTA」来看是不稳的。
- **复现门槛异常低，这是它作为学习标的的最大价值。** MIT 许可、训练代码齐全、单作者项目、全部实验在单张 RTX 3090Ti 上完成、30 epoch × 约 2 小时 ≈ 60 GPU 小时。想亲手跑通一条半稠密匹配训练链路，这是仓库里成本最低的入口之一。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

### 问题定义：半稠密匹配的成本结构决定了它跑不快

半稠密（detector-free）匹配自 LoFTR 以来的标准做法是：跳过关键点检测，在 1/8 分辨率的粗特征图上让两张图的全部 token 互相交互，再做全对全相关得到粗匹配。这套范式的精度优势来自「不检测」——无纹理区域也能出匹配，不受检测器可重复性拖累。但代价直接写在成本函数里：设粗特征图有 $L$ 个 token（480×640 的图在 1/8 分辨率下 $L = 60 \times 80 = 4800$ ，1200×1600 则是 $L = 150 \times 200 = 30000$ ），标准注意力的复杂度是 $O(L^2 d)$ 。分辨率翻倍， $L$ 变 4 倍，注意力开销变 16 倍。

论文 1 节把这个矛盾点得很直白：注意力机制「while effective, incurs high computational costs due to its quadratic complexity」，对实时与资源受限应用构成实质障碍。而恰恰是高分辨率场景（也就是 $L$ 最大的场景）最需要半稠密匹配的精度。

### 输入 / 输出

- **输入**：一对图像 $I_A, I_B$ 。无需关键点、无需深度、无需相机内参。
- **输出**：亚像素精度的对应点集 $\{M_f\}$ ，即两图像素坐标系下的匹配对。下游直接喂 RANSAC 估本质矩阵 / 单应 / 相对位姿，或喂 HLoc 做定位、喂 COLMAP 做 SfM。

### 目标场景

论文反复强调「real-time applications where rapid inference is crucial」。具体落到：SLAM / vSLAM 的匹配前端、需要在线处理的视觉定位、以及高分辨率 SfM。反过来说，离线批处理场景本来就不缺时间，VMatcher 对它们的价值有限。

### 为什么前作的方案不够

论文 2.2 与 3.3 节梳理了此前四条降本路线，并说明各自的遗留问题：

| 前作路线 | 具体做法 | 论文指出的不足 |
|---|---|---|
| 线性注意力（LoFTR） | 用核技巧把 $\text{softmax}(QK^\top)V$ 重排成 $O(Ld^2)$ | 复杂度降了，但表达力受损；LoFTR 自身仍是全流程最慢的基线之一（MegaDepth 126.94ms） |
| 层级 / 稀疏注意力（QuadTree、AspanFormer） | QuadTree 按四叉树只在相关子区域算注意力；AspanFormer 用流图动态调整注意力跨度 | 论文视其为「intricate techniques」——引入额外结构与超参，QuadTree 在 MegaDepth 上 398.38ms，AspanFormer 160.73ms，都比 LoFTR 更慢，说明这类稀疏化的实现开销吃掉了理论收益 |
| 聚合注意力（ELoFTR） | 对 Q 用 depth-wise 卷积、对 K/V 用 max-pooling 做聚合降 token 数 | 有效（100.25ms，当时最快），但仍是「在注意力内部做手工降采样」，需要为此设计专门模块 |
| Token 金字塔下采样 | 多尺度逐级 token 削减 | 同上，属于结构性打补丁 |

VMatcher 的立论是：这些技巧本质上都在**手工设计「哪些信息可以丢」**。而 Mamba 的选择性扫描机制天生就干这件事——它用输入相关的时变参数动态决定保留什么、过滤什么，是**学出来的**而非手工设计的。论文 3.3 节原话：「VMatcher leverages Mamba's selection scan mechanism to filter irrelevant information, eliminating the need for intricate techniques employed by prior methods.」于是它的降采样处理可以退化到最朴素的形式——注意力前双线性插值降采样、算完再升回来，不引入任何额外可学参数。

**但 Mamba 不能单独用**，这是论文的第二个前提。论文 1 节明确：「Mamba's autoregressive design limits its effectiveness in computer vision tasks, where spatial relationships are inherently parallel rather than sequential」。SSM 的递推结构决定了它是单向因果的，第 $i$ 个 token 只能看到前 $i-1$ 个；而图像匹配需要的是**双向、跨图的全局交互**。所以路线只能是混合，而不是替换。

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法**：保留 LoFTR / ELoFTR 的 coarse-to-fine 半稠密骨架不动，只把中间那个成本最高的「特征交互主干」从纯注意力换成 **MambaVision 层与降采样注意力层交替堆叠**的混合结构。用 Mamba 承担绝大多数长序列聚合（线性复杂度），只留少量注意力层负责跨图双向交互（二次复杂度但作用在降采样后的短序列上）。
- **一句话 pipeline**：轻量 VGG 主干抽 1/8 粗特征 → 混合 Mamba-Transformer 主干做特征增强（MambaVision 与 DS-Transformer 交替，B 型 24 层 / T 型 14 层）→ 粗特征相关 + dual-softmax + MNN 出粗匹配 → 融合 1/4 与 1/2 主干特征做两阶段亚像素精化 → 输出亚像素匹配 $\{M_f\}$ 。

<!--SECTION:arch-->

### 2.1 架构解析

![VMatcher 四阶段管线：VGG 主干抽多尺度特征 → 混合 Mamba-Transformer 主干（右上为 MambaVision Module 内部结构，右下为 DS-Transformer）→ 粗匹配 → 两阶段细化。来源：arXiv 2507.23371, Figure 1](../../assets/image-matching/2025-vmatcher/pipeline-overview.png)

*图注：论文 Figure 1。左侧四阶段管线，右侧展开两个核心模块的内部结构——MambaVision Module 与 DS-Transformer。注意 DS-Transformer 的数据流是「降采样插值 → Linear → RoPE → 原生注意力 → Concat & Linear → 升采样插值」，注意力算在降采样后的短序列上。*

#### 整体结构：四个阶段

**阶段 1｜特征提取（3.1 节）**。VGG 风格主干，三个连续 group，每 group 三个 Conv2D-BatchNorm-ReLU 块。输出三级特征：1/8 分辨率的粗特征 $\tilde{F}\_{CA}, \tilde{F}\_{CB}$ （进主干），以及 1/4 与 1/2 分辨率特征（留给细化阶段）。推理时 conv 与 BN 融合以省开销。

这里有个明确的反向设计选择：**主干刻意做轻**。1.5M 参数，对比 ELoFTR 用的 RepVGG 是 9.5M——差 6.3 倍。消融表 6 行 d 验证了这个选择：把轻量 VGG 换成 RepVGG 后精度反而降（69.1 vs 69.5 AUC@5°），时间反而涨（97.22ms vs 87.56ms）。**推断**：这说明在这套架构里主干不是瓶颈，判别力主要由后面的混合主干提供；主干做重只是白付代价，还可能因为过强的局部先验干扰后续的全局聚合。

**阶段 2｜混合 Mamba-Transformer 主干（3.2–3.3 节）**。全文的核心。层类型有五种（附录 A 给出符号定义）：

- **M**：MambaVision 层，按**行主序**（row-major）扫描展平后的特征图
- **M_s**：MambaVision_s 层，先转置输入再扫描、扫完恢复原朝向，等效于**列主序**（column-major）扫描
- **G**：门控 MLP（gMLP）层
- **S**：DS-Transformer **自注意力**层
- **C**：DS-Transformer **交叉注意力**层

两个变体的层序列（附录 A，逐字抄录）：

- **VMatcher-B（Base）**：24 层，9.5M 参数
  `[M G Ms G S M G Ms G C M G Ms G S M G Ms G C M G Ms G]`
- **VMatcher-T（Tiny）**：14 层，6.9M 参数
  `[M G Ms G S M G Ms G C M G Ms G]`

把 B 型拆解一下，模式非常规整：以 `M G Ms G` 为基本单元（行扫 + gMLP + 列扫 + gMLP），每个单元后插一个注意力层，注意力按 **S → C → S → C** 交替，最后一个单元后不接注意力。总计 6 个 `M G Ms G` 单元 + 4 个注意力层 = 28 个位置，与 24 层的计数差异**推断**是最后一个单元的 gMLP 计数方式或注意力层不单独计层所致（论文未逐层列表，此处保留 unknown）。

关键观察：**注意力层只占 4 层，其余 20 层全是 Mamba / gMLP**。这就是效率增益的直接来源——二次复杂度的部分被压缩到全网 1/6。附录 F 还有个副产物证据：因为 Transformer 层太少，VMatcher 几乎不受益于 FlashAttention（图 6 与图 4 对比，开 FlashAttention 后 VMatcher-B 从 24.13ms 只降到 24.13ms 级别，而基线受益更明显），作者为公平起见两种设置都报了。

T 型相对 B 型：单元数从 6 降到 3（半个模式），注意力层从 4 降到 2（S 与 C 各一），参数 9.5M → 6.9M。**注意 B 型的 9.5M 恰好等于 ELoFTR 主干的 RepVGG 参数量**，这个巧合让「用一个 ELoFTR 主干的参数预算换整个混合主干」的对照很有说服力。

**行扫 / 列扫交替（M 与 M_s）是绕过扫描方向偏置的手段**。SSM 沿一维序列递推，把 2D 特征图展平成 1D 必然引入方向偏好：行主序下，垂直方向上相邻的两个像素在序列里相隔 $W$ 个位置。交替插入转置扫描让两个方向都得到近程建模。附录 G 的 Figure 7 用 3×3 图例可视化了这两种扫描路径。这条路线与 VMamba 的 Cross-Scan（同时四向扫）相比更省——只做两向、且分摊到不同层。

**阶段 3｜粗匹配（3.4 节）**。变换后的粗特征 $\tilde{F}^t\_{CA}, \tilde{F}^t\_{CB}$ 密集相关得到得分矩阵 $S\_C$ ，对 $S\_C$ 的两个维度各做一次 softmax（dual-softmax）得到匹配概率图，再用 MNN + 阈值 $\tau$ 取出粗匹配 $\{M\_c\}$ 。

**阶段 4｜细化（3.5 节，改自 ELoFTR）**。两个子步骤：

1. *细特征构造*：把 $\tilde{F}^t\_{CA}, \tilde{F}^t\_{CB}$ 与主干的 1/4、1/2 特征通过卷积和上采样融合，得到 $\hat{F}\_{fA}, \hat{F}\_{fB}$ ；在每个粗匹配位置抠出局部 patch。
2. *两阶段精化*：先在细 patch 间做密集相关得局部得分矩阵 $S\_f$ ，MNN 取高置信像素级匹配；再把 $I\_A$ 的每个点与 $I\_B$ 中对应位置的 3×3 patch 相关，对分布做 softmax 并取**期望**得到亚像素坐标 $\{M\_f\}$ 。

#### Opt 变体做了什么

论文 4 节说得很短但很关键：**Opt 变体唯一的改动是在粗匹配阶段省掉 dual-softmax**（沿用 ELoFTR 的做法），「greatly enhances inference time while maintaining performance」。dual-softmax 要对 $L_A \times L_B$ 的完整得分矩阵做两次归一化，在高分辨率下这个矩阵本身就巨大（1200×1600 时 30000×30000），省掉它省下的是显存带宽而非 FLOPs。

代价在表 1 上看得最清楚：HPatches 上 VMatcher-B 69.8/79.1/87.5 → VMatcher-B_Opt 68.9/78.5/86.9（掉约 0.9），换来 35.43ms → 29.58ms（省 16.5%）。但在 MegaDepth 上（表 2）几乎不掉：69.6/81.1/88.9 → 69.5/81.0/88.7，时间 87.56ms → 66.16ms（省 24.4%）。**推断**：dual-softmax 的价值在于抑制歧义匹配，HPatches 是平面场景、匹配歧义相对多（重复纹理），所以更依赖它；MegaDepth 是真实 3D 场景，几何约束本身就强，去掉归一化损失小。这个数据集依赖性说明 Opt 变体不是无条件免费的。

#### 关键设计选择汇总

| 选择 | 论文给的理由 | 支撑证据 |
|---|---|---|
| 轻量 VGG 而非 RepVGG 主干 | 主干不是判别力来源，做重是浪费 | 消融行 d：换 RepVGG 更慢更差 |
| MambaVision 而非 Vanilla Mamba | Vanilla Mamba 慢近 1.5×、精度略低 | 附录 D.2 明确记录 |
| 单向扫描而非双向 | 双向只增加推理时间，精度无实质提升 | 附录表 7：B-Bi 69.3/81.0/88.8 @97.67ms vs B 69.6/81.1/88.9 @87.56ms |
| 双线性插值降采样 | Max/Avg pooling 掉 1.5–2%，Area 掉 0.5–1%，depth-wise conv 引入可学参数使降采样质量依赖学到的核 | 附录 D.1 + 表 8 运行时 |
| gMLP 而非标准 FFN | 标准 FFN 省一点时间但掉精度 | 消融行 e：68.1 vs 69.5 @86.86ms vs 87.56ms |
| 注意力后**不加** MLP，直接残差相加 | 加了反而更差 | 消融行 f：67.7 @89.77ms（更慢也更差） |

<!--SECTION:principle-->

### 2.2 核心原理

#### 为什么 Mamba 在这里 work：选择性扫描替代了手工设计的稀疏化

半稠密匹配的信息结构有个特点：粗特征图上绝大多数 token 对匹配无贡献。天空、大片纹理均匀的墙面、被遮挡区域——这些 token 参与全对全注意力纯属浪费。前作的所有降本方案本质上都在回答同一个问题：**哪些 token 之间的交互可以省？** QuadTree 用四叉树层级假设「只有粗层高响应的区域值得细看」；AspanFormer 用流图假设「注意力跨度应随几何不确定性变化」；ELoFTR 用 depth-wise conv + max-pooling 假设「局部聚合后的代表 token 够用」。三者都是**先验假设 + 手工结构**。

Mamba 的选择性机制（论文 3.2.1 节 Selection Mechanism）给出的是另一种答案：不做结构性稀疏化，而让 SSM 的参数 $B, C, \Delta$ 变成**输入的函数**。这样时变的状态转移会在递推过程中自动决定「这一步的输入要多少注入隐状态、隐状态要遗忘多少」——等价于一个学出来的软性门控筛选器。论文 3.3 节据此声称可以「eliminating the need for intricate techniques」，把降采样退化成最朴素的双线性插值。

这个论证的可信度如何？消融给了侧面支持：附录 D.1 试过 depth-wise conv、area interpolation、max/avg pooling 四种更「聪明」的降采样，结果双线性插值最好（max/avg 掉 1.5–2%）。**推断**：这确实暗示了信息筛选的活儿已经在别处（Mamba 层）干完了，降采样只需要「不破坏信息」而不需要「智能选择」。反过来看，如果筛选真的靠降采样完成，那 max-pooling 这种保留强响应的做法就不该掉这么多点。

不过这里要留一个 unknown：论文**没有做**「把 MambaVision 换成同参数量的纯卷积或纯线性注意力」的对照。所以「Mamba 的选择性扫描」与「任何一个线性复杂度的长序列算子」之间的差别，本文没有隔离出来。消融行 c（VGG + MambaVision + gMLP，无注意力，65.4）只能证明 Mamba 模块有用，不能证明必须是 Mamba。

#### 为什么还必须保留 Transformer：SSM 的因果性与匹配任务的双向需求冲突

这是全文最本质的张力。SSM 的定义式 $h'(t) = Ah(t) + Bx(t)$ 是一个**因果递推**：时刻 $t$ 的状态只依赖过去。展平成 1D 序列后，token $i$ 只能看到 $0 \dots i-1$ 。而特征匹配的需求正好相反：

1. **图内需要双向**：判断某个 patch 是否可靠，需要它的全方位邻域上下文，不存在「前后」之分。
2. **图间需要跨序列**：粗匹配的本质是 $I\_A$ 的每个 token 与 $I\_B$ 的每个 token 比对。SSM 处理单条序列，无法天然表达跨序列的双向交互。

论文 1 节的表述是「spatial relationships are inherently parallel rather than sequential」。所以混合不是效率妥协，而是**功能必需**——注意力层承担的是 SSM 结构上做不到的事，尤其是那 2/4 个交叉注意力（C）层，它们是整个网络里唯一让两张图的信息真正会面的地方。

消融表 6 的三行数字把这个论证钉死了：

| 配置 | AUC@5°/10°/20° | 时间 | 读法 |
|---|---|---|---|
| a) 仅 VGG 主干 | 61.8 / 72.3 / 82.2 | 64.42ms | 无任何全局交互的下界 |
| b) VGG + DS-Transformer（无 MambaVision + gMLP） | 64.9 / 75.6 / 84.1 | 69.51ms | 只有注意力，+3.1 |
| c) VGG + MambaVision + gMLP（无 DS-Transformer） | 65.4 / 76.9 / 85.7 | 80.14ms | 只有 Mamba，+3.6 |
| 完整模型 | 69.5 / 81.1 / 88.9 | 87.56ms | 混合，+7.7 |

关键在于 **7.7 > 3.1 + 3.6 = 6.7**：混合的增益超过两者单独增益之和，是超加性的。这就排除了「两个模块只是在做同一件事、堆更多层就行」的解释。**推断**：注意力提供的跨图双向交互与 Mamba 提供的长程线性聚合确实在功能上互补，前者建立对应关系、后者细化特征表达。

顺带注意行 b 与 c 的时间：只有注意力时 69.51ms，只有 Mamba 时 80.14ms——**Mamba 分支在这个分辨率下其实更慢**。这与 5.4 节「每层约 0.8ms 常数开销」一致，也提前预告了效率优势的条件性。

#### MambaVision 如何绕过 SSM 的序列约束

![Vanilla Mamba Block（左）vs MambaVision Block（右）：因果 1D 卷积改为标准 1D 卷积，并新增一条绕过 SSM 的对称分支（Conv1d + SiLU）。来源：arXiv 2507.23371, Figure 2](../../assets/image-matching/2025-vmatcher/mamba-block-comparison.png)

*图注：论文 Figure 2。左右对比看两处改动：(1) `Causal Conv1d` → `Conv1d`；(2) 右图多出一条独立的 `Conv1d` 分支，与 SSM 分支并列，二者输出 concat 后过最后的 Linear。为保持参数量与 Vanilla Mamba 相当，两条分支的输入都被投影到 $C/2$ 维。*

MambaVision（Hatamizadeh & Kautz, 2024）的两处改动都直指因果性问题：

**改动一：因果卷积 → 标准卷积。** Vanilla Mamba 的 SSM 前置了一个因果 1D 卷积（只看过去 $k$ 个位置），这在语言建模里是必需的（不能偷看未来 token），但在视觉里是纯粹的人为限制。换成标准 1D 卷积后，局部感受野变成双向对称的。论文 3.2.2 节：「replaced with a 1D convolution to eliminate directional limitations」。

**改动二：加一条绕过 SSM 的对称分支。** 这是更关键的设计。SSM 分支不可避免地是单向的，那就在旁边并联一条 `Conv1d + SiLU` 的纯卷积分支，让它「recover information potentially lost due to sequential constraints imposed by the SSM」（论文 3.2.2 节原话）。两条分支输出 concat 后过一个 Linear 融合。

这个结构的巧妙之处在于**它不试图修好 SSM，而是绕过它**。SSM 保留了自己最擅长的部分——长程、线性复杂度的选择性聚合；短程双向信息则完全交给卷积分支，卷积天生对称、天生并行、没有方向偏好。两者的分工是按「作用距离」而非按「重要性」切分的。为控制参数量，输入先投影到 $C/2$ 维再分两路，所以整块的参数量与 Vanilla Mamba 相当（这也让「MambaVision 更好」的对比是等参数量的公平对比）。

论文附录 D.2 记录了实测：Vanilla Mamba（无论单向还是双向配置）「nearly 1.5× the runtime and slightly lower performance」。**推断**：Vanilla Mamba 更慢的原因之一是它把全部 $C$ 维都送进 SSM，而 SSM 的选择性扫描是整块里最贵的算子；MambaVision 只送 $C/2$ 维进 SSM，另一半走便宜的卷积。所以「加了一条分支反而更快」并不矛盾。

#### 与前作在原理上的本质区别

| 维度 | LoFTR / ELoFTR / AspanFormer / QuadTree | VMatcher |
|---|---|---|
| 降本的着力点 | 改造注意力本身（线性化、稀疏化、聚合） | 换掉大部分注意力层，只留少量在降采样序列上 |
| 信息筛选方式 | 手工设计的结构先验 | Mamba 选择性扫描学出来的软门控 |
| 复杂度构成 | 全网 $O(L^2)$ 或近似 | 20/24 层 $O(L)$ ，4/24 层 $O((L/16)^2)$ （降采样 4 倍 → 序列短 16 倍） |
| 位置信息来源 | 显式位置编码（RoPE 等）必需 | Mamba 顺序扫描隐含位置，RoPE 可去（消融行 g 证实） |
| 分辨率扩展性 | 分辨率翻倍成本约 16 倍 | 主干部分近线性，成本被推向粗匹配阶段 |

最后一行是理解 Figure 4 的钥匙，下文 4.1 节展开。

<!--SECTION:formula-->

### 2.3 关键公式解析

论文的公式部分（3.2.1 节）是标准 SSM 到 Mamba 的推导链，按「连续 → 离散 → 卷积化 → 选择性」四步走。这条链的每一步都在解决前一步留下的具体障碍，逐个看。

#### 公式 (1)(2)：SSM 的连续时间形式

$$h'(t) = A h(t) + B x(t)$$

$$y(t) = C h(t)$$

**逐符号解释：**

- $x(t) \in \mathbb{R}$ ——时刻 $t$ 的输入信号（在 VMatcher 里是展平后特征序列上某个位置的某个通道）。
- $h(t) \in \mathbb{R}^N$ ——**隐状态**， $N$ 是状态维度。这是整个 SSM 的记忆载体，把「到目前为止看过的全部输入」压缩成一个固定大小的向量。
- $h'(t)$ ——隐状态对时间的导数，即状态如何演化。
- $A \in \mathbb{R}^{N \times N}$ ——**状态转移矩阵**，决定旧记忆如何衰减 / 混合。它是长程建模能力的核心： $A$ 的谱决定信息能保留多久。
- $B \in \mathbb{R}^{N \times 1}$ ——**输入投影**，决定当前输入以多大强度写入隐状态。
- $C \in \mathbb{R}^{1 \times N}$ ——**输出投影**，从隐状态读出可观测量。
- $y(t)$ ——时刻 $t$ 的输出。

**作用**：这两式定义了「固定大小的状态 + 逐步更新」这一计算范式，也定义了 SSM 相对注意力的根本优势——注意力的「记忆」是全部历史 token 的显式集合（所以要 $O(L^2)$ 比对），SSM 的记忆是一个 $N$ 维压缩向量（所以每步 $O(N)$ ，全序列 $O(LN)$ ，对 $L$ 线性）。代价是压缩必然有损，这也是为什么后面必须引入选择性来决定「压缩时丢什么」。**同时，式 (1) 的形式本身就是因果性的来源**： $h(t)$ 只由 $t$ 之前的 $x$ 决定，这直接导致了 2.2 节讨论的双向性缺失。

#### 公式 (3)(4)：ZOH 离散化

$$\bar{A} = \exp(\Delta A)$$

$$\bar{B} = (\Delta A)^{-1}(\exp(\Delta A) - I) \cdot \Delta B$$

**逐符号解释：**

- $\Delta \in \mathbb{R}_{>0}$ ——**采样间隔 / 步长**。物理含义是「把连续时间轴按多细的粒度切成离散步」。在 Mamba 里这是最重要的可学习量之一。
- $\bar{A}, \bar{B}$ ——离散化后的状态转移与输入矩阵，用于离散递推 $h_i = \bar{A} h_{i-1} + \bar{B} x_i$ 。
- $\exp(\cdot)$ ——**矩阵指数**（不是逐元素指数）。它是线性 ODE 精确解的形式： $h(t + \Delta) = e^{\Delta A} h(t) + \int$ (输入项)。
- $I$ ——单位矩阵。
- **ZOH（Zero-Order Hold，零阶保持）**——假设输入在每个采样区间 $[t, t+\Delta)$ 内保持常值。正是这个假设让积分项有闭式解，从而得到 $\bar{B}$ 的表达式。

**作用**：这一步是让连续理论落地到离散数据的必要桥梁。论文 3.2.1 节的说法是「allows the model to process sequential or other discrete inputs efficiently, aligning with modern digital computation」。对 VMatcher 而言，输入是展平的 2D 特征图——本来就是离散的，「连续时间」只是一个数学脚手架。

值得单独指出 $\Delta$ 的角色：**它是后面选择性机制的主要抓手**。直觉上， $\Delta$ 大意味着这一步「时间跨度长」， $\bar{A} = \exp(\Delta A)$ 更接近衰减态，旧记忆被冲刷、新输入主导； $\Delta$ 小则接近 $\bar{A} \approx I$ ，状态几乎不变、当前输入被忽略。所以让 $\Delta$ 依赖输入，等价于让模型对每个 token 自主决定「这个位置值得记住吗」。这正是「过滤无关信息」的机制实现。

#### 公式 (5)(6)：卷积化以换取并行

$$y_i = \sum_{i=0}^{L} C \bar{A}^{L-i} \bar{B} x_i$$

$$y = x * \bar{K}$$

其中卷积核为 $\bar{K} = \left(C\bar{B},\ C\bar{A}\bar{B},\ \dots,\ C\bar{A}^{L-1}\bar{B}\right)$ 。

**逐符号解释：**

- $L$ ——序列长度。VMatcher 里等于粗特征图的 token 数（480×640 图约 4800，1200×1600 图约 30000）。
- $\bar{A}^{k}$ ——离散转移矩阵的 $k$ 次幂，代表「记忆经过 $k$ 步后还剩多少」。
- $\bar{K}$ ——把递推展开后得到的**等效卷积核**，长度为 $L$ 。第 $k$ 个元素 $C\bar{A}^{k}\bar{B}$ 就是「 $k$ 步前的输入对当前输出的贡献权重」。
- $*$ ——一维卷积。
- $x = [x_0, x_1, \dots],\ y = [y_0, y_1, \dots] \in \mathbb{R}^L$ 。

**作用**：这是 SSM 能在 GPU 上跑得快的关键一步。式 (1) 的递推形式是严格串行的——算 $h\_i$ 必须先有 $h\_{i-1}$ ， $L$ 步无法并行。而线性时不变系统的递推可以精确展开成一次卷积，卷积则可以用 FFT 或并行扫描一次算完。论文的说法是「rather than sequentially computing outputs, thus enhancing parallelisation」。

**但这里有个论文没展开的重要断裂**（属于原文的表述简化，需要读者自行补上）：式 (5)(6) 的卷积化**只在 $\bar{A}, \bar{B}, C$ 与位置无关（时不变）时成立**。一旦引入下面的选择性机制让参数随输入变化，卷积核就不再是固定的，式 (6) 失效。Mamba 的真实实现用的是**硬件感知的并行扫描（selective scan）**——用前缀和式的分治并行算时变递推，并把中间状态留在 SRAM 里避免 HBM 往返。这就是为什么论文附录 H 第一条 limitation 说「a portion of the Mamba model is implemented in Triton, requiring a GPU」：那个 Triton kernel 就是选择性扫描。读到式 (6) 不要以为 Mamba 是个卷积网络，它只是在退化情形下等价于卷积。

#### 选择性机制（3.2.1 节，无编号公式）

论文这段只有文字描述，没给式子，但它是 Mamba 相对经典 SSM 的**唯一本质增量**，必须补上形式：

$$\Delta_i = \tau_{\Delta}\big(\text{Linear}(x_i)\big),\quad B_i = \text{Linear}(x_i),\quad C_i = \text{Linear}(x_i)$$

$$h_i = \bar{A}_i h_{i-1} + \bar{B}_i x_i, \quad y_i = C_i h_i$$

**逐符号解释：**

- 下标 $i$ ——现在 $\Delta, B, C$ 都带位置下标，即**每个 token 有自己的一套参数**（ $A$ 通常保持时不变以便结构化并行）。
- $\tau\_{\Delta}$ ——保证 $\Delta\_i > 0$ 的激活（Mamba 原文用 softplus）。
- $\text{Linear}(x_i)$ ——从当前 token 的特征直接回归出参数，这就是「input-dependent」的实现。

**作用**：论文 3.2.1 节的表述是「Traditional SSMs lack the flexibility to adjust outputs based on inputs due to inherent time invariance. Mamba overcomes this by introducing an input-dependent selection mechanism that generates dynamic time-varying weight matrices, allowing it to filter irrelevant information while preserving details relevant to each input.」

对 VMatcher 的意义：这是它敢把降采样退化到双线性插值、敢不用精巧稀疏注意力的全部依据。天空 token 与建筑角点 token 会得到不同的 $\Delta_i$ ，前者被小 $\Delta$ 忽略、后者被大 $\Delta$ 写入状态。**代价也在这里**——时变参数破坏了式 (6) 的卷积形式，必须靠自定义 CUDA / Triton kernel 实现，这就是附录 H 那条硬件依赖 limitation 的根源。

#### 公式 (7)(8)(9)：MambaVision 块的双分支输出

$$x = \text{SSM}\left(\sigma\left(\text{Conv}\left(\text{Linear}\left(C, \tfrac{C}{2}\right)(x_{in})\right)\right)\right)$$

$$z = \sigma\left(\text{Conv}\left(\text{Linear}\left(C, \tfrac{C}{2}\right)(x_{in})\right)\right)$$

$$y = \text{Linear}(C, C)\left(\text{Concat}(x, z)\right)$$

**逐符号解释：**

- $x_{in} \in \mathbb{R}^{L \times C}$ ——块输入， $C$ 是嵌入维度。
- $\text{Linear}(C, \frac{C}{2})$ ——从 $C$ 维投到 $C/2$ 维的线性层。**两条分支各自独立地做这个投影**（不是把同一份 $C/2$ 复制两次），这样两路加起来的参数量才与单路 $C$ 维的 Vanilla Mamba 相当。
- $\text{Conv}$ ——**标准** 1D 卷积（非因果），MambaVision 的改动一。
- $\sigma$ ——SiLU 激活。
- $\text{SSM}(\cdot)$ ——选择性扫描，只作用在**第一条分支**上。
- $x$ ——SSM 分支输出，承载长程选择性聚合的结果。
- $z$ ——**对称旁路分支**输出，只有 Conv + SiLU，完全绕过 SSM。这是 MambaVision 的改动二。
- $\text{Concat}(x, z) \in \mathbb{R}^{L \times C}$ ——两路 $C/2$ 拼回 $C$ 维。
- $\text{Linear}(C, C)$ ——最终融合投影。

**作用与要点**：注意式 (7) 与 (8) 前半部分形式完全相同（都是 `Linear → Conv → SiLU`），差别只在 (7) 后面接了 SSM。这就是「对称分支」这个命名的来由——两路结构对称，只有一路走状态空间。

这个设计解决的具体问题在 2.2 节讲过：SSM 的单向性会丢失反方向的信息，而 $z$ 分支用双向卷积把这部分补回来。用公式看更清楚： $y$ 的每一维要么来自 $x$ （见过全部历史、单向）要么来自 $z$ （只见局部邻域、双向），最后的 Linear 让两类信息混合。**推断**：这实际上构造了一个「长程单向 + 短程双向」的组合感受野，与 2.1 节讲的行扫 / 列扫交替（M 与 M_s）叠加后，才凑出接近 2D 双向的有效感受野。三个机制（SSM 长程、卷积双向、转置扫描换方向）是层层补位的关系。

#### 公式 (10)：DS-Transformer 的注意力

$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$

**逐符号解释：**

- $Q, K, V$ ——查询 / 键 / 值矩阵。自注意力（S 层）时三者来自同一张图的特征；交叉注意力（C 层）时 $Q$ 来自一张图、 $K, V$ 来自另一张图——**这是两图信息唯一的交汇点**。
- $d\_k$ ——特征维度， $\sqrt{d\_k}$ 是缩放因子，防止点积在高维下方差过大把 softmax 推向饱和。
- $QK^\top$ ——形状 $L \times L$ 的相似度矩阵，这就是二次复杂度的来源。

**作用与本文的关键改动**：公式本身是完全标准的 Vaswani 式注意力，论文没动它（原文称 "Vanilla Attention"，见 Figure 3）。真正的改动全在**它周围**：

1. **降采样包裹**：算注意力前对 $\tilde{F}\_{CA}, \tilde{F}\_{CB}$ 做双线性插值降采样（附录 B：插值因子为 4），算完再升采样回去。序列长度从 $L$ 变成 $L/16$ （二维各降 4 倍）， $QK^\top$ 的成本降到 $1/256$ 。这是 DS（Downsampled）名字的来源，也是最朴素但有效的降本手段。
2. **省掉后置 MLP**：注意力输出直接残差加回输入，不过 FFN。消融行 f 证实加了更差（67.7 vs 69.5）。**推断**：主干里已有 20 层 gMLP 提供逐 token 非线性变换容量，注意力层再叠 MLP 是冗余，而多出的参数在只有 4 层注意力的稀薄监督信号下更难训好。
3. **RoPE 用在自注意力的 Q/K 上，但可去**：消融行 g 显示去掉后 69.7/81.2/88.9 @86.79ms，比完整模型的 69.5/81.1/88.9 @87.56ms 更快也（微弱）更准。论文 3.3 节的解释是 Mamba 的序列建模特性与参数结构本身就编码了位置信息（引 MambaVision 与 Jamba）。**这条值得记住**：在混合架构里，SSM 分支实际上扮演了隐式位置编码器的角色。

<!--SECTION:training-->

### 2.4 训练与推理细节

#### 训练目标：三项损失，沿用 ELoFTR 的两阶段细化监督

**粗层损失（式 11）**。真值粗匹配 $\{M\_c^{gt}\}$ 通过用深度图和相机位姿把 $I\_A$ 的网格点 warp 到 $I\_B$ 生成（沿用 SuperGlue / LoFTR / ELoFTR 的做法）。对得分矩阵 $S\_C$ 在真值位置上最小化负对数似然：

$$\mathcal{L}_c = -\frac{1}{N} \sum_{(\tilde{i}, \tilde{j}) \in \{M_c\}^{gt}} \log S_c(\tilde{i}, \tilde{j})$$

- $N$ ——真值匹配对数量，用于归一化。
- $(\tilde{i}, \tilde{j})$ ——粗层网格索引对。
- $S_c(\tilde{i}, \tilde{j})$ ——dual-softmax 后的匹配概率。
- **作用**：把匹配问题当分类问题训——每个 $I\_A$ 的粗 token 要把概率质量压到正确的 $I\_B$ token 上。注意这是**只对正样本**的 NLL，负样本的抑制由 dual-softmax 的归一化隐式完成（概率总和守恒，正样本涨则其他必降）。

**细层损失，两项**：

- $\mathcal{L}\_{f\_1}$ ——对每个细层局部得分矩阵 $S\_f$ ，用像素级真值匹配最小化对数似然。作用是把第一阶段的像素级 MNN 匹配训准。
- $\mathcal{L}\_{f\_2}$ —— 最终亚像素匹配 $\{M\_f\}$ 与真值 $\{M\_f^{gt}\}$ 的 $\ell\_2$ 损失（沿用 AspanFormer / LoFTR / ELoFTR）。作用是直接回归亚像素偏移。

**总损失（式 12）**：

$$\mathcal{L} = \mathcal{L}_c + \alpha \mathcal{L}_{f_1} + \beta \mathcal{L}_{f_2}$$

附录 B 给出权重： $\alpha = 1.0$ ， $\beta = 0.25$ 。**读法**：粗层与细层第一阶段等权，亚像素回归项权重只有 1/4。这个配比反映了任务的难度层次——粗匹配对不对是主要矛盾，亚像素级的最后一点精度是次要的，权重压低也可避免 $\ell_2$ 项在训练早期（粗匹配还很错）产生大量噪声梯度。

#### 训练配置（附录 B，完整抄录）

| 项 | 值 |
|---|---|
| 训练数据 | **仅 MegaDepth**（196 个旅游地标，含相机标定、位姿、深度图，深度由 COLMAP SfM + MVS 生成） |
| 优化器 | AdamW |
| 学习率 | $1 \times 10^{-4}$ |
| Weight decay | 0.1 |
| Batch size | **1** |
| 梯度累积 | VMatcher-B: 8；VMatcher-T: 32（用于凑等效 batch） |
| Epoch 数 | 30 |
| 注意力前插值因子 | 4（双线性） |
| 损失权重 | $\alpha = 1.0$ ， $\beta = 0.25$ |
| 硬件 | **单张 RTX 3090Ti** |
| 单 epoch 耗时 | 约 2 小时 |
| 总训练成本 | **约 60 GPU 小时**（30 × 2h，单卡） |

这张表有几处值得停下来看：

**「仅 MegaDepth」是重要限定**。这意味着模型完全没见过室内数据，ScanNet 上的全部结果都是**跨域零样本泛化**。这一点极大改变了对表 3 的解读——VMatcher-B 在 ScanNet 上 25.0/43.9/60.0 与同样只训 MegaDepth 的 ELoFTR 打平，但落后 AspanFormer（26.4/45.7/62.4）。需要核查 AspanFormer 的训练数据是否包含 ScanNet（论文未说明，**留作 unknown**），如果包含，则这个差距部分来自训练域而非架构。

**batch size = 1 + 梯度累积**这个组合暴露了显存约束。3090Ti 只有 24GB，半稠密方法在 832×832（MegaDepth 常见训练分辨率）下的粗特征相关矩阵已经很大，单样本就吃满。B 型累积 8、T 型累积 32 说明 T 型显存占用小很多，可以塞更多累积步。**注意梯度累积不等价于真 batch**——BatchNorm 的统计量仍按单样本估计，这对主干里大量 BN 层的行为有影响。**推断**：这可能是一个未被探索的提升空间，用更大真实 batch 或换 GroupNorm 重训或许有余量。

**60 GPU 小时是这篇论文最被低估的数字**。对比 RoMa 系列、LoMa 这类需要多卡多天的工作，VMatcher 的训练成本低了一到两个数量级。这直接决定了它的复现友好度（见第 7 节）。

#### 推理流程

1. 图像预处理与缩放。协议按数据集不同：HPatches 短边 480；MegaDepth 长边 1184（半稠密）；ScanNet 640×480；Aachen v1.1 长边 1184；InLoc 长边 800。
2. VGG 主干前向，**conv 与 BN 融合**（推理期 reparameterization，省一次逐通道仿射）。
3. 混合主干前向，24 层（B）或 14 层（T）。
4. 粗特征相关 → dual-softmax（Opt 变体跳过）→ MNN + 阈值 $\tau$ 取粗匹配。论文未给 $\tau$ 的具体值，**留作 unknown，需查代码**。
5. 细特征融合 + patch 抠取 → 两阶段精化 → 输出亚像素匹配。
6. 下游 RANSAC。论文按 LightGlue 的做法**对每个模型在每个测试集上单独调 RANSAC 内点阈值**，理由是评测重点在模型而非 RANSAC。这是一个正确但常被忽略的公平性处理。

**推理期的两个工程注意点**：

- 论文 5 节明确**关闭 FlashAttention** 以保证对比公平（因为 VMatcher 只有 4 层注意力，从 FlashAttention 获益远小于纯 Transformer 基线；附录 F 补了开启 FlashAttention 的图 6，结论不变）。这说明**实际部署时基线的加速空间比 VMatcher 大**，纸面上的加速比在生产环境可能收窄。
- 全部运行时都标了 `mp`（mixed precision）。所以报告的数字都是 AMP 下的，FP32 场景需重新测。
- 部分 Mamba 实现依赖 Triton kernel（附录 H），**必须有 GPU**，且对 Triton / CUDA 版本敏感。

<!--SECTION:contrib-->

## 3. 关键贡献

按「真贡献 / 工程整合 / 有价值的负面结果」三类拆开。

### 真贡献

1. **首次把混合 Mamba-Transformer 主干做进半稠密匹配，并给出「混合必要」的实证。** 这不只是「换个 backbone」——论文的消融（表 6 行 a/b/c/full）证明了超加性：单独 Mamba +3.6、单独注意力 +3.1、混合 +7.7。这个结果本身回答了一个非平凡的问题：Mamba 与注意力在匹配任务里是替代关系还是互补关系？答案是互补，而且理由清楚（SSM 因果单向 vs 匹配需要跨图双向）。这条结论对其他视觉任务的混合架构设计也有参考价值。

2. **提出并验证了「Mamba 的选择性扫描可以替代手工设计的注意力稀疏化」这一假设。** 前作（QuadTree 的四叉树、AspanFormer 的流图、ELoFTR 的聚合注意力）都在手工设计信息筛选结构；VMatcher 证明了把这活儿交给 Mamba 后，降采样可以退化到最朴素的双线性插值，而附录 D.1 的四种「更聪明」降采样方案反而更差。这是对该假设的正向支持。

3. **发现 RoPE 在混合架构中是冗余的（消融行 g）。** 去掉自注意力的 RoPE 后 69.7/81.2/88.9 @86.79ms，优于完整模型 69.5/81.1/88.9 @87.56ms——更快且（微弱）更准。论文给的解释是 Mamba 的顺序扫描与参数结构本身编码位置信息。虽然增益幅度在噪声范围内，但**方向是明确的：混合架构里 SSM 分支充当隐式位置编码器**。这是一条可迁移的设计洞察，而且反直觉（此前 LoFTR / ELoFTR / AspanFormer / LightGlue 全都用位置编码）。

4. **给出了半稠密匹配在多分辨率下的完整运行时分解（Figure 4 + 附录 Figure 6）。** 逐组件、三分辨率、开关 FlashAttention 两套。这个数据本身有独立价值：它揭示了高分辨率下瓶颈已从主干转移到 CoarseMatching，指明了下一步该优化哪里（详见 4.1 节）。这类诚实的成本剖析在效率论文里并不常见——多数只报端到端时间。

### 工程整合（沿用而非发明）

5. **coarse-to-fine 半稠密骨架**沿用 LoFTR；**两阶段亚像素细化**明确「Adapted from ELoFTR」；**dual-softmax + MNN 粗匹配**沿用 LoFTR 系列；**Opt 变体省 dual-softmax** 沿用 ELoFTR；**三项损失结构**沿用 SuperGlue / LoFTR / AspanFormer / ELoFTR；**MambaVision 块**直接用 Hatamizadeh & Kautz 的设计，未做修改；**RANSAC 阈值逐数据集调优**的评测协议沿用 LightGlue。

6. **轻量 VGG 主干（1.5M vs RepVGG 9.5M）** 属于合理的工程取舍，且有消融支撑（行 d）。但「用轻主干」本身不是新想法，XFeat 等已在稀疏路线上做过。

7. **行扫 / 列扫交替（M / M_s）** 是对 VMamba Cross-Scan 思路的简化版本（两向而非四向、跨层分摊而非同层并行）。算改良而非原创。

### 有价值的负面结果

这类结果论文写得很克制但对读者很有用：

8. **双向 Mamba 不值得（附录表 7）**：B-Bi 69.3/81.0/88.8 @97.67ms vs B 69.6/81.1/88.9 @87.56ms——精度不升、时间 +11.5%。T 型同理（T-Bi 69.4/80.6/88.6 @86.25ms vs T 69.4/81.0/88.8 @79.46ms）。论文指出这与 MambaVision / Vim 在其他视觉任务上的发现一致。**读法**：既然 MambaVision 块内已有双向卷积旁路 + 层间有转置扫描，再叠一层序列翻转就是第三次补同一个洞，边际收益归零。

9. **Vanilla Mamba 不如 MambaVision（附录 D.2）**：慢近 1.5× 且精度略低，无论单向双向配置。

10. **注意力后加 MLP 有害（消融行 f）**：67.7 @89.77ms，比不加的 69.5 @87.56ms 更差更慢。

11. **标准 FFN 不如 gMLP（消融行 e）**：68.1 @86.86ms vs 69.5 @87.56ms——省 0.7ms 掉 1.4 点，不划算。

<!--SECTION:experiments-->

## 4. 实验与证据

| 维度 | 内容 |
|---|---|
| 训练数据 | **仅 MegaDepth**（196 地标，COLMAP SfM + MVS 深度）。所有其他数据集上的结果均为跨域零样本泛化 |
| 评测数据集 | HPatches（单应，57+59 平面场景 × 6 图）／MegaDepth 1500 对（室外相对位姿，"Sacre Coeur" + "St. Peter's Square"）／ScanNet 1500 对（室内相对位姿）／Aachen v1.1（室外定位，day/night）／InLoc（室内定位，DUC1/DUC2）／IMC 2020 验证集（旋转不变性，附录 E） |
| Baseline（稀疏） | SP+NN、SP+SG、SP+LG、DISK+LG、ALIKED+LG（均取 top-2048 关键点，HPatches 上比 top-1024 匹配） |
| Baseline（半稠密） | QuadTree、AspanFormer、LoFTR、ELoFTR、ELoFTR_Opt |
| **明确排除** | **全部 dense 方法**（RoMa 等）——论文 5 节称其「computational demands and runtime significantly exceed those of sparse and semi-dense approaches」。这限制了与仓库内 RoMa / RoMav2 / LoMa 的直接可比性 |
| 指标 | HPatches：角点重投影误差 AUC@3/5/10px；相对位姿：旋转与平移误差取**最大值**，AUC@5°/10°/20°；定位：位姿落在 (0.25m,2°)/(0.5m,5°)/(1.0m,10°) 内的百分比；旋转不变性：重投影误差 <3px 的正确匹配比例 |
| RANSAC | 两套都报：PoseLib LO-RANSAC 与 OpenCV RANSAC。**内点阈值按 LightGlue 做法对每个模型每个数据集单独调优** |
| 公平性处理 | 关闭 FlashAttention（附录 F 补开启版）；稀疏方法的检测与匹配时间分开报（因为 SfM 场景可缓存关键点，直接比对半稠密不公平）；运行时标 `mp` 表示混合精度 |
| 主要结果 | HPatches：VMatcher-T 70.2/79.3/87.4 领先；MegaDepth：VMatcher-B 69.6/81.1/88.9 微弱领先且更快；ScanNet：**AspanFormer 领先**（26.4/45.7/62.4），VMatcher-B 25.0/43.9/60.0 与 ELoFTR 25.0/43.8/60.0 打平；Aachen / InLoc：作者自述差异统计不显著 |
| 消融（表 6，7 行） | 见 3 节与 4.1 节。覆盖：混合必要性（a/b/c）、主干选择（d）、gMLP vs FFN（e）、注意力后 MLP（f）、RoPE 必要性（g） |
| 附录实验 | 表 7 单向 vs 双向；表 8 五种降采样方法运行时；Figure 5 双向 MambaVision 块结构；Figure 6 开 FlashAttention 的运行时分解；Figure 7 扫描方向可视化；Figure 8 IMC 2020 旋转不变性；Figure 9 匹配可视化（未过滤错匹配） |
| 作者承认的失败案例 | ①相对位姿平移误差因尺度歧义不可靠，**影响 ScanNet 1500 对中的 139 对**；②Aachen v1.1 数据集饱和、InLoc query 样本少，定位差异统计不显著；③旋转不变性差（Figure 8）；④低分辨率下无效率优势（Mamba 每层约 0.8ms 常数开销）；⑤依赖 GPU 与 Triton 实现（附录 H） |
| 未做的对照（unknown） | 未与同参数量的纯卷积 / 纯线性注意力主干对照，因此无法隔离「必须是 Mamba」与「任何线性算子皆可」；未报告显存占用；未报告基线的训练数据是否一致（尤其 AspanFormer 在 ScanNet 上是否 in-domain） |

<!--SECTION:performance-->

### 4.1 效果与性能解析

#### 先把精度的量级说清楚：这不是精度论文

MegaDepth（表 2，LO-RANSAC）从 LoFTR 到 VMatcher-B 的全部进展：

| Method | AUC@5° | AUC@10° | AUC@20° | 时间 |
|---|---|---|---|---|
| LoFTR | 68.3 | 80.1 | 88.3 | 126.94ms |
| AspanFormer | 69.2 | 80.9 | 88.7 | 160.73ms |
| ELoFTR | 69.4 | 80.8 | 88.7 | 100.25ms |
| **VMatcher-B** | **69.6** | **81.1** | **88.9** | **87.56ms** |
| VMatcher-T | 69.4 | 81.0 | 88.8 | 79.46ms |
| VMatcher-B_Opt | 69.5 | 81.0 | 88.7 | 66.16ms |

VMatcher-B 相对 ELoFTR 的精度增益是 **+0.2 / +0.3 / +0.2**。而论文 5.2 节自己给的整体尺度是各模型差异 "minimal (≈1.2% in AUC@10°)"，并直言 "the primary distinction lying in computational efficiency"。作者的自我定位非常准确，不该用「刷了 SOTA」来读这篇论文。

**判断**：0.2–0.3 个 AUC 点在 1500 对样本上落在统计噪声内。把 VMatcher-B 与 ELoFTR 视为**同精度档位**是唯一稳妥的读法。真正可信的差异是时间：87.56ms vs 100.25ms，即 1.15×。

#### 效率增益的来源与成立条件

![三种分辨率下的逐组件运行时分解：480×640 时 VMatcher-B（24.52ms）略慢于 ELoFTR（23.92ms）；1200×1600 时 VMatcher-T_Opt（107.80ms）远快于 ELoFTR（222.46ms）。来源：arXiv 2507.23371, Figure 4](../../assets/image-matching/2025-vmatcher/runtime-breakdown.png)

*图注：论文 Figure 4，在 ScanNet 上按组件分解（VGGBackbone / MambaVision / gMLP / DS Transf. / RepVGGBackbone / ELoFTR Transf. / ConcatMLP / CoarseMatching / FineRefinement / FineMatching），三列分别是 480×640、900×1200、1200×1600。*

把三个分辨率的端到端数字并排看，趋势非常清楚：

| 分辨率 | ELoFTR | VMatcher-B | VMatcher-T | ELoFTR_Opt | VMatcher-B_Opt | VMatcher-T_Opt |
|---|---|---|---|---|---|---|
| 480×640 | 23.92ms | **24.52ms** | 19.41ms | 18.59ms | 19.84ms | 14.54ms |
| 900×1200 | 99.84ms | 85.77ms | 74.56ms | 70.80ms | 63.58ms | 52.12ms |
| 1200×1600 | 222.46ms | 186.44ms | 164.55ms | 145.74ms | 129.50ms | 107.80ms |

**结论一：低分辨率下 VMatcher-B 反而更慢。** 480×640 上 24.52ms vs ELoFTR 的 23.92ms，B_Opt 19.84ms vs ELoFTR_Opt 18.59ms——两组都是 VMatcher 略慢。论文 5.4 节给出了机制解释：Mamba 作为序列长度依赖的模型，**每层有约 0.8ms 的常数开销**。B 型有 24 层，粗算 24 × 0.8 ≈ 19ms 的固定成本，在总时间只有 24ms 的场景里这就是全部。这个常数开销来自选择性扫描 kernel 的启动与状态初始化，与序列长度无关。

**结论二：优势随分辨率单调放大。** ELoFTR / VMatcher-B 的比值从 0.98×（480×640）→ 1.16×（900×1200）→ 1.19×（1200×1600）。最极端的对比是 VMatcher-T_Opt 107.80ms vs ELoFTR 222.46ms，2.06×。原因是注意力的 $O(L^2)$ 与 Mamba 的 $O(L)$ 在 $L$ 增大时差距按 $L$ 线性拉开，而常数开销被摊薄。论文附录 H 第二条 limitation 就是这个：「For smaller sequences, its runtime is comparable to Transformer-based models, but for larger sequences, it demonstrates marked efficiency gains.」

**结论三（论文没明说，但 Figure 4 直接可读）：高分辨率下瓶颈已经不在主干。** 观察 1200×1600 列各组件的占比变化——CoarseMatching 的条段占比相比 480×640 时暴涨。这是必然的：粗匹配要算 $L_A \times L_B$ 的完整相关矩阵与 dual-softmax，成本严格 $O(L^2)$ ，而且**这部分不含任何可优化的注意力**，是纯粹的矩阵乘 + 归一化。当主干被 Mamba 线性化后， $O(L^2)$ 的粗匹配就成了新的主导项。

这个观察解释了两件事：

1. **为什么 Opt 变体（省 dual-softmax）在高分辨率下收益特别大。** 1200×1600 上 VMatcher-B → B_Opt 是 186.44 → 129.50ms（省 30.5%），而 480×640 上是 24.52 → 19.84ms（省 19.1%）。省掉的正是主导项的一部分。
2. **VMatcher 的效率改进已接近这条路线的天花板。** 继续优化主干的边际收益在递减，下一个瓶颈是粗匹配的全对全相关。要突破就得改匹配范式本身（比如层级匹配、或先粗筛候选再算相关），而这已经超出「换主干」的范畴。**这是本文最有价值的工程指向，也是它自己承认「future work may focus on further refining the architecture」的具体内涵。**

**结论四：加速比在真实部署中会收窄。** 论文 5 节为公平关闭了 FlashAttention，附录 F 补了开启版（Figure 6）。对比两组数字：1200×1600 上 ELoFTR 从 222.46ms（图 4）降到 197.41ms（图 6），降 11.3%；VMatcher-B 从 186.44 降到 173.95ms，降 6.7%。附录 F 的解释是 VMatcher 的 Transformer 层太少，从 FlashAttention 获益有限。**推断**：这是混合架构的一个隐性代价——它把自己从「注意力优化生态」里摘出去了。FlashAttention、各类 attention kernel、注意力量化方案的持续进步都惠及基线更多。论文声称结论不变（VMatcher 仍领先）确实成立，但差距在缩小，而且这个方向的趋势对 VMatcher 不利。

#### 参数量与效率的关系不是简单正比

VMatcher-B 是 9.5M 参数、24 层；ELoFTR 光主干（RepVGG）就是 9.5M。所以 **VMatcher 用一个 ELoFTR 主干的参数预算装下了整个模型**。但注意 T 型（6.9M，14 层）相对 B 型的加速幅度随分辨率**递减**：480×640 快 20.8%（19.41 vs 24.52），900×1200 快 13.1%（74.56 vs 85.77），1200×1600 只快 11.7%（164.55 vs 186.44）。**推断**：层数减半带来的常数开销节省（约 10 × 0.8 = 8ms）在低分辨率占比大，高分辨率下被 $O(L^2)$ 的粗匹配（两个变体完全相同）稀释。所以「选 T 还是 B」的判断也依赖分辨率：低分辨率选 T 收益明显，高分辨率两者差距不大，可以为那 0.2 个 AUC 点选 B。

（本节曾记录一处「900×1200 下 T_Opt 慢于 B_Opt」的反常，**已于 2026-08-03 核实为误读**：以 400 dpi 重渲染 Figure 4 中间面板逐柱比对后确认，70.80ms 属于 ELoFTR_Opt、52.12ms 才是 VMatcher-T_Opt，单调性并未被打破。误读源于 `pdftotext -layout` 对三栏并排图的标签抽取会打乱列序——**凡从 layout 文本读多面板图的数值，都必须回到渲染图逐柱核对**。）

#### 消融揭示了什么

表 6 有三条超出「加了更好」常规叙事的结论。

**(1) 混合是超加性的，不是简单叠加。** 已在 2.2 节展开：7.7 > 3.1 + 3.6。这是全表最重要的一行组合。附带一个容易忽略的细节：行 b（只有注意力，69.51ms）比行 c（只有 Mamba，80.14ms）**更快**。在 480×640 附近的分辨率上，Mamba 分支不是效率优势的来源而是负担；它的价值在这个 ablation 的分辨率下纯粹体现在精度（65.4 > 64.9）。这提醒我们：消融表的运行时是在 MegaDepth 协议（长边 1184）下测的，而效率叙事需要更高分辨率才成立，两套证据的适用区间不完全重合。

**(2) RoPE 是冗余的（行 g：69.7/81.2/88.9 @86.79ms vs 完整 69.5/81.1/88.9 @87.56ms）。** 三个指标里两个微升一个持平，时间省 0.77ms。**判断**：增益幅度（+0.2 AUC）在噪声内，不足以下强结论说「RoPE 有害」；但足以下结论说「RoPE 在此架构中不必要」——因为它是有成本的，而收益为零或负。论文的机制解释（Mamba 的顺序扫描与参数结构隐含位置信息）是合理的：SSM 沿固定顺序递推，第 $i$ 个 token 的状态天然编码了「它是第几个」；行 / 列扫交替进一步给了二维方向信息。**这条对其他混合架构有直接可迁移价值**——如果你在 SSM 后接注意力，位置编码可以先试着去掉。

**(3) 注意力后加 MLP 有害（行 f：67.7 @89.77ms）。** 掉 1.8 点且慢 2.2ms，双重损失。这在 Transformer 语境里相当反常——FFN 是标准配置。**推断**两个原因：其一，主干里已有 20 层 gMLP 提供逐 token 非线性容量，注意力层再加是功能重复；其二，只有 4 层注意力意味着这些新增 MLP 参数收到的梯度信号很稀薄（每个样本只经过 4 次），在 batch=1 + 30 epoch 的训练预算下难以训好，反而成为噪声源。这条与行 e（gMLP 换标准 FFN 掉 1.4 点）合起来看，说明**这个架构里非线性变换容量的位置安排是敏感的**：放在 Mamba 之间（gMLP）有效，放在注意力之后无效。

**(4) 双向 Mamba 不值得（附录表 7）**：B-Bi 精度全项微降（69.3/81.0/88.8 vs 69.6/81.1/88.9）而时间 +11.5%（97.67 vs 87.56ms）。T-Bi 同样（69.4/80.6/88.6 @86.25ms vs 69.4/81.0/88.8 @79.46ms）。论文指出这与 MambaVision / Vim 在其他视觉任务的发现一致。**读法（推断）**：VMatcher 已经用三种机制补过因果性的洞——MambaVision 块内的双向卷积旁路、层间的行 / 列转置扫描、以及注意力层本身。序列翻转是第四次补同一个洞，边际收益归零，只剩成本。这个负面结果对想「给 Mamba 加双向」的人是明确的省时提示。

#### 旋转不变性：一个被 Figure 8 暴露的硬短板

附录 E 按 DISK 的协议在 IMC 2020 验证集上测：对每个角度 $\theta$ 随机取 36 张图与其旋转版本匹配，统计重投影误差 <3px 的正确匹配比例。Figure 8 的横轴是 0–90°。

从图形态可读出：正确匹配率在小角度下高，随 $\theta$ 增大快速衰减。**论文正文对这张图不置一词——只在附录说"Results are shown in Fig. 8"，没有任何解读。** 这个沉默本身值得注意。

**判断**：这是半稠密 / detector-free 路线的共性短板，不是 VMatcher 独有的缺陷，但它是**结构性**的：

1. 训练数据 MegaDepth 是旅游地标照片，绝大多数是重力对齐的正常视角，旋转分布极窄。
2. 主干里的卷积（VGG 主干、MambaVision 的 Conv1d 分支）没有旋转等变性。
3. **更特殊的是 Mamba 的扫描顺序引入了额外的旋转敏感性**：行主序展平在图像旋转 90° 后变成列主序，扫描到的序列完全不同。VMatcher 用 M / M_s 交替覆盖了行 / 列两种，但 45° 这类中间角度两者都不匹配。**推断这使 VMatcher 的旋转敏感性可能比纯 Transformer 基线更严重**——注意力对 token 顺序是置换不变的（位置信息只通过 RoPE 注入，而 RoPE 在此架构里还可以去掉），Mamba 对顺序是本质敏感的。论文没做这个对照（没有 ELoFTR 在同一 IMC 协议下的旋转曲线），**留作 unknown，但这是个值得实测的假设**。

对照仓库内的解法：[LoMa](2026-loma.md) 专门提供了旋转不变的 **LoMa-R** 权重面向 aerial 场景，说明这个问题在实用中确实要单独处理。

#### 可比性问题：三处需要打折的地方

**(1) ScanNet 的 139/1500 对缺陷（论文 5.2 节自己指出）。** 原文：相对位姿的平移误差由真值与估计平移向量的**夹角**得出，「becomes unreliable due to scale ambiguity, especially with small ground-truth translation norms ($\|t_{GT}\|$)。This affects 139 of 1500 image pairs in the ScanNet test split.」

机制解释：单目相对位姿只能恢复平移方向不能恢复尺度，所以误差只能用夹角度量。但当真实平移很小（相机几乎在原地转动）时， $t_{GT}$ 本身接近零向量，其方向在数值上极不稳定——一点噪声就能让夹角变化几十度。而位姿误差取旋转与平移误差的**最大值**，于是这 139 对（9.3%）的分数几乎完全由一个不可靠的量决定。

**读法**：ScanNet 表 3 的绝对数值有约 9% 的样本不可信。但这个缺陷对**所有方法一致**，所以横向排序仍大致有效——也就是说 AspanFormer 领先 VMatcher 这个结论不会因此推翻。作者点出这一点是学术诚实的表现，而不是给自己找借口（毕竟它并不利于 VMatcher）。

**(2) ScanNet 上 VMatcher 并不领先，而且这是跨域测试。** 表 3 LO-RANSAC：AspanFormer 26.4/45.7/62.4 > ELoFTR 25.0/43.8/60.0 ≈ VMatcher-B 25.0/43.9/60.0 > VMatcher-T 23.3/42.0/58.4。VMatcher-B 与 ELoFTR 三项里两项完全相同、一项差 0.1——**这是打平，不是领先**。

需要补的背景：VMatcher 只训了 MegaDepth（室外），所以 ScanNet（室内）是完整的跨域泛化测试。AspanFormer 的训练数据是否含 ScanNet 论文未说明（**unknown**）。如果含，则这个差距部分是训练域差异而非架构优劣。但即便如此，也不能反推 VMatcher 更强——公允的表述是：**在室内跨域场景上 VMatcher 没有优势，AspanFormer 更准但慢一倍（49.70 vs 24.52ms）**。VMatcher 的卖点在这张表上体现为「同精度快一倍」而非「更准」。

值得单独指出的亮点是 **VMatcher-T_Opt 在 ScanNet 上的性价比**：22.9/41.4/58.5 @14.54ms。它比所有稀疏方法都准（最好的稀疏是 SP+SG 22.1/40.8/58.1 @57.93ms），同时比它们都快 4 倍。论文说它「strikes the best balance between accuracy and runtime, outperforming all sparse methods in both aspects」——这个说法是站得住的，也是全文最实用的一条结论。

**(3) 视觉定位实验不构成精度证据（论文自述）。** Aachen v1.1（表 4）：作者称差异「insignificant variations attributed to dataset saturation」——数据集已饱和，所有方法都撞在天花板上（Day @1.0m,10° 全部 98–99.4%）。InLoc（表 5）：作者称差异「statistically insignificant due to limited query samples per test split」——DUC1/DUC2 的 query 数量太少（各百余个），单个 query 的成败就能改变百分点。

**判断**：表 4/5 应当**只作为运行时证据**读，不作为精度证据。作为运行时证据它们是有效的：InLoc 上 VMatcher-T_Opt 24.82ms vs ELoFTR 39.44ms vs SP+SG 153.12ms——「optimised models achieving sparse-like runtime speeds」这个论断被支撑了。

**(4) 与 dense 方法完全没有对比。** 论文 5 节明确排除全部 dense 方法（RoMa 等），理由是计算需求过高。这是合理的实验设计（比不同量级的方法确实没意义），但作为读者要清楚：**VMatcher 的精度上限远低于 RoMa / RoMa v2**，它们不在同一个 trade-off 曲线的同一段。想知道精度天花板在哪，得看 [RoMa v2](2025-romav2.md) 那条线。

<!--SECTION:limits-->

## 5. 局限与风险

### 论文明确承认

**1. 相对位姿的平移误差不可靠，影响 ScanNet 1500 对中的 139 对（5.2 节）。** 原文：误差由真值与估计平移向量的夹角得出，「becomes unreliable due to scale ambiguity, especially with small ground-truth translation norms」。9.3% 的样本分数由一个数值不稳定的量决定，而位姿误差取旋转 / 平移误差的**最大值**，所以这些样本的成绩基本是噪声。作者主动披露这一点值得肯定——它并不利于自己的数字。**影响范围**：表 3 的绝对数值需打折；因为对所有方法一致，横向排序仍大致有效。

**2. Mamba 的效率增益依赖序列长度，短序列下无优势（附录 H）。** 原文：「For smaller sequences, its runtime is comparable to Transformer-based models, but for larger sequences, it demonstrates marked efficiency gains.」配合 5.4 节的「每层约 0.8ms 常数开销」，这在 Figure 4 上体现为 480×640 下 VMatcher-B（24.52ms）实际慢于 ELoFTR（23.92ms）。**这直接划定了适用边界**：低分辨率实时场景（比如 640×480 的 VIO 前端）用 VMatcher-B 是负收益，只有 T_Opt 变体（14.54ms）还有优势。

**3. 依赖 GPU 与 Triton 实现（附录 H 第一条）。** 原文：「a portion of the Mamba model is implemented in Triton, requiring a Graphics Processing Unit」。这不是普通的「需要 GPU」——是需要能编译运行 Triton kernel 的特定 CUDA 环境。作者试图淡化（「powerful hardware is common in state-of-the-art feature matching methods」），但这个类比不成立：ELoFTR 是纯 PyTorch 算子，可以导 ONNX、跑 TensorRT、跑 CPU、跑移动端 NPU；VMatcher 的选择性扫描 kernel 做不到。**这是本文最被低估的落地障碍**，下面「工程落地风险」详述。

**4. 视觉定位实验的差异不显著（5.3 节）。** Aachen v1.1 归因于「dataset saturation」，InLoc 归因于「limited query samples per test split」。作者主动声明这些实验只证明了运行时优势。

**5. 精度增益极小（5.2 节）。** 「minimal (≈1.2% in AUC@10°)」、「the primary distinction lying in computational efficiency」。这是自我定位而非缺陷，但读者容易误读为刷榜论文。

### 我推断的风险

**6. 旋转不变性差，而且可能比纯 Transformer 更差。** 附录 E / Figure 8 给出了 IMC 2020 上的旋转不变性曲线，但**论文正文完全没有讨论**，只说 "Results are shown in Fig. 8"。这个沉默值得注意。从图形态看正确匹配率随角度快速衰减。

机制上有三层原因，第三层是 VMatcher 特有的：

- 训练数据 MegaDepth 全是重力对齐的旅游照片，旋转分布极窄；
- 卷积主干与 MambaVision 的 Conv1d 分支都不具旋转等变性；
- **Mamba 的扫描顺序引入了架构级的旋转敏感性**：把 2D 特征图展平成 1D 序列，图像旋转 90° 后行主序变列主序，序列内容完全不同。VMatcher 用 M / M_s 交替覆盖行 / 列两个方向，但 45° 这类中间角度两者都不对应。而注意力对 token 顺序本质是置换不变的（位置信息只经 RoPE 注入，且本文消融显示 RoPE 可去）。**推断：VMatcher 的旋转敏感性可能严格强于同等的纯 Transformer 基线** 论文没做这个对照（缺 ELoFTR 在同一 IMC 协议下的曲线），**留作待验证的假设**。仓库内 [LoMa](2026-loma.md) 专门提供旋转不变的 LoMa-R 权重面向 aerial 场景，可见这个问题在实用中需单独处理。

**7. 效率改进已接近这条路线的天花板。** Figure 4 显示高分辨率下 CoarseMatching 占比暴涨——主干被线性化后， $O(L^2)$ 的全对全粗相关成了新主导项，而这部分不含注意力、无法用同一招优化。继续改主干的边际收益递减。**要再进一步必须改匹配范式本身**（层级候选筛选、稀疏化相关计算等），已超出「换主干」的范畴。

**8. 混合架构使自己脱离了注意力优化生态。** 附录 F 的数据：开启 FlashAttention 后 ELoFTR 从 222.46 → 197.41ms（-11.3%），VMatcher-B 从 186.44 → 173.95ms（-6.7%）。作者的说法是 VMatcher 的 Transformer 层太少所以获益有限——但这句话的另一面是：**基线获益更多**。FlashAttention 之后还会有更多注意力 kernel 优化、注意力量化、稀疏注意力硬件支持，这些进步的绝大部分不惠及 VMatcher。**推断：纸面加速比会随时间被侵蚀。** 反过来，附录 H 第二条也提了 Mamba 作为新架构「likely to benefit from future optimisations」——这是对冲，但 Mamba 生态的成熟度与投入量目前远不及注意力。

**9. 训练配置留下的余量未被探索。** batch size = 1 + 梯度累积 8/32 是显存受限的妥协。梯度累积不等价于真 batch：主干里大量 BatchNorm 层的统计量仍按单样本估计，这对训练稳定性和最终精度都有影响。**推断**：用多卡大 batch 或把 BN 换成 GroupNorm / LayerNorm 重训，可能还有未榨干的精度余量。这也意味着论文报告的精度不一定是这个架构的上限。

**10. 「必须是 Mamba」这一点未被隔离。** 消融只做了「有 / 无 MambaVision 模块」，没做「MambaVision 换成同参数量的纯卷积块 / 纯线性注意力块」。所以 3.3 节「选择性扫描替代精巧稀疏化」这个核心论证只有正面证据，缺少排除性证据。有可能任何一个线性复杂度的长程算子都能达到类似效果，Mamba 的选择性并非关键。**这是全文最重要的缺失对照。**

**11. 仅训 MegaDepth 意味着泛化边界窄。** 所有非 MegaDepth 结果都是跨域零样本，而 ScanNet 上的表现（不领先 AspanFormer）就是这个限制的直接体现。室内、水下、航拍、医学影像等域外场景表现未知。

### 工程落地风险

**12. Triton kernel 依赖是端侧部署的硬阻塞。** 具体后果链条：

- **ONNX / TensorRT 导出困难**：选择性扫描是自定义 kernel，没有对应 ONNX op，需手写 plugin。
- **CPU 推理不可用**：无 fallback 实现。
- **移动端 / 边缘 NPU 不可用**：Triton 不面向这些后端。
- **环境脆性**：Triton 版本、CUDA 版本、`mamba-ssm` 与 `causal-conv1d` 包的编译都可能失败，这是 Mamba 系工作最常见的复现坑。

**判断**：VMatcher 的目标场景是「real-time applications」，而实时应用有相当比例在边缘设备上。Triton 依赖恰好挡住了这部分市场。它真正适合的是**有 GPU 的实时场景**（数据中心推理、带独显的机器人 / 车载计算平台）。

**13. 混合精度是报告数字的前提。** 所有运行时都标 `mp`。FP32 场景下的相对优劣需重测。

**14. 单作者项目的维护风险。** 见第 7 节。

**15. 与其他 Mamba 库的版本冲突。** 若已有基于 `mamba-ssm` 的其他组件（如 Vim 系模型），版本要求可能不兼容，需隔离环境。

### 许可证 / 数据风险

**16. 代码 MIT，风险低。** 商用友好。但需注意上游依赖：MambaVision 官方实现来自 NVIDIA（许可需单独核对，NVIDIA 的视觉模型常带非商用条款），`mamba-ssm` 是 Apache-2.0。**若仓库内嵌了 MambaVision 的 NVIDIA 代码，MIT 声明可能不覆盖那部分**，商用前需逐文件核对 header。

**17. MegaDepth 数据的许可需自查。** MegaDepth 由互联网旅游照片经 COLMAP 重建而来，原始照片版权状态复杂。学术使用惯例上无碍，商用训练需谨慎。

<!--SECTION:lineage-->

## 方法谱系

VMatcher 在仓库内的位置是**半稠密（detector-free）路线的效率分支**。它的谱系关系分三层。

### 直接承接：LoFTR → ELoFTR → VMatcher

这是主干线。VMatcher 沿用了 LoFTR 奠定的 coarse-to-fine 半稠密范式（1/8 粗特征全对全交互 + 细层精化），并明确「Adapted from ELoFTR」采用了 ELoFTR 的两阶段亚像素细化模块与 Opt 变体（省 dual-softmax）的做法。三者的差异是**同一骨架下主干交互模块的三次迭代**：

- **LoFTR（2021）**：线性注意力。首创半稠密范式，但最慢（MegaDepth 126.94ms）。
- **ELoFTR（2024）**：聚合注意力（Q 用 depth-wise conv、K/V 用 max-pooling）。效率大幅改善（100.25ms），是 VMatcher 的直接对标对象。
- **VMatcher（2025）**：混合 Mamba-Transformer。87.56ms，且优势随分辨率放大。

LoFTR 与 ELoFTR 仓库内**尚无独立分析文件**（`papers/image-matching/` 下缺 LoFTR / ELoFTR 条目），这是一个明显的谱系空洞——VMatcher 的两个最重要前作都还没建档。建议补上（见第 8 节）。

### 骨架外借：MambaVision

主干模块直接采用 MambaVision（Hatamizadeh & Kautz, 2024）的块设计，未做修改。论文附录 D.2 明确记录了选型过程：先试 Vanilla Mamba（单向 / 双向都试过），发现「nearly 1.5× the runtime and slightly lower performance」，于是换 MambaVision。也考察过 Vim（双向编码）与 VMamba（Cross-Scan）、EfficientVMamba（SSM + CNN 层级扫描），论文的评价是这些变体「either prioritise high accuracy or fast inference speed, often at the cost of performance」。MambaVision 仓库内亦无独立分析文件。

### 仓库内的横向关系

VMatcher 与仓库现有 image-matching 论文没有直接的取代 / 依赖关系，但构成清晰的路线对照：

- **稀疏路线**：[LightGlue](2023-lightglue.md)（自适应匹配器，VMatcher 的稀疏对照基线之一，论文的 RANSAC 调优协议也沿用它）→ [LoMa](2026-loma.md)（RoMa 团队的稀疏 scale-up 路线，提供旋转不变 LoMa-R）。
- **稠密路线**：[RoMa](2024-roma.md) → [RoMa v2](2025-romav2.md) → [MV-RoMa](2026-mv-roma.md)。精度上限更高但计算量远超，VMatcher 论文明确把这一类排除在对比之外。
- **基础模型路线**：[Zero-shot DINOv3 Matching](2026-zeroshot-dinov3-match.md)（用视觉基础模型特征做零样本匹配），与 VMatcher 的「从头训小模型」是相反的思路。
- **数据驱动泛化路线**：[GIM](2024-gim.md)（互联网视频自训练提升泛化，架构无关）。GIM 的方法论正好补 VMatcher 的短板——VMatcher 只训 MegaDepth 导致泛化窄，GIM 的自训练策略理论上可直接叠加。

**frontmatter 说明**：`supersedes` 与 `builds_on` 当前留空，因为最合适填入的 LoFTR / ELoFTR / MambaVision 三个 slug 在仓库内均不存在，填了会产生死链。待补建后应填 `supersedes: [2024-eloftr]`、`builds_on: [2021-loftr]`。

<!--SECTION:compare-->

## 6. 与相似方法对比

### 定性对比表

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| **LoFTR**（2021，半稠密奠基） | 同 coarse-to-fine 半稠密范式；同 dual-softmax + MNN 粗匹配；同三项损失结构 | LoFTR 用线性注意力主干，VMatcher 用混合 Mamba-Transformer。VMatcher 快 1.45×（B）/ 1.60×（T），精度 +1.3 AUC@5°（68.3 → 69.6） | 已无理由选 LoFTR，它在两个维度都被超越。只作为理解范式的教学参考 |
| **ELoFTR**（2024，VMatcher 的主对标） | 同范式；VMatcher **直接沿用**其两阶段亚像素细化与 Opt 变体（省 dual-softmax） | 主干不同：ELoFTR 聚合注意力（depth-wise conv + max-pool）vs VMatcher 混合 Mamba。主干规模不同：RepVGG 9.5M vs 轻量 VGG 1.5M | **低分辨率（≤640×480）选 ELoFTR**——VMatcher-B 在 480×640 下实际更慢（24.52 vs 23.92ms）。**高分辨率（≥1200×1600）选 VMatcher**——2.06× 加速（T_Opt 107.80 vs 222.46ms）。**需要 ONNX / TensorRT / CPU / 端侧部署必须选 ELoFTR**（VMatcher 有 Triton 硬依赖） |
| **AspanFormer**（2022，流图自适应跨度） | 同半稠密路线 | 用流图动态调整注意力跨度。**在 ScanNet 室内跨域上精度更高**（26.4/45.7/62.4 vs VMatcher-B 25.0/43.9/60.0），但慢一倍（49.70 vs 24.52ms）；MegaDepth 上则慢得多（160.73 vs 87.56ms）且精度略低 | **离线、室内、精度优先**选 AspanFormer。它是唯一在某个基准上明确压过 VMatcher 的半稠密基线，值得记住 |
| **QuadTree**（2022，四叉树注意力） | 同半稠密路线 | 层级四叉树稀疏注意力。HPatches 上精度尚可（69.5/79.2/87.3），但 MegaDepth 上 398.38ms——比 VMatcher-B 慢 4.5× | 不推荐。稀疏化的实现开销吃掉了理论收益 |
| **[LightGlue](2023-lightglue.md)**（稀疏，VMatcher 的稀疏基线） | 都以效率为核心卖点；VMatcher 沿用其 RANSAC 逐数据集调阈值的评测协议 | LightGlue 是稀疏 detector+matcher（需 SuperPoint / DISK / ALIKED 前置检测），VMatcher 是 detector-free。**稀疏方法可缓存关键点**——SfM 场景下这是结构性优势，论文 4 节专门讨论了这个不对称性并把检测 / 匹配时间分开报 | **SfM / 大规模重建选 LightGlue**（关键点抽一次可复用，实际总成本远低于名义单对时间）。**无纹理区域、需要高召回的场景选 VMatcher**（ScanNet 上 VMatcher-T_Opt 22.9/41.4/58.5 @14.54ms 比最好的稀疏 SP+SG 22.1/40.8/58.1 @57.93ms 又准又快 4×） |
| **[LoMa](2026-loma.md)**（2026，稀疏 scale-up） | 都在追求「实用的匹配前端」 | 路线相反：LoMa 靠 scale up（大数据混合 + 大模型 + 现代 recipe，DeDoDe+DaD+LightGlue 组合）提精度，VMatcher 靠架构换效率、精度持平。LoMa 训练代码未开源、VMatcher 全开源。**LoMa 提供旋转不变 LoMa-R 权重，VMatcher 旋转不变性差** | **鲁棒性 / 困难对 / 旋转场景选 LoMa**（HardMatch +18.6 mAA、WxBS +29.5 mAA 的量级远超 VMatcher 的 +0.2 AUC）。**要自己训、要改架构、要 GPU 上高分辨率实时选 VMatcher** |
| **[RoMa v2](2025-romav2.md)**（稠密） | 都做图像匹配 | 稠密 warp 路线，精度上限显著更高。**VMatcher 论文明确把 dense 方法排除在对比外**，理由是「computational demands and runtime significantly exceed」 | **精度优先、可接受高算力**选 RoMa v2。两者不在同一 trade-off 段，不构成竞争 |
| **[Zero-shot DINOv3 Matching](2026-zeroshot-dinov3-match.md)** | 都想降低匹配的工程成本 | 思路相反：靠视觉基础模型特征零样本匹配、不训专用模型；VMatcher 从头训 6.9–9.5M 的小模型 | **无标注数据、需快速试通、跨域要求高**选前者。**有明确部署目标、要极致效率**选 VMatcher |

### 适用场景总结

把上面浓缩成决策路径。

**选 VMatcher 的充分条件**（三条都满足才是最优选择）：

1. 分辨率高（长边 ≥1200），此时 Mamba 的线性优势能兑现；
2. 部署环境有 NVIDIA GPU 且能跑 Triton kernel；
3. 精度要求落在「与 ELoFTR 同档」即可，不追求 RoMa 级上限。

典型场景：数据中心的高分辨率 SfM 预处理、带独显的车载 / 机器人平台上的实时匹配、需要自己改架构做研究的场合。

**明确不要选 VMatcher 的情形**：

- 分辨率低（640×480 级）→ 选 ELoFTR 或 VMatcher-T_Opt，不要用 B 型；
- 需要 CPU / 端侧 / ONNX / TensorRT 部署 → 选 ELoFTR；
- 大规模 SfM（关键点可缓存）→ 选稀疏路线的 LightGlue / LoMa；
- 输入含大旋转（航拍、手持任意朝向）→ 选 LoMa-R 或其他旋转不变方案；
- 室内跨域且精度优先 → AspanFormer 更准（代价是慢一倍）；
- 追求精度上限 → RoMa v2。

**VMatcher 独有的一个价值**：作为**学习标的**它是仓库内成本最低的半稠密匹配训练入口——单卡 3090Ti、约 60 GPU 小时、MIT、训练代码齐全。这个属性上没有竞品（LoFTR / ELoFTR 训练成本更高，LoMa 训练代码未开源，RoMa 系列需多卡）。

<!--SECTION:repro-->

## 7. 复现判断

- **Git 地址**：<https://github.com/ayoussf/VMatcher>
- **是否开源**：是。
- **许可证**：MIT。商用友好，但见下方「许可风险」。
- **是否开源训练**：**是**（已核实 2026-08-03）。仓库含 `VMatch/scripts/train/train.sh`，训练链路齐全。这在 image-matching 方向不常见——仓库内 LoMa 的训练代码至今未发布。
- **代码可用性**：训练 + 推理 + 评测脚本齐全（`scripts/train/`）。论文附录 A 给出了 B / T 两个变体的完整层序列，可直接对照代码核验。附录 B 给出了全部训练超参。**可复现性的信息完整度在同类工作里属于上游水平。**
- **权重可用性**：仓库提供预训练权重（B / T 及 Opt 变体推理配置）。**具体权重文件清单需实际拉仓库确认（unknown）。**
- **数据可获得性**：仅需 MegaDepth（公开，学术可下载）。评测需额外下 HPatches、ScanNet（需申请）、Aachen v1.1、InLoc、IMC 2020。**训练数据只有一个且公开，这是很大的便利。**
- **预计环境成本**：
  - **推理**：单张消费级 GPU 即可（3090 级别绰绰有余）。
  - **训练**：**单张 RTX 3090Ti，30 epoch × 约 2 小时 ≈ 60 GPU 小时**（论文附录 B 明确记录）。按云上 3090/4090 每小时约 2–4 元估算，**全量重训成本约 150–250 元**。这个数字在当前 CV 论文里低得罕见。
  - **显存**：24GB 够用（作者的配置就是 24GB，且用 batch=1 + 梯度累积说明是压着上限跑的）。**若显存更小需进一步降分辨率或加大累积步数。**
- **环境风险（最主要的复现障碍）**：Mamba 部分依赖 Triton kernel（论文附录 H 明确）。实际会涉及 `mamba-ssm` 与 `causal-conv1d` 两个需编译的包，它们对 CUDA / PyTorch / Triton 版本组合敏感，是 Mamba 系工作最常见的翻车点。**建议先只验证环境能 import 并跑通一次 forward，再动训练。** 强烈建议用 Docker 或 conda 严格锁版本。
- **最小复现路径**：
  1. 拉仓库，按 README 装环境。**第一个检查点：`import mamba_ssm` 成功、能跑通一次 forward。** 这一步过了，剩下的都是常规工作。
  2. 下载预训练权重，在 MegaDepth 1500 对上复现表 2 的 VMatcher-B（目标 69.6/81.1/88.9 @LO-RANSAC）。注意 RANSAC 阈值需按论文做法调优，直接用默认值会对不上。
  3. 用 Figure 4 的协议在 480×640 / 1200×1600 两个分辨率上实测运行时，**验证「低分辨率无优势、高分辨率 2× 加速」这个核心声明**。这是最有信息量的一步——它直接决定了 VMatcher 对你的场景有没有用。
  4. 若要验证架构主张：跑消融行 g（去 RoPE），这是最便宜的复现（改一个 flag），且能验证一条反直觉结论。
  5. 若要全量重训：MegaDepth + 30 epoch + batch=1 + 累积 8，约 60 小时。
- **是否值得复现**：**值得，而且优先级不低**，但理由不是「精度值得」：
  - **作为学习标的**：这是仓库内成本最低、信息最完整的半稠密匹配训练链路。想亲手理解 coarse-to-fine 匹配的训练细节（真值 warp 生成、三项损失配比、亚像素回归），60 GPU 小时是极低的门槛。
  - **作为 Mamba 在稠密视觉任务上的实证样本**：混合架构的超加性、RoPE 冗余、双向无用这三条结论都可迁移到其他视觉任务，值得亲手验证。
  - **不值得复现的部分**：精度指标。0.2–0.3 AUC 的差异在噪声内，花时间验证它没有信息增益。
- **风险评估（单作者项目）**：
  - **维护风险**：单作者（Ali Youssef）项目，无机构背书，issue 响应与长期维护无保证。若在生产链路上依赖它，需做好自行维护的准备（fork + 内部维护）。
  - **正面因素**：代码规模不大（模型仅 6.9–9.5M 参数，架构在附录 A 完整披露），自行维护的成本可控；MIT 许可允许无约束 fork。
  - **许可风险（需核查）**：MambaVision 块的官方实现来自 NVIDIA。**如果仓库内嵌了 NVIDIA 的 MambaVision 代码，MIT 声明可能不覆盖那部分**（NVIDIA 的视觉模型常带非商用条款）。商用前需逐文件核对 license header 与依赖来源。这是本项目唯一的实质许可疑点，**留作待核查项**。
  - **可信度**：论文的实验诚实度较高——主动披露 ScanNet 139 对缺陷、主动声明定位实验不显著、主动承认低分辨率无优势、报告了多条负面消融结果。**这些都不利于自己却仍然写出来，是可信度的正面信号。**

<!--SECTION:next-->

## 8. 后续动作

### 谱系补建（优先级最高）

- [ ] **补建 LoFTR 分析（`papers/image-matching/2021-loftr.md`）**。它是整条半稠密路线的奠基工作，仓库内缺失导致 VMatcher / ELoFTR 的谱系无处挂靠。建议标 `landmark: true`。
- [ ] **补建 ELoFTR 分析（`papers/image-matching/2024-eloftr.md`）**。VMatcher 的直接对标与细化模块来源，缺了它 VMatcher 的 `supersedes` 无法填写。
- [ ] 补建后回填本文 frontmatter：`supersedes: [2024-eloftr]`、`builds_on: [2021-loftr]`，并把「方法谱系」节的占位说明替换为真实链接。
- [ ] 考虑是否为 MambaVision 建档（属 vision-foundation-models 方向），若建则本文 `builds_on` 追加。

### 前置知识补齐

- [ ] **在 `learning/basics-deep-learning.md` 新增「状态空间模型与 Mamba」小节**（建议锚点 `#ssm-mamba`）。内容按本文 2.3 节的四步链条组织：连续 SSM → ZOH 离散化 → 卷积化（及其在时变下失效）→ 选择性扫描。这是本仓库唯一的 Mamba 系论文，锚点建好后可回填本文 `prerequisites`。
- [ ] **新增「半稠密 coarse-to-fine 匹配范式」小节**（建议放 `learning/image-matching.md`，锚点 `#semi-dense-coarse-to-fine`）。覆盖 dual-softmax + MNN、亚像素期望回归。这个概念被 LoFTR / ELoFTR / VMatcher 三篇共用，值得独立成节。
- [ ] 上述两节建好后，回填本文 frontmatter 的 `prerequisites` 字段（当前为空）。

### 横向对比

- [ ] **创建或更新 `comparisons/image-matching/efficiency-oriented-matchers.md`**：以「效率导向的匹配器」为主题，横向排 LightGlue / ELoFTR / VMatcher / XFeat，按「分辨率 × 精度 × 时间 × 部署可行性」四维列表。本文 6 节的决策路径可直接迁移。
- [ ] **创建或更新 `comparisons/image-matching/sparse-vs-semidense-vs-dense.md`**：三条路线的 trade-off 全景。VMatcher 论文明确排除 dense 方法这件事本身就是这个对比的重要素材。

### 待核实项（本文标记的 unknown）

- [ ] **核查 MambaVision 实现的许可来源**。拉仓库检查是否内嵌 NVIDIA 代码、license header 是否与 MIT 声明冲突。这是唯一影响商用判断的疑点。
- [ ] **核查 AspanFormer 的训练数据是否包含 ScanNet**。若包含，则表 3 上 AspanFormer 领先 VMatcher 的差距部分来自训练域而非架构，需在 4.1 节修正表述。
- [ ] **核查粗匹配阈值 $\tau$ 的默认值**（论文未给，查代码 config）。
- [x] ~~核查 B 型层数计数~~ —— **已核实无误**（2026-08-03）。附录 A 的层序列 `[M G Ms G S M G Ms G C M G Ms G S M G Ms G C M G Ms G]` 按符号计数正好 24 个，T 型 `[M G Ms G S M G Ms G C M G Ms G]` 正好 14 个，与声称的 24 层 / 14 层完全一致。此前疑为不符是计数错误，非论文问题。
- [x] ~~核查 Figure 4 中 900×1200 下 T_Opt > B_Opt 的反常~~ —— **已核实为误读**（2026-08-03）。400 dpi 重渲染逐柱比对确认：900×1200 面板的真实值是 B=85.77 / T=74.56 / ELoFTR=99.84 / B_Opt=63.58 / T_Opt=52.12 / ELoFTR_Opt=70.80，单调性正常，论文无标注错误。教训：`pdftotext -layout` 抽取多面板并排图的标签会打乱列序。
- [ ] **核查权重文件清单**（B / T / B_Opt / T_Opt 各自是否有独立权重，还是同一权重不同推理配置）。

### 实验验证（若决定动手）

- [ ] **优先实测「低分辨率无优势」这条**：在 480×640 与 1200×1600 上各测 VMatcher-B / T / T_Opt 与 ELoFTR，确认 Figure 4 的趋势。这是决定它对具体场景有没有用的关键一步，成本低（只需推理）。
- [ ] **实测 VMatcher vs ELoFTR 的旋转不变性对照**（论文缺这个对照）。按附录 E 的 IMC 2020 协议，同时跑两个模型。若能证实「Mamba 扫描顺序使旋转敏感性更强」，这是一条本文推断之外的原创发现，值得记录。
- [ ] **复现消融行 g（去 RoPE）**：最便宜的架构验证，改一个 flag 即可，且验证的是一条反直觉结论。
- [ ] 若要做为复现项目，创建 `reproductions/image-matching/vmatcher/README.md`，第一个里程碑定为「Triton 环境跑通 + 表 2 精度对齐」。

### 可能的改进方向（研究性）

- [ ] **补做本文缺失的关键对照**：把 MambaVision 块换成同参数量的纯卷积块或纯线性注意力块，隔离「必须是 Mamba」与「任何线性算子皆可」。这是本文最大的论证缺口，做出来有独立价值。
- [ ] **针对新瓶颈优化 CoarseMatching**。Figure 4 显示高分辨率下它已成主导项。可探索层级候选筛选、低秩相关近似等。这是这条路线的下一个天花板。
- [ ] **叠加 GIM 式自训练**扩展训练域，缓解「仅训 MegaDepth」导致的泛化窄问题。两者正交，理论上可直接组合。
- [ ] **用多卡大 batch 或替换 BatchNorm 重训**，验证 batch=1 + 梯度累积是否留有精度余量。

## Sources

- Paper: <https://arxiv.org/abs/2507.23371>
- PDF: <https://arxiv.org/pdf/2507.23371>
- GitHub: <https://github.com/ayoussf/VMatcher>
- 全文（13 页含附录）已通过 `pdftotext -layout` 抽取并逐节核读，本文所有数字均出自论文表 1–8 与 Figure 4/6/8。
