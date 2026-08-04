---
type: paper-analysis
title: "Zero-Shot DINOv3-Based Image Matching via Many-to-Many Association"
year: 2026
venue: "arXiv"
arxiv: "2604.23670"
paper_url: "https://arxiv.org/abs/2604.23670"
code: "https://github.com/LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching"
github: "https://github.com/LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching"
open_source: false
license: "MIT"
training_open_source: "false"
oss_last_checked: 2026-08-03  # 摘要称 "Code released at this https URL"，但仓库 git tree 仅 2 个 blob（LICENSE 1061 B + README 157 B），无任何代码文件
direction: [image-matching]
method_family: [zero-shot-matching, foundation-feature-matching]
tasks: [image-matching, relative-pose-estimation, cross-modal-matching]
datasets: [ScanNet-1500, MegaDepth-1500, NAVI-Multi, NAVI-Wild, METU-CC, METU-CS]
metrics: [Pose-AUC, precision]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [CUHK-Shenzhen]
key_idea: "不训练、直接用 DINOv3 特征做匹配：承认通用特征语义强但几何歧义大（最近邻常是错的几何对应），因此保留多对多关联并把估计写成极大似然推断，据此导出两阶段 LO-RANSAC，配合层选择与位置偏置校正形成零样本管线。"
supersedes: []
builds_on: [2025-dinov3]
prerequisites: [basics-3d-geometry#epipolar-geometry, basics-deep-learning#vit, basics-deep-learning#attention]
updated: 2026-08-03
---

# Zero-Shot DINOv3-Based Image Matching via Many-to-Many Association

<!--SECTION:prereq-->

## 前置知识

- [对极几何：两张图之间的硬约束](../../learning/basics-3d-geometry.md#epipolar-geometry) — 本文的残差函数 $f_\theta(x_i,y_j)$ 就是「点到对极线的距离」这类几何残差；论文 Fig. 3 的核心论点（**真参数下的 inlier 不一定是真对应**）正是因为一个错点也可能恰好落在对极线附近，这是 Assumption 2 的物理来源。
- [相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 待估参数 $\theta$ 是相对位姿 $(R,t)$，评测指标是 Pose AUC，需要理解内参归一化与「一个像素是唯一 3D 点的投影」这个 1-to-1 物理约束（全文所有结构性正则化都建立在它上面）。
- [Vision Transformer / ViT](../../learning/basics-deep-learning.md#vit) — 方法直接取冻结 DINOv3 **ViT-L/16** 的中间层输出；「16×16 patch 内所有像素共享同一表征」这一 ViT 结构事实，就是本文最本质局限（粒度天花板）的直接原因。
- [Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 本文的对照面是「注意力式匹配器」（SuperGlue / LightGlue 用 self+cross attention 做图内图间推理）；本文用手工 MKNN + GMS 替代它，读懂放弃了什么需要先懂注意力在匹配里干什么。
- [训练范式：监督 / 自监督 / 对比学习](../../learning/basics-deep-learning.md#training-paradigms) — DINOv3 是自监督通用特征，本文的整个立论（语义强、几何弱）依赖于「没有对应关系监督」这一训练来源。

> 补充说明：本文还重度依赖三个本仓库 `basics` 尚未成节的概念，暂在此就地交代，读者若不熟建议先补：
> **(1) RANSAC / LO-RANSAC** —— 随机采最小集、算假设、按内点打分、迭代到置信度足够；LO（locally optimized）指在打分提升时对当前最优解用放松阈值做一次局部重拟合。本文全部算法都是 LO-RANSAC 的变体。
> **(2) 最近邻匹配与 MNN 检验** —— 互为最近邻（mutual nearest neighbor）才算一对匹配，是 1-to-1 关联范式的标准实现；本文要打破的正是它。
> **(3) 极大似然估计（MLE）** —— 在参数化的概率模型下选使观测似然最大的参数。本文的理论贡献就是把「鲁棒打分函数」重写成一个显式似然，从而说明既有打分只是该似然的近似。

<!--SECTION:conclusion-->

## 结论先行

- **这是一篇方法论诚实、定位清晰的「零样本基线」论文，不是刷榜论文。** 它自己写明「We do not aim to close this gap between zero-shot and in-domain supervised intelligence」，并把自己定位成「less a competitor to specialized matchers than a foundation for building them」。全文价值在三点：揭示通用特征做几何匹配时的**歧义本质**、把多对多（m-to-m）关联下的估计**写成极大似然从而解释既有机制**、给出一把衡量「监督到底加了什么」的**标尺**。
- **核心洞见（理论）**：把 m-to-m 关联下的参数估计写成对「真实对应配置」的边缘化似然后，会发现既有的 Matching Cardinality Maximization（MCM，最大匹配基数）机制**只是这个难解似然的零阶近似**——即只保留 $\delta^0$ 项、并丢掉最大基数匹配的计数项。顺着同一个似然做「matching-one」松弛，可导出新机制 **HCM（Harmonic Consensus Maximization）**：单次评估复杂度从 $O(\lvert E\rvert + \lvert E_{in}\rvert\sqrt{\lvert V_{in}\rvert})$ 降到 $O(\lvert E\rvert)$，且对歧义假设的区分更细。这是全文最有价值的部分，它把一个此前靠启发式的打分放进了概率框架里。
- **核心证据（实证）**：Fig. 6 / Table III 的受控对比是全文最强因果证据——MNN(1-to-1) 与 HCM+MCM(m-to-m) 用**完全相同的 DINOv3 特征（layer 19、已去位置偏置）和完全相同的 SuperPoint 关键点**，只差关联范式，而 m-to-m 在**六个数据集、三个阈值上全部更好**，且越歧义增益越大：METU-CC 的 Pose AUC@5° 从 7.3 → 13.8（接近翻倍）。
- **但必须诚实读 Table I：本方法在任何单个基准的 AUC@5° 上都不是最好的**，MegaDepth 上被 ELoFTR 碾压（33.4 vs 66.1），ScanNet 上也低于 SP+LG（14.4 vs 19.2）。它唯一的第一名是 NAVI-Wild 的 AUC@20°（26.2 > ELoFTR 24.3）。**更关键的是 @5° 与 @20° 的系统性分裂**——本方法只在宽松阈值上有竞争力，严格阈值普遍落后。论文自己在 Limitations 给了原因：它只是**插值** DINOv3 特征，而 16×16 patch 内特征是均匀的，没有学习式 coarse-to-fine 细化。这个**粒度天花板**是全文最本质的局限。
- **代价与可用性**：Table II 显示单个 Intel i7-14700KF CPU 核上估计阶段 611–1195 ms/对（且不含 DINOv3 前向），**秒级/对，不是能上线的速度**；HCM 比 MCM 便宜 1.4–1.6×、Alg. 1 比 MCM 快 16–29% 都是相对量级上的改善，绝对量级仍与学习式匹配器差几个数量级（需注意 CPU 单核 vs GPU 的可比性问题，见 4.1）。**且摘要声称的开源实际不存在**：官方仓库 git tree 只有 2 个 blob（LICENSE + README），无任何代码——这是本仓库记录的**第五个 README-only 空壳仓库**。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

### 已确认的论文事实

- **问题定义**：监督式图像匹配器只在自己的训练分布内强（ScanNet 训室内、MegaDepth 训室外），跨分布就塌。视觉基础模型（DINO 系）提供了泛化的希望，但论文追问的是一个更尖锐的问题：**DINO 特征能否不做任何领域适配，直接拿来做几何匹配？**
- **通用特征的固有歧义（全文起点）**：DINOv3 特征「语义丰富但几何歧义」——**特征空间的最近邻常常不是正确的几何对应**。论文举的例子是猫的左耳和右耳在不同视角下会被错误关联；Fig. 1(a)(b) 用 PCA 前三主成分投到 RGB 可视化 DINOv3 特征（已做位置偏置校正），显示**真正的几何匹配（绿实线）往往并不取得最高余弦相似度**。
- **由此推出的方法论主张**：既然如此，传统的 **1-to-1 关联范式（MNN 检验）在部署 DINOv3 做几何匹配时就是不合适的**——它会在第一步就把真对应扔掉，后面的鲁棒估计器再强也救不回来。所以要**保留多对多关联**，用召回换精度，把精度问题推给后端鲁棒估计器解决。
- **输入 / 输出**：输入一对图像（RGB-RGB 或 RGB-thermal）→ SuperPoint 关键点 + 冻结 DINOv3 插值描述子 → m-to-m 关联图 → 两阶段 LO-RANSAC → 输出相对相机位姿。**全程无训练、无微调**。
- **目标场景**：论文自己明确不追求在成熟基准上打赢专用模型，而是要 (a) 找出零样本方法**退化更平缓**的两类困难设定（背景变化、RGB–热成像跨模态），(b) 证明 m-to-m 关联更适配语义型特征，(c) 验证两阶段 LO-RANSAC 的有效性。
- **与现有方法的差异**：OmniGlue 之类工作也用冻结基础模型（DINOv2）引导匹配，但**训练过程本身是领域相关的**，泛化只被部分缓解；本文是彻底不训练。与 Fredriksson 等人 [16]（放松最近邻检验以纳入更多候选）立场最近，本文在其上加了概率化解释与新机制。

### 我的理解 / 待验证

- 这篇论文真正在攻的不是「匹配精度」，而是**「通用特征的几何可用性」这个诊断问题**。它把「DINOv3 语义强几何弱」从定性观察（此前 [14, 45] 的 3D-awareness probing）推进到了一个可操作的结论：不是特征不能用，而是**取用特征的关联范式错了**。这个视角转换是论文最有传播价值的部分。
- 论文没有正面讨论一个我认为存在的替代解释：**Fig. 1 观察到的「最近邻不是真对应」有多少来自特征本身的语义歧义，有多少来自 patch 级插值引入的定位误差**？两者都会让最近邻偏离真对应，但补救方向完全不同（前者需要 m-to-m，后者需要细化）。论文的 5px 判定阈值（Appendix B）相对 16 像素 patch 来说是很严的，我倾向认为两个因素都有显著贡献，而论文的 Limitations 承认了后者存在但没做分离实验。这是我认为最值得追问的空白（推断，非论文结论）。

<!--SECTION:overview-->

## 2. 方法概览

- **核心想法**：承认 DINOv3 特征的语义本性，**不强求 1-to-1**。前端故意放宽到多对多以提高几何召回（代价是精度下降），后端用一个为 m-to-m 量身设计的两阶段 LO-RANSAC 把精度赚回来。整条链路零训练。
- **一句话 pipeline**：冻结 DINOv3 ViT-L/16 的第 19 层特征 → 位置偏置校正（投影到偏置子空间零空间，rank $s=200$ ）→ 在 SuperPoint 关键点处双线性插值 → progressive MKNN（ $K$ 从 1 递增到 5）取多候选 → m-to-m 版 GMS 空间一致性剪枝 → 按均匀性原则赋边缘概率 $p\_{i,j}$ → 两阶段 LO-RANSAC（Stage 1 用 HCM 廉价探索并蒸馏 top-$N\_c$ 候选，Stage 2 用 MCM 重排）→ 相对位姿。
- **三个层次的贡献叠加**：概率形式化（解释 MCM、导出 HCM）→ 算法（两阶段 LO-RANSAC）→ 管线工程（层选择、去偏、progressive MKNN）。论文自己列的是四条贡献，前两条属理论层。

<!--SECTION:arch-->

### 2.1 架构解析

![零样本 DINOv3 匹配管线总览：(a) 特征与关键点准备（DINOv3 中间层特征 → 位置偏置校正 → 在 SuperPoint 关键点处插值）；(b) 多对多关联（progressive MKNN → m-to-m GMS → 边缘概率赋值）；(c) 两阶段 m-to-m LO-RANSAC（Stage 1 用快速 HCM 做候选筛选并保留 top-N 模型，Stage 2 用 MCM 做局部细化与严格选择）。来源：arXiv 2604.23670 Fig. 2](../../assets/image-matching/2026-zeroshot-dinov3-match/arch.png)

按 Fig. 2 的三段划分逐段拆开：

**(a) 特征与关键点准备（Section V-A）**

- **骨干选择**：在 DINOv3 蒸馏家族中选 **ViT-L/16**，理由是「高效、广泛采用、性能接近 7B 教师模型」。注意 patch size = 16，这个数字后面会变成粒度天花板的来源。
- **为什么取中间层、怎么选到 layer 19（这是论文里容易被读漏的一段）**：DINOv3 原文的逐层分析显示 7B 模型的**几何对应质量在中后层达峰（约第 32 / 40 层）**，而非最后一层。本文照搬这个协议为 ViT-L/16 重新做：在 NAVI-Wild 上按相机角距分成 $[0°,40°)$、 $[40°,80°)$、 $[80°,120°)$ 三档，每档每个类别（36 类）抽 14 对，共 $500\times 3$ 对；用 MNN + 余弦相似度做关联，以「目标图中落在真值对应 5 像素内」判正确，双向对称检查取平均。**候选范围限定在第 16 层到最后一层（第 24 层）**。定选层的判据很讲究：**只看 $[0°,40°)$ 这一档**，理由是这一档「忠实反映语义关联质量、不受几何干扰」。结论是 **layer 19 + 偏置子空间 rank $s=200$** 最好。
- **为什么必须做位置偏置校正、它是什么**：DINOv3 特征里存在一个**稳定的位置偏置**（同一空间位置的特征带有与内容无关的共同成分），会污染几何匹配。本文用 INSID3 [10] 提出的**免训练**校正：把一张几乎没有语义内容的噪声图输入 DINOv3，对输出特征做 PCA 取 rank $s$ 的基，得到「位置偏置子空间」，再把真实图像特征**投影到该子空间的零空间**。候选 $s\in\{0,100,\dots,600\}$。这一步在消融里是**最关键的单个组件**（见 4.1）。
- **像素级描述子怎么来**：ViT 里同一 patch 内所有像素共享表征，所以在 SuperPoint 关键点处对 patch 特征做**双线性插值**。关键点上限 2048（沿用 LightGlue 协议），NMS 半径 4 像素。**注意：本文用 SuperPoint 只用它的 detector，descriptor 换成 DINOv3。**
- **公平性交代**：用于选层与去偏调参的图像对与第 VI 节做位姿评测的图像对**不重叠**。这点值得肯定，否则「零样本」的说法会被这一步的调参污染。

**(b) 多对多关联（Section V-B / V-C）**

- **progressive MKNN**：把 MNN 泛化为「接受 top-$K$ 互近邻」， $K$ 从 1 **渐进增加到 5**，直到关联总数触及上限 $\bar N = 2048$。称 $K=5$ 的版本为 M5NN。「渐进」是关键——不是无脑取 top-5，而是在关联预算内自适应放宽。
- **m-to-m 版 GMS**：原始 GMS [4] 靠「统计空间邻域内相似对应的**数量**」判真伪。多对多下这个计数会因重复边而虚高，所以本文把它替换为**邻域关联图的最大匹配基数**。这是个小而正确的适配：把「数边」换成「数满足 1-to-1 的边」。
- **边缘概率赋值**：Algorithm 1 需要每条边的边缘概率 $p_{i,j}$。监督匹配器一般由 optimal transport 层（Sinkhorn 或 dual-softmax）输出它，但那依赖端到端训练，零样本拿不到。本文的做法是**按均匀性原则**——通过 MKNN + GMS 的关联**不再用余弦相似度区分彼此**（式 (6)），理由正是 DINOv3 特征的语义本性使余弦值不可信。这是全文一处很有个性的设计决定：**主动放弃相似度信息**。

**(c) 两阶段 m-to-m LO-RANSAC（Algorithm 1）**

- **受约束最小采样（Sample 子程序）**：因为一个特征可能属于多条边，naive 采样会采出退化配置（同一右顶点被重复使用）。做法是随机排列左顶点，贪心给每个左顶点分配一个尚未用过的右顶点，最多重试 $A_{max}$ 次。
- **Stage 1（HCM 探索）**：每个最小集喂给 `Solve(·)`（可能返回多个根），每个根用 HCM 线性代价打分；批内最优 seed 插入容量 $N_c$ 的有界池 $\mathcal{C}$。**这里的局部优化只用于早停**（用细化后模型的内点率 $\rho$ 收紧自适应停止界 $T^*$ ），**不影响候选池内容**。
- **Stage 2（MCM 选择）**：池里 $N\_c$ 个 seed 各做一次局部优化，然后用 MCM 打分（即算最大匹配基数 $\lvert M^*\_\theta\rvert$ ），取基数最大者；**平局（在 m-to-m 下很常见）用 Stage 1 保留的 HCM 似然打破**。
- **一处很细的设计理由**：平局用的是**未细化 seed** 的 HCM 似然，因为它「与细化目标无关」；论文说在细化后的模型上重新算 HCM 会**稳定地降低精度**。这是典型的「避免用同一目标既优化又选择」的过拟合防范，值得记住。
- **局部优化的加权**：每次 LO 在放松阈值 $\tilde\epsilon$ 内收集内点重拟合 $\theta$，用鲁棒损失，并把边 $(x\_i,y\_j)$ 的权重设为 $1/d\_i + 1/d\_j$ （ $d\_i,d\_j$ 为该点在内点图中的度）。**度越高的点权重越低**——这是对 m-to-m 歧义的直接惩罚：一个点关联得越多，它越不可信。
- 单机制版本（Algorithm 2，附录 A）是去掉 seed 池与重排的朴素 m-to-m LO-RANSAC，消融里的 HCM / MCM 变体就是它的两个实例。

<!--SECTION:principle-->

### 2.2 核心原理

**(1) 为什么保留 m-to-m 是对的——Fig. 7 与 Fig. 5 的两级证据**

论文的论证链是「先证 1-to-1 不够，再证 m-to-m 补上」。

![NAVI-Wild 上 MNN 关联质量随 DINOv3 层号与去偏子空间 rank 的变化：左为 5px 阈值下的中位精度，右为中位正确关联数；三条线型对应三个相机角距档（实线 0°–40°、虚线 40°–80°、点划线 80°–120°），颜色对应偏置子空间 rank s=0…600。s=0（深色，未去偏）在所有层都明显更差；大视角档在任何层任何 rank 下正确关联数都远低于最小解算器需要的 5 个。来源：arXiv 2604.23670 Fig. 7（附录 B）](../../assets/image-matching/2026-zeroshot-dinov3-match/layer-selection.png)

Fig. 7 是选层/选 rank 的依据，但它同时给出了一个更重要的负面结论：**即使做了最优的层选择与去偏，1-to-1 的 MNN 关联在大视角变化下依然无法支撑有效估计**—— $[80°,120°)$ 档的中位正确关联数在图中几乎贴着 0，远低于相对位姿最小解算器需要的 5 个。也就是说，**问题不在「特征取得不够好」，而在关联范式本身有天花板**。这正是推出 m-to-m 的动机。

（读图提示： $s=0$ 的深色曲线代表**不做**位置偏置校正，它在两个子图的所有层上都明显低于任何 $s>0$ 的曲线——去偏的收益是全局性的、与层选择无关的。这与消融里「w/o debias 最伤」互为印证。）

Fig. 5（本文未配图，数值来自正文）接上第二级：progressive M5NN 相比 MNN 拿到明显更多正确对应，在 $[80°,120°)$ 档有 **59% 的图像对保住了最小解算器需要的 5 个正确关联，而监督匹配器只有 4–6%**。同时 Fig. 5 中列指出精度确实下降了，但「由两阶段 LO-RANSAC 妥善处理，GMS 剪枝部分抵消」。这就是完整的「以召回换精度、再由后端赎回精度」的论证闭环。

顺带，Fig. 5 还给了监督方法失效的机制性解释：LightGlue / ELoFTR 在 $[0°,40°)$ 内**明显更精确**，但视角大变化叠加背景变化后急剧退化；MASt3R 在 NAVI-Wild 上也吃力，**因为这些图像对拍的是不同场景**（3D grounding 的前提被破坏了）。

**(2) 极大似然形式化——本文的理论核心**

这是全文最有价值的推理，分四步：

- **第一步，两条假设**。Assumption 1 给「候选集里含真对应」的概率 $q_x^{(i)}, q_y^{(j)}$，它编码的是关键点重复率与视野重叠的先验（论文明确类比：监督匹配器的 dustbin 起的就是这个作用）。Assumption 2 给残差分布：真对应的残差 $\sim U(0,\epsilon)$，假对应 $\sim U(0,\delta\epsilon)$ 且 $\delta<1$。**$\delta$ 的含义是「假关联在真参数下伪装成 inlier 的难度」**，Fig. 3 给了它的物理图像——一个远离真对应的点可能因为恰好靠近对极线而被判为 inlier。
- **第二步，写出似然并发现它难解**。关联图 $G$ 的每个 graph matching $M\_\tau(G)$ 对应一种「真对应配置」 $\tau$，似然对 $\tau$ 边缘化。含 outlier 边的配置似然为 0；否则条件似然是 $(\epsilon/\delta)^{-\lvert E\rvert}(1/\delta)^{\lvert M\_\tau(G)\rvert}$ ——**基数越大似然越高**。难解有两个瓶颈：枚举有 graph matching 是指数级；给 $p\_\tau$ 注入先验本身就是难题。
- **第三步（关键洞见），MCM 是零阶近似**。把配置似然改写成以最大基数 $\lvert M^*\_{\hat\theta}\rvert$ 为基准、乘上 $\delta^{\lvert M^*\rvert - \lvert M\_\tau\rvert}$ 的形式（式 (3)）后，因为 $\delta \ll 1$，**只保留 $\delta^0$ 项**（即只保留达到最大基数的配置）就得到近似，取对数得 $\log(N^*\_{\hat\theta}) + \lvert M^*\_{\hat\theta}\rvert\log(1/\delta)$ （式 (4)）。其中 $N^*$ 是最大基数匹配的**个数**，枚举它太贵所以丢掉——**丢掉后剩下的就正好是 MCM**。这个推导一句话讲完：**MCM = 似然的零阶近似 + 再丢一个计数项**。它把一个此前纯启发式的打分函数放回了概率框架，也顺手指出了 MCM 丢失的信息在哪（那个被丢掉的 $\log N^*$ 项恰好携带了「有多少种同基数解释」的歧义度信息）。
- **第四步，顺着同一似然导出 HCM**。既然精确似然难解在于 1-to-1 约束把各个 $x\_i$ 耦合在一起（互相争抢同一个 $y\_j$ ），那就**单边松弛**这个约束：此时各 $x\_i$ 的似然独立，总似然是乘积，对每个 $x\_i$ 只需对隐变量 $\iota\_i$ （真对应是 $N\_i$ 中哪一个，或不在其中）边缘化，得到式 (5) 的 $\sum\_i \log(1 + C\_x^{(i)} w\_i(\theta))$。再对 $y\_j$ 一侧做同样推导并**相加**，就得到对称的 HCM。
- **HCM 与既有「matching-one」松弛 [20, 6] 的区别**：论文明确说自己胜在两点——推导来自新的似然分析（不是启发式），以及**从互补的两侧评估参数以保持对称性**（单边松弛会丢对称性与结构正则化，这正是 II 节批评「matching-one 视角」的地方）。

**(3) 似然如何按关联基数计算——Fig. 4 的玩具例子**

![似然计算的玩具例子：(a) 关联图（黑虚线为所有候选关联）；(b) 某假设 $\hat\theta$ 下的 inlier 边（橙线），勾选出达到最大基数的配置 $\tau^*=\{(x\_1,y\_2),(x\_2,y\_1),(x\_3,y\_3)\}$；(c) 另一个只含 2 条真关联的配置 $\tau=\{(x\_1,y\_2),(x\_2,y\_3)\}$。该关联图共有 10 种可能配置，不同基数的配置给出不同的条件似然。来源：arXiv 2604.23670 Fig. 4](../../assets/image-matching/2026-zeroshot-dinov3-match/likelihood-toy.png)

论文用这个 $3\times 3$ 的例子把式 (1)(2) 讲实：该关联图共 **10 种配置**——全错的 $\tau=\{\}$、达到最大基数的 $\tau^*$ （Fig. 4(b)），以及其余由 1 或 2 条关联组成的配置。有意思的是 **$\tau^*$ 的似然是 0**，因为它把一条 outlier 边 $(x_3,y_3)$ 当成真关联了；而 Fig. 4(c) 那个只含 2 条真关联的配置似然为 $(1/\epsilon)^2(\delta/\epsilon)^2$ （条件于 2 真 2 假）。

这个例子的教学价值在于：**它直接反驳了「基数越大越好」的朴素直觉**。最大基数配置可能因为包含 outlier 而似然归零，而这恰恰说明了 MCM（只看最大基数）作为零阶近似的粗糙之处，也说明了为什么需要 Stage 1 的 HCM 似然来做更细的区分与平局打破。

> 注：本图为 pdftotext 抽取下的多面板图，我核对了正文对 (a)(b)(c) 三面板的描述与图例文字（associations / inliers under a hypothesis / edges in a chosen configuration），面板语义一致；但「10 种配置」这一计数为正文文字陈述，图中未逐一画出。

**(4) 与前作在原理上的本质区别**

前作（SuperGlue / LightGlue / LoFTR 系）的路线是「**训练**一个网络，让它同时学会特征、图内图间推理、以及分配概率」。本文的路线是「**特征完全冻结、推理完全手工、把智能放进估计器的概率模型里**」。两者的分工点完全不同：前者把歧义消解交给注意力，后者交给鲁棒估计的似然。这也解释了为什么本文在 OOD 上更稳（不依赖学到的先验）而在 in-domain 上更弱（没有学到的先验）。

<!--SECTION:formula-->

### 2.3 关键公式解析

**公式 (0)：作为出发点的 Consensus Maximization（CM）与 MCM**

$$\max_{\theta} \sum_{(i,j)} \mathbf{1}\{f_\theta(x_i, y_j) < \epsilon\} \qquad \text{(CM)}$$

$$\max_{\theta} \lvert M^*_\theta \rvert \qquad \text{(MCM)}$$

- 符号： $\theta \in \mathbb{R}^d$ 待估参数（本文即相对位姿）； $f\_\theta(x\_i,y\_j)$ 问题相关的**残差函数**，在真参数 $\theta^o$ 下对正确关联保证低于阈值 $\epsilon$、对错误关联则很可能超过； $\mathbf{1}\{\cdot\}$ 指示函数； $G:(V,E)$ 是**关联图**， $V=S\cup T$ 两侧顶点分别是 $x\_i$ 与 $y\_j$， $E$ 中每条边是一个候选关联； $G\_{\hat\theta}:(V\_{in},E\_{in})$ 是某假设 $\hat\theta$ 下由 inlier 边诱导的**内点图**； $M(G\_\theta)\subseteq E\_{in}$ 是一个 **graph matching**（互不共享顶点的边集，即满足 1-to-1 约束）； $M^*\_\theta$ 是内点图中基数最大的那个 matching。
- 作用：CM 是 1-to-1 下的标准 RANSAC 打分，评估一个假设花 $O(N)$。但在 m-to-m 下 CM **不够用**——它忽略了「每个数据在现实中最多对应一个数据」这一根本约束，多条重复边会把内点数刷高。MCM 用最大匹配基数替代内点数，因为 $\lvert M^*_{\hat\theta}\rvert$ 给出了「与 $\hat\theta$ 相容的真关联数量的**上界**」。代价是要跑 Hopcroft–Karp 求最大匹配。

**公式 (1)(2)：难解的精确似然**

$$l(\hat\theta) = \sum_{M_\tau(G)} p_\tau \cdot l\!\left(\hat\theta \mid M_\tau(G)\right) \;=\; \sum_{M_\tau(G_{\hat\theta})} p_\tau \cdot \left(\frac{\epsilon}{\delta}\right)^{-\lvert E \rvert} \left(\frac{1}{\delta}\right)^{\lvert M_\tau(G_{\hat\theta})\rvert}$$

- 符号： $\tau$ 一种「真实关联配置」，与一个 graph matching $M\_\tau(G)$ 一一对应； $p\_\tau$ 配置的先验概率； $l(\hat\theta\mid M\_\tau(G))$ 条件似然（由 Assumption 2 的均匀分布算出）； $\epsilon$ 为 inlier 阈值； $\delta<1$ 是 **inlier-unlikeness**，刻画假关联在真参数下伪装成 inlier 的概率折扣； $\lvert E\rvert$ 关联总数； $\lvert M\_\tau(\cdot)\rvert$ 该配置的基数（真关联条数）。
- 作用：这是全文的理论支点。第一个等号是对配置边缘化；第二个等号用了两个化简——**含 outlier 边的配置条件似然恒为 0**（所以求和从 $G$ 缩到内点图 $G\_{\hat\theta}$ ），以及无 outlier 时条件似然写成 $(\epsilon/\delta)^{-\lvert E\rvert}(1/\delta)^{\lvert M\_\tau\rvert}$。注意指数上 $\lvert M\_\tau\rvert$ 越大似然越大，这解释了「为什么基数是个合理的打分基础」；但求和是对指数多个 matching 的，加上 $p\_\tau$ 难以注入先验，导致 $\arg\max\_\theta l(\theta)$ 计算上不可行。

**公式 (3)(4)：MCM 是零阶近似（本文最关键的一步推导）**

$$p_\tau \cdot \left(\frac{\epsilon}{\delta}\right)^{-\lvert E\rvert}\left(\frac{1}{\delta}\right)^{\lvert M^*_{\hat\theta}\rvert} \delta^{\,\lvert M^*_{\hat\theta}\rvert - \lvert M_\tau(G_{\hat\theta})\rvert} \;\Longrightarrow\; \log\!\left(N^*_{\hat\theta}\right) + \lvert M^*_{\hat\theta}\rvert \log\!\left(\frac{1}{\delta}\right)$$

- 符号： $M^*\_{\hat\theta}$ 内点图中最大基数 matching； $N^*\_{\hat\theta}$ 内点图中**达到最大基数的 matching 的个数**；其余同上。
- 作用：左式把每个配置的似然重写成「以最大基数为基准 × $\delta$ 的基数亏损次幂」。由于 $\delta\ll 1$ （默认 0.01），亏损一条就衰减两个数量级，因此**只保留 $\delta^0$ 的项**（即恰好达到最大基数的那些配置）即为良好近似；在均匀先验 $p\_\tau$ 下这些项共 $N^*\_{\hat\theta}$ 个，取对数扣掉公共常数即得右式。最后一步：**枚举所有最大基数 matching 以求 $N^*$ 太贵，把 $\log N^*$ 丢掉，剩下的 $\lvert M^*\_{\hat\theta}\rvert$ 就正好是 MCM**。这就是「MCM 只是零阶近似」的完整含义。被丢掉的 $\log N^*$ 项其实携带了歧义度信息（同基数的解释方式越多说明关联越歧义），这也是 MCM 在 m-to-m 下频繁平局的根源，进而解释了 Algorithm 1 为什么必须用 HCM 似然来打破平局。

**公式 (5)/(HCM)：Harmonic Consensus Maximization**

$$\max_{\theta}\ \sum_{i} \log\!\left(1 + C_x^{(i)} w_i(\theta)\right) + \sum_{j} \log\!\left(1 + C_y^{(j)} w_j(\theta)\right)$$

其中

$$C_x^{(i)} = \frac{q_x^{(i)}}{1 - q_x^{(i)}}\cdot\frac{1}{\delta}, \qquad w_i(\hat\theta) = \frac{1}{q_x^{(i)}} \sum_{j \in N_i} \mathbf{1}\{f_{i,j} < \epsilon\}\, p_{i,j}$$

- 符号： $N\_i$ 为 $x\_i$ 的候选匹配下标集， $\{y\_j \mid j\in N\_i\}$ 是它的候选数据； $q\_x^{(i)}$ 即 Assumption 1 中「 $x\_i$ 的候选集含真对应」的概率； $\delta$ 同上； $p\_{i,j}$ 为边 $(x\_i,y\_j)$ 的**边缘概率**； $f\_{i,j}$ 是 $f\_{\hat\theta}(x\_i,y\_j)$ 的简写； $w\_i$ 是 $x\_i$ 的 inlier 关联的**加权和**（按 $q\_x^{(i)}$ 归一化）； $C\_y^{(j)}$ 与 $w\_j$ 是 $y\_j$ 一侧的对称量。
- 作用与推导要点：对每个 $x\_i$ 引入隐变量 $\iota\_i$ （ $\iota\_i = 0$ 表示真对应不在候选集内， $\iota\_i = j$ 表示 $y\_j$ 是真对应），对它边缘化后单边似然写成 $(1-q\_x^{(i)})(\delta/\epsilon)^{\lvert N\_i\rvert}[1 + C\_x^{(i)} w\_i(\hat\theta)]$，取对数扣常数即得式 (5)。**$C\_x^{(i)}$ 有明确统计含义**：在「 $x\_i$ 的所有关联都是 inlier」这一特例下，它等于假设 $H\_0:\iota\_i\in N\_i$ 与 $H\_1:\iota\_i=0$ 的**似然比** $l\_{\hat\theta}(H\_0)/l\_{\hat\theta}(H\_1)$，因此 **$C\_x^{(i)}$ 越大表示设定越不歧义**。把 $y\_j$ 一侧的对称项加上就得到 HCM，这个对称性是它相对既有单边 matching-one 松弛的改进点。 $\log(1+\cdot)$ 这个饱和形式是关键：权重小时近似线性求和（≈ 加权内点计数），权重大时饱和（≈ 计数被匹配的数据个数），从而在两个极端之间连续插值，这是「更细粒度区分歧义假设」的数学来源。

**公式：复杂度对比**

$$O(\lvert E\rvert)\quad \text{vs.}\quad O\!\left(\lvert E\rvert + \lvert E_{in}\rvert\sqrt{\lvert V_{in}\rvert}\right)$$

- 符号：左为 HCM、右为 MCM 的单次假设评估复杂度； $\lvert E\rvert$ 关联（边）总数， $\lvert E\_{in}\rvert$ 与 $\lvert V\_{in}\rvert$ 是内点图的边数与顶点数。
- 作用：两者都要先花 $O(\lvert E\rvert)$ 算残差找 inlier。差别在第二项——MCM 还要用 Hopcroft–Karp [17] 求最大基数匹配，代价 $O(\lvert E_{in}\rvert\sqrt{\lvert V_{in}\rvert})$；HCM 只需在 inlier 上做一遍加权求和，**没有第二项**。这个理论差距在 Table II 上被实测证实：HCM 每次评估比 MCM 便宜 **1.4–1.6×**（MegaDepth 上 5.5 vs 8.7 µs），论文明确说这与复杂度分析一致。注意实测比值远小于渐进分析可能暗示的差距，说明常数项与 $\lvert E\rvert$ 项占了相当比重。

**公式：位姿误差度量**

$$e = \max\left\{ \angle(\hat t, t^o),\ \arccos\!\left(\frac{1}{2}\operatorname{tr}(\hat R^{\top} R^o) - \frac{1}{2}\right) \right\}$$

- 符号： $\hat t$ 与 $\hat R$ 是估计的平移方向与旋转； $t^o$ 与 $R^o$ 是真值； $\angle(\hat t, t^o)$ 为两个平移**方向**的夹角（单目相对位姿下平移只有方向、无尺度）； $\arccos(\cdot)$ 项是旋转误差的标准测地角公式（由 $\operatorname{tr}(R)=1+2\cos\vartheta$ 反解 $\vartheta$ ）。
- 作用：**取平移与旋转误差中较大者**作为该图像对的位姿误差，再统计误差-召回曲线在 5°/10°/20° 处的 AUC 得到 Pose AUC。取 max 意味着这是个**保守**指标：旋转对了但平移方向偏了同样算失败。理解这点对读 4.1 的 @5°/@20° 分裂很重要——@5° 要求两个量**同时**精确到 5° 以内，而这正是 patch 级粒度最吃亏的地方。1-to-1 baseline 用 PoseLib [22] 的 LO-RANSAC，m-to-m 方法用 Algorithm 1，**阈值 1px、min/max iters $10^3/10^5$、置信度 0.9999 对所有方法与数据集统一**。

<!--SECTION:training-->

### 2.4 训练与推理细节

**训练目标 / 损失函数：无。** 本方法**完全免训练**（training-free / zero-shot），没有任何损失函数、没有梯度更新、没有可学习参数。DINOv3 ViT-L/16 权重完全冻结，SuperPoint 用官方预训练权重。因此本节实际上是「推理流程 + 全部超参」的清单。

**「免训练」意味着什么被省掉了（理解全文得失的关键）**：论文在 Limitations 里自己列了两项——

1. **没有学习式 coarse-to-fine 细化**。ELoFTR / MASt3R / XoFTR 都带训练出来的细化模块，能把 coarse 匹配精修到亚像素；本文只能**插值** DINOv3 特征，而 16×16 patch 内特征是均匀的。这直接导致严格阈值下的精度天花板。
2. **没有注意力式的图内 / 图间推理**。SuperGlue / LightGlue 用 self + cross attention 聚合上下文来消歧；本文用**手工设计的 MKNN 检验 + GMS 剪枝**替代。

此外还有一项论文没单独列但同样重要的：**拿不到学习式的概率分配**。监督匹配器的 optimal transport / dual-softmax 层天然输出 $p_{i,j}$，本文只能按均匀性原则手工赋值（式 (6)），主动放弃了余弦相似度携带的信息。

**推理流程（逐步）**

1. RGB 图像长边 resize 到 1024；热成像数据集**保持原始 $640\times 512$**（因分辨率低、视场窄）。
2. SuperPoint 检测关键点：NMS 半径 4 px，最多 **2048** 点/图。
3. 冻结的 DINOv3 ViT-L/16 前向，取**第 19 层**输出。
4. 位置偏置校正：投影到 rank $s=200$ 的位置偏置子空间的零空间。
5. 在关键点位置双线性插值得到像素级描述子。
6. progressive MKNN： $K$ 由 1 递增至 5，直到关联数达上界 $\bar N = 2048$。
7. m-to-m GMS 剪枝（用邻域最大匹配基数替代邻域计数）。
8. 按式 (6) 赋边缘概率 $p_{i,j} = \frac{q}{2\lvert N_i\rvert} + \frac{q}{2\lvert N_j\rvert}$。
9. Algorithm 1：Stage 1 用 HCM 探索并维护 top-$N_c$ 池，Stage 2 对池内各 seed 局部优化后用 MCM 打分、按基数选优、平局用 Stage 1 的 HCM 似然打破，最后以标称阈值 $\epsilon$ 再细化一次。

**全部超参（论文明确给出的）**

| 超参 | 取值 | 说明 |
|---|---|---|
| DINOv3 层号 | **19**（ViT-L/16 共 24 层） | 在 NAVI-Wild 的 0°–40° 档按 MNN 关联质量选出（附录 B），候选范围 16–24 层 |
| 位置偏置子空间 rank | **200** | 候选 0/100/…/600；rank 0 即不去偏 |
| 关键点数上限 | 2048 / 图 | 沿用 LightGlue 协议；NMS 半径 4 px |
| MKNN 的 K | 1→5（渐进） | 达到关联上界即停 |
| 关联数上界 | 2048 | 但**评测时各方法统一只取 top 1024 关联**，Table II 的计时也以 1024 为上限 |
| LO-RANSAC 阈值 | **1 px** | 所有方法、所有数据集统一 |
| min / max 迭代 | $10^3$ / $10^5$ | 同上统一 |
| 置信度 | **0.9999** | 用于自适应停止界 $T^*=\lceil \log(1-\eta)/\log(1-\rho^m)\rceil$ |
| 参考边缘概率 q | **0.3** | Assumption 1 中 $q\_x^{(i)}$ 与 $q\_y^{(j)}$ 的参考值；敏感性扫描 0.05–0.9 |
| inlier-unlikeness δ | **0.01** | Assumption 2 参数；敏感性扫描 0.001–0.3 |
| 输入分辨率 | RGB 长边 1024；thermal 保持 $640\times 512$ | — |
| LO 边权 | $1/d\_i + 1/d\_j$ | $d\_i$ 与 $d\_j$ 为内点图中的度，抑制高歧义点 |

**q 与 δ 的敏感性（附录 D-C，很值得记的一段分析）**：两者只通过乘积 $C\_x^{(i)}w\_i$ 与 $C\_y^{(j)}w\_j$ 进入打分，而这些量**只随单一系数 $\frac{q}{(1-q)\delta}$ 缩放**。该系数小则 $\log(1+Cw)$ 退化为 inlier 权重的线性和，大则饱和为「计数被匹配的数据个数」。两个扫描网格合起来让该系数变化近**三个数量级**，而 **Algorithm 1 的 Pose AUC 在所有阈值、所有六个数据集上随 q 变化不超过 0.8 点、随 δ 不超过 0.9 点**，且在 234 个网格点中有 **229 个不低于**与参数无关的 MCM 实例（最差 −0.2）。单机制 HCM 则敏感得多（随 q 漂移最多 3.7 点、随 δ 最多 3.6 点，在 MegaDepth 上单调）。**含义**：两阶段设计不只提速提精度，还顺带把超参敏感性吸收掉了——因为最终选择由参数无关的 MCM 做，HCM 只负责筛选候选池。这是 Algorithm 1 一个论文没大声强调但很实用的好处。

**未交代 / 待核的实现细节**

- 候选池容量 $N\_c$、以及 $T\_{min}$ / $T\_{max}$ / $A\_{max}$ 的具体数值，正文与附录均未给出（待核，可能在代码里——但代码没放）。
- Table II 只报了**估计阶段**的 CPU 耗时，**DINOv3 ViT-L/16 前向 + SuperPoint 检测的耗时未报告**，因此端到端延迟比表中数字更大（推断）。
- 论文未说明 GMS 的网格划分参数，也未明说 `Solve(·)` 用的是哪个最小解算器；从 PoseLib 依赖与正文「5 correspondences a relative pose minimal solver requires」推测是 5 点法（即 $m=5$，此为推断）。

<!--SECTION:contrib-->

## 3. 关键贡献

论文自列四条，我按「理论 / 算法 / 实证 / 工程」重排并标注各自的可信度。

**理论层**

1. **统一的概率形式化（最有价值的一条）**。把 m-to-m 关联下的一般参数估计写成极大似然问题，建立在两条假设上（Assumption 1 关于候选集含真对应的概率、Assumption 2 关于真/假关联的残差分布），这两条是对 1-to-1 下 CM 机制的概率证明 [2] 的自然扩展。**由此证明既有的 MCM 机制只是这个难解似然的零阶近似**——这是把一个启发式打分函数「解释掉」的工作，其价值不依赖于任何基准数字，也是本文最可能被后续引用的部分。
2. **导出新的鲁棒机制 HCM**。顺着同一似然做双边 matching-one 松弛，得到单次评估 $O(\lvert E\rvert)$ （vs MCM 的 $O(\lvert E\rvert + \lvert E_{in}\rvert\sqrt{\lvert V_{in}\rvert})$ ）、且对歧义假设区分更细的机制。相对既有单边松弛 [20, 6] 的差异化在于**推导来自似然而非启发式**、且**保持左右对称**。

**算法层**

3. **两阶段 m-to-m LO-RANSAC（Algorithm 1）**。用 HCM 廉价地大范围探索、蒸馏出 top-$N_c$ 候选，再用结构忠实但昂贵的 MCM 重排。两个细节是真正的手艺：**受约束最小采样**（避免 m-to-m 下的退化采样）、以及**用未细化 seed 的 HCM 似然打破 MCM 平局**（平局在 m-to-m 下很常见；用未细化的分数是为了与细化目标解耦）。附带收益是把 HCM 的超参敏感性吸收掉了（见 2.4）。
4. **机制本身是可复用的**。HCM 与 Algorithm 1 是对通用参数 $\theta$ 与残差 $f_\theta$ 形式化的，论文明确指出可迁移到其他 m-to-m 估计问题（点云配准、场景压缩下的定位等 [6, 8, 20]），也**可以与监督前端组合**——后者的概率分配层正好提供 HCM 所需的边缘概率。我认为这条比论文自己给的位姿数字更有前景：HCM 可以当成一个即插即用的 RANSAC 打分器。

**实证层**

5. **六数据集的跨分布评测设计**。覆盖室内（ScanNet-1500）、室外（MegaDepth-1500）、物体中心（NAVI-Multi / NAVI-Wild）、跨模态（METU-CC / METU-CS）。设计上的讲究在于 **NAVI-Multi vs NAVI-Wild 是一组受控对照**：同样的物体类别，只差背景 / 光照 / 相机型号是否变化，因此能把「背景变化」这个变量单独隔离出来。
6. **两个高质量的因果对照**。(a) **关联范式隔离**：MNN vs HCM+MCM 用完全相同的特征与关键点，只差 1-to-1 / m-to-m；(b) **描述子替换（SuperPoint 归因对照）**：把 DINOv3 描述子换成 SuperPoint 描述子而保持关键点、m-to-m 关联、估计器全部不变，从而把泛化性归因到特征而非管线。第二个对照尤其重要——它防止了「我的鲁棒机制带来了泛化」这种常见的过度归因。

**工程层**

7. **零样本管线的三个具体工程发现**：ViT-L/16 的最佳几何匹配层是 **layer 19**（非最后层，与 DINOv3 原文 7B 模型中后层达峰的结论一致）；**位置偏置校正是必需的**（消融中最关键单项）；**progressive MKNN** 在关联预算内自适应放宽 $K$。这些是可直接被后续工作复用的经验值。

<!--SECTION:experiments-->

## 4. 实验与证据

| 维度 | 内容 |
|---|---|
| 数据集 | 六个测试集：**ScanNet-1500**（室内，SuperGlue 采样，视角变化 + 弱纹理）、**MegaDepth-1500**（室外，LoFTR 从 Sacre Coeur / St. Peter's Square 采样，大视角变化 + 重复纹理）、**NAVI-Multi**（物体中心，固定场景与相机）、**NAVI-Wild**（物体中心，背景 / 光照 / 相机型号多变；两个 NAVI 集共享 36 个物体类别，每类约 42 对，三个角距档各 14 对，由作者自行下采样）、**METU-CC**（RGB-热成像，1382 对，同天气 Cloudy-Cloudy）、**METU-CS**（RGB-热成像，1208 对，跨天气 Cloudy-Sunny；两个 METU 集来自 XoFTR，6 个户外场景） |
| Baseline | **SP**（SuperPoint，经典描述子管线代表）、**SP+LG**（LightGlue，与本方法**共用同一组 SuperPoint 关键点与描述子**）、**ELoFTR**（detector-free 半稠密）、**OmniGlue**（集成冻结 DINOv2 的泛化型匹配器，同样共用 SuperPoint 关键点）、**MASt3R**（3D grounding）、**XoFTR**（RGB-热成像跨模态专家，在 METU 上是 in-distribution，仅作专家参考、**被排除出加粗/下划线排名**） |
| 指标 | **Pose AUC@5°/10°/20°**，误差取平移方向误差与旋转测地误差的较大者；关联质量另用 5px 阈值下的正确关联数 / 精度 / 「≥5 正确关联的图像对比例」；效率用 ms/对 与 µs/次评估 |
| 主要结果（Table I） | 本方法在**任何单个基准的 AUC@5° 上都不是最好的**；唯一的第一名是 **NAVI-Wild AUC@20° = 26.2**（超过 ELoFTR 24.3）；METU-CC 的 45.5 是除 in-domain XoFTR 外最高。跨分布退化幅度对比（NAVI-Multi → NAVI-Wild 的 AUC@20°）：MASt3R **−72%**（58.1→16.1）、ELoFTR **−36%**、本方法**仅 −26%**。METU 上本方法**在所有阈值上领先所有 RGB-trained baseline，唯一例外是 METU-CS 的 AUC@5°**（6.3 vs ELoFTR 7.9） |
| 效率（Table II，单 Intel i7-14700KF CPU 核，关联数上限 1024） | 每对耗时：MCM 866–1563 ms、HCM 582–1205 ms、H+M(Alg.1) 611–1195 ms；每次评估打分成本：MCM 6.3–8.7 µs、HCM 4.3–5.5 µs。**HCM 比 MCM 便宜 1.4–1.6×；Alg. 1 端到端比 MCM 实例快 16–29%，且在 HCM 实例的 5% 以内** |
| 消融（Fig. 6 + Fig. 8，精确值在 Table III） | 关联范式：MNN(1-to-1) vs HCM+MCM(m-to-m) 在**六个数据集、三个阈值上全部** m-to-m 更优，METU-CC AUC@5° 7.3→13.8。机制：HCM 单用 / MCM 单用 / 两阶段组合，**组合在全部 6×3 = 18 个格子上匹配或超过两个单机制变体**。管线：**w/o debias 最伤**（ScanNet AUC@5° 14.4→6.2、METU-CC 13.8→6.3，约腰斩）；**layer 24 每一列都掉**（ScanNet 14.4→9.6、NAVI-Multi 11.5→5.9）；**w/o GMS 影响小且不一致**（METU-CS +1.1 但 NAVI-Wild −0.2，符号按 AUC@5° 读）。描述子：SP descriptor 在 MegaDepth 上**反超**（44.9 vs 33.4）但在 OOD 上崩塌（NAVI-Wild 2.3 vs 5.8；METU-CC **0.3 vs 13.8，46× 差距**） |
| 超参敏感性（Fig. 9 / Fig. 10） | Alg. 1 随 $q\in[0.05,0.9]$ 变化 < 0.8 点、随 $\delta\in[0.001,0.3]$ 变化 < 0.9 点，234 个网格点中 229 个不低于 MCM 实例；单机制 HCM 漂移可达 3.7 / 3.6 点 |
| 失败案例 | 论文未单列失败案例小节。可从数据反推：**严格阈值下系统性落后**（所有数据集的 AUC@5°）、MegaDepth 这类纹理丰富的 in-domain 场景被局部描述子完胜、NAVI-Multi 上不如 MASt3R（11.5 vs 18.7 @5°，因 MASt3R 训练配方含物体中心数据） |

**关键结果图（关联范式与鲁棒机制的受控对比）**

![关联范式与鲁棒机制对比：在完全相同的 DINOv3 特征（layer 19、已去位置偏置）与相同关键点上，比较 MNN(1-to-1)、HCM 单机制、MCM 单机制、HCM+MCM 两阶段（即 Table I 的 Ours）。每根柱由深到浅嵌套 Pose AUC@5°/10°/20°，横轴为六个测试集。m-to-m 在每个数据集上都优于 1-to-1，且在越歧义的设定上增益越大。来源：arXiv 2604.23670 Fig. 6（精确数值见 Table III）](../../assets/image-matching/2026-zeroshot-dinov3-match/association-comparison.png)

> 图注核对说明：我核对了图例（MNN (1-to-1) / HCM+MCM (ours) / HCM / MCM，右侧 AUC@5°/10°/20° 由深到浅嵌套）与正文对 Fig. 6 的描述，语义一致。柱高的具体读数我不从图上目测，全部采用附录 D Table III 的精确值（本节所引数字均来自 Table III 文本行，非读图）。

<!--SECTION:performance-->

### 4.1 效果与性能解析

**(1) Table I 该怎么读：不是「比 SOTA 差」，而是「退化斜率更平」**

直接按列看 AUC@5° 会得出「这方法处处不如人」的结论，而这个读法是错的——但反过来说它**也不能被当成 SOTA 论文来夸**。正确的读法是看**同一方法在分布内外的落差**：

- 从 NAVI-Multi（固定场景）到 NAVI-Wild（背景 / 光照 / 相机变化），同样的物体类别，AUC@20° 的跌幅是 MASt3R **−72%**、ELoFTR **−36%**、本方法 **−26%**。MASt3R 塌得最惨很有解释力：它靠 3D grounding，而 NAVI-Wild 的图像对**拍的是不同场景**，3D 一致性的前提直接被破坏。
- 到了 RGB–热成像的 METU，模态位移在**每个 RGB-trained 匹配器的训练分布之外**。SuperPoint 匹配基本失效（AUC@20° ≤ 0.3，**近乎不工作**），而本方法在所有阈值上领先所有 RGB-trained baseline（唯一例外 METU-CS 的 @5°）。这说明 DINOv3 的高层语义**跨越 RGB-热成像边界的能力远好于这些匹配器依赖的低层视觉线索**。
- 但同时要老实承认：本方法拿到的**唯一一个真正第一名只有 NAVI-Wild 的 AUC@20°（26.2）**。METU-CC 的 45.5 虽然是 RGB-trained 里最高，但离 in-domain 的 XoFTR（61.3）还差 15.8 点。论文自己把这个差距解读为「衡量监督加了什么的标尺」，这个定位是诚实的，但也意味着**它在任何实际任务上都不是当下的最优选择**。

**(2) AUC@5° 与 @20° 的系统性分裂 → 粒度天花板（全文最本质的局限）**

这是我认为读这篇论文最不该漏的一点。把本方法与 ELoFTR 在 NAVI-Wild 上并排：

| 阈值 | Ours | ELoFTR | 谁赢 |
|---|---|---|---|
| AUC@5° | 5.8 | **7.4** | ELoFTR |
| AUC@10° | 14.9 | **16.1** | ELoFTR |
| AUC@20° | **26.2** | 24.3 | Ours |

即使在本方法**最擅长**的数据集上，也只有到 @20° 才反超。METU-CS 更极端：@5° 落后 ELoFTR（6.3 vs 7.9），@20° 大幅领先（38.2 vs 29.1）。论文自己给了机制解释，而且说得很清楚：**监督匹配器配有学习式的 coarse-to-fine 细化模块，而本方法只是插值 DINOv3 特征，这些特征在单个 16×16 patch 内是均匀的**。

我把这个后果说得更直白些：位姿误差取平移与旋转误差的**较大者**，@5° 要求两者同时精确到 5° 内，这对定位精度的要求最终会传导到匹配点的亚像素精度上。而一个 16×16 patch 内特征均匀，意味着插值出的描述子在 patch 内几乎没有位置区分度——**本方法能把匹配定位到「哪个 patch」，但很难定位到「patch 内的哪个像素」**。这个天花板不是调参能突破的，它是「冻结 patch 级特征 + 无细化模块」的结构性后果。因此本方法的正确工程读法是：**它能在别人完全失效的地方给出一个大致正确的位姿，但给不出高精度位姿**。这一点决定了它当下更适合当粗定位 / 初始化 / 兜底，而不是主匹配器（推断，论文未做此工程定位）。

**(3) m-to-m 的因果证据：Fig. 6 的受控对比（全文最强的一条）**

绝大多数匹配论文的消融都混杂了特征与机制两个变量，本文这一组没有：**MNN 与 HCM+MCM 用完全相同的 DINOv3 特征（layer 19、已去偏）和完全相同的 SuperPoint 关键点，唯一差别是 1-to-1 还是 m-to-m 关联**。结果（Table III）：

| 变体 | ScanNet | MegaDepth | NAVI-Multi | NAVI-Wild | METU-CC | METU-CS |
|---|---|---|---|---|---|---|
| MNN (1-to-1) @5° | 10.6 | 32.3 | 9.9 | 4.4 | 7.3 | 4.1 |
| HCM+MCM (m-to-m) @5° | **14.4** | **33.4** | **11.5** | **5.8** | **13.8** | **6.3** |

**六个数据集、三个阈值，18/18 全胜**，而且增益幅度与「设定有多歧义」高度相关：MegaDepth（纹理丰富、歧义小）只 +1.1，而 **METU-CC（跨模态、歧义大）从 7.3 → 13.8，接近翻倍**；METU-CS 4.1 → 6.3（+54%）、ScanNet 10.6 → 14.4（+36%，弱纹理室内也是歧义大的设定）。

这个梯度本身就是论证：**歧义越大，1-to-1 丢掉真对应的概率越高，保留 top-K 候选的收益越大**。它与 Fig. 5 的观察严格互证——Fig. 5 说 1-to-1 在大视角档下正确关联数掉到最小解算器需求以下（ $[80°,120°)$ 档只有 4–6% 的图像对能凑到 5 个正确关联，而 progressive M5NN 有 **59%**），Fig. 6 说把这些被丢掉的候选留住确实能变成位姿精度。**METU-CC 那个近乎翻倍的数字，是「关联范式而非特征质量才是瓶颈」这一论点最直接的量化。**

**(4) 两阶段互补的非单调现象（最能说明设计不是拼凑的一处）**

一般人会预期「组合两个机制 = 取两者中较好者」，但 MegaDepth AUC@5° 上出现了更有意思的模式：

| 机制 | MegaDepth AUC@5° |
|---|---|
| HCM 单用 | 28.1 |
| MCM 单用 | 32.5 |
| **HCM+MCM 两阶段** | **33.4** |

HCM 单用**低于** MCM 单用（28.1 < 32.5，因为它松弛了 1-to-1 正则性），但**用 MCM 对 HCM 的候选做重排后回到 33.4，超过了两个单机制变体**。这是真正的互补而非「取好的那个」：HCM 的价值不在最终选择的准确性，而在**它能廉价地把好候选捞进池子**（探索广度）；MCM 的价值在**结构忠实的最终裁决**（选择精度）。两者的失败模式恰好错位。

更完整地看 Table III：组合在 **6 个数据集 × 3 个阈值 = 18 个格子上全部匹配或超过**两个单机制变体，说明这不是 MegaDepth 上的偶然。再叠上 2.4 提到的敏感性结论（Alg. 1 的超参敏感性远低于单机制 HCM），这个两阶段设计拿到了三项收益：更准、更快（比 MCM 实例快 16–29%）、更稳。

**(5) SuperPoint 归因对照：把泛化性正确地归因给特征而非管线**

这是论文自称「pivotal ablation」的一组，我同意这个评价。把 DINOv3 描述子换成 SuperPoint 描述子，**关键点、m-to-m 关联、HCM+MCM 估计器全部不变**：

| 数据集（AUC@5°） | DINOv3（full） | SP descriptor | 读法 |
|---|---|---|---|
| MegaDepth-1500 | 33.4 | **44.9** | SP **反超 11.5 点** |
| NAVI-Wild | **5.8** | 2.3 | DINOv3 2.5× |
| METU-CC | **13.8** | 0.3 | DINOv3 **46×** |

两个方向的结论都很硬：

- **在纹理丰富的 in-domain 场景，局部判别性描述子确实更强**——SP descriptor 拿到 44.9，远超 DINOv3 的 33.4。顺带这也证明了**本文管线本身是有效的**：同样的 SuperPoint 描述子，走本文 m-to-m 管线得 44.9，走原生 1-to-1 匹配（Table I 的 SP 行）只有 43.5，管线**小幅提升**了它。
- **但在 OOD 上排序彻底反转，且幅度悬殊**——METU-CC 上 46× 的差距意味着 SuperPoint 匹配在跨模态下**基本不工作**。论文的结论是：**跨域泛化是 DINOv3 特征的性质，不是鲁棒 m-to-m 机制的性质；机制本身无法救一个缺乏域不变性的描述子。**

这一步归因很关键，因为它挡住了一个很容易犯的错误——把「m-to-m + HCM/MCM 让我在 OOD 上赢了」错读成「我的机制带来了泛化」。正确的表述是分工的：**泛化来自特征，而 m-to-m 机制是让语义特征「可用于几何估计」的必要条件**。两者都必要，但角色不同。

**(6) CPU 秒级耗时与可比性问题（必须点明）**

Table II 的绝对量级要说清楚：**估计阶段 611–1195 ms/对（Alg. 1），即秒级/对**。作为参照，本仓库记录的 [VMatcher](./2025-vmatcher.md) 在 GPU 上是 24–186 ms/对。这不是能上线的速度。

但同时必须交代**可比性问题**，否则这个对比是不公平的：

- Table II 是**单个 Intel i7-14700KF CPU 核**上的数字，而学习式匹配器的报告数字通常是 GPU。单核 CPU vs GPU 跨了两个维度（硬件类型 + 并行度），直接比倍数没有意义。
- Table II 只覆盖**估计阶段（RANSAC）**，**不含 DINOv3 ViT-L/16 前向与 SuperPoint 检测**。前者在 GPU 上也不便宜（ViT-L 在 1024 长边输入下的前向），所以端到端延迟会更高（推断）。
- RANSAC 本身在 CPU 上跑是常规做法（PoseLib baseline 也是 CPU），所以**表内三个变体之间的相对比较（HCM 1.4–1.6× 便宜、Alg. 1 快 16–29%）是干净且可信的**；不可信的是拿它跨硬件与 GPU 匹配器比。
- 我的判断：即使把估计阶段搬到 GPU / 多核并行（RANSAC 的假设评估天然可并行）， $O(\lvert E\rvert)$ 的 HCM 与最大匹配的 MCM 都不会因并行变成毫秒级——**MCM 的 Hopcroft–Karp 是难并行的串行图算法**。所以速度不是一个「工程优化就能解决」的问题，它是机制选择的内在代价（推断）。

**(7) 协议一致性检查（这篇做得比较好的地方）**

- LO-RANSAC 的阈值 / 迭代 / 置信度**对所有方法、所有数据集统一**（1px、 $10^3/10^5$、0.9999）；1-to-1 用 PoseLib、m-to-m 用 Alg. 1，这是必要的差异而非偏袒。
- 本方法、LightGlue、OmniGlue 被**强制在同一组 SuperPoint 关键点（与描述子）之间做关联**，各方法统一只取 top 1024 关联。这让 SP+LG 这一行成为很干净的对照。
- 所有 baseline 用官方开源实现 + 默认参数。
- 选层 / 去偏调参用的 NAVI-Wild 图像对与评测用的**不重叠**——这一点对「零样本」的说法是必要的，论文明确交代了。
- **一处仍需注意的不对等**：本方法的 layer 19 与 rank 200 是**在 NAVI-Wild 上选出来的**，而 NAVI-Wild 恰好是它表现最好的数据集。虽然图像对不重叠，但数据集层面的选择偏好仍然存在（其它 baseline 没有在 NAVI-Wild 上做任何调参）。论文没有讨论这一点，我认为在解读「NAVI-Wild 第一名」时应打个折扣（推断）。

<!--SECTION:limits-->

## 5. 局限与风险

### 论文明确承认

1. **粒度天花板（最本质，也是论文自己列的第一条）**：免训练就放弃了对应关系监督买来的机械装置——管线**继承了骨干的 patch 级粒度，没有学习式 coarse-to-fine 细化**。ViT-L/16 的 16×16 patch 内特征是均匀的，插值出的描述子在 patch 内几乎没有位置区分度。这在 Table I 上表现为**所有数据集的 AUC@5° 系统性落后**，论文的原话是「specialized matchers keep a clear in-domain lead and stay more precise when they succeed」。**这个局限不是调参能解决的，是结构性的**。
2. **手工推理替代注意力推理**：用手工设计的 MKNN 检验 + GMS 剪枝，替代了训练出来的匹配器的注意力式图内 / 图间上下文聚合。GMS 的消融结果佐证了这个替代品的弱：**它的贡献既小又不一致**（METU-CS +1.1，但 NAVI-Wild 反而 −0.2），因为「Algorithm 1 已经吸收了 m-to-m 关联带来的大部分精度损失」。也就是说前端的手工过滤在这条管线里几乎是可选的——好处是简单，坏处是**前端没有任何真正的消歧能力，全靠后端估计器兜**。
3. **不与专用匹配器竞争的自我定位**：论文明确写「We do not aim to close this gap between zero-shot and in-domain supervised intelligence」，把自己定位为「less a competitor to specialized matchers than a foundation for building them」。**这是诚实的，但也意味着任何以精度为第一诉求的落地场景都不该选它。**

### 我推断的风险

4. **速度是机制的内在代价，不是工程优化能消掉的**。Table II 显示估计阶段 611–1195 ms/对（单 CPU 核），且**不含 DINOv3 ViT-L/16 前向与 SuperPoint 检测**。虽然 RANSAC 的假设评估天然可并行，但 **MCM 依赖的 Hopcroft–Karp 最大匹配是难并行的串行图算法**，Stage 2 的 $N_c$ 次 MCM 评估很难压到毫秒级。加上冻结 ViT-L 的前向本身也不便宜，我判断这条管线**短期内不可能进实时系统**。
5. **超参选择存在数据集层面的偏好**。layer 19 与 rank 200 是在 **NAVI-Wild** 上选出来的，而 NAVI-Wild 恰好是它拿到唯一第一名的数据集。虽然图像对不重叠（论文明确交代了这点，值得肯定），但**其他 baseline 没有在任何数据集上做过对应的调参**。解读「NAVI-Wild AUC@20° 第一」时应打折扣。
6. **「歧义」与「定位误差」两个因素未被分离**。Fig. 1 观察到的「最近邻不是真对应」既可能来自语义歧义（左耳 / 右耳），也可能来自 patch 级插值的定位误差；补救方向截然不同（前者需 m-to-m，后者需细化）。Appendix B 用 5px 判定阈值，相对 16 像素 patch 是很严的，我倾向认为两者贡献都显著，而论文只做了前者的补救。**这是我认为最值得追问的实验空白。**
7. **主动放弃余弦相似度信息的赌注**。式 (6) 按均匀性原则赋边缘概率，「通过 MKNN + GMS 的关联不再用余弦相似度区分」。理由（DINOv3 特征的语义本性使余弦值不可信）是合理的，但这是**全有或全无**的决定——论文没做「用相似度加权 $p_{i,j}$ 」的对照消融。如果余弦值即使不可靠也仍携带部分信号，这里可能有免费的收益被丢掉了。
8. **热成像数据集保持 $640\times 512$ 原分辨率，而 RGB resize 到长边 1024**。这个不对称处理有其合理性（低分辨率、窄视场），但意味着 **METU 上的 patch 覆盖比例与 RGB 数据集不同**，跨数据集比较 patch 粒度效应时要小心。论文未讨论。

### 工程落地风险

9. **依赖 DINOv3 权重的可获取性与许可**。整条管线的泛化能力**完全寄生于 DINOv3 ViT-L/16 权重**（SuperPoint 归因对照已证明换掉特征就崩）。DINOv3 权重由 Meta 发布，许可条款与商用限制需单独核查（本仓库另有 [DINOv3](../vision-foundation-models/2025-dinov3.md) 条目，其许可细节待核）。**论文自身的 MIT 许可不覆盖 DINOv3 权重**——这是一个很容易被忽略的合规陷阱。
10. **代码仓库为空壳，无法验证任何实现细节**。见第 7 节。除了不可复现之外，还有一个具体后果：**$N\_c$、 $T\_{min}/T\_{max}/A\_{max}$、GMS 网格参数、最小解算器选择等关键实现细节论文未给出且无代码可查**，导致即使自行实现也难以对齐论文数字。
11. **无多视图 / 无 SfM 验证**。全部评测都是**成对相对位姿**。它能否在 SfM / 定位管线里作为前端使用（需要跨多视图一致的 track）完全未测。m-to-m 关联在多视图 track 构建下会带来额外的歧义传播问题（推断）。

### 许可证 / 数据风险

12. **NAVI-Multi / NAVI-Wild 的测试对是作者自行下采样的**（从 NAVI 官方发布的 test pairs 中按角距分档抽样，每类 42 对左右）。**这个采样清单没有随代码发布**，所以这两个数据集上的数字**无法被独立复现**——即使有代码也不行。这是比代码缺失更难补的一环。
13. METU-CC / METU-CS 来自 XoFTR 作者收集，使用需遵循 XoFTR 侧的数据条款（待核）。

<!--SECTION:lineage-->

## 方法谱系

**基于（依赖但不取代）**

- [DINOv3](../vision-foundation-models/2025-dinov3.md) — 唯一的特征来源（冻结 ViT-L/16，取第 19 层）。本文的整个立论（语义强、几何弱）与整个泛化能力都寄生于它；论文的层选择协议也是照搬 DINOv3 原文对 7B 模型的逐层分析（几何对应质量在中后层达峰）。
- [DINOv2](../vision-foundation-models/2023-dinov2.md) — 前一代通用特征。本文的对照方法 OmniGlue 就是集成冻结 DINOv2 的匹配器，代表「用基础模型**引导**训练式匹配」这条中间路线；本文走得更极端（完全不训练）。
- [DINO](../vision-foundation-models/2021-dino.md) — 自监督通用特征的源头。「DINO 特征可做零样本语义对应」这一系列观察（[1, 37, 44]）是本文的直接前提，本文要回答的正是「语义对应能否推广到**几何**对应」。

**同一主线上的相关工作（通用特征能否直接做几何）**

- [Franca](../vision-foundation-models/2025-franca.md) — 另一条自监督通用视觉特征路线。本文的方法论（冻结特征 + m-to-m 关联 + HCM/MCM 估计）原则上与骨干无关，Franca 这类特征可以直接代入本文管线做对照——**这是一个现成的、论文没做的实验**。
- [C-RADIOv4](../vision-foundation-models/2026-c-radiov4.md) — 蒸馏聚合型通用视觉骨干。同上，是本文管线可插拔的候选特征来源；由于它聚合了多个教师，「几何可用性」是否优于纯 DINOv3 是个开放问题。
- [Genception](../vision-foundation-models/2026-genception.md) — 通用视觉表征方向的近期工作，与「通用特征的几何可用性」这条主线相关（具体接口需另行核对）。

**同方向的对照 / 竞争路线（image-matching）**

- [LightGlue](./2023-lightglue.md) — 本文最直接的对照：**共用同一组 SuperPoint 关键点与描述子**，差别是 LightGlue 用训练出来的注意力匹配器做 1-to-1 软分配，本文用冻结 DINOv3 + m-to-m。Table I 的 SP+LG 行是最干净的对照组。本文的 Limitations 也明确把「注意力式图内图间推理」列为自己放弃的东西。
- [RoMa](./2024-roma.md) — 稠密匹配路线的代表，同样使用 DINOv2 特征但**是训练式的**（DINOv2 粗特征 + 专门的细化）。它恰好是本文粒度局限的反面教材：**同样用基础模型特征，加上学习式细化就能拿到高精度**——这说明本文的天花板来自「不训练」而非「用基础模型」。
- [RoMa v2](./2025-romav2.md) — RoMa 的后续，稠密匹配路线的更新版本，可作为「训练式 + 基础模型特征」这一路线的当前参考点。
- [VMatcher](./2025-vmatcher.md) — 半稠密匹配的高效路线（GPU 24–186 ms/对），是本文速度对比的现实参照：说明学习式方法在效率上已经走到哪里。
- [LoMa](./2026-loma.md) — 「架构不变、规模制胜」的稀疏匹配路线（DeDoDe + DaD + LightGlue 统一 scale）。与本文构成方法论上的**对立面**：LoMa 用更多数据与算力提升鲁棒性，本文用零训练 + 更好的估计范式。两者对「泛化从哪来」给出了完全不同的答案，很值得放在一起读。
- [MV-RoMa](./2026-mv-roma.md) — 从成对匹配走向多视图 track 重建。它指出的正是本文完全未测的方向（本文只做成对相对位姿）。
- [GIM](./2024-gim.md) — 从视频自训练以提升匹配泛化性的路线，是「不靠标注对应也能泛化」的另一条答案；与本文的「完全不训练」形成对照。

> 注：本文的 frontmatter 目前 `builds_on` 为空。按上述谱系，至少应补 `2025-dinov3`；`supersedes` 保持为空是正确的（本文不取代任何前作，它是一条新的零样本基线）。这属于需要人确认的改动，我按铁律未擅自修改 frontmatter，列入第 8 节待办。

<!--SECTION:compare-->

## 6. 与相似方法对比

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| **本文（Zero-Shot DINOv3 + m-to-m）** | 输入一对图像输出相对位姿；用 SuperPoint 关键点 | **零训练**；冻结 DINOv3 patch 特征插值；**m-to-m 关联**；两阶段 HCM+MCM LO-RANSAC；CPU 秒级 | 面对**完全未知 / 跨模态**的域，且只需要**粗略但可靠**的位姿（@20° 级别）；或作为衡量「监督加了什么」的零样本基线；或想复用 HCM 打分器到其他 m-to-m 估计问题 |
| **[ELoFTR](https://arxiv.org/abs/2403.04765)**（论文引 [40]，本仓库暂无条目） | 同样输出成对相对位姿 | **detector-free 半稠密**，需在 ScanNet / MegaDepth 上监督训练；**带学习式 coarse-to-fine 细化**；GPU 推理 | 需要**高精度**（@5°）且场景接近室内 / 室外常规分布时的默认首选。Table I 里它在 ScanNet（21.5）与 MegaDepth（66.1）双榜第一 |
| **[MASt3R](https://arxiv.org/abs/2406.09756)**（论文引 [23]，本仓库暂无条目） | 同样成对 | 在 **3D 中 grounding** 匹配（点图回归 + 匹配头），训练配方含物体中心数据；GPU | 图像对**拍的是同一个 3D 场景**且需要 3D 一致的对应时。它在 NAVI-Multi 上第一（AUC@20° 58.1），但**在 NAVI-Wild 上塌 72%**——因为那里的图像对场景不同，3D grounding 前提被破坏 |
| **[XoFTR](https://arxiv.org/abs/2404.09692)**（论文引 [38]，本仓库暂无条目） | 同样成对 | **专为 RGB-热成像监督**（在 RGB-thermal 上预训练 + MegaDepth 微调） | 明确知道是 RGB-热成像任务时。它在 METU 上 in-distribution（AUC@20° 61.3 / 50.8），远超本文的 45.5 / 38.2；**但它是专家，换个模态就无效** |
| **[LightGlue](./2023-lightglue.md)** | **共用完全相同的 SuperPoint 关键点与描述子**（Table I 的 SP+LG 行） | 训练式注意力匹配器（self+cross attention），**1-to-1 软分配**（optimal transport / dual-softmax）；GPU 上极快 | 需要**速度与精度平衡**、且场景在训练分布内（室内外常规）。它在 ScanNet 上 19.2 @5°，明显高于本文的 14.4 |
| **[LoMa](./2026-loma.md)** | 同为稀疏 / 局部匹配路线 | 走「**scale up**」路线：更大更多样数据 + 更大模型 + 现代 recipe；已开源推理代码与多规格权重 | 想要**当下最强的稀疏匹配器**且能接受它的训练分布。与本文构成方法论对立面（数据规模 vs 估计范式） |

**选择建议（我的判断）**

- **如果目标是精度**：不要选本文的方法。同域内选 ELoFTR / LoMa，跨模态且已知模态选 XoFTR，同场景 3D 任务选 MASt3R。
- **如果目标是「未知域不塌」**：本文的方法是目前唯一不需要任何领域知识的选项，但只在 @20° 级别可用。实践中更合理的用法是**把它当兜底或初始化**——先用它拿一个粗位姿，再用别的方式细化（论文未提出这种用法，属我的工程推断）。
- **如果目标是研究价值**：本文的 HCM 与 Algorithm 1 是可以单独摘出来用的组件——**任何 m-to-m 关联下的鲁棒估计问题**（点云配准、语义线地图定位、场景压缩定位）都可以换上这个打分器，论文自己也这么建议。这可能是本文最容易被复用的部分。
- **一个论文自己指出的组合方向**：HCM 需要边缘概率 $p_{i,j}$，而**监督匹配器的概率分配层正好输出它**。所以「LightGlue 前端 + HCM/Alg.1 后端」是一个现成的、双方都受益的组合（论文列为 future direction，未实现）。

> 说明：ELoFTR / MASt3R / XoFTR 在本仓库暂无独立条目，上表用 arXiv 链接。若后续建条目，应回来把链接改为仓库内相对路径。

<!--SECTION:repro-->

## 7. 复现判断

- **Git 地址**：`https://github.com/LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching`
- **是否开源：否（宣称开源，实际为空壳）**。论文摘要写明「Code released at `https://github.com/LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching`」，但**该仓库的 git tree 只有 2 个 blob**：`LICENSE`（1061 B，MIT）与 `README.md`（157 B）。**没有任何代码文件**。最后推送 2026-07-14（核查日期 2026-08-03）。frontmatter 已按此填 `open_source: false`。
- **是否开源训练**：不适用——本方法**免训练**，本就没有训练代码可放。但推理 / 评测代码同样缺失。
- **代码可用性**：**零**。
- **权重可用性**：本方法自身无权重。所依赖的两个组件权重都是公开的（DINOv3 ViT-L/16 由 Meta 发布、SuperPoint 官方权重），这是唯一的好消息——**特征侧不构成障碍**。
- **数据可获得性**：**部分**。MegaDepth-1500 / ScanNet-1500 是标准公开划分；METU-CC / METU-CS 由 XoFTR 提供；但 **NAVI-Multi / NAVI-Wild 的测试对是作者自行下采样的，采样清单未发布**——这两个数据集上的数字**原则上无法被独立复现**，即使代码补上也不行。
- **预计环境成本**：低。免训练意味着**无需 GPU 训练**；DINOv3 ViT-L/16 推理单卡即可（甚至 CPU 可跑，只是慢），RANSAC 部分是 CPU。这本该是一篇极易复现的论文——**唯一的障碍纯粹是代码没放**。
- **最小复现路径（若要自行实现）**：这是**从零重写**，不是复现。大致工作量：(1) 接 DINOv3 ViT-L/16，取第 19 层，实现 INSID3 的位置偏置校正（需另找 [10] 的实现）；(2) SuperPoint 检测 + 双线性插值取描述子；(3) progressive MKNN + m-to-m GMS；(4) **Algorithm 1 的完整实现**——含受约束采样、HCM 打分、top-$N\_c$ 池、MCM 重排（需最大二分匹配）、加权 LO。第 (4) 步是主要难点，且 $N\_c$ / $T\_{min}$ / $T\_{max}$ / $A\_{max}$ **论文未给数值**，需要自行搜。我估计对熟悉 RANSAC 实现的人是 1–2 周量级，但**数字对齐没有保证**。
- **是否值得复现：不建议整体复现，建议选择性重实现 HCM**。理由：整体管线的精度不占优（AUC@5° 处处落后），速度不可用，重实现成本高且数字无法对齐（NAVI 采样缺失）。**但 HCM 打分机制本身值得单独实现**——它是 200 行以内的东西，可以直接插进任何现有的 m-to-m RANSAC 里做 A/B，收益（ $O(\lvert E\rvert)$ 评估 + 更细粒度）与成本比很好。
- **⚠️ 这是本仓库记录的第五个「README-only 空壳仓库」**，前四例为 [E3D-Bench](../3d-reconstruction/2025-e3d-bench.md)、[Glob3R](../3d-reconstruction/2026-glob3r.md)、[IGGT4D](../3d-reconstruction/2026-iggt4d.md)、[Reloc-VGGT](../visual-localization/2026-reloc-vggt.md)。本例的特殊性在于**论文摘要用陈述句写了「Code released at ...」**（不是「will be released」），这已经不只是「延迟发布」，而是**摘要与事实不符**。这类情况在本仓库的处理约定是：`open_source: false` + 在本节点明 + 列入定期回查。

<!--SECTION:next-->

## 8. 后续动作

**待核事实（本次未能确认的）**

- [ ] 核对 DINOv3 ViT-L/16 权重的具体许可条款与商用限制，补进 [DINOv3](../vision-foundation-models/2025-dinov3.md) 条目的 license 字段——本文的 MIT 许可**不覆盖**它，这是落地合规的实际风险点。
- [ ] 确认 Algorithm 1 未公开的超参（ $N\_c$、 $T\_{min}$、 $T\_{max}$、 $A\_{max}$ ）、GMS 网格参数、以及 `Solve(·)` 的最小解算器（我按 PoseLib + 「5 correspondences」推断是 5 点法， $m=5$，待证）。
- [ ] 确认 METU-CC / METU-CS 数据集的使用条款（来自 XoFTR 作者）。
- [ ] Fig. 4 的「10 种可能配置」为正文文陈述，图中未逐一画出，已在 2.2 标注；若后续拿到更清晰的图源可再核。

**frontmatter 修订（需人确认后改）**

- [ ] `builds_on` 目前为空，按方法谱系至少应补 `2025-dinov3`（唯一特征来源，无它则方法不存在）。是否同时补 `2023-lightglue`（共用关键点 + 直接对照）由维护者定。
- [ ] `datasets` 与 `metrics` 目前为空，可补 `[ScanNet-1500, MegaDepth-1500, NAVI-Multi, NAVI-Wild, METU-CC, METU-CS]` 与 `[pose-auc]`。
- [ ] `prerequisites` 目前为空，应与本文「前置知识」节对齐：`[basics-3d-geometry#epipolar-geometry, basics-3d-geometry#camera-model, basics-deep-learning#vit, basics-deep-learning#attention, basics-deep-learning#training-paradigms]`。

**知识库补齐（本文暴露的 basics 缺口）**

- [ ] `learning/basics-3d-geometry.md` 缺 **RANSAC / LO-RANSAC** 一节。本文全部算法都是它的变体，本次只能在前置知识里就地交代，属临时方案。建议补一节（含 CM 打分、自适应停止界 $T^*$、LO 的局部重拟合），锚点建议 `#ransac`。
- [ ] 同文件缺 **对应关系与最近邻匹配 / MNN 检验** 一节（锚点建议 `#nn-matching`），这是整个 image-matching 方向的公共前置，多篇论文都会用到。
- [ ] 考虑在 `learning/basics-deep-learning.md` 或新建 `basics-estimation.md` 补 **极大似然估计** 一节——本文的理论贡献完全建立在它上面，且这是跨方向的通用前置。

**跨论文对比（本文最值得做的两个小节）**

- [ ] 建 `comparisons/image-matching/zero-shot-vs-supervised-matching.md`：把本文与 [LoMa](./2026-loma.md)、[GIM](./2024-gim.md)、[LightGlue](./2023-lightglue.md) 放在一起，主题是「**匹配的泛化性从哪来**」——三种答案分别是「不训练靠通用特征」、「scale up 数据与模型」、「自训练」。本文的 SuperPoint 归因对照与 LoMa 的 scaling 结果构成很好的正反面。
- [ ] 建或补 `comparisons/vision-foundation-models/general-features-for-geometry.md`：主题是「通用视觉特征能否直接做几何」，串起本文 + [DINOv3](../vision-foundation-models/2025-dinov3.md) + [Franca](../vision-foundation-models/2025-franca.md) + [C-RADIOv4](../vision-foundation-models/2026-c-radiov4.md)。本文提供了一个现成的评测协议（附录 B 的 5px 关联质量指标），可以用来横比不同骨干的「几何可用性」。

**开源状态回查（按本仓库约定）**

- [ ] **定期回查 `LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching` 是否真的放了代码**。当前状态：2 个 blob（LICENSE + README），最后推送 2026-07-14，核查日期 2026-08-03。建议 2026-09 与 2026-11 各回查一次；若放出代码，需同步更新 `open_source`、`oss_last_checked`、以及本文第 7 节的复现判断（尤其「是否值得复现」的结论会改变）。
- [ ] 顺带在同一轮回查里复核另外四个空壳仓库（E3D-Bench / Glob3R / IGGT4D / Reloc-VGGT），并考虑在 `indices/` 或 `frontier/` 侧建一个「**宣称开源但仓库为空**」的专门清单——已经第五例了，这个模式值得单独跟踪。

**可选的延伸实验（若有算力与时间）**

- [ ] 把 HCM 单独摘出来，插进现有的 m-to-m RANSAC 做 A/B（约 200 行，成本低收益明确）。
- [ ] 用 [Franca](../vision-foundation-models/2025-franca.md) 或 [C-RADIOv4](../vision-foundation-models/2026-c-radiov4.md) 的特征代入本文管线，验证「泛化来自特征」这一结论是否推广到其他通用骨干——这是论文没做但很自然的下一步。
- [ ] 验证我在 5. 局限第 6 条提的假设：把 Appendix B 的 5px 判定阈值放宽到 16px（一个 patch），看「最近邻不是真对应」的现象还剩多少。若大幅缓解，说明定位误差贡献显著，补救方向应转向细化而非纯 m-to-m。
