# 前沿扫描摘要 — 2026-07-27（会议渠道审计补漏）

**触发原因**：用户指出 D4RT（arXiv 2512.08924，Google DeepMind，**CVPR 2026 Best Paper**）未被前两轮扫描捕获。审计确认这不是偶发漏检，而是会议渠道的系统性失效。

9-agent 定向审计：CVPR 2026/2025、ICCV 2025、ECCV 2026、NeurIPS 25/26、ICLR/ICML 2026、SIGGRAPH 25/26、3DV 2026 的**官方奖项页与 oral/accepted 列表** + 谱系直系后代（逐个查原作者 Scholar/GitHub releases）+ 工业实验室发布页（DeepMind/FAIR/NVIDIA/MSR/Apple）。

候选 182 → 去重后 on-topic 真遗漏 **124 篇**（已入库 8 篇、已登记 23 篇被差分过滤）。arXiv API 核实：**0 个假 id**，2 篇标题副标题级轻微不匹配（POMATO 2504.05692 / Rig3R 2506.02265，id 本身正确）。120 篇有规范 id 的已 record 入 scan-history。

## 漏检根因

前两轮的会议 agent 走的是 **arXiv 关键词搜索 + 泛化会议名**，未系统读官方 awards 页与 openaccess/openreview 的 accepted/oral 列表。后果：

- **SIGGRAPH / 3DV 从未被扫过** —— 这两个社区非 arXiv-first，漏得最彻底（各漏一篇 Best Paper）。
- **ICLR / ICML oral 与 NeurIPS spotlight** 几乎全漏（arXiv 上不显眼，但学术权重高）。
- **ECCV 2026 accepted list** 大面积漏（本次 3d-reconstruction 非奖项漏项中近半为 ECCV 2026）。
- **谱系直系后代**未逐个追原作者产出，导致 MoGe-1、MASt3R-SLAM、MUSt3R 这类承重节点缺失。

## 一、奖项 / Oral / Spotlight 级漏项（40 篇）

| arXiv | 奖项 | 方向 | 标题 | code |
|---|---|---|---|---|
| 2502.12894 | **best-paper** | 3d-reconstruction | CAST: Component-Aligned 3D Scene Reconstruction from an RGB Image | coming-soon |
| 2512.04213 | **best-paper** | 3d-reconstruction | Look Around and Pay Attention: Multi-camera Point Tracking Reimagined with Tra | [repo](https://github.com/ostadabbas/Look-Around-and-Pay-Attention-LAPA-) |
| 2512.08924 | **best-paper** | 3d-reconstruction | Efficiently Reconstructing Dynamic Scenes One D4RT at a Time | none-found |
| 2412.12392 | ~~best-paper-honorable~~ → **CVPR 2025 Highlight + Best Demo HM** | 3d-reconstruction | MASt3R-SLAM: Real-Time Dense SLAM with 3D Reconstruction Priors | [repo](https://github.com/rmurai0610/MASt3R-SLAM) |
| 2505.00702 | **best-paper-honorable** | 3d-reconstruction | RayZer: A Self-supervised Large View Synthesis Model | [repo](https://github.com/hwjiang1510/RayZer) |
| 2511.16624 | **best-paper-honorable** | 3d-reconstruction | SAM 3D: 3Dfy Anything in Images | [repo](https://github.com/facebookresearch/sam-3d-objects) |
| 2412.03572 | **best-paper-honorable** | world-models | Navigation World Models | [repo](https://github.com/facebookresearch/nwm) |
| 2410.17242 | **oral** | 3d-reconstruction | LVSM: A Large View Synthesis Model with Minimal 3D Inductive Bias | [repo](https://github.com/haian-jin/LVSM) |
| 2410.19115 | **oral** ⚠ | 3d-reconstruction | MoGe: Unlocking Accurate Monocular Geometry Estimation for Open-Domain Images  | [repo](https://github.com/microsoft/MoGe) |
| 2410.24207 | **oral** | 3d-reconstruction | No Pose, No Problem: Surprisingly Simple 3D Gaussian Splats from Sparse Unpose | [repo](https://github.com/cvg/NoPoSplat) |
| 2412.03079 | **oral** | 3d-reconstruction | Align3R: Aligned Monocular Depth Estimation for Dynamic Videos | none-found |
| 2412.09401 | **oral** | 3d-reconstruction | SLAM3R: Real-Time Dense Scene Reconstruction from Monocular RGB Videos | [repo](https://github.com/PKU-VCL-3DV/SLAM3R) |
| 2412.09621 | **oral** | 3d-reconstruction | Stereo4D: Learning How Things Move in 3D from Internet Stereo Videos | none-found |
| 2501.10357 | **oral** | 3d-reconstruction | Zero-Shot Monocular Scene Flow Estimation in the Wild | none-found |
| 2501.14914 | **oral** | 3d-reconstruction | Light3R-SfM: Towards Feed-forward Structure-from-Motion | none-found |
| 2503.14483 | **oral** | 3d-reconstruction | Multi-view Reconstruction via SfM-guided Monocular Depth Estimation | none-found |
| 2503.21761 | **oral** | 3d-reconstruction | Uni4D: Unifying Visual Foundation Models for 4D Modeling from a Single Video | none-found |
| 2509.25413 | **oral** | 3d-reconstruction | DepthLM: Metric Depth From Vision Language Models | none-found |
| 2510.13063 | **oral** | 3d-reconstruction | True Self-Supervised Novel View Synthesis is Transferable | none-found |
| 2510.13454 | **oral** | 3d-reconstruction | Text-to-3D by Stitching a Multi-view Reconstruction Network to a Video Generat | none-found |
| 2603.07660 | **oral** ⚠ | 3d-reconstruction | Holi-Spatial: Evolving Video Streams into Holistic 3D Spatial Intelligence | none-found |
| 2412.09072 | **oral** | image-matching | Cross-View Completion Models are Zero-shot Correspondence Estimators | none-found |
| 2501.09898 | **oral** | image-matching | FoundationStereo: Zero-Shot Stereo Matching | [repo](https://github.com/NVlabs/FoundationStereo) |
| 2501.14945 | **oral** | image-matching | MATCHA: Towards Matching Anything | none-found |
| 2503.16429 | **oral** | vision-foundation-models | Sonata: Self-Supervised Learning of Reliable Point Representations | [repo](https://github.com/Pointcept/Pointcept) |
| 2504.13181 | **oral** | vision-foundation-models | Perception Encoder: The best visual embeddings are not at the output of the ne | [repo](https://github.com/facebookresearch/perception_models) |
| 2504.14032 | **oral** | vision-foundation-models | LoftUp: Learning a Coordinate-Based Feature Upsampler for Vision Foundation Mo | [repo](https://github.com/andrehuang/loftup) |
| 2501.05446 | **oral** | visual-localization | Relative Pose Estimation through Affine Corrections of Monocular Depth Priors | none-found |
| 2509.18350 | **oral** | visual-localization | OrthoLoC: UAV 6-DoF Localization and Calibration Using Orthographic Geodata | none-found |
| 2510.18135 | **oral** | world-models | World-in-World: World Models in a Closed-Loop World | none-found |
| 2603.04553 | **oral** | world-models | Latent Particle World Models: Self-supervised Object-centric Stochastic Dynami | none-found |
| 2506.08015 | **spotlight** | 3d-reconstruction | 4DGT: Learning a 4D Gaussian Transformer Using Real-World Monocular Videos | [repo](https://github.com/facebookresearch/4dgt) |
| 2507.02705 | **spotlight** | 3d-reconstruction | SIU3R: Simultaneous Scene Understanding and 3D Reconstruction Beyond Feature A | [repo](https://github.com/WU-CVGL/SIU3R) |
| 2509.18090 | **spotlight** | 3d-reconstruction | GeoSVR: Taming Sparse Voxels for Geometrically Accurate Surface Reconstruction | [repo](https://github.com/Fictionarry/GeoSVR) |
| 2512.00771 | **spotlight** | 3d-reconstruction | EAG3R: Event-Augmented 3D Geometry Estimation for Dynamic and Extreme-Lighting | none-found |
| 2603.20176 | **spotlight** | 3d-reconstruction | LagerNVS: Latent Geometry for Fully Neural Real-time Novel View Synthesis | [repo](https://github.com/facebookresearch/lagernvs) |
| 2510.05051 | **spotlight** | image-matching | SegMASt3R: Geometry Grounded Segment Matching | none-found |
| 2505.12477 | **spotlight** | vision-foundation-models | Joint Embedding vs Reconstruction: Provable Benefits of Latent Space Predictio | none-found |
| 2503.07561 | **spotlight** | visual-localization | Alligat0R: Pre-Training Through Co-Visibility Segmentation for Relative Camera | none-found |
| 2511.02329 | **spotlight** | visual-localization | Cycle-Sync: Robust Global Camera Pose Estimation through Enhanced Cycle-Consis | none-found |

⚠ = 奖项/会议未能独立二次确认（agent 报告 venue_confirmed=false），入库前需核。

**2026-07-29 核实 CVPR 2026 官方 awards 页**（`cvpr.thecvf.com/Conferences/2026/News/Best_Papers`），完整名单：

| 奖项 | 论文 |
|---|---|
| Best Paper | Efficiently Reconstructing Dynamic Scenes One D4RT at a Time（**已入库** [2026-d4rt](../../papers/3d-reconstruction/2026-d4rt.md)）|
| Best Student Paper | Native and Compact Structured Latents for 3D Generation |
| Best Paper HM | NitroGen: An Open Foundation Model for Generalist Gaming Agents |
| Best Paper HM | SAM 3D: 3Dfy Anything in Images（arXiv 2511.16624，已 record 未建档）|
| Best Student Paper HM | ChordEdit: One-Step Low-Energy Transport for Image Editing |

由此修正了本表两处：D4RT 的 Best Paper 从「项目页自述」升为**官方确认**；MASt3R-SLAM 的 `best-paper-honorable` 是**误标**——它不在 CVPR 2026 名单中，实为 CVPR 2025 Highlight + Best Demo HM（本报告第二节原本就写对了）。教训：只查 arXiv comments 字段无法确认奖项（D4RT 的 comments 只有项目页链接），必须读会议官方 awards 页；反过来 agent 报的奖项级别也要回官方名单对一遍，别直接进 frontmatter。

### 无 arXiv id（原 4 篇，**2026-07-29 已全部处置**）

- **SAM 3D: 3Dfy Anything in Images** — 不是真欠账：本报告**自身的重复条目**，它在上方奖项表已带 arXiv 2511.16624 并随 120 篇一起 record 过。
- **VGGT-Motion: Motion-Aware Calibration-Free Monocular SLAM for Long-Range Consistency**（ICML 2026 Spotlight）— arXiv API 查到 **2602.05508**，已 record。
- **Track3R: Joint Point Map and Trajectory Prior for Spatiotemporal 3D Understanding**（NeurIPS 2025 Poster）— arXiv API 按标题与全文检索**均无命中**，确认无 arXiv 版本；用占位 id `neurips2025-track3r` record。
- **UniMapping: Unified SLAM Framework for Map-Centric Embodied Perception**（ICML 2026 Spotlight）— 同上确认无 arXiv；用占位 id `icml2026-unimapping` record。

占位 id 走的是 SKILL 第 3 步既有约定（「无 arXiv 的会议论文用 venue-slug 占位」），`_norm_id` 对非 arXiv 格式字符串原样保留，差分照常生效。

## 二、谱系承重缺口（建议优先补）

这些是本仓追踪主线上的直系节点，缺失会让现有对比文档叙事断层：

| arXiv | 论文 | 为什么是承重节点 |
|---|---|---|
| 2410.19115 | **MoGe**（CVPR 2025 Oral） | MoGe 线的根。仓库有 MoGe-3 深度分析却无 MoGe-1/2，affine-invariant pointmap + scale/shift-robust 训练配方出自此篇 |
| 2412.12392 | **MASt3R-SLAM**（CVPR 2025 Highlight + Best Demo HM） | MASt3R → 实时稠密 SLAM 的正统桥梁，~15FPS 无固定相机模型 |
| 2503.01661 | **MUSt3R**（CVPR 2025 Highlight） | Naver 官方多视图扩展，对称架构+多层记忆，是 Spann3R/CUT3R/STream3R 流式记忆family 的直接祖先（已在回填 Tier-1，仍未建档） |
| 2501.14914 | Light3R-SfM（CVPR 2025 Highlight） | 前馈 SfM 分支 |
| 2412.09401 / 2505.12549 / 2507.02863 / 2507.18255 | SLAM3R / VGGT-SLAM / Point3R / LONG3R | 流式与 SLAM 分支成片缺失 |
| 2602.04517 / 2511.18416 / 2512.10935 | S-MUSt3R / 4D-VGGT / Any4D | 直系新代次 |

## 三、非奖项漏项按方向（80 篇）

<details><summary><b>3d-reconstruction</b>（51 篇）</summary>

- `2410.22128` — PF3plat: Pose-Free Feed-Forward 3D Gaussian Splatting — *ICML 2025 (Poster)* — code: https://github.com/cvlab-kaist/PF3plat
- `2412.03526` — Feed-Forward Bullet-Time Reconstruction of Dynamic Scenes from Monocular Videos — *NeurIPS 2025 Poster* — code: none-found
- `2502.12138` — FLARE: Feed-forward Geometry, Appearance and Camera Estimation from Uncalibrated Sparse Views — *CVPR 2025 (poster; not highlight/oral)* — code: none-found
- `2503.14445` — Bolt3D: Generating 3D Scenes in Seconds — *ICCV 2025* — code: none-found
- `2503.16318` — Dynamic Point Maps: A Versatile Representation for Dynamic 3D Reconstruction — *ICCV 2025 Highlight* — code: none-found
- `2503.17316` — Pow3R: Empowering Unconstrained 3D Reconstruction with Camera and Scene Priors — *CVPR 2025 (poster; not highlight/oral)* — code: https://github.com/naver/pow3r
- `2503.24391` — Easi3R: Estimating Disentangled Motion from DUSt3R Without Training — *ICCV 2025* — code: https://github.com/Inception3D/Easi3R
- `2504.01647` — FlowR: Flowing from Sparse to Dense 3D Reconstructions — *ICCV 2025 Highlight* — code: none-found
- `2504.07961` — Geo4D: Leveraging Video Generators for Geometric 4D Scene Reconstruction — *ICCV 2025 Highlight* — code: https://github.com/jzr99/Geo4D
- `2504.13152` — St4RTrack: Simultaneous 4D Reconstruction and Tracking in the World — *ICCV 2025* — code: none-found
- `2505.08239` — ACT-R: Adaptive Camera Trajectories for Single View 3D Reconstruction — *3DV 2026* — code: none-found
- `2505.12549` — VGGT-SLAM: Dense RGB SLAM Optimized on the SL(4) Manifold — *NeurIPS 2025 Poster* — code: https://github.com/MIT-SPARK/VGGT-SLAM
- `2506.05285` — RaySt3R: Predicting Novel Depth Maps for Zero-Shot Object Completion — *NeurIPS 2025 Poster* — code: none-found
- `2506.21348` — PanSt3R: Multi-view Consistent Panoptic Segmentation — *ICCV 2025* — code: none-found
- `2507.02863` — Point3R: Streaming 3D Reconstruction with Explicit Spatial Pointer Memory — *NeurIPS 2025 Poster* — code: https://github.com/YkiWu/Point3R
- `2507.12462` — SpatialTrackerV2: 3D Point Tracking Made Easy — *ICCV 2025* — code: https://github.com/henry123-boy/SpaTrackerV2
- `2507.18255` — LONG3R: Long Sequence Streaming 3D Reconstruction — *ICCV 2025* — code: https://github.com/zgchen33/LONG3R
- `2508.15769` — SceneGen: Single-Image 3D Scene Generation in One Feedforward Pass — *3DV 2026* — code: https://mengmouxu.github.io/SceneGen
- `2509.01584` — ViSTA-SLAM: Visual SLAM with Symmetric Two-view Association — *3DV 2026* — code: https://github.com/zhangganlin/vista-slam
- `2509.19297` — VolSplat: Rethinking Feed-Forward 3D Gaussian Splatting with Voxel-Aligned Prediction — *ECCV 2026* — code: https://github.com/ziplab/VolSplat
- `2509.20607` — Reflect3r: Single-View 3D Stereo Reconstruction Aided by Mirror Reflections — *3DV 2026* — code: https://jingwu2121.github.io/reflect3r/
- `2511.18416` — 4D-VGGT: A General Foundation Model with SpatioTemporal Awareness for Dynamic Scene Geometry Estimation — *arXiv preprint, Nov 2025 (no venue stated)* — code: none-found
- `2512.04012` — Emergent Outlier View Rejection in Visual Geometry Grounded Transformers (RobustVGGT) — *arXiv preprint, Dec 2025 (no venue stated)* — code: none-found
- `2512.04303` — Gamma-from-Mono: Road-Relative, Metric, Self-Supervised Monocular Geometry for Vehicular Applications — *3DV 2026* — code: none-found
- `2512.10685` — Sharp Monocular View Synthesis in Less Than a Second (SHARP) — *ICLR 2026* — code: https://github.com/apple/ml-sharp
- `2512.10935` — Any4D: Unified Feed-Forward Metric 4D Reconstruction — *arXiv preprint, Dec 2025 (no venue stated)* — code: https://github.com/Any-4D/Any4D
- `2512.10950` — E-RayZer: Self-supervised 3D Reconstruction as Spatial Visual Pre-training — *CVPR 2026* — code: none-found
- `2512.11798` — Particulate: Feed-Forward 3D Object Articulation — *CVPR 2026* — code: none-found
- `2602.04517` — S-MUSt3R: Sliding Multi-view 3D Reconstruction — *arXiv preprint, Feb 2026 (no venue stated)* — code: none-found
- `2603.09385` — EventVGGT: Exploring Cross-Modal Distillation for Consistent Event-based Depth Estimation — *ECCV 2026* — code: https://github.com/yinruiRen/EventVGGT
- `2603.25265` — ViewSplat: View-Adaptive 3D Gaussian Splatting for Feed-Forward Synthesis — *ECCV 2026* — code: https://github.com/cvlab-uos/ViewSplat
- `2604.02546` — RGB-Pointmap Pretraining for Unified 3D Scene Understanding (UniScene3D) — *ECCV 2026* — code: https://github.com/Yebulabula/UniScene3D
- `2604.07990` — SceneScribe-1M: A Large-Scale Video Dataset with Comprehensive Geometric and Semantic Annotations — *CVPR 2026* — code: coming-soon
- `2604.08532` — Self-Improving 4D Perception via Self-Distillation (SelfEvo) — *arXiv preprint, Apr 2026 (no venue stated)* — code: none-found
- `2604.18747` — URoPE: Universal Relative Position Embedding across Geometric Spaces — *ECCV 2026* — code: coming-soon
- `2604.19624` — GRAFT: Geometric Refinement and Fitting Transformer for Human Scene Reconstruction — *ECCV 2026* — code: coming-soon
- `2604.19702` — Face Anything: 4D Face Reconstruction from Any Image Sequence — *ECCV 2026* — code: none-found
- `2604.26567` — AirZoo: A Unified Large-Scale Dataset for Grounding Aerial Geometric 3D Vision — *ECCV 2026* — code: coming-soon
- `2605.04527` — Velox: Learning Representations of 4D Geometry and Appearance — *CVPR 2026* — code: https://github.com/apple/ml-velox
- `2605.05207` — Syn4D: A Multiview Synthetic 4D Dataset — *ECCV 2026* — code: none-found
- `2605.25308` — Stabilizing Streaming Video Geometry via Dynamic Feature Normalization (DyFN) — *arXiv preprint, May 2026 (no venue stated)* — code: none-found
- `2606.14307` — Pano3D: Unified 3D Reconstruction and Panoptic Segmentation — *ECCV 2026* — code: none-found
- `2606.29600` — One Scene, Two Depths: Probing Geometric Ambiguity in Monocular Foundation Models — *ECCV 2026* — code: none-found
- `2606.30347` — FFAvatar: Feed-Forward 4D Head Avatar Reconstruction from Sparse Portrait Images — *ECCV 2026* — code: coming-soon
- `2607.00579` — EPO: Boosting 3D Foundation Models with Edge-based Pose Optimization — *ECCV 2026* — code: none-found
- `2607.03891` — BAT3R: Bootstrapping Articulated 3D Reconstruction from 2D Image Collections — *ECCV 2026* — code: coming-soon
- `2607.05347` — WildSplat: Feedforward Gaussian Splatting from Unposed In-the-Wild Images — *ECCV 2026* — code: coming-soon
- `2607.06838` — WildCity: A Real-World City-Scale Testbed for Rendering, Simulation, and Spatial Intelligence — *ECCV 2026* — code: coming-soon
- `2607.08772` — Wat3R: Underwater 3D Geometry Learning without Annotations — *ECCV 2026* — code: https://github.com/LSXI7/Wat3R
- `2607.12000` — MetaView: Monocular Novel View Synthesis with Scale-Aware Implicit Geometry Priors — *ECCV 2026* — code: https://github.com/KlingAIResearch/MetaView
- `2607.17790` — ReViV: Reconstructing the Viewer and the View in 4D from Monocular Egocentric Video — *ECCV 2026* — code: coming-soon

</details>

<details><summary><b>efficient-training-inference</b>（9 篇）</summary>

- `2504.07093` — FlashDepth: Real-time Streaming Video Depth Estimation at 2K Resolution — *ICCV 2025 Highlight* — code: https://github.com/Eyeline-Research/FlashDepth
- `2505.23734` — ZPressor: Bottleneck-Aware Compression for Scalable Feed-Forward 3DGS — *NeurIPS 2025 Poster* — code: https://github.com/ziplab/ZPressor
- `2507.03779` — FastDINOv2: Frequency Based Curriculum Learning Improves Robustness and Training Speed — *NeurIPS 2025 Poster* — code: none-found
- `2512.02541` — AVGGT: Rethinking Global Attention for Accelerating VGGT — *arXiv preprint, Dec 2025 (no venue stated)* — code: none-found
- `2512.04939` — LiteVGGT: Boosting Vanilla VGGT via Geometry-aware Cached Token Merging — *arXiv preprint, Dec 2025 (no venue stated)* — code: none-found
- `2512.13689` — LitePT: Lighter Yet Stronger Point Transformer — *CVPR 2026* — code: none-found
- `2603.19964` — 2K Retrofit: Entropy-Guided Efficient Sparse Refinement for High-Resolution 3D Geometry Prediction — *ECCV 2026* — code: none-found
- `2607.01851` — Geometric Foundation Model Distillation for Efficient Lunar 3D Reconstruction — *ECCV 2026* — code: none-found
- `2607.08771` — ZipDepth: Bringing Lightweight Zero-Shot Monocular Depth Anywhere, on Any Device — *ECCV 2026* — code: https://github.com/fabiotosi92/ZipDepth

</details>

<details><summary><b>image-matching</b>（6 篇）</summary>

- `2506.09278` — UFM: A Simple Path towards Unified Dense Correspondence with Flow — *arXiv preprint, Jun 2025 (v2 Feb 2026, no venue stated)* — code: none-found
- `2507.04839` — RIPE: Reinforcement Learning on Unlabeled Image Pairs for Robust Keypoint Extraction — *ICCV 2025* — code: https://github.com/fraunhoferhhi/RIPE
- `2507.10318` — Mind the Gap: Aligning Vision Foundation Models to Image Feature Matching — *ICCV 2025* — code: none-found
- `2511.18559` — C3Po: Cross-View Cross-Modality Correspondence by Pointmap Prediction — *NeurIPS 2025 Poster* — code: none-found
- `2601.13126` — A Streamlined Attention-Based Network for Descriptor Extraction — *3DV 2026* — code: none-found
- `2604.18744` — Match-Any-Events: Zero-Shot Motion-Robust Feature Matching Across Wide Baselines for Event Cameras — *ECCV 2026* — code: https://github.com/spikelab-jhu/Match-Any-Events

</details>

<details><summary><b>vision-foundation-models</b>（7 篇）</summary>

- `2503.18944` — DINO in the Room: Leveraging 2D Foundation Models for 3D Segmentation — *3DV 2026* — code: https://vision.rwth-aachen.de/ditr
- `2505.03176` — seq-JEPA: Autoregressive Predictive Learning of Invariant-Equivariant World Models — *NeurIPS 2025 Poster* — code: none-found
- `2511.17309` — MuM: Multi-View Masked Image Modeling for 3D Vision — *arXiv preprint, Nov 2025 (no venue stated)* — code: none-found
- `2602.08626` — Revisiting [CLS] and Patch Token Interaction in Vision Transformers — *arXiv preprint, Feb 2026 (no venue stated)* — code: none-found
- `2603.16461` — GAP-MLLM: Geometry-Aligned Pre-training for Activating 3D Spatial Perception in Multimodal LLMs — *ECCV 2026* — code: coming-soon
- `2604.02327` — Steerable Visual Representations — *ECCV 2026* — code: none-found
- `2607.09024` — Video Generation Models are General-Purpose Vision Learners (GenCeption) — *ECCV 2026* — code: coming-soon
  - **分级更正（2026-07-31）：本条应为 Tier-1 待深析，当初列为非奖项漏项是失误。** 摘要直接对标 D4RT、VGGT-Omega、DepthAnything3、SAM 3 做深度/法向/相机位姿/3D 关键点，宣称常超过专用模型且训练数据少 7–500×。若成立，这是对 DUSt3R→VGGT 主线「几何要用几何专用预训练」假设的范式级挑战。方向标签 `vision-foundation-models` 正确——视频生成是预训练手段不是产出，它的对照组是 V-JEPA / VideoMAE 而非视频生成模型。详见 README 待深析节。

</details>

<details><summary><b>visual-localization</b>（2 篇）</summary>

- `2509.23038` — GeLoc3r: Enhancing Relative Camera Pose Regression with Geometric Consistency Regularization — *arXiv preprint, Sep 2025 (v2 Jan 2026, no venue stated)* — code: none-found
- `2512.21078` — UniPR-3D: Towards Universal Visual Place Recognition with Visual Geometry Grounded Transformer — *ECCV 2026* — code: https://github.com/dtc111111/UniPR-3D

</details>

<details><summary><b>world-models</b>（5 篇）</summary>

- `2503.18945` — Aether: Geometric-Aware Unified World Modeling — *ICCV 2025* — code: https://github.com/OpenRobotLab/Aether
- `2511.00088` — Alpamayo-R1: Bridging Reasoning and Action Prediction for Generalizable Autonomous Driving in the Long Tail — *arXiv preprint (NVIDIA, cs.RO)* — code: https://github.com/NVlabs/alpamayo
- `2601.04453` — UniDrive-WM: Unified Understanding, Planning and Generation World Model for Autonomous Driving — *ECCV 2026* — code: coming-soon
- `2603.26599` — VGGRPO: Towards World-Consistent Video Generation with 4D Latent Reward — *ECCV 2026* — code: coming-soon
- `2607.11836` — Cycle-World: Mitigating Error Accumulation in Long-term Video World Models via Reverse-Prediction Cycle Consistency — *ECCV 2026* — code: none-found

</details>

## 四、off-topic 但值得知道的奖项论文（16 篇，未 record）

- **Native and Compact Structured Latents for 3D Generation** — CVPR 2026 Best Student Paper（best-student）：3D asset generation (structured latents, TRELLIS-lineage authorship: Jianfeng Xiang, Jiaolong Yang, Microsoft Research Asia + Tsinghua/Hao Zhao). Gene
- **NitroGen: An Open Foundation Model for Generalist Gaming Agents** — CVPR 2026 Best Paper Honorable Mention（best-paper-honorable）：off-topic — NVIDIA/allied foundation model for generalist game-playing agents (Linxi Fan, Jan Kautz, Ludwig Schmidt, Yejin Choi et al.). Not geometry/
- **ChordEdit: One-Step Low-Energy Transport for Image Editing** — CVPR 2026 Best Student Paper Honorable Mention（best-student）：off-topic — one-step optimal-transport-style image editing. No geometry or matching content. Listed for award-channel completeness only; no KB action 
- **Neural Inverse Rendering from Propagating Light** — CVPR 2025 Best Student Paper（best-student）：off-topic — time-of-flight / transient light-transport inverse rendering, not feed-forward pointmap geometry, matching, VFMs, localization or world mo
- **3D Student Splatting and Scooping** — CVPR 2025 Best Paper Honorable Mention (also award candidate)（best-paper-honorable）：off-topic for the feed-forward geometry focus — it replaces the Gaussian primitive in 3DGS with Student-t 'splatting and scooping' kernels, an optimiz
- **Molmo and PixMo: Open Weights and Open Data for State-of-the-Art Vision-Language Models** — CVPR 2025 Best Paper Honorable Mention (also Oral, award candidate)（best-paper-honorable）：off-topic — open-weights VLM plus dataset, no geometric or dense-correspondence component. Listed only as an official Best Paper Honorable Mention. NO
- **Generative Multimodal Pretraining with Discrete Diffusion Timestep Tokens** — CVPR 2025 Best Student Paper Honorable Mention (also award candidate)（best-student）：off-topic — discrete-diffusion tokenization for multimodal generative pretraining, no geometry or matching content. Listed only for award completeness
- **Generating Physically Stable and Buildable Brick Structures from Text** — ICCV 2025 Best Paper (Marr Prize)（best-paper）：off-topic — text-to-LEGO generation with physics-based stability constraints (CMU/Ramanan/Zhu). Included only because it is the ICCV 2025 Marr Prize a
- **FlowEdit: Inversion-Free Text-Based Editing Using Pre-Trained Flow Models** — ICCV 2025 Best Student Paper（best-student）：off-topic — inversion-free text-based image editing with flow models (Technion). Recorded to document that the ICCV 2025 best student paper falls outs
- **Spatially-Varying Autofocus** — ICCV 2025 Best Paper Honorable Mention (Oral, Track 6A Physical Scene Perception)（best-paper-honorable）：off-topic — computational-photography optics for per-region focus (CMU, O'Toole). Recorded for award-channel completeness; no tracked-direction releva
- **Segment Anything** — ICCV 2025 Best Paper Honorable Mention (retrospective / Helmholtz-style recognition)（best-paper-honorable）：off-topic for feed-forward geometry, but worth knowing: the official CVF ICCV 2025 awards list includes Segment Anything among the best-paper honorabl
- **1000 Layer Networks for Self-Supervised RL: Scaling Depth Can Enable New Goal-Reaching Capabilities** — NeurIPS 2025 Best Paper（best-paper）：off-topic — self-supervised RL depth scaling, no geometry or vision-foundation content. Listed only because it is a NeurIPS 2025 Best Paper and the au
- **Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free** — NeurIPS 2025 Best Paper（best-paper）：off-topic — LLM attention architecture (Qwen team). Included only as a NeurIPS 2025 Best Paper for completeness of the award channel; the head-specifi
- **Why Diffusion Models Don't Memorize: The Role of Implicit Dynamical Regularization in Training** — NeurIPS 2025 Best Paper（best-paper）：off-topic — diffusion generalization/memorization theory. Recorded as a NeurIPS 2025 Best Paper only. arXiv id not verified.
- **Artificial Hivemind: The Open-Ended Homogeneity of Language Models (and Beyond)** — NeurIPS 2025 Best Paper (Datasets & Benchmarks Track)（best-paper）：off-topic — LLM output-diversity dataset (Infinity-Chat). The sole D&B-track Best Paper for NeurIPS 2025; noted so the award channel is fully accounte
- **NeuralFur: Animal Fur Reconstruction From Multi-View Images** — 3DV 2026 Best Paper Runner Up（best-paper-honorable）：off-topic — strand-based animal fur geometry from multi-view images (Max Planck / Justus Thies, Michael Black). Per-instance optimization with VLM gui

## 四/五、后续动作

- [x] 120 篇规范 id record 入 `indices/frontier-scans/history.jsonl`（window `2024-10..2026-07-27`）
- [x] 修正 `frontier-tracking` SKILL.md：会议渠道改为官方 awards/oral 列表必扫，新增 SIGGRAPH/3DV/ICLR/ICML 渠道
- [ ] 深度分析优先级：D4RT（已完成，见 papers/3d-reconstruction/2026-d4rt.md）→ MoGe-1 → MASt3R-SLAM → MUSt3R
- [ ] 4 篇无 arXiv id 的人工定位后补登
- [ ] 2 篇标题不匹配（2504.05692 / 2506.02265）入库前以 arXiv 原标题为准
