---
type: method-comparison
title: "Any-view Visual Geometry Foundation Models"
direction: [3d-reconstruction, dense-vision, robotics-autonomous-driving]
methods: [Depth-Anything-3, VGGT-Omega, VGGT, Pi3, Pi4, MapAnything, LingBot-Map, Depth-Anything-2, DUSt3R, MASt3R, CUT3R, MoGe, MoGe-3, FoundationGeo, D4RT, R3, AMB3R, Glob3R, Dens3R, HD-VGGT, Trust3R, OmniX, VidMap, VIDAR, LRFM, MoGe-2]
status: initial-completed
confidence: medium
updated: '2026-12-08'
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
| **长序列位姿参数化主候选（低成本可复现）** | **R³** | 把位姿的**输出形式**从绝对改成成对相对边 + 旋转/平移解耦置信度，绝对轨迹降级为下游加权装配；7-Scenes 200→1000 帧 Acc/Comp 几乎不退化（0.021/0.018→0.022/0.017），DL3DV 304–439 帧 ATE-norm 1.16% vs InfiniteVGGT 2.85% 且 25 场景赢 24；置信度门控使 ETH3D distractor ATE 0.998→0.244（单趟因果，无需多趟离线检测）；372M 参数、6×48GB 训练、数据全公开、backbone 冻结——**本表训练门槛最低的一档** | 短片段（50–90 帧）与 VGGT/DA3-Large 互有胜负，几何能力受冻结 DA3 backbone 上限约束，收益专在长序列与鲁棒性；附录 J 自承很长流仍需周期性 reset（无回环、无 BA）；**评测代码未发布**，主表数字不可独立复核；代码 Apache-2.0 但训练目录 NOTICE 与 HF 权重均限非商用，整链不可商用 |
| **表示层一致性 + 一权重多任务主候选（训练开源）** | **AMB3R** | 指出 pointmap 假设的「像素↔3D 点双射」实为多对一，在冻结 VGGT 前端后接**稀疏体素 Transformer 后端**，同体素像素特征强制平均——把多视图一致性从优化目标降级为**表示层硬约束**（空间紧致性）；Zero Conv 注入回冻结 decoder，一套权重零微调覆盖 metric 重建 / 在线 VO / 大规模 SfM；`train.py`+`train_metric.py`+`docs/train.md` 完整，训练成本自述低一个数量级 | **LICENSE/NOTICE 全部 404**，按默认版权作者保留全部权利，且 `thirdparty/` 继承 dust3r/croco 多为 CC BY-NC，商用无授权依据；主权重需手动从 Google Drive 下；已发布权重的 KNN 插值存在体素/点坐标系轻微错位（网络训练时已内部补偿），修正实现须加 `--interp_v2` 且**两者不可混用**；后端参数量与「12 vs 11 数据集」口径不明；无体素分辨率敏感性消融 |
| **优化层一致性主候选（经典 BA 回归）** | **Glob3R** | 把后端做在**优化层**：前馈匹配头出稠密对应，交给经典 BA 求全局一致位姿；ETH3D RTA@1 73.27 vs AMB3R 35.55（2× 以上），验证细尺度精度目前只有优化层能给 | **仓库是空壳**（仅一个 2399 B README，LICENSE/requirements/setup/demo/train 全 404），README TODO 里 `Inference Code Release` 与 `Evaluation Script` 均未勾选，**训练代码甚至不在承诺范围内**→匹配头大概率永远要自己实现；BibTeX 作者仍写 `Anonymous Authors`；训练数据/超参/阈值/求解器库全部未核到 |
| **单模型内在一致性主候选（多输出几何量）** | **Dens3R** | 在同一 backbone 上联合出点图 + 法向 + 匹配，把「尺度不变」升级为「内在不变」：法向 = 点图偏导的归一化叉积，约束点图的**一阶微分结构**，与位置损失作用在不同「频段」 | **许可证冲突**：仓库 LICENSE 正文写 CC BY-NC-SA 4.0（继承 croco/dust3r/mast3r），但 ModelScope 模型页标 Apache-2.0——按更严一侧处理，且有 ShareAlike 传染；**权重分叉论文未提**：`unify.pth`(2.38 GB) 是无内部数据版、`normal.pth`(1.75 GB) 才对应论文法向指标，**用 unify.pth 复现 Tab. 1/6 不会对上**；训练不可复现（1177 条文件树无 `train.py`、无训练 config、31 个数据集无 loader）；venue 三方冲突（arXiv 无 Comments / README BibTeX 写 ICLR 2026 / ar5iv 渲染 ACM 模板） |
| **高分辨率增益上界参考（不可复现）** | **HD-VGGT** | 把「提分辨率能换到什么」量化成三档：薄结构完整性是**质变**（NRGBD Comp. −61%）、边界锐度是量变、**位姿增益≈0**（RRA@30 99.97→99.99 已饱和，位姿是全局量而全局推理仍跑在 518） | **零开源**（arXiv v1/v2 Comments 空、正文含脚注致谢结论均无 GitHub/项目页、无 release 承诺，GitHub 搜索 `HD-VGGT` total_count 0，5 个猜测仓库全 404）；**高分支实际分辨率论文全文从未给出**，与 VGGT 的对比混杂了分辨率/新增 9 个数据集/参数量/架构四个变量；全文无 FLOPs/显存/延迟/参数量；两处内部不一致（声明的 w/o-FM 消融在五张表中都不存在；ETH3D-HR 声明了但无结果） |
| **稠密 4D 轨迹主候选（训练可跑）** | **OmniX** | 直接建在 DA3 之上（Fig. 1 图注 "Built upon DepthAnything3"），保留深度/光线图/相机输出再加轨迹模块；top-20% dynamic token + 轨迹变换基使全局注意力代价降到 20%（runtime 4.10→2.15 s、FLOPs 15.25→12.07 T）；568.7M 为 4D 一档最小；**训练码齐全**且另有配套数据引擎仓库——4D 方向罕见 | **主仓库 259 blob 内无 LICENSE**，默认全权保留、不可再分发（实质障碍非形式瑕疵）；**显存 21999 MB 全表最高**（St4RTrack 的 6.7 倍）且 $T^2$ 输出规模使其随帧数二次增长；FLOPs 与 runtime 双输 TraceAnything；训练数据源各方法完全不同且 data scaling 曲线陡峭（2.8K→13.9K 场景 +34%），**架构 vs 数据的贡献无法分离**；32 帧泛化是无数据支撑的声明 |
| **「不训练」范式主候选（视频 SfM）** | **VidMap** | 零可学习参数的显式优化管线，把 SLAM 的时序信任结构搬进全局 SfM：只用顺序边建轨迹、回环作带标签独立观测、两类边不同鲁棒核；度量单目深度作可优化逐图尺度的软先验（拿掉后 LaMAR 100m AUC 89.3→13.6）；Apache-2.0、271 blob | **官方 README 自承复现数值与论文不一致**（"newer COLMAP revision, higher loop-closure loss weights"）——开源宽松但跑不出论文数字；Table 1 两区块跨列不可比（"cannot use calibration" vs "requires calibration"），88.5 vs ViPE 76.6 只在同区块成立；venue 未确认（arXiv Comments 空） |
| **不确定性量化主候选（近零开销）** | **Trust3R** | 冻结 MASt3R + NIW 证据头出 $(\kappa,\nu,\mathbf{L})$ → 闭式多元 Student-t，**零采样**分离 aleatoric/epistemic；ScanNet++ AURC −25%、AUSE −41%、Spearman ρ 0.2837→0.4930；49.35→80.92 ms/pair vs MC dropout 1225.77 / deep ensembles 316.88；只重训两个轻头 ≈10.5 GPU·h | **无任何官方 Trust3R 权重**（README 明说 checkpoints 不入 git，只给上游 MASt3R backbone 的 wget）；CC BY-NC-SA 4.0 非商用；不确定性质量仅在 MASt3R 这一 backbone 上验证，能否迁到 VGGT/DA3 无证据 |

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
| 上千帧长序列要位姿不漂移且显存有界，算力预算有限 | R³ | 相对参数化治漂移、显式 keyframe bank 治显存，两个失效模式分别被处理；6×48GB 即可训练，backbone 冻结使实验周期短 |
| 想低成本做「换监督目标」类对照实验（而非训练新 backbone） | R³ | 只在冻结 DA3 上加约 110M 可训练的薄控制层；消融已证明增益来自参数化本身而非 backbone/数据 |
| 需要可解释、可干预的流式记忆（而非隐状态） | R³ | keyframe bank 的准入（token 新颖度）与淘汰（效用 $u=d\,c$ ）是显式公式，哪帧被拒、为何被逐出都可读出 |
| 要 metric 重建 / 在线 VO / 大规模 SfM 三件事共用一套权重，且能自己训 | AMB3R | 冻结 VGGT + 体素后端，零微调切三个任务；训练码与 `docs/train.md` 齐全，是本表少数「训练可跑」的一档（但许可证缺失，商用不可） |
| 要**亚度级/亚像素级**位姿精度，愿意付经典优化的时间成本 | Glob3R 的路线（自己实现）或直接接 GLOMAP/Instant-SfM | 体素聚合的精度地板是体素边长，粗尺度不一致能消、亚度误差消不掉；细尺度目前只有优化层给得出（ETH3D RTA@1 73.27 vs 35.55） |
| 单模型要同时出点图 + 法向 + 匹配且要求彼此自洽 | Dens3R（注意权重分叉） | 深度—点图是硬约束（无独立深度头），法向/匹配是软耦合；复现法向指标必须用 `normal.pth` 而非 `unify.pth` |
| 要下游可用的**不确定性**（主动重建、加权融合、失败检测） | Trust3R | 闭式证据分布，单次前向出 aleatoric/epistemic，开销约 +30 ms/pair，比 MC dropout 快 25× |
| 想知道「继续堆分辨率还有多少空间」 | HD-VGGT（只读结论，不可复现） | 薄结构完整性还有质变空间，位姿已饱和——分辨率投入应指向**几何完整性指标**而非位姿榜 |
| 动态视频要稠密 3D 点轨迹，且**要能自己训**（不只是读结论） | OmniX | 本表 4D 一档唯一训练码齐全的（`src/train.py` + `configs/train.yaml` + 配套数据引擎仓库）；建在 DA3 上，与本表主体谱系连续。**但先算显存**：21999 MB 起步且随帧数二次增长；**且无 LICENSE，不可再分发** |
| 有视频序列、要全局最优位姿且不想训练任何东西 | VidMap | 零可学习参数，全部是冻结现成模型（RoMa v2 / DA3 / MegaLoc / GeoCalib / RePoseD）+ GLOMAP 改造；长窗口优势越大（10m 领先 5.3 点 → 100m 领先 11.2 点）。**但 README 自承复现对不上论文** |
| 有 IMU、要**度量尺度**的稠密图 | VIDAR 的策略（自己实现，无代码） | 结论可直接抄：**不要硬替换位姿**，让 DA3 自由重建再用 Umeyama 相似变换搬进 VIO 坐标系；尺度误差 0.458→0.009。轻重分离的资源账（SVO < 1 GB vs DA3 9560 MB）适用于本表任何重型模型 |
| 想在冻结 backbone 的 latent 上做**生成** | 先读 LRFM 的机制结论（无代码） | 检查归一化层把 latent 约束到什么流形上——LayerNorm ⇒ 超球面；在 $\mathbb{R}^{4C}$ 上做欧氏流匹配会穿过低密度内部导致 mode collapse。消融坐实：换回欧氏后 LPIPS 恶化约 44% |
| 研究架构机制 | DA3 vs VGGT vs Pi3 vs D4RT vs R³ vs AMB3R vs Glob3R vs OmniX | DA3 的“plain transformer + depth-ray”与 VGGT/Pi3 是清晰对照；R³ 加一个正交轴（位姿输出形式）；AMB3R/Glob3R 再加一个——**一致性在哪一层保证**（表示层 vs 优化层） |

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
| 训练代码 | 未开源（2026-08-03 复核：133 blob 内无 train 脚本） | **是**——2025-07-06 起 `training/` 含训练代码与自定义数据集微调示例 | 未开源（2026-08-03 复核：36 blob 内无 train 脚本），公开仓库只有 inference/demo/model code | 是，training branch；完整训练数据/算力不可完整复刻 | 是 | 未开源（2026-08-03 复核：1027 blob 内无 train 脚本，仅推理与部署） |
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

### 3.8.1 同一分支的第二篇：OmniX，以及两篇独立得到的同一条消融

[OmniX](../../papers/3d-reconstruction/2026-omnix.md) 与 D4RT 解同一个问题（稠密 4D 点轨迹），但**架构选择相反**，而且**都建立在本表主体之上**——OmniX 论文 Fig. 1 图注明写 "Built upon DepthAnything3"，即它是在 DA3 之上加一个轨迹模块，不是另起一个 backbone。

| 维度 | OmniX | D4RT |
|---|---|---|
| 与本表主体的关系 | **直接建在 DA3 上**（保留深度 + 光线图 + 相机参数输出，新增轨迹模块） | 独立 ViT-g 编码器，不复用本表任何模型 |
| 轨迹如何得到 | 稠密逐帧输出：top-20% token 当 dynamic token，预测轨迹变换基（9 通道 = 6D 旋转 + 3D 平移），可变形采样头插值成逐像素变换 | 查询式：`q=(u,v,t_src,t_tgt,t_cam)` 独立 cross-attend 解码 |
| 输出规模与什么耦合 | 与 $T^2$ 耦合（ $T\times T$ 的输出规模），序列变长显存二次增长 | 与查询数量解耦，编码只算一次 |
| 参数量 | 568.7M（比 VDPM 的 1660M 小 3 倍，本表 4D 一档最小） | encoder ViT-g + decoder 144M |
| 显存 | **21999 MB，全表最高，是 St4RTrack 的 6.7 倍** | 论文未给逐方法显存 |
| 吞吐 | runtime 2.15 s（稀疏化前 4.10 s）、FLOPs 12.07 T（前 15.25 T）；**但都输给 TraceAnything 的 8.79 T / 1.05 s** | 200+ FPS，Fig. 3 精度与吞吐同时占右上角 |
| 开源 | **训练码齐全**（`src/train.py` + `configs/train.yaml`，另有配套数据引擎仓库 `yanqinJiang/Data-Engine-OmniX`）——4D 方向罕见的高分配置；**但主仓库 259 blob 内无 LICENSE**，默认全权保留，法律上不可再分发 | **零开源**，项目页与 arXiv 均无仓库入口 |

**两篇独立得到的同一条消融，是本节最有价值的部分**。OmniX 的 SSA 模块消融：带 query 间自注意力 0.293、不带 0.297，论文原文写 "Surprisingly, these self-attention layers... yield negligible performance gains"，最终模型**直接把这些层删了**；而交叉注意力一去掉就从 0.293 崩到 0.171（−41.6%）。D4RT 独立地把「查询之间不做自注意力」写成 "deliberate design decision"，并报告早期实验中开启 query 间自注意力会**明显掉性能**。

- 两篇互不引用、架构相反（稠密逐帧 vs 查询式）、评测集不同，却在同一个设计点上给出同向结论——这比任一篇单独的消融都更可信。
- 可迁移的判断：**在时空解码里，query 之间的互看是冗余的**，时空推理由「query→图像 token 的交叉注意力 + 时间嵌入」两件事就能完全承担。要在这类架构上省算力，query 间自注意力是第一个该砍的地方。
- 反过来说，**交叉注意力是不可动的**（−41.6%）。两篇的证据合起来把「哪部分是承重墙」定位得很清楚。

**可比性说明**：

- **OmniX 与 D4RT 之间没有任何直接数字对照**（互不为 baseline，评测集与协议均不同），上表所有数字取自各自论文主表，不构成排名。
- **OmniX 自己的可比性是全文最大软肋**：Table 1/2 表注承认各模型训练数据源完全不同（TraceAnything 自建引擎数据、VDPM 4 个数据集含**未公开的** Kubric-G、SpatialTrackerV2 17 个、St4RTrack 3 个、本篇 9 个含 77K 场景自建 UE 数据集）；而 Table 8 的 data scaling 显示 2.8K→13.9K 场景就让 APD3D 从 0.182 涨到 0.243（+34%）。**数据本身就是一条陡峭增益曲线，论文没做任何隔离实验**，所以「架构贡献多少 vs 数据贡献多少」在本篇无解。
- **「高效」必须分维度读**：参数量最小、稀疏设计确实有效，但 FLOPs 与 runtime 双输 TraceAnything、显存全表最高。论文把显存归因于「原生一次前馈不取巧」，这个解释诚实，但落地时显存是硬墙。
- **32 帧以上的泛化是无数据支撑的声明**：论文称能泛化到 32 帧，但既无精度数字也无显存/时延数字；按 $T^2$ 推算 32 帧显存约为 16 帧的 4 倍，而 16 帧时已 21999 MB（推断，论文未给）。
- OmniX 未公开的关键超参里最要命的一条是**初始化用了 DA3 的哪个尺寸/checkpoint、是否冻结 DA3 主干**——它直接决定 568.7M 参数量对应哪个配置。

### 3.8.2 「不训练」分支：把冻结基础模型当零件用（VidMap / VIDAR）

前面所有条目都在改网络、加模块或换监督目标，至少要训练。[VidMap](../../papers/3d-reconstruction/2026-vidmap.md) 与 [VIDAR](../../papers/3d-reconstruction/2026-vidar.md) 是同一年出现的两篇**完全不训练**的工作——它们把本表的模型（DA3、RoMa v2）当冻结黑盒零件，贡献全在「怎么组织这些零件」。这条分支在本表里是新的轴，值得单列，因为它回答的是一个本表其他条目都回答不了的问题：**现成的几何基础模型，缺的到底是能力还是结构？**

| 维度 | VidMap | VIDAR |
|---|---|---|
| 消费本表哪些模型 | RoMa v2（稠密匹配）+ Depth Anything 3（度量单目深度）+ MegaLoc / GeoCalib / RePoseD / GLOMAP | Depth Anything 3（稠密几何）+ SVO+IMU（VIO） |
| 可学习参数 | **零**（正文 2.4 明确「这篇论文没有训练」） | **零**（未训练任何网络、未提新损失、未改 DA3 结构） |
| 它认为基础模型缺什么 | 缺的不是几何质量，而是**对应关系的信任结构**——顺序边与回环边被 GLOMAP 的传递性合并抹平，一个坏回环能焊死两条好链 | 缺的不是局部结构，而是**度量尺度**——DA3 的原生尺度误差均值 0.458（约 58% 偏差）、标准差 0.561，极不稳定 |
| 补法 | 只用顺序边建轨迹，回环作带标签 $l\_{ik}=\mathrm{lc}$ 的独立观测；旋转平均与全局定位给两类边**不同鲁棒核**（顺序 Huber、回环 Cauchy）；再把度量单目深度作**可优化逐图尺度** $s\_i$ 的软先验注入全局定位 | 让 DA3 在自己原生坐标系里自由重建，事后只用一个 Umeyama 相似变换搬进 VIO 的度量坐标系（decoupled hybrid） |
| 最硬的一条证据 | 从全局定位里拿掉深度先验，LaMAR 100m 窗口 AUC 从 **89.3 崩到 13.6** | 尺度误差 $\lvert \ln s \rvert$ 从 0.458（σ 0.561）压到 **0.009（σ 0.012）**，跨序列一致无争议 |
| 反直觉发现 | 稠密匹配器要能给**逐像素定位协方差**（RoMa v2 能给），稠密 warp 才接得进 BA——「新前端能力解锁了旧后端的新用法」 | **不要硬替换位姿**：把 VIO 外参硬注入 DA3 推理反而不如事后相似变换。论文原话 "not hard pose replacement, but DA3 geometry with VIO scale and frame" |
| 开源 | `cvg/vidmap` 271 blob、Apache-2.0；`training_open_source: n/a`（**不适用而非缺失**——无可学习参数，无 train.py 是正确状态） | **零开源**：arXiv abs 页（2607.17171）无任何 code 或项目页链接 |

**这条分支给本表带回三条判断**：

- **「不训练」是一种正当的贡献形式，但要用对的问法评价它**。这两篇都不该问「模型强不强」，只能问「范式对不对」。VIDAR 论文自己写得很清楚："The objective is not to claim that either module dominates universally, but to establish the complementary roles required by VIDAR"。用「新方法 SOTA」的期待读它们一定会失望。
- **两篇指向同一个结论的两半**：本表的前馈几何模型在**局部结构质量**已经够用，短板在**全局组织**——VidMap 说短板是对应关系的信任结构，VIDAR 说短板是度量尺度。两者都不需要更强的网络就能补上，这对「下一步该训更大模型还是该做更好的后端」是一个直接的方向信号。这与 §3.10 的结论同向（粗一致性在表示层便宜、细一致性要优化层），三篇合起来构成本表最一致的一条线索。
- **资源账支持「轻重分离」的架构**。VIDAR 实测 SVO 峰值 < 1 GB GPU 内存，DA3 平均 9560 MB / 峰值 11125 MB，差一个数量级——支撑「轻量 VIO 常开管尺度与坐标系，只在需要稠密图时才付 GPU 预算」。这个模式对本表任何重型前馈模型的部署都适用。

**可比性说明与两篇各自的软肋**：

- **VidMap 的 Table 1 跨列不可比**：两个区块不是所有方法都能评——LoGeR / VGGT-SLAM2 / Lingbot-Map / DA3-Long 标注 "cannot use calibration"，DPV-SLAM / DROID-W / MP-SfM 标注 "requires calibration"。**它报告的 LaMAR W-AUC 88.5 vs 次优 ViPE 76.6，只在同一区块内成立**。
- **VidMap 官方 README 自承复现数值与论文不一致**："Results differ from the paper due to a newer COLMAP revision, higher loop-closure loss weights"。这是本表所有条目里最硬的一条复现警告——**代码开源且许可宽松，但跑出来对不上论文**，两件事同时为真。
- **VIDAR 的 F-score 结论几乎完全由单条序列驱动**：Table II 逐序列看，VIO 只在 `V1_02` 上压倒性胜出（0.528 vs 无位姿 0.025，后者近乎崩掉），其余 4 条可比序列 VIO 全部**不如**无位姿基线（`V2_03` 是 0.291 vs 0.476）。加上表注明写「`V2_02` VIO is excluded from the VIO mean」——VIO 均值只在 5 条序列上算、另两列在 6 条上算，**三列均值严格不可比**。它的尺度结论可信，F-score 结论不可信。
- **VIDAR 的 headline 数字 0.676 在任何表格里都找不到**：摘要、IV-D、结论三处提到，全是散文，Table II/III 均无对应行；且它与 Table III 无位姿基线「F@0.10 free = 0.661」几乎重合。推断 decoupled hybrid 数值上等价于「让无位姿 DA3 自由借尺度」，真正贡献是**用 VIO 替代真值来供给那个尺度**，而非提升几何质量本身。
- VidMap 未复现（本记录只转述论文与 README）；VIDAR 无代码无权重，全部数字为论文转述。

## 3.9 位姿参数化分支：R³

§3.8 的 D4RT 改的是「解码什么」，R³ 改的是**「位姿以什么形式输出」**——这是又一个与规模化正交的轴。上表主体（VGGT/DA3/MapAnything/VGGT-Ω）都输出**每视图一个绝对位姿**，π³ 已用全对相对损失松开参考帧假设但**输出仍是绝对位姿**；R³ 把输出也换成成对相对边 + 逐边置信度，绝对轨迹降级为推理时的加权装配步骤。

| 维度 | R³ | 绝对位姿派（VGGT / DA3 / MapAnything / VGGT-Ω） | π³ |
|---|---|---|---|
| 位姿输出形式 | 成对相对边 $(\hat{\mathbf{q}}\_{i\to j},\hat{\mathbf{t}}\_{i\to j})$ + 旋转/平移**双置信度** | 每视图一个绝对位姿 | 每视图一个绝对位姿 |
| 世界帧从哪来 | **不存在**；推理时装配（帧 1 定原点，可换策略） | VGGT 首帧硬锚定；DA3/MapAnything 序列级世界帧 | 模型自选 canonical 帧 |
| 「相对性」落在哪 | **预测本身** | 不体现 | **仅损失**（全对相对损失、等权） |
| 监督密度 | $O(N^2)$ 条有向边，共享一个轻量 MLP | VGGT 仅 anchor→其余的 $N$ 条 | $O(N^2)$ 但每对等权 |
| 回归目标随序列变长 | 尺度只取决于两帧基线，**不随轨迹总长增长** | 平移幅度无界增长，越跑越 out-of-distribution | 同绝对派（输出仍是绝对） |
| 长上下文机制 | 显式 keyframe bank（token 新颖度准入 + 效用 $u=d\,c$ 淘汰）+ KV cache | 无（离线；VGGT 约 150 视角 OOM） | 无（离线全上下文） |
| 置信度的角色 | **一信号四用**：损失权重 / 聚合 softmax 权重 / bank 效用 / 离群帧门控 | 多为损失加权副产物 | 同 |
| 可训练规模 | 372M 中约 110M（backbone 冻结）；6×48GB | VGGT 1.26B；VGGT-Ω 走到 10B / 128 H100 | — |
| 训练数据 | 15 个**全公开**学术数据集，无内部数据 | VGGT-Ω 含未公开 internal data | 含 internal dataset |
| 开源 | 代码 Apache-2.0、**训练码已发布**、HF 权重非 gated；**评测码未发布** | DA3 训练未开源；VGGT-Ω 仅推理 + gated | 含 training branch |

**可比性说明**：

- **论文内直接可比**：R³ 与 VGGT / DA3-Large / π³ 在 Sintel / TUM-dynamics / ScanNet / 7-Scenes 上同表对照（同协议同帧数同 48 GiB 预算），是论文级直接证据，不是跨论文三角推断。
- **但离线 vs 流式不可互换引用**：VGGT / DA3-Large / π³ 是离线全上下文（能看全片段），R³-Stream 是因果的，**输入信息量本身不同**；`R³-Full` 与 `R³-Stream` 的数字也不可混用。另外 `r3`（4–32 视角）与 `r3_long`（32–100 视角）是两个 checkpoint，混用会得到不可复现的数字。
- **短片段不要读成「超越」**：50–90 帧档 R³ 与 VGGT/DA3-Large 互有胜负（ScanNet ATE 0.037 vs VGGT 0.035，RPE-R 反而更差；Sintel ATE 0.130 优于 VGGT 0.172）。backbone 是冻结的 DA3，短片段本是其舒适区——**正确解读是「相对参数化不牺牲短程精度」**。
- **最关键的一条消融**：同 backbone 同数据只换回归目标（相对 vs π³ 式绝对），全上下文 Sintel ATE 0.1370 vs 0.1583、流式 ScanNet 0.052 vs 0.063。这把增益归因到**参数化本身**而非 DA3 backbone 或数据，也顺带回答了「π³ 的相对损失够不够」——不够，输出形式也得改。
- **未与 VGGT-Ω / D4RT 直接对照**，三者优化的是不同轴（VGGT-Ω 规模化、D4RT 解码接口、R³ 位姿输出形式），强弱无论文级证据。
- **R³ 自承与 LingBot-Map 不可公平对比**（对方上百 GPU + 内部数据），故「流式 SOTA」的有效口径是**可比算力下**。
- 三项消融的具体数值（置信度加权 vs 等权、bank vs 滑窗、位姿图精化增益）与 FPS/显存逐方法对照**本记录未核到**（附录 B/E，HTML 抓取截断），且评测代码未发布使其暂不可独立复核。

详见分析：[R³](../../papers/3d-reconstruction/2026-r3.md)

## 3.10 混合后端分支：一致性在哪一层保证（AMB3R vs Glob3R）

§3.9 之前的所有条目都在改**网络本身**。AMB3R 与 Glob3R 是同一年出现的两篇「给前馈模型加后端」的工作，摘要读起来几乎是同一件事，但**加的位置完全不同**——这个分歧是本批分析里最有价值的一条结论，也直接决定选型。

| 维度 | AMB3R | Glob3R |
|---|---|---|
| 后端加在哪一层 | **表示层**：稀疏体素离散化 + 同体素特征强制平均 | **优化层**：前馈稠密匹配 → 经典 Bundle Adjustment |
| 一致性以什么形式存在 | **硬约束**（空间紧致性）——同一体素的像素在表示上就是同一个点，不一致无处安放 | **优化目标**——重投影残差被显式最小化到亚像素 |
| 是否可微 / 是否端到端 | 是，Zero Conv 注入回冻结 decoder，整体仍是一次前馈 | 否，BA 是独立的经典求解步骤 |
| 精度地板由什么决定 | **体素边长**——比体素更细的误差看不见 | 求解器收敛精度，可到亚像素 |
| ETH3D RTA@1 | 35.55 | **73.27**（2× 以上） |
| TUM ATE | 3.2 cm | 3.2 cm（**完全相同**） |
| 开源现状 | 训练码齐全可跑（但 LICENSE 缺失） | **空壳仓库**，连训练码都不在承诺范围内 |

**「一致性是分尺度的」——把两组数字放在一起读才成立**：

- ETH3D RTA@1 差 2× 以上，说明**细尺度**（亚度级旋转精度）上体素聚合完全追不上 BA。原因是机制性的：体素聚合把同体素像素特征求平均，能抹掉「同一个点被两帧放到差半米远」这类粗不一致，但**半个体素以内的误差它根本不表达**，精度地板就是体素边长。
- 而 TUM ATE 两者 3.2 cm 完全相同，说明**粗尺度**（米级/厘米级轨迹一致性）上两条路等效——这一档的误差来源是粗糙的多视图矛盾，表示层的硬约束足以消掉，而且代价小得多（一次前馈，无迭代）。
- 因此结论不是「谁更强」，而是：**粗尺度一致性在表示层最便宜，细尺度一致性目前只有优化层给得出**。选型按需要的精度档位决定，不按论文摘要的措辞。

**由此指出的公开空白（无人做过）**：把两者**级联**——用体素约束提供粗一致的初值，再上一层轻量 BA 精化。表示层负责快速消掉粗矛盾（避免 BA 从坏初值出发陷局部极小），优化层只需在小残差区间收敛，理论上能同时拿到 AMB3R 的成本与 Glob3R 的精度。两篇论文互不引用，也都没有做这个实验。

**可比性说明**：

- ETH3D RTA@1 与 TUM ATE 两组数字是从两篇论文各自主表转录的，**不是同一次实验**；两篇未互为 baseline，评测协议（帧数、分辨率、对齐方式）是否一致**未核实**。上面的「分尺度」解读是基于机制的推断，不是论文级对照证据——若要作为决策依据，需在同一协议下重跑。
- Glob3R 的所有数字都**无法独立核**（仓库空壳）。
- **本仓 GLOMAP 条目缺失**，导致 §6 讨论「经典全局 SfM 后端到底能给到什么」时无处可指——已列入补齐清单。

详见分析：[AMB3R](../../papers/3d-reconstruction/2025-amb3r.md) · [Glob3R](../../papers/3d-reconstruction/2026-glob3r.md)

## 3.11 三个正交增量：内在一致性 / 分辨率 / 不确定性

这三篇各自动的是与「规模化」「后端」都不重叠的轴，放在一起看能看清各自的边界。

| 维度 | Dens3R（内在一致性） | HD-VGGT（分辨率） | Trust3R（不确定性） |
|---|---|---|---|
| 改的是什么 | 多个几何输出量之间的**互相自洽** | 输入/输出的**空间分辨率** | 输出附带的**可信度分布** |
| 关键机制 | 法向 = 点图偏导归一化叉积，约束一阶微分结构；深度直接取点图 z 通道（无独立深度头） | 高分支处理高分辨率局部、全局推理仍在 518；Feature Modulation | 冻结 backbone + NIW 证据头 → 闭式多元 Student-t |
| 是否需要重训 backbone | 是（两阶段） | 是 | **否**，只训两个轻头 ≈10.5 GPU·h |
| 收益落在哪 | 法向/匹配与点图不再各说各话；「尺度不变」升级为「内在不变」 | **薄结构完整性是质变**（NRGBD Comp. −61%）；边界锐度量变 | 下游可做加权融合、失败检测、主动重建 |
| 收益**没有**落在哪 | 无量化消融证明 RoPE 位置插值的贡献（只有 Fig. 8(a)/22 定性） | **位姿增益≈0**（RRA@30 99.97→99.99 已饱和；π³ 不提分辨率也到 AUC@30 85.90） | 不提升几何精度本身（MAE 0.2164→0.1959 是副产物，非主张） |
| 复现现状 | 推理可跑但**权重分叉**（`normal.pth` 才对应论文法向指标）；训练不可复现 | **完全不可复现**（零开源） | 代码开源但**无官方权重**，须自行重训两个头 |

三条可迁移的判断：

- **「一致性」这个词要拆开看**。Dens3R 声称的内在一致性拆成四条通路后，只有**深度—点图是硬约束**（结构上没有独立深度头，`pre_depth = points_3d[..., -1]`）；法向—点图靠一个权重仅 0.1 的损失项、法向头—点图靠特征拼接、点图—匹配靠联合训练——三条都是软耦合。声称硬度与实现硬度的差距，是读这类论文时该默认检查的地方。
- **分辨率的边际收益按输量的「局部性」分层**。局部量（薄结构、边界）吃分辨率，全局量（位姿）不吃——因为全局推理仍跑在低分辨率，且位姿榜已饱和。推论：分辨率投入应用**几何完整性指标**衡量，拿位姿榜看不出来。另一条佐证：ScanNet 只涨 13% 而 NYUv2 涨 44%，说明**GT 质量本身就是可测增益的上界**。
- **不确定性可以是近零成本的后加模块**。Trust3R 冻结 backbone 只训两个轻头，就把 AURC 降 25%、AUSE 降 41%，代价约 +30 ms/pair（对比 MC dropout 1225.77 ms）。这意味着「要不确定性就得付采样成本」不成立——但它只在 MASt3R 上验证过，迁到 VGGT/DA3 是本仓可自己做的低成本实验。

详见分析：[Dens3R](../../papers/3d-reconstruction/2025-dens3r.md) · [HD-VGGT](../../papers/3d-reconstruction/2026-hd-vggt.md) · [Trust3R](../../papers/3d-reconstruction/2026-trust3r.md)

## 3.12 评测口径警告：本表数字的来源必须分开记

E3D-Bench（[分析](../../papers/3d-reconstruction/2025-e3d-bench.md)）在统一协议下重跑了本表多个方法，其结论对本表有直接影响：**统一 benchmark 的数字与各方法自报数字不可混用**。

硬证据来自该 benchmark 仓库的 issue #2——由 Video Depth Anything 的作者本人提出，指出 benchmark 中 VDA 的数字与原论文不符并主动提供官方评测脚本，**至今无人回复**；同时 VDA 的 TUM-Dyn 行 AbsRel 1.101 却 δ<1.25 = 89.0，这两个数在数学上很难共存。

三条使用规则：

1. 本表引用的每个数字都必须标明来源是**论文自报**还是**统一 benchmark**，两者不能同表并列。
2. E3D-Bench 三种对齐约定（详见其 §2.4）会显著改变绝对值，跨表引用前先核对对齐方式。
3. 该 benchmark 仓库是**确认的空壳**（`git/trees/main?recursive=1` 返回 `truncated: false`，**仅 1 条 `README.md`**，1354 B；论文两次承诺 "All code, evaluation scripts, and processed data will be publicly released"），所以它的口径**无法被独立复核**——这使规则 1、2 更重要，不是更不重要。

**待办**：本仓已有的 VGGT / CUT3R / Fast3R 分析里的数字需回查来源出处（论文自报 vs 引自 benchmark），确认无混用。

## 3.13 本表的边界：VGGT-World 为什么不并入

[VGGT-World](../../papers/3d-reconstruction/2026-vggt-world.md) 用的是 VGGT backbone，却**不属于本表**——本表所有方法都在**消费观测**（把已有图像变成几何），VGGT-World 在**生成观测**（预测还没拍到的帧的几何）。两者指标不同、失效模式不同，同表并列会误导，故在此声明为边界而非硬塞进总表。

三条值得从它带回本表的判断：

- **它没有改 VGGT 的双向注意力**——因果性被外置到一个 flow transformer 里。这与 StreamVGGT / STream3R **重写 backbone** 的做法正好相反，而这恰是「预测反哺当下」能成立的原因（Table 4 CD 0.9705 < 1.0416）：双向注意力保留了完整的互看能力，预测出的未来帧可以像真观测一样参与全局推理。想给现成模型加能力而不想动 backbone 时，这是一个可复用的架构范式。
- **在几何空间预测，误差会直接暴露在几何指标上**——Cosmos-12B 输给 Copy-Last 是「像素目标与几何目标不对齐」的实测证据。代价是**完全没有动作维度**：有前瞻，无可控性。
- **误差累积形态不同**：不是逐渐模糊，而是隐状态漂离流形却**没有视觉预警**，约 7 帧后退化。这提醒本表方法在做长序列外推类扩展时，「看起来还正常」不能当作没漂。

**同一条边界上的第二篇，而且解释了第一篇为什么不稳**：[LRFM（Latent Riemannian Flow Matching）](../../papers/3d-reconstruction/2026-latent-riemannian-fm.md) 也是「把 VGGT 从确定性重建器改成生成器」，做法是在**冻结 VGGT encoder 的原始 latent 上**直接跑流匹配（不压缩、不转 Gaussian/mesh/video-VAE latent），可训练部分只有约 **50M 参数**的速度场，几何解码头全部冻结复用。

它最漂亮的一步是把「数据在低维流形上」从**假设**变成**已知**：latent 定义为最后 DPT 头的输入，而每一路特征进头前都过一个 LayerNorm，LayerNorm = 减均值（投影到零均值超平面）+ 缩放到固定范数（投影到球面），于是 latent 精确落在 $\mathcal{S}^{C-2}$ 上；四路特征拼接 ⇒ 四个超球面的**乘积流形**。因此在 $\mathbb{R}^{4C}$ 上做欧氏流匹配会强迫概率路径穿过这些球的**低密度内部**，导致 mode collapse 与解码歧义。

**这直接解释了 VGGT-World 的现象**：VGGT-World 独立发现速度预测式流匹配在该空间不稳定，但没给机制；LRFM 给出了机制，并用消融坐实——换回欧氏流匹配后 Table 5 每一个指标都退化，其中外观受损最重（LPIPS 约 +44%、RGB FID 约 +29%），深度退化更温和但一致（约 11–18%）。**两篇互不引用却构成完整的一条「现象 + 机制」证据链**，这是本表少见的情况。

由此得到的可迁移判断，适用面远大于这两篇：**预训练编码器的 latent 常有球面结构，直接当欧氏空间做生成会掉性能**——LRFM 引用的并行工作发现 DINOv2 embedding 同样在超球面上、需要黎曼流匹配才不 mode collapse。凡是要在本表任何冻结 backbone 的 latent 上做生成，都该先检查归一化层把 latent 约束到了什么流形上。

LRFM 的几何证据也值得记，因为**它是在用更少相机信息的前提下拿到的**：本方法接受任意数量、无位姿、任意顺序的 context，只要目标视角相对位姿；Gen3R 需要带位姿 context **加上中间所有帧的相机矩阵**，DepthSplat 需要**至少 2 个带位姿** context。在这个不对称下，ScanNet++ 深度上本方法 **low overlap 的表现好于两个 baseline 在 high overlap 的表现**；high→low 的 δ 相对退化最坏只掉 7.3%，DepthSplat 掉 14.9%、Gen3R 掉 18.1%；OOD 的 ETH3D（物理尺度约 ScanNet++ 的 7×）Gen3R 几乎崩掉（Chamfer 177.7 cm）而本方法 46.37 cm。

**但 RGB 侧要诚实**：RE10K two-sided N=2 时 DepthSplat 24.61 dB / LPIPS 0.092 vs 本方法 17.53 / 0.290，Gen3R 也领先。论文自承 RGB 指标是 "reported for completeness"、几何才是主目标，VGGT token 是为几何推理优化的、RGB 解码器只是 "repurpose" 这些特征。**推断：RE10K 是前向为主、运动平滑、overlap 极高（95%/88%）的 regime，正是几何先验帮不上忙而外观细节主导的场景。**

**LRFM 开源现状（2026-08-03 复核）**：项目页 <https://lisaweijler.github.io/geometry-grounded-rfm/> 的 code 入口标 **coming soon**，未找到对应 GitHub 仓库，`open_source: false`。训练成本 **16× H100 / 320k steps**（主模型）**外加 20 GPU / 163k steps**（RGB 头）——无代码无权重的情况下基本不可复现。

**VGGT-World 开源现状（与骨架初判相反）**：论文正文/脚注/摘要页均无代码链接，但 GitHub 搜索定位到官方仓库 `SimonSun0810/VGGT-World`（创建于论文提交同日，README 作者与 BibTeX 吻合），含完整两阶段 `training_fm/`、4 个 yaml、`eval/` 4 个脚本、`demo/`、核心 `vggt/models/fm.py` 与 OneDrive 权重。但**两处硬缺口**：yaml 引用的 `data` 包（`data.datasets.kitti`、`data.dynamic_dataloader`）在仓库中不存在（已 404 核实，上游 vggt 也没有 KITTI/Cityscapes loader）→ **训练开箱不可跑**；TartanAir 实验无 eval 脚本。许可证是 Meta 的 VGGT License（非 OSI，"Research Materials" + Acceptable Use Policy）。另：论文 Eq. 9 与 Eq. 12 关于损失是否带 $1/(1-\tau)$ 加权**自相矛盾**（仓库实现偏向 Eq. 9），Table 3 的 1-view 与 2-views 数字完全相同的原因未核到。

## 3.14 Pi4 vs Pi3 / Pi3X：作者同协议比较（2026-12-08）

以下数值全部来自 [Pi4 原文 v1 Table 2](https://arxiv.org/html/2611.23144v1#S5.T2)，是 **Pi4 作者报告**，未由本仓复跑；保留上面的历史表，不与其它论文自报值拼接。分析与固定源码定位见 [Pi4 正文](../../papers/3d-reconstruction/2026-pi4.md) 和 [来源核查及独立复核](../../reports/2026-12-08-pi4-source-check.md)。

| 指标／口径 | Pi3 | Pi3X | Pi4 |
|---|---:|---:|---:|
| 几何评测 loaded params | 959M | 992M | 343M |
| 单目组平均名次 ↓ | 2.96 | 2.57 | 3.50 |
| 综合平均名次 ↓ | 3.85 | 3.10 | 3.00 |
| Sintel 视频 AbsRel ↓ | 0.211 | 0.189 | 0.160 |
| KITTI 视频 AbsRel ↓ | 0.037 | 0.034 | 0.036 |
| 独立度量尺度误差均值 ↓ | 未列 | **16.92%** | 20.11% |

**读表协议**：几何覆盖四组、16 个任务／数据集设置；先在各组内平均指标名次，再将四组等权平均，综合值是名次。单目深度逐帧 median-scale 对齐，视频深度整序列 scale-and-shift 对齐；两者均不能证明原生米制尺度准确。独立尺度表用无尺度拟合、无 ICP 的点云半径相对误差，7-Scenes／ETH3D／NRGBD 等权，且不计入综合名次。**Pi3X 在该独立尺度均值上更好**；Pi4 的综合名次与 Sintel 优势不代表各任务全面胜出，也未给方差或显著性。343M 仅为几何评测口径，完整几何＋运动模型约 0.5B。

**方法与使用边界**：Pi4 将参考无关几何扩展到几何条件化二维对应、三维轨迹和移动物体 mask，适合离线联合几何／运动分析。它对全组输入做 joint attention，**不是 causal streaming**；CPU staging 不提供持续在线状态、回环或有界时序记忆保证。固定源码 `b9f771f02c5d643523773a95c733e7ea2ba6c171` 公开模型与推理，未见完整训练 loop／loss、recipe 和 Tables 2–5 重跑链路；权重实际加载、完整 scorer／split、训练数据许可与本地速度显存均未验证。Pi3／Pi3X 的历史分支与许可本次没有重新审计。

**许可**：Pi4 原始代码与权重分别由 [LICENSE](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/LICENSE) 和 [LICENSE_MODEL](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/LICENSE_MODEL) 规定为 CC BY-NC 4.0；[NOTICE](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/NOTICE) 保留第三方上游限制，含 CoWTracker 的 FAIR Noncommercial Research License。源码公开不等于允许商用。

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
12. **接一个经典全局 SfM 后端到现成前馈模型上**（本批优先级最高的自建实验）：给 VGGT / DA3 之类现成模型接 GLOMAP 或 Instant-SfM，测位姿精度提升多少、代价多少。**无需训练**，且结论跨论文通用——同时填上 Glob3R 空壳仓库留下的空白，以及 §3.10 提出的「体素初值 + 轻量 BA 精化」级联假设的前半段。
13. **FM 模块单插开源 VGGT**（HD-VGGT 留下的缺失实验）：论文声明的 w/o-FM 消融在五张表中都不存在，而 Feature Modulation 是 training-free、近零成本的；直接插到开源 VGGT 上测「平面更平」是否真来自 FM 而非分辨率。
14. **Trust3R 证据头迁移到 VGGT/DA3**：只训两个轻头（约 10.5 GPU·h），验证闭式不确定性是否与 backbone 无关。若成立，本仓所有前馈模型都能低成本获得可信度输出。
15. **Dens3R 一致性自测**（这篇讲一致性却没报一致性指标）：拉 `normal.pth`（**不是** `unify.pth`）跑 NYUv2 法向表，并测「法向头输出」与「点图微分法向」之间的角度差——直接量化它声称的内在一致性到底有多硬。
16. **VidMap 复现差异定位**（本批最有价值的一条，因为它是唯一「代码可跑但官方自承对不上」的条目）：拉 `cvg/vidmap`（Apache-2.0，无需训练）跑 LaMAR 子集，然后**分别固定 COLMAP revision 与回环损失权重两个变量**，定位 README 所说差异各占多少。这条实验成本极低（无训练、许可宽松）且结论对本表所有引用 VidMap 数字的地方都有效。
17. **OmniX 显存曲线补测**（论文缺失的实验）：论文声称能泛化到 32 帧以上却没给显存/时延/精度数字。训练码齐全，直接跑 8/16/24/32 帧的推理，测显存是否按 $T^2$ 增长——这决定它在真实序列长度上到底能不能用。**先确认 LICENSE 状态再投入**（当前无 LICENSE，成果不可再分发）。
18. **query 间自注意力消融的第三次独立验证**：OmniX 与 D4RT 已独立给出同向结论（见 §3.8.1）。在本仓任意一个自己能训的时空解码架构上再验一次——若三方一致，「query 间自注意力冗余」就可以当作设计缺省而不再需要每篇重测。
19. **把 VIDAR 的尺度注入策略接到本表其他模型上**：VIDAR 只在 DA3 上验证过「事后相似变换优于硬注入位姿」。该结论若与 backbone 无关，本表所有无位姿前馈模型都能低成本获得度量尺度。无代码，需自己实现，但闭式 Umeyama + 那组鲁棒守卫（尺度夹在 $[0.85, 1.20]$、秩亏退成恒等）实现量很小。
20. **AMB3R 一权重三任务 sanity check**：拉 Google Drive 主权重 + `checkpoints/VGGT.pt`，同一权重分别跑 metric 重建 / 在线 VO / 大规模 SfM，确认零微调切换成立。**注意加 `--interp_v2`**（已发布权重的 KNN 插值有体素/点坐标系错位，两种实现不可混用）。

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
- **§3.10 的分尺度结论是机制推断，非论文级对照**：AMB3R 与 Glob3R 互不为 baseline，ETH3D RTA@1（35.55 vs 73.27）与 TUM ATE（3.2 vs 3.2 cm）取自各自主表，帧数/分辨率/对齐方式是否一致未核实。要作为决策依据需同协议重跑。
- **AMB3R 许可证是缺失而非宽松**：`LICENSE`/`LICENSE.md`/`LICENSE.txt`/`NOTICE` 全部 404，按默认版权规则作者保留全部权利，且 `thirdparty/` 继承 dust3r/croco 多为 CC BY-NC——商用无授权依据。后端参数量、论文「12 数据集」与仓库 11 个的口径差、「训练成本低一个数量级」的换算依据均未核到。
- **Glob3R 全部数值不可独立核**：仓库仅一个 2399 B README，训练数据/GPU-hours/阈值（ $\tau\_c$、 $\tau\_{proj}$、 $K$、 $\lambda\_{1,2,3}$ ）/鲁棒核形式/BA 求解器库/匹配头参数量/大窗口（ $N$=120/200）显存与耗时全部未核到；Pi3X 与 π³ 的确切关系及其权重发布状态亦未核到。
- **Dens3R 有两处影响复现的冲突**：(a) 许可证冲突（仓库 LICENSE 正文 CC BY-NC-SA 4.0 vs ModelScope 页标 Apache-2.0），本表按更严一侧处理；(b) 权重分叉论文未提，`unify.pth` 是无内部数据版、`normal.pth` 才对应论文法向指标。另：arXiv 官方 HTML 全版本 404（用 ar5iv）；RoPE 位置插值无量化消融；无 FPS/吞吐/高分辨率显存曲线；venue 三方冲突未定。
- **HD-VGGT 零开源已四路核实**（arXiv v1/v2 Comments 空；HTML 全文含脚注致谢结论无 GitHub/项目页/release 承诺；GitHub 搜索 `HD-VGGT` total_count 0；5 个猜测仓库 raw README 全 404）。高分支实际分辨率论文从未给出，全文无 FLOPs/显存/延迟/参数量，两处内部不一致（w/o-FM 消融声明了但五表皆无；ETH3D-HR 声明了但无结果）。
- **Trust3R 无官方权重**（README 明说 checkpoints 不入 git），其不确定性质量仅在 MASt3R 这一 backbone 上验证，跨 backbone 迁移性无证据。
- **OmniX 的架构贡献与数据贡献无法分离**：Table 1/2 表注承认各方法训练数据源完全不同（含 VDPM 的未公开 Kubric-G），而 Table 8 的 data scaling 显示 2.8K→13.9K 场景就带来 APD3D +34%，论文未做任何隔离实验。另：32 帧以上泛化只有声明无数据；未公开 GPU 型号、 $\alpha/\beta/\lambda\_1/\lambda\_2$ 取值、学习率调度、采样比例、**是否冻结 DA3 主干、初始化用了 DA3 哪个尺寸的 checkpoint**（最后一条直接决定 568.7M 参数量对应哪个配置）。**主仓库无 LICENSE 是实质障碍**，不是形式瑕疵。
- **OmniX 与 D4RT 的 §3.8.1 对照不是排名**：两篇互不引用、互不为 baseline、评测集与协议均不同，表内数字取自各自主表。唯一构成互证的是「query 间自注意力可删」这一条设计结论（同向、机制一致），不是任何指标上的强弱。
- **VidMap 有一条本表最强的复现警告**：官方 README 自承 "Results differ from the paper due to a newer COLMAP revision, higher loop-closure loss weights"——**代码开源、许可宽松（Apache-2.0）、无需训练，但跑出来对不上论文**。引用其 LaMAR 88.5 / CroCoDL 80.3 / ETH3D-SLAM 51.4 时必须标注为论文自报值。另：Table 1 两区块因标定条件不同（"cannot use calibration" vs "requires calibration"）跨列不可比；venue 未确认（arXiv 2607.27194 摘要页 Comments 空、无 journal ref），本表按预印本处理。
- **VIDAR 的两类结论可信度差一个档次，不可混引**：尺度结论（ $\lvert \ln s \rvert$ 0.458→0.009）跨序列一致、无争议；**F-score 结论（0.405→0.463）统计基础很脆**——Table II 逐序列看 VIO 只在 `V1_02` 一条上压倒性胜出，其余 4 条可比序列全部不如无位姿基线，且表注明写 `V2_02` 被排除在 VIO 均值外，**三列均值严格不可比**。此外**摘要/正文/结论三处宣传的 0.676 在任何表格里都不存在**，与无位姿基线 0.661 几乎重合。VIDAR 零开源（arXiv abs 页无 code 与项目页链接），全部数字为论文转述。
- **LRFM 完全不可复现**：项目页 code 入口标 coming soon，无 GitHub 仓库（2026-08-03 复核），训练成本 16× H100 / 320k steps 外加 20 GPU / 163k steps。其与 VGGT-World 构成的「现象 + 机制」证据链是**两篇互不引用的独立工作**拼出来的，机制解释本身有 Table 5 消融支撑（欧氏流匹配全指标退化），但「LRFM 的机制就是 VGGT-World 不稳的原因」这一步是本记录的推断，非论文级论证。LRFM 的 RGB 指标在 RE10K 上明显落后（17.53 dB vs DepthSplat 24.61），论文自承 RGB 是 "reported for completeness"。
- **E3D-Bench 的统一口径无法被独立复核**（仓库确认为空壳，仅 1 条 README.md），且已有第三方（VDA 作者本人）在 issue #2 指出其数字与原论文不符且未获回复。本表引用的每个数字必须区分「论文自报」与「统一 benchmark」两种来源，不得同表并列。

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
- Pi4 analysis note: [2026-pi4](../../papers/3d-reconstruction/2026-pi4.md)；[来源核查与独立复核](../../reports/2026-12-08-pi4-source-check.md)；[原文 v1](https://arxiv.org/html/2611.23144v1)；[固定源码](https://github.com/yyfz/Pi4/tree/b9f771f02c5d643523773a95c733e7ea2ba6c171)。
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
- AMB3R analysis note: [`../../papers/3d-reconstruction/2025-amb3r.md`](../../papers/3d-reconstruction/2025-amb3r.md)；paper: <https://arxiv.org/abs/2511.20343>
- Glob3R analysis note: [`../../papers/3d-reconstruction/2026-glob3r.md`](../../papers/3d-reconstruction/2026-glob3r.md)；paper: <https://arxiv.org/abs/2607.09225>；GitHub（空壳，仅 README）: <https://github.com/aigc3d/Glob3R>
- Dens3R analysis note: [`../../papers/3d-reconstruction/2025-dens3r.md`](../../papers/3d-reconstruction/2025-dens3r.md)；paper: <https://arxiv.org/abs/2507.16290>
- HD-VGGT analysis note: [`../../papers/3d-reconstruction/2026-hd-vggt.md`](../../papers/3d-reconstruction/2026-hd-vggt.md)；paper（无代码/无项目页）: <https://arxiv.org/abs/2603.27222>
- Trust3R analysis note: [`../../papers/3d-reconstruction/2026-trust3r.md`](../../papers/3d-reconstruction/2026-trust3r.md)；paper: <https://arxiv.org/abs/2605.19539>
- E3D-Bench analysis note（评测口径警告来源）: [`../../papers/3d-reconstruction/2025-e3d-bench.md`](../../papers/3d-reconstruction/2025-e3d-bench.md)
- OmniX analysis note: [`../../papers/3d-reconstruction/2026-omnix.md`](../../papers/3d-reconstruction/2026-omnix.md)；paper: <https://arxiv.org/abs/2607.10840>；GitHub（训练码齐全但无 LICENSE）: <https://github.com/yanqinJiang/OmniX>
- VidMap analysis note: [`../../papers/3d-reconstruction/2026-vidmap.md`](../../papers/3d-reconstruction/2026-vidmap.md)；paper: <https://arxiv.org/abs/2607.27194>；GitHub（Apache-2.0，README 自承复现与论文不一致）: <https://github.com/cvg/vidmap>
- VIDAR analysis note: [`../../papers/3d-reconstruction/2026-vidar.md`](../../papers/3d-reconstruction/2026-vidar.md)；paper（无代码、无项目页）: <https://arxiv.org/abs/2607.17171>
- LRFM analysis note: [`../../papers/3d-reconstruction/2026-latent-riemannian-fm.md`](../../papers/3d-reconstruction/2026-latent-riemannian-fm.md)；paper: <https://arxiv.org/abs/2607.19120>；project page（code 标 coming soon）: <https://lisaweijler.github.io/geometry-grounded-rfm/>


## 2026-11-30 补充：MoGe-2 的度量尺度与标签精修

[MoGe-2](../../papers/3d-reconstruction/2025-moge2.md) 接在MoGe之后：单幅RGB先预测仿射不变局部点图，再由CLS分支给正的全局尺度；合成先验、局部过滤和对数泊松补全修复真实深度标签。输入仅单图，不能把它与多视图位姿/点图系统直接列成同任务优胜关系。

| 维度 | MoGe | MoGe-2 | MoGe-3 / FoundationGeo 的对照边界 |
|---|---|---|---|
| 输出与尺度 | 仿射不变几何主线 | 点图、深度、mask与内参；学习度量尺度 | 输出结构与标定表示不同，需按实际消费接口选择 |
| 新增监督 | 见前作分析 | 全局度量尺度与修复后的稠密几何 | 不能仅看模型代数假定所有能力单调改善 |
| 数据处理 | 前作配方 | 真实场景多样性+合成边界先验 | 标签质量与模型结构收益需拆开 |
| 代码/训练 | 官方MoGe仓库 | 推理、权重、训练入口存在；未定位完整标签精修管线，partial | 新版开源状态另查，不以主仓库总文件数代替 |

**原文同表证据**：[MoGe-2 v1](https://arxiv.org/html/2507.02546v1) Table 2七数据集平均度量点误差8.19%，UniDepth V2为10.1%；Table 3边界F1并非各集第一。尺度来自视觉统计先验，不能据此保证未知镜头/距离分布的无偏测量。优先在目标相机上测尺度、局部边界、空洞和异常距离，再决定用于建图约束。开源核实日期2026-11-30；未运行复现。
