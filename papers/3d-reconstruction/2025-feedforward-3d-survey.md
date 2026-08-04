---
type: paper-analysis
title: "Advances in Feed-Forward 3D Reconstruction and View Synthesis: A Survey"
short_name: "Feed-Forward 3D Survey"
year: 2025
venue: "arXiv"
arxiv: "2507.14501v5"
paper_url: "https://arxiv.org/abs/2507.14501"
pdf_url: "https://arxiv.org/pdf/2507.14501"
project_page: "https://fnzhan.com/projects/Feed-Forward-3D"
open_source: false
license: "n/a（综述论文）"
training_open_source: "n/a"
weights_availability: "n/a"
oss_last_checked: 2026-08-03
direction: [3d-reconstruction]
method_family: [survey]
tasks: [survey]
datasets: []
metrics: []
status: analyzed
reproduction: none
confidence: high
landmark: false
org: []
key_idea: "系统性梳理前馈式 3D 重建与视图合成的分类学、代表方法与开放问题"
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#point-map, basics-3d-geometry#scale-ambiguity, basics-deep-learning#attention]
builds_on: [2023-dust3r, 2025-vggt, 2023-3dgs, 2020-nerf]
updated: 2026-07-31
---

# Advances in Feed-Forward 3D Reconstruction and View Synthesis: A Survey

> ⚠️ **本篇是综述，不是 method paper**，深度模板已相应改写（2.1 分类学结构 / 2.2 分类背后的判断逻辑 / 2.3 形式化归纳（须注明非原文公式）/ 2.4 覆盖范围与方法论 / 4.1 横向性能对照口径差异）。
>
> **本篇对本仓库的独特价值**：仓库 3d-reconstruction 方向已有 34 篇前馈线独立分析，本综述提供一份**外部分类学**用于校准——它把这些论文分别归到哪一支、有没有本仓库漏掉的分支、与 `comparisons/3d-reconstruction/development-survey.md` 的时间轴划分有何异同。§2.1 与 §6 必须落到这个映射上。

<!--SECTION:前置知识-->

## 前置知识

> 综述横跨 NeRF / pointmap / 3DGS / mesh / SDF / 3D-free 六种表示，前置面比单篇 method paper 宽。以下四条是**读它的分类学时最容易卡住**的地方。

- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 综述 §3.1 把「相机位姿从哪来」当作一条独立任务轴（从 pointmap 反解 vs 直接回归 camera token），§2.5 的 3D-free 模型更是把目标位姿 $P_{\mathrm{tgt}}$ 直接当网络输入。不熟内外参约定读不懂「pose-free」到底 free 掉了什么。
- [4. 深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — §2.2 整支的分类依据就是「输出是 pixel-aligned pointmap」，与 §2.1 NeRF 支的「输出是可查询辐射场」形成对立。这条是理解五分支切法的最小前置。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — §4.2 明确写 monocular depth 评测必须先做 scale alignment（median scaling 或 least-squares），§4.3 的 video depth 表更是分 `Scale Alignment` 与 `Scale & Shift Alignment` 两栏。这直接决定 §4.1 讨论的「汇总数字能不能横向比」。
- [1. Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 综述 §5.4 把 full attention 的 token 数增长列为四大开放问题之一（VGGT 推 50 图约 21 GB、150 图约 43 GB），§2.5.1 的回归式 3D-free 模型也整体建立在 encoder-decoder attention 上。

<!--SECTION:结论先行-->

## 结论先行

- **一句话定位**：这是一份**按场景表示切分**的前馈式 3D 重建与视图合成地图（18 位作者，NTU / Caltech / Oxford / Harvard / MIT / MPI 等 12 家单位，303 条参考文献，v1 2025-07-19 → v5 2025-12-21）。它的价值不在提出方法，而在提供一套**外部坐标系**：把 2020 年 NeRF 之后的前馈工作压进「NeRF / pointmap / 3DGS / 其他 3D 表示 / 3D-free」五支，再用十个任务轴（位姿估计、pose-free 重建、动态、匹配、3D-aware 合成、相机可控视频生成、3D 理解、数字人、SLAM、机器人操作）横切一遍。
- **分类学骨架是「表示优先、任务次之」的两层正交结构**：第 2 章按表示分五支（有的支再往下切两层，如 NeRF 支按特征维度切 1D/2D/3D、3DGS 支按输出形态切 Gaussian Map / Gaussian Volume），第 3 章按任务重排同一批论文。同一篇方法会在两章各出现一次——例如 CUT3R 在 §2.2 是「memory 机制的 pointmap 方法」，在 §3.2 是「pose-free 重建」、在 §3.3 又是「动态重建」。**这个二次归类才是本综述最有用的部分**，因为它承认了「表示」这个单一维度切不干净。
- **与本仓库既有认知的最大分歧点：本仓库把 pointmap 线当成主干，综述把它降级为五分之一。** 本仓库 `papers/3d-reconstruction/` 44 篇里约 30 篇落在 §2.2 Pointmap 这一支，而综述给这支的篇幅只有全章的约五分之一——它的重心明显偏向 3DGS 与 3D-free（生成式视图合成）。反过来说，本仓库对 §2.1 NeRF 前馈支（PixelNeRF / IBRNet / GNT / MVSNeRF / LRM 系）、§2.3 3DGS 前馈支（PixelSplat / MVSplat / GS-LRM / Splatter Image / AnySplat）、§2.5 3D-free 支（SRT / LVSM / Zero-1-to-3 / CAT3D / ReconX）**几乎是空白**——这三块是明确的仓库缺口，详见 §8。
- **开放问题里最值得跟的是 §5.4 长上下文**：综述给出了具体数字（VGGT 50 图约 21 GB、150 图约 43 GB、32 视角以上训练在最强 GPU 上仍不可行；CUT3R 式循环推理稳在约 8 GB 但会遗忘），这正好是本仓库 streaming 分支（CUT3R / STream3R / WinT3R / TTT3R / R³ / LingBot-Map）在解的问题。**综述提出问题的那一版（2025-12）之后，本仓库这条线已经出了至少 5 篇新答案**，可以直接把仓库当作这一节的续写。
- **本篇不能替代什么**：(1) 不能当性能横向对照的数据源——§4.3 的四张表数字都是「adopted from」其他论文（Table 2/3/4 来自 $\pi^3$ 、STream3R、CUT3R、PAGE-4D，Table 5 来自 PE-Fields），协议未统一，见 §4.1；(2) 不能当技术深度的替代——每篇方法平均只有 1–3 句，包括 DUSt3R / VGGT 这种承重节点；(3) 不能当时效基线——截稿在 2025-12，本仓库 2026 年那批（Pi3、R³、D4RT、MoGe-3、FoundationGeo、MAGiSt3R、VGGT-Ω、LingBot-Map、Glob3R、HD-VGGT、IGGT4D、Trust3R、VGGT-World）全部未覆盖，连 2025 年的 Depth Anything 3 / MapAnything / OmniVGGT / HunyuanWorld-Mirror / StreamVGGT / WinT3R / TTT3R / AMB3R 也不在其中。

<!--SECTION:1-->

## 1. 这篇综述解决什么问题？

### 已确认的论文事实

- **问题定义**：传统高质量重建与视图合成依赖 per-scene 优化流水线（SfM / 3DGS），论文原话是这类方法「require per-scene optimization, converge slowly, and rely on dense multiview inputs」。前馈方法——定义为「infer outputs, such as 3D geometry or novel views, in a single forward pass of a neural network, without requiring per-scene iterative optimization」——已成为独立研究线，但**散落在多种表示、多种任务、多个社区里，缺一份统一坐标系**。这篇综述提供这份坐标系。
- **时间起点明确**：论文写「focuses on feed-forward methods developed primarily after the emergence of neural radiance fields (NeRF) in 2020」。更早的前馈尝试只作为前史提及：cost-volume MVS（MVSNet, 2018）与 multiplane image（MPI, 2018）被点名为 early examples。
- **五分支分类由 §1 明确声明**：1) NeRF-based（volumetric rendering through learned radiance fields）；2) pointmap-based（pixel-aligned 3D pointmaps）；3) 3DGS-based（rasterizable Gaussian primitives）；4) other 3D representations（mesh / occupancy / SDF）；5) 3D-free models（直接合成视图，无显式 3D 表示）。**划分依据是 underlying scene representation**，理由是它「determine how 3D structure and appearance are modeled and rendered」。
- **章节结构**：§1 引言 → §2 方法（五分支）→ §3 任务与应用（十项）→ §4 评测（数据集 / 指标 / 结果）→ §5 开放挑战（四项）→ §6 社会影响（应用 / 滥用 / 环境）→ §7 结论。带 §6 社会影响这一章在纯技术综述里不常见，属于 CGF/Eurographics 系期刊的体例要求。
- **规模**：303 条参考文献；Table 1 汇总 34 个常用数据集（按场景类型 objects / indoor / outdoor、真实性、静/动态、以及 8 种标注模态列成矩阵）；§4.3 四张性能表。
- **不覆盖的范围有明说一处**：§2.4.2 写「While there are also many works on semantic occupancy prediction for autonomous driving, we do not cover these methods here, as the focus of this survey is on 3D reconstruction and view synthesis」。

### 我的理解

这篇综述真正的贡献是**把「前馈」这个词从形容词变成一个可以做分类的名词**。在 2024–2025 年，「feed-forward」在不同社区指的是不同的东西：在 pointmap 圈它意味着「不做 global alignment」，在 3DGS 圈它意味着「不做 per-scene 优化」，在生成圈它意味着「一次去噪链就出图」。综述用「single forward pass, no per-scene iterative optimization」这个定义把三者统一，代价是把差异极大的工作（DUSt3R 与 Zero-1-to-3）放进同一张地图。

这个统一有明确收益：它让「重建」与「生成」的边界被迫显式化。§2.5.2 把生成式视图合成收进来之后，读者会看到一条从「回归可见区域」到「幻想不可见区域」的连续谱，而不是两个割裂的社区。§5.3 free-viewpoint rendering 这个开放问题正好落在这条谱的中间。

对本仓库来说，这篇的用法不是「读它了解方法」，而是「拿它当校准尺」——本仓库的 44 篇分析在它的地图上占哪一块、空哪一块。这个判断在 §2.1 的映射表与 §8 的缺口清单里给出。

### 我的推断风险

- **五分支的边界并不像论文写得那么干净**。pointmap 本质上是点云的一种像素对齐排布，而 Gaussian Map 支里的 Splatt3R / NoPoSplat / SmileSplat 全部以 DUSt3R/MASt3R 的 pointmap 为骨架、只是接了 Gaussian head。论文自己在 §2.3.1「Pre-trained Reconstruction Models」小节承认了这条依赖。所以 §2.2 与 §2.3.1 的边界实际是「输出层挂什么 head」，不是「用什么表示理解场景」。这一点论文没有明说，是我的判断。
- **「截稿时间」我未能精确核实**。v5 提交于 2025-12-21，正文提到的最新工作（PE-Fields、PAGE-4D、STream3R）都是 2025 年下半年的，但论文没有交代检索截止日期，我无法确定 v5 相对 v1（2025-07-19）新增了多少内容、按什么标准新增。§2.4 会写明这一点。
- **篇幅分配是否反映作者的重要性判断，我不确定**。3DGS 与 3D-free 两支篇幅最大，可能反映作者团队的研究重心（作者里有 Zexiang Xu、Andrea Vedaldi、Christian Theobalt 等偏渲染/生成方向），而不是领域客观权重。把「pointmap 支篇幅小」解读为「作者认为 pointmap 不重要」是过度推断。

<!--SECTION:2-->

## 2. 方法概览

- **核心想法**：以「场景表示」为第一层切分依据把前馈方法分成五支，再用十条任务轴对同一批论文做第二次归类，最后补上数据集/指标/结果三张地图与四条开放问题。
- **一句话结构**：表示分类（§2）× 任务分类（§3）的双索引，加评测口径说明（§4）与未解问题（§5）。

### 2.1 分类学结构解析

![前馈 3D 方法时间轴，按表示分支着色（来源：arXiv 2507.14501v5, Fig. 1 Timeline of representative feed-forward works categorized by methods）](../../assets/3d-reconstruction/2025-feedforward-3d-survey/taxonomy-timeline.png)

#### 分类树完整摊开

第一层是**场景表示**（5 支），第二层是各支内部的划分依据（不统一，每支自选），第三层只在 NeRF 支的 3D 特征与 3DGS 支的 Gaussian Volume 里出现。

| 一级分支 | 二级划分依据 | 二级支与代表方法 |
|---|---|---|
| **§2.1 NeRF** | **条件特征的维度**（网络怎么把图像信息喂给辐射场） | 1D 全局隐码：CodeNeRF / ShaRF / Shap-E；2D 图像特征（ray projection，无 3D 中间体）：GRF / IBRNet / NeRFormer / SRF / GNT / GNT-MOVE / MatchNeRF / ContraNeRF；3D 特征：又分 **cost volume**（MVSNeRF / GeoNeRF / NeuRay / WaveNeRF / ENeRF / MuRF / GeFu）与 **triplane**（LRM / Pf-LRM / TripoSR / LRM-Zero / Instant3D / DMV3D）；其他：VisionNeRF / MINE |
| **§2.2 Pointmap** | **无二级划分**（单层，按技术主题分段叙述） | 起 DUSt3R → MASt3R；多视图扩展 Fast3R / MV-DUSt3R / SLAM3R；memory 机制 Spann3R / MUSt3R / CUT3R / Point3R / Driv3R；新 SfM 流水线 Light3R-SfM / Regist3R；先验注入与几何改进 Pow3R / Rig3R / MoGe / Test3R / AerialMegaDepth；基础模型 VGGT → VGGT-Long |
| **§2.3 3DGS** | **预测出的 Gaussian 的组织形态**（2D map vs 3D volume） | **Gaussian Map**（每个 2D 位置编码一个 3D Gaussian）：Splatter Image / GRM / Flash3D / GS-LRM / eFreeSplat / Long-LRM / FreeSplatter / LGM / Wonderland，再按几何先验细分为 epipolar 类（PixelSplat / LatentSplat / GGRt）、cost volume 类（MVSplat / MVSGaussian / TranSplat / DepthSplat / HiSplat / PanSplat / MVSplat360 / LongSplat）、**预训练重建模型类**（Splatt3R / NoPoSplat / SmileSplat / SelfSplat / PREF3R）；**Gaussian Volume**（体素网格，每体素含多个 Gaussian）：LaRa / GaussianCube / QuickSplat / GD / SCube / AnySplat，以及 triplane 变体 Triplane-Gaussian / AGG |
| **§2.4 其他 3D 表示** | **表示种类** | Mesh：Pixel2Mesh / Mesh R-CNN / One-2-3-45(++) / Wonder3D / Unique3D / MeshLRM / InstantMesh / MeshFormer，以及自回归 mesh 生成 MeshGPT / MeshXL / MeshAnything；Occupancy：Any-Shot GIN / MCC / ZeroShape；SDF：SparseNeuS / Shap-E / C2F2NeUS / UFORecon / CRM / VolRecon / ReTR |
| **§2.5 3D-Free** | **是回归还是生成** | 回归式：SRT / RUST / OSRT / RePAST / GPNR / GBT / GTA / LVSM / RayZer；生成式：自回归 GFVS / ViewFormer，图像扩散 Zero-1-to-3 / ZeroNVS / SyncDreamer / Zero123++ / ViewDiff / MVDream / CAT3D / SEVA / CAT4D，视频扩散 ReconX / ViewCrafter / MultiDiff / DifFusion3D+ / SpatialCrafter / GenFusion |

**第二层划分依据在各支之间不一致，这是设计而非疏漏**：NeRF 支切的是「条件信号的维度」（因为 NeRF 本身是隐式函数，差异全在怎么条件化）；3DGS 支切的是「输出的空间组织」（因为 Gaussian 是显式基元，差异在放在哪里）；pointmap 支干脆不切二级（因为这支的所有方法输出形式几乎相同，差异在如何扩展视图数与如何注入先验）。§2.2 不做二级划分这件事本身就是信息：**综述认为 pointmap 这支内部还没有分化出稳定的子范式**。

![前馈 pointmap 重建的统一框架，同一套骨架同时支持相机估计、深度估计与点跟踪（来源：arXiv 2507.14501v5, Fig. 3 The framework of feed-forward pointmap reconstruction）](../../assets/3d-reconstruction/2025-feedforward-3d-survey/pointmap-framework.png)

第二层的任务轴（§3）把同一批论文重排一次，共十项：相机位姿估计、pose-free 重建与视图合成、动态重建与视图合成、图像匹配、3D-aware 图像合成、相机可控视频生成、3D 理解、数字人、SLAM 与视觉定位、机器人操作。**这一章才是本仓库读者真正的入口**——本仓库的论文几乎全落在前三项 + SLAM 这一项上。

![Gaussian 类前馈框架的四种输出形态：Image Splatter / pointmap（Gaussian Map）与 Triplane / 3D Volume（Gaussian Volume）（来源：arXiv 2507.14501v5, Fig. 4 Representative frameworks with different outputs of 3D Gaussian representations）](../../assets/3d-reconstruction/2025-feedforward-3d-survey/gaussian-frameworks.png)

#### (a) 本仓库 38 个 slug 在综述分类学上的落位

映射规则：论文被综述**点名引用**的标注 ✅ 并给出综述里的归属；综述**截稿后**发表或未被引用的标注 ⬜ 并给出**我判断的**应属分支（判断依据是该方法的输出表示与技术主题，非论文原文归类）。同目录相对链接。

| 综述分支 | 本仓库 slug（✅ = 综述明确点名） |
|---|---|
| **§2.2 Pointmap — 起点与两视图** | ✅ [2023-dust3r.md](2023-dust3r.md)（§2.2 开篇「pioneering feed-forward pointmap reconstruction method」，全文被引 36 次，是综述里出现频率最高的方法）· ✅ [2024-mast3r.md](2024-mast3r.md)（「improves DUSt3R by introducing local feature matching」） |
| **§2.2 Pointmap — 多视图扩展** | ✅ [2025-fast3r.md](2025-fast3r.md)（global fusion transformer）· ✅ [2024-mv-dust3r.md](2024-mv-dust3r.md)（multiview decoder blocks，reference-to-source + source-to-source） |
| **§2.2 Pointmap — memory 机制** | ✅ [2024-spann3r.md](2024-spann3r.md)（spatial memory network，去 global alignment）· ✅ [2025-must3r.md](2025-must3r.md)（对称化 + memory）· ✅ [2025-cut3r.md](2025-cut3r.md)（Continuous Updating Transformer，被引 8 次，是综述在 §5.4 里当「循环机制」代表点名的方法） |
| **§2.2 Pointmap — 几何改进与先验** | ✅ [2024-moge.md](2024-moge.md)（affine-invariant pointmap 替换 scale-invariant + global alignment solver） |
| **§2.2 Pointmap — 基础模型** | ✅ [2025-vggt.md](2025-vggt.md)（「promising and powerful foundation」，被引 13 次；同时是 §4.3 Table 2/3 的最强或次强项、§5.4 长上下文问题的量化对象） |
| **§2.2 Pointmap — 动态（在 §3.3 归类）** | ✅ [2025-monst3r.md](2025-monst3r.md)（逐时刻 pointmap + 滑窗 + 光流 + 全局优化）· ✅ [2025-megasam.md](2025-megasam.md)（DROID-SLAM + 光流 + 单目深度的组合，「previously unachievable quality」） |
| **§2.2 Pointmap — 因果流式（在 §3 与 §4.3 表中出现）** | ✅ [2025-stream3r.md](2025-stream3r.md)（表中记作 STream3R，是 Table 2/3 里 CUT3R 之后的 stream 类最强项） |
| **§3.9 SLAM & 视觉定位** | ✅ [2024-mast3r-slam.md](2024-mast3r-slam.md)（「leverages the MASt3R prior to build a real-time dense monocular SLAM system without requiring known camera calibration」） |
| **§3.1 相机位姿估计（相对位姿一路）** | ✅ [2026-pi3.md](2026-pi3.md)（综述写作 $\pi^3$ ，§3.1 明确表扬其「estimate the relative camera pose between views」跳出第一帧锚定的归纳偏置；在 §4.3 Table 2 与 Table 4 里是最强项。**注意本仓库把它归在 2026，综述按 2025 arXiv 版引用**） |
| **§2.1 NeRF（前史/奠基，非前馈本体）** | ✅ [2020-nerf.md](2020-nerf.md)（作为整支的定义性引用 [MST*21]，也是综述划定「2020 之后」这条时间起点的理由） |
| **§2.3 3DGS（前史/奠基，非前馈本体）** | ✅ [2023-3dgs.md](2023-3dgs.md)（作为整支的定义性引用 [KKLD23]，综述明确说它「requires per-scene optimization」因此不属前馈） |
| **传统流水线（作为对照，非分类支）** | ✅ [2016-colmap.md](2016-colmap.md)（引作 [SF16]，代表被前馈范式替代的 SfM 优化流水线；§5.2 又把传统 MVS 当作前馈方法**尚未超过**的精度上界） |
| **未被综述覆盖（截稿后 / 未引用）→ 我判断应属 §2.2 Pointmap** | ⬜ [2025-depth-anything-3.md](2025-depth-anything-3.md) · ⬜ [2025-mapanything.md](2025-mapanything.md) · ⬜ [2025-omnivggt.md](2025-omnivggt.md)（属 §2.2 里 Pow3R/Rig3R 那条「先验注入」子线）· ⬜ [2025-streamvggt.md](2025-streamvggt.md) · ⬜ [2025-wint3r.md](2025-wint3r.md) · ⬜ [2025-ttt3r.md](2025-ttt3r.md)（三者属 memory/因果流式子线）· ⬜ [2025-amb3r.md](2025-amb3r.md) · ⬜ [2026-vggt-omega.md](2026-vggt-omega.md) · ⬜ [2026-r3.md](2026-r3.md) · ⬜ [2026-trust3r.md](2026-trust3r.md) · ⬜ [2026-magist3r.md](2026-magist3r.md) · ⬜ [2026-lingbot-map.md](2026-lingbot-map.md) · ⬜ [2026-moge3.md](2026-moge3.md)（MoGe 子线的续作）· ⬜ [2026-foundationgeo.md](2026-foundationgeo.md) · ⬜ [2026-d4rt.md](2026-d4rt.md)（查询式解码，综述分类树里**没有对应位置**，见下） |
| **未被综述覆盖 → 我判断跨 §2.2 与 §2.3** | ⬜ [2025-hunyuanworld-mirror.md](2025-hunyuanworld-mirror.md)（既出 pointmap 也出 3DGS，正是 §2.3.1「Pre-trained Reconstruction Models」这条子线的 2025 年延续） |
| **未被综述覆盖 → 属 §2.1 NeRF 前史** | ⬜ [2022-instant-ngp.md](2022-instant-ngp.md)（per-scene 优化的加速，按综述定义不属前馈，被排除是合理的） |
| **完全在综述范围之外（前馈范式之前）** | ⬜ [2004-sift.md](2004-sift.md) · ⬜ [2011-kinectfusion.md](2011-kinectfusion.md)（综述时间起点是 2020，这两篇本就不在射程内） |
| **综述分类学里无对应位置** | ⬜ [2025-e3d-bench.md](2025-e3d-bench.md)（benchmark 论文；综述 §4 讲数据集与指标，但**没有为 benchmark 类工作留分支**） |

**覆盖统计**：38 个 slug 中，14 个被综述明确点名（其中 12 个落在 §2.2 Pointmap 或其任务视角，2 个是 NeRF/3DGS 奠基引用）；3 个在综述时间射程之外（SIFT、KinectFusion、Instant-NGP 按定义被排除）；**21 个是综述截稿后或未被引用的**。也就是说，本仓库有超过一半的内容在这份外部分类学上找不到落点——这不是仓库的问题，是综述的时效边界（详见 §2.4）。

**两处分类学本身的空缺，值得记下来**：

1. **D4RT 式的「查询式解码」在五分支里无处安放。** D4RT 编码一次得固定场景表示、之后任意时空查询独立解码，它的表示既不是 pixel-aligned pointmap（不逐帧输出）、也不是 NeRF（不是辐射场 + 体渲染）、也不是 Gaussian。综述的第一层切分依据（表示种类）在这里失效。这说明「按表示切」这个维度已经开始跟不上 2026 年的方法演化。
2. **benchmark / 评测类工作没有位置。** E3D-Bench 这类论文既不是方法也不是数据集，综述 §4 的三小节（Datasets / Metrics / Results）都容不下它。

#### (b) 综述覆盖但本仓库一篇都没有的方向

这是给用户的行动项，完整版进 §8。三块空白，按「与仓库现有关注点的距离」排序：

- **§2.3 3DGS 前馈支 —— 最近的空白，也是最该补的。** 本仓库有 3DGS 本体（2023-3dgs）却没有任何前馈 3DGS 方法。缺的关键节点：**PixelSplat**（epipolar 解尺度歧义，这条线的起点）、**MVSplat**（cost volume 路线，被后续大量继承）、**GS-LRM**（transformer 化的 per-pixel Gaussian 预测，序列到序列范式）、**Splatt3R / NoPoSplat**（直接以 MASt3R 为骨架接 Gaussian head——**这是 pointmap 线与 3DGS 线的接缝，本仓库缺了整条接缝**）、**AnySplat**（把 Gaussian map 体素化，可变视图数）。
- **§2.5 3D-free 支 —— 最大的空白。** 本仓库整个 `papers/3d-reconstruction/` 没有一篇 3D-free 工作。缺的关键节点：**SRT**（回归式视图合成的起点）、**LVSM**（把几何设计全部拿掉、纯 transformer 回归目标视图像素，是「3D 表示是否必要」这个问题的最强反方证据）、**RayZer**（自监督学位姿 + 场景表示）、**Zero-1-to-3**（图像扩散做 NVS 的起点）、**CAT3D / SEVA**（多视图扩散）、**ReconX / ViewCrafter / GEN3C / PE-Fields**（视频扩散做 NVS，其中 PE-Fields 是综述 Table 5 的最强项）。
- **§2.1 NeRF 前馈支 —— 历史空白。** 本仓库有 NeRF 本体却没有它的前馈化线索。缺的关键节点：**PixelNeRF**（前馈 NeRF 的起点，「conditional NeRF + pixel-aligned features」这个配方响了后面所有 pixel-aligned 方法，包括 pointmap 线）、**IBRNet**、**MVSNeRF**（cost volume 进 NeRF）、**LRM**（triplane + 大 transformer，是 GS-LRM / MeshLRM / 4D-LRM 整个 LRM 家族的根，本仓库有 2025-4d-lrm 却没有它的根）。
- **§2.4 其他表示（mesh / occupancy / SDF）—— 空白但优先级低。** 这支整体偏 object-level 生成（MeshGPT / One-2-3-45 / InstantMesh），与本仓库的场景级重建关注点距离最远。**建议明确不补**，只在 comparisons 里留一句「本仓库不覆盖 object-level mesh 生成」的边界声明。

### 2.2 分类背后的判断逻辑

#### 为什么按表示切，而不是按别的维度

综述给的理由只有一句：场景表示「determine how 3D structure and appearance are modeled and rendered」。这句话背后的实际考量可以拆成三条：

- **表示决定了下游能做什么，是最硬的约束**。输出 NeRF 就必须走体渲染（慢、但连续、天然处理半透明）；输出 3DGS 就能光栅化（快、显式、可编辑）；输出 pointmap 就直接拿到几何但拿不到外观；输出 3D-free 就有图像但没有可复用的场景。这四种下游能力的差异是**不可互换**的，而其他候选维度都可以互换。
- **表示与网络架构强耦合**。pointmap 支几乎全是 ViT encoder-decoder（因为输出是 pixel-aligned 的稠密图，与 ViT 的 patch 布局同构）；Gaussian Volume 支必须有 3D 卷积或 volume transformer（因为输出是体素网格）；3D-free 支必须能把目标相机当条件喂进去。**按表示分类，架构差异会自动对齐**，这是分类树可读的关键。
- **表示是社区边界的实际形状**。PixelNeRF 的后继者互相引用，PixelSplat 的后继者互相引用，DUSt3R 的后继者互相引用，三群人几乎不重叠。按表示切等于沿着社区的自然缝隙下刀，代价最小。

**其他可选切法，以及各自会揭示什么**：

| 候选维度 | 会让什么关系变清楚 | 综述为什么不用它当第一层 |
|---|---|---|
| **是否需要位姿输入**（pose-free vs posed） | 会把 DUSt3R / VGGT / NoPoSplat / FreeSplatter / RayZer 拉到一起，直接凸显「前馈范式最激进的一步是把 SfM 吃进网络」这条主线 | 综述把它降级到 §3.2 当任务轴。原因我推断是这个维度**二值化太粗**：一边会塞进 pointmap 全支 + 3DGS 的一部分 + 3D-free 的一部分，另一边只剩 cost-volume 类，树严重失衡 |
| **输入模态**（单目 / 双目 / 稀疏多视图 / 视频 / RGB-D / LiDAR） | 会凸显「视图数」这条实际的工程分界（单图重建 vs 千帧流式是完全不同的问题） | 综述完全没用这个维度。它只在 §4.1 数据集表里以标注列的形式出现 |
| **是否在线 / 因果**（offline vs streaming） | 会把 Spann3R / MUSt3R / CUT3R / STream3R / SLAM3R 独立成支，而这些方法在综述里散落在 §2.2 的一段与 §3.9 里 | 综述把它藏在 §2.2 的「memory mechanism」段落与 §5.4 开放问题里，**没有给它一级地位**。本仓库的判断与此不同（见下） |
| **是否生成**（regression vs generative） | 会把「幻想不可见区域」这个能力独立出来 | 综述在 §2.5 内部用了这个维度当二级划分，但没有提升到一级——所以 LGM / Wonderland（3DGS + 扩散）与 Zero-1-to-3（3D-free + 扩散）被分到了不同的一级支 |

#### 这个切法让什么关系变清楚

- **「重建」与「生成」是一条谱而不是两阵营**。五支从 §2.1 到 §2.5 恰好按「3D 结构的显式程度」递减排列：辐射场（隐式但完整）→ pointmap（显式几何、无外观）→ Gaussian（显式几何+外观）→ mesh/SDF（显式表面）→ 无 3D。读到 §2.5 时读者会自然发问「3D 表示到底是必需品还是拐杖」，而 LVSM 就是这个问题的实验答案。这个提问顺序是分类学设计出来的，不是偶然。
- **同一个 backbone 可以横跨两支，接缝清晰可见**。§2.3.1 的「Pre-trained Reconstruction Models」子段落把 Splatt3R / NoPoSplat / SmileSplat / PREF3R 全部标为「以 pointmap 模型为骨架」——**这一段是整篇综述里信息密度最高的地方**，因为它显式画出了 §2.2 与 §2.3 之间的依赖箭头：pointmap 线做几何，Gaussian head 补外观。本仓库的 HunyuanWorld-Mirror 正是这条接缝在 2025 年的延续。
- **cost volume 这个古老结构在三支里各活了一次**（§2.1.3 的 MVSNeRF、§2.3.1 的 MVSplat、§2.4.3 的 C2F2NeUS）。按表示切之后这个跨支重复的模式反而更醒目，因为它在三张不同的表里都出现。§5.2 顺势提出一个很有意思的猜想：现代 full-attention 前馈模型可能「spontaneously learn an approximation of such cost volumes」。

#### 这个切法掩盖了什么

- **掩盖了「因果性 / 有界内存」这条本仓库最关心的轴。** 综述把 Spann3R / MUSt3R / CUT3R / Point3R / Driv3R 全部塞进 §2.2 的一个段落（关键词 memory mechanism），把 STream3R / SLAM3R 放进 §3.9，把长上下文困难放进 §5.4。**这条轴在综述里被切成了三段、分散在三个章节**，读者很难看出它是一条统一的技术线。而本仓库对这条线的分析密度最高（CUT3R / STream3R / StreamVGGT / WinT3R / TTT3R / MUSt3R / Spann3R / R³ / LingBot-Map 九篇），本仓库的隐式分类学实际把「怎么处理无界输入」当第一层。**这是本篇与本仓库最本质的方法论分歧，比任何具体归类差异都重要。**
- **掩盖了「监督目标形式」的差异。** VGGT 的绝对位姿、 $\pi^3$ 的全对相对损失、R³ 的相对边输出，在综述的分类学里全都是「§2.2 Pointmap」。只有 §3.1 用一句话提到 $\pi^3$ 的相对位姿。但本仓库的分析显示这个维度能解释长序列上的性能差异（见 [2026-r3.md](2026-r3.md) 的消融）。按表示切必然看不见这一层，因为这些方法的输出表示确实相同。
- **掩盖了训练数据与算力规模的作用。** 综述在 §4.1 列了 34 个数据集，但没有任何一处把方法按「训练数据规模」组织。而 2025–2026 年这条线上最大的变量之一恰恰是数据规模（LingBot-Map 的上百 GPU + 内部数据 vs R³ 的 6×48GB + 全公开数据）。综述的分类树里这个变量完全不可见。
- **掩盖了「表示可以是中间产物」这件事**。HunyuanWorld-Mirror、Depth Anything 3、MapAnything 这类「any-prior in, any-geometry out」的方法，表示不是它们的身份特征而是可切换的输出端口。综述的第一层切分对这类方法失效——这也是为什么它们（发表时间之外）本就难以被归类。

### 2.3 形式化归纳

> ⚠️ **以下公式全部为「非原文公式，为本仓库理解方便所作归纳」。** 原综述除了 §4.2 的评测指标定义（如 abs rel 误差 $|y - \hat y| / y$ ）之外，**没有给出任何统一的方法形式化**——它用自然语言与图示描述框架。本节把五支的差异压成四个式子，目的是让本仓库后续单篇分析能引用一套一致的符号。**引用时务必注明这是本仓库的归纳，不是综述的贡献。**

设输入为 $N$ 张图像 $\mathcal{I} = \{I\_1, \dots, I\_N\}$ ，可选的位姿/内参先验为 $\mathcal{P} = \{P\_i\}$ （pose-free 设置下 $\mathcal{P} = \varnothing$ ），目标视点为 $P\_{\mathrm{tgt}}$ 。

**公式 (1)（本仓库归纳）：前馈范式的定义**

$$\mathcal{S} = f_{\theta}(\mathcal{I},\,\mathcal{P}), \qquad \text{s.t. } \theta \text{ fixed at inference}$$

- 符号： $f\_\theta$ 是训练好的网络； $\mathcal{S}$ 是场景表示或直接的输出； $\theta$ 在推理时**不更新**。
- 作用：这一条就是综述对 feed-forward 的全部定义（「single forward pass, without per-scene iterative optimization」）的形式化。它同时解释了两个排除判断：3DGS 本体与 Instant-NGP 被排除，是因为它们要解 $\min\_{\mathcal{S}} \mathcal{L}(\mathcal{S}; \mathcal{I})$ ，优化变量是 $\mathcal{S}$ 而非 $\theta$ ；而 DUSt3R 的 global alignment 属于**推理后处理**而非 per-scene 训练，所以仍算前馈（综述接受这个宽松解释，Table 3 里把 `DUSt3R-GA` 标为 `Optim.` 类型正是在提醒这一点）。

**公式 (2)（本仓库归纳）：五支的差异全在 $\mathcal{S}$ 的类型上**

$$\mathcal{S} \in \Big\{\underbrace{F_{\sigma,c}: \mathbb{R}^3\!\times\!\mathbb{S}^2 \to \mathbb{R}^4}_{\text{NeRF}},\;\; \underbrace{\{X_i \in \mathbb{R}^{H\times W\times 3}\}}_{\text{pointmap}},\;\; \underbrace{\{(\mu_k, \Sigma_k, \alpha_k, c_k)\}_{k=1}^{K}}_{\text{3DGS}},\;\; \underbrace{(V,\,E) \text{ or } F_{\mathrm{sdf}} \text{ or } F_{\mathrm{occ}}}_{\text{mesh/SDF/occupancy}},\;\; \underbrace{\varnothing}_{\text{3D-free}} \Big\}$$

- 符号： $F\_{\sigma,c}$ 是把位置+方向映到密度与颜色的辐射场； $X\_i$ 是第 $i$ 视图的 pixel-aligned 点图（每像素一个 3D 坐标）； $(\mu\_k, \Sigma\_k, \alpha\_k, c\_k)$ 是第 $k$ 个 Gaussian 的均值、协方差、不透明度与颜色； $(V, E)$ 是网格的顶点与边； $F\_{\mathrm{sdf}}, F\_{\mathrm{occ}}$ 是有符号距离场与占据场； $\varnothing$ 表示不产生可复用的 3D 中间体。
- 作用：这一条把 §2.1 的话「representations determine how 3D structure and appearance are modeled and rendered」变成可检查的判据。**注意两件事**：其一，pointmap 的类型里**没有颜色项**，这就是为什么 §2.3.1 那批方法必须在 pointmap 骨架上另接 Gaussian head——几何与外观在类型层面就是分开的；其二，3D-free 支的 $\mathcal{S} = \varnothing$ 说明它跳过了 (2)，直接走 (4)。

**公式 (3)（本仓库归纳）：有 3D 表示的四支，渲染是第二步**

$$\hat{I}_{\mathrm{tgt}} = g\big(\mathcal{S},\,P_{\mathrm{tgt}}\big), \qquad g \in \{g_{\mathrm{vol}},\; g_{\mathrm{rast}},\; g_{\mathrm{mesh}}\}$$

- 符号： $g\_{\mathrm{vol}}$ 是体渲染（沿光线积分，NeRF 与 SDF 支用）； $g\_{\mathrm{rast}}$ 是光栅化（3DGS 支用）； $g\_{\mathrm{mesh}}$ 是图形管线栅格化（mesh 支用）。 $g$ **不含可学习参数**（或只含极少），这是与 (4) 的关键区别。
- 作用：解释了为什么综述把「渲染方式」当作表示的附属属性而不是独立分类维度——因为 $g$ 由 $\mathcal{S}$ 的类型唯一决定。也解释了 §5.2 的精度讨论：前馈方法的误差全部集中在 $f\_\theta$ ，因为 $g$ 是确定性的。同时 pointmap 支在这个式子里**没有对应的 $g$** ，因为它的输出就是几何本身，不经过渲染——这在形式上再一次说明 pointmap 支与其他三支不同类。

**公式 (4)（本仓库归纳）：3D-free 支把 (2)(3) 合并成一步**

回归式：

$$\hat{I}_{\mathrm{tgt}} = h_{\phi}\big(\mathcal{I},\,\mathcal{P},\,P_{\mathrm{tgt}}\big)$$

生成式：

$$\hat{I}_{\mathrm{tgt}} \sim p_{\phi}\big(\cdot \mid \mathcal{I},\,P_{\mathrm{tgt}}\big)$$

- 符号： $h\_\phi$ 是端到端的可学习渲染函数（SRT / LVSM 的 transformer decoder）； $p\_\phi$ 是条件分布（扩散模型）。**两者都可学习**，这是与 (3) 里确定性的 $g$ 的本质差别。
- 作用：这一条形式化了 §2.5 的二级划分（回归 vs 生成），并解释了 §5.3 free-viewpoint rendering 为什么是开放问题：回归式的 $h\_\phi$ 学的是条件期望 $\mathbb{E}[I\_{\mathrm{tgt}} \mid \mathcal{I}]$ ，在不可见区域这个期望是模糊的均值（综述原文说 regression-based methods「struggles with view extrapolation」）；而生成式的 $p\_\phi$ 能采样出锐利的样本但不保证与输入一致。这是同一个不确定性问题的两种失效方式，也是 LatentSplat 那类「regression + generative 混合」方法的动机所在。

**这四个式子对本仓库的实际用途**：把新论文往 (2) 的类型上一放，就知道它跟哪些既有分析同类；再看它有没有绕过 (3)（如 D4RT 的查询式解码：既不是 (3) 的确定性 $g$ 也不是 (4) 的端到端 $h\_\phi$ ，而是 $\hat{y} = d\_\psi(\mathcal{S}, q)$ 形式的可学习查询解码），就知道它有没有跳出综述的分类学。

### 2.4 覆盖范围与方法论

| 维度 | 内容 |
|---|---|
| **收录时间窗** | 起点明确：「focuses on feed-forward methods developed primarily after the emergence of NeRF in 2020」。更早工作（MVSNet 2018、MPI 2018、Pixel2Mesh 2018、Mesh R-CNN 2019）作为前史被引用但不构成分类支。终点**未交代**——只能从版本时间与最新引文倒推：v5 提交于 2025-12-21，正文最新工作（PE-Fields、PAGE-4D、STream3R、4DGT）为 2025 年下半年，故实际截稿约在 **2025-11 至 2025-12** 之间。 |
| **论文数量** | 参考文献 **303 条**（含数据集、指标、经典方法等非方法类引用）。方法类论文我未逐条计数，按各支点名方法粗估在 200 篇量级。**综述本身没有报告收录篇数**。 |
| **检索 / 筛选方式** | **完全未交代。** 没有检索关键词、数据库、时间范围、纳入排除标准（PRISMA 式流程图之类），也没有说明「representative」与「state-of-the-art」的选择依据。这属于计算机图形学综述（CGF/Eurographics 体例）的常见做法，但读者无法判断覆盖完整性。 |
| **明确声明的排除项** | 仅一处：§2.4.2 排除自动驾驶语义占据预测（「as the focus of this survey is on 3D reconstruction and view synthesis」）。其他排除（如 per-scene 优化方法）由「前馈」定义隐式完成。 |
| **数据集覆盖** | Table 1 汇总 **34 个数据集**（objects / indoor / outdoor × synthetic / real × static / dynamic，加 8 列标注模态：Camera / Point Cloud / Depth / Mesh / LiDAR / Semantic / Mask / Optical Flow）。涵盖 DTU、Pix3D、GSO、OmniObject3D、CO3D、WildRGBD、ShapeNet、MVImgNet、Zeroverse、Objaverse(-XL)、7Scenes、Replica、TUM RGBD、Matterport3D、HyperSim、Dynamic Replica、ScanNet(++)、ARKitScenes、MegaSynth、Virtual KITTI2、KITTI360、Spring、MegaDepth、ACID、MipNeRF360、Tanks&Temples、ETH3D、PointOdyssey、TartanAir、DL3DV-10K、RealEstate10K、BlendedMVS。 |
| **版本演化** | v1 2025-07-19 → v2 2025-07-30 → v3 2025-09-27 → v4 2025-11-04 → v5 2025-12-21。五个版本、跨度五个月。**每版新增了什么、按什么标准新增，论文没有交代**，无法核实。 |

#### 截稿后本仓库已收录但综述未覆盖的论文

这是使用这份分类学时**必须先读的一段**。综述截稿约在 2025-12，本仓库截至 2026-07-31 收录的 44 篇里，以下 **21 篇未被综述覆盖**（含 2025 年下半年发表但未被引用的）：

| 年份 | slug | 为什么它的缺席会让综述的结论失真 |
|---:|---|---|
| 2025 | [2025-depth-anything-3.md](2025-depth-anything-3.md) | depth-ray 统一输出接口。综述 §2.2 的叙事在 VGGT 处收尾，缺了「输出形式本身可以重设计」这一步 |
| 2025 | [2025-mapanything.md](2025-mapanything.md) | metric promptable 几何。综述 §2.2 提到 Pow3R 的先验注入，但缺了 metric 尺度这条线（与 §4.2 的 scale alignment 讨论直接相关） |
| 2025 | [2025-omnivggt.md](2025-omnivggt.md) | any-prior adapter，是 Pow3R/Rig3R 子线的 2025 年终点 |
| 2025 | [2025-hunyuanworld-mirror.md](2025-hunyuanworld-mirror.md) | 同时出 pointmap + 3DGS + NVS，正是 §2.3.1「Pre-trained Reconstruction Models」子线的延续。它的缺席让综述最有价值的那条「pointmap × 3DGS 接缝」看起来停在 2024 年 |
| 2025 | [2025-streamvggt.md](2025-streamvggt.md) / [2025-wint3r.md](2025-wint3r.md) / [2025-ttt3r.md](2025-ttt3r.md) | 三篇都直接回答 §5.4 长上下文问题（因果化、滑窗、测试时训练三种解法）。**综述在 §5.4 提出这个问题时，答案已经出了至少三个** |
| 2025 | [2025-amb3r.md](2025-amb3r.md) | 与 §2.2 memory 子线同题 |
| 2025 | `2025-dens3r` / `2025-4d-lrm`（本篇映射表统计范围之外的新增分析） | 后者是综述 §2.1.3 triplane-LRM 家族的 4D 分支（综述引了 4D-LRM 一次） |
| 2026 | [2026-pi3.md](2026-pi3.md) | **例外：被综述引用了**（作 $\pi^3$ ，§3.1 与 Table 2/4），但本仓库按 2026 计年。这是唯一一个「跨过截稿线仍被覆盖」的 |
| 2026 | [2026-vggt-omega.md](2026-vggt-omega.md) | VGGT scaling + register attention，是 §5.4 长上下文的 scaling 侧答案 |
| 2026 | [2026-r3.md](2026-r3.md) | 相对位姿输出 + 学习置信度。综述 §3.1 只提到 $\pi^3$ 把相对性放进损失，缺了「放进输出」这一步 |
| 2026 | [2026-lingbot-map.md](2026-lingbot-map.md) | 大规模流式建图，是「数据/算力规模」这个综述完全不可见的变量的极端案例 |
| 2026 | [2026-moge3.md](2026-moge3.md) | MoGe 子线续作，2D→3D 稀疏体素细化 |
| 2026 | [2026-foundationgeo.md](2026-foundationgeo.md) | 单目 metric 标定场，桥接 relative→metric，直接回应 §4.2 的 scale ambiguity 讨论 |
| 2026 | [2026-magist3r.md](2026-magist3r.md) | 多智能体协作重建，综述十条任务轴里**没有这一项** |
| 2026 | [2026-d4rt.md](2026-d4rt.md) | 查询式统一 4D 解码。**综述五分支分类学里无对应位置**（见 §2.1 末尾） |
| 2026 | [2026-trust3r.md](2026-trust3r.md)，另有 `2026-glob3r` / `2026-hd-vggt` / `2026-iggt4d` / `2026-vggt-world`（本篇映射表统计范围之外的新增分析） | 2026 年 VGGT 后继群，综述完全未覆盖 |
| 2025 | [2025-e3d-bench.md](2025-e3d-bench.md) | benchmark 类工作，综述分类学里无位置 |

**结论**：这份分类学对 **2020–2025 上半年**的覆盖可信，对 **2025 下半年之后**必须由本仓库自己续写。特别是 §5.4 长上下文这一节，**读综述时要意识到它描述的是 2025-12 的困境，而本仓库已经记录了 5+ 篇针对它的解法**。

<!--SECTION:3-->

## 3. 主要贡献

1. **一套按场景表示切分的五分支分类学，且第二层划分依据各支自选**。这是本篇最实质的贡献：它不强求所有支用同一套子维度（NeRF 按特征维度、3DGS 按输出组织、pointmap 不切），因此每支的子结构都反映了那个社区真实的分化状态。对本仓库的用法是当外部校准尺，见 §2.1 的映射表。
2. **表示 × 任务的双索引**。第 3 章用十条任务轴把同一批论文重排一次，承认了单维分类切不干净。同一篇方法在两章各出现一次这个设计，让「CUT3R 既是 memory 类 pointmap 方法、又是 pose-free 重建、又是动态重建」这种多重身份可见。
3. **显式画出 pointmap 支与 3DGS 支的依赖箭头**（§2.3.1「Pre-trained Reconstruction Models」）。Splatt3R / NoPoSplat / SmileSplat / SelfSplat / PREF3R 被标为以 DUSt3R/MASt3R/Spann3R 为骨架、只接 Gaussian head。这一段是全篇信息密度最高的地方，也是本仓库最该补的缺口所在。
4. **34 个数据集 × 8 种标注模态的矩阵（Table 1）与按任务分类的指标清单（§4.2）**。这两部分的实用价值高于方法综述部分，因为它把「哪个数据集有 LiDAR / 光流 / 语义」这种查表需求一次解决。§4.2 里明确写出 monocular depth 必须做 scale alignment（median scaling 或 least-squares），是本仓库引用任何深度数字时的口径依据。
5. **四条开放问题，其中 §5.4 长上下文给了可复核的量化数字**（VGGT 50 图约 21 GB、150 图约 43 GB、32 视角以上训练在最强 GPU 上仍不可行；CUT3R 式循环推理稳在约 8 GB 但会遗忘）。§5.2 另有一条值得记的猜想：现代 full-attention 前馈模型可能自发学到近似 cost volume 的结构，因此「有潜力匹配甚至超过传统 MVS 精度」——**这同时是对现状的诚实承认：目前前馈方法的深度精度仍逊于显式用全部相机参数的传统 MVS**。
6. **带 §6 社会影响章（应用 / 滥用 / 环境）**，在纯技术综述里不常见。属体例要求，但对需要写伦理声明的场景有参考价值。

<!--SECTION:4-->

## 4. 实验与结果

综述自身不做实验。§4.3 汇总四张表：

| 表 | 任务 | 数据集 | 数字来源（论文明写 "adopted from"） |
|---|---|---|---|
| Table 2 | 相机位姿估计 | Sintel / TUM-dynamics / ScanNet（ATE、RPE-trans、RPE-rot）+ RealEstate10K / Co3Dv2（RRA@30、RTA@30、AUC@30） | $\pi^3$ 、PAGE-4D、STream3R |
| Table 3 | 点图重建 | 7-Scenes / NRGBD（Accuracy、Completion、Normal Consistency，各 mean/median） | CUT3R、STream3R |
| Table 4 | 视频深度 | Sintel / Bonn / KITTI（Abs Rel、 $\delta < 1.25$ ），分 Scale Alignment 与 Scale & Shift Alignment 两栏 | $\pi^3$ |
| Table 5 | 单图新视图合成 | Tanks-and-Temples / RealEstate10K / DL3DV（PSNR、SSIM、LPIPS） | PE-Fields |

综述给出的主要结论：Table 2 里 VGGT 与 $\pi^3$ 领先（相比 DUSt3R / Spann3R「reduce both translation and rotation errors by more than 50%」）；Table 3 里 VGGT 最强（mean accuracy 低于 0.09、NC 0.89），且 stream 类（CUT3R、STream3R）**超过**优化类（DUSt3R-GA、MASt3R-GA）；Table 4 里 $\pi^3$ 最强（Abs Rel 0.21–0.23、 $\delta < 1.25$ 最高至 0.99）；Table 5 里 PE-Fields 最强（PSNR 22.1–22.2、LPIPS 0.15–0.17）。

### 4.1 横向性能对照口径差异

> **这一节的结论直接决定本仓库能不能引用综述的汇总数字。先说答案：不能当独立数据源引用，只能当「谁在哪张表出现过」的索引用。**

**根本问题：四张表的数字全部是二手转载，且各表来源不同。** 论文对每张表都明写 "Results are (mainly) adopted from [...]"——Table 2 来自 $\pi^3$ / PAGE-4D / STream3R 三篇，Table 3 来自 CUT3R / STream3R 两篇，Table 4 来自 $\pi^3$ ，Table 5 来自 PE-Fields。这意味着：

- **同一张表内的行可能来自不同论文的实验**。Table 2 混了三个来源，而这三篇各自的评测脚本、帧采样方式、对齐实现未必一致。综述没有重跑任何方法，也没有说明它如何处理来源冲突（同一方法在两个来源里数字不同时取哪个）。
- **跨表完全不可比**。Table 3（点图）与 Table 4（视频深度）的方法集合重叠但排名不同——VGGT 在 Table 3 第一、在 Table 4 是第二档。这不矛盾，因为任务和口径都不同，但读者容易误读成「排名不稳定」。

**具体的口径不可比之处**（按严重程度排序）：

1. **对齐方式不同，而且综述自己就把它做成了两栏。** Table 4 分 `Scale Alignment` 与 `Scale & Shift Alignment`，同一方法在两栏数字明显不同（如 VGGT 在 Sintel 上 0.299 vs 0.230）。§4.2 明说「A common practice is to perform scale alignment during evaluation, such as median scaling or least-squares fitting」——**median scaling 与 least-squares 是两种不同的对齐，会给出不同的数字，而 Table 4 的列标题没有区分这两种**。引用任何深度数字必须回原论文确认用的是哪一种。
2. **Table 3 里 `Types` 列（Optim. / Stream / Full）把三种输入信息量不同的方法放进同一排名。** `Optim.` 类（DUSt3R-GA、MASt3R-GA、MonST3R-GA）跑了全局对齐后处理；`Stream` 类（Spann3R、CUT3R、STream3R、SLAM3R）是因果的、只能看历史帧；`Full` 类（Fast3R、VGGT）能看全片段。**这三类的输入信息量本身不同，同表排名不构成公平比较**。综述加了 `Types` 列算是给了提示，但结论段仍写「stream-based approaches surpass optimization-based pipelines」——这句话在信息量口径上是成立的（stream 看的更少却做的更好），但读者容易当成无条件优越。
3. **帧数 / 视图数不统一，且表里根本没有这一列。** Sintel、TUM-dynamics、ScanNet 的序列长度在各来源论文里不同（本仓库 [2026-r3.md](2026-r3.md) 记录的口径是 Sintel 50 帧、TUM-dynamics 90 帧、ScanNet 90 帧），但综述的表里**没有帧数列**。而长序列恰恰是这条线上性能差异最大的地方（见 §5.4）。**没有帧数的位姿表基本无法用于工程决策。**
4. **分辨率未交代。** 各方法的推理分辨率（504 长边、518×518、可变长宽比等）差异很大，直接影响精度与显存，表里完全没有这个维度。
5. **数据子集未交代。** ScanNet 有 1613 个场景，各论文取的评测子集（前 N 个场景 / 官方 val split / 随机采样）不同。综述引用二手数字时没有核对子集一致性。
6. **Table 5 混了「重建」与「生成」两类方法却只用 PSNR/SSIM/LPIPS 评。** ZeroNVS、SEVA、GEN3C、PE-Fields 是生成式方法，在不可见区域会**合理但与真值不同**地补全——PSNR 会惩罚这种合理补全。用 PSNR 给生成式方法排名，系统性偏向保守（模糊）的输出。综述在 §5.3 讨论了这个不确定性问题，但 Table 5 的呈现方式与该讨论互相矛盾。
7. **Table 4 里有一处明显的单位错误**：Stream3R 在 Sintel 的 $\delta < 1.25$ 写作 `70.5`，而同列其他方法都是 0–1 之间的小数（如 CUT3R 0.507）。这应是 70.5% 未归一化。**这类错误的存在本身就是「二手转载未统一口径」的证据。**

**本仓库的使用规则（结论）**：

- ✅ **可以用**：把这四张表当作「哪些方法在哪些 benchmark 上被主流认可」的索引；引用 §4.2 的指标定义（RTA / RRA / AUC / Acc / Comp / Chamfer / OA / AJ 的含义）；引用 Table 1 的数据集-模态矩阵。
- ❌ **不能用**：把表里任何数字直接搬进本仓库的对比文档；把「VGGT 在 Table 3 第一」当作 VGGT 优于所有 stream 方法的证据；跨表比较；把 Table 5 的 PSNR 排名当作 NVS 质量的最终结论。
- 📋 **必须做**：本仓库若要建立统一的横向对照，必须**自己指定口径**（固定帧数、固定分辨率、固定对齐方式、固定数据子集）并回到各论文原表取数。这份综述**提供了该做这件事的证据，但没有做这件事**。

<!--SECTION:5-->

## 5. 局限与开放问题

### 综述明确提出的四条开放问题（§5）

1. **§5.1 数据集模态受限。** RealEstate10K、MipNeRF360 等主流 benchmark 只有 RGB，没有深度、LiDAR、语义。Objaverse-XL 有 10.2M 对象但主要是合成 mesh。当前做法是把多个数据集拼起来，但这「inevitably introduces domain shifts and annotation inconsistencies」。动态场景尤其严重：同时具备同步 RGB + 深度 + 光流 + 3D motion 的数据集远少于静态的，且多数动态数据集只覆盖相机运动或物体运动之一。**核心诉求是「a unified protocol」下采集的多模态对齐数据。**
2. **§5.2 重建精度仍不及传统 MVS。** 论文写得很直白：前馈方法的深度精度「is still inferior to traditional multiview stereo methods that explicitly utilize camera parameters for all input frames」。给出的猜想是 self-attention 理论上能近似甚至超过 cost volume 的表达能力（「might spontaneously learn an approximation of such cost volumes」），路径是更多高质量数据 + 把显式相机参数注入 backbone（点名 Diffusion Transformer 作为一种可能）。**这条对本仓库有直接价值：它是「为什么还需要 MapAnything / FoundationGeo 这种显式注入 metric 与内参的方法」的最好论证。**
3. **§5.3 自由视点渲染。** 远离训练视角时出现 disocclusion、几何不确定、泛化不足，表现为模糊 / ghosting / 几何错误。根因是现有方法依赖局部一致性、无法为遮挡区域推断合理内容；view-dependent 效果与复杂光路进一步加剧。
4. **§5.4 长上下文输入（本仓库最该跟的一条）。** full attention 导致 token 数与算力急增（论文原文用词是「cubic increase」——**这个措辞我认为不准确，attention 对 token 数是二次的，token 数对视图数是线性的，所以整体是二次而非三次；这处可能是笔误**）。给出的具体数字可复核：VGGT 推 50 图约 21 GB、150 图（即使用 FlashAttention2）约 43 GB；**32 视角以上的训练「remains infeasible even on the most powerful GPUs」**。循环方案（点名 CUT3R）把推理显存压在约 8 GB，但「suffers from forgetting previously seen information」，视图数增加时性能显著退化。

### 我判断的综述自身局限

- **检索方法论完全缺失，覆盖完整性无法评估。** 没有关键词、数据库、纳入排除标准、也没有报告收录篇数。这是与系统性综述（systematic review）的实质差别——读者只能相信作者的选择，不能核验。
- **每篇方法平均 1–3 句，深度不足以支撑技术决策。** DUSt3R 这种被引 36 次的承重节点也只有约 3 句描述（transformer encoder-decoder、两张 pixel-aligned pointmap、无位姿）。想知道「为什么 confidence-weighted loss、为什么两个 decoder 分支不对称」必须回原论文。**这是综述的定位而非缺陷，但用它替代单篇阅读会出错。**
- **§4.3 的性能汇总是二手转载且口径未统一**（详见 §4.1）。这是我认为最需要警示的一条：一份综述最容易被引用的部分恰恰是最不可靠的部分。
- **「因果性 / 有界内存」这条轴被切成三段散落在 §2.2、§3.9、§5.4**，看不出它是一条统一技术线（详见 §2.2）。
- **分类学对 2026 年的方法已经开始失效**：D4RT 式查询解码在五分支里无位置；benchmark 类工作无位置；「表示可切换」的 any-prior 方法（Depth Anything 3、MapAnything、HunyuanWorld-Mirror）在按表示切的框架下难以归类。
- **时效边界未标注。** 论文没有交代截稿日期，v1→v5 各版新增了什么也未说明。读者若不自己核版本时间，很容易把它当成「当前」的地图。
- **表 4 存在一处未归一化的数字**（Stream3R 的 $\delta<1.25$ 写作 70.5），说明二手转载缺少一致性检查。
- **篇幅分配可能反映作者研究重心而非领域权重**（3DGS 与 3D-free 最详，pointmap 最简）。这一条是我的推测，不是论文的问题。

<!--SECTION:谱系-->

## 方法谱系

> 综述没有「前作」，这里记录它**依赖并组织**的关键节点（与 frontmatter 的 `builds_on` 一致）。

- 分类支的定义性节点：[NeRF](2020-nerf.md)（§2.1 整支的定义，也是综述时间起点 2020 的理由）、[3D Gaussian Splatting](2023-3dgs.md)（§2.3 整支的定义）
- 被组织的承重节点：[DUSt3R](2023-dust3r.md)（§2.2 开篇，全文被引 36 次，是综述里出现频率最高的方法）、[VGGT](2025-vggt.md)（§2.2 的收尾节点，同时是 §4.3 两张表的最强项与 §5.4 的量化对象）
- 作为被替代范式的对照：[COLMAP](2016-colmap.md)（引作 [SF16]，代表 per-scene 优化的 SfM 流水线；§5.2 又把传统 MVS 当作前馈方法尚未超越的精度上界）
- 在 §3.1 被单独表扬的方法：[π³](2026-pi3.md)（唯一跨过综述截稿线仍被覆盖的本仓库 2026 年论文）
- 其余被点名的本仓库论文完整清单见 §2.1 的映射表

<!--SECTION:6-->

## 6. 与相似方法 / 综述对比

### 6.1 与本仓库 `comparisons/3d-reconstruction/development-survey.md` 的对比

> **(c) 时间轴划分的异同。** 先读了 [development-survey.md](../../comparisons/3d-reconstruction/development-survey.md)（本仓库自建的发展全景，2000→2026）。

| 维度 | 本综述（arXiv 2507.14501v5） | 本仓库 development-survey.md |
|---|---|---|
| **组织的第一维** | **场景表示**（五分支），时间只作为 Fig. 1 的可视化辅助 | **时间**（四个分期），表示不作为分类维度 |
| **时间起点** | 2020（NeRF），更早只作前史 | 2000（经典多视图几何），SIFT/KinectFusion/COLMAP 是正式节点 |
| **分期划分** | 无显式分期，Fig. 1 时间轴按方法分支着色 | 四期：经典多视图几何 2000–2019 / 神经渲染兴起 2020–2022 / 显式表示与前馈范式 2023 / 前馈几何基础模型爆发 2024–2026 |
| **终点** | 约 2025-12（未明说） | 2026-07 |
| **广度 vs 深度** | 广：六种表示 + 十条任务轴 + 303 条引用，每篇 1–3 句 | 窄：只跟前馈几何这一支（pointmap 线为主），每篇有 200–330 行独立分析 |
| **对 3DGS / NVS / 生成的覆盖** | 三支占全章一半以上篇幅 | **几乎不覆盖**（只有 3DGS 本体一篇，无前馈 3DGS、无 3D-free） |
| **对因果 / 流式的态度** | 埋在 §2.2 一段 + §3.9 + §5.4，不构成一级结构 | **是主线之一**：streaming 分支单独成群（CUT3R / STream3R / StreamVGGT / WinT3R / TTT3R / MUSt3R / Spann3R / R³ / LingBot-Map） |

**三处实质分歧**：

1. **2023 年的定位不同。** 本仓库把 2023 单独设为一个分期（「显式表示与前馈范式」，含 3DGS 与 DUSt3R 两个节点），理由是这一年同时出现了「显式表示」与「前馈无位姿」两个转折。综述**不把 2023 当转折点**——在它的框架里 DUSt3R 只是 §2.2 这一支的起点，3DGS 甚至不属于前馈方法（因为要 per-scene 优化）。**我认为本仓库的分期在这一点上更准确**：2023 是两条独立主线的共同起点，把它们分到不同的表示支会掩盖这个时间上的巧合并非巧合（3DGS 提供了快速可微渲染，DUSt3R 提供了快速几何，两者合流就是 §2.3.1 那批 Splatt3R 类方法）。
2. **前馈的起点判断不同。** 综述把起点定在 2020（NeRF 之后），前馈 NeRF（PixelNeRF 2021）是这条线的第一批。本仓库的时间轴上 2020–2022 是「神经渲染兴起」期，前馈范式要到 2023 的 DUSt3R 才算开始。**这个分歧是真实的且综述更准确**：PixelNeRF 已经完全满足前馈定义（单次前向、无 per-scene 优化），本仓库因为不覆盖前馈 NeRF 支而在时间轴上少了 2021–2022 这一段前馈史。这是本仓库应当修正的地方（进 §8）。
3. **2024–2026 的处理方式相反。** 本仓库把这三年合并为一期「前馈几何基础模型爆发」，用密集的论文清单体现；综述则把这三年的工作按表示打散到五支。对本仓库读者而言，综述的处理**降低了这一段的可读性**——你无法从综述里看出 2024–2025 发生了一次范式集中，因为这次集中恰好全部落在 §2.2 这一支的一个段落里。

**两者的关系是互补，不是竞争**：development-survey.md 提供纵向深度与时间感（本仓库擅长的），本综述提供横向广度与外部校准（本仓库缺的）。**建议在 development-survey.md 里加一个「外部分类学参照」小节链回本篇**，并明确写出本仓库有意不覆盖的三支（前馈 NeRF、前馈 3DGS、3D-free）——这样「缺口」就从疏漏变成声明过的边界。

### 6.2 与其他相似综述的关系

综述本身**没有 related-surveys 小节**，也没有与其他 feed-forward 3D 综述做对比（这是它的一个体例缺失）。以下是我的判断，不来自原文：

| 对比对象 | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| **本篇** | — | 按表示切五支 + 十条任务轴，覆盖重建与生成两侧，截稿约 2025-12 | 需要一份跨表示的完整地图；需要 34 个数据集的模态对照表；需要确认某方法属于哪个社区 |
| **本仓库 [development-survey.md](../../comparisons/3d-reconstruction/development-survey.md)** | 都覆盖前馈几何主线 | 按时间切，只跟 pointmap 线，每篇有深度分析，跟到 2026-07 | 需要知道某个技术节点的前后因果；需要判断读哪篇论文；需要 2026 年的最新状态 |
| **本仓库 [3d-reconstruction.md](../../learning/3d-reconstruction.md) 等 learning 文档** | 都做知识组织 | 组织的是概念而非论文 | 需要补基础而非追踪前沿 |
| **NeRF / 3DGS 专项综述（本仓库未收录）** | 表示层面重叠 | 那些综述覆盖 per-scene 优化方法（本篇按定义排除） | 需要了解优化式方法的细节时 |

<!--SECTION:7-->

## 7. 复现判断

**n/a —— 综述论文，无代码、无权重、无可复现的实验。**

- Git 地址：无。项目页 <https://fnzhan.com/projects/Feed-Forward-3D> 只提供论文与图，**未提供论文列表的结构化数据**（无 awesome-list 式仓库、无 BibTeX 导出、无可下载的分类表）。
- 是否开源：n/a。frontmatter 的 `open_source: false` / `license: "n/a（综述论文）"` 是正确口径，不需要修改。
- §4.3 的四张表**不可复现**：数字是二手转载（见 §4.1），综述没有跑任何实验，也没有发布评测脚本。

**那么应该怎么用它？** 三种正确用法，按价值排序：

1. **当外部分类学校准尺。** 拿本仓库的论文清单去对 §2.1 的映射表，定期检查有没有新的支出现、有没有仓库缺的支。这是本篇对本仓库的核心价值，也是 §2.1 与 §8 存在的理由。
2. **当索引查表。** 需要「epipolar 类前馈 3DGS 有哪些方法」「哪个数据集有 LiDAR 标注」「AJ 指标怎么定义」这类问题时，直接查 §2.3.1 / Table 1 / §4.2，比搜索快。
3. **当开放问题的时间戳。** §5 四条问题代表 2025-12 领域公认的困境。本仓库可以拿它当基线，逐条标注「本仓库已收录哪些论文在回答这一条」——§5.4 长上下文这条已经有至少 5 篇答案（StreamVGGT / WinT3R / TTT3R / R³ / VGGT-Ω / LingBot-Map）。这个映射本身就是一份有价值的 research gap 追踪。

**不应该做的**：把 §4.3 的数字搬进本仓库的对比文档（见 §4.1 的禁用清单）；把它当作单篇论文的替代阅读；把它当作 2026 年的现状描述。

<!--SECTION:8-->

## 8. 后续动作

> 索引（papers / directions / methods / timeline / landmarks / comparisons）由 `python3 scripts/build_indices.py` 从 frontmatter 生成，本节只留需要人做判断的动作。

### 8.1 仓库缺口清单（来自 §2.1(b)，这是本篇最主要的产出）

**优先级 P0 —— pointmap × 3DGS 的接缝，本仓库缺了整条**

- [ ] **Splatt3R**（MASt3R + Gaussian head，pose-free 前馈 3DGS 的起点）
- [ ] **NoPoSplat**（MASt3R backbone，canonical space 里出 Gaussian，无需真值位姿与深度）
- [ ] 补完这两篇后，[2025-hunyuanworld-mirror.md](2025-hunyuanworld-mirror.md) 的谱系才有根可挂

**优先级 P1 —— 前馈 3DGS 主线**

- [ ] **PixelSplat**（epipolar 解尺度歧义，概率深度分布当 Gaussian 位置；这条线的起点）
- [ ] **MVSplat**（plane-sweeping cost volume，被后续大量继承）
- [ ] **GS-LRM**（transformer 化的 per-pixel Gaussian 预测，序列到序列范式）
- [ ] **AnySplat**（把可变视图数的 Gaussian map 体素化，稀疏/稠密统一）

**优先级 P1 —— 前馈 NeRF 的历史根**

- [ ] **PixelNeRF**（前馈 NeRF 起点；「conditional NeRF + pixel-aligned features」这个配方影响了后面所有 pixel-aligned 方法，包括 pointmap 线。**补它同时能修正本仓库时间轴上 2021–2022 缺失的那段前馈史**，见 §6.1 分歧点 2）
- [ ] **LRM**（triplane + 大 transformer，是 GS-LRM / MeshLRM / 4D-LRM 整个家族的根；本仓库已有 4D-LRM 分析却没有它的根）
- [ ] **MVSNeRF**（cost volume 进 NeRF，与 §5.2 的「self-attention 是否自发学到 cost volume」猜想直接相关）

**优先级 P2 —— 3D-free 支（最大空白，但与仓库主线距离较远）**

- [ ] **LVSM**（拿掉全部几何设计、纯 transformer 回归目标视图像素；是「3D 表示是否必需」这个问题的最强反方证据，单篇价值最高）
- [ ] **SRT**（回归式视图合成起点）
- [ ] **PE-Fields**（综述 Table 5 的最强项）
- [ ] **CAT3D / GEN3C**（多视图 / 视频扩散做 NVS 的代表）

**明确决定不补**

- [ ] 在 comparisons 里写明边界：**§2.4 其他 3D 表示（mesh / occupancy / SDF）整支不覆盖**，理由是偏 object-level 生成，与本仓库场景级重建关注点距离最远。把它从「疏漏」改成「声明过的边界」。

### 8.2 结构性动作

- [ ] 在 [comparisons/3d-reconstruction/development-survey.md](../../comparisons/3d-reconstruction/development-survey.md) 加「外部分类学参照」小节，链回本篇，并写明本仓库有意不覆盖的三支（前馈 NeRF、前馈 3DGS、3D-free）与已声明放弃的一支（mesh/SDF/occupancy）
- [ ] 修正 development-survey.md 的分期：把前馈范式起点从 2023（DUSt3R）前移或补注 2021（PixelNeRF），理由见 §6.1 分歧点 2
- [ ] 建一份「§5 开放问题 → 本仓库已有答案」的映射（§5.4 长上下文已有 5+ 篇：StreamVGGT / WinT3R / TTT3R / R³ / VGGT-Ω / LingBot-Map；§5.2 精度已有 MapAnything / FoundationGeo；§5.1 与 §5.3 本仓库暂无对应）
- [ ] 考虑新增一条分类轴到本仓库自己的组织方式里：**「怎么处理无界输入」**（离线全上下文 / 循环隐状态 / 因果 attention + 显式 bank / 滑窗 / 测试时训练）。这是综述掩盖而本仓库实际最关心的轴，见 §2.2
- [ ] 为 D4RT 式「查询解码」在本仓库分类里留位置——它在综述五分支里无处安放，说明本仓库需要一个综述没有的维度

### 8.3 使用规范（需要写进 CONTRIBUTING 或 comparisons 的约定）

- [ ] **禁止引用本综述 §4.3 的任何数字**作为本仓库对比文档的数据源（理由见 §4.1）。若需横向对照，必须自定口径并回各论文原表取数
- [ ] 引用本篇 §2.3 的四个公式时，**必须注明「非原文公式，为本仓库理解方便所作归纳」**

<!--SECTION:Sources-->

## Sources

- Paper: <https://arxiv.org/abs/2507.14501>
- PDF: <https://arxiv.org/pdf/2507.14501>
- arXiv HTML v5: <https://arxiv.org/html/2507.14501v5>（本篇正文、章节结构、Table 1–5 与 §5 开放挑战的数字均从此版核取）
- Project page: <https://fnzhan.com/projects/Feed-Forward-3D>
- 版本历史（arXiv abs 页 Submission history）：v1 2025-07-19 / v2 2025-07-30 / v3 2025-09-27 / v4 2025-11-04 / v5 2025-12-21
- 本仓库对照文件：[comparisons/3d-reconstruction/development-survey.md](../../comparisons/3d-reconstruction/development-survey.md)
