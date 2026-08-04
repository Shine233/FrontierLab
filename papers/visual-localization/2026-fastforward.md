---
type: paper-analysis
title: "A Scene is Worth a Thousand Features: Feed-Forward Camera Localization from a Collection of Image Features"
short_name: "FastForward"
year: 2026
venue: "ICLR 2026"
arxiv: "2510.00978"
paper_url: "https://arxiv.org/abs/2510.00978"
pdf_url: "https://arxiv.org/pdf/2510.00978"
code: ""
github: ""
open_source: false
license: ""  # 未核到：arXiv abs 页无 code/项目页链接；nianticlabs 与 nianticspatial 两个 org 共 100 个公开仓库内均无对应条目
training_open_source: "false"
oss_last_checked: 2026-08-03  # 2026-08-03 核实：arXiv abs 页（2510.00978）无 code 或项目页链接；PDF 页眉为 Published as a conference paper at ICLR 2026。项目页 https://nianticspatial.github.io/fastforward/ 确实存在（HTTP 200），页内出现 github.com/nianticspatial/fastforward 但该字符串位于 HTML 注释块内（尚未启用的占位），且该仓库 API 返回 404。穷举 nianticlabs（33 repo）与 nianticspatial（13 repo）全部公开仓库无 FastForward 条目，GitHub search API 亦无结果。判定：作者已预留仓库位置但未发布，Niantic 有开源 ace/acezero/marepo/mickey 先例，补开源可能性较高，需持续追踪
direction: [visual-localization]
method_family: [feed-forward-visual-localization, scene-coordinate-regression, dust3r-based, sparse-map-representation]
tasks: [visual-relocalization, absolute-camera-pose-estimation, scene-coordinate-regression]
datasets: [Wayspots, Indoor6, RIO10, Cambridge-Landmarks, 7-Scenes, ARKitScenes, WildRGBD, ScanNet++, MegaDepth, BlenderMVS, Map-free]
metrics: [median-translation-error, median-rotation-error, accuracy@10cm-10deg, accuracy@20cm-20deg, accuracy@5cm-5deg, latency, mapping-time]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Niantic]
key_idea: "把场景表示压成「几百到几千个带 3D 锚点的图像特征」的随机集合：从 posed mapping images 随机抽 N 个 ViT 特征、各自附上射线编码（相机位置 + 视线方向），query 与这个集合在一次前馈里做 self/cross attention 直接回归 query 的场景坐标，再 PnP-RANSAC 解位姿。建图时间从 SCR 的 5–25 分钟、SfM 的数小时压到只剩一次检索（3–8 秒）。"
supersedes: []
builds_on: [2023-dust3r]
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#scale-ambiguity, basics-3d-geometry#triangulation, basics-deep-learning#vit, basics-deep-learning#attention]
updated: 2026-08-03
---

# A Scene is Worth a Thousand Features: Feed-Forward Camera Localization from a Collection of Image Features

<!--SECTION:prereq-->

## 前置知识

- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 全文的输入是「带位姿的 mapping images」，射线编码里 $r\_{ij}^k = (K\_kR\_k)^{-1}[u\_{ij}, v\_{ij}, 1]^T$ 就是把 token 中心像素反投影成视线方向，不熟悉内参 $K$ 、旋转 $R$ 、平移 $t$ 的约定读不下去 2.3。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — 本文最核心的设计（尺度归一化）与最核心的消融（Cambridge 上 1.8% → 26.7%）都直接压在尺度歧义上：为什么单靠图像拿不到度量尺度、为什么位姿能提供尺度，是理解这篇的前提。
- [3. 三角化：两条视线交出一个 3D 点](../../learning/basics-3d-geometry.md#triangulation) — 结构化定位（hLoc / Active Search / MASt3R+Kapture）的「建图慢」就慢在三角化 SfM 点云上，本文正是要绕开这一步；同时 Reloc3r 一类 RPR 也用多视图三角化来恢复绝对位置。
- [2. Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — encoder 是 ViT，图像被切成 16×16 patch 得到 $T = \frac{H}{16}\times\frac{W}{16}$ 个 token，「特征随机采样就够用」这个论证依赖 ViT token 自带全局上下文这一性质。
- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 双 decoder 的 self-attention + cross-attention 是「地图表示随 query 自适应」的实现机制。

本篇还要用到四个 basics 里没有的概念，先在这里自足说明：

- **PnP-RANSAC**：给定一组 2D-3D 对应（图像像素 ↔ 场景 3D 点）与相机内参，PnP（Perspective-n-Point）解出相机位姿；外面套 RANSAC 做鲁棒估计，随机取最小子集算候选位姿、按内点数投票，抗错误对应。本文网络的输出就是这组 2D-3D 对应，位姿由 PnP-RANSAC 求解，不是网络直接回归的。
- **SCR（Scene Coordinate Regression，场景坐标回归）**：给每个场景训一个网络，输入 query 像素、输出该像素在这个场景坐标系里的 3D 坐标，于是「地图」隐式存在网络权重里。代表方法 ACE（5 分钟训练、4MB 权重）、GLACE（25 分钟、9MB）。优点是 query 极快（0.1s）、存储极小；缺点是每换一个场景就要重训一次。
- **RPR（Relative Pose Regression，相对位姿回归）**：不做场景专训，先检索出与 query 最像的 mapping 图，再用一个通用网络回归两者的相对位姿，最后换算成绝对位姿。代表方法 Reloc3r、Map-free。优点是建图只剩检索；缺点是精度长期不如前两类，且度量尺度往往要靠启发式补。
- **图像检索（image retrieval）**：给每张 mapping 图算一个全局描述子（本文用 GeM-AP），query 来了就取最近邻 top-K。本文所谓「建图 3 秒」指的就是这一步的开销，是 Unseen 类方法唯一的建图成本。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**：FastForward 把「视觉地图」压成几百到几千个**带 3D 锚点的图像特征的随机集合**，建图阶段只剩一次图像检索（3–30 秒），query 时一次前馈直接输出场景坐标，再 PnP-RANSAC 解位姿。它不是新 backbone，而是对「最小可用地图表示是什么」这个问题给出的一个具体答案。
- **核心机制**：ViT encoder（DUSt3R 初始化、**训练时冻结**）从 posed mapping images 抽特征，随机采 N 个，每个特征加一个编码「你来自哪台相机、朝哪个方向」的射线嵌入（Fourier + MLP，逐元素相加），再与 query 特征在两个不共享权重的 ViT decoder 里做 self + cross attention。cross-attention 让地图表示**按 query 自适应**；固定 N 让推理开销与 mapping 图数量解耦。
- **与 DUSt3R 的关系**：架构灵感来自 DUSt3R，但输入不是两张图，而是「一张 query + 多张 mapping 图的特征随机采样」。因此它不需要逐对算 query 与每张 mapping 图的相对位姿，也不需要后续全局对齐。与 Map-free 一类双目 RPR 靠启发式恢复度量尺度不同，FastForward **从 mapping poses 直接继承正确尺度**。
- **尺度归一化是生死线**：把场景平移归一化到单位球（ $s = \max\{\lvert x\rvert, \lvert y\rvert, \lvert z\rvert\}$ ）后，Cambridge 上 10cm/10° 从 **1.8% 提到 26.7%**（近 15 倍），其余数据集只是小幅提升。它同时解锁了非度量训练数据（MegaDepth 的 up-to-scale SfM、BlenderMVS），这层价值比精度数字更值得记。
- **实测强项在稀疏建图与光照变化场景**：Wayspots 中位平移误差 **0.17m**（所有对手都在 0.5m 以上），Indoor6 的 10cm/10° **91.5%** / 20cm/20° **98.0%** 全场最高，连需要 ~3.5 小时建图的 MASt3R+Kapture（89.0/93.6）都被超过。建图时间从 SCR 的 5–25 分钟、SfM 的数小时压到 3–8 秒。
- **明确的弱项，别当全场景替代品**：Cambridge 上输给显式匹配的 E5+1(ALKD-LG)（0.27 vs 0.18m）——结构一致、覆盖密集的场景是显式匹配的主场；RIO10 这种含动态元素的变化室内场景，MASt3R 的 10cm/10° 45.1% 反超 FastForward 40.6%，论文附录自承「在含动态元素的困难场景上会失败」；7-Scenes 这类静态短程室内，SCR 是压倒性的（ACE 99.5% vs FastForward 90.2%）。
- **成本模型很实用**：相对高效的 ACE 基线，结构化建图的**盈亏平衡点约在 600 次重定位**。也就是说 FastForward 的位置是「按需、用量不可预测的自定义地图」，高频热门地点长期看仍该建结构化地图。服务商可以只给高人气点位建重地图。
- **开源状态：未开源，且实际不可复现**。无 code 链接，穷举 nianticlabs（33 repo）与 nianticspatial（13 repo）全部公开仓库均无对应条目；训练是 8×A100-40G × 5 天。Niantic 有开源 ace / acezero / marepo / mickey 的先例，值得持续追踪。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **问题定义**：视觉定位要先建一个当「视觉地图」用的场景表示，而**表示的选择直接决定系统的可用性**。论文摘要说得很直接：即使已经有了带位姿的 mapping images，SOTA 方法最坏情况下仍要**数小时**建图，最好情况下也要**数分钟**。这篇论文问的是：能不能在快得多的前提下拿到有竞争力的精度。
- **输入 / 输出**：输入是一个带位姿的 mapping 图数据库 $M = \lbrace I\_k \in \mathbb{R}^{H\times W\times 3} \mid k = 1,\dots,K \rbrace$ 与一张 query 图 $I^Q$ ；输出是 query 相对 $M$ 的位姿 $P^Q$ （camera space → scene space 的刚体变换）。中间产物是 query 像素的场景 3D 坐标，即 2D-3D 对应，位姿由 PnP-RANSAC 求解。
- **三类现有方法各自的代价**（论文第 2 节）：
  - **structure-based**（Active Search、hLoc、MASt3R+Kapture）：要用 SfM 建 3D 点云，几百张 mapping 图就要几分钟到几小时，论文说甚至可能是几天；query 时靠关键点匹配 + 鲁棒估计，精度高、query 快。
  - **SCR / APR**：把场景编码进网络权重，建图时间就是训练时间。ACE 已压到 5 分钟、GLACE 25 分钟，但需要**密集的训练覆盖**，对未覆盖区域泛化差，且每个场景一个网络。
  - **RPR**：不需要场景专训也不需要 3D 地图，只要图像 + 位姿（可由 SLAM 实时给出），建图开销最低；但精度普遍不如前两类。若靠三角化检索图的局部点云来补精度，后处理又会把定位时间拉长。
- **本文提出的问题**：What is the minimal map representation that enables accurate and efficient visual localization? 论文的主张原话是「a collection of image features encoding local visual appearance as well as their 3D locations within the scene is a powerful and convenient map representation」。
- **三条贡献**（论文自述）：1）证明**只用几百个 mapping 特征**的场景表示就足以做快而准的视觉定位；2）提出 FastForward 这个「一次前馈相对一组 mapping 特征定位」的简洁架构；3）架构内置的场景与尺度归一化，提升跨尺度域的泛化能力。

![Figure 1：随检索返回的 mapping 图数量增加，FastForward 精度提升（1 图 73cm/6.7° → 3 图 71cm/6.4° → 9 图 18cm/2.8°）。注意采样的 mapping 特征数始终不变，因此三种情况下 query 运行时间与 GPU 显存需求大致相同（图源：arXiv 2510.00978 / ICLR 2026, A Scene is Worth a Thousand Features）](../../assets/visual-localization/2026-fastforward/teaser.png)

### 我的理解

这篇论文攻击的是一个「表示的粒度选错了」的问题。现有三类方法都在做同一件事的不同版本：从 mapping 图里抽神经网络特征，然后把这些特征**加工成某种更重的东西**——三角化成点云（SfM）、蒸馏进权重（SCR）、或者逐对喂给相对位姿网络（RPR）。论文的观察是：这些特征本身就已经是很强的场景表示了，重的加工步骤才是建图慢的根源。

于是它做了一个减法：**不加工，直接把特征当地图**，只补上每个特征「来自哪台相机、朝哪个方向」这一条信息（射线编码）。这个减法之所以成立，靠的是 transformer 特征自带全局上下文——CNN 特征只看局部感受野，随机采几百个基本没用；ViT token 在更新前已经看过整张图，所以随机采样也不至于丢掉全局信息。这是「a scene is worth a thousand features」这个标题真正的技术依据。

Figure 1 那张图值得单独看一遍：从 1 张到 9 张 mapping 图，精度从 73cm 提到 18cm，但**采样的特征数没变，所以 query 时间与显存基本不变**。这条性质是本方法在工程上最有意思的地方——精度可以靠多喂 mapping 图来买，代价只落在 encoder 那一侧（可缓存），不落在 decoder 上。

### 我的推断风险

- 推断：论文把「minimal map representation」问成一个开放问题，但实际给出的答案里「随机采样」这一项更像是工程上的稳妥选择而非最优解。论文自己承认不知道哪些区域对新 query 相关，所以只能随机采（原文：Since we do not know which regions of the mapping images are relevant for a new query, we randomly sample）。这留下了明显的改进空间。
- 推断：「建图 3 秒」的口径要看清楚——它只包含检索索引的构建，**不包含获得 mapping poses 本身的代价**。Wayspots 的位姿来自手机端实时跟踪，Cambridge 的位姿则本来就是 SfM 产物。也就是说这套方法在 Cambridge 上的「快」是建立在别人已经跑过 SfM 的前提上的。

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法**：把地图做成「一袋带 3D 锚点的图像特征」，而不是点云、不是网络权重、也不是逐对相对位姿。
- **一句话 pipeline**：mapping 图 → 冻结 ViT encoder 抽特征 → 随机采 N 个 + 加射线编码（相机位置 + 视线方向，尺度已归一化）→ 得到地图表示 $F\_M$ ；query 图 → 同一 encoder → 两个 decoder 之间做 self + cross attention → query head（DPT）输出归一化空间的场景 3D 坐标 → 乘回尺度因子 $s$ → 2D-3D 对应 → PnP-RANSAC → 位姿 $P\_Q$ 。训练时额外有一个 mapping head（单层 MLP）提供辅助监督。
- **四个可以分开理解的设计**：1）特征采样（把地图做小、把开销与图数解耦）；2）射线编码（把「特征来自哪」注入 token）；3）场景与尺度归一化（把度量尺度这件事从网络里抽出去）；4）非对称双 head（query 用 DPT 捕捉空间结构，mapping 用单层 MLP 只当监督信号）。

<!--SECTION:arch-->

### 2.1 架构解析

![Figure 2：FastForward 架构。ViT encoder（共享权重）分别处理 query 与 mapping 图；随机采 N 个 mapping 特征、各自加射线嵌入构成地图表示；两个不共享权重的 decoder 之间做 self 与 cross attention；query head 在归一化空间预测 3D 坐标，乘场景尺度 $s$ 恢复度量尺度，2D-3D 对应经 PnP-RANSAC 得到 $P\_Q$ ；训练时 mapping head 提供额外监督（图源：arXiv 2510.00978 / ICLR 2026, A Scene is Worth a Thousand Features）](../../assets/visual-localization/2026-fastforward/architecture.png)

**模块分解与数据流**：

| 模块 | 职责 | 论文中的关键信息 |
|---|---|---|
| ViT encoder（共享权重） | 把 query 与 mapping 图 tokenize 成特征 | DUSt3R 预训练初始化，**训练全程冻结**； $I \in \mathbb{R}^{H\times W\times 3} \to F \in \mathbb{R}^{T\times d}$ ，其中 $T = \frac{H}{16}\times\frac{W}{16}$ 、 $d = 1024$ |
| Feature Sampling | 从所有 mapping 特征里**随机采 N 个** | 固定 N 使推理开销与 mapping 图数量解耦；论文依据是 transformer 特征自带全局上下文，且图像内相似区域的特征冗余 |
| Ray Encoding | 告诉网络每个 mapping 特征来自哪台相机、朝哪个方向 | 相机参数化为射线：原点 $\hat{t}^k$ + 视线方向 $r\_{ij}^k$ ；Fourier 编码（NeRF 式）tokenize 后过 MLP 投到 $d$ 维，得 $R\_{ij}^k \in \mathbb{R}^{N\times d}$ |
| 地图表示融合 | 把特征与射线编码合成一个 token 集合 | **逐元素相加**： $F\_M = \lbrace R\_n + f\_n \mid n=1,\dots,N \rbrace$ ，不是 concat |
| Scale & Scene Normalization | 把场景摆到原点、把平移压到单位球 | 参考图 $I^0$ 定原点（ $\bar{P}\_k = P\_0^{-1}P\_k$ ）；尺度 $s$ 取归一化后任一空间坐标上的最大相机平移 |
| Decoder Q / Decoder M | 让 query 与地图表示互相看 | 两个 ViT decoder，**不共享权重**，DUSt3R 初始化并**微调**；在 self-attention 与 MLP 之间插 cross-attention |
| Query head | 输出 query 像素的场景 3D 坐标 | **DPT** head（密集预测），因为要捕捉场景的空间结构 |
| Mapping head | 输出被采样特征的场景 3D 坐标 | **仅单层 MLP**；这些坐标主要作为训练期的监督信号，不参与推理 |
| 位姿求解 | 2D-3D 对应 → 位姿 | 预测坐标乘 $s$ 回到度量尺度；过滤低置信度点后送 PnP-RANSAC，最多 5,000 组对应 |

**关键设计选择及理由**：

- **地图大小与 mapping 图数量解耦**。这是整套方案的效率来源。论文在 Figure 4 里把这点说得最清楚：固定 N=768（相当于单张图 100% 的特征量），无论用 1 张还是 30 张 mapping 图，**地图表示大小完全相同**。相比之下 MASt3R / Reloc3r 必须处理所有 mapping-query 组合，开销随图数线性涨。
- **cross-attention 而不是先融合再喂**。论文强调 cross-attention 让「the map representation can adapt based on the query image features」——地图表示不是一个静态编码，而是在同一次前向里根据 query 重新加权的。这是它比「先把 mapping 图压成固定 code 再定位」（如 Viewformer、NeuMap）更强的原因之一。
- **两个 head 故意不对称**。论文明确说加 mapping 监督能让 query 预测更准，但 mapping 坐标「primarily used as a supervisory signal during training」，所以没必要花一个 DPT 在上面。这是一个成本明确的设计选择：辅助监督的收益要，辅助分支的推理开销不要。
- **不预测位姿，预测坐标**。输出 2D-3D 对应而不是直接回归位姿，好处是可以套 PnP-RANSAC 做几何 outlier rejection（Reloc3r 一类直接回归位姿的方法拿不到这个）。论文附录 C.3 也提到未来可以加 pose head 来省掉 PnP，但那会丢掉这层鲁棒性。
- **直接在 mapping 场景坐标系里出结果**。附录 C.3 列出的第二个优势：FastForward 直接给出 query 在 mapping 场景坐标系下的 3D 坐标，**不需要任何额外的全局对齐步骤**——RPR 一线要靠 rotation averaging / triangulation 把多条相对结果拼起来，这里没有这一步。

<!--SECTION:principle-->

### 2.2 核心原理

- **为什么「几百个随机特征」够用**：论文给了两条理由，都指向 transformer 的性质。其一，transformer 在更新 token 前会看整张图，所以每个 token 都带**全局上下文**，这与 CNN 特征提取器根本不同——CNN 特征只看局部感受野，随机抽几百个就真的只剩几百个局部片段。其二，ViT encoder 产出的特征对定位而言**是冗余的**，图像里相似的区域不提供新信息。两条合起来：随机采样在 ViT 上是可行的，在 CNN 上不是。这也解释了为什么这个思路只能出现在 DUSt3R 之后。
- **为什么继承尺度而不是估计尺度**：双目 RPR（Map-free 等）只有两张图，度量尺度在数学上就是不可观测的，所以只能靠启发式（如单目深度网络的输出）来补。FastForward 有多张 mapping 图**且知道它们的位姿**，尺度信息本来就摆在那里，只要把它当输入而不是当输出，就不用估计。论文原话：FastForward transfers the correct scale directly from the mapping poses, even enabling it to generalize to scene scales not seen during training。
- **为什么归一化能换来跨域泛化**：把「学度量坐标」这件事从网络里抽出去之后，网络只需要在一个恒定的归一化空间里工作（平移最大分量为 1），尺度的具体数值由外面的 $s$ 承担。于是训练时可以混用度量数据（ARKitScenes、ScanNet++）与非度量数据（MegaDepth 的 up-to-scale SfM、BlenderMVS），测试时也不怕遇到训练里没见过的尺度范围。论文明确写 MASt3R 犯了同一个错——它在 Cambridge 上 10cm/10° 只有 0.5%，因为其训练集不含这种大尺度范围。
- **检索把全局问题变成局部问题**：附录 C.1 有一句容易被忽略但很重要的话——thanks to this scale normalization, and the fact that FastForward relies on a retrieval system to turn the global pose estimation problem into a local small-scale problem, FastForward can scale to larger areas。检索不只是「省建图时间」，它还负责把大场景切成一个个局部小问题，让归一化后的尺度范围保持在训练分布内。这也解释了为什么去掉检索（改 Random / Uniform）时精度会掉。
- **与前作在原理上的本质区别**：Reloc3r 证明了对称 DUSt3R 能大幅提升 RPR 精度，但它**仍然是两视图**的——每次只看 query 和一张 mapping 图，多视图信息只能在事后靠 motion averaging 融合。FastForward 把多视图信息放进**同一次前向的 attention 里**，让网络自己决定哪些 mapping 特征相关。论文的说法是 FastForward leverages a more robust multi-view scene representation。这个差别在需要跨图推理的困难场景（远距离、对向视角）上体现得最明显。

<!--SECTION:formula-->

### 2.3 关键公式解析

> 以下公式来自原文第 3 节，符号沿用原文写法。

**公式 A：场景归一化**

$$\bar{P}_k = P_0^{-1} P_k$$

- 符号： $P\_k$ 是第 $k$ 张 mapping 图的位姿， $I^0$ 是被选作参考的那张 mapping 图， $\bar{P}\_k$ 是归一化后的位姿。
- 作用：把整个场景搬到坐标系原点，参考图自身变成单位变换。这一步消除了「场景在世界坐标系里的绝对位置」这个与定位任务无关的自由度——网络不该关心这堆相机是在伦敦还是在东京。

**公式 B：尺度归一化（本文最重要的一个设计）**

$$s = \max\{\lvert x\rvert, \lvert y\rvert, \lvert z\rvert\}_k^K, \qquad \hat{t} = [x/s,\ y/s,\ z/s]^T$$

- 符号： $t = [x, y, z]^T$ 是归一化位姿 $\bar{P}\_k$ 的平移分量； $\max$ 遍历全部 $K$ 张 mapping 图**以及三个空间坐标**，取的是绝对值最大的那一个分量（不是范数）；结果 $s$ 是一个标量，即「场景尺度」； $\hat{t}$ 是归一化后的相机平移。
- 逐步理解：先把所有相机平移看成一堆三维向量，找出其中最大的单个坐标绝对值当作尺度单位，然后所有平移都除以它。归一化后所有相机平移的每个分量落在 $[-1, 1]$ 内，即「压到单位立方体/单位球范围」。网络在这个空间里预测 3D 坐标，输出后**再乘回 $s$** 恢复度量尺度。
- 为什么重要：这一步把「从位姿学度量坐标」这件事整体抽象掉了。带来三重收益——（1）训练可以混用度量与非度量数据（只要每个场景内部尺度自洽）；（2）测试时能泛化到训练里没见过的尺度范围；（3）精度上直接体现为 Cambridge 上 10cm/10° 从 1.8% 到 26.7%。论文原话：In this way, we abstract the task of learning metric coordinates from the poses and images。

**公式 C：射线方向与地图表示**

$$r_{ij}^k = (K_k R_k)^{-1} [u_{ij}, v_{ij}, 1]^T$$

- 符号： $u\_{ij}, v\_{ij}$ 是特征 token $f\_{ij}^k$ 的**中心像素**坐标（注意是 token 中心，不是任意像素）； $K\_k$ 是第 $k$ 张 mapping 图的内参； $R\_k$ 是其旋转分量； $r\_{ij}^k$ 是该 token 在归一化场景坐标系下的视线方向。
- 逐步理解：先用 $K\_k^{-1}$ 把像素齐次坐标反投影成相机坐标系下的视线，再用 $R\_k^{-1}$ 转到场景坐标系。配上相机原点 $\hat{t}^k$ ，一个 token 就被参数化成一条**从相机出发的射线**——这正是「这个特征是从哪个位置、朝哪个方向看到的」的完整描述。这条射线经 Fourier 编码（NeRF 式位置编码）tokenize，再过一个 MLP 投到 $d = 1024$ 维，得到 $R\_{ij}^k \in \mathbb{R}^{N\times d}$ 。

$$F_M = \{R_n + f_n \mid n = 1, \dots, N\}$$

- 符号： $f\_n$ 是第 $n$ 个被采样的 mapping 特征， $R\_n$ 是它的射线编码， $F\_M$ 是最终的地图表示（ $N$ 个 $d$ 维 token）。
- 注意是**逐元素相加**而非 concat，所以地图表示的维度与原特征相同，decoder 不需要改宽度——这也是能直接复用 DUSt3R 权重初始化的前提。

**公式 D（原文式 1）：双向 cross-attention**

$$\bar{F}_Q^{(T\times d)} = \mathrm{Decoder}_Q(F_Q^{(T\times d)}, F_M^{(N\times d)}), \qquad \bar{F}_M^{(N\times d)} = \mathrm{Decoder}_M(F_M^{(N\times d)}, F_Q^{(T\times d)})$$

- 符号： $F\_Q$ 是 query 特征（ $T$ 个 token）， $F\_M$ 是地图表示（ $N$ 个 token）；每个 decoder 的第一个参数是自己的 token 序列（走 self-attention），第二个参数是对方（走 cross-attention）。两个 decoder **不共享权重**。
- 作用：这是全篇的计算核心。cross-attention 让 query 能查询「地图里哪些特征跟我相关」，同时让地图表示按 query 重新组织。注意两侧 token 数不同（ $T$ vs $N$ ）且都是固定的，所以计算量与 mapping 图数量无关。

**公式 E（原文式 2）：回归损失 + 置信度损失**

$$\ell_{\mathrm{Reg}} = \lVert X_i - \bar{X}_i \rVert$$

$$\ell_{\mathrm{Conf}} = \sum_{v \in \{Q, M\}} \sum_{i \in D} C_i\, \ell_{\mathrm{Reg}}(v, i) - \alpha \log(C_i)$$

- 符号： $X\_i$ 是预测的 3D 坐标， $\bar{X}\_i$ 是 GT，回归损失是两者的欧氏距离； $C\_i$ 是像素 $i$ 的置信度（网络自己预测）； $v$ 遍历 query 与 mapping 两侧； $D$ 指 query 图的像素集合或地图表示的 token 集合； $\alpha$ 是控制正则强度的超参。这套损失沿用 DUSt3R。
- **两项的权衡机制（这是理解置信度为什么 work 的关键）**：第一项 $C\_i \ell\_{\mathrm{Reg}}$ 是置信度加权的回归误差——如果某个像素的 3D 坐标本质上无法确定（天空、半透明物体、镜面反射），网络把 $C\_i$ 压小就能大幅减轻这一项的惩罚。但如果所有像素都压到 0，第二项 $-\alpha\log(C\_i)$ 会爆掉（ $C\_i \to 0$ 时 $-\log C\_i \to +\infty$ ）。于是网络被迫做一个逐像素的取舍：**只在真的预测不准的地方降低置信度，其余地方尽量把置信度抬高、同时把回归误差压下去**。结果是网络学会输出一个与实际误差相关的不确定度，而不是被逼着在歧义区域瞎猜。推理时这个 $C\_i$ 直接派上用场——低于阈值的对应被过滤掉，不进 PnP-RANSAC。
- **两侧的监督范围不同**（容易读漏）：mapping head 的回归损失**只算被采样成地图表示的那些坐标**（因为只有这些 token 存在）；query head 的回归损失算**所有有有效 GT 深度的像素**。

<!--SECTION:training-->

### 2.4 训练与推理细节

**训练数据**（DUSt3R / MASt3R 所用数据集的一个子集）：ARKitScenes、WildRGBD、ScanNet++、MegaDepth、BlenderMVS、Map-free。**Map-free 里排除了 Wayspots 的场景**——这一点很重要，它保证了 Wayspots 上的结果是真正的 zero-shot；论文也因此在 Wayspots 上省略了与 MASt3R 的对比（Wayspots 是 Map-free 的子集，而 MASt3R 用它训过）。室内外样本数量做了平衡。

**训练配置**：

| 项 | 设置 |
|---|---|
| 可训练部分 | **只训 decoder 与两个 head，encoder 冻结** |
| 初始化 | DUSt3R 公开的 **512-DPT** 权重 |
| 优化器 / 迭代 | AdamW，**615k** 迭代，batch size 48 |
| 学习率 | cosine schedule，peak **1e-4**，warmup **30k** |
| 精度 | float16 |
| 算力 | **8× A100-40G，5 天** |
| mapping 图数 | 训练时固定 **K = 5** |
| 特征数 | **N ∈ [250, 1000]** 之间变化，以制造不同规模的地图配置 |
| mapping 图选择 | 用 DUSt3R / MASt3R 的 overlap score，**重叠区间 [0.2, 0.85]**；无 overlap 信息的数据集（如 WildRGBD）随机采 |

重叠区间设成 [0.2, 0.85] 而不是「越重叠越好」是有意的：论文说这样能保证更大的场景覆盖，并鼓励网络学会解读来自不同位置的 mapping 特征。下限 0.2 保证还有共视、上限 0.85 避免几张图基本重合导致任务退化成单目。

**推理细节**：

- 图像最长边 resize 到 **512**，中心裁剪到训练时用过的最接近的长宽比（沿用 DUSt3R 的做法）。
- PnP-RANSAC 之前过滤低置信度的 3D 点预测（ $C\_i < \tau$ ）。原文写作 "τ = 1, 5"，**推断：这是小数点排版丢失，实际阈值应为 1.5**（原文按 `pdftotext` 抽出即为该形态，无法从正文其他处交叉验证）。
- 随机下采样至最多 **5,000** 组对应送入 PnP-RANSAC。
- 检索：**室外 top-20，室内 top-10**。检索器是 **GeM-AP**；2,500 张图在单张 V100 上不到 1 分钟；Wayspots 单场景 3 秒（每 5 帧提一次全局描述子）。
- 各数据集的地图规模：Wayspots **N = 3,000**（占总特征的 20%）；Cambridge **N = 3,000**；Indoor6 **N = 1,500**；论文可视化用 N = 1,000。
- 运行时分解（附录 C.3，V100）：最贵的室外配置（top-20 + N=3,000）下，3D 坐标预测 **0.4 秒**，PnP-RANSAC 平均 **0.1 秒**，合计 0.5 秒；Wayspots 一个场景「建图 + 定位一个新 query」总共 **3.5 秒**。论文提到 mapping 特征可以缓存以避免重复计算。

<!--SECTION:contrib-->

## 3. 关键贡献

1. **提出「一袋带 3D 锚点的图像特征」这个地图表示，并证明几百个就够**。这是论文自述的第一贡献，也是标题的来源。Wayspots 上用 N = 3,000（占总特征 20%）、Indoor6 用 N = 1,500，附录 C.2 进一步显示 10cm/10° 与 25cm/5° 两个阈值下，用 150 个与 3,000 个特征的精度几乎相同——只有更严的 10cm/1° 阈值才明显受益于更多特征。这条给出了一个可调的存储/精度旋钮。
2. **把建图开销压到只剩一次检索**。Wayspots 3 秒、Indoor6 与 7-Scenes 8 秒（7-Scenes 检索本身 7 秒）、Cambridge 约 30 秒，对比 ACE 5 分钟、GLACE 25 分钟、MASt3R+Kapture 约 3–4 小时。这不是把某一步优化了几倍，而是把整个建图阶段换成了另一件事。
3. **一次前馈直接出场景坐标，不做逐对相对位姿、不做全局对齐**。相对 MASt3R / Reloc3r 必须处理所有 mapping-query 组合，FastForward 在 decoder 里只处理固定的 N 个特征；且输出已在 mapping 场景坐标系下，省掉了 RPR 一线的 motion averaging / triangulation 后处理。
4. **架构内置的场景与尺度归一化**。这是论文自述的第三贡献，也是消融里效果最猛的一项：Cambridge 上 10cm/10° 从 1.8% 到 26.7%。它的价值有两层——提精度，以及**解锁非度量训练数据**（没有它就必须从训练集里删掉 MegaDepth 与 BlenderMVS）。
5. **在稀疏建图与困难视角下把中位误差拉低一个数量级**。Wayspots 中位平移误差 0.17m，所有对手都在 0.5m 以上；旋转误差 1.75°（Table 6 报 1.8°）也是全场最低，连 Seen 组的 ACE（9.1°）/ GLACE（8.9°）都被大幅甩开。
6. **给出了一个可用的「无检索」退化模式**。附录 B.2 的 Random / Uniform 策略把建图时间降到 **0 秒**，地图表示算一次就能给所有 query 复用，精度只从 51.4% 掉到 47.8%（Uniform）。这条常被忽略，但它意味着这套方法在检索完全不可用时仍然有底线。

<!--SECTION:experiments-->

## 4. 实验与证据

**Seen / Unseen 分组口径（全文比较的基础，必须先讲清）**：这个分组沿用 Reloc3r。**所有方法都假设已有 posed mapping images**——差别在于「query 能被定位之前还需要做什么」。**Seen** = 还需要三角化场景（structure-based）或训一个场景专用网络（SCR）；**Unseen** = 只需要一份 query 的最近邻列表，即一次检索。论文特意说明：有些数据集（如 Cambridge）的 mapping 位姿本身就要跑 SfM 才能拿到，另一些（如 Wayspots）由手机端实时跟踪直接提供。所以「建图时间」这一列衡量的是**增量成本**，不是从零到位姿的全部成本。

**五个数据集各自的考点**：Wayspots（10 个户外小型兴趣点，稀疏建图 + 困难视角，两次对齐扫描）、Indoor6（6 个室内场景，重复纹理 + 显著光照变化）、RIO10（10 个长期室内场景，家具被移动/替换，**动态变化**；因测评服务两周才允许提交一次，论文报的是验证集）、Cambridge Landmarks（5 个户外大尺度地标，结构一致性高、覆盖密集）、7-Scenes（7 个静态短程室内场景，SCR 的传统主场）。

**主要对照方法**：Seen 组 = ACE、GLACE（SCR）、Active Search(SIFT)、hLoc(SP+SG)、MASt3R+Kapture（structure-based）；Unseen 组 = E5+1 配 ALIKED-LightGlue 或 RoMa（半广义相对位姿求解器 + 显式 2D-2D 匹配）、MASt3R（直接用其 3D 点头与匹配头）、Reloc3r（RPR），另有 Cambridge 上的 Relpose-GNN / Map-free / ExReNet。

<!--SECTION:performance-->

### 4.1 效果与性能解析

#### Wayspots：中位误差降一个数量级，但阈值精度只是追平

Table 1（中位误差）与 Table 2（10cm/10° 精度）合起来看，会看到一个**必须解释的反差**。

中位平移误差：ACE 1.33m（ $e\_r$ 9.08°，query 0.1s，建图 5min）、GLACE 1.43m（8.87°，0.1s，25min）、E5+1(ALKD-LG) 0.51m（7.74°，0.8s，3s）、E5+1(RoMa) 0.77m（4.12°，**18.0s**，3s）、Reloc3r 1.31m（2.04°，0.6s，3s）、**FastForward 0.17m（1.75°，0.5s，3s）**。平移与旋转双双第一，且是唯一一个中位平移误差进 0.2m 的方法。

但 10cm/10° 精度：ACE **51.9%**、GLACE **52.4%**（Seen 组）；E5+1(ALKD-LG) 46.5%、E5+1(RoMa) 49.5%、Reloc3r 37.1%、**FastForward 51.4%**。FastForward 是 Unseen 组第一，**但整体仍略低于 Seen 组的 GLACE 与 ACE**。

**这个「中位误差好一个数量级、阈值精度只是持平」的组合怎么解释**？看单场景数字就清楚了（已按 Table 1/2 表头顺序 Cubes/Bears/Winter/Insc./Rock/Tend./Map/Bench/Statue/Lawn 逐列核对）：

- **困难场景上 FastForward 消除了灾难性失败**。Winter：ACE 4.76m / GLACE 5.03m / Reloc3r 5.01m，FastForward **0.47m**。Statue：ACE 5.50 / GLACE 5.97 / Reloc3r 5.76 / E5+1(RoMa) 6.21，FastForward **0.54m**。Tendrils：ACE 1.63 / GLACE 1.69，FastForward **0.15m**。这三个场景把中位数整体拉了下来。
- **但这些场景在严格阈值下所有方法都接近全崩**。Winter 的 10cm/10°：ACE 0.7% / GLACE 0.0% / FastForward 0.4%。Statue：ACE 0.0% / GLACE 0.0% / FastForward 2.7%。也就是说「从 5 米错到 0.5 米」在 10cm 阈值下不加分。
- **而容易场景里 SCR 反而更准**。Cubes：ACE 95.1% / GLACE 89.6% / FastForward 67.8%。Insc.：ACE 49.7% / GLACE 47.9% / FastForward 31.2%。
- **推断**：FastForward 的误差分布更「窄」——很少出灾难性失败，但也很少达到 SCR 在密集覆盖下能达到的厘米级精度。SCR 的分布是双峰的：覆盖到的地方极准，覆盖不到的地方彻底崩。严格阈值只数「多准」不数「多不崩」，所以两者在 51–52% 打平；中位数同时受两端影响，所以差了一个数量级。**选哪个取决于应用是怕偶发大错还是要极致精度。**

存储对比：Unseen 方法存图像 + 全局描述子，SCR 存网络权重（ACE 4MB / GLACE 9MB）。论文诚实地承认小区域下 SCR 的存储通常最省。

RoMa 的 18 秒延迟不适合实时定位，论文因此后续分析主要用 E5+1(ALKD-LG) 作对照。附录 C.6 还做了 E5+1 的延迟-精度权衡：把 ALIKED 关键点从 1,024 降到 64、RANSAC 迭代从 1,000 降到 100，Wayspots 上 10cm/10° 从 46.5% 崩到 15.6%、中位误差从 0.51m 涨到 5.72m，而延迟只从 0.77s 降到 0.54s——**仍然比 FastForward 的 0.49s 慢**。这条对照很硬：在 Wayspots 上 E5+1 没有任何配置能同时比 FastForward 更快且更准。

#### Indoor6 与 RIO10：一个最有说服力，一个暴露弱项

**Indoor6 是全文最强的一组证据**。FastForward 0.04m / 0.6° / **91.5%（10cm/10°）/ 98.0%（20cm/20°）**，建图 8 秒。对照：MASt3R+Kapture（Seen）0.03/0.5/89.0/93.6，建图 **~3.5 小时**；ACE 0.11/1.8/57.5/68.8（5min）；GLACE 0.04/0.6/86.3/92.0（25min）；E5+1(ALKD-LG) 0.04/0.6/80.9/89.8（8s）；MASt3R 0.13/0.7/45.9/76.0（8s）；Reloc3r 0.09/0.8/57.4/72.8（8s）。

两个阈值下 FastForward 都是**全场第一**，包括超过那个要跑 3.5 小时 SfM 的 MASt3R+Kapture。论文给出的相对提升：10cm/10° 下相对 MASt3R / Reloc3r / E5+1(ALKD-LG) 分别提升 **99% / 59% / 13%**。Indoor6 的考点是重复纹理与光照变化，这正好打在「显式匹配容易匹错、SCR 对光照变化敏感」的痛处，而 FastForward 靠 ViT 特征 + 跨图 attention 扛住了。

**RIO10 则是明确的弱项**。FastForward 0.18m/5.5°/40.6%/59.7%，而 **MASt3R（Unseen）0.17m/5.5°/45.1%/58.2%**——10cm/10° 上 MASt3R 反超（45.1 vs 40.6），只有 20cm/20° 上 FastForward 略胜（59.7 vs 58.2）。论文自己的解释是：access to full images, as in MASt3R's approach, may be beneficial when scene conditions change, as a sparse map representation might not capture enough fine details for optimal predictions。附录 C.5 更直接地承认 MASt3R 的直接回归模式 fails on more challenging scenes, particularly those with dynamic elements, such as in the RIO10 dataset——不过那句是在说 MASt3R 的一个变体；对 FastForward 而言，**动态变化室内场景是稀疏地图表示的结构性短板**，这一点要记住。

RIO10 上另有一个值得注意的现象：MASt3R+Kapture（24.8/32.6，建图 ~4h）与 E5+1(ALKD-LG)（25.5/35.8）的**中位误差算不出来**——超过一半的 query 因为对应点不足，PnP-RANSAC 根本无法求解。ACE 崩到 3.58m/58.7°，GLACE 1.14m/33.4°。也就是说 RIO10 上 FastForward 虽然不是第一，但它稳定地把所有 SCR 与所有依赖显式结构的方法都甩开了。

#### Cambridge：只拿到 Unseen 组第二，论文诚实解释了原因

![Table 4：Cambridge Landmarks 中位位姿误差。mapping 时间列的色块直接体现建图成本差异——红色约 35 分钟（structure-based 三角化）、橙色 5 / 25 分钟（ACE / GLACE 的场景专训）、绿色约 30 秒（Unseen 组的检索索引）（图源：arXiv 2510.00978 / ICLR 2026, A Scene is Worth a Thousand Features）](../../assets/visual-localization/2026-fastforward/cambridge-table.png)

Seen 组平均：AS(SIFT) 0.14m/0.3°（query 0.4s）、hLoc(SP+SG) 0.11/0.2（~1.2s，建图 ~35min）、MASt3R+Kapture 0.09/0.2（9.0s）、ACE 0.26/0.4（0.1s，5min）、GLACE 0.14/0.3（0.1s，25min）。Unseen 组：**E5+1(ALKD-LG) 0.18/0.3（1.1s）**、MASt3R 3.90/0.7（9.0s）、Reloc3r 0.52/0.5（0.6s）、**FastForward 0.27/0.4（0.5s）**，检索索引约 30 秒。老 RPR 方法则完全不在一个量级：Relpose-GNN 1.37/2.3、Map-free 3.69/4.1、ExReNet 3.74/3.3。

**这里 FastForward 只是 Unseen 组第二**，E5+1(ALKD-LG) 的 0.18/0.3 更好；按 10cm/10° 精度看差距更大（附录 Table 10：E5+1 37.6% vs FastForward 26.8%）。论文的解释是可信的：E5+1(ALKD-LG) 作为基于 2D-2D 匹配的方法，**高度依赖结构一致性与密集地图覆盖**，而 Cambridge 恰好提供了这两个有利条件——Unlike Wayspots or RIO10, the Cambridge dataset offers these favorable conditions, allowing explicit matching methods to excel。反过来在 Wayspots / RIO10 那种稀疏建图环境里，同样的方法会崩（Wayspots 46.5%、RIO10 中位误差算不出来）。

Cambridge 上两条额外信息值得记：

- **FastForward 相对最近的竞争者 Reloc3r 把平移误差降了 48%**（0.52 → 0.27m）。同为 DUSt3R 血统、同为 Unseen，这是一个干净的对照。
- **MASt3R 在 Cambridge 崩到 3.90m**，原因是其训练集不含这种大尺度范围。这反过来给尺度归一化提供了强证据（见下）。

#### 7-Scenes：SCR 的主场，FastForward 拿 Unseen 第一

MASt3R+Kapture 0.03m/1.06°、73.7%（5cm/5°）/93.5%（10cm/10°），建图 **~3 小时**；ACE 0.01/0.33、**97.1/99.5**（5min，4MB 权重）；GLACE 0.01/0.36、95.6/97.8（25min，9MB）；E5+1(ALKD-LG) 0.05/1.30、**80.7**/89.3；MASt3R 0.07/1.01、26.6/71.9；Reloc3r 0.04/1.02、64.3/85.9；**FastForward 0.04/1.05、73.6/90.2**。

FastForward 在 Unseen 组拿下 10cm/10° 第一（90.2%），5cm/5° 输给 E5+1(ALKD-LG)（73.6 vs 80.7）。但**这个数据集上真正的结论是 SCR 压倒性领先**：ACE 的 99.5% 与 0.01m 中位误差，是任何 Unseen 方法都碰不到的水，而它只要 5 分钟建图和 4MB 存储。7-Scenes 是静态、短程、覆盖密集的室内场景——SCR 的所有前提都满足。**这条要明确写出来：FastForward 不是全场景替代品。**

检索设置：mapping 扫描平均 3,700 张图，每 15 帧取一张后剩 250 张，检索索引 7 秒。这个降采样同时去掉了连续冗余帧。

#### 消融一：地图表示策略（Table 7），一组很漂亮的对照

设置：Wayspots，20 张 mapping 图，每张采 20% 特征。

| 策略 | $e\_t$ (m) | $e\_r$ (°) | 10cm/10° | 建图时间 |
|---|---|---|---|---|
| Retrieval（基线） | **0.17** | **1.8** | **51.4%** | 3s |
| Uniform | 0.19 | 2.3 | 47.8% | **0s** |
| Random | 0.31 | 2.7 | 43.9% | **0s** |
| ACE（参考） | 1.33 | 9.1 | 51.9% | 5min |
| GLACE（参考） | 1.43 | 8.9 | 52.4% | 25min |
| E5+1(ALKD-LG)（参考） | 0.51 | 7.7 | 46.5% | 3s |
| Reloc3r（参考） | 1.31 | 2.0 | 37.1% | 3s |

三条结论：

1. **Random 与 Uniform 完全不需要建图（0 秒）**，且地图表示只算一次就能给所有 query 复用，同时降低存储与定位时间——Uniform 下整个场景只需存 20 张图。代价是精度略降。
2. **Random 模拟的是「检索彻底失败、返回与 query 完全无关的图」这个最坏情况**。即使如此，FastForward 仍有 0.31m 的中位平移误差，**优于所有对手在正常配置下的中位误差**（ACE 1.33 / GLACE 1.43 / E5+1 0.51 / Reloc3r 1.31）。
3. **鲁棒性差异极大**：FastForward 去掉检索改 Uniform 只从 51.4% 降到 47.8%（-3.6 个点），而论文自陈 Reloc3r 在同样条件下从 37.1% **崩到 19.7%**（几乎减半）。推断：这是「多视图放进同一次 attention」与「逐对相对位姿再融合」的结构性差别——前者可以在一堆参考图里自己找相关的，后者每一对都要给出答案，无关的参考图会直接污染融合结果。

#### 消融二：尺度归一化（Table 8），本文的核心消融

10cm/10° 与 20cm/20° 精度（%）：

| | Cambridge | Wayspots | Indoor6 | RIO10 | 7-Scenes |
|---|---|---|---|---|---|
| w/o Scale Norm. | **1.8 / 6.2** | 47.0 / 66.1 | 83.4 / 97.2 | 35.9 / 55.2 | 89.1 / 93.7 |
| FastForward | **26.7 / 53.6** | 51.4 / 68.7 | 91.5 / 98.0 | 40.6 / 59.7 | 90.2 / 95.8 |

**Cambridge 上 1.8% → 26.7%，近 15 倍**；20cm/20° 上 6.2% → 53.6%，超过 8 倍。其余四个数据集只是小幅提升（1–8 个点）。

**为什么差别集中在 Cambridge**：Cambridge 是大尺度户外，mapping 图彼此可能相隔很远，不归一化时喂进网络的平移向量**超出训练时见过的尺度范围**（训练里的户外数据只有 Map-free 的小到中尺度、以及 MegaDepth / BlenderMVS 的任意尺度）。Wayspots 与三个室内数据集的尺度范围本来就落在训练分布内，所以归一化的收益有限。论文的表述很克制：the results on the Wayspots and indoor datasets are comparable, with the scale-normalized version performing slightly better。

**一条很强的交叉证据**：论文指出 **MASt3R 有一模一样的病**——尽管它也用 MegaDepth 与 BlenderMVS 训练，在 Cambridge 上 10cm/10° 只有 **0.5%**（中位误差 3.90m）。同一个失效模式在两个独立方法上复现，说明这不是某次训练的偶然，而是「直接回归度量坐标」这条路的结构性缺陷。

**还有一层常被漏掉的价值**：做这个消融时，论文**必须从训练集里删掉 MegaDepth（up-to-scale SfM）与 BlenderMVS（非全场景度量）**，因为无归一化版本直接优化度量 3D 预测，不能吃非度量 GT。反过来说，尺度归一化不只提精度，**它解锁了非度量训练数据**。论文原话：Normalizing the translation vector within FastForward allows for more diverse and accessible training data。这条对想复现或扩展的人比精度数字更重要。

#### 消融三：mapping 图数量与特征数量（Figure 4 / 5，仅定性）

这两张图本仓库未裁图，且 PDF 文本抽取拿不到坐标轴数值，**只做定性描述，不编造数值**：

- **Figure 4（精度 vs mapping 图数量）**：固定 N = 768（相当于单张图 100% 的特征量），在 Map-free 验证集上从 1 张加到 30 张 mapping 图。关键在于论文那句 the map representation size remains constant regardless of whether we use 1 or 30 mapping views——**地图表示大小与 mapping 图数量完全解耦**。10cm/1°、10cm/10°、25cm/5° 三个阈值下精度都随图数上升。论文说户外实验用 20 张是精度与算力的一个较好平衡点。
- **Figure 5（精度 vs 特征数量）**固定 20 张 mapping 图。论文的结论有点反直觉：**FastForward 受 mapping 图数量的影响比受地图表示大小的影响更大**。10cm/10° 与 25cm/5° 两个阈值下，用 150 个与 3,000 个特征的精度几乎不变；只有更严的 10cm/1° 才明显受益于更多特征。工程含义：**想省存储与算力可以先砍特征数，但别砍 mapping 图数**。

#### 运行时与成本模型：一个很实用的论断

论文在 4.5 节给了一个应该被记住的成本分析：structure-based 一旦建好地图，query 就很快，因此**高昂的建图成本可以被足够多次的查询摊销**。对比相对高效的 ACE 基线，**盈亏平衡点大约在 600 次重定位**。

这条把 FastForward 的定位说清楚了：它不是「更好的定位方法」，而是**换了一种成本结构**。适用区间是「按需、用量不可预测的自定义地图或位置」——用户随手扫一圈就要能定位，或者一个点位可能永远只被访问几次。而高频热门位置长期看仍该建结构化地图。论文明确写出服务商的实操策略：Service providers can leverage this flexibility to offer immediate coverage, opting to build structured maps only for spots that demonstrate high popularity。

此外 FastForward 支持在运行时通过**调节检索图数量**做精度/延迟权衡（附录 C.2），这是 SCR 做不到的——SCR 的成本在训练时就固化了。

#### 可比性说明

- **对照公平的地方**：Unseen 组的所有方法在同一数据集上用**同一套检索结果**（Wayspots/Cambridge top-20、Indoor6/7-Scenes top-10），这是干净的。E5+1(ALKD-LG) 的配置（1,024 关键点、1,000 次 RANSAC 迭代）也在附录里做了完整的敏感性分析。
- **需要打折的地方**：（1）Wayspots 上论文**省略了与 MASt3R 的对比**，理由是 Wayspots 属于 Map-free 训练集而 MASt3R 用它训过——这个理由成立，但也意味着 Wayspots 上少了一个强对手；（2）RIO10 报的是**验证集**（测评服务两周才允许提交一次），与其他数据集的测试集口径不同；（3）RIO10 与 Indoor6 上 MASt3R+Kapture 与 E5+1 的中位误差因求解失败而缺失，表里写 N/A，**不能当成「误差很大」来读，也不能当成「精度可比」来读**；（4）7-Scenes / Indoor6 这些室内场景在**所有 Unseen 方法的训练集里都出现过同类数据**，论文自己也点明这一点（in scenarios, i.e., indoor scenes, that were represented in the training set of all Unseen methods），所以这几个数据集上的比较更接近「同等训练覆盖下的架构比较」，而不是泛化能力比较。真正的 zero-shot 证据在 Wayspots（明确排除）与 Cambridge（尺度范围未见）。

<!--SECTION:limits-->

## 5. 局限与风险

### 论文自陈的局限

- **检索索引的开销不是零，且随图数增长**。论文说 2,500 张图在单张 V100 上不到 1 分钟，但明确承认 the time to extract global descriptors with a growing number of images is not negligible。去掉检索改 Uniform，10cm/10° 从 51.4% 掉到 47.8%。论文把「探索别的 mapping 图选择策略」列为未来工作。
- **动态变化场景是短板**。RIO10 上 MASt3R 的 10cm/10° 45.1% 反超 FastForward 40.6%，论文的解释是 access to full images ... may be beneficial when scene conditions change, as a sparse map representation might not capture enough fine details。附录 C.5 也提到直接回归一类方法 fails on more challenging scenes, particularly those with dynamic elements, such as in the RIO10 dataset。

### 推断的局限与风险

- **推断：严格阈值下不如 SCR，不是全场景替代品**。7-Scenes 10cm/10° 90.2% vs ACE 99.5%；Wayspots 51.4% vs GLACE 52.4%。在静态、短程、覆盖密集的场景里，花 5 分钟训一个 ACE 是更好的选择——精度更高、query 更快（0.1s vs 0.5s）、存储更省（4MB）。FastForward 的价值区间是「建图机会只有一次、覆盖稀疏、视角困难」。
- **推断：结构一致 + 覆盖密集的场景里没有优势**。Cambridge 上输给显式匹配的 E5+1(ALKD-LG)（0.27 vs 0.18m，26.8% vs 37.6%）。论文自己也承认这类条件是显式匹配的主场。
- **推断：必须有 posed mapping images，而位姿从哪来是外生的、且未被系统消融**。Wayspots 的 mapping 位姿来自手机端实时跟踪、**没做 BA**（评测位姿则是 COLMAP BA 过的），论文把这说成「证明了对建图误差有一定鲁棒性」——这个论证成立，但反过来看，**位姿质量对精度的影响没有被系统研究过**。一个用漂移严重的 SLAM 位姿建图的场景会退化到什么程度，论文没有答案。这对实际部署是个真实风险。
- **推断：随机采样在 mapping 图很多时可能出问题**。固定 N 的好处是开销解耦，代价是 mapping 图越多、每张图的覆盖率越低。Figure 4 显示 1→30 张图精度仍在涨，但**论文没测极端情形**（如数百张 mapping 图、每张只采到几个特征）。这个上限在哪里是未知的。
- **推断：encoder 冻结在 DUSt3R 上，表征上限受 DUSt3R 限制**。整个方法只训 decoder 与两个 head，特征质量完全由 DUSt3R 的 512-DPT 权重决定。这既是优点（训练便宜、继承泛化能力），也是天花板——换成更强的 backbone（MASt3R、VGGT、DA3）本该有增益，但论文没做这个消融。
- **推断：置信度阈值 $\tau$ 的原文排版存疑**。原文写作 "τ = 1, 5"，本篇按小数点丢失推断为 1.5，但无法交叉验证。这是复现时会直接影响结果的超参，值得注意。
- **推断：8×A100-40G × 5 天 + 未开源 = 实际不可复现**。这是本篇最硬的一条风险，见第 7 节。
- **推断：地图表示对 mapping 位姿坐标系的选择敏感性未知**。场景归一化要选一张参考图 $I^0$ 定原点，尺度 $s$ 也依赖参考图的选择（因为它决定归一化后的平移分布）。论文没说 $I^0$ 怎么选、也没做这项消融。检索返回的 top-K 顺序变化时结果是否稳定，是个开放问题。

<!--SECTION:lineage-->

## 方法谱系

- **架构基础**：[DUSt3R](../3d-reconstruction/2023-dust3r.md) — 三重继承：（1）ViT encoder-decoder 的整体结构与 cross-attention 布局；（2）**512-DPT 公开权重**作为初始化，encoder 全程冻结；（3）置信度加权回归损失（原文式 2）直接沿用。训练数据也是 DUSt3R / MASt3R 数据集的子集，mapping 图选择用的是 DUSt3R / MASt3R 的 overlap score。关键差别：DUSt3R 吃两张图，FastForward 吃「一张 query + 多张 mapping 图的特征随机采样」。
- **最直接的对手与前驱**：[Reloc3r](2025-reloc3r.md) — 同为 DUSt3R 血统、同为 Unseen 组、同样只需检索。Reloc3r 证明了对称 DUSt3R 能大幅提升 RPR 精度，FastForward 在此之上把「两视图 + 事后融合」换成「多视图 + 一次前馈」。Cambridge 上平移误差降 48%（0.52 → 0.27m），Wayspots 上 10cm/10° 51.4% vs 37.1%，且去掉检索后的鲁棒性差距极大（-3.6 点 vs 几乎减半）。
- **同代对照（Reloc3r 的另一条后继路线）**：[Reloc-VGGT](2026-reloc-vggt.md) — 两者都在解「Reloc3r 只看两视图」这个问题，但方向相反：Reloc-VGGT 把多视图融合放进 VGGT 式的全局 attention（保留完整图像 token），FastForward 把地图压成几百个特征的集合（丢掉大部分 token 换固定开销）。这组对照值得单独看——**它是「保留信息量」与「压缩到固定预算」两条工程哲学的直接对撞**。
- **同代对照（多视图 + 位姿注入）**：[MultiLoc](2026-multiloc.md) — 同批建档，思路同属「多视图 + 位姿信息注入网络」这一族，可作横向参考。
- **被对比的 SCR 一线**：ACE（5 分钟训练、4MB 权重）与 GLACE（25 分钟、9MB）是本文在 Seen 组的主要参照；[MARePo](2024-marepo.md) 属于同一谱系里「让场景专训的部分变小」的另一条思路（map-relative pose regression），与 FastForward「让场景专训彻底消失」构成有意思的对照。
- **被对比的 structure-based 一线**：Active Search(SIFT)、hLoc(SP+SG)、MASt3R+Kapture（本仓库有 [MASt3R](../3d-reconstruction/2024-mast3r.md) 条目）。MASt3R 在 Cambridge 上崩到 3.90m 这件事，反过来成了 FastForward 尺度归一化的交叉证据。
- **被对比的显式匹配一线**：E5+1 求解器配 [LightGlue](../image-matching/2023-lightglue.md)（论文用 ALIKED-LightGlue）或 [RoMa](../image-matching/2024-roma.md)。这是 Cambridge 上唯一打赢 FastForward 的 Unseen 方法，也是 Wayspots 上被甩最远的一类。
- **技术零件的来源**：Fourier / NeRF 式位置编码（[NeRF](../3d-reconstruction/2020-nerf.md)）用于 tokenize 射线；DPT head 用于密集坐标预测；PnP-RANSAC 用于位姿求解；GeM-AP 用于检索。尺度归一化的做法论文标注沿用 Guizilini et al. 2025。

<!--SECTION:compare-->

## 6. 与相似方法对比

| 方法 | 建图时间 | 建图产物 | 需场景专训 | query 延迟 | 度量尺度来源 | 稀疏覆盖 / 困难视角 | 密集覆盖 / 结构一致 | 开源 |
|---|---|---|---|---|---|---|---|---|
| **FastForward** | **3–30s**（仅检索）；Uniform 模式 **0s** | 图像 + 全局描述子（或仅 20 张图） | 否 | 0.5s（室外 top-20） | **从 mapping poses 继承 + 归一化** | **最强**：Wayspots 0.17m、Indoor6 91.5% | 中等：Cambridge 0.27m / 26.8% | **否** |
| [Reloc3r](2025-reloc3r.md) | 3–10s（仅检索） | 图像 + 全局描述子 | 否 | 0.3–0.6s | 两视图相对位姿 + motion averaging 事后解算 | 弱：Wayspots 1.31m / 37.1% | 中等：Cambridge 0.52m | 是（CC BY-NC-SA 4.0） |
| ACE（SCR） | **5min**（场景专训） | **网络权重 4MB** | **是** | **0.1s** | 训练时从位姿隐式学到 | 双峰：中位 1.33m 但 51.9% | 强（7-Scenes 99.5%）、Cambridge 0.26m | 是（Niantic 已开源 ace / acezero） |
| GLACE（SCR） | **25min** | 网络权重 9MB | **是** | **0.1s** | 同上 | 双峰：中位 1.43m 但 52.4% | 强（Cambridge 0.14m） | 是 |
| MASt3R+Kapture（structure-based） | **~3–4h**（SfM 三角化） | **图像 + 3D 点云 + 描述子** | 否（但要建 SfM 模型） | 4.5–9.0s | SfM 点云自带 | **最弱**：RIO10 半数以上 query 求解失败 | **最强**：Cambridge 0.09m、7-Scenes 93.5% | 是（MASt3R + Kapture 均开源） |
| hLoc(SP+SG)（structure-based） | ~35min（SfM） | 图像 + 点云 + 描述子 | 否 | ~1.2s | SfM 点云自带 | 未在稀疏基准上评测 | 很强：Cambridge 0.11m | 是 |
| E5+1(ALKD-LG)（显式匹配 + 半广义求解器） | 3–30s（仅检索） | 图像 + 全局描述子 | 否 | 0.4–1.1s | **多张 mapping 图的 2D-2D 约束解出**（E5+1：5 点定本质矩阵 + 1 点定尺度） | 弱：Wayspots 46.5%、RIO10 中位误差算不出 | **最强的 Unseen**：Cambridge 0.18m / 37.6% | 是（ALIKED / LightGlue / PoseLib 均开源） |

**没有一个方法全场景最优**，各自的适用区间可以说得很具体：

- **FastForward**：建图机会只有一次、覆盖稀疏、有困难视角（远距离、对向）、光照会变、或者查询量不可预测的场景。它的独门优势是**误差分布窄**——很少出灾难性失败。按论文的成本模型，**单个点位的重定位次数少于约 600 次时它比 ACE 更划算**。
- **SCR（ACE / GLACE）**：场景固定、静态、覆盖密集、会被反复查询（>600 次）、且对存储和延迟极敏感（4MB / 0.1s）。7-Scenes 上的 99.5% 是任何 Unseen 方法都碰不到的。
- **structure-based（hLoc / MASt3R+Kapture）**：追求极致精度、有时间跑 SfM、场景结构稳定不变。但在动态场景（RIO10）里会因对应点不足而大面积求解失败。
- **显式匹配 + E5+1**：结构一致性高、地图覆盖密集的场景（如城市地标）。这类条件下它是最好的 Unseen 方法，但稀疏或困难场景里会崩，且降低关键点数省延迟的空间很小（附录 C.6：降到 64 点后 Wayspots 精度崩到 15.6%，延迟仍不及 FastForward）。
- **Reloc3r**：需要一个开源、可跑、可改的 Unseen baseline 时的首选——它是这张表里唯一既公开代码又公开训练的直接同类。精度上已被 FastForward 全面超过，但**可用性是它现在最大的优势**。

三条最值得记住的差异：

1. **成本结构不同，不只是精度不同**。SCR 与 structure-based 把成本压在建图阶段（一次性、可摊销），FastForward 把成本压在 query 阶段（每次 0.5s，不可摊销）。600 次重定位这个盈亏平衡点比任何精度数字都更能决定选型。
2. **度量尺度从哪来，决定了跨域泛化能力**。FastForward 把尺度当输入（从 mapping poses 继承 + 归一化到单位球），MASt3R 把尺度当输出（直接回归度量坐标）——后者在 Cambridge 上崩到 0.5%，前者 26.7%。同一个失效模式也出现在 FastForward 的无归一化消融版本上（1.8%）。这是全篇最干净的因果链条。
3. **多视图信息在哪一步融合，决定了检索失败时的表现**。FastForward 在 attention 里融合（无关的参考图可以被忽略），Reloc3r 在事后融合（每对都必须给出答案，无关参考图会污染结果）。检索退化实验里差距是 -3.6 点 vs 几乎减半。

<!--SECTION:repro-->

## 7. 复现判断

- **Git 地址：无（但仓库位置已被预留）**。项目页 <https://nianticspatial.github.io/fastforward/> 确实存在（HTTP 200），页面 HTML 里出现了 `github.com/nianticspatial/fastforward` 这个地址——**但它位于一段 HTML 注释块内**，即作者写好了 Code 按钮却先注释掉，而该仓库本身 API 返回 **404**（不存在或未公开）。
- **是否开源：否**（`oss_last_checked: 2026-08-03`）。核实过程：arXiv abs 页（2510.00978）无 code 或项目页链接；PDF 页眉确认 Published as a conference paper at ICLR 2026；**穷举 nianticlabs（33 个公开 repo）与 nianticspatial（13 个公开 repo）全部仓库，均无 FastForward 条目**；GitHub search API 亦无结果；项目页的仓库链接尚在注释中且目标 404。
- **值得追踪，且补开源的可能性比一般未开源论文高**。三条依据：（1）项目页已经把仓库地址写好只是注释着，说明发布路径已规划；（2）作者所属 Niantic 有开源 **ace / acezero / marepo / mickey** 的明确先例——其中 ace 和 marepo 正是本文的直接对照方法；（3）ICLR 2026 已录用，会议前后放代码是常规节奏。**每次回访本篇都应重核：两个 org 的仓库列表 + `nianticspatial/fastforward` 是否已转公开 + 项目页注释是否解开。**
- **是否开源训练：否**（`training_open_source: "false"`）。
- **权重可用性：无**。没有 HuggingFace 或任何其他渠道的 checkpoint。
- **许可证：未核到**（无仓库即无许可证声明）。**推断**：若将来开源，因 encoder 与 decoder 均从 DUSt3R 权重初始化，很可能继承 DUSt3R 的 CC BY-NC-SA 4.0 非商用限制——Reloc3r 就是这个情况。想商用要提前把这条算进去。
- **数据可获得性：好**。六个训练数据集（ARKitScenes、WildRGBD、ScanNet++、MegaDepth、BlenderMVS、Map-free）全部公开，且都是 DUSt3R / MASt3R 已有的标准数据集，预处理流程可直接沿用 DUSt3R 仓库。**注意要按论文口径从 Map-free 里排除 Wayspots 场景**，否则 Wayspots 上的评测会失效。五个评测数据集也全部公开（RIO10 的测试集需走测评服务，两周一次提交）。
- **预计环境成本**：论文报的是 **8× A100-40G × 5 天**（615k 迭代、batch 48、float16）。推理侧很轻——单张 V100 上 0.4s 出 3D 坐标 + 0.1s PnP。
- **复现难度评估：从零复现 = 高；从论文数字对齐 = 很高**。难点排序：（1）**代码完全不存在**，架构虽然简单（DUSt3R + 射线编码 + 双 head），但训练配方的细节（数据混合比例、overlap 采样实现、置信度阈值）都要自己试；（2）8×A100×5 天的算力门槛，学术组做一次约等于一个季度的预算；（3）评测协议要自己重建——五个数据集的检索设置、帧采样率（7-Scenes 每 15 帧、Wayspots 每 5 帧提描述子）、N 的取值都散落在正文与附录里；（4）置信度阈值 $\tau$ 的排版问题（1 vs 1.5）会直接影响 PnP 输入。
- **可以低成本验证的部分**：好消息是这个方法的**核心贡献可以在不复现全模型的前提下验证**。尺度归一化那条（式 B）可以直接加到任何已有的 DUSt3R 系定位管线上做 A/B；「随机采样 ViT 特征就够用」这条可以用现成的 DUSt3R / MASt3R encoder 做特征采样实验来验证，不需要训练。这两条是本篇最可迁移的知识。
- **还需要补什么**：（a）官方代码与权重（当前唯一的硬阻塞）；（b） $\tau$ 的确切值；（c）参考图 $I^0$ 的选择规则；（d）参数量与显存占用（论文全文未报）；（e）Figure 4/5 的坐标轴数值（本篇只能定性描述）。
- **是否值得复现：不值得从零复现，但值得等开源后跑**。理由：从零复现的算力与调参成本接近另做一篇，而方法本身的核心洞见（尺度归一化 + 随机特征采样）可以用低成本实验单独验证。一旦官方开源，它会立刻成为 Unseen 组最值得跑的 baseline——因为它是目前这一组里精度最高的，且推理很轻。

<!--SECTION:next-->

## 8. 后续动作

- [x] 创建 FastForward 单篇论文分析
- [ ] 更新 `indices/papers.md`
- [ ] 更新 `indices/directions.md`
- [ ] 更新 `indices/methods.md`
- [ ] 在 `comparisons/visual-localization/` 下把 FastForward 与 Reloc3r / Reloc-VGGT / MultiLoc 放进同一张对比表（四者同属「Unseen 组 + DUSt3R 血统」，且对「多视图信息在哪一步融合」给了四个不同答案）
- [ ] **持续追踪开源状态**：每次回访重新核 `github.com/orgs/nianticlabs/repositories` 与 `github.com/orgs/nianticspatial/repositories`，以及项目页 `nianticspatial.github.io/fastforward/`（论文首页署名处给出了这个地址）
- [ ] 若开源，回填：许可证、权重渠道、参数量、 $\tau$ 的确切值、Figure 4/5 的数值
- [ ] 低成本验证实验（不依赖官方开源）：在已有 DUSt3R / MASt3R 定位管线上单独 A/B 尺度归一化，看能否复现「大尺度户外场景大幅提升」这条

## Sources

- Paper: <https://arxiv.org/abs/2510.00978>
- PDF: <https://arxiv.org/pdf/2510.00978>
- Project page（论文首页署名处给出，2026-08-03 未核到对应代码仓库）: <https://nianticspatial.github.io/fastforward/>
- 开源状态核查：<https://github.com/orgs/nianticlabs/repositories>、<https://github.com/orgs/nianticspatial/repositories>
