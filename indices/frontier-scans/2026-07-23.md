# 前沿扫描摘要 — 2026-07-23（首次正扫）

8-agent workflow sweep：6 方向 + 会议 + 版本渠道。候选 137 → 去重 124 → 差分后新 122（已入库过滤 2）。全部 122 已 arXiv API 核实存在，tier-1 的 30 篇标题逐一比对无错配。

## Tier-1 推荐深度分析（人工精选 11 篇：追踪谱系的直系新代次 / 已核实强会议 / 开源）

| arXiv | 标题 | 方向 | code | 理由 |
|---|---|---|---|---|
| 2603.27222 | HD-VGGT: High-Resolution Visual Geometry Transformer | (会议渠道) | unknown | HD-VGGT：VGGT 高分辨率直系后代 |
| 2607.09225 | Glob3R: Global Structure-from-Motion with 3D Foundation Mode | 3d-reconstruction | unknown | Glob3R：3D 基础模型上的全局 SfM（MASt3R-SfM 后继） |
| 2607.10840 | OmniX: Any-view and Any-time 4D Reconstruction via Feed-forw | 3d-reconstruction | coming-soon | OmniX：前馈 4D 重建（ECCV 2026） |
| 2607.19228 | IGGT4D: Streaming 4D Instance-Grounded Geometry Transformer | 3d-reconstruction | coming-soon | IGGT4D：流式 4D 实例几何 Transformer |
| 2607.19120 | Latent Riemannian Flow Matching for Geometry-Grounded 3D Fou | 3d-reconstruction | unknown | Latent Riemannian Flow Matching：VGGT 的生成式扩展 |
| 2605.19539 | Trust It or Not: Evidential Uncertainty for Feed-Forward 3D  | 3d-reconstruction | unknown | Trust3R：前馈重建证据不确定性（ICML 2026） |
| 2607.17171 | VIDAR: Visual-Inertial Dense Alignment and Reconstruction vi | 3d-reconstruction | unknown | VIDAR：视觉-惯性几何基础模型 |
| 2603.27542 | MV-RoMa: From Pairwise Matching into Multi-View Track Recons | image-matching | unknown | MV-RoMa：RoMa 多视图后代（image-matching） |
| 2603.27170 | MultiLoc: Multi-view Guided Relative Pose Regression for Fas | visual-localization | unknown | MultiLoc：Reloc3r/Reloc-VGGT 后代（visual-localization） |
| 2601.17237 | C-RADIOv4 (Tech Report) | vision-foundation-models | yes | C-RADIOv4：开源 DINOv3 竞品（vision-foundation, code=yes） |
| 2603.12655 | VGGT-World: Transforming VGGT into an Autoregressive Geometr | (会议渠道) | unknown | VGGT-World：几何基础模型↔世界模型桥接 |

## Tier-2 值得关注（agent 建议深析、本次降为待观察，19 篇）

| arXiv | 标题 | 方向 |
|---|---|---|
| 2602.22394 | Vision Transformers Need More Than Registers | vision-foundation-models |
| 2603.07937 | L^3: Scene-agnostic Visual Localization in the Wild | visual-localization |
| 2604.05182 | LSRM: High-Fidelity Object-Centric Reconstruction via Scaled C | 3d-reconstruction |
| 2605.22190 | No Pose, No Problem in 4D: Feed-Forward Dynamic Gaussians from | 3d-reconstruction |
| 2605.31535 | RayDer: Scalable Self-Supervised Novel View Synthesis from Rea | 3d-reconstruction |
| 2606.03159 | NVIDIA OmniDreams: Real-Time Generative World Model for Closed | world-models |
| 2606.05035 | Anchor3R: Streaming 3D Reconstruction with Transient Anchors f | 3d-reconstruction |
| 2606.24330 | REDI-Match: Rotation-Equivariant Distillation for Efficient an | image-matching |
| 2606.30421 | OWMDrive: Causality-Aware End-to-End Autonomous Driving via 4D | world-models |
| 2606.31077 | AnyMatch: Supercharging Universal Multi-Modal Image Matching w | image-matching |
| 2607.04722 | Reference-Induced Consensus for Selective Posed-Reference Visu | visual-localization |
| 2607.05247 | Vision Pretraining for Dense Spatial Perception | vision-foundation-models |
| 2607.07168 | NoDrift3R: Raymap-Guided Coupling for Drift-Robust Unposed Fee | 3d-reconstruction |
| 2607.08375 | WCog-VLA: A Dual-Level World-Cognitive Vision-Language-Action  | world-models |
| 2607.14005 | M⁴World: A Multi-view Multimodal Driving World Model for Inter | world-models |
| 2607.14203 | Instant NuRec: Feed-Forward 3D Gaussian Reconstruction for Dri | 3d-reconstruction |
| 2607.15898 | Orbis 2: A Hierarchical World Model for Driving | world-models |
| 2607.17521 | GeoWorldAD: Geometry World Action Model for Autonomous Driving | world-models |
| 2607.20417 | ATSplat: Compact Feed-forward 3D Gaussian Splatting with Adapt | 3d-reconstruction |

## Tier-3 待观察（92 篇，按方向计数，全部已登记入 scan-history）

- **(会议渠道)**：5 篇
- **3d-reconstruction**：41 篇
- **image-matching**：8 篇
- **vision-foundation-models**：7 篇
- **visual-localization**：10 篇
- **world-models**：21 篇

<details><summary>Tier-3 完整清单</summary>

**(会议渠道)**
- 2603.17625 — S-VGGT: Structure-Aware Subscene Decomposition for Scalable 3D Foundat
- 2605.16911 — VGGT-Occ: Geometry-Grounded and Density-Aware Gated Fusion for 3D Occu
- 2606.13644 — Surflo: Consistent 3D Surface Flow Model with Global State
- 2606.32036 — Anchor3R-style / M4World M$^4$World: A Multi-view Multimodal Driving W
- 2607.00417 — EO-VGGT: Orbital Ray-Conditioned 3D Foundation Models for Satellite Mu

**3d-reconstruction**
- 2601.05116 — From Rays to Projections: Better Inputs for Feed-Forward View Synthesi
- 2601.14161 — One-Shot Refiner: Boosting Feed-forward Novel View Synthesis via One-S
- 2602.22571 — GIFSplat: Generative Prior-Guided Iterative Feed-Forward 3D Gaussian S
- 2603.00697 — TokenSplat: Token-aligned 3D Gaussian Splatting for Feed-forward Pose-
- 2604.06830 — VGGT-SLAM++
- 2604.08370 — SurfelSplat: Learning Efficient and Generalizable Gaussian Surfel Repr
- 2604.09366 — Robust 4D Visual Geometry Transformer with Uncertainty-Aware Priors
- 2604.09862 — FF3R: Feedforward Feature 3D Reconstruction from Unconstrained Views
- 2604.14048 — Free Geometry: Refining 3D Reconstruction from Longer Versions of Itse
- 2604.28193 — Generalizable Sparse-View 3D Reconstruction from Unconstrained Images
- 2605.06270 — Spark3R: Asymmetric Token Reduction Makes Fast Feed-Forward 3D Reconst
- 2605.07287 — SplatWeaver: Learning to Allocate Gaussian Primitives for Generalizabl
- 2605.09644 — RetrieveVGGT: Training-Free Long Context Streaming 3D Reconstruction v
- 2605.11354 — Lite3R: A Model-Agnostic Framework for Efficient Feed-Forward 3D Recon
- 2605.12027 — 4DVGGT-D: 4D Visual Geometry Transformer with Improved Dynamic Depth E
- 2605.13465 — Z-Order Transformer for Feed-Forward Gaussian Splatting
- 2605.17478 — Mamba-VGGT: Persistent Long-Sequence Video Geometry Grounded Transform
- 2605.25975 — F-RNG: Feed-Forward Relightable Neural Gaussians
- 2605.26115 — TriSplat: Simulation-Ready Feed-Forward 3D Scene Reconstruction
- 2605.30115 — Large Depth Completion Model from Sparse Observations
- 2606.03254 — OF3GS: On-the-Fly Feed-Forward 3D Gaussian Splatting from Unposed Imag
- 2606.05102 — ZipSplat: Fewer Gaussians, Better Splats
- 2606.08205 — Empowering Feed-Forward Reconstruction Models with Metric Scale via Sa
- 2606.11894 — Wild3R: Feed-Forward 3D Gaussian Splatting from Unconstrained Sparse P
- 2606.12368 — DepthMaster: Unified Monocular Depth Estimation for Perspective and Pa
- 2606.22856 — G-MASt3R-SfM: Graph-based View Pruning and Multi-stage Optimization fo
- 2606.28321 — StructSplat: Generalizable 3D Gaussian Splatting from Uncalibrated Spa
- 2606.29374 — L2D2-GS: Learning to Densify for Feedforward Dynamic Gaussian Scene Re
- 2607.01885 — Diversity-aware View Partitioning for Scalable VGGT
- 2607.02707 — VLRC: Vision-Language Reprojection Consistency as a Scalable Signal fo
- 2607.02711 — RayTun3R: Online Camera Adaptation in 3D Foundation Models
- 2607.03612 — SAF3R: Dynamic Sparse Attention for Feed-Forward 3D Reconstruction Tra
- 2607.04256 — AdaptiveSplat: Texture Aware Controllable 3D Gaussian Allocation for F
- 2607.05468 — Learning 4D Geometric Priors for Inference-Efficient World Action Mode
- 2607.05801 — TRIG: Trajectory-Rig Decoupled Metric Geometry Learning
- 2607.08808 — StereoSplat+: Feed-Forward Stereo Gaussian Splatting with Diffusion-As
- 2607.09503 — What VGGT Knows About Overlap: Probing Geometric Foundation Models for
- 2607.11498 — See like a Robot: Robot-Centric Pointmaps for Vision-Language-Action M
- 2607.12993 — X-Lens: Real-Time Metric Depth Estimation with Heterogeneous Cameras
- 2607.15727 — Event3R: Asynchronous-to-Global 3D Reconstruction from Event Camera vi
- 2607.17058 — DROID-ANCHOR: Odometry-Anchored Recurrent Metric Depth Estimation

**image-matching**
- 2602.08430 — Understanding and Optimizing Attention-Based Sparse Matching for Diver
- 2604.03377 — ViBA: Implicit Bundle Adjustment with Geometric and Temporal Consisten
- 2604.09445 — AsymLoc: Towards Asymmetric Feature Matching for Efficient Visual Loca
- 2604.10217 — Are Pretrained Image Matchers Good Enough for SAR-Optical Satellite Re
- 2604.11809 — Who Handles Orientation? Investigating Invariance in Feature Matching
- 2605.17869 — PySIFT: GPU-Resident Deterministic SIFT for Deep Learning Vision Pipel
- 2606.03406 — SAMatcher: Co-Visibility Modeling with Segment Anything for Robust Fea
- 2607.11099 — Desc++: Efficient Descriptor Enhancement for Data Association in Exist

**vision-foundation-models**
- 2603.22387 — Efficient Universal Perception Encoder
- 2605.30093 — Geometry Matters: 3D Foundation Priors for Learning Semantic Correspon
- 2607.00514 — Cross4D-JEPA: Dense Cross-modal Correspondence Distillation for 4D Poi
- 2607.00580 — Active Spatial Guidance: Eliminating Injected Positional Mechanisms in
- 2607.01987 — Understanding Geometric Representations in Self-Supervised Vision Tran
- 2607.14228 — SeeSE3: Emergence of 3D Space in Vision Features
- 2607.16274 — The JEPA Predictor: A Transferable Operator for Occluded Feature Compl

**visual-localization**
- 2603.19625 — IUP-Pose: Decoupled Iterative Uncertainty Propagation for Real-time Re
- 2603.20818 — PlanaReLoc: Camera Relocalization in 3D Planar Primitives via Region-B
- 2603.29185 — Hierarchical Visual Relocalization with Nearest View Synthesis from Fe
- 2605.04730 — ULF-Loc: Unbiased Landmark Feature for Robust Visual Localization with
- 2605.07351 — Disambiguating 2D-3D Correspondences in Gaussian Splatting-based Featu
- 2605.12144 — PoseCompass: Intelligent Synthetic Pose Selection for Visual Localizat
- 2605.17777 — Efficient Sparse-to-Dense Visual Localization via Compact Gaussian Sce
- 2606.24767 — OpenReLoc: Compact Object-Level Representations with Open-Vocabulary U
- 2606.31164 — Seeing Through the Weights: Privacy Leakage in Scene Coordinate Regres
- 2607.02486 — GeoMix: Descriptor-Free Visual Localization via Global Context and Mul

**world-models**
- 2604.04198 — DriveVA: Video Action Models are Zero-Shot Drivers
- 2604.28196 — HERMES++: Toward a Unified Driving World Model
- 2605.10858 — Is Your Driving World Model an All-Around Player?
- 2605.11596 — HorizonDrive: Self-Corrective Autoregressive World Model
- 2605.14696 — EponaV2: Driving World Model with Comprehensive Future Reasoning
- 2605.31476 — IDOL: Inverse-Dynamics-Guided Future Prediction for End-to-End Autonom
- 2606.00133 — World Models: A Comprehensive Survey of Architectures, Methodologies, 
- 2606.01935 — Unified Driving Tokens: Representation- and Geometry-Guided Discrete T
- 2606.05979 — World-Language-Action Model for Unified World Modeling, Language Reaso
- 2606.06014 — PLAN-S: Bridging Planning with Latent Style Dynamics for Autonomous Dr
- 2606.11689 — From World Action Models to Embodied Brains: A Roadmap for Open-World 
- 2606.13840 — Multi-Agent Embodied Autonomous Driving: From V2X Information Exchange
- 2606.14058 — ReactSim-Bench: Benchmarking Reactive Behavior World Model Simulation 
- 2606.15341 — CausalDrive: Real-time Causal World Models for Autonomous Driving
- 2606.16274 — GraphWorld: Long-Horizon Planning with World Models for End-to-End Aut
- 2606.17536 — OmniDrive: An LLM-Choreographed Multi-Agent World Model with Unified L
- 2606.27644 — CascadeOcc: Rethinking 3D Occupancy World Models with Cascaded VQ Repr
- 2606.29879 — LWDrive: Layer-Wise World-Model-Guided Vision-Language Model Planning 
- 2606.31226 — ForgeDrive: Bidirectional Cross-Conditioning for Unified Visual-Action
- 2607.11964 — LIDAR-AD: A Decoder-Free Latent-Interaction Dreamer with Action-Residu
- 2607.13410 — Ego-Dynamics-Augmented World Model for Autonomous Driving with Zero-Sh

</details>