---
type: method-comparison
title: "场景表示范式对比：经典几何 / 神经渲染 / 显式高斯"
direction: [3d-reconstruction, novel-view-synthesis, dense-vision]
methods: [COLMAP, NeRF, 3DGS, 4D-LRM, NoDrift3R, Instant NuRec, ATSplat, GenSplatCodec]
status: initial-completed
confidence: medium
updated: '2026-11-30'
---

# 场景表示范式对比：COLMAP / NeRF / 3D Gaussian Splatting

> 证据范围：以三者原论文与官方仓库为主（见各自分析文件）。三者不是同类可换算的方法，而是**从图像到三维/新视角**这条链上三种互补范式；本对比讲清各自定位、依赖关系与选型。

## 结论先行

| 推荐定位 | Method | 主要理由 | 主要风险 |
|---|---|---|---|
| **几何/位姿事实标准** | **COLMAP** | 无序图像 → 相机位姿 + 稀疏/稠密点云的经典 SfM+MVS 管线；至今是 NeRF/3DGS 的输入与 benchmark 真值来源 | 迭代优化慢、对弱纹理/重复纹理敏感、无学习先验 |
| **神经隐式表示分水岭** | **NeRF** | 坐标 MLP + 体渲染，连续隐式场，新视角合成质量里程碑；催生整条 neural rendering 谱系 | 训练/渲染慢（原版每场景数小时、渲染非实时）；需已知相机（通常来自 COLMAP） |
| **实时显式表示主流** | **3DGS** | 各向异性 3D 高斯 + 可微分光栅化，1080p 实时（论文实测 130-200 FPS）高质量 NVS；训练分钟级 | 显存/存储大、几何非表面精确、动态/稀疏视图需扩展；权重许可非商用 |
| **前馈式可渲染表示（跳过每场景优化）** | **4D-LRM** | 一次前馈直接回归 4D 高斯（可渲染表示），把 3DGS 的每场景优化换成跨场景学习；纯渲染损失监督，位姿是**输入**而非输出 | **无官方仓库**——项目页 Code 链接与 `Mars-tin/4D-LRM` 都 301 跳到 `Mars-tin/fast-spatial-mem`，而该仓库 README 与 HF 模型卡**自述为第三方复现/自训版本**（实为作者后续工作 FSM 的官方仓库）；其评测集是 Stereo4D/NVIDIA/DL3DV 而非论文的 Objaverse4D/Consistent4D，**指标不可互换**；`LICENSE.md` 声明无单一许可证适用、LRM 路径含 Adobe Research License 等非商用上游 |

## 1. 三者定位（不是替代，是链条）

- **COLMAP**（2016，经典几何）：从图像**恢复相机与稀疏/稠密几何**。它是上游——NeRF 与 3DGS 训练前几乎都先用 COLMAP 估相机位姿和点云初始化。
- **NeRF**（2020，神经隐式）：给定 posed 图像，用坐标 MLP 隐式编码辐射场，体渲染出新视角。开创 neural rendering，但慢。
- **3DGS**（2023，显式高斯）：同样是 posed 图像 → 新视角，但用**显式**高斯点集 + 光栅化替代隐式 MLP + 体渲染，把质量与实时性同时拉起来，成为当前 NVS 主流表示。

典型 pipeline：`图像 → COLMAP（位姿 + 点云）→ NeRF 或 3DGS（新视角合成 / 场景表示）`。

## 2. 一页总表

| 维度 | COLMAP | NeRF | 3DGS |
|---|---|---|---|
| 年份 / venue | 2016 / CVPR+ECCV | 2020 / ECCV (Oral) | 2023 / SIGGRAPH (TOG) |
| 范式 | 增量式 SfM + PatchMatch MVS（经典几何优化） | 坐标 MLP + 神经辐射场 + 体渲染（隐式） | 各向异性 3D 高斯 + 可微分 tile 光栅化（显式） |
| 输入 | 无序/无标定图像集合 | posed 图像（相机通常来自 COLMAP） | posed 图像 + 点云初始化（通常来自 COLMAP） |
| 输出 | 相机内外参 + 稀疏点云 + 稠密深度/点云 | 连续辐射场 → 新视角图像 + 深度 | 高斯点集 → 新视角图像（实时） |
| 场景表示 | 点云（离散、无外观模型） | 隐式（MLP 权重里） | 显式（高斯参数：位置/协方差/颜色/透明度） |
| 速度 | 重建慢（迭代 BA/PatchMatch） | 训练慢（原版每场景数小时）、渲染非实时 | 训练分钟级、渲染 1080p 实时（论文实测 130-200 FPS） |
| 是否需要相机先验 | 否（自己估） | 是（依赖 COLMAP 等） | 是（依赖 COLMAP 等，点云初始化） |
| 主要用途 | 位姿/几何真值、SfM/MVS、下游初始化 | 高保真 NVS、隐式几何、研究基座 | 实时 NVS、可编辑显式场景、下游 3D 资产 |
| 代码 / 许可证 | [colmap/colmap](https://github.com/colmap/colmap)；new BSD | [bmild/nerf](https://github.com/bmild/nerf)；MIT | [graphdeco-inria/gaussian-splatting](https://github.com/graphdeco-inria/gaussian-splatting)；非商用研究许可 |

## 3. 关键差异

- **隐式 vs 显式**：NeRF 把场景压进 MLP 权重（隐式、紧凑但渲染需逐点采样、慢）；3DGS 用显式高斯点（占存储但光栅化快、可直接编辑/操作）。这是 2020→2023 从"神经隐式"转向"显式可微渲染"的核心转折。
- **优化 vs 学习先验**：COLMAP 是纯几何优化、无数据先验，泛化靠工程鲁棒性；NeRF/3DGS 是每场景过拟合式优化（不是跨场景学习模型），仍依赖 COLMAP 提供初值。
- **与前馈重建的关系**：本表三者都是**每场景优化**范式；而 [visual-geometry-foundation-models 对比](visual-geometry-foundation-models.md) 里的 DUSt3R/VGGT/DA3 等是**前馈**范式（一次推理、跨场景泛化），近年正试图用前馈模型替代 COLMAP 的位姿估计、并直接前馈输出 3DGS（如 DA3 的 feed-forward 3DGS）。两张表合起来才是完整图景。

## 3.5 第四种范式：前馈式**可渲染表示**回归（4D-LRM）

前三个范式（COLMAP / NeRF / 3DGS）都是**每场景优化**。[VGFM 对比](visual-geometry-foundation-models.md) 里的 DUSt3R/VGGT/DA3 是前馈的，但回归的是**几何量**（点图、深度、位姿）。4D-LRM 占的是第四格：**前馈 + 回归可渲染表示**——一次前向直接吐出 4D 高斯。

| 维度 | 几何量回归派（VGGT / DUSt3R / DA3） | 可渲染表示回归派（4D-LRM） |
|---|---|---|
| 回归目标 | 点图 / 深度 / 位姿（几何量） | 4D 高斯参数（可渲染表示） |
| 位姿的角色 | **输出** | **输入** |
| 监督信号 | 几何 GT（深度图、位姿真值） | **纯渲染损失**（无几何 GT） |
| 报告什么指标 | Acc / Comp / ATE | PSNR / SSIM / LPIPS |
| 怎么失效 | 几何漂移 | 渲染伪影 |
| 与 3DGS 的关系 | 常作为 3DGS 的位姿/初始化上游 | **替代** 3DGS 的每场景优化本身 |

**为什么两派的精度不可比**：渲染损失不惩罚几何误差。一组高斯可以渲得很像却在空间中摆错位置（PSNR 高、几何全错），反之几何精确也不保证渲得好看。所以两派的数字**不存在换算关系**，选型要先回答一个更前面的问题：**要测量，还是要看**。要测量（机器人抓取、碰撞检测、里程计）走几何量回归派；要看（新视角、内容生成、可视化）走可渲染表示派。

**与 VGGT-World 的分界（同为「前馈 + 4D」但性质不同）**：4D-LRM 做的是**插值已观测**——时空区间内有观测，是拟合问题，答案唯一。VGGT-World 做的是**外推未观测**——预测下一帧，是生成问题，答案多模态。4D-LRM 结构上**无法外推**：时间边缘密度趋零，超出观测区间就没有可依据的信号。两者不能视为同一任务的不同方法。

**可比性说明**：

- 4D-LRM 与 3DGS/NeRF **不同评测集也不同协议**（前者 Objaverse4D/Consistent4D 物体级，后者场景级 NVS benchmark），不存在直接对照数字。
- 那个第三方仓库的 4 个 checkpoint（HF，约 17.8 GB）**评测集是 Stereo4D/NVIDIA/DL3DV**，与论文表格不是同一批数据，**拿它的输出对论文数字不成立**；其数据处理脚本仍是未勾选的 TODO。
- 论文的 Eq. (2)(3) 三种读法（交叉项即速度、条件化收缩不确定性、外推失效机制）是本仓分析的推导，**非原文**。原始 patch size、 $SO(4)$ 双四元数左右乘约定、FLOPs/显存、与 IGT-4D / HunyuanWorld-Mirror 的逐项差异、官方许可证均**未核到**。

**本仓谱系断裂**：4D-LRM 的**直接前身 GS-LRM 未建档**，导致这条线在本仓没有根。同批的前馈 3D 综述分析也独立指出同一问题（Splatt3R / NoPoSplat 这道 pointmap↔3DGS 的缝完全缺失），两处诊断一致——见 [development-survey](development-survey.md) 的补齐清单。

详见分析：[4D-LRM](../../papers/3d-reconstruction/2025-4d-lrm.md)

## 4. 场景化选择

| 场景 | 推荐 | 原因 |
|---|---|---|
| 只要相机位姿 / 点云真值 | COLMAP | 事实标准，下游 NeRF/3DGS 的前置 |
| 高保真离线 NVS、研究隐式表示 | NeRF（或其后继 Instant-NGP/Mip-NeRF） | 隐式场质量高；加速版解决慢的问题 |
| 实时 NVS、可编辑场景、3D 资产 | 3DGS | 实时 + 高质量 + 显式可操作 |
| 想跳过每场景优化、直接前馈 | 见前馈几何模型对比 | DUSt3R/VGGT/DA3 前馈估位姿甚至直接出 3DGS |
| 动态物体、已有位姿、要一次前馈出可渲染 4D | 4D-LRM 的路线（无官方实现） | 前馈回归 4D 高斯，跳过每场景优化；但无官方代码，第三方仓库自述为非官方复现且评测集不同 |
| 拿不准该走几何量还是可渲染表示 | 先问「要测量还是要看」 | 渲染损失不惩罚几何误差，两派数字无换算关系（见 §3.5） |

## 5. 证据与不确定性

- 已确认：三者的范式、输入输出、依赖关系、许可证来自各自论文与官方仓库（见 Sources）。
- 3DGS 实时帧率（130-200 FPS）为论文在特定数据集/硬件上的实测，跨场景会变化。
- 本对比不含定量 PSNR/SSIM 横评——三者评测协议与场景不完全一致，跨论文数值不可直接比较。
- NeRF/3DGS 后继工作（Instant-NGP、Mip-NeRF、2DGS、动态 4DGS 等）众多，本表只锚定三个范式起点。

## 6. 后续动作

- [ ] 视需要补 2DGS / 4DGS（3DGS 扩展线）——Instant-NGP 已建档（[2022-instant-ngp](../../papers/3d-reconstruction/2022-instant-ngp.md)），Mip-NeRF 仍缺
- [ ] **P0：补 GS-LRM**——4D-LRM 的直接前身，缺它这条前馈可渲染表示线在本仓没有根
- [ ] **P0：补 Splatt3R / NoPoSplat**——pointmap 线与 3DGS 线之间的缝，缺它已入库的 HunyuanWorld-Mirror 也挂不上根（前馈 3D 综述分析独立指出同一缺口）
- [ ] 补 4D-GS 作为「canonical + 形变场」对照——与 4D-LRM 的「直接回归 4D 高斯」是同任务的两条路
- [ ] 跟踪 4D-LRM 官方发布（目前只有作者后续工作 FSM 的仓库，自述非官方复现）

## Sources

- COLMAP 分析：[`../../papers/3d-reconstruction/2016-colmap.md`](../../papers/3d-reconstruction/2016-colmap.md)
- NeRF 分析：[`../../papers/3d-reconstruction/2020-nerf.md`](../../papers/3d-reconstruction/2020-nerf.md)
- 3DGS 分析：[`../../papers/3d-reconstruction/2023-3dgs.md`](../../papers/3d-reconstruction/2023-3dgs.md)
- 前馈几何模型对比：[`visual-geometry-foundation-models.md`](visual-geometry-foundation-models.md)
- 发展全景：[`development-survey.md`](development-survey.md)
- 4D-LRM 分析：[`../../papers/3d-reconstruction/2025-4d-lrm.md`](../../papers/3d-reconstruction/2025-4d-lrm.md)；paper: <https://arxiv.org/abs/2506.18890>（NeurIPS 2025，无官方仓库）


## 2026-11-30 补充：前馈高斯的四个不同目标

本批四篇都输出或使用高斯，但分别优化几何耦合、驾驶仿真、紧凑预算与传输压缩。**选择顺序应先匹配相机条件与目标，再看本论文同协议表内结果**。

| 方法 | 输入 / 输出 | 核心改动 | 监督 / 数据口径 | 复现状态与适用边界 |
|---|---|---|---|---|
| [NoDrift3R](../../papers/3d-reconstruction/2026-nodrift3r.md) | 无姿态图像→相机、深度、可渲染高斯 | 射线图与深度共同确定高斯中心，渲染损失反馈几何；重叠课程 | DL3DV、RE10K；含目标位姿优化的评估要单列 | 代码/4权重存在，replay实现未定位；代码非商用，权重许可未明确 |
| [Instant NuRec](../../papers/3d-reconstruction/2026-instant-nurec.md) | 驾驶序列/标定条件→静态/动态高斯及仿真场景 | ViT几何感知、多头、dense/selective和场景分块合并 | 公开Waymo及内部驾驶数据；深度逐帧尺度对齐 | 推理/3权重/部分训练公开；完整多相机和point-query训练未开 |
| [ATSplat](../../papers/3d-reconstruction/2026-atsplat.md) | 带相机多视图→紧凑高斯 | 粗深度锚点+渲染误差训练的自适应token扩展 | RE10K双视图、DL3DV六视图；高斯数量随设置变化 | 官方Code/Models仍soon；当前无法运行原方法 |
| [GenSplatCodec](../../papers/3d-reconstruction/2026-gensplatcodec.md) | 带相机稀疏图像→结构/外观码流→生成新视角 | 显式高斯结构+参考latent+几何引导单步生成 | DL3DV/RE10K，码率包含两流；训练代理未包含所有实际字节 | 未找到官方实现；生成纹理真实性、参考缓存和查询计费待核 |

### 同表证据与跨论文禁区

- NoDrift3R [v2 Table 1/2](https://arxiv.org/html/2607.07168v2)：DL3DV24视图PSNR24.242 vs YoNoSplat22.174；位姿AUC@5为0.949 vs0.778。收益关联几何/渲染耦合，但须保持视图数和目标位姿优化协议。
- Instant NuRec [v3 Table 1](https://arxiv.org/html/2607.14203v3)：Waymo PSNR28.26 vs DGGT26.25；深度经逐帧尺度对齐，不能写成原始米制误差。内部约1.5秒重建与NuRec约75分钟的对照未充分给计时边界，不能直接作为本机加速比。
- ATSplat [v2 Table 1](https://arxiv.org/html/2607.20417v2)：RE10K双视图28.46dB/23K高斯，iLRM28.65dB/131K，体现预算折中而非PSNR全面支配；Table2 DL3DV六视图27.28dB/120K，DepthSplat24.19dB/688K。
- GenSplatCodec [v1 Table I/V](https://arxiv.org/html/2607.24403v1)：DL3DV Mid20.02dB/0.376MB，YoNoSplat+SOGS20.04dB/1.199MB；不同码率点，不能视为严格等码率。累计消融朴素生成到完整方法LPIPS0.343→0.332，并非隔离每项机制。

DL3DV标签相同也不足以跨这四篇PSNR排名：视角数、分辨率、选帧、已知相机、优化与压缩条件不同。高斯数量少、码流小、前向快是三个不同轴；生成输出的感知分数也不能替代几何测量真实性。

**选型**：无姿态NVS优先考察NoDrift3R；闭环驾驶仿真考察Instant NuRec的动态支持和数据接口；固定渲染预算跟踪ATSplat发布；低带宽传输关注GenSplatCodec双流成本。若目标是地图测量，先验收几何和尺度，不以生成细节充当观测。资源状态核查于2026-11-30，均未独立运行。
