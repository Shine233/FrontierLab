---
type: method-comparison
title: "Any-view Visual Geometry Foundation Models"
direction: [3d-reconstruction, dense-vision, robotics-autonomous-driving]
methods: [Depth-Anything-3, VGGT-Omega, VGGT, Pi3, MapAnything, LingBot-Map, Depth-Anything-2, DUSt3R, MASt3R, CUT3R, MoGe, MoGe-3, FoundationGeo, D4RT]
status: initial-completed
confidence: medium
updated: 2026-07-29
---

# Any-view Visual Geometry Foundation Models 横向对比

> 证据范围：本对比以 Depth Anything 3 / VGGT-Ω / Pi3 论文、公开 GitHub 仓库、README/model cards、DA3-BENCH 文档以及 FrontierLab 已有 MapAnything/LingBot-Map 资料为主；尚未独立复跑 benchmark。结论用于复现优先级和方法分工，不替代正式实验报告。

## 结论先行

| 推荐定位 | Method | 主要理由 | 主要风险 |
|---|---|---|---|
| **any-view geometry 主候选** | **Depth Anything 3** | depth-ray representation 统一 depth/pose/point cloud；单 plain transformer 复用 DINOv2 预训练；公开 CLI/API/benchmark/weights；论文表中 pose、reconstruction、NVS 多项强于 VGGT/Pi3/MapAnything | 训练代码未开源；大模型权重 CC BY-NC 4.0；完整训练成本极高；动态场景仍需额外处理 |
| **dynamic/RGB-only 强 backbone** | **VGGT-Ω** | VGGT scaling 版，在静态+动态 camera/depth benchmark 上大幅超过 VGGT/Pi3/DA3/MegaSaM；register attention 降训练成本，scene tokens 可服务 VLA/语言对齐；长帧数推理效率强 | 公开仓库只有 inference/demo/model code；HF 权重 gated；FAIR Noncommercial Research License；完整训练依赖 internal data/128 H100/10B 未公开 |
| **metric prompt 主候选** | **MapAnything** | 更强调 metric reconstruction 和 camera/pose/depth/point-map prompts；对自动驾驶已有标定、ego pose、LiDAR depth 更直接 | 不是 3DGS/NVS 主模型；需要外部动态物体处理；现有报告已覆盖，需与 DA3 实测分工 |
| **经典强 baseline** | **VGGT** | 任意视角视觉几何强 baseline，生态和论文引用度高 | DA3 论文中多项指标被 DA3 超过；架构更重，训练/推理冗余更高 |
| **reference-free 鲁棒性 baseline** | **Pi3** | permutation-equivariant / affine-invariant formulation 去掉固定参考帧；对输入顺序和 reference view 选择更稳；training/evaluation 分支已公开 | 原始 Pi3 不是 metric 主线；权重 CC BY-NC 4.0；完整训练含 internal dataset；Pi3X 与论文主结果需分开验证 |
| **online visual mapping 主候选** | **LingBot-Map** | causal streaming、长视频、实时 pose/depth/point cloud 明确；与 DA3 的离线 any-view 范式互补 | 训练代码未开源；没有显式 loop closure；不是多先验 prompt 模型 |
| **单目 depth baseline** | **Depth Anything 2** | 轻量、成熟、单图相对/metric depth 仍实用 | 不输出多视图一致 pose/ray/point cloud；不能替代 DA3 的 any-view geometry |
| **单目细节保真主候选** | **MoGe-3** | 把细化从 2D 图像空间搬到 3D 稀疏体素空间（voxel shell + sparse conv），9 个 zero-shot benchmark 上细节指标（局部 point F1/boundary F1/严格 δ）明显领先 MoGe-2/Depth Pro/UniK3D 等，同时保持 metric 输出 | **代码/权重截至 2026-07-23 未发布**（仅公告 coming soon），当前不可复现；数值来自论文/项目页，未本地核实 |
| **动态 4D + 统一查询接口主候选** | **D4RT** | 编码一次得固定 Global Scene Representation，之后任意时空查询 `q=(u,v,t_src,t_tgt,t_cam)` 独立 cross-attend 解码；同一 decoder 覆盖 3D 跟踪/点云/深度/内外参；Fig. 3 位姿精度与 200+ FPS 同时占据右上角，60 FPS 下可维持 550 条 track（STv2 的约 19 倍） | **无官方代码/权重**（项目页与 arXiv 均无仓库入口），当前完全不可复现；CVPR 2026 Best Paper（2026-07-29 经官方 awards 页核实）；训练需 64 TPU + DeepMind 内部 Kauldron + 未公开 internal 数据 |
| **单目 metric 主候选（开源）** | **FoundationGeo** | 两阶段 relative→metric 显式桥接（逐像素 scale field + ray 修正场），7 个零样本基准 metric 平均 AbsRel 14.8/δ₁ 80.8，优于 MoGe-2/UniDepth V2/DepthPro，且不需真值内参；代码 MIT、训练/权重/评测全开源 | 内参分布外（极端长焦/鱼眼）泛化仍是瓶颈；「平均超基线 5.2%」聚合口径存疑 |

## 1. 方法分工

| 场景 | 优先方法 | 原因 |
|---|---|---|
| 无相机位姿的多图/视频帧，想直接恢复 pose + depth + point cloud | DA3 | 论文目标正是 posed/unposed any-view geometry，仓库提供完整 inference API |
| 静态+动态 RGB/video reconstruction，需要强 feed-forward baseline | VGGT-Ω | 论文在 7Scenes/NRGBD/ETH3D/DyCheck/Sintel/TUM-Dynamic 上整体超过 VGGT/Pi3/DA3/MegaSaM；register tokens 还可作为空间表征 |
| 有相机标定、ego pose、LiDAR/stereo depth，追求真实尺度 | MapAnything + DA3Metric/DA3Nested 对照 | MapAnything 的 metric priors 更自然；DA3Nested/Metric 可作为强视觉几何对照 |
| 长视频 online / streaming mapping | LingBot-Map 或 DA3-Streaming | LingBot-Map 是专门 streaming 架构；DA3-Streaming 是仓库推理管线但需单独验证 |
| feed-forward 3DGS / NVS | DA3-Giant / DA3Nested | 论文 Table 5 显示 DA3 backbone 替代 VGGT/Fast3R/MV-DUSt3R 后 NVS 指标更强 |
| VLA/语言对齐中的空间 token | VGGT-Ω | 论文显示冻结 scene tokens 接入 OpenVLA-OFT 提升 LIBERO success rate，text-aligned checkpoint 支持 language retrieval |
| 单图相对深度、部署简单 | DA2 或 DA3MONO-LARGE | DA2 生态成熟；DA3MONO 在论文 Table 10 中比 DA2 student 更强 |
| 只有单张图、要 metric point map 且需要真实尺度，追求即用开源 | FoundationGeo | 单图无需内参先验即出 metric 点图；代码/训练/权重/评测全 MIT 开源，可直接跑官方 eval 复现 |
| 只有单张图、场景含大量细结构（栏杆/树枝/物体边界），要精细几何保真 | MoGe-3（watch，待权重发布） | SSR 把细化搬进 3D 稀疏体素空间，避免 2D 解码器跨深度断层的特征混合，细节指标（Point F1/boundary F1）明显领先同类单目模型；但代码权重未发布，当前只能规划不能立即用 |
| 动态视频要稠密 3D 点轨迹（含遮挡后重现），且要极高吞吐 | D4RT（watch，无代码） | 查询独立解码使 track 数与编码成本脱钩，60 FPS 下 550 条 / 1 FPS 下 40k 条 track；但无官方实现，只能作为设计参考与指标上界 |
| 想在同一权重上按需切换稀疏点跟踪 / 稠密点云 / 深度图 / 位姿 | D4RT（watch，无代码） | 任务差异只体现在查询模式（固定或扫描哪几个坐标分量），不需要 task-specific head |
| 研究架构机制 | DA3 vs VGGT vs Pi3 vs D4RT | DA3 的“plain transformer + depth-ray”与 VGGT/Pi3 是清晰对照 |

## 2. 一页总表

| 维度 | Depth Anything 3 | VGGT | VGGT-Ω | Pi3 | MapAnything | LingBot-Map |
|---|---|---|---|---|---|---|
| 核心范式 | Plain transformer + depth-ray + dual-DPT | 多任务视觉几何 transformer | VGGT scaling + DINOv3 + register attention + dynamic data | permutation-equivariant / affine-invariant geometry；reference-free local pointmap | metric promptable feed-forward reconstruction | causal streaming 3D reconstruction |
| 输入 | 任意数量 RGB；可选 camera pose | 任意数量 RGB | 多帧 RGB images/video；公开接口不以 camera/depth prompt 为主 | 单图、视频或无序 RGB views；Pi3X 可选 camera/intrinsics/depth 条件 | RGB + camera/pose/depth/point priors | RGB video stream |
| 输出 | depth、ray、camera、point cloud、3DGS | camera、depth、3D points | camera encoding、depth、confidence、camera/register tokens；可视化 point cloud | camera poses、local point maps、confidence、global point cloud | metric pose/depth/point map | streaming pose/depth/point cloud |
| 是否 posed/unposed 兼容 | 是 | 是 | 主要 unposed RGB/video；auxiliary inputs 不是预训练主线 | 是 | 是，且 prompt 更灵活 | 主要 unposed/streaming |
| 是否 metric 主线 | 部分：DA3Metric/DA3Nested | 部分 | 不是 prompt-first metric 主线；更适合作强 RGB geometry backbone | 原始 Pi3 偏 scale-invariant；Pi3X 支持近似 metric scale | 是 | 可估计轨迹/深度但更偏 VO/relative mapping |
| 是否 3DGS/NVS | 是，GS-DPT / DA3-Giant/Nested | 可作 backbone | 可作为几何初始化/point cloud backbone，论文不以 3DGS 为主线 | 可作 backbone | 可导出衔接 | 不是主线 |
| 是否 streaming | repo 有 DA3-Streaming 推理管线 | 需要长视频改造 | batch feed-forward；论文/README 显示长帧数推理能力强，但不是 causal online state | 需要长视频改造 | 非主线 | 是，核心目标 |
| 代码许可证 | Apache-2.0 | 商用友好（2025-07-29 起，排除军事用途） | FAIR Noncommercial Research License | main BSD 3-Clause；evaluation branch 写 academic BSD-2/commercial contact，需按分支核验 | 已有报告记录 | Apache-2.0 |
| 权重许可证 | Base/Small/Metric/Mono Apache-2.0；Giant/Large/Nested CC BY-NC 4.0 | VGGT-1B 非商用；商用需申请 VGGT-1B-Commercial（官方称性能相当，CO3D AUC@30 90.37 vs 89.98） | Gated HF；FAIR Noncommercial Research License；公开 README 只列 1B checkpoints | Pi3 / Pi3X weights CC BY-NC 4.0 | 已有报告记录 | 仓库 Apache-2.0；权重许可证需按模型卡核验 |
| 训练代码 | 未开源 | **是**——2025-07-06 起 `training/` 含训练代码与自定义数据集微调示例 | `\`；公开仓库主要是 inference/demo/model code | 是，training branch；完整训练数据/算力不可完整复刻 | 是 | `\` |
| 当前复现建议 | inference + DA3-BENCH 子集 | baseline 对照 | 申请 HF 权重后做 inference + 动态视频小评测；测 register tokens downstream probe | inference + evaluation branch；重点测输入顺序鲁棒性与 Pi3/Pi3X 差异 | metric prompt 对照 | streaming 对照 |

## 3. 关键差异

### 3.1 VGGT-Ω vs DA3 / VGGT / Pi3

- VGGT-Ω 是 VGGT 的 scaling 路线：用 DINOv3 初始化、register attention、单 dense head + 多任务 loss、大规模动态视频数据和 teacher-student 自监督，把 camera/depth reconstruction 推向更强动态 benchmark。
- 与 DA3 相比，VGGT-Ω 不以 depth-ray representation、3DGS/NVS API 和 benchmark 工程生态为核心；它更强调 RGB/video reconstruction 的规模化和 scene/register tokens 的空间表征价值。
- 与 Pi3 相比，VGGT-Ω 不是 reference-free/local pointmap 论文；它仍有 camera token，并且主要解决 scaling、dynamic data、训练效率和 representation reuse。研究输入顺序鲁棒性仍应保留 Pi3/Pi3X。
- 与原 VGGT 相比，VGGT-Ω 在论文表中显著提高静态和动态 camera/depth 指标，并在公开 README 中给出更长帧数推理显存表；但公开仓库没有训练/evaluation pipeline，复现难度高于普通开源 baseline。
- 自动驾驶里，VGGT-Ω 适合作为强 RGB-only geometry backbone 或初始化来源；若需要标定、ego pose、LiDAR depth 等真尺度约束，MapAnything/DA3Metric/Pi3X 仍应一起作为主对照。

### 3.2 DA3 vs VGGT

- 共同点：都是任意视角 visual geometry foundation model，都能从多图估计 camera/depth/3D geometry。
- DA3 差异：用完整预训练的单 DINOv2-style transformer，加 token rearrangement 做 cross-view attention；不用 VGGT-style 多 transformer 冗余堆叠。
- 论文证据：DA3 ablation 中 VGGT-style 同参数设计降到 proposed architecture 约 79.8%；Table 8 中 DA3-Giant 支持更多 images，FPS 也高于 VGGT reference。
- 工程判断：VGGT 仍是必须保留的 baseline；但如果只选一个新模型做复现，DA3 优先级更高。

### 3.3 DA3 vs Pi3

- Pi3 的研究点是 permutation-equivariant 和 affine/scale-invariant geometry，对 unordered views、reference-view bias、输入顺序鲁棒性研究重要。
- DA3 更工程化：公开权重、API、CLI、benchmark evaluator、3DGS/NVS head，更适合快速做应用验证。
- Pi3 代码生态已经补上 training/evaluation 分支，且 main 分支发布 Pi3X：convolutional head 降低 grid artifacts，支持 camera/intrinsics/depth 条件注入和近似 metric scale。
- 自动驾驶/机器人里若需要严格 metric scale，原始 Pi3 仍需外部尺度锚定；DA3Nested/Metric、Pi3X、MapAnything 应放在同一小场景中实测。
- 复现时不要混淆论文 Pi3 和工程更新 Pi3X：论文主要证据来自 reference-free formulation；Pi3X 是后续工程增强。

### 3.4 DA3 vs MapAnything

- MapAnything 更像“带几何先验的 metric reconstruction 框架”：camera、pose、depth、point-map prompts 是核心能力。
- DA3 更像“通用视觉几何 backbone”：即使没有显式 metric priors，也能通过 depth-ray 统一 pose/depth/point geometry。
- 推荐组合：MapAnything 做主 metric prompt baseline；DA3 做纯视觉 any-view geometry 和 NVS backbone baseline；两者在同一行车片段上比较 pose、scale、点云重影和动态物体鲁棒性。

### 3.5 DA3 vs LingBot-Map / DA3-Streaming

- LingBot-Map 是专门为 causal streaming 设计；论文中的 GCA 管理 anchor、local window、trajectory memory。
- DA3 本体更像离线或 batch any-view geometry 模型；当前 GitHub repo 后续加入 DA3-Streaming，通过 chunk streaming 管理长视频推理，README 报告 KITTI/TUM 对 VGGT-Long/Pi-Long 有速度和 ATE 优势。
- DA3-Streaming 是工程推理管线，不等价于 DA3 论文训练方法；后续复现应单独记录。

## 3.6 谱系源头：DUSt3R / MASt3R / CUT3R

上表的前馈方法（VGGT、Pi3、MapAnything、DA3 等）都建立在 **pointmap 前馈范式**之上，其源头与关键分支此前未纳入本表，现补齐：

| 维度 | DUSt3R | MASt3R | CUT3R |
|---|---|---|---|
| 年份 / venue | 2023 / CVPR 2024 | 2024 / ECCV 2024 | 2025 |
| 定位 | pointmap 前馈范式**源头** | DUSt3R + 度量匹配头，匹配/定位分支 | 持续状态在线/流式重建分支 |
| 核心范式 | 两视图回归共享坐标系 pointmap，去投影相机模型硬约束 | 在 DUSt3R 上加稠密局部特征头 + 匹配损失 + 快速互易匹配（FRM） | 有状态循环模型，逐帧读入视频流并更新持久 3D 状态 |
| 输入 / 输出 | 两图（多图靠全局对齐）→ pointmap/深度/位姿/匹配 | 图像对 → 度量 pointmap + 稠密匹配 → 位姿/定位 | 视频流 → 在线 pointmap/深度/位姿 |
| 是否 metric | 否（scale-invariant） | 是（metric 权重） | 部分（VO/相对为主） |
| 代码 / 训练 | [naver/dust3r](https://github.com/naver/dust3r)；训练开源 | [naver/mast3r](https://github.com/naver/mast3r)；训练开源 | 见分析文件；训练开源状态待核 |
| 许可证 | CC BY-NC-SA 4.0（非商用） | CC BY-NC-SA 4.0（非商用） | 见分析文件 |
| 与本表关系 | VGGT/Pi3/DA3/MapAnything 的共同范式前身 | 匹配-定位方向的强前驱，MapAnything 亦受其影响 | 与 LingBot-Map 同属 streaming/online 分支，可直接对照 |

- **范式演进链**：DUSt3R（两视图 pointmap）→ MASt3R（加度量匹配）→ VGGT（大规模统一 Transformer，一次前馈多视）→ MapAnything（可 prompt 度量）/ CUT3R（有状态在线）。VGGT-Ω、Pi3 是 VGGT 之后的 scaling 与等变化分支。
- **何时回看源头**：需要理解「为什么现在的前馈几何模型长这样」、或做最小可复现基线（DUSt3R/MASt3R 训练与权重开源、体量小）时，优先从 DUSt3R/MASt3R 入手。CUT3R 则是与 LingBot-Map 对照 streaming 状态设计的首选。
- 详见分析：[DUSt3R](../../papers/3d-reconstruction/2023-dust3r.md)、[MASt3R](../../papers/3d-reconstruction/2024-mast3r.md)、[CUT3R](../../papers/3d-reconstruction/2025-cut3r.md)、[VGGT](../../papers/3d-reconstruction/2025-vggt.md)、[MapAnything](../../papers/3d-reconstruction/2025-mapanything.md)。

## 3.7 单目几何分支：MoGe-3 / FoundationGeo

上表主体是 any-view（多视图/任意视角）几何模型；MoGe-3 与 FoundationGeo 是**单目（单张图输入）**几何模型，解决的是不同但相关的问题——细节保真 vs. metric 尺度桥接。两者与上表主体的关系是互补而非替代：任意视角模型也能退化处理单图输入，但单目专用模型在细节/尺度上有针对性设计。

这条线的根是 **MoGe（2024，CVPR 2025 Oral，已建档：[2024-moge](../../papers/3d-reconstruction/2024-moge.md)）**：它确立了「仿射不变点图 + ROE（Robust, Optimal, Efficient）对齐求解 + 多尺度局部损失」这套配方，MoGe-3 的架构增量（3D 稀疏体素细化）是加在这套配方之上而非替换它，FoundationGeo 的 Stage-1 也与 MoGe 的仿射不变表示同源。**MoGe-1 已开源且训练代码齐全（`docs/train.md`）、权重 `Ruicheng/moge-vitl` 可直接下载**，这一点与 MoGe-3 权重未发布形成对照：如果现在就要落地单目几何而不想等 MoGe-3，MoGe-1 是本仓已核实可跑的那一档。

| 维度 | MoGe-3 | FoundationGeo |
|---|---|---|
| 核心范式 | 单目 feed-forward metric 几何 + Self-Guided Sparse 3D Refinement（把细化从 2D 图像空间搬到 3D 稀疏体素空间，voxel shell + sparse conv） | 两阶段单目 metric 几何：Stage-1 仿射不变（relative）点图，Stage-2 逐像素空间标定场（scale field + ray-direction 修正场）把 relative 桥接到 metric |
| 输入 | 单张 RGB | 单张 RGB（无需内参先验） |
| 输出 | metric-scale point map（含深度/法向/mask），细节（边界/薄结构）保真为主打 | metric point map / metric depth / surface normal / mask，relative 分支也可单独出 affine-invariant 点图 |
| 是否 metric | 是（继承 MoGe-2 base 的 metric 输出，SSR 只精修深度残差不改尺度定义） | 是（核心贡献即 relative→metric 桥接） |
| 与 any-view 主表关系 | 同源于 DUSt3R/VGGT 一脉的单目几何分支，backbone 仍是 DINOv2；关注点是"细化发生的表示空间"，与 DA3/VGGT-Ω 等多视图模型的"规模化/动态场景"关注点正交 | 与 MapAnything（多视图 metric prompt）、VGGT/DA3（多视图几何 backbone）同属前馈度量几何家族，但纯单目、无先验、用显式空间场而非全局对齐 |
| 许可证 | 仓库主体 MIT（DINOv2 部分 Apache-2.0），MoGe-3 权重许可未定 | 代码 MIT；权重许可需按 HuggingFace 各仓库逐项确认 |
| 训练代码 | 声明将开源但**未发布**（unknown，无法核实） | 是，Stage-I/Stage-II 训练 config + accelerate 分布式脚本齐全 |
| 权重/复现现状 | **未发布**（截至 2026-07-23，仅公告 coming soon），当前不可复现 | 已发布（HuggingFace mxliu-hku/*，推荐 v1.1），代码+训练+评测齐全，可直接复现 |
| 当前复现建议 | Watch：等官方权重上线后跑 9 benchmark 子集（如 NYUv2/iBims-1）验证 Point F1/boundary | 可立即执行：拉 v1.1 权重跑官方 eval 脚本，复现 metric AbsRel/δ₁ |

**可比性说明**：

- MoGe-3 与 FoundationGeo **互相未纳入对方的 baseline 表**（MoGe-3 对比 MoGe-2/Depth Pro/Depth Anything 3/UniDepth V2/UniK3D 等；FoundationGeo 对比 Depth Anything V1/V2/Metric3D V2/UniDepth V1/V2/DepthPro/MoGe-1/2/ZoeDepth/MASt3R），因此**不存在两篇论文直接对照的数字**，只能通过共同 baseline（MoGe-2、UniDepth V2、DepthPro）间接、粗略地三角对照，且两篇论文的评测协议（对齐方式、token 预算等）未核实是否一致，**不能视为严格可比**。
- 两者评测数据集有重叠（NYUv2、KITTI、ETH3D、DIODE、Sintel、iBims-1、HAMMER 均在双方 benchmark 列表中），但 MoGe-3 侧重局部/边界细节指标（Point F1、strict δ₀.₀₁、Boundary F1），FoundationGeo 侧重整体 metric 指标（AbsRel、δ₁，边界 F1 用 6000 tokens 设置）——即便数据集同名，具体指标定义和 evaluator 版本不保证相同，跨论文直接拿数字比较风险较高。
- **MoGe-3 未开源，数值全部来自论文/项目页，未经本地复现**；**FoundationGeo 已开源（代码 MIT，训练/权重/评测全公开）**，具备可直接复现的条件。这一开源状态差异本身就是选型时的强约束：MoGe-3 目前只能"规划关注"，FoundationGeo 可以"立即验证接入"。
- 拿不准的地方均标注定性判断（如"细节增益明显""metric 泛化更鲁棒"），不编造跨论文的精确数字对比。

## 3.8 查询式统一接口分支：D4RT

上表主体（DA3 / VGGT / VGGT-Ω / Pi3 / MapAnything / LingBot-Map）都是**稠密逐帧输出**架构：一次前向对每帧每像素给出几何量，任务差异体现在不同的 decoder head。D4RT 换了一个正交的轴——**把"要解码哪个时空点"变成输入参数**，解码器只有一个，任务差异只体现在查询模式。

| 维度 | D4RT | 稠密逐帧派（DA3 / VGGT / VGGT-Ω / Pi3） |
|---|---|---|
| 输出粒度由谁决定 | 由查询数量决定；同一权重可稀疏（几条 track）也可稠密（Algorithm 1 覆盖全像素） | 由架构决定；输出是固定的逐帧稠密张量 |
| 任务如何切换 | 只改查询 `(u,v,t_src,t_tgt,t_cam)` 中哪些分量固定/扫描：点跟踪 / 点云 / 深度图 / 内外参 | 换 task-specific head（VGGT 多 head、DA3 dual-DPT + GS-DPT） |
| 参考系 | `t_cam` 是显式可指定的查询参数，用户按需选参考帧 | VGGT/DUSt3R 以首帧为参考系；Pi3 反方向走 reference-free / permutation-equivariant |
| 动态场景对应关系 | 原生支持（`t_src≠t_tgt` 即跨帧对应），是主打能力 | VGGT/DA3/Pi3 无动态对应；VGGT-Ω 用大规模动态数据训练覆盖动态场景，但输出仍是逐帧几何而非点轨迹 |
| 编码成本与查询数量的关系 | 完全脱钩：`F` 只算一次，加查询只加解码边际成本（decoder 仅 144M） | 耦合：提高输出规模需重跑整个稠密前向 |
| 效率定位 | Fig. 3 位姿精度与吞吐同时最优（200+ FPS，约 VGGT 的 9 倍、MegaSaM 的两个数量级） | 精度-速度普遍呈 trade-off 分布 |
| 规模 | encoder ViT-g + decoder 144M；训练 64 TPU / 500k 步 / 约 2 天 | VGGT-Ω 走到 10B / 128 H100；DA3 复用 DINOv2 plain transformer |
| 开源现状 | **无官方代码/权重**，项目页与 arXiv 均无仓库入口 | DA3 Apache 代码 + 分级权重；VGGT-Ω 仅推理 + gated 权重；Pi3 含 training branch |

**可比性说明**：

- D4RT 与 VGGT / MapAnything / π³ 在 Sintel / ScanNet / RealEstate10K 上有**共同评测集**（论文 Tab. 5/6 直接列出这些 baseline 的数字），因此与主表方法的位姿/深度对比是论文内的直接对照，比 §3.7 的跨论文三角推断可靠。
- 但 Fig. 3 的 FPS 对比需要保留：论文明确"移除了 baseline 中与相机估计无关的解码头以保证公平对比"，即这些数字**不是各 baseline 官方默认配置下的吞吐**，重现需按论文附录还原该处理（本记录未能访问附录）。
- D4RT **未与 VGGT-Ω / DA3 直接对照**（时间线与 baseline 选择所限），"D4RT vs VGGT-Ω 谁更强"目前无论文级证据，只能定性说两者优化的是不同轴：VGGT-Ω 是规模化稠密派的上限，D4RT 是接口灵活性与吞吐的上限。
- 所有 D4RT 数值均为论文转述，**无代码无权重、未本地复现**；且"CVPR 2026 Best Paper" 目前只有项目页自述，WebSearch 核验时工具持续 500，未完成独立交叉验证。

## 4. 复现优先级

1. **VGGT-Ω gated checkpoint sanity check**：申请 `facebook/VGGT-Omega` 权重，先跑 3-10 张图和一个短视频，导出 depth / cameras / GLB，记录 1B-512 显存和速度。
2. **DA3 inference sanity check**：`DA3-BASE` 或 `DA3-LARGE-1.1` 跑官方 SOH 示例，导出 depth / npz / glb，记录显存、速度、点云质量。
3. **动态视频小评测**：在 Sintel/TUM-Dynamic 或自有行车片段上比较 VGGT-Ω、DA3、Pi3/Pi3X、VGGT 的 camera/depth/qualitative artifacts。
4. **DA3-BENCH mini evaluation**：只下载 HiRoom 或 7Scenes，跑 `pose` mode，确认 evaluator 可用。
5. **Pi3 / Pi3X order robustness sanity check**：同一组多视图输入随机打乱顺序，比较 camera pose、point cloud、confidence 和 grid artifacts；记录 Pi3 与 Pi3X 的差异。
6. **MapAnything metric prompt 横向小场景**：同一组多视图输入，加/不加 camera/pose/LiDAR depth，比较 pose、scale、depth 和点云 F1。
7. **DA3-Streaming 单独评估**：用 KITTI/TUM 或自有长视频测试 chunk size、overlap、VRAM、ATE；不要与 DA3 paper core metrics 混在一起。
8. **许可证筛选**：商业相关实验优先使用 Apache 权重或仅记录 CC BY-NC / FAIR Noncommercial 权重为 research-only。
9. **FoundationGeo inference sanity check**：拉 `mxliu-hku/FoundationGeo-1.1` 权重，跑官方 eval 脚本在公开评测集（Ruicheng/monocular-geometry-evaluation）复现 metric AbsRel/δ₁，记录与论文数字的差异。
10. **MoGe-3 watch**：持续跟踪 `microsoft/MoGe` 仓库，待 `moge-3-vitl`/`moge-3-vitg` 权重上线后立即做 NYUv2/iBims-1 zero-shot 推理，比对 Point F1/boundary F1；发布前不建议投入复现资源。
11. **D4RT watch + Algorithm 1 独立验证**：官方无代码，主体不可复现；但 Algorithm 1（占用网格稠密跟踪）与具体模型解耦，可先在任意已有前馈点跟踪模型上单独实现，验证其加速比是否成立——这是本篇成本最低且可立即执行的部分。同时跟踪 DeepMind 是否在 CVPR 2026 前后放出代码/权重。

## 5. 不确定性

- 本对比尚未复跑 DA3-BENCH；所有 DA3 定量结论来自论文和官方 benchmark docs。
- VGGT-Ω 尚未本地复跑；论文 10B 主结果与公开 1B gated checkpoints 需要分开记录。
- VGGT 当前仓库/权重许可证未在本次任务逐项核验；后续若做正式复现实验，需要锁定 commit 和 model card。
- Pi3 main README 与 evaluation branch README 的许可证措辞不同；商用或再发布前需逐分支核验。
- DA3 README 提到 `-1.1` 权重修复 training bug；论文表格与 refreshed checkpoints 的精确对应关系需复跑确认。
- MoGe-3 代码/权重截至 2026-07-23 未发布，所有数值来自论文/项目页，未经本地复现；与 FoundationGeo 无共同 baseline 表，跨论文对照仅为粗略三角推断，不可视为严格可比。
- FoundationGeo 摘要中「平均超更重 baseline 5.2%」的聚合口径与权重许可证逐仓核实情况仍待补充（见 papers 分析文件的存疑标注）。
- D4RT 无官方代码/权重，全部数值来自论文转述；Fig. 3 的 FPS 对比基于"移除 baseline 无关解码头"的处理，非各 baseline 官方默认配置；且 D4RT 未与 VGGT-Ω / DA3 直接对照，两者强弱无论文级证据。
- D4RT 的「CVPR 2026 Best Paper」已于 2026-07-29 经 CVPR 官方 awards 页（`cvpr.thecvf.com/Conferences/2026/News/Best_Papers`）独立核实，"待核验"标注已移除。

## Sources

- VGGT-Ω analysis note: [`../../papers/3d-reconstruction/2026-vggt-omega.md`](../../papers/3d-reconstruction/2026-vggt-omega.md)
- VGGT-Ω paper: <https://arxiv.org/abs/2605.15195>
- VGGT-Ω GitHub: <https://github.com/facebookresearch/vggt-omega>
- Depth Anything 3 paper: <https://arxiv.org/abs/2511.10647>
- Depth Anything 3 GitHub: <https://github.com/ByteDance-Seed/Depth-Anything-3>
- Depth Anything 3 analysis note: [`../../papers/3d-reconstruction/2025-depth-anything-3.md`](../../papers/3d-reconstruction/2025-depth-anything-3.md)
- DA3-BENCH: <https://huggingface.co/datasets/depth-anything/DA3-BENCH>
- Pi3 analysis note: [`../../papers/3d-reconstruction/2026-pi3.md`](../../papers/3d-reconstruction/2026-pi3.md)
- Pi3 GitHub: <https://github.com/yyfz/Pi3>
- Pi3 OpenReview: <https://openreview.net/forum?id=DTQIjngDta>
- LingBot-Map analysis note: [`../../papers/3d-reconstruction/2026-lingbot-map.md`](../../papers/3d-reconstruction/2026-lingbot-map.md)
- Existing feed-forward comparison: [`../../reports/feedforward_3d_reconstruction_compare.md`](../../reports/feedforward_3d_reconstruction_compare.md)
- MoGe-3 analysis note: [`../../papers/3d-reconstruction/2026-moge3.md`](../../papers/3d-reconstruction/2026-moge3.md)
- MoGe-3 paper: <https://arxiv.org/abs/2607.17967>
- MoGe-3 GitHub (仓库暂未发布 MoGe-3 权重): <https://github.com/microsoft/MoGe>
- MoGe (2024, MoGe 线的根) analysis note: [`../../papers/3d-reconstruction/2024-moge.md`](../../papers/3d-reconstruction/2024-moge.md)；paper: <https://arxiv.org/abs/2410.19115>
- FoundationGeo analysis note: [`../../papers/3d-reconstruction/2026-foundationgeo.md`](../../papers/3d-reconstruction/2026-foundationgeo.md)
- FoundationGeo paper: <https://arxiv.org/abs/2607.11588>
- FoundationGeo GitHub: <https://github.com/mx-liu6/FoundationGeo>
- D4RT analysis note: [`../../papers/3d-reconstruction/2026-d4rt.md`](../../papers/3d-reconstruction/2026-d4rt.md)
- D4RT paper: <https://arxiv.org/abs/2512.08924>
- D4RT project page（无代码入口）: <https://d4rt-paper.github.io/>
