---
type: development-survey
title: "3D Reconstruction 方向发展全景（2000 → 2026）"
direction: [3d-reconstruction]
status: draft
confidence: medium
updated: 2026-08-03
---

# 3D Reconstruction 方向发展全景（2000 → 2026）

> 目的：给这个方向一张从经典多视图几何到前馈式几何基础模型的发展脉络图，标出仓库**已分析**与**待补充**的论文，作为逐篇深挖的路线图。
> 约定：2021 年之前只标里程碑式工作；2021 年之后逐渐细化。✅ = 已有独立分析文件；🟡 = 仅在对比报告中提及、无独立分析；⬜ = 尚未纳入。

## 结论先行

- 仓库现有分析**高度集中在 2024–2026 的前馈式视觉几何基础模型**（VGGT 系、DA3、Pi3、streaming 类），这是当前最前沿的一段。
- **⚠️ 已确认的时间轴错误（2026-08-03，据前馈 3D 综述 arXiv 2507.14501 修正）**：本页此前把「前馈范式」的起点定在 2023 DUSt3R，**这是错的**。按「一次前向、跨场景泛化、无需每场景优化」这个定义，**PixelNeRF（2021）已经满足**，综述把起点定在 2020 左右。本仓缺的不是一两篇，而是**整段 2020–2022 的前馈史**（PixelNeRF / LRM / MVSNeRF / SRT）。DUSt3R 的正确定位是「**前馈 + pointmap + 无位姿**这一支的起点」，不是前馈本身的起点。修正后的时间轴见 §1，补齐清单见 §5。
- 经典基石（COLMAP、NeRF、3DGS）与前馈 pointmap 主线（DUSt3R→MASt3R→VGGT→…）均已补齐。
- **当前最大的结构性缺口是 pointmap 线与 3DGS 线之间的那道缝**（Splatt3R / NoPoSplat 未建档），导致已入库的 HunyuanWorld-Mirror、4D-LRM 都挂不上根——两篇独立分（前馈 3D 综述、4D-LRM）分别指出同一问题。

## 1. 发展时间轴（Mermaid，GitHub 原生渲染）

```mermaid
timeline
    title 3D Reconstruction 方向里程碑
    section 经典多视图几何 (2000-2019)
        2004 : SIFT + SfM 多视图几何奠基
        2011 : KinectFusion 实时稠密重建
        2016 : COLMAP SfM/MVS 事实标准
    section 神经渲染与前馈范式萌芽 (2020-2022)
        2020 : NeRF 神经隐式表示分水岭
        2021 : PixelNeRF 前馈范式真正起点（本仓待补）
        2022 : Instant-NGP 神经渲染加速
             : LRM 前馈大重建模型（本仓待补）
    section 显式表示与前馈 pointmap (2023)
        2023 : 3D Gaussian Splatting 显式实时渲染
             : DUSt3R 前馈两视图 pointmap 分支起点
    section 前馈几何基础模型爆发 (2024-2026)
        2024 : MASt3R / Spann3R / Fast3R 多视图扩展
             : Splatt3R / NoPoSplat pointmap→3DGS 之缝（本仓待补）
        2025 : VGGT 前馈几何基础模型核心
             : Depth Anything 3 任意视角几何
             : CUT3R / MonST3R 在线动态
             : StreamVGGT 双向教师蒸馏因果化
             : AMB3R 表示层一致性（稀疏体素后端）
             : Dens3R 单模型内在一致性
             : 4D-LRM 前馈回归可渲染 4D 表示
             : E3D-Bench 统一评测口径
        2026 : VGGT-Omega / Pi3 scaling 与等变
             : LingBot-Map streaming 建图
             : MoGe-3 单目几何 3D 体素细化
             : FoundationGeo 单目 metric 标定场
             : MAGiSt3R 多智能体协作重建
             : D4RT 查询式统一 4D 解码接口
             : R3 位姿相对参数化
             : Trust3R 闭式不确定性量化
             : Glob3R 优化层一致性（经典 BA）
             : HD-VGGT 高分辨率增益上界
             : IGGT4D 几何 + 实例 4D
             : VGGT-World 几何空间预测未来观测
```

> 说明：Mermaid `timeline` 在 GitHub 网页会渲染成时间轴图；在 Obsidian 中需启用 Mermaid（内置，默认开）。节点内不能放链接，具体论文链接见下方状态清单。

## 2. 分析状态清单（含链接与缺口）

### 经典多视图几何期（2000–2020，只标里程碑）

| 状态 | 年份 | 工作 | 为什么是里程碑 | 分析文件 |
|---|---:|---|---|---|
| ✅ | 2004 | SIFT | 尺度不变特征，特征匹配 + 对极几何/SfM 的理论与工程基石 | [2004-sift](../../papers/3d-reconstruction/2004-sift.md) |
| ✅ | 2011 | KinectFusion | 实时稠密 TSDF 重建 + ICP 跟踪，深度相机重建代表 | [2011-kinectfusion](../../papers/3d-reconstruction/2011-kinectfusion.md) |
| ✅ | 2016 | COLMAP | SfM/MVS 事实标准，至今是重建/位姿 benchmark 基线 | [2016-colmap](../../papers/3d-reconstruction/2016-colmap.md) |
| ✅ | 2020 | NeRF | 神经隐式场景表示，重建/新视图合成分水岭 | [2020-nerf](../../papers/3d-reconstruction/2020-nerf.md) |

### 神经渲染 & 显式表示期（2021–2023）

| 状态 | 年份 | 工作 | 定位 | 分析文件 |
|---|---:|---|---|---|
| ✅ | 2022 | Instant-NGP | 多分辨率哈希编码，把 NeRF 训练/推理加速数量级 | [2022-instant-ngp](../../papers/3d-reconstruction/2022-instant-ngp.md) |
| ✅ | 2023 | 3D Gaussian Splatting | 显式实时可微渲染，当前主流场景表示 | [2023-3dgs](../../papers/3d-reconstruction/2023-3dgs.md) |
| ✅ | 2023 | DUSt3R | 前馈两视图 pointmap，开启"无位姿前馈重建"范式 | [2023-dust3r](../../papers/3d-reconstruction/2023-dust3r.md) |

### 前馈几何基础模型爆发期（2024–2026）

| 状态 | 年份 | 工作 | 定位 | 分析文件 |
|---|---:|---|---|---|
| ✅ | 2024 | MASt3R / MASt3R-SfM | DUSt3R + 局部特征匹配 | [2024-mast3r](../../papers/3d-reconstruction/2024-mast3r.md) |
| ✅ | 2024 | Spann3R | DUSt3R + 空间记忆，在线增量重建、去全局对齐 | [2024-spann3r](../../papers/3d-reconstruction/2024-spann3r.md) |
| ✅ | 2025 | Fast3R | 一次前向重建 1000+ 图，多视图并行 | [2025-fast3r](../../papers/3d-reconstruction/2025-fast3r.md) |
| ✅ | 2024 | MV-DUSt3R+ | 稀疏多视图单阶段重建（2 秒级） | [2024-mv-dust3r](../../papers/3d-reconstruction/2024-mv-dust3r.md) |
| ✅ | 2024 | MoGe | 单目仿射不变点图 + ROE 对齐配方，MoGe 线的根 | [2024-moge](../../papers/3d-reconstruction/2024-moge.md) |
| ✅ | 2024 | MASt3R-SLAM | 把 MASt3R 两视图先验包成完整实时 SLAM 系统（前端+回环+后端） | [2024-mast3r-slam](../../papers/3d-reconstruction/2024-mast3r-slam.md) |
| ✅ | 2025 | MUSt3R | DUSt3R 对称化 + 解码器逐层记忆，memory-based streaming 分支源头 | [2025-must3r](../../papers/3d-reconstruction/2025-must3r.md) |
| ✅ | 2025 | VGGT | 前馈视觉几何基础模型核心（CVPR 2025 Best Paper） | [2025-vggt](../../papers/3d-reconstruction/2025-vggt.md) |
| ✅ | 2025 | Depth Anything 3 | 任意视角 depth-ray 几何统一输出 | [2025-depth-anything-3](../../papers/3d-reconstruction/2025-depth-anything-3.md) |
| ✅ | 2025 | MapAnything | metric promptable 几何，自动驾驶主候选 | [2025-mapanything](../../papers/3d-reconstruction/2025-mapanything.md) |
| ✅ | 2025 | OmniVGGT | VGGT 几何先验 adapter，注入 any-prior | [2025-omnivggt](../../papers/3d-reconstruction/2025-omnivggt.md) |
| ✅ | 2025 | HunyuanWorld-Mirror | any-prior 世界重建 / 3DGS / NVS | [2025-hunyuanworld-mirror](../../papers/3d-reconstruction/2025-hunyuanworld-mirror.md) |
| ✅ | 2025 | CUT3R | 持续状态在线 / 流式重建 | [2025-cut3r](../../papers/3d-reconstruction/2025-cut3r.md) |
| ✅ | 2025 | MonST3R | 动态场景逐帧 pointmap | [2025-monst3r](../../papers/3d-reconstruction/2025-monst3r.md) |
| ✅ | 2025 | MegaSaM | 随手拍动态视频的快速鲁棒 SfM + 一致深度 | [2025-megasam](../../papers/3d-reconstruction/2025-megasam.md) |
| ✅ | 2026 | VGGT-Ω | VGGT scaling + register attention + 动态 | [2026-vggt-omega](../../papers/3d-reconstruction/2026-vggt-omega.md) |
| ✅ | 2026 | Pi3 | permutation-equivariant reference-free 几何 | [2026-pi3](../../papers/3d-reconstruction/2026-pi3.md) |
| ✅ | 2026 | LingBot-Map | streaming pose/depth/point cloud 建图 | [2026-lingbot-map](../../papers/3d-reconstruction/2026-lingbot-map.md) |
| ✅ | 2025 | Stream3R | causal transformer 流式重建 | [2025-stream3r](../../papers/3d-reconstruction/2025-stream3r.md) |
| ✅ | 2025 | Wint3R | windowed streaming 重建 | [2025-wint3r](../../papers/3d-reconstruction/2025-wint3r.md) |
| ✅ | 2025 | TTT3R | test-time training 流式重建 | [2025-ttt3r](../../papers/3d-reconstruction/2025-ttt3r.md) |
| ✅ | 2026 | MoGe-3 | 单目几何 2D→3D 稀疏体素细化，恢复细结构 | [2026-moge3](../../papers/3d-reconstruction/2026-moge3.md) |
| ✅ | 2026 | FoundationGeo | 单目 metric 几何，逐像素标定场桥接 relative→metric | [2026-foundationgeo](../../papers/3d-reconstruction/2026-foundationgeo.md) |
| ✅ | 2026 | MAGiSt3R | 多智能体协作前馈重建 + PGO 抑漂移 | [2026-magist3r](../../papers/3d-reconstruction/2026-magist3r.md) |
| ✅ | 2026 | D4RT | 编码一次 + 任意时空查询独立解码，单 decoder 统一 4D 几何接口 | [2026-d4rt](../../papers/3d-reconstruction/2026-d4rt.md) |
| ✅ | 2025 | AMB3R | 稀疏体素后端把多视图一致性降级为**表示层硬约束**；一套权重覆盖 metric 重建/在线 VO/大规模 SfM | [2025-amb3r](../../papers/3d-reconstruction/2025-amb3r.md) |
| ✅ | 2025 | StreamVGGT | 双向 VGGT 教师蒸馏 → 因果 KV-cache 学生，训练链最齐全的流式一档 | [2025-streamvggt](../../papers/3d-reconstruction/2025-streamvggt.md) |
| ✅ | 2025 | Dens3R | 单模型联合出点图+法向+匹配，「尺度不变」升级为「内在不变」 | [2025-dens3r](../../papers/3d-reconstruction/2025-dens3r.md) |
| ✅ | 2025 | 4D-LRM | 前馈直接回归 4D 高斯（可渲染表示），替代 3DGS 的每场景优化；NeurIPS 2025 | [2025-4d-lrm](../../papers/3d-reconstruction/2025-4d-lrm.md) |
| ✅ | 2025 | E3D-Bench | 统一协议重跑前馈 3D 方法；**其口径与各方法自报数字不可混用** | [2025-e3d-bench](../../papers/3d-reconstruction/2025-e3d-bench.md) |
| ✅ | 2025 | 前馈 3D 综述 | 该方向第一张系统分类图（本页时间轴错误的修正来源） | [2025-feedforward-3d-survey](../../papers/3d-reconstruction/2025-feedforward-3d-survey.md) |
| ✅ | 2026 | R³ | 位姿输出形式从绝对改成成对相对边 + 双置信度，长序列不漂移 | [2026-r3](../../papers/3d-reconstruction/2026-r3.md) |
| ✅ | 2026 | Trust3R | 冻结 MASt3R + NIW 证据头 → 闭式 Student-t，零采样分离 aleatoric/epistemic；ICML 2026 | [2026-trust3r](../../papers/3d-reconstruction/2026-trust3r.md) |
| ✅ | 2026 | Glob3R | 前馈匹配头 + 经典 BA，把一致性做在**优化层**（与 AMB3R 正好对照） | [2026-glob3r](../../papers/3d-reconstruction/2026-glob3r.md) |
| ✅ | 2026 | HD-VGGT | 量化「提分辨率能换到什么」：薄结构质变、位姿已饱和 | [2026-hd-vggt](../../papers/3d-reconstruction/2026-hd-vggt.md) |
| ✅ | 2026 | IGGT4D | 流式几何 + 开放词表实例分割（几何单向支撑实例） | [2026-iggt4d](../../papers/3d-reconstruction/2026-iggt4d.md) |
| ✅ | 2026 | VGGT-World | 不改 VGGT 双向注意力，用外挂 flow transformer 在**几何空间**预测未观测帧 | [2026-vggt-world](../../papers/3d-reconstruction/2026-vggt-world.md) |

### 跨方向关联（已分析，direction 含 3d-reconstruction）

这些论文主目录在别处，但也标注了 3d-reconstruction，重建 pipeline 会用到：

- [RoMa](../../papers/image-matching/2024-roma.md) / [RoMa v2](../../papers/image-matching/2025-romav2.md) / [LightGlue](../../papers/image-matching/2023-lightglue.md) / [GIM](../../papers/image-matching/2024-gim.md) / [LoMa](../../papers/image-matching/2026-loma.md) — 匹配前端，服务 SfM / 重建。
- [Xiaomi Auto World Model / JointWM](../../papers/world-models/2026-xiaomi-auto-world-model.md) — 重建-生成联合，含前馈 3DGS。

## 3. 已分析 vs 待补充 小结

- **已独立分析（3d-recon 主目录，32 篇）：** 历史里程碑 SIFT(2004)、KinectFusion(2011)、COLMAP(2016)、NeRF(2020)、Instant-NGP(2022)、3DGS(2023) 已补齐；前馈谱系 DUSt3R(2023)→MASt3R(2024)→{Spann3R、Fast3R、MV-DUSt3R、MASt3R-SLAM、MUSt3R}→VGGT(2025)→{Depth Anything 3、MapAnything、CUT3R、OmniVGGT、HunyuanWorld-Mirror}→{VGGT-Ω、Pi3、LingBot-Map}(2026) 全部入库；动态/流式分支 MonST3R、MegaSaM、Stream3R、Wint3R、TTT3R 亦已补齐；2026-07 新增单目几何 MoGe-3（2D→3D 体素细化）、FoundationGeo（单目 metric 标定场）、多智能体 MAGiSt3R，以及 D4RT——它把"稠密逐帧输出"这条主线之外的另一个轴打开：编码一次得固定场景表示，之后任意时空查询独立解码，任务差异只体现在查询模式而非 decoder head。2026-07-29 补齐三个**谱系承重节点**：MoGe(2024，MoGe-3 线的根)、MUSt3R(2025，Spann3R/CUT3R/STream3R 这条 memory-based streaming 分支的技术源头)、MASt3R-SLAM(2024，前馈先验 + 显式 SLAM 后端这条路的代表)。
- **本方向 survey 已全部落地为独立分析文件**，🟡/⬜ 清零。后续新论文按 paper-analysis SOP 增量补入并同步本表。
- **2026-08-03 补入 12 篇**（综述/评测 2 篇 + 3D 主线 10 篇）：AMB3R、StreamVGGT、Dens3R、4D-LRM、E3D-Bench、前馈 3D 综述、R³、Trust3R、Glob3R、HD-VGGT、IGGT4D、VGGT-World。这批的横向结论已并入 [visual-geometry-foundation-models](visual-geometry-foundation-models.md)（§3.10 表示层 vs 优化层、§3.11 三个正交增量、§3.12 评测口径警告）、[streaming-3d-reconstruction](streaming-3d-reconstruction.md)（§4.6 StreamVGGT vs STream3R、§4.7 流式三个机制轴）与 [scene-representation-paradigms](scene-representation-paradigms.md)（§3.5 第四种范式）。

## 4. 与前馈 3D 综述（arXiv 2507.14501）的对照

本仓 2026-08-03 深析了该方向第一篇系统综述，与本页的分类口径有三处分歧，逐条记录：

| 分歧点 | 综述的说法 | 本页原先的说法 | 判断 |
|---|---|---|---|
| 前馈范式的起点 | 约 2020（PixelNeRF 2021 已满足定义） | 2023 DUSt3R | **综述对，本页错**——已在结论先行与 §1 时间轴修正。DUSt3R 是「前馈+pointmap+无位姿」这一支的起点，不是前馈本身的起点 |
| 2023 是否是分期界线 | 不设此界线 | 设为一个 section 边界 | **本页更准**——2023 同时出现 3DGS 与 DUSt3R，确实是显式表示与前馈 pointmap 两条线的共同拐点，保留 |
| causal/streaming 的地位 | 散在三个不相邻小节里，不视为独立主线 | 作为一条主线（有独立对比文件） | **本页更准**，这也是两边**最根本的方法论分歧**：综述按「输出什么表示」分类，本页按「怎么处理时序」也切一刀 |

综述覆盖情况（本仓 38 个 slug 的映射结论）：**14 篇被综述明确点名**（12 篇在其 §2.2 Pointmap 节，2 篇作为 NeRF/3DGS 奠基引用），**3 篇在其时间范围外**（SIFT / KinectFusion / Instant-NGP），**21 篇未被覆盖**（综述截稿约 2025-12）。

**两处疑似综述错误**（已记入分析文件，引用前须留意）：其 §5.4 把注意力开销写成「cubic increase」（应为 quadratic）；Table 4 的 Stream3R δ<1.25 写成 70.5，未归一化。

**使用禁令**：不要引用综述 §4.3 的任何数字——其汇总口径与各方法自报值混杂，与 §3.12 记的 E3D-Bench 问题同类。

详见分析：[前馈 3D 综述](../../papers/3d-reconstruction/2025-feedforward-3d-survey.md)

## 5. 补齐路线（按缺口结构，非按时间）

已完成（2026-07-01 起）：经典基石 SIFT/KinectFusion/COLMAP/NeRF/Instant-NGP/3DGS 与前馈 pointmap 主线 DUSt3R→MASt3R→VGGT→{MapAnything, CUT3R, DA3, …}→{VGGT-Ω, Pi3, LingBot-Map} 全部入库；动态/流式分支亦已补齐。

剩余缺口按结构性影响排序（与综述分析、4D-LRM 分析的独立诊断一致）：

**P0 — 补了才能修谱系断裂**

1. **Splatt3R / NoPoSplat** — pointmap 线与 3DGS 线之间那道缝。缺它，已入库的 HunyuanWorld-Mirror 与 4D-LRM 都没有根可挂。
2. **GS-LRM** — 4D-LRM 的直接前身。**2026-08-04 加权**：同时是新入库 [iLRM](../../papers/3d-reconstruction/2025-ilrm.md) 的**主要靶子**，缺它，iLRM 的「相对算力 1 : 0.08」与「RE10K 28.10 vs 28.65」两个核心断言都没有参照系。
3. **Long-LRM**（2026-08-04 新增）— iLRM 540×960 长序列的主要对照（23.97@0.84 s vs 24.30@0.53 s，并有「256 视角 Long-LRM OOM 而 iLRM 完成」这个关键对比），也是 undistorted DL3DV 去畸变脚本 `prosess_dl3dv.py` 的出处。
4. **LIRM**（2026-08-04 新增）— 新入库 [LSRM](../../papers/3d-reconstruction/2026-lsrm.md) 的直接前作，论文的 **+2.4 dB / LPIPS −40%** 全部是相对它算的，缺它这组主结果悬空。
5. **GLOMAP** — [VGFM §3.10](visual-geometry-foundation-models.md) 讨论「经典全局 SfM 后端能给到什么」时无处可指；也是「接后端到现成前馈模型」这个自建实验的具体对象。

> **2026-08-04 记一条结构性观察**：上面第 2/3/4 项构成一个**连片缺口** —— iLRM 与 LSRM 两篇 2026 新入库论文的主要靶子与主要对照**全部不在库里**，「前馈 3DGS / LRM」这条支线目前悬空。补 GS-LRM + Long-LRM + LIRM 的收益高于继续铺 Tier-2 新论文，因为它决定已入库的两篇能不能被正确解读。

**P1 — 补了才有完整史**

1. **前馈 NeRF 的根：PixelNeRF / LRM / MVSNeRF** — 这是上面时间轴错误的实质来源；**LRM 同时是已入库 4D-LRM 与 LSRM 的根**。
2. **前馈 3DGS 主线：PixelSplat / MVSplat / AnySplat** — 前两篇同时是 iLRM 的 baseline（pixelSplat RE10K 25.89@0.101 s、MVSplat DL3DV 6 视角 22.93）；**DepthSplat** 也在此列（iLRM 的 cost-volume 一线主要对照，且是「多视角变多反而退化」现象的实例）。
3. **IGGT**（arXiv 2510.22706）— IGGT4D 的前身。
4. **4D-GS** — 与 4D-LRM 的「直接回归」构成「canonical + 形变场」对照。
5. **VGGT4D / AnyUp / MoGe-2** — HD-VGGT、MoGe 线各自的谱系缺口。
6. **4DGT / NeoVerse**（2026-08-04 新增）— 新入库 [NoPo4D](../../papers/3d-reconstruction/2026-nopo4d.md) 标注的必要上游，是理解其监督方式的前提；同篇还缺 DGGT / AnySplat / NoPoSplat（后者已在 P0 第 1 项）。

**P2 — 声明为边界，不建议补**

1. **3D-free 分支（LVSM / SRT / PE-Fields）** 与 **mesh/SDF/occupancy 分支** — 综述覆盖但与本仓关注点（几何量精度、流式、metric）交集小。建议在本页显式**声明为范围边界**，而不是留成无限的欠账。

> 补充新论文后：填好 frontmatter（2021 年前的标 `landmark: true`），运行 `python3 scripts/build_indices.py` 重建索引，本页状态同步更新。
