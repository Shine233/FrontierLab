# 前沿扫描摘要 — 2026-07-23（回填长窗 2025-05..2026-07）

8-agent workflow backfill：补 2505–2604 缺口。候选 215→去重 205→差分后新 152（已见 53=首扫124∪库45 的交集部分）。151 个规范 id 全经 arXiv API 核实存在、deep-analyze 标题零错配；1 个畸形 id（2604.15，SceneGlue 截断）已剔除未记录。

## Tier-1 精选深度分析（16 篇：直系谱系新代次 / 开源 / 已核实强会议）

| arXiv | 标题 | 方向 | code | 理由 |
|---|---|---|---|---|
| 2503.01661 | MUSt3R: Multi-view Network for Stereo 3D Reconstruct | 3d-reconstruction | yes | MUSt3R：MASt3R 多视图后代（Naver 原作者，开源） |
| 2507.16290 | Dens3R: A Foundation Model for 3D Geometry Predictio | 3d-reconstruction | yes | Dens3R：统一 pointmap+法线+匹配 几何基础模型（开源） |
| 2511.20343 | AMB3R: Accurate Feed-forward Metric-scale 3D Reconst | 3d-reconstruction | unknown | AMB3R：前馈 metric-scale 重建+backend，宣称超越 pointmap SOTA |
| 2605.26519 | $R^3$: 3D Reconstruction via Relative Regression | 3d-reconstruction | unknown | R3：相对回归统一离线+流式重建 |
| 2507.11539 | Streaming 4D Visual Geometry Transformer | (会议) | unknown | Streaming 4D VGGT：视觉几何 transformer 的流式代次 |
| 2506.18890 | 4D-LRM: Large Space-Time Reconstruction Model From a | 3d-reconstruction | yes | 4D-LRM：原生时空高斯大重建模型（开源） |
| 2604.23670 | Zero-Shot DINOv3-Based Image Matching via Many-to-Ma | image-matching | unknown | Zero-Shot DINOv3 匹配：基础模型驱动零样本 many-to-many |
| 2507.23371 | VMatcher: State-Space Semi-Dense Local Feature Match | image-matching | unknown | VMatcher：首个 Mamba-Transformer 半稠密匹配（线性复杂度） |
| 2506.09985 | V-JEPA 2: Self-Supervised Video Models Enable Unders | vision-foundation-models | yes | V-JEPA 2：1B+ 视频自监督，理解/预测/规划（Meta，开源） |
| 2507.14137 | Franca: Nested Matryoshka Clustering for Scalable Vi | vision-foundation-models | yes | Franca：全开源 DINOv2 级 SSL 骨干（Meta/Valeo） |
| 2510.00978 | A Scene is Worth a Thousand Features: Feed-Forward C | visual-localization | unknown | Feed-Forward 相机定位：场景=特征集合，单次前馈无需 per-scene 训练 |
| 2506.24113 | Epona: Autoregressive Diffusion World Model for Auto | world-models | yes | Epona：自回归扩散驾驶世界模型（分钟级 rollout，开源） |
| 2507.00603 | World4Drive: End-to-End Autonomous Driving via Inten | world-models | yes | World4Drive：意图感知物理潜世界模型 E2E 驾驶（开源） |
| 2505.22421 | GeoDrive: 3D Geometry-Informed Driving World Model w | world-models | unknown | GeoDrive：3D 几何注入的精确动作可控驾驶世界模型 |
| 2507.14501 | Advances in Feed-Forward 3D Reconstruction and View  | 3d-reconstruction | no | 综述：前馈 3D 重建与视图合成 Advances（本领域锚点，v5） |
| 2506.01933 | E3D-Bench: A Benchmark for End-to-End 3D Geometric F | 3d-reconstruction | unknown | E3D-Bench：端到端 3D 几何基础模型基准 |

## Tier-2 值得关注（agent 建议深析、本次降为待观察，11 篇）

| arXiv | 标题 | 方向 |
|---|---|---|
| 2505.04601 | OpenVision: A Fully-Open, Cost-Effective Family of Advan | vision-foundation-models |
| 2505.17685 | FutureSightDrive: Thinking Visually with Spatio-Temporal | (会议) |
| 2506.09042 | Cosmos-Drive-Dreams: Scalable Synthetic Driving Data Gen | world-models |
| 2507.02546 | MoGe-2: Accurate Monocular Geometry with Metric Scale an | (会议) |
| 2507.22062 | Meta CLIP 2: A Worldwide Scaling Recipe | vision-foundation-models |
| 2507.23277 | iLRM: An Iterative Large 3D Reconstruction Model | 3d-reconstruction |
| 2510.11605 | ACE-G: Improving Generalization of Scene Coordinate Regr | visual-localization |
| 2510.18313 | OmniNWM: Omniscient Driving Navigation World Models | world-models |
| 2511.13864 | GRLoc: Geometric Representation Regression for Visual Lo | visual-localization |
| 2601.22054 | MetricAnything: Scaling Metric Depth Pretraining with No | 3d-reconstruction |
| 2605.28544 | DriveWAM: Video Generative Priors Enable Scalable World- | world-models |

## Tier-3 待观察（125 篇，按方向计数，全部已登记入 scan-history）

- **(会议)**：7 篇
- **(版本)**：5 篇
- **3d-reconstruction**：42 篇
- **image-matching**：14 篇
- **vision-foundation-models**：10 篇
- **visual-localization**：13 篇
- **world-models**：34 篇

<details><summary>Tier-3 完整清单</summary>

**(会议)**
- 2505.13440 — Recollection from Pensieve: Novel View Synthesis via Learning from U
- 2505.24625 — Learning from Videos for 3D World: Enhancing MLLMs with 3D Vision Ge
- 2506.03135 — OmniSpatial: Towards Comprehensive Spatial Reasoning Benchmark for V
- 2506.05473 — S2GO: Streaming Sparse Gaussian Occupancy Prediction
- 2506.09995 — PlayerOne: Egocentric World Simulator
- 2506.18234 — Drive-R1: Bridging Reasoning and Planning in VLMs for Autonomous Dri
- 2506.20279 — From Ideal to Real: Unified and Data-Efficient Dense Prediction for 

**(版本)**
- 2501.03575 — Cosmos World Foundation Model Platform for Physical AI
- 2507.16443 — VGGT-Long: Chunk it, Loop it, Align it -- Pushing VGGT's Limits on K
- 2507.21809 — HunyuanWorld 1.0: Generating Immersive, Explorable, and Interactive 
- 2508.05635 — Genie Envisioner: A Unified World Foundation Platform for Robotic Ma
- 2511.00062 — World Simulation with Video Foundation Models for Physical AI

**3d-reconstruction**
- 2408.13912 — Splatt3R: Zero-shot Gaussian Splatting from Uncalibrated Image Pairs
- 2504.05692 — POMATO: Marrying Pointmap Matching with Temporal Motion for Dynamic 
- 2504.06264 — D$^2$USt3R: Enhancing 3D Reconstruction for Dynamic Scenes
- 2504.12356 — Regist3R: Incremental Registration with Stereo Foundation Model
- 2505.01737 — Learning Multi-frame and Monocular Prior for Estimating Geometry in 
- 2505.02175 — SparSplat: Fast Multi-View Reconstruction with Generalizable 2D Gaus
- 2505.15235 — X-GRM: Large Gaussian Reconstruction Model for Sparse-view X-rays to
- 2506.02265 — Rig3R: Rig-Aware Conditioning for Learned 3D Reconstruction
- 2506.13750 — Test3R: Learning to Reconstruct 3D at Test Time
- 2506.13766 — LHM++: An Efficient Large Human Reconstruction Model for Pose-free I
- 2507.13891 — PCR-GS: COLMAP-Free 3D Gaussian Splatting via Pose Co-Regularization
- 2507.14921 — Stereo-GS: Multi-View Stereo Vision Model for Generalizable 3D Gauss
- 2507.16406 — Sparse-View 3D Reconstruction: Recent Advances and Open Challenges
- 2508.03118 — H3R: Hybrid Multi-view Correspondence for Generalizable 3D Reconstru
- 2508.03643 — Uni3R: Unified 3D Reconstruction and Semantic Understanding via Gene
- 2508.04597 — Pseudo Depth Meets Gaussian: A Feed-forward RGB SLAM Baseline
- 2509.17246 — SPFSplatV2: Efficient Self-Supervised Pose-Free 3D Gaussian Splattin
- 2510.10097 — Gesplat: Robust Pose-Free 3D Reconstruction via Geometry-Guided Gaus
- 2510.18714 — PLANA3R: Zero-shot Metric Planar 3D Reconstruction via Feed-Forward 
- 2510.20605 — OnlineSplatter: Pose-Free Online 3D Reconstruction for Free-Moving O
- 2511.07321 — YoNoSplat: You Only Need One Model for Feedforward 3D Gaussian Splat
- 2511.22429 — Fin3R: Fine-tuning Feed-forward 3D Reconstruction Models via Monocul
- 2512.11508 — On Geometric Understanding and Learned Priors in Feed-forward 3D Rec
- 2603.03744 — DAGE: Dual-Stream Architecture for Efficient and Fine-Grained Geomet
- 2603.08055 — Speed3R: Sparse Feed-forward 3D Reconstruction Models
- 2603.09968 — ReCoSplat: Autoregressive Feed-Forward Gaussian Splatting Using Rend
- 2603.21064 — 2Xplat: Two Experts Are Better Than One Generalist
- 2603.22631 — CAM3R: Camera-Agnostic Model for 3D Reconstruction
- 2604.05366 — 3DTurboQuant: Training-Free Near-Optimal Quantization for 3D Reconst
- 2604.10573 — Learning 3D Representations for Spatial Intelligence from Unposed Mu
- 2604.15284 — GlobalSplat: Efficient Feed-Forward 3D Gaussian Splatting via Global
- 2605.05749 — Ray-Aware Pointer Memory with Adaptive Updates for Streaming 3D Reco
- 2605.15876 — Unlocking Dense Metric Depth Estimation in VLMs
- 2605.23892 — Good Token Hunting: A Hitchhiker's Guide to Token Selection for Visu
- 2605.26368 — Unified Panoramic Geometry Estimation via Multi-View Foundation Mode
- 2605.30215 — Déjà View: Looping Transformers for Multi-View 3D Reconstruction
- 2605.31124 — QVGGT: Post-Training Quantized Visual Geometry Grounded Transformer
- 2606.16479 — Uncertainty Quality of VGGT: An Analysis on the DTU Benchmark Datase
- 2606.22787 — Visual Geometry Transformer in the Wild: Distractor-Free 3D Reconstr
- 2606.30047 — Argus: Metric Panoramic 3D Reconstruction for Indoor Scenes
- 2606.31086 — CasaMaestro: Multi-View Panoramas for House-Scale 3D Reconstruction
- 2607.15600 — Geometric Distillation from Rectified Stereo: Leveraging Epipolar Cu

**image-matching**
- 2501.14277 — Dense-SfM: Structure from Motion with Dense Consistent Matching
- 2502.20685 — EDM: Equirectangular Projection-Oriented Dense Kernelized Feature Ma
- 2503.23925 — CoMatch: Dynamic Covisibility-Aware Transformer for Bilateral Subpix
- 2505.03422 — LiftFeat: 3D Geometry-Aware Local Feature Matching
- 2505.08013 — RDD: Robust Feature Detector and Descriptor using Deformable Transfo
- 2506.04619 — Deep Learning Reforms Image Matching: A Survey and Outlook
- 2507.17312 — CasP: Improving Semi-Dense Feature Matching Pipeline Leveraging Casc
- 2507.22791 — Modality-Aware Feature Matching in Visual and Vision-Language Applic
- 2509.16017 — DistillMatch: Leveraging Knowledge Distillation from Vision Foundati
- 2511.21265 — Unlocking Zero-shot Potential of Semi-dense Image Matching via Gauss
- 2603.12690 — CM-Bench: A Comprehensive Cross-Modal Feature Matching Benchmark Bri
- 2603.20428 — Benchmarking Efficient & Effective Camera Pose Estimation Strategies
- 2604.06713 — Improving Local Feature Matching by Entropy-inspired Scale Adaptabil
- 2604.15 — SceneGlue: Scene-Aware Transformer for Feature Matching without Scen

**vision-foundation-models**
- 2505.21501 — Vision Transformers with Self-Distilled Registers
- 2506.08010 — Vision Transformers Don't Need Trained Registers
- 2506.18463 — DIP: Unsupervised Dense In-Context Post-training of Visual Represent
- 2507.20025 — Region-based Cluster Discrimination for Visual Representation Learni
- 2509.01644 — OpenVision 2: A Family of Generative Pretrained Visual Encoders for 
- 2512.20157 — SigLino: Efficient Multi-Teacher Distillation for Agglomerative Visi
- 2601.15369 — OpenVision 3: A Family of Unified Visual Encoder for Both Understand
- 2603.14482 — V-JEPA 2.1: Unlocking Dense Features in Video Self-Supervised Learni
- 2603.25803 — Do All Vision Transformers Need Registers? A Cross-Architectural Rea
- 2606.14701 — RATS! Patches Talk Through Registers: Emergent Parts in Register Att

**visual-localization**
- 2506.08526 — Robust Visual Localization via Semantic-Guided Multi-Scale Transform
- 2506.18268 — ThermalLoc: A Vision Transformer-Based Approach for Robust Thermal C
- 2507.04509 — MVL-Loc: Leveraging Vision-Language Model for Generalizable Multi-Sc
- 2507.15683 — Hi^2-GSLoc: Dual-Hierarchical Gaussian-Specific Visual Relocalizatio
- 2508.10933 — Relative Pose Regression with Pose Auto-Encoders: Enhancing Accuracy
- 2508.17972 — SAIL-Recon: Large SfM by Augmenting Scene Regression with Localizati
- 2508.18242 — GSVisLoc: Generalizable Visual Localization for Gaussian Splatting S
- 2510.12387 — Scene Coordinate Reconstruction Priors
- 2510.14251 — MACE: Mixture-of-Experts Accelerated Coordinate Encoding for Large-S
- 2512.14032 — ACE-SLAM: Scene Coordinate Regression for Neural Implicit Real-Time 
- 2601.04185 — ImLoc: Revisiting Visual Localization with Image-based Representatio
- 2606.11880 — SG2Loc: Sequential Visual Localization on 3D Scene Graphs
- 2606.22091 — ACEsplat: Accelerated 3D Gaussian Scene Regression via RGB and Poses

**world-models**
- 2505.05512 — Occupancy World Model for Robots
- 2505.15880 — Challenger: Affordable Adversarial Driving Video Generation
- 2505.18650 — ProphetDWM: A Driving World Model for Rolling Out Future Actions and
- 2506.01546 — LongDWM: Cross-Granularity Distillation for Building a Long-Term Dri
- 2506.09981 — ReSim: Reliable World Simulation for Autonomous Driving
- 2506.13138 — STAGE: A Stream-Centric Generative World Model for Long-Horizon Driv
- 2506.13260 — COME: Adding Scene-Centric Forecasting Control to Occupancy World Mo
- 2507.00917 — A Survey: Learning Embodied Intelligence from Physical Simulators an
- 2507.13162 — Orbis: Overcoming Challenges of Long-Horizon Prediction in Driving W
- 2508.11428 — ImagiDrive: A Unified Imagination-and-Planning Framework for Autonom
- 2510.19195 — Rethinking Driving World Model as Synthetic Data Generator for Perce
- 2510.19654 — From Forecasting to Planning: Policy World Model for Collaborative S
- 2512.10958 — WorldLens: Full-Spectrum Evaluations of Driving World Models in Real
- 2512.12751 — GenieDrive: Towards Physics-Aware Driving World Model with 4D Occupa
- 2512.23180 — GaussianDWM: 3D Gaussian Driving World Model for Unified Scene Under
- 2601.01528 — DrivingGen: A Comprehensive Benchmark for Generative Video World Mod
- 2601.09452 — MAD: Motion Appearance Decoupling for efficient Driving World Models
- 2602.01536 — UniDWM: Towards a Unified Driving World Model via Multifaceted Repre
- 2602.03213 — ConsisDrive: Identity-Preserving Driving World Models for Video Gene
- 2602.03242 — InstaDrive: Instance-Aware Driving World Models for Realistic and Co
- 2602.06159 — Driving with DINO: Vision Foundation Features as a Unified Bridge fo
- 2603.14948 — Bridging Scene Generation and Planning: Driving with World Model via
- 2603.28353 — VistaGEN: Consistent Driving Video Generation with Fine-Grained Cont
- 2603.28887 — OccSim: Multi-kilometer Simulation with Long-horizon Occupancy World
- 2605.05092 — Driver-WM: A Driver-Centric Traffic-Conditioned Latent World Model f
- 2605.10564 — DeepSight: Long-Horizon World Modeling via Latent States Prediction 
- 2605.17682 — GEM: Gaussian Evolution Model for Occupancy Forecasting and Motion P
- 2605.24354 — SparseWorld: Enhancing End-to-End Autonomous Driving via World Model
- 2605.26113 — AnyScene: Towards Highly Controllable Driving Scene Generation at An
- 2606.06219 — CLEAR: Cognition and Latent Evaluation for Adaptive Routing in End-t
- 2606.20781 — World Action Models: A Survey
- 2607.00836 — From World Models to World Action Models: A Concise Tutorial for Rob
- 2607.05133 — UNIVERSE: Unified Video Action Models for Autonomous Driving with Fl
- 2607.20175 — PerceptDrive: Perception Prior World-Action Modeling with Adaptive E

</details>