---
type: paper-analysis
title: "MetricAnything: Scaling Metric Depth Pretraining with Noisy Heterogeneous Sources"
short_name: "MetricAnything"
year: 2026
venue: "ECCV 2026"
arxiv: "2601.22054v2"
paper_url: "https://arxiv.org/abs/2601.22054"
pdf_url: "https://arxiv.org/pdf/2601.22054"
project_page: "https://metric-anything.github.io/metric-anything-io/"
code: "https://github.com/metric-anything/metric-anything"
github: "https://github.com/metric-anything/metric-anything"
open_source: true
license: "仓库 LICENSE 为 Apache-2.0（代码版权头写 Li Auto Inc.）；两个 student 权重 HF model card 亦标 apache-2.0，无独立 LICENSE_MODEL。但 Student-DepthMap 骨干是 DINOv3（Meta 门控许可，非 Apache），Student-PointMap 从 MoGe-2（MIT）微调 —— 上游许可比仓库声明更严，按最严一侧处理"
training_open_source: "false"  # 论文确实训练了网络（144×H200 预训练 100k 步 + 蒸馏 200k 步），仓库仅 infer.py/eval.py/app.py，无任何 train 脚本，README 的 Release plan 也未把训练码列入承诺范围
oss_last_checked: 2026-08-04  # 2026-08-04 核实：GitHub search "MetricAnything" total_count=0，"metric-anything" 命中官方 metric-anything/metric-anything（342 star，24 fork，pushed 2026-07-06）；顶层仅 LICENSE/README/assets/models；两个 student 权重已上 HF，teacher 预训练权重 README 标 TBD 未发布
weights_availability: "Student-DepthMap（877M）与 Student-PointMap（326M）已上 HuggingFace（yjh001/metricanything_student_depthmap、yjh001/metricanything_student_pointmap）；prompt-based teacher 预训练权重 README 勾选框仍未打勾，标 TBD"
data_availability: "约 20M image-depth pair 全部来自公开数据集聚合（约 40 个来源），但论文未给逐数据集配比与清单，也未发布聚合/投影脚本"
direction: [3d-reconstruction, monocular-depth, dense-vision, robotics-autonomous-driving]
method_family: [metric-depth, prompt-based-pretraining, sparse-depth-prompt, pseudo-label-distillation, monocular-geometry]
tasks: [monocular-metric-depth-estimation, depth-completion, depth-super-resolution, radar-camera-fusion, camera-intrinsics-recovery, multi-view-metric-reconstruction, vla-planning, spatial-vqa]
datasets: [NYUv2, ETH3D, KITTI, nuScenes, ScanNet, Booster, Middlebury, Sun-RGBD, Sintel, iBims-1, DIODE, Spring, Hypersim, LIBERO, VSI-Bench]
metrics: [AbsRel, delta1, RMSE, MAE, Log10, Boundary-F1, FOV-error, latency, FLOPs]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Li Auto Inc]
key_idea: "用「随机掩掉深度图得到稀疏度量 prompt」当统一接口，把 SfM/LiDAR/渲染等异质噪声 3D 源全部拉进同一个预训练任务：prompt 提供带真实单位的锚点，网络负责把它传播成稠密度量深度并顺手纠正 prompt 自身的噪声，从而首次在度量深度赛道上跑出清晰的数据 scaling 曲线；再把 teacher 的稠密伪标签蒸馏成无 prompt 学生模型"
supersedes: []
builds_on: [2024-moge, 2025-mapanything, 2025-depth-anything-3]
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#scale-ambiguity, basics-3d-geometry#point-map, basics-deep-learning#vit, basics-deep-learning#attention, basics-deep-learning#training-paradigms]
updated: 2026-08-04
---

# MetricAnything: Scaling Metric Depth Pretraining with Noisy Heterogeneous Sources

<!--SECTION:prereq-->

## 前置知识

- [相机模型](../../learning/basics-3d-geometry.md#camera-model) — 本文把「度量歧义」的根源直接归到内参差异（跨 10000+ 相机型号），且 Student-DepthMap 推理时要显式喂焦距 `f_px`；不清楚 $K$ 与深度、点图的关系就读不懂它为什么要「解耦相机偏置」。
- [尺度不确定性](../../learning/basics-3d-geometry.md#scale-ambiguity) — 本文存在的全部理由。相对深度可以无视尺度而 scaling，度量深度不能，稀疏 prompt 就是把缺失的那个自由度以少量真实单位样本的形式塞回来。
- [深度图 vs 点图](../../learning/basics-3d-geometry.md#point-map) — 本文两条学生分支正好对应两种输出：Student-DepthMap 出深度图（需焦距），Student-PointMap 出相机系点图（可反推内参）。
- [ViT](../../learning/basics-deep-learning.md#vit) 与 [注意力](../../learning/basics-deep-learning.md#attention) — 骨干沿用 DepthPro 的 ViT-DPT，本文对它只做了两处改动（合并 patch/image encoder、反转 skip connection）。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms) — 本文是「预训练 + 伪标签蒸馏」的典型两段式，pretext 任务是带噪声稀疏 prompt 的补全。

仓库 basics 暂无、这里自足解释的概念：

- **prompt-based depth / 稀疏先验深度补全**：输入 RGB + 少量已知深度点，输出稠密深度。传统上这是一个独立任务族（depth completion / super-resolution），代表方法 PromptDA、PriorDA、OMNI-DC。本文的关键转向是**不把它当任务，而当预训练的 pretext**。
- **Scharr 梯度算子**：一种比 Sobel 更接近旋转不变的 3×3 一阶差分核，本文的 SSI-MAGE 损失用它在多尺度上比对深度梯度，专门管边界锐度。
- **SSI（scale-and-shift invariant）**：先把预测与真值各自减中位数、除以中位绝对偏差（MAD）归一化，再比对，从而对整体缩放与平移不敏感。用在合成数据上，只监督**结构**不监督**尺度**。
- **反 skip-connection（Inverse Skip-Connection）**：常规 U-Net 式是浅层特征接到解码器深层（靠近输出），本文把它翻过来，让 ViT 深层语义特征直接接到靠近输出的解码层。这是本文对 ViT-DPT 唯一的结构性改动，动机见 2.2。

<!--SECTION:conclusion-->

## 结论先行

1. **本文真正的贡献不是一个更强的深度模型，而是给「度量深度为什么 scaling 不起来」这个问题给出了一个可操作的答案：把异质噪声源之间的差异全部塞进 prompt 这一个接口里。** 稀疏度量 prompt = 把源数据的深度图随机掩掉约 99%，剩下约 1% 的点连同其真实单位一起作为条件输入。于是不同传感器、不同内参带来的偏置被压缩成「prompt 里那几千个点的分布差异」，主干网络只需学「怎么把稀疏度量约束传播成稠密场并顺手纠错」。这个接口设计让 5%→100% 的数据配比在 KITTI 8× 上给出单调下降的 AbsRel（5.22→4.25→3.98→3.02→2.63→2.34，**论文明写**），这是本方向第一条干净的度量深度 scaling 曲线。
2. **「随机掩码优于精心设计的 prompt 模拟」这个结论是有条件的，条件就是数据量。** 论文自己承认小数据规模下打不过用复杂规则模拟低分辨率 prompt 的 PromptDA（**论文明写**）；只有 scale 上去之后随机 prompt 的多样性才反超。这是全文最诚实也最容易被漏读的一句 —— 它意味着这套范式**不可小规模复现**，144 张 H200 是入场券而非工程细节。
3. **teacher 的最大价值不在 benchmark 数字，而在「把稀疏噪声标注洗成宽深度域稠密伪标签」这个数据变换能力。** 后续所有 prompt-free 成绩（Student-DepthMap 六数据集 $\delta_1$ 平均 rank 1.50、Student-PointMap 无内参设定 rank 1.88、焦距估计 3.12°/2.55° 击败 DUSt3R 与 MoGe-2）都是这条伪标签流水线的下游产物。论文用「同一批伪标签既能 from-scratch 训 DepthMap 头、又能 finetune MoGe-2 出 PointMap 头」来证明伪标签的通用性，这个双路验证比单个 SOTA 数字更有说服力。
4. **Radar 实验是全文迁移性证据里最硬的一条，因为它是干净的留出。** 预训练数据**故意排除全部 Radar**（论文明写），然后 from-scratch 1335.4 mm MAE（0–50 m）vs finetune 651.4 mm —— 同架构同监督下预训练把误差**砍掉一半**，且 651.4 显著优于此前 SOTA TacoDepth 的 1046.8。这条对照的说服力来自「唯一变量是有没有预训练」。
5. **它对本仓 insights §2 是部分反驳而非支持（我的推断，依据见 4.1 与第 6 节）。** VIDAR 的证据是「零可学习参数就把 DA3 的 58% 尺度误差压到 0.9%」，据此认为短板在全局组织。MetricAnything 给出的是另一半：DA3 在**单目**设定下的度量能力确实差（Tab. 5 里 DA3-Nested-G-L 在 KITTI $\delta_1$ = 0.00），而它靠纯前馈单目预测在 ScanNet 上把 MapAnything 的 AbsRel 从 37.61 压到 5.90。**所以「网络能力已够用」这个前提对单目度量并不成立** —— 全局组织与网络能力是两个可分别改进的短板，VIDAR 修的是前者，本文修的是后者。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

**问题定义：为什么相对深度能靠 scaling 起飞，度量深度不能。**

这是一个很具体的经验反差。Depth Anything 系列证明了相对深度可以靠「合成数据保证干净 + 6200 万张伪标签蒸馏」把泛化能力堆出来。同样的配方搬到度量深度上就失效了，论文把原因拆成三条（**论文明写**）：

1. **域差距**：度量标注来自 LiDAR / RGB-D / 双目 / SfM / MVS / SLAM 等完全不同的来源，每一种的噪声模式都不一样。
2. **监督本身带噪**：传感器时空未对齐、重建算法匹配失败，导致 GT 本身就错。论文把这些失效模式列得很细 —— 弱纹理、镜面 / 金属 / 半透明表面、细结构、锐边界处的混合像素、多径干扰、超量程、遮挡、运动模糊与动态物体。
3. **度量歧义源于内参不同**：同一张图在不同焦距假设下对应完全不同的物理尺度。

这三条合起来的后果是「data soup」策略在度量赛道上不成立 —— 直接把异质数据混在一起训，噪声与偏置会互相打架。因此此前的度量方法只能走**精心策展小而干净的数据集**这条路，规模天花板就锁死了。

**输入 / 输出。** 两段式，接口不同：

- teacher（预训练模型）：输入 RGB 图 $I \in \mathbb{R}^{H \times W \times 3}$ + 稀疏度量 prompt $P = \{(x\_i, y\_i, d\_i)\}\_{i=1}^{N}$ （像素坐标 + 该点的真实单位深度， $N$ 约占全图像素的 1%）；输出稠密度量深度图 $D \in \mathbb{R}^{H \times W}$。
- student（蒸馏出的 prompt-free 模型）：只输入 RGB（DepthMap 分支额外需要焦距 $f\_{px}$，PointMap 分支连焦距都不要）；输出稠密度量深度图 / 相机系点图。

**目标场景。** 论文的落点明显偏自动驾驶与机器人（作者单位是理想汽车，实验里出现了真车路测、夜间、雨雾、128 线固态激光雷达的横向盲区补全）。同时它把度量深度当**上游能力**卖：下游打了十个任务，包括 Radar-camera 融合、内参恢复、多视图度量重建、VLA 规划、MLLM 空间理解。

**与现有方法的差异。** 关键是**把 prompt 从「任务」降格为「接口」**。此前 prompt-based 方法（PromptDA / PriorDA / OMNI-DC / Marigold-DC / DepthLab）都在做同一件事：为某个特定下游任务（深度补全 / 超分）精心设计 prompt 的模拟方式 —— PromptDA 要模拟 LiDAR 噪声、做 3D 重建补洞、混合监督；PriorDA 要手工造缺失区域、降采样 GT、加离群点与模糊。这些手工先验既限制了泛化，也限制了数据规模。本文的立场是反过来的：**prompt 越不设计越好，让数据自身的异质性来提供多样性**。论文明确把这一点挂到 The Bitter Lesson 上（**论文明写**）。

<!--SECTION:overview-->

## 2. 方法概览

**核心想法：随机掩掉深度图得到的稀疏点集，是一个能把所有异质 3D 源统一起来的接口。**

一句话 pipeline：聚合约 20M 异质 image-depth 对 → 从每张深度图随机采 $N \in [2000, 40000]$ 个有效点当 prompt → 训一个 ViT-DPT 从 (RGB, prompt) 预测稠密度量深度，并在损失上对噪声做鲁棒处理 → 用训好的 teacher 给全部真实图像生成稠密伪标签 → 用伪标签蒸馏出无 prompt 的学生模型。

三条主线：

- **数据**：约 20M 对，三类来源（重建 / 采集 / 渲染），跨 10000+ 相机型号。渲染数据占比小但承担「无噪声、结构锐利」的角色。
- **接口**：稀疏度量 prompt。它同时是「pretext 任务的题面」和「异质性的容器」。
- **蒸馏**：teacher 的价值被重新定义为一台**标注清洗与深度域扩展机**，而非最终产品。

<!--SECTION:arch-->

### 2.1 架构解析

![MetricAnything 总览](../../assets/3d-reconstruction/2026-metric-anything/overview.png)

*Fig. 1 MetricAnything 总览：(I) 把异质开源 3D 数据统一投影成逐像素度量深度图，得到约 20M 对、跨 10000+ 相机的数据集；(II) 随机掩码生成稀疏度量 prompt，作为解耦空间推理与传感器 / 相机偏置的最小接口；(III) 预训练模型与蒸馏出的 prompt-free 学生在多个下游任务上泛化，并呈现清晰 scaling 趋势。（图源：arXiv 2601.22054, MetricAnything: Scaling Metric Depth Pretraining with Noisy Heterogeneous Sources, Fig. 1）*

**整体是四个模块串起来的，其中只有第二、四个是本文的新东西。**

**模块一：数据标准化层。** 所有来源被统一成一对 $\{\mathbf{G}, \mathbf{M}\}$ —— 度量深度图 + 有效性掩码。原始点云按已知标定投影：给定内参 $\mathbf{K}$ 与传感器到相机的位姿 $\mathbf{T}\_{c \leftarrow s} = [\mathbf{R} \mid \mathbf{t}]$，把每个传感器系点 $\mathbf{X}\_j^s$ 投到像平面。**这一步是纯几何、无学习**，但它是全文能「data soup」的前提：不管来源是 LiDAR 还是 MVS，进网络前都长成同一个张量形状。三类来源的分工是明确的 —— 重建数据量大但弱纹理处有洞、采集数据物理可信但稀疏且受天气影响、渲染数据无噪声结构锐利但视觉真实度低。

**模块二：prompt 制备层（Prompt Preparation，本文的关键工程环节）。** 这一层容易被摘要的「随机掩码」四个字盖过去，但它是让随机掩码能 work 的粘合剂。流程是三步：

1. 从 $\{\mathbf{G}, \mathbf{M}\}$ 随机采 $N \in [2000, 40000]$ 个有效像素，得到 $P$ 与其掩码 $M'$。
2. 用一个现成的深度预测模型（DepthPro）得到先验深度图 $P\_d$。
3. 借 See3D 的思路做两步对齐 —— **PDSA**（Pixel-wise Depth Scale Alignment，逐像素尺度对齐）与 **GMDR**（Global Metric Depth Recovery，全局度量恢复），在 $P\_d$ 的引导下把 $P$ 的缺失区域填上。

最终 prompt 输入是把 PDSA 结果、GMDR 结果、掩码 $M'$ 沿通道拼成一个 $H \times W \times 3$ 张量。**这个形状选择是有意的**：它和 RGB 图同形，因此不需要为不规则稀疏点设计专门的网络结构，也不损失训练效率。论文自己点明了这个动机 —— 避免「irregular prompt network design」。

**模块三：主干（沿用 DepthPro 的 ViT-DPT，几乎不改）。** 论文强调「we make no bespoke modifications to the backbone」。唯一改动是**把 patch encoder 与 image encoder 合并成一个共享 ViT**（DepthPro 原本是两个），理由是精度 / 效率折中，有消融支撑。参数量 993M，原生分辨率 $1536 \times 1536$。

**模块四：prompt 注入头（conditioned DPT head）。** 论文列了五种可选注入方式（AdaLN、cross-attention、ControlNet 式、conditioned DPT head、与 RGB 并行的条件层），选了 conditioned DPT head，理由给得很实在：**只增加约 5% 参数**，靠轻量插值 + 浅卷积实现。新增卷积核与偏置**零初始化**（这一点在 7.2 节，是个容易漏的复现细节）。

**关键设计选择及理由（这是 2.1 里最值得单列的部分）：**

论文明确解释了为什么要把参数**压在主干、而不是压在条件分支**：「This design allocates most parameters to the foundational depth backbone, allowing the main network pathway to correct noise and structural inconsistencies, rather than relying on the injected condition layers.」

这句话的分量在于它定义了谁负责纠错。如果把大量参数给条件分支，网络就倾向于「相信 prompt、照抄它」；把参数压在主干，主干才有能力去**否决**一个错误的 prompt 点。而 prompt 恰恰是从带噪 GT 里采出来的，必然带噪 —— 所以「主干必须比 prompt 更强」是这套范式的内在要求，不是随手的架构偏好。第 6 节 6.2 的雨雾实验就是这个设计的直接兑现：LiDAR 在雨雾里产生大量伪影（平地被读成起伏、柱子被漏掉），模型「robustly ignores these erroneous inputs」，靠视觉线索给出正确深度。

**数据流总结。** 训练时： $\{\mathbf{G}, \mathbf{M}\}$ → 随机采样 → PDSA/GMDR 制备 → 三通道 prompt + RGB → 共享 ViT → conditioned DPT head → 稠密度量深度 → 与 $\mathbf{G}$ 比损失。蒸馏时：teacher 对全部真实图像前馈一遍 → 稠密伪标签 → 训学生（RGB → 深度图 / 点图）。

**学生侧的结构改动（Fig. 4）。**

![反向 skip-connection](../../assets/3d-reconstruction/2026-metric-anything/skip-connection.png)

*Fig. 4 ViT-DPT 架构中的 skip-connection 设计：常规 U-Net 式把浅层低级特征接到靠近输出的解码层，本文反转为把 ViT 深层高级语义特征接到靠近输出的解码层。（图源：arXiv 2601.22054, MetricAnything: Scaling Metric Depth Pretraining with Noisy Heterogeneous Sources, Fig. 4）*

学生保留 DepthPro 的多尺度融合，改两处：**距离平衡逆深度损失**（见 2.3）与**反转 skip-connection**（见 2.2）。两条学生分支的规格差异很大：Student-DepthMap 877M / 原生 $1536^2$ / 需焦距、从 DINOv3 ViT-H+/16 初始化 from scratch；Student-PointMap 326M / 原生 $840^2$ / 不需内参、从 MoGe-2 初始化微调。

<!--SECTION:principle-->

### 2.2 核心原理

**为什么「随机掩码 + 稀疏 prompt」能让度量深度 scaling 起来？**

拆成三步看。

**第一步：稀疏 prompt 把「度量」这件事从网络内部的隐式先验，改成了输入里的显式条件。** 单目 RGB 到度量深度在几何上是欠定的（见[尺度不确定性](../../learning/basics-3d-geometry.md#scale-ambiguity)），一个纯 RGB 模型只能靠训练分布去猜「这类场景一般多大」。这个猜测对内参分布敏感，也对场景域敏感 —— 这正是度量深度难 scaling 的根源。给了约 1% 的真实单位锚点之后，尺度自由度被输入直接钉住，网络的任务从「猜绝对尺度」退化为「在给定锚点下做稠密传播」。**后者是一个域不变得多的任务** —— 怎么从少量点插值出一个几何一致的深度场，这套推理在室内室外、LiDAR 还是 MVS 之间基本是同一套。

**第二步：既然任务变域不变了，异质性就不再是污染，而变成了多样性。** 这是全文最关键的转折。原本「LiDAR 数据和 MVS 数据混训会打架」，因为两者的偏置直接进入 GT 分布，网络要同时拟合互相矛盾的尺度先验。改成 prompt 条件之后，两者的差异被限制在**prompt 的分布形态**上（LiDAR prompt 是扫描线状、MVS prompt 在弱纹理处成片缺失、渲染 prompt 均匀且干净）。而 prompt 形态的多样性对一个「学传播」的网络是**有益的数据增强**，不是噪声。这就是为什么随机掩码在大数据下反超精心设计的 prompt 模拟 —— 手工模拟只能覆盖设计者想到的那几种形态，而真实异质数据自带上万种。

**第三步：主干必须能否决 prompt，否则第二步会崩。** prompt 采自带噪 GT，所以 prompt 本身带噪。如果网络学成「照抄 prompt 并插值」，噪声会被原样放大到稠密输出。论文用两个机制防这件事：架构上把参数压在主干而非条件分支（见 2.1）；损失上用 **robust MAE 丢掉每张图误差最大的 20% 像素**。后者的逻辑是：既然 GT 有噪，那么「模型与 GT 分歧最大的地方」有相当概率是 GT 错而不是模型错，直接不监督反而更安全。

**与前作在原理上的本质区别。**

- **vs Depth Anything 系（相对深度 scaling）**：DA 的做法是「用干净合成数据 + 大规模伪标签蒸馏」，它能绕开尺度问题正是因为相对深度不要求尺度。本文相当于给度量赛道补上了 DA 缺的那一环 —— 用 prompt 承接尺度，从而**让伪标签蒸馏这套配方在度量域也可用**。注意本文最终也走了伪标签蒸馏，只是多了一个前置的 teacher 来生产度量伪标签。
- **vs Metric3D / UniDepth / ZoeDepth（相机建模路线）**：这一路的思路是把内参显式建进网络（canonical camera 变换、相机条件特征）。本文的立场是**不建模相机，让 prompt 把相机偏置吸收掉** —— 这也是标题里 "without camera-specific modeling" 的所指。跨 10000+ 相机型号还能 work，是这个主张的证据。
- **vs PromptDA / PriorDA / OMNI-DC（prompt-based 任务路线）**：这些工作把 prompt 当任务定义，为特定下游手工设计 prompt 模拟规则。本文把 prompt 当预训练接口，**故意不设计**。Tab. 1 里 PromptDA 的行是这个差异最刺眼的证据 —— 它在 8×/16× 超分上很强（NYUv2 1.61/1.75）但在 LiDAR / Extreme 稀疏 prompt 上直接崩（17.59/16.96，差一个数量级）。这就是手工 prompt 设计的过拟合代价。
- **vs MoGe-2（复杂非学习后处理路线）**：论文点评 MoGe-2 靠「edge detection 与 depth refinement 之类复杂不可学习管线」去榨取真实数据的价值，而本文「discard hand-crafted processing」，改用数据驱动。有意思的是本文的 Student-PointMap 恰恰是**从 MoGe-2 微调来的** —— 也就是说它不是否定 MoGe-2 的骨架，而是认为 MoGe-2 缺的是好标签。

**反转 skip-connection 的原理（这是本文第二个非平凡机制，值得单独讲透）。**

常规 ViT-DPT 用 U-Net 式 skip：浅层低级特征（纹理、颜色）接到解码器靠近输出的层。论文给出的解释是 —— 这个设计在**带噪监督**下是有价值的，因为低级线索一致、易学，把它直连到输出附近可以缓解「输出与噪声监督之间的冲突」，平滑梯度波动。换句话说，**U-Net skip 在噪声监督下起的是稳定器作用**。

但本文的学生是在 teacher 生成的伪标签上训的，这批标签「域差距极小、噪声已被 teacher 纠掉大部分」。**稳定器的必要性消失了，而它的代价开始显现** —— 靠近输出的地方全是低级特征，高层语义线索被浪费。于是论文把连接翻过来：深层语义特征接到解码器深层（靠近输出），浅层特征接到解码器浅层。

**这个推理链条的价值超出本篇**：它把「该用哪种 skip」与「监督质量」挂上了钩。Tab. 12 的消融正好验证了这个条件性 —— U-Net 式在真实带噪数据上更好（NuScenes AbsRel 0.213 vs 本文 0.235、ETH3D 0.327 vs 0.334），换成伪标签之后反转（0.187 vs **0.125**、0.269 vs **0.182**）。**同一个架构选择在两种监督下结论相反，这是一个漂亮的交互效应**，也说明「反转 skip 更好」不能脱离伪标签这个前提引用。

**推断（论文未明说）：** 这条交互效应也解释了为什么本文必须走两段式而不能一步到位。如果直接在带噪真实数据上训 prompt-free 模型，你会同时面对「没有 prompt 定尺度」与「监督带噪需要稳定器」两个约束，只能退回保守架构。teacher 的作用是把第二个约束消掉，从而**解锁更激进的架构选择** —— 论文原话 "explore more aggressive network designs" 支持这个读法。

<!--SECTION:formula-->

### 2.3 关键公式解析

**（1）问题形式化：prompt 条件下的稠密度量深度预测（第 2、3 式）**

$$P = \{(x_i, y_i, d_i)\}_{i=1}^{N}, \qquad D = f_\theta(I, P), \quad D \in \mathbb{R}^{H \times W}$$

逐符号：

- $I \in \mathbb{R}^{H \times W \times 3}$ 是单目 RGB 图。
- $P$ 是稀疏度量 prompt，每个三元组里 $(x\_i, y\_i)$ 是像素坐标、 $d\_i$ 是该像素的**真实物理单位深度**（米）。这个 $d\_i$ 是全式的关键 —— 它是唯一携带绝对尺度信息的量。
- $N$ 是 prompt 点数，训练时取 $N \in [2000, 40000]$，约占全图像素 1%。
- $f\_\theta$ 是待学的网络， $\theta$ 是参数。
- $D$ 是输出的稠密度量深度图。

**作用：** 这两式定义了整篇论文的 pretext 任务，也定义了「解耦」到底解耦了什么。 $f\_\theta$ 要学的是 $P \to D$ 的**传播算子**，而绝对尺度由 $\{d\_i\}$ 从输入侧供给。论文特别强调 $f\_\theta$ 还要 "identify and correct potential errors within the sparse prompt $P$" —— 即它不是插值器而是**带纠错的传播器**。这一句是理解 2.2 第三步的依据。

**（2）teacher 的总损失与鲁棒 MAE（第 8、12、13 式）**

$$\mathcal{L}_{MAE}(\hat{C}, C) = \frac{1}{N'} \sum_{i \in \mathcal{S}} \lvert \hat{C}_i - C_i \rvert, \qquad \mathcal{L}_{total} = \alpha \mathcal{L}_{MAE} + \beta \mathcal{L}_{SSI\text{-}MAGE}$$

逐符号：

- $C$ 与 $\hat{C}$ 是**逆深度空间**里的真值与预测（论文明写 "We operate in the inverse depth space $C$"）。用逆深度而非深度，是因为深度误差的感知重要性随距离衰减，取倒数后近处误差被自动加权。
- $\mathcal{S}$ 是**丢掉误差最大 20% 像素之后**剩下的像素集合， $N' = \lvert \mathcal{S} \rvert$ 。
- $\alpha = 15$ 、 $\beta = 5$ （论文给了具体数）。
- $\mathcal{L}\_{SSI\text{-}MAGE}$ 只对**合成数据**施加，真实数据只用鲁棒 MAE。

**作用：** 这一式是本文对「监督带噪」的直接回应，而且回应方式很朴素 —— **不去建模噪声，直接把最可疑的部分不监督**。 $\mathcal{S}$ 的定义值得多想一层：被丢掉的 20% 是**每张图内**误差最大的像素，是逐图动态的，不是固定阈值。这意味着在 GT 干净的图上它也会丢掉 20%（此时丢的是真正的困难样本，有轻微副作用），在 GT 脏的图上它丢的主要是错标。**推断：** 20% 这个比例论文没做敏感性分析，它同时控制着「抗噪」与「丢弃有效困难样本」两个方向，是个值得复现时先扫一遍的超参。

SSI-MAGE 的构造是：先按中位数与中位绝对偏差归一化，

$$\tilde{C} = \frac{C - \mathrm{median}(C)}{\mathrm{MAD}(C)}, \qquad \mathrm{MAD}(C) = \mathrm{median}(\lvert C - \mathrm{median}(C) \rvert)$$

再在 6 个尺度上比 Scharr 梯度（第 11、12 式）：

$$\mathcal{L}_{*,p,M}(C, \hat{C}) = \frac{1}{M} \sum_{j}^{M} \frac{1}{N_j} \sum_{i}^{N_j} \lvert \nabla_* C_i^j - \nabla_* \hat{C}_i^j \rvert^p, \qquad \mathcal{L}_{SSI\text{-}MAGE} = \mathcal{L}_{S,1,6}$$

其中 $j$ 是尺度索引（每级模糊 + 降采样 2 倍）， $N\_j$ 是该尺度的有效像素数， $\nabla\_S$ 是 Scharr 算子， $p = 1$ 、 $M = 6$ 。**作用：** 归一化把尺度与平移信息除掉，所以这一项**只监督结构不监督尺度** —— 这正是它只用在合成数据上的原因：合成数据结构锐利可信，但其尺度未必与真实分布一致，只取它的结构是最优用法。

**（3）距离平衡逆深度损失（第 5、14、15 式）—— 本文对学生侧的核心贡献**

$$D_{\log} = 1 - \frac{\ln(D)}{\ln(C)}, \qquad \mathcal{L}_{Student}(\hat{D}, D) = \frac{1}{N} \sum_i^N \lvert D_{\log}(\hat{D}_i) - D_{\log}(D_i) \rvert$$

$$\mathcal{L}_{StudentTotal} = \gamma \mathcal{L}_{Student} + \delta \mathcal{L}_{SSI\text{-}MAGE}\bigl(D_{\log}(\hat{D}), D_{\log}(D)\bigr)$$

逐符号：

- $D$ 是度量深度（米）， $\hat{D}$ 是预测。
- $C = 400$ 是**平衡系数**，控制远近监督的权衡（论文扫了 $\{50, 100, 200, 400, 600\}$ ）。注意这个 $C$ 与上一组公式里表示逆深度的 $C$ **符号撞车了**，论文自己没有区分，读的时候要按上下文分辨。
- $D\_{\log}$ 是变换后的表示： $\ln(D) / \ln(C) = \log\_C(D)$ ，即以 $C$ 为底的对数；再取 $1 - (\cdot)$ 把方向翻过来，使近处对应大值、远处对应小值（与逆深度同向）。
- $\gamma = 10$ 、 $\delta = 2$ 。

**作用与为什么需要它：** 这一式解决的是一个由 teacher 引出的**新**问题。真实传感器 GT 的深度分布严重偏向近距离（RGB-D 只有几米到几十米量程，远景背景通常无标注）；teacher 生成的伪标签却近远都覆盖（Fig. 3 对比了七个数据集的分位深度范围）。于是标准损失都不好用：

- 直接在深度上做 L1/L2：远近权重相同，近处细节被糊掉。
- 标准逆深度 $1/D$ ：随距离**衰减太快**，远处梯度趋近于零，等于放弃远景监督。

$\log\_C(D)$ 的斜率是 $1 / (D \ln C)$ —— 仍随距离衰减（保留近处敏感性），但衰减速率是 $1/D$ 而非逆深度的 $1/D^2$ ，**衰减慢一个量级**，远处因此还有有效梯度。 $C$ 越大对数曲线越平、越偏向远景；越小越陡、越偏近景。Tab. 15 右半把这个权衡量化得很清楚： $C$ 从 50 到 600，DIODE 上 0–40 m 的 AbsRel 从 0.441 单调**恶化**到 0.465，而 >40 m 从 0.635 单调**改善**到 0.559。**这是一条干净的帕累托前沿， $C = 400$ 是在上面取的折中点。**

Tab. 14 的分距离对照进一步确认它是有效的（DIODE AbsRel，越低越好）：近处（0–10 m）本文 0.465 vs 标准逆深度 0.467，**基本打平**；到 10–30 m 变成 0.489 vs 0.565、>50 m 变成 0.589 vs 0.632。**「近处不亏、远处大赚」正是这条损失设计的目标，数字与设计意图对得上。**

**（4）从点图反解焦距（第 6 式）**

$$f^{*} = \arg\min_{f} \sum_{i=0}^{W} \sum_{j=0}^{H} \left\lvert (i', j') - f \frac{(X_{i,j,0}, X_{i,j,1})}{X_{i,j,2}} \right\rvert$$

逐符号：

- $X\_{i,j,k}$ 是 Student-PointMap 在像素 $(i,j)$ 预测的 3D 点的第 $k$ 个分量（ $k = 0,1,2$ 对应 $x, y, z$ ，相机系）。
- $(i', j')$ 是**相对图像中心**的像素坐标。
- $f$ 是待求焦距（像素单位）。论文假设纵横比为 1、主点近似居中，因此只剩焦距一个未知量。

**作用：** 这是标准针孔投影 $\;(u, v) = f (x/z, y/z)\;$ 的反问题。给定一张预测好的点图，投影方程里唯一未知的是 $f$ ，于是把重投影残差对 $f$ 最小化即可。注意用的是 **L1 范数**（绝对值和）而非最小二乘 —— 因此可以用 Weiszfeld 型算法（几何中位数的迭代求解器）几步收敛，且对离群点更鲁棒。**这一式说明「内参恢复」在本文里不是一个额外训练的头，而是点图质量的免费副产品** —— Tab. 7 里 3.12° 平均误差（对比 DUSt3R 4.80°、MoGe-2 6.42°、DepthPro 5.65°）因此应该读作**点图几何一致性的间接指标**，而不是一个专门优化过的标定方法。

<!--SECTION:training-->

### 2.4 训练与推理细节

**这一节论文给得相当充分**（7.1–7.6 整节 + 5.3），是本篇少见的可复现友好之处。

**训练数据。**

- 规模：约 **20M** image-depth 对，跨 **10000+** 相机型号。
- 三类来源（论文给了完整引用列表，约 40 个数据集）：重建 3D（ARKitScenes 等 8 个来源，SfM/SLAM/MVS/双目/多视图立体/时序立体）、采集 3D（12 个来源，LiDAR/ToF/RGB-D）、渲染 3D（12 个来源，占比小）。
- **划分**：论文声明全部结果为 zero-shot，训练与测试集来源完全不重叠。**唯一例外是 ScanNet** —— 在多视图度量重建实验里用了它的 train split，理由是 MapAnything 也用了，协议对齐（**论文明写**）。
- **Radar 数据被故意排除**在预训练之外，以保证 4.1.2 的迁移性评测干净（**论文明写**）。
- **unknown**：逐数据集的采样配比、去重策略、渲染数据的确切占比（只说 "a small portion"），论文均未给。聚合与投影脚本也未随代码发布。

**teacher 预训练超参。**

| 项 | 值 |
|---|---|
| GPU | **144 × H200** |
| 步数 | 100k steps |
| warm-up | 10k steps |
| 学习率 | ViT 骨干 $1 \times 10^{-6}$ ；DPT head 与 prompt 层 $1 \times 10^{-5}$ |
| 新增卷积核 / 偏置 | **零初始化** |
| 输入分辨率 | 统一 resize 到 $1536 \times 1536$ |
| 损失比对分辨率 | 输出**resize 回数据集原始分辨率**再算损失 |
| 精度 / 并行 | BF16 + FlashAttention + DeepSpeed ZeRO Stage-2 |
| 损失权重 | $\alpha = 15$ （robust MAE）、 $\beta = 5$ （SSI-MAGE，仅合成数据） |
| 鲁棒项 | 每图丢弃误差最大 **20%** 像素 |

骨干与 head 之间 **10 倍的学习率差**值得注意：骨干 lr 低到 $10^{-6}$ ，说明预训练在做的更接近**适配已有表征**而非从头学表征。

**学生蒸馏超参（两条独立路径，这是本文的双路验证设计）。**

- **路径一 · from-scratch（Student-DepthMap）**：ViT 骨干从 **DINOv3 ViT-H+/16** 初始化，DPT head 随机初始化。**144 × H200，200k steps**，5k warm-up，lr 骨干 $2 \times 10^{-6}$ / head $2 \times 10^{-5}$ 。
- **路径二 · finetune（Student-PointMap）**：全部参数从 **MoGe-2** 初始化。**80 × H200，仅 10k steps**，1k warm-up，lr 骨干 $2.5 \times 10^{-6}$ / head $2.5 \times 10^{-5}$ 。
- 学生损失： $\gamma = 10$ （距离平衡逆深度）、 $\delta = 2$ （在 $D\_{\log}$ 空间上的 SSI-MAGE）， $C = 400$ 。

**这两条路径的成本差 36 倍（144×200k vs 80×10k），却都拿到了 SOTA** —— 论文用这个对照证明伪标签的通用性不依赖特定初始化或输出头形式。**从工程性价比看，路径二才是可复用的那条**：拿一个已有的强 pointmap 模型 + 一批好伪标签，10k 步就够。

**下游模型训练（也给了，便于评估工作量）。**

- VLM：LLaVA-NeXT-Video-7B 基座，双视觉编码器（SigLIP + 本文 ViT），本文特征经轻量 adapter 映到 1152 维后与 SigLIP 特征做 cross-attention 融合。**80 卡（10 节点 × 8）微调 2k 步**，per-device batch 4，AdamW lr 1e-5，cosine schedule + 0.03 warmup ratio，梯度裁剪 0.5。视觉编码器全部冻结，只训 LLM 主干 / adapter / cross-attn / projection。
- VLA：先用学生模型抽深度图，按 **5th/95th 分位**归一化，经 **VQ-VAE** 转成 depth token 作为额外监督信号（模型预测 depth token 与 action token）。**LoRA** 挂到全部 Transformer 层，80 卡、global batch 160、AdamW lr 5e-4、cosine。

**推理流程与耗时（5.3，H200、FP32 实测）。**

| 模型 | 参数量 | 原生分辨率 | FLOPs@HD | VGA | HD | 4K |
|---|---|---|---|---|---|---|
| DepthPro（对照） | 952M | $1536^2$ | 8848.5G | 246.0 | 246.0 | 246.0 |
| **Ours-PreTrain** | 993M | $1536^2$ | 19992.6G | 285.2 | 285.2 | 285.3 |
| **Student-PointMap** | 326M | $840^2$ | 4015.7G | **29.4** | 369.8 | 5043.9 |
| **Student-DepthMap** | 877M | $1536^2$ | 21516.4G | 278.8 | 278.5 | 278.8 |

（单位 ms，FP32）

**这张表要会读，否则会误判。** 三个模型里只有 Student-PointMap 的耗时**随分辨率变化**（29.4 → 369.8 → 5043.9，约 170 倍），另外三个在三档分辨率上耗时**几乎完全不变**。原因是后者会把输入 resize 到固定原生分辨率 $1536^2$ 再算，所以输入多大都一样贵；PointMap 分支则保留了原生分辨率处理路径。

工程含义很直接：**低分辨率场景选 PointMap（29.4 ms，快 9 倍以上），高分辨率场景反而要选固定分辨率的那几个**（4K 下 278 ms vs 5044 ms，差 18 倍）。这个交叉点在 HD 附近。

另一个值得记的点：**引入 prompt 分支只让延迟从 246 ms 涨到 285 ms（+16%），而 FLOPs 涨了 2.26 倍**（8848.5G → 19992.6G）。论文把低延迟增幅归功于「合并 patch encoder 与 image encoder 为共享 ViT」。**推断：** FLOPs 与延迟增幅严重不成比例，说明这部分计算并行度很高、未打满 H200 的算力（更可能受显存带宽或 kernel launch 限制）。这也提示在算力更弱的边缘设备上，这个 +16% 的结论**不可直接迁移**。

**test-time resolution scaling（5.4）。** 模型可以在远高于训练分辨率的输入上推理（论文展示了 1×/3×/9×），细结构与高频细节随分辨率单调改善，无需微调。**但这一节只有定性图，没有任何定量指标** —— 是本篇一个明显的证据缺口。

<!--SECTION:contrib-->

## 3. 关键贡献

按「站得住的程度」排序，不按论文自述顺序：

1. **一个把异质性从「污染」转成「多样性」的接口设计，以及它换来的第一条度量深度 scaling 曲线。** 稀疏度量 prompt 让不同传感器 / 内参的偏置被压到 prompt 分布形态这一个维度上，主干只学域不变的传播 + 纠错。证据是 5%→100% 数据配比在 KITTI 8× 上的单调曲线（5.22 → 4.25 → 3.98 → 3.02 → 2.63 → 2.34），以及学生侧的 $\delta\_1$ scaling（Fig. 2a）。**这是本方向此前空缺的一块经验事实。**

2. **一条干净的迁移性对照：Radar 留出实验。** 预训练数据故意不含任何 Radar，然后同架构同监督下比 from-scratch 与 finetune：0–50 m MAE **1335.4 → 651.4 mm**，误差腰斩，且远超此前 SOTA TacoDepth 的 1046.8。**唯一变量是有没有预训练**，这让它比其他任何下游数字都更能说明「预训练学到的是通用度量表征而非某种传感器的特性」。Radar 比 LiDAR 稀疏一千倍以上、且时空错配严重，跨度足够大。

3. **一台可复用的标注清洗机，并用双路验证证明它的通用性。** teacher 把稀疏噪声标注转成稠密、宽深度域伪标签。论文没有只训一个学生，而是训了两个：from-scratch 的 DepthMap 头（144 卡 200k 步）与从 MoGe-2 微调的 PointMap 头（80 卡仅 10k 步）。**两条路径初始化不同、输出表示不同、成本差 36 倍，却都拿到 SOTA** —— 这个双路设计比单个 SOTA 数字更能证明伪标签本身有价值。

4. **一条超出本篇适用范围的架构洞察：skip-connection 的方向应该由监督质量决定。** U-Net 式浅层直连输出，本质是**噪声监督下的稳定器**；一旦监督变干净，稳定器的收益消失、成本（浪费高层语义）显现，就该反转。Tab. 12 给出了完整的交互效应：真实带噪数据上 U-Net 式更好，伪标签上反转式更好（NuScenes AbsRel 0.187 vs 0.125）。**这条可以直接迁移到任何「先造伪标签再训学生」的管线上。**

5. **一条工程上直接可用的距离平衡损失，以及它的帕累托前沿。** $D\_{\log} = 1 - \ln(D) / \ln(C)$ 把逆深度的 $1/D^2$ 衰减放缓到 $1/D$ ，Tab. 14 显示近处不亏（0.465 vs 0.467）远处大赚（>50 m: 0.589 vs 0.632）；Tab. 15 把 $C$ 的近 / 远权衡量成一条单调前沿，读者可按自己场景重选 $C$ 而不必重推理论。

6. **一组少见的真实路测鲁棒性证据（但只有定性图）。** 真车、三目 + 128 线固态激光雷达、雷达纵向 FOV 不覆盖侧视相机、相机 24 Hz 与 LiDAR 10 Hz 不同步、标定有误差，且**故意不做运动补偿**。模型在夜间、雨雾下仍稳定，且能主动无视雨雾造成的 LiDAR 伪影。这类「不美化输入」的报告在本方向不多见。

**需要打折扣的部分（详见 4.1 与第 5 节）：**

- 「随机 prompt 优于手工 prompt」**只在大数据下成立**，论文自己承认小规模下不如 PromptDA。这条限定必须跟着结论一起引用。
- 与 DA3 的对比结论建立在**本文自己选的 checkpoint 与设定**上，且本文明确指出 DA3 不支持未知内参推理 —— 这个对照的公平性需要打问号（见 4.1）。
- 十个下游任务里有相当一部分只有定性结果（test-time resolution scaling、全部第 6 节泛化实验），"ten downstream tasks" 的分量并不均匀。
- 训练码未发布，20M 数据的配比与聚合脚本也没有，**这套范式实际不可复现**（见第 7 节）。

<!--SECTION:experiments-->

## 4. 实验与证据

| 维度 | 内容 |
|---|---|
| 数据集 | **prompt-based**：NYUv2 / ETH3D / KITTI（零样本超分与补全）、nuScenes（Radar-camera）。**prompt-free**：ETH3D / Booster / nuScenes / Sun-RGBD / Sintel / Middlebury（单目深度，6 集）、KITTI / ETH3D / iBims-1 / DIODE（单目几何，4 集）、ETH3D / iBims-1（内参）、Spring / Sintel / iBims-1（边界锐度）、ETH3D / ScanNet（多视图度量重建）、LIBERO（VLA）、VSI-Bench（MLLM 空间理解）。消融：KITTI / Hypersim / DIODE |
| Baseline | DepthAnything v1/v2、Metric3D v1/v2、PatchFusion、UniDepth v1/v2、ZoeDepth、DepthPro、MoGe-2、DA3（GIANT-LARGE 与 DA3MONO-LARGE）、MASt3R、MapAnything；prompt 侧 PromptDA / PriorDA / OMNI-DC / Marigold-DC / DepthLab / LingBot-Depth；Radar 侧 TacoDepth / RadarCam-Depth / CaFNet 等 9 个 |
| 指标 | AbsRel、 $\delta\_1 / \delta\_2 / \delta\_3$ 、RMSE、MAE、Log10、Boundary-F1、FOV 角误差（度）、latency / FLOPs / 参数量 |
| 主要结果 | 零样本超分补全四种 prompt 全面领先（Tab. 1）；Radar finetune 651.4 mm vs SOTA 1046.8（Tab. 2）；Student-DepthMap 六集 $\delta\_1$ 平均 rank **1.50**（Tab. 3）；Student-PointMap 无内参 rank **1.88**、有内参 rank **1.88**（Tab. 5/6）；内参 3.12°/2.55° 均为最优（Tab. 7）；边界 F1 rank 1.67（Tab. 8）；MapAnything + Ours 在 ScanNet 上 AbsRel **37.61 → 5.90**（Tab. 9）；LIBERO 平均成功率 87.7 vs DAV2 基线 86.6（Tab. 10） |
| 消融 | 数据配比 6 档（5%→100%）、网络架构（U-Net vs 反转 skip × 真实 vs 伪标签，2×2）、训练目标 4 种、prompt 点数 8 档（500→64000）、平衡系数 $C$ 5 档、runtime 3 档分辨率 |
| 失败案例 | 论文自陈：坚持中心投影相机假设，未扩展到非中心 / 非针孔相机；模型架构本身的可扩展性未探索（只做了数据 scaling）。此外 DA3 在本文设定下表现不佳被归因于其依赖多视图匹配，属对 baseline 的解释而非自身失败案例 |

**评测口径要点（读数字前必须知道）：**

- 严格零样本：论文声明会**排除任何「该评测集出现在该模型训练集里」的模型-数据集对**，唯一例外是 ScanNet（本文用其 train split，与 MapAnything 协议一致）。
- Tab. 3 与 Tab. 4 同一批实验的两种呈现（前者只报 $\delta\_1$ 与 rank，后者补 AbsRel / Log10 / $\delta\_2$ / $\delta\_3$ ）。
- 论文在 nuScenes / ETH3D 上主动指出 **GT 本身有噪，因此更信 $\delta\_3$ 而非 AbsRel**（**论文明写**）。这是个诚实的说明，但也意味着这两列上的排名对指标选择敏感。

<!--SECTION:performance-->

### 4.1 效果与性能解析

![数据 scaling 趋势](../../assets/3d-reconstruction/2026-metric-anything/scaling.png)

*Fig. 2(a) 数据 scaling 趋势：训练数据规模越大，零样本 $\delta\_1$ 精度单调提升。（图源：arXiv 2601.22054, MetricAnything: Scaling Metric Depth Pretraining with Noisy Heterogeneous Sources, Fig. 2）*

#### scaling 曲线：本文的立论根基，但要注意它证明的是「数据」不是「模型」

teacher 侧的数字最干净（KITTI 8× 超分，AbsRel %，越低越好）：

| 数据比例 | 5% | 10% | 20% | 40% | 80% | 100% |
|---|---|---|---|---|---|---|
| AbsRel | 5.22 | 4.25 | 3.98 | 3.02 | 2.63 | 2.34 |

**六个点单调下降、且末端未见饱和**，这就是论文敢说 "for the first time, a clear scaling trend in the metric depth track" 的依据。

**但要精确理解它证明了什么。** 这是**数据** scaling，模型规模全程固定（993M）。论文在 Limitations 里自己承认「the scalability of the model architecture itself remains unexplored」。所以严格说，这条曲线支持的命题是「**在这个接口下，异质度量数据的边际价值不再是负的**」—— 这已经足够重要，因为此前的问题恰恰是加数据会掉点。但它不支持「度量深度存在 NLP 式的模型-数据联合 scaling law」这个更强的说法，而摘要里 "can benefit from the same scaling laws that drive modern foundation models" 的措辞容易让人读成后者。

**曲线的形状还藏着一条对复现者关键的信息。** 5%（约 1M 对）时 AbsRel 是 5.22，这个水平**打不过** Tab. 1 里 PromptDA 的 3.92（KITTI 8×）与 PriorDA 的 4.54，甚至接近 DepthPro 的 6.76。论文自己承认了这一点。**换算下来：这套范式要超越手工 prompt 设计的门槛在 20%~40% 数据量（4M~8M 对）之间**（3.98 与 3.02 分别对应刚好持平与明确超越 PromptDA 的 3.92）。这是全文对「值不值得复现」最有决定性的一个数字，可惜论文没有把它点明。

#### 消融里的承重墙：不是损失，也不是架构，而是「有没有预训练」

把几组消融的效应量放一起比，量级差异非常明显：

| 消融因素 | 效应量 | 判读 |
|---|---|---|
| 有无预训练（Radar，0–50 m MAE） | 1335.4 → 651.4，**−51%** | **承重墙** |
| 伪标签 vs 真实标签（NuScenes AbsRel，同架构） | 0.235 → 0.125，**−47%** | **承重墙**（与上条同源） |
| 反转 skip vs U-Net（伪标签下，NuScenes） | 0.187 → 0.125，−33% | 显著，但**条件性** |
| 距离平衡损失 vs 标准逆深度（DIODE >50 m） | 0.632 → 0.589，−7% | 有效但次要 |
| 距离平衡损失（DIODE 0–10 m） | 0.467 → 0.465，−0.4% | 近乎无效应 |
| prompt 点数 2000 → 64000（Hypersim） | 0.038 → 0.031，−18%，耗时 +20% | 收益递减 |

**结论很清楚：本文的性能主要来自「预训练 + 伪标签」这一件事，架构与损失是锦上添花。** 两条 −50% 量级的效应量是同一个机制的两次测量（一次在 Radar 迁移上、一次在学生蒸馏上），互为佐证。

**反转 skip 的效应量必须带条件引用。** Tab. 12 是个 2×2 设计，四格全看才对：

| | 真实带噪标签 | teacher 伪标签 |
|---|---|---|
| U-Net 式 | NuScenes 0.213 / ETH3D 0.327 | 0.187 / 0.269 |
| 反转式（本文） | 0.235 / 0.334 | **0.125 / 0.182** |

**在真实带噪标签下，反转式两个数据集全输**（0.235 > 0.213、0.334 > 0.327）。只有换成伪标签才反超，且反超幅度很大。**这是一个漂亮的交互效应，也是一个陷阱** —— 谁要是脱离伪标签前提照搬「反转 skip 更好」，会得到更差的模型。论文对此的机制解释（U-Net skip 是噪声监督下的稳定器）是自洽的，但**这个解释本身没有被单独验证**（比如没有做「人为给伪标签加噪，看反转式何时开始输」的实验）。**推断：** 存在一个噪声水平的临界点，两种设计在此交叉，论文没有定位它。

**prompt 点数的收益递减很值得工程注意。** 500 → 64000 点（128 倍）只把 Hypersim AbsRel 从 0.043 改善到 0.031（−28%），而耗时从 224 ms 涨到 308 ms。前 2000 个点就吃掉了大部分收益（0.043 → 0.038）。**这解释了为什么随机掩码这么廉价的接口够用** —— 稠密度量约束是高度冗余的，1% 的点已接近饱和。同时这也是 Tab. 1 里 Extreme（仅 100 点）设定下模型仍能 work 的原因，尽管它从未在如此稀疏的 prompt 上训练过。

#### 与 baseline 的可比性：三处需要打折扣，一处需要点名

**（一）PromptDA 那两个崩掉的数字暴露的是协议差异，不是能力差异。** Tab. 1 里 PromptDA 在 8×/16× 超分上很强（NYUv2 1.61 / 1.75，与本文 1.53 / 1.86 互有胜负），但在 LiDAR / Extreme 列上是 17.59 / 16.96，比本文的 1.70 / 2.08 差一个数量级。**这不能读作「PromptDA 弱」** —— 它是为低分辨率深度超分设计并训练的，稀疏散点 prompt 根本不在它的设计域内。同理 LingBot-Depth 在 ETH3D 8×/16× 上是全表最好（1.18 / 1.54，优于本文的 0.87 待核 —— 实际本文该列是 0.87/0.84，见下），但 LiDAR 列 13.19 也崩了。**这张表真正说明的是「专用方法在设计域外无泛化」，而这恰是本文「不设计 prompt」主张的核心论据** —— 论文的解读方向是对的，但读者不该把它当成绝对能力排序。

**（二）与 DA3 的对比公平性存疑，且论文自己给了理由。** Tab. 5（无内参单目几何）里 DA3-Nested-G-L 在 KITTI 上 $\delta\_1 = 0.00$ 、ETH3D $\delta\_1 = 0.00$ ，这种全零不是「稍差」而是**任务不匹配**。论文自己解释了两点（**论文明写**）：DA3 的能力仍依赖跨多视图推断匹配关系，单目复杂场景下度量尺度难恢复；且 **DA3 不支持未知内参下的推理**。既然如此，把它放在「无内参」这张表里对比，性质上更接近「展示 DA3 的适用边界」而非「本文更强」。**论文的处理方式其实是恰当的（它同时报了已知与未知内参两种设定），但摘要与正文的措辞没有把这个限定带上。**

**（三）Tab. 9 的 MapAnything 提升幅度巨大，需要区分两个数据集。** ETH3D 上 AbsRel 20.43 → 18.98（−7%）、 $\delta\_1$ 69.07 → 73.94；ScanNet 上 37.61 → **5.90**（−84%）、 $\delta\_1$ 61.78 → **99.41**。**两个数据集差了一个数量级的提升幅度，必须解释。** 关键在 7.1 节的那句例外说明：**ScanNet 的 train split 被本文用于训练**（与 MapAnything 协议一致）。所以 ScanNet 那一列本文是**域内**，ETH3D 才是零样本。**推断：ETH3D 上的 −7% 才是这条技术路线在新域上的可期待增益，86.68 的平均 $\delta\_1$ 主要由域内的 ScanNet 撑起来。** 论文把两列平均成 "Avg 12.44 / 86.68" 并称 "significant performance gains"，这个平均是混了域内与零样本的，**不该跨表引用**。

**（四）需要点名的一处：ETH3D 8×/16× 那两个数字。** Tab. 1 本文行在 ETH3D 8×/16× 上是 0.87 / 0.84 —— **16× 降采样反而比 8× 更好（0.84 < 0.87）**。这在物理上很反常：prompt 信息量减半，误差却下降。所有其他方法在这两列上都是 8× 优于 16×（DAv2 6.27/7.38、PriorDA 2.06/3.91、OMNI-DC 1.86/4.09）。**推断：这大概是随机性或某处报告不一致，但论文未作说明，也没给误差棒。** 这个反常不影响整体结论（本文在这两列都是全表最优），但它是个应当被记下的可信度瑕疵。

#### 性能与效率：一张表两种账，交叉点在 HD

参数量 / 延迟见 2.4 的表。三点判读：

- **prompt 分支很便宜**：+41M 参数（952M → 993M）、+16% 延迟，但 **FLOPs +126%**。论文归因于共享 ViT。**推断：** 延迟与 FLOPs 增幅严重脱钩，说明 H200 上未被算力打满，边缘设备上不可照搬这个 +16%。
- **两条学生分支不是替代关系而是分工关系**：VGA 下 PointMap 快 9.5 倍（29.4 vs 278.8 ms），4K 下慢 18 倍（5043.9 vs 278.8 ms）。选型规则很简单 —— HD 以下选 PointMap（还额外不需要内参），HD 以上选 DepthMap。
- **参数量与精度不成正比**：326M 的 PointMap 在单目几何四集上 rank 1.88，877M 的 DepthMap 在单目深度六集上 rank 1.50。前者只训了 10k 步（80 卡）。**从性价比看 PointMap 分支是明显的赢家**，这也强化了「价值在伪标签不在模型」的判断。

#### 与本仓 insights §2 的关系：部分反驳，并把那条判断拆成了两支

本仓 [insights §2](../../comparisons/3d-reconstruction/insights.md) 的判断是「短板在全局组织，不在网络能力」，主要证据是 VIDAR 用零可学习参数把 DA3 原生尺度误差从 mean 0.458 / σ 0.561 压到 0.009 / σ 0.012，以及 VidMap 用冻结模型 + 更好的信任结构解决轨迹问题。

**MetricAnything 是这条判断的一个反例，但反的是它的适用范围而非它的正确性。我的推断如下，依据是两篇的数字与设定差异：**

- **VIDAR 的设定是多帧 + 外部度量源（IMU）**。它证明的是：当你有一个带真实尺度的外部锚，且有一个局部几何已经够好的前馈模型，那么缺的只是把两者接起来的组织方式 —— 这一步不需要训练。这个结论在它的设定里成立。
- **MetricAnything 的设定是单帧、无外部度量源**。此时**没有全局组织可做** —— 单张图既没有多帧一致性可利用，也没有 IMU 可对齐。尺度只能来自网络的先验（prompt-free 学生）或极少量输入锚点（teacher）。在这个设定下，网络能力就是唯一可动的变量，而本文的数字说明它**远未饱和**：Tab. 5 里 DA3 的 $\delta\_1$ 在 KITTI/ETH3D 上是 0.00，MoGe-2 平均 AbsRel 11.32，本文 9.69；ScanNet 上把 MapAnything 从 37.61 压到 5.90（虽为域内）。
- **一个直接对照点是 DA3 在两篇里的角色**。VIDAR 说 DA3 的局部几何够好、只是尺度不稳，所以外挂 VIO 修尺度即可。本文说 DA3 在**单目**设定下连度量能力都拿不出来（并给出机制解释：它依赖多视图匹配）。**两者并不矛盾 —— 它们说的是 DA3 在多帧与单帧下的不同状态。**

**所以这条 insights 应该被拆成两支来记：**

1. **多帧 / 有外部度量源时**：短板在全局组织，网络能力已够用（VIDAR、VidMap 支持）。
2. **单帧 / 无外部度量源时**：短板在网络的度量先验本身，且它可以靠数据 scaling 明显改进（MetricAnything 支持）。

**这个拆分本身有可操作含义**：如果你的系统里有 IMU 或多帧，先去做后端而不是换模型（VIDAR 的路）；如果你只有单帧，换一个度量先验更强的模型是有明显收益的（本文的路）。**并且两条是可叠加的** —— 用本文的学生模型替换 VIDAR 里的 DA3，理论上原生尺度误差的起点就低得多，VIO 需要修的幅度更小。这是两篇都没做、但很自然的组合，值得记为公开空白。

<!--SECTION:limits-->

## 5. 局限与风险

**论文明确承认（Limitations 节，很短）：**

- 坚持**中心投影相机假设**，未扩展到非中心 / 非针孔相机模型。这与第 6.3 节展示的鱼眼、全景定性结果有一定张力 —— 那些结果说明模型经验上能处理强畸变，但理论上不在假设范围内。
- **模型架构的可扩展性未探索**。只做了数据 scaling，没做模型 scaling。
- 隐含承认的一条（在 5.1 里）：**小数据规模下不如手工 prompt 设计的 PromptDA**。

**我推断的风险：**

- **teacher 未发布导致整条范式的核心不可验证。** prompt-based teacher 是全文的技术核心（scaling 曲线、Radar 迁移、伪标签生成全靠它），但 README 里它的权重勾选框未打勾、标 TBD。已发布的两个学生只是它的下游产物。这意味着外部研究者**无法验证「稀疏 prompt 接口」这个主张本身**，只能验证学生模型的推理效果。
- **伪标签的系统性偏置无法被下游发现。** 学生完全在 teacher 的伪标签上训，teacher 的任何系统性错误（而非随机噪声）都会被学生忠实继承，且因为伪标签「域差距极小、噪声低」这个特性，学生连察觉的机会都没有。论文用「宽深度域覆盖」证明伪标签比真实 GT 好，但**没有在任何独立的高精度参考上验证伪标签本身的精度**。这是自蒸馏管线的经典风险。
- **20% 丢弃比例、 $C = 400$ 、 $\alpha/\beta = 15/5$ 、 $\gamma/\delta = 10/2$ 这几个超参只有 $C$ 做了扫描**，其余都是给定值。其中 20% 丢弃同时控制抗噪与丢弃困难样本两个方向，缺敏感性分析是个实质缺口。
- **ETH3D 16× 优于 8× 的反常**（见 4.1）未被说明，全文无误差棒 / 多次运行方差。
- **"ten downstream tasks" 的分量不均**：Radar、单目深度、单目几何、内参、边界、多视图重建、VLA、MLLM 有定量结果；test-time resolution scaling、传感器泛化、环境退化、未见视觉域只有定性图。

**工程落地风险：**

- **入场门槛极高**：teacher 144 × H200 × 100k 步，学生 from-scratch 144 × H200 × 200k 步。按 4.1 的推算，要超越现有手工 prompt 方法至少需要 4M~8M 对数据。**这不是学术小组能复现的范式。**
- **Student-DepthMap 需要焦距，且默认回退很粗糙**：官方 `infer.py` 的 `f_px` 解析顺序是 手动指定 → 同名 JSON 的 `cam_in[0]` → **回退到图像宽度**。最后那个回退等于假设水平 FOV 约 53°，对广角 / 长焦输入会引入系统性尺度偏差。用这个分支跑自己的数据时，**不给内参就别指望度量精度**。这是 README 明写的行为，不是猜测。
- **4K 下 PointMap 分支 5 秒 / 帧**，实时场景不可用；DepthMap 分支固定 $1536^2$ 因此低分辨率输入也要付全额算力。
- FP32、H200 下的延迟数字，**换到量化 / 边缘硬件后 2.4 里那个「prompt 只贵 16%」的结论大概不成立**（FLOPs 实际 +126%）。

**许可证 / 数据风险（这一段的结论比 GitHub 徽章显示的更严）：**

- 仓库 `LICENSE` 是 **Apache-2.0**，GitHub API 的 `license.spdx_id` 也报 `Apache-2.0`；两个学生权重的 HF model card 同样标 `apache-2.0`。**没有** `LICENSE_MODEL` 之类的独立权重许可（已逐一探测 `LICENSE_MODEL` / `LICENSE_WEIGHTS` / `MODEL_LICENSE` / `LICENSE_MODEL.md`，全部 404）。
- **但上游许可比这个声明更严，这是实际风险所在：**
  - **Student-DepthMap 的骨干是 DINOv3**（代码里 `DEFAULT_CONFIG` 写死 `patch_encoder_preset="dinov3_vith16plus_224"`，仓库还内嵌了 `network/dinov3/` 整套实现）。DINOv3 权重在 HF 上是 **门控（gated）+ `license: other` / `dinov3-license`**，需接受 Meta 条款方可下载。Apache-2.0 的仓库声明**覆盖不了这一层**。
  - **Student-PointMap 从 MoGe-2 微调**，推理代码直接 `from moge.model.v2 import MoGeModel`，仓库内嵌了 `models/student_pointmap/moge/`。MoGe-2 是 **MIT**（比 Apache 宽松，这条不构成障碍，但派生关系应当披露）。
- 代码版权头是 **`Copyright (C) 2026 Li Auto Inc. All Rights Reserved.`** —— 与 Apache-2.0 并存本身合法（版权与许可是两件事），但 "All Rights Reserved" 与 Apache 授权同时出现，商用前值得让法务确认。
- **数据侧**：20M 对来自约 40 个公开数据集的聚合，其中不少（nuScenes、ScanNet、ARKitScenes 等）自带**非商用**或需注册的条款。论文既未给逐数据集清单与配比，也未声明聚合数据的再分发许可 —— **想商用复现的话，数据合规审查的工作量可能大于训练本身。**

## 方法谱系

- 基于：[MoGe](../3d-reconstruction/2024-moge.md) — Student-PointMap 直接从 MoGe-2 全参数初始化并微调（论文 7.3；本仓已建档的最近祖先是 MoGe-1，MoGe-2 未单独建档）。
- 基于：[MapAnything](../3d-reconstruction/2025-mapanything.md) — 多视图度量重建实验（Tab. 9）以其官方 checkpoint 为宿主，本文只提供逐帧单目深度作为额外输入；ScanNet 训练协议也对齐它。
- 基于：[Depth Anything 3](../3d-reconstruction/2025-depth-anything-3.md) — 作为单目几何的主要对照（Tab. 5/6 的 GIANT-LARGE 与 DA3MONO-LARGE 变体），本文并给出其单目度量能力受限的机制解释。

**谱系缺口（本仓暂无对应 slug，仅在此提一句）：** 本文最直接的架构与损失来源是 **DepthPro**（ViT-DPT 骨干、SSI-MAGE 损失、边界 F1 评测协议全部沿用），最直接的 prompt 范式前作是 **PromptDA / PriorDA**（prompt 制备的 PDSA/GMDR 思路显式 follow PriorDA），骨干权重来自 **DINOv3**，相对深度 scaling 的方法论参照是 **Depth Anything v1/v2**。这五个都没有建档，因此 `builds_on` 里无法体现 —— 其中 DepthPro 与 PriorDA 是读本篇最该补的两篇。

<!--SECTION:compare-->

## 6. 与相似方法对比

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| **MetricAnything**（本篇） | 单目度量深度 / 点图 | 靠稀疏 prompt 预训练 + 伪标签蒸馏；无相机建模；有 prompt-based teacher 分支 | 单帧无外部度量源、需要开箱最强的单目度量先验；或需要 prompt 驱动的补全 / 超分 / Radar 融合 |
| **MoGe-2 / MoGe-3** | 单目度量点图，同样从真实数据榨价值 | 靠复杂**不可学习**后处理（边缘检测、深度精化、稀疏体素细化）提升细节；本文批评这条路并改用数据驱动 | 要最锐利的细结构几何；或需要开源可复现的实现（MoGe-1/2 代码为 MIT 且已发布） |
| **DepthPro** | 同一 ViT-DPT 骨干、同一 SSI-MAGE 损失、同一边界 F1 协议 | 无 prompt 分支、无异质源 scaling；参数量 952M 相近但 FLOPs 只有本文一半 | 只要单目度量深度且要最省算力（246 ms vs 285 ms，FLOPs 8848G vs 19993G），可接受精度差距 |
| **PromptDA / PriorDA / OMNI-DC** | 同样是 RGB + 稀疏深度 → 稠密深度 | 把 prompt 当**任务**并手工设计模拟规则；小数据规模；设计域外崩溃（PromptDA LiDAR 列 17.59 vs 本文 1.70） | 只做单一 prompt 类型（如固定倍率深度超分）且数据量小 —— 此时手工设计仍占优（本文 5% 数据下 5.22 vs PromptDA 3.92） |
| **Metric3D v2 / UniDepth v2** | 单目度量深度，开放域 | 显式**建模相机**（canonical 变换 / 相机条件特征）；本文主张不建模 | 需要成熟稳定的实现与广泛验证的开源生态 |
| **DA3 / VGGT / MapAnything** | 都输出度量几何 | **多视图**为主，依赖跨视图匹配；本文指出 DA3 单目下度量能力受限、且不支持未知内参 | 有多帧输入 —— 此时多视图约束比单目先验更可靠；本文的学生可作为它们的**逐帧输入增强**（Tab. 9） |
| **VIDAR** | 都在解「度量尺度从哪来」 | VIDAR 零可习参数，靠外部 IMU 提供尺度 + 闭式相似变换；本文靠数据与网络先验 | **有 IMU 或多帧就选 VIDAR 的路**（成本几乎为零）；只有单帧就选本文 |

**这张表最重要的两行是最后两行**，因为它们定义了本篇在方向图里的位置。

**与 VIDAR 的关系是互补而非竞争（我的推断，依据见 4.1 末段）。** 两篇解决的是同一个缺口的不同侧面：VIDAR 假设「有外部度量锚，缺的是接法」，本文假设「没有外部锚，缺的是先验」。**它们甚至可以串起来** —— 把 VIDAR 管线里的 DA3 换成本文的 Student-PointMap，原生尺度误差的起点应该显著低于 DA3 的 mean 0.458，VIO 需要修正的幅度更小、守卫触发更少。这个组合两篇都没做，是一个具体可验证的公开空白。

**与 MoGe-2 的关系是「同一骨架的两种改进哲学」，而且本文自己的实验给了裁判。** 论文批评 MoGe-2 依赖不可学习后处理，但 Student-PointMap 正是从 MoGe-2 微调来的，**只训 10k 步（80 卡）就在四个数据集上从 rank 2.88 提到 1.88**。这个对照说得很清楚：MoGe-2 的骨架没问题，缺的是标签。**对工程决策来说这是本篇性价比最高的一条信息** —— 如果你已经有 MoGe-2 在跑，换权重的成本远低于换架构。

<!--SECTION:repro-->

## 7. 复现判断

- **Git 地址**：`https://github.com/metric-anything/metric-anything`（342 star / 24 fork，创建 2026-01-29，最后 push 2026-07-06）。项目页 `https://metric-anything.github.io/metric-anything-io/`。
- **是否开源**：**是，但只有推理侧。** 顶层仅 `LICENSE` / `README.md` / `assets/` / `models/`。`models/` 下两个学生目录：`student_depthmap/`（`infer.py`、`infer.sh`、`eval.py`、`eval.sh`、`app.py`、`depth2point.py`、`depth_model.py`、`network/`{`encoder.py`,`decoder.py`,`vit_factory.py`,`hubconf.py`,`dinov3/`}、`dataset/`、`example_images/`、`requirements.txt`）与 `student_pointmap/`（`infer.py`、`infer.sh`、`moge/`、`example_images/`、`requirements.txt`）。**两个 HF Space 在线 demo 也已上线**，可零成本试跑。
- **是否开源训练**：**`false`（训练码存在但未发布，是真实复现障碍）。** 判据分三层：
  1. **论文确实训练了网络**（不是 `n/a`）—— 7.2/7.3 写明 teacher 144 × H200 × 100k 步、学生 144 × H200 × 200k 步与 80 × H200 × 10k 步，含 warm-up、分层学习率、零初始化、DeepSpeed ZeRO-2 等完整配置。
  2. **仓库无任何自有训练脚本** —— 已探测 `train.py` / `train.sh` / `TRAIN.md` / `docs/train.md` / `models/student_depthmap/train.py` / `models/student_pointmap/train.py`，全部 404；两个学生目录的文件清单里只有 infer / eval / app。
  3. **README 的 Release plan 也没把训练码列入承诺** —— 只列了 checkpoints（3 项，已发布 2 项）与 "Inference scripts and demo"（**仍未勾选**，尽管实际已有 infer.py，说明该清单本身滞后）。**训练码不在任何 TODO 里。**
  另注：`student_pointmap/moge/` 是**继承自 MoGe-2 的代码**，即便其中含训练相关模块也不算本方法自有脚本（对照 skill 里 WinT3R 的 `croco/pretrain.py` 判例）。
- **代码可用性**：推理可用度较高。两个分支都有 `infer.py` + shell 封装 + 示例图，依赖清单朴素（`torch<2.5.0`、`torchvision`、`gradio`、`opencv-python`、`scipy`、`trimesh`、`huggingface_hub`），权重走 `from_pretrained` 自动拉。**已知坑两个**：(1) Student-DepthMap 的 `f_px` 不给就回退到图像宽度，度量精度会系统性偏（README 明写）；(2) DINOv3 骨干走 `torch.hub.load(source="local")` 且 `pretrained=False`，权重来自本文的 `.pt`，**因此不需要过 Meta 的门控下载**，但许可上仍受 DINOv3 条款约束。
- **权重可用性**：**两个学生已发布** —— `yjh001/metricanything_student_depthmap`（`student_depthmap.pt`，877M 参数）与 `yjh001/metricanything_student_pointmap`（`student_pointmap.pt`，326M）。**prompt-based teacher 未发布**（README 表格里标 `TBD: metricanything_teacher_pretrained`，Release plan 第 1 项未勾选）。**这是最要紧的缺口** —— 全文所有 prompt-based 结果（Tab. 1、Tab. 2、scaling 曲线）都无法验证。
- **数据可获得性**：底层数据集全部公开可下（约 40 个），但**聚合配方不公开** —— 逐数据集配比、去重规则、点云投影与标定处理脚本、PDSA/GMDR 的实现，均未随代码发布。**照论文文字重建这 20M 对的成本极高且结果不可比。**
- **预计环境成本**：
  - **仅推理**：单卡消费级 GPU 即可（PointMap 326M / VGA 29 ms；DepthMap 877M @ $1536^2$ ）。**几乎零成本**，先跑 HF Space 更快。
  - **微调路线（可行）**：复刻路径二 —— 从 MoGe-2 初始化、用伪标签训 10k 步，论文用了 80 × H200。**但前提是你有伪标签，而 teacher 未发布**，所以只能用已发布的学生模型自产伪标签，这已经不是复现而是新实验。
  - **完整复现（不可行）**：teacher 100k 步 + 学生 200k 步，各 144 × H200。**按 4.1 的推算，即便缩规模，低于 4M~8M 对数据量时这套范式打不过现有手工 prompt 方法**，所以「小规模验证一下」这条路论文自己已经否掉了。
- **最小复现路径**（务实版，1~2 天）：
  1. `pip install -r models/student_pointmap/requirements.txt`，跑 `infer.py --save_glb` 出点图，确认度量尺度肉眼合理。
  2. 复现 Tab. 7 的**内参恢复** —— 这是最容易独立验证的一项：用 `depth2point.py` / 点图 + 第 6 式的 Weiszfeld 求 $f^{*}$ ，在 ETH3D / iBims-1 上算 FOV 角误差，看能否接近 3.12° / 2.55°。它只需推理 + 一段闭式优化，无训练。
  3. 复现 Tab. 5/6 的单目几何（`eval.py` / `eval.sh` 已提供），核对 rank 1.88。
  4. 若步骤 2、3 对得上，再考虑用学生模型自产伪标签、微调自己场景的模型。
- **是否值得复现**：**值得跑推理与评测，不值得也无法复现训练。**
  - **值得的理由**：两个学生权重已开源、Apache-2.0 声明、推理便宜、且它在单目度量上的领先幅度足以直接替换现有管线里的深度模块（对已在用 MoGe-2 的场景尤其划算）。内参恢复与边界锐度两项可独立验证，验证成本极低。
  - **不值得的理由**：范式核心（teacher + 20M 数据配方 + 训练码）三缺三，「稀疏 prompt 能让度量深度 scaling」这个主张对外部研究者是**不可检验的**。想在这个方向上做研究，只能等 teacher 放出。
  - 建议 `reproduction` 保持 `none`，但把「跑通推理 + 验内参」列为低成本待办。

<!--SECTION:next-->

## 8. 后续动作

- [ ] 把本篇并入 `comparisons/3d-reconstruction/visual-geometry-foundation-models.md`，新增「单目度量分支」小节（与 MoGe-3 / FoundationGeo 同组）
- [ ] 在 `comparisons/3d-reconstruction/insights.md` §2 补一条限定：短板分「全局组织」与「单目度量网络能力」两支，本篇是后者的反例
