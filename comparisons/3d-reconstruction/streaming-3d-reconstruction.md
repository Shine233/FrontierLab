---
type: method-comparison
title: "Streaming 3D Reconstruction Methods"
direction: [3d-reconstruction, robotics-autonomous-driving]
methods: [LingBot-Map, Stream3R, Wint3R, TTT3R, CUT3R, InfiniteVGGT, SLAM3R, Spann3R, StreamVGGT, MAGiSt3R, MUSt3R, MASt3R-SLAM, IGGT4D, R3, VidMap, Functional-SLAM, Anchor3R]
status: initial-completed
confidence: medium
updated: '2026-11-30'
---

# Streaming 3D Reconstruction 方法横向对比

> 证据范围：本对比主要基于 LingBot-Map 论文中的统一 benchmark 表与公开 GitHub 仓库状态；尚未独立复跑全部 baseline。结论适合作为 FrontierLab 的初始方向索引和复现优先级判断。

## 结论先行

| 推荐排序 | Method | 推荐场景 | 主要理由 | 主要风险 |
|---:|---|---|---|---|
| 1 | **LingBot-Map** | 长视频、机器人/自动驾驶在线视觉建图、实时或接近实时 streaming pose + depth | GCA 同时保留 anchor、local window、trajectory memory；Oxford Spires dense 3,840 帧 ATE 7.11、20.29 FPS；GitHub Apache-2.0 且有 demo/weights | 训练代码和 evaluation benchmark 尚未开源；没有显式 loop closure；未融合 LiDAR/IMU；超长 VO mode 有窗口对齐漂移 |
| 2 | **Stream3R / Stream3R-w** | streaming 3D reconstruction baseline，尤其是需要 causal transformer 对照 | 论文表中在 Tanks and Temples 上是最强 baseline 之一，且 7-Scenes ATE 接近 LingBot-Map | 长序列 Oxford Spires drift 大；F1/ATE 多数指标落后 |
| 3 | **Wint3R / TTT3R** | windowed streaming 或 test-time-training baseline | Wint3R 在 ETH3D reconstruction baseline 中较强；TTT3R 在若干短序列指标接近 | Wint3R 速度低于 LingBot-Map；TTT 类方法有额外 test-time overhead；长序列稳定性不足 |
| 4 | **CUT3R / InfiniteVGGT / SLAM3R / Spann3R** | 消融/历史 baseline | 覆盖 recurrent state、causal attention/cache、early streaming adaptations 等设计点 | Oxford Spires 和复杂长序列下显著漂移；部分方法显存/速度/状态遗忘问题明显 |
| 5 | **StreamVGGT** | 想把**已有双向 VGGT 直接改成因果流式**、且要完整可训练链路时的首选 | 路线是**双向教师蒸馏**而非改架构：用双向 VGGT 当教师，学生走因果 KV-cache，靠 `DistillLoss` 追回精度；训练侧最齐全的一档——`src/train.py` + `src/finetune.py` + 两份 config + 约 30 个预处理脚本 + **四套 eval suite**（monodepth/video_depth/mv_recon/pose_evaluation）全公开，权重 HF `lch01/StreamVGGT` 非 gated | 整链非商用（LICENSE.txt 正文 CC BY-NC-SA 4.0，HF 权重 `cc-by-nc-4.0`），代码侧带 ShareAlike 传染；**只支持单一 backbone**（绑定 VGGT，换 backbone 要重新蒸馏）；教师权重需另下 `facebook/VGGT-1B`，其许可证如何传导到蒸馏产物**未核**（直接影响整链可商用性）；ETH3D 上**学生 0.577 反超教师 0.686 是未能解释的异常**；论文正文 lr 1e-6 与 config 1e-5 相差 10× |
| 6 | **IGGT4D** | 需要流式几何**同时带实例分割**（开放词表物体级 4D）时的唯一原生候选 | geometry-aware attention 把深度+射线注入实例分支，消融验证有效（去掉后 match rate 0.3098→0.2970、mIoU 0.6271→0.6074）；聚类模块显存恒定 | **README-only 空壳**（LICENSE/requirements/setup/demo/inference/train/pyproject/.gitignore 全 404，项目页 Code/Checkpoint/Dataset 按钮无 URL），自建 InsScene4D-147K 亦未发布；「实例与几何协同」实为**几何单向支撑实例**——论文没有做去掉实例损失看几何的消融，且训练用 6 epoch 纯几何 → 9 epoch 联合、实例分支 lr 是几何的 20×，语义上在保护几何不被扰动；「显存恒定」只对聚类模块成立，backbone KV cache 不在此列；HiRoom 是否自建 benchmark 未核（直接影响 Avg AUC@3 0.4464 的可比性）；全文无 λ/δ/τ 数值、无端到端 FPS 与参数量 |
| 7 | **R³** | 上千帧长序列要位姿不漂移 + 显存有界，且算力预算有限 | 相对边参数化治漂移、显式 keyframe bank 治显存；6×48GB 可训练、数据全公开、backbone 冻结；详见 [VGFM 对比 §3.9](visual-geometry-foundation-models.md) | 短片段与 VGGT/DA3-Large 互有胜负；无回环、无 BA，附录 J 自承很长流仍需周期性 reset；评测码未发布 |
| 5 | **MAGiSt3R** | **多机器人/多设备协作建图**（多个智能体各自采集视频、需融合成一张全局一致图）；本表中唯一原生支持多智能体的方法 | 首个明确"多智能体协作"的前馈式分支：MAGMA 学习式合并 + 显式 SE(3) 位姿图优化(PGO) + 跨智能体回环检测；ReplicaMultiagent 上 Acc 5.37/Comp 3.36/ATE-RMSE 3.87，全面优于 RANSAC+ICP 拼接的多智能体基线 | 未开源（code coming soon）；数值来自论文自建的 ReplicaMultiagent/AriaMultiagent，评测协议与本表其余单智能体方法（Oxford Spires/ETH3D/7-Scenes/T&T）不同，**不可直接跨表比较绝对数值**；本表其余方法均为单智能体，若只需单机流式建图不需要它 |

## 1. 对比目标

Streaming 3D reconstruction 的核心目标是：在视频帧持续到达时，因果地估计 camera trajectory、depth / point cloud，并尽量保持长程一致性、低延迟和可控显存。

这与本仓库已有的前馈式三维重建报告互补：

- [`reports/feedforward_3d_reconstruction_compare.md`](../../reports/feedforward_3d_reconstruction_compare.md) 更关注 **多视图 / 多先验 / metric 3D reconstruction**，候选包括 MapAnything、Pi3/Pi3X、HunyuanWorld-Mirror、OmniVGGT。
- 本报告关注 **online streaming visual mapping**，候选包括 LingBot-Map、Stream3R、Wint3R、TTT3R、CUT3R 等。

## 2. 一页总表

| 维度 | LingBot-Map | Stream3R | Wint3R | TTT3R | CUT3R / InfiniteVGGT 等 | MAGiSt3R |
|---|---|---|---|---|---|---|
| 基本范式 | Feed-forward streaming 3D foundation model + GCA | Causal transformer streaming reconstruction | Window-based streaming reconstruction | Test-time-training streaming reconstruction | Recurrent state 或 causal/cache streaming adaptation | Feed-forward 骨干(VGGT) + 可学习合并(MAGMA) + 经典后端(PGO) 的多智能体协作重建 |
| 输入 | RGB video stream | RGB sequence | RGB sequence | RGB sequence | RGB sequence | **多条**独立 RGB 序列（每个智能体一条） |
| 输出 | Pose、depth、point cloud；demo/renderer 可视化 | Pose/depth/point cloud 类输出 | Pose/depth/point cloud 类输出 | Pose/depth/point cloud 类输出 | Pose/depth/point cloud 类输出 | 各智能体位姿 + 全局统一坐标系稠密点图 |
| 核心状态管理 | Anchor context + pose-reference window + trajectory memory | Causal/sequential context | Window/camera token pool | TTT 更新以适配 sequence | 历史缓存或 recurrent 压缩 | 无持久隐状态；submap 级前馈 + MAGMA 显式合并进全局坐标系 |
| 是否 test-time optimization / training | 否；纯 feed-forward | 否/弱 | 否/弱 | 是，TTT 是核心 | 多数否，CUT3R 是 recurrent 状态 | 否（推理期不做 TTT）；但后端 PGO 是显式优化 |
| 是否多智能体协作 | 否（单智能体流式） | 否 | 否 | 否 | 否 | **是**——本表唯一原生支持，intra-agent 增量合并 + inter-agent 回环融合共用同一 MAGMA 模块 |
| 漂移抑制手段 | Windowed VO + Sim(3) overlap alignment（隐式对齐，无显式 PGO） | 因果注意力/上下文，无显式全局优化 | 滑窗 + 相机 token pool，无显式全局优化 | Test-time training 更新权重，无显式位姿图 | Recurrent 状态压缩或历史缓存，无显式全局优化 | **显式**：学习式 MAGMA 合并 + $SE(3)$ 位姿图 LM 优化(PGO)；消融显示 PGO 比骨干选择更关键（去 PGO 后 RMSE 3.87→5.65） |
| 是否回环检测(loop closure) | 否 | 否 | 否 | 否 | 否 | **是**——跨智能体描述子相关度触发回环，融合进全局图 |
| 长序列策略 | Direct mode 到约 3,000 帧；超长用 windowed VO + Sim(3) overlap alignment | 顺序处理，长程漂移较明显 | Window-based | TTT 缓解但有开销 | 状态遗忘或历史冗余问题 | 逐 submap（ $m$=10 帧、步长 5）前馈 + 增量合并进统一坐标系，长程一致性交给后端 PGO |
| Git 地址 | <https://github.com/robbyant/lingbot-map> | <https://github.com/NIRVANALAN/STream3R> | <https://github.com/LiZizun/WinT3R> | <https://github.com/Inception3D/TTT3R> | CUT3R <https://github.com/CUT3R/CUT3R>；InfiniteVGGT 未建档 | 无仓库；项目页 <https://zorangong.github.io/magist3r_page/> 标注 "Code (coming soon)" |
| 是否开源 | 是，Apache-2.0 | 是，NTU S-Lab License 1.0（非商用） | 是，BSD 2-Clause 模板但 LICENSE 头部限定 non-commercial | 是，MIT（新增代码）+ CC BY-NC-SA 4.0（继承 CUT3R 基座，非商用） | CUT3R 是，CC BY-NC-SA 4.0（非商用） | **否**（截至 2026-07 核实） |
| 是否开源训练 | `\`：公开 repo 当前主要是 inference/demo/model source | **是**——README 有完整 Training 章节（数据准备/配置/`stream3r/train.py`） | `\`：推理 `recon.py` 齐全，训练代码在 README TODO 标注待发布 | `\`：核心是免训练干预，无训练代码也无需重训 | CUT3R **是**，仓库含 `train.md` 与训练代码 | 未知（代码/训练脚本均未发布） |
| 预训练权重 | HuggingFace / ModelScope | HuggingFace `yslan/STream3R`，自动下载 | HuggingFace checkpoint（放入 `checkpoints/pytorch_model.bin`） | 复用 CUT3R 基座 `cut3r_512_dpt_4_64.pth`（gdown/Google Drive） | CUT3R 官方 checkpoint | 不可用 |
| 推理成本 | 论文报告 518×378、20 FPS 级别；FlashInfer paged KV cache 推荐 | Oxford dense 表中 Stream3R-w 13.66 FPS | Oxford dense 表中 3.88 FPS | Oxford dense 表中 28.97 FPS，但含 TTT 成本需看设置 | CUT3R 29.21 FPS；InfiniteVGGT 7.78 FPS | 约 10 FPS（两智能体，ReplicaMultiagent，论文 Tab.8）；**未在 Oxford Spires/ETH3D 等本表统一 benchmark 上跑过，不可直接与左侧数值并列比较** |
| 主要风险 | 训练未开源；无显式 loop closure；无 raw LiDAR/IMU | 长序列漂移 | 慢且长序列漂移 | TTT overhead 和工程复杂度 | 状态遗忘或显存/上下文膨胀 | 未开源、无权重；评测仅限室内合成/自采多智能体数据，多智能体基线为作者自建(RANSAC+ICP 拼接)，非原生实现；>3 智能体未验证 |

## 3. 关键 benchmark 对比

> 注：MAGiSt3R 未参与本节任一表格，因为其论文只报告 ReplicaMultiagent / AriaMultiagent（多智能体协作设定）的结果，与本表 Oxford Spires / ETH3D / 7-Scenes / Tanks & Temples（均为单智能体）不是同一协议，跨表数值不可直接比较；MAGiSt3R 自身的数值见第 2 节总表最后一列的"推理成本"行与结论先行第 5 条。

### 3.1 Oxford Spires dense：长序列 streaming 压力测试

| Method | ATE sparse ↓ | ATE dense ↓ | ΔATE | FPS ↑ | 解读 |
|---|---:|---:|---:|---:|---|
| LingBot-Map | 6.42 | 7.11 | +0.69 | 20.29 | 长序列增长 12× 后退化极小，速度仍可用 |
| TTT3R | 19.35 | 25.05 | +5.70 | 28.97 | FPS 高，但长程轨迹明显落后 |
| Wint3R | 21.10 | 32.90 | +11.80 | 3.88 | 长序列漂移和速度都劣势明显 |
| InfiniteVGGT | 30.49 | 31.75 | +1.26 | 7.78 | 退化小但绝对误差高 |
| Stream3R-w | 33.03 | 33.73 | +0.70 | 13.66 | 退化小但绝对误差高 |
| CUT3R | 18.16 | 32.47 | +14.31 | 29.21 | sparse 不差，但 dense 漂移很重 |

### 3.2 多数据集 pose 泛化

| Method | ETH3D ATE ↓ | 7-Scenes ATE ↓ | Tanks & Temples ATE ↓ | 备注 |
|---|---:|---:|---:|---|
| LingBot-Map | 0.22 | 0.08 | 0.20 | 三个数据集均最好 |
| Stream3R | 1.67 | 0.10 | 0.76 | Tanks & Temples 是最强 baseline |
| Wint3R | 0.86 | 0.12 | 0.88 | ETH3D baseline 较强 |
| TTT3R | 1.22 | 0.10 | 0.66 | 7-Scenes / T&T baseline 竞争力较强 |
| InfiniteVGGT | 1.46 | 0.12 | 1.00 | 中等 |
| CUT3R | 1.43 | 0.29 | 1.79 | 7-Scenes / T&T 明显落后 |

### 3.3 点云重建质量

| Method | ETH3D F1 ↑ | 7-Scenes F1 ↑ | NRGBD F1 ↑ | 解读 |
|---|---:|---:|---:|---|
| LingBot-Map | 98.98 | 80.39 | 64.26 | 三个 reconstruction benchmark 均最好 |
| Wint3R | 77.28 | 78.81 | 56.96 | 最强重建 baseline 之一 |
| Stream3R | 72.87 | 78.79 | 54.07 | 7-Scenes 接近 Wint3R |
| TTT3R | 68.48 | 77.25 | 53.55 | 中等偏强 |
| CUT3R | 67.63 | 58.98 | 32.22 | 房间/NRGBD 重建落后 |

## 4. 与 MapAnything / HunyuanWorld-Mirror / OmniVGGT 的关系

| Method | 所属主线 | 与 LingBot-Map 的关系 | 选择建议 |
|---|---|---|---|
| MapAnything | 多视图 feed-forward metric 3D reconstruction | 更适合给定 image set + camera/depth/pose prompt 的 metric reconstruction；不是主打严格视频流 | 自动驾驶中若已有相机标定、ego pose、LiDAR depth prompt，优先做主 reconstruction backbone；LingBot-Map 可做在线 VO/建图分支 |
| HunyuanWorld-Mirror | Any-prior world reconstruction / 3DGS / NVS | 更适合多先验、重渲染、3DGS/NVS 和世界资产生成 | 如果目标是仿真/渲染/资产，Hunyuan 更直接；如果目标是在线轨迹+点云，LingBot-Map 更直接 |
| OmniVGGT | VGGT geometry-prior adapter | 更适合作为轻量几何先验 baseline | 用于验证 camera/depth prior adapter；不适合作为长视频主模型 |
| LingBot-Map | Streaming 3D reconstruction / online visual mapping | 补上“长视频、实时、causal、稳定状态管理”这条主线 | 自动驾驶/机器人连续视频建图的新主候选 |

## 4.5 同任务、不同评测协议：MUSt3R 与 MASt3R-SLAM

这两篇是 streaming/在线重建这条线上的**谱系承重节点**，任务设定与上表一致（因果地边采集边估计轨迹与稠密几何），但都**没有被 LingBot-Map 那套统一脚本重跑过**，自报数值来自各自论文的 TUM RGB-D / EuRoC / ETH3D-SLAM 协议。因此单列一节，不并入 §3 的 Oxford Spires / ETH3D-dense 表——理由与 §2 里 MAGiSt3R 的处置相同：**协议不同源，绝对数值不可跨表比较**。

| 维度 | MUSt3R (CVPR 2025) | MASt3R-SLAM (CVPR 2025 Highlight) |
|---|---|---|
| 谱系位置 | DUSt3R 的多视图化：对称共享解码器 + 解码器**每层**一份记忆（近似 KV-cache）+ 末层→浅层 3D 反馈；是 Spann3R/CUT3R/STream3R 这条 memory-based streaming 分支的技术源头 | MASt3R 的**系统化**：不改网络，把两视图先验包进完整 SLAM 系统（前端跟踪 + 关键帧图 + 回环 + 后端二阶优化） |
| 范式 | 纯前馈序贯网络，无显式优化后端 | 前馈先验 + **显式** SLAM 后端（这是它与本表所有纯网络方法的根本分界） |
| 免全局对齐方式 | 记忆读写权重在训练时学到一致性，推理时直接输出共享坐标系 pointmap | 不回避优化：显式做位姿图/二阶优化，但把「匹配」从 MASt3R 的 coarse-to-fine 换成迭代投影（2000ms → 2ms） |
| 是否支持回环 | 否（记忆无重访修正机制） | **是**，且消融显示 EuRoC 上有/无回环 ATE 0.029 vs 0.233m（约 8×） |
| 自报 ATE（**非本表协议**） | TUM RGB-D VO 均值 5.5cm、8.4 FPS（对照 Spann3R 47.9cm/4.8 FPS）；无标定设定 | TUM RGB-D 标定 0.030m / 未标定 0.060m；EuRoC 标定 0.041m（DROID-SLAM 0.022m，此项略逊） |
| 效率 | MUSt3R-224 显存 4.1GB、40.4 FPS（对照 DUSt3R-224 38.1GB / 0.74 FPS，近 10× 显存优势） | 整体约 14.6 FPS（i9-12900K + RTX 4090，单线程）；瓶颈在网络前向与回环候选解码，SLAM 工程部分已优化到毫秒级 |
| 开源/训练 | 是 / **是**（含 `train.py`、`slam.py` 在线 VO demo）；NAVER 自定义 Non-Commercial License（非标准 CC，条款更细） | 是 / `\`（仅推理）；CC BY-NC-SA 4.0 |
| 何时选它 | 需要「不压缩的完整历史 + 免后端」的流式重建基线，或研究记忆机制本身 | 需要真正可用的 SLAM 能力（重访修正、全局一致轨迹）——这是本表纯前馈方法都不具备的增量 |

两者共同点是都**无需相机标定**，这是 DUSt3R 系相对 ORB-SLAM3/DSO 这类传统方法的结构性优势；MUSt3R 论文也未与 CUT3R 做直接量化对比，这个缺口尚存。

分析笔记：[MUSt3R](../../papers/3d-reconstruction/2025-must3r.md) · [MASt3R-SLAM](../../papers/3d-reconstruction/2024-mast3r-slam.md)

## 4.6 易混淆：StreamVGGT 与 STream3R 不是同一条路

> **命名警告**：两者名字几乎相同、同年、都做「VGGT 系的因果流式化」，但机制完全不同，引用时极易串。

| 维度 | StreamVGGT | STream3R |
|---|---|---|
| 怎么获得因果性 | **不改架构**：直接把双向 VGGT 改成因果 KV-cache 推理 | **架构级重写**：引入 register tokens、改注意力结构 |
| 精度靠什么追回 | **双向教师蒸馏**（`DistillLoss`，双向 VGGT 当教师） | 无蒸馏，靠架构设计本身 |
| backbone 灵活性 | 只支持单一 backbone（绑定 VGGT） | 有 α/β 变体 |
| 许可证 | CC BY-NC-SA 4.0（代码带 ShareAlike 传染）+ HF 权重 `cc-by-nc-4.0` | NTU S-Lab License 1.0（非商用） |
| 训练开源 | **是**，且最齐全（train+finetune+2 config+~30 预处理+4 套 eval suite） | 是（README 有完整 Training 章节） |

**为什么这个区别重要**：如果目标是「我已经有一个双向模型，想低成本改成流式」，StreamVGGT 的蒸馏路线可直接照搬——不需要重新设计架构，代价是绑定 backbone。如果目标是「设计一个原生因果的架构」，STream3R 才是参照。两者不能互相当作对方的消融。

**未核到的关键项**：`facebook/VGGT-1B` 的许可证如何传导到蒸馏产物——教师权重非商用，蒸馏出的学生权重是否继承该限制，本记录未能确认。这直接决定 StreamVGGT 整链能否商用。另外 ETH3D 上学生 ATE 0.577 **优于**教师 0.686 是反直觉的，评测协议未核实，暂不能解释。

## 4.7 流式的三个正交维度

把本表方法按「靠什么维持长程一致性」重排，会看到三个互不重叠的机制轴——这比按 FPS/ATE 排名更能指导选型：

| 机制轴 | 代表方法 | 状态形式 | 可解释性 | 主要失效模式 |
|---|---|---|---|---|
| **隐式压缩状态** | CUT3R、Spann3R、MUSt3R | recurrent hidden state / 逐层记忆 | 低（状态不可读） | 状态遗忘——旧信息被新帧挤掉，无法诊断 |
| **显式缓存 + 准入淘汰** | R³（keyframe bank）、LingBot-Map（GCA） | 可枚举的关键帧/anchor 集合 | **高**——R³ 的准入（token 新颖度）与淘汰（效用 $u=d\,c$ ）都是显式公式，哪帧被拒、为何被逐出都可读出 | 淘汰策略选错帧；无回环则重访不修正 |
| **因果注意力 / KV-cache** | StreamVGGT、STream3R、InfiniteVGGT | KV 张量 | 中（可看但语义不明） | 上下文膨胀（显存）或窗口截断（漂移） |
| **显式优化后端** | MASt3R-SLAM、MAGiSt3R、Glob3R | 位姿图 / BA 残差 | 高 | 慢；依赖初值 |

两条判断：

- **「显存恒定」这个说法要问清是哪个模块**。IGGT4D 的恒定显存只覆盖聚类模块，backbone KV cache 不在其内；本表多数因果方法的显存增长都在 KV cache 上。选型时按 backbone 的上下文策略看，别看论文摘要。
- **纯前馈方法都没有回环修正**——这是本表所有网络方法（含 R³、StreamVGGT、IGGT4D）共同的结构性缺口，只有引入显式后端的 MASt3R-SLAM / MAGiSt3R 具备。R³ 附录 J 自承很长流仍需周期性 reset。要真正可用的重访修正能力，目前必须付优化层的代价（参见 [VGFM 对比 §3.10](visual-geometry-foundation-models.md) 的表示层 vs 优化层分析）。

分析笔记：[StreamVGGT](../../papers/3d-reconstruction/2025-streamvggt.md) · [IGGT4D](../../papers/3d-reconstruction/2026-iggt4d.md) · [R³](../../papers/3d-reconstruction/2026-r3.md)

## 4.8 边界与反例：VidMap 明确放弃因果性，却打赢了本表三个方法

[VidMap](../../papers/3d-reconstruction/2026-vidmap.md) **不属于本表**——它是非因果（non-causal）的：像 SLAM 一样沿时间顺序抽取信息，但像 SfM 一样看完整段视频才提交解。论文原话是 "a non-causal paradigm that preserves temporal trust without prematurely committing to an incremental geometric solution"。所以它不能和本表方法同表排名（**信息量本身不同**，同 §2 对离线/流式的处置口径）。

但它值得在此单列，因为它是 §4.7 那条判断的**直接实证**：本表已建档的三个对手 [LingBot-Map](../../papers/3d-reconstruction/2026-lingbot-map.md)、[MASt3R-SLAM](../../papers/3d-reconstruction/2024-mast3r-slam.md)、[MegaSaM](../../papers/3d-reconstruction/2025-megasam.md) 都在它的主表里被明显超越（LaMAR 无标定全轨迹 W-AUC 88.5 vs 次优 ViPE 76.6；ETH3D-SLAM 无标定 5cm AUC 51.4 vs MegaSaM 38.4），而且**窗口越长优势越大**（10m 领先 5.3 点 → 100m 领先 11.2 点）——正是长程一致性这一档。

三条带回本表的判断：

- **「时序信任」和「因果性」是两件事，可以拆开**。本表所有方法都把两者绑在一起：要用时序结构就得因果地增量提交。VidMap 说明时序结构（关键帧、滑窗传播、光流链接、回环）可以只用来**抽取**信息，提交解的时机另行决定。如果应用场景不真的要求实时输出，这个拆分是免费的收益。
- **回环的正确用法不是「有没有」，而是「信多少」**。§4.7 指出纯前馈方法都缺回环修正。VidMap 更进一步指出：即使有回环，把它和顺序边混为一谈也会出错——标准全局 SfM（GLOMAP）用传递性合并轨迹后两类边不可区分，**一个错误回环就能把两段本来正确的顺序链焊成一条拆不开的坏轨迹**。它的做法是只用顺序边建轨迹、回环作带标签 $l\_{ik}=\mathrm{lc}$ 的独立观测，并在旋转平均与全局定位给两类边不同鲁棒核（顺序 Huber、回环 Cauchy）。本表任何要加回环的方法都该先想清这一层。
- **它的第二个支柱对本表方法可直接移植**：度量单目深度不作硬约束，而是配一个可优化的逐图尺度 $s\_i$ 当软先验，专治纯旋转、低视差、前向运动这类多视图几何本身欠定的退化配置。消融极干净——从全局定位里拿掉深度先验，LaMAR 100m 窗口 AUC 从 **89.3 崩到 13.6**。而这些退化配置正是本表因果方法漂移最厉害的地方。

**两条必须一起记的限制**：(1) VidMap 的 Table 1 **两个区块跨列不可比**（LoGeR / VGGT-SLAM2 / Lingbot-Map / DA3-Long 标注 "cannot use calibration"，DPV-SLAM / DROID-W / MP-SfM 标注 "requires calibration"），上面引的数字只在同一区块内成立；(2) 官方 README 自承复现数值与论文不一致（"Results differ from the paper due to a newer COLMAP revision, higher loop-closure loss weights"）——代码 Apache-2.0、无需训练、可直接跑，但**跑出来对不上论文**。引用时必须标为论文自报值。

## 4.9 正交补充：Functional-SLAM 维护的是语义状态，不是几何状态

[Functional-SLAM](../../papers/3d-reconstruction/2026-functional-slam.md)（CoRL 2026）**不进本表主排名**——它不产出新的几何能力，几何后端直接就是本表已有的 [MASt3R-SLAM](../../papers/3d-reconstruction/2024-mast3r-slam.md)，跟踪目标一字未改。但它值得在此单列，因为它把 §4.7 那张「机制轴」表补上了一条**正交的轴**：表里四条轴（隐式压缩状态 / 显式缓存淘汰 / KV-cache / 显式优化后端）维护的都是**几何状态**，而它在线维护的是**语义-功能状态**（对象 - 交互元件 - 功能关系的三元组图）。

它回答了本表所有方法共同回避的一个问题：**后端改写历史位姿时，存量的非几何状态怎么同步。** 纯几何方法没这个问题（位姿一改，点图跟着重投影即可）；一旦地图里存了「这个把手属于那个抽屉」这类离散断言，后端每次优化都可能让它失效。它的答案是 **anchor 关键帧局部坐标系**：每个功能节点的几何存在某个锚定关键帧的局部系里，全局位置每次从该锚帧的最新位姿动态恢复，而不是一次写死世界坐标。这个思路对本表任何想在流式管线上挂语义/实例状态的方法都直接可用——包括 [IGGT4D](../../papers/3d-reconstruction/2026-iggt4d.md) 的开放词表实例分支（它目前没有后端，也就没遇到这个问题）。

反向的收益也成立：维护好的功能拓扑可以**反哺回环候选**。§4.7 判断「纯前馈方法都没有回环修正，要重访修正必须付优化层代价」，这篇给优化层本身加了一条新的候选来源——在视觉检索因外观重复/纹理退化而漏检时，用功能拓扑签名（graphlet + 语义兼容 + 形状一致）补候选。效果**强条件性**：FunGraph3D（有回环）上 ATE RMSE 比 MASt3R-SLAM 降 16.3%，SceneFun3D（纹理丰富、回环极少）上仅持平，论文自己把后者解释为"视觉线索已足够"。也就是说这条增益只在视觉检索本就吃力的场景兑现，不是普适改进。

**必须一起记的代价**：它不是实时。语义感知（RAM++ + DeepSeek-V4-Flash + SAM3）单帧 2040 ms，占了整条管线的 83%，端到端 **0.377 FPS**；官方 RT 变体靠「非关键帧跳过语义 + SAM3 分辨率 1008→672」提到 **0.920 FPS**，仍在 1 FPS 以下。所以"online"在这篇里指的是**递归维护地图状态**（对得上本表的 causal 口径），不是本表 LingBot-Map 那种 20 FPS 意义上的实时。选型时这是两件事。

分析笔记：[Functional-SLAM](../../papers/3d-reconstruction/2026-functional-slam.md)

## 5. 复现优先级

1. **LingBot-Map inference sanity check**：下载 `lingbot-map-long`，跑官方 demo scenes 和一个自有长视频；记录 FPS、显存、pose collapse 阈值、windowed mode 对齐质量。
2. **Oxford / outdoor sequence 小型 benchmark**：等官方 evaluation benchmark 或自行接入 Oxford Spires / KITTI-360 / Waymo 片段，先测 ATE/轨迹可视化。
3. **与 MapAnything 分工验证**：同一段行车视频，比较 LingBot-Map streaming pose/depth 与 MapAnything 多视图/先验重建结果。
4. **动态场景过滤测试**：加入 sky mask、dynamic object mask，看点云重影与轨迹稳定性变化。

## 6. 不确定性

- 本报告未独立复跑论文表；数值来自 LingBot-Map 论文。
- 其他 streaming baseline 的 Git 地址、许可证、训练开源状态待后续逐个补齐。
- **StreamVGGT / IGGT4D / R³ 均未参与 §3 的统一 benchmark 表**（LingBot-Map 那套脚本未涵盖），其数值来自各自论文协议，与 §3 各表**绝对数值不可跨表比较**——处置口径同 §2 的 MAGiSt3R 与 §4.5 的 MUSt3R/MASt3R-SLAM。
- **StreamVGGT 三项未核**：ETH3D 上学生 0.577 优于教师 0.686 的异常无法解释（评测协议未核）；论文正文 lr 1e-6 与 config 1e-5 相差 10×（倾向以 config 为准，未证实）；`facebook/VGGT-1B` 许可证如何传导到蒸馏权重未核，整链商用性因此悬置。
- **IGGT4D 的「实例与几何协同」应读作「几何单向支撑实例」**：论文只有去掉 geometry-aware attention 看实例掉多少的消融，**没有**去掉实例损失看几何的消融，因此双向协同的主张无证据支撑；且训练是 6 epoch 纯几何 → 9 epoch 联合、实例分支 lr 为几何的 20×，实为保护几何。实例真正帮到几何是在离线数据管线（动态掩膜剔除后 TSDF），不在网络里。HiRoom 是否为自建 benchmark 未核，直接影响 Avg AUC@3 0.4464 的可比性。
- **§4.7 的机制轴划分是本仓归纳**，非任一论文的分类；用于选型思路，不作为论文级结论引用。
- **§4.8 的 VidMap 数字与本表任何数字都不可跨表比较**：它是非因果方法（看完整段视频才提交解），信息量本身不同于本表因果方法，列出仅为佐证「长程一致性目前要靠优化层」这条机制判断，不构成排名。其 Table 1 两区块因标定条件不同亦跨列不可比；且官方 README 自承复现与论文不一致，所有数字均为论文自报值、本仓未复现。
- LingBot-Map 的 training/eval benchmark release 可能之后更新；需要定期检查 GitHub README / file tree。

## Sources

- LingBot-Map paper: <https://arxiv.org/abs/2604.14141>
- LingBot-Map GitHub: <https://github.com/robbyant/lingbot-map>
- LingBot-Map analysis note: [`../../papers/3d-reconstruction/2026-lingbot-map.md`](../../papers/3d-reconstruction/2026-lingbot-map.md)
- Existing FrontierLab comparison: [`../../reports/feedforward_3d_reconstruction_compare.md`](../../reports/feedforward_3d_reconstruction_compare.md)
- MAGiSt3R paper: <https://arxiv.org/abs/2607.15211>
- MAGiSt3R project page: <https://zorangong.github.io/magist3r_page/>
- MAGiSt3R analysis note: [`../../papers/3d-reconstruction/2026-magist3r.md`](../../papers/3d-reconstruction/2026-magist3r.md)
- MUSt3R paper: <https://arxiv.org/abs/2503.01661>；analysis note: [`../../papers/3d-reconstruction/2025-must3r.md`](../../papers/3d-reconstruction/2025-must3r.md)
- MASt3R-SLAM paper: <https://arxiv.org/abs/2412.12392>；analysis note: [`../../papers/3d-reconstruction/2024-mast3r-slam.md`](../../papers/3d-reconstruction/2024-mast3r-slam.md)
- StreamVGGT paper: <https://arxiv.org/abs/2507.11539>；analysis note: [`../../papers/3d-reconstruction/2025-streamvggt.md`](../../papers/3d-reconstruction/2025-streamvggt.md)；weights: <https://huggingface.co/lch01/StreamVGGT>
- IGGT4D paper: <https://arxiv.org/abs/2607.19228>；analysis note: [`../../papers/3d-reconstruction/2026-iggt4d.md`](../../papers/3d-reconstruction/2026-iggt4d.md)；GitHub（README-only 空壳）: <https://github.com/HorizonRobotics/IGGT4D>
- R³ analysis note: [`../../papers/3d-reconstruction/2026-r3.md`](../../papers/3d-reconstruction/2026-r3.md)
- VidMap analysis note（§4.8 的非因果边界/反例）: [`../../papers/3d-reconstruction/2026-vidmap.md`](../../papers/3d-reconstruction/2026-vidmap.md)；paper: <https://arxiv.org/abs/2607.27194>；GitHub: <https://github.com/cvg/vidmap>


## 2026-11-30 补充：Anchor3R 的局部测量与闭环后端

[Anchor3R](../../papers/3d-reconstruction/2026-anchor3r.md) 将当前帧作为短暂参考，窗口只缓存图像状态，每步重建 pose query；输出相对边后由在线鲁棒聚合恢复轨迹，可选离线检索、重插与运动平均。相对边是与 R³ 共享的设计关注点，但它不是“不需要后端也无漂移”的证明。

| 固定维度 | Anchor3R | 既有流式路线的区分 |
|---|---|---|
| 输入 / 输出 | 顺序RGB→局部点图、窗口相对位姿图；全局轨迹另恢复 | VGGT全视图联合预测不属于相同在线协议 |
| 状态 / gauge | 当前帧参考；图像侧KV缓存，位姿查询重建 | 需要区分固定首帧、recurrent state、相对边、显式bank等设计 |
| 全局修正 | 在线中位聚合；可选离线闭环+IRLS/ADMM | 必须分别报告网络、检索、图优化收益 |
| 尺度 | 共同尺度训练，评估作Sim(3)对齐 | 不证明无对齐的米制尺度准确 |
| 内存 / 延迟 | 论文完整模型12.7 FPS / 11.9GB；图和点图CPU/磁盘随序列增长 | 不能仅以GPU缓存恒定声称全系统常数内存 |
| 可复现性 | 推理和发布权重可用；训练未公开；SALAD替代论文NetVLAD，query配置不同 | 发布版与论文checkpoint/后端差异需记录 |

**同论文表内证据**：[原文v2](https://arxiv.org/html/2606.05035v2) Table 1 的KITTI平均ATE：在线40.89m、LongStream51.90m、离线25.03m；Table 2的VBR在线76.21m、离线19.60m、Pi3-Chunk63.38m。平均值存在失败样本排除，不能只看均值判优；在线在VBR并非全部路线最优，离线改善受重访机会影响。这里没有与LingBot-Map统一的Oxford Spires协议，故不并入旧表跨论文排名。

**场景选择**：需要显式相对边和闭环后端接口时加入候选；需要从第一帧严格逐帧输出时，检查发布版首10帧chunk初始化。部署先验收错误闭环、尺度变化和总内存。开源核实到2026-11-30，未运行模型。
