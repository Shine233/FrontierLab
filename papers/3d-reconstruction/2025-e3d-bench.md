---
type: paper-analysis
title: "E3D-Bench: A Benchmark for End-to-End 3D Geometric Foundation Models"
short_name: "E3D-Bench"
year: 2025
venue: "arXiv"
arxiv: "2506.01933v3"
paper_url: "https://arxiv.org/abs/2506.01933"
pdf_url: "https://arxiv.org/pdf/2506.01933"
project_page: "https://e3dbench.github.io/"
code: "https://github.com/VITA-Group/E3D-Bench"
github: "https://github.com/VITA-Group/E3D-Bench"
open_source: false  # 已核实 2026-07-31：仓库 git tree 仅 1 个文件 README.md（1354 B），size=1KB，无任何评测代码
license: "未核到（GitHub license 字段为 None，仓库无 LICENSE 文件，README 与项目页均无授权声明）"
training_open_source: "n/a"
weights_availability: "n/a（benchmark 论文，不训练模型）"
data_availability: "未发布：论文承诺公开 processed data 与评测脚本，至今未兑现；16 个数据集需自行申请下载与预处理"
oss_last_checked: 2026-08-03
direction: [3d-reconstruction]
method_family: [benchmark, evaluation-protocol]
tasks: [benchmark-evaluation, sparse-view-depth-estimation, video-depth-estimation, point-cloud-reconstruction, camera-pose-estimation, novel-view-synthesis, inference-efficiency]
datasets: [DTU, ScanNet, ScanNet++, KITTI, KITTI-Odometry, ETH3D, Tanks-and-Temples, 7-Scenes, NRGBD, TUM-RGBD, TUM-Dynamics, Bonn, Sintel, PointOdyssey, Syndrone, ACID, ADT, CO3Dv2, RealEstate10K, ULTRRA]
metrics: [AbsRel, delta1.03, delta1.25, ATE, RPE-T, RPE-R, RRA, RTA, Acc, Comp, NC, PSNR, SSIM, LPIPS, inference-time, peak-gpu-memory]
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#point-map, basics-3d-geometry#scale-ambiguity, basics-3d-geometry#bundle-adjustment]
status: analyzed
reproduction: none
confidence: high
landmark: false
org: [VITA Group]
key_idea: "为 VGGT/DUSt3R/MASt3R/Fast3R/CUT3R 等端到端 3D 几何基础模型建立统一评测协议"
builds_on: [2025-vggt, 2023-dust3r, 2024-mast3r, 2025-fast3r, 2025-cut3r]
updated: 2026-07-31
---

# E3D-Bench: A Benchmark for End-to-End 3D Geometric Foundation Models

> ⚠️ **本篇是 benchmark 论文，不是 method paper**，深度模板已相应改写（2.1 评测框架 / 2.2 设计判断逻辑 / 2.3 指标定义 / 2.4 评测协议 / 4.1 榜单解读与各方法自报数字的差异）。
>
> ⚠️ **开源状态已核实（2026-07-31）：GitHub 仓库 `VITA-Group/E3D-Bench` 是仅含 README 的空壳。** git tree 实测只有 1 个文件 `README.md`（1354 字节），repo size=1KB，无 LICENSE、无 release/tag、仅 main 分支，`pushed_at` 停在 2025-06-04（建库 8 天后）。README 宣传的评测工具链（data loader / 统一指标 / 自动对齐流程）**没有任何代码**；3 个 issue（问代码、质疑数字、问进展）全部无官方回复。论文承诺的 code / evaluation scripts / processed data **均未发布**。详见第 7 节。

<!--SECTION:前置知识-->

## 前置知识

- [1. 相机模型：3D 世界如何变成 2D 像素](../../learning/basics-3d-geometry.md#camera-model) — 位姿评测全程围绕 camera-to-world 外参与轨迹展开；理解「相对位姿 vs 绝对位姿」「内参是否给定」是读懂 2.4 节协议差异的前提（本 benchmark 在稀疏深度任务里**给了真值内参与位姿**，在视频深度与位姿任务里**不给**，这个开关直接改变数字含义）。
- [4. 深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — 所有被测模型的原生输出是 pointmap，深度是**从 pointmap 投影取 z 分量**二次导出的；不清楚这层转换关系就无法理解为什么「深度指标好」不等于「重建指标好」（论文最重要的发现之一正是两者脱钩）。
- [5. 尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — 全篇的分组主轴就是 `Normalized` vs `Metric`，对齐方式（median scaling / scale-and-shift / Sim(3) Umeyama）全部是为消除尺度或相似变换歧义而设；MASt3R、CUT3R 在 metric 档的崩塌只有在尺度歧义框架下才读得懂。
- [6. Bundle Adjustment（BA）](../../learning/basics-3d-geometry.md#bundle-adjustment) — 被测方法按多视角处理方式分三类（Global Alignment / Online Registration / Feed-Forward），其中 GA 就是 DUSt3R 一脉的后端优化；效率一节的结论（GA 方法慢且易 OOM）本质是 BA 类优化的成本问题。

<!--SECTION:结论先行-->

## 结论先行

- **一句话定位**：E3D-Bench 是第一个把 DUSt3R 之后爆发的**端到端 3D 几何基础模型（GFM）**放进统一协议横评的工作——16 个模型 × 5 类任务 × 16 个数据集，同时量效果、鲁棒性与效率。它不提新方法，价值全在「口径」：它给了一套跨方法可比的评测约定，也顺带暴露了各方法自报数字为什么不可互相引用。
- **评测设计核心**：**任务按难度阶梯排列，数据集按域偏移程度阶梯排列**，两条阶梯交叉。任务侧从「单属性、成对」（稀疏视角深度）走到「多属性、全局」（稠密重建），数据集侧从 in-distribution（CO3Dv2）走到「无共享坐标系的空地配对」（ULTRRA）。所以榜单不是一张排名表，而是**一组失效阈值的测量**——问的不是谁第一，而是每个方法在哪一格开始塌。
- **最有信息量的发现**（均为论文报告，我未复现）：① **深度好 ≠ 重建好**。多数 GFM 的视频深度已超过 DepthCrafter / VideoDepthAnything 这类专用模型，但同一批模型在稠密点云重建上仍差得多；MonST3R 是最锋利的反例——视频深度前三，3D 重建接近垫底（DTU Acc 14.455 vs VGGT 2.103）。② **metric scale 是断崖而非退化**。MASt3R 与 CUT3R 在稀疏视角 metric 档的 $\delta<1.03$ **全线为 0.000**，AbsRel 84%–99%，不是「差一点」而是完全不可用。③ **域外泛化的失效不在无人机而在空地配对**。ACID / Syndrone 这类航拍出乎意料地好，真正崩掉的是 ULTRRA（RPE 50–78，比其他设置差两个数量级），原因是训练数据里没有这种视角对。
- **效率结论最实用**：按多视角处理方式分组后，规律完全由架构类型决定——**需要 Global Alignment 的（DUSt3R / MASt3R / MonST3R）比 Feed-Forward 与 Online Registration 慢 2–3 个数量级**（128 视角时 GA 已到 $10^2$ – $10^3$ 秒量级，VGGT / Fast3R / CUT3R 仍在 $10^1$ 秒量级），且更早 OOM（DUSt3R 在 32 视角就撞上 80GB A100 上限）。但论文的结论是「**没有一个够实时**」：连最快的模型处理 256 视角仍需数十秒。
- **结论（论文报告，我未复现）**：VGGT 是全场最一致的赢家——视频深度 6 个数据集全部第一，稠密/稀疏重建大部分第一，位姿在长序列与无人机场景领先。论文把原因归到 **DINO 预训练的 2D backbone + 大规模含合成数据的训练集 + 多属性联合预测**三条，其中「Fast3R 与 VGGT 架构相似但 backbone 更弱、成绩显著更差」是它最直接的证据。
- **开源状态（已核实，2026-07-31）：仓库是空壳，只有一个 README。** GitHub `VITA-Group/E3D-Bench` 的 git tree 实测**仅 1 个文件 `README.md`（1354 字节）**，repo size = 1 KB，无 license、无 release、无 tag、只有 main 分支，最后 push 停在 2025-06-04（建库后 8 天）。README 宣传的「Reproducible Evaluation Toolkit / 标准化 data loader / 统一指标实现 / 自动对齐与尺度归一化流程」**一行代码都没有**。论文正文两处承诺「All code, evaluation scripts, and processed data will be publicly released」至今未兑现，三个 issue（#1 问代码、#2 质疑数字、#3 问进展）**全部无官方回复**。所以 `open_source: false`，license `未核到（GitHub license 字段为 None，仓库无 LICENSE 文件）`。
- **对本仓库最要紧的一条**：E3D-Bench 的数字**不能与各方法原论文的数字混用**（详见 4.1）。issue #2 由 Video Depth Anything 作者本人提出，指出 VDA 的评测结果与原论文不一致并主动提供官方评测脚本，官方未回应——这是「口径差异真实存在且未被解释」的直接证据，不是我的推测。本篇的最大用途因此不是引用其数字，而是**作为「同口径重测」的设计蓝本**。

<!--SECTION:1-->

## 1. 这篇 benchmark 解决什么问题？

### 已确认的论文事实

- **问题定义**：论文开篇指出，自 2023 年末 DUSt3R 出现后，端到端 3D 几何基础模型（GFM）呈爆发式增长（原文 "Since late 2023, the field has exploded with diverse variants"），但**系统性评测缺失**（"systematic evaluation is lacking"）。它给出的定义是：端到端 3D 重建 = 用完全可微的模型，把多张原始图像直接映射为像素对齐的 3D pointmap，**推理时不需要显式内参或外参**。
- **两个驱动问题**（论文用 Q➊/Q➋ 明确列出）：
  - Q➊ GFM 能否作为多样 3D 任务与场景的**有效且鲁棒**基座？
  - Q➋ GFM 能否作为**高效**基座，特别是面向延迟受限的 3D 应用？
- **拆解为三条判据**：① 高质量 3D 预测（无论走端到端几何输出还是分解子任务）；② 跨采集设置泛化（室内 vs 室外、稀疏 vs 稠密视角、地面 vs 航拍、静态 vs 动态）；③ 能在严格延迟约束下运行。
- **规模**：评测 **16 个** SOTA GFM，覆盖 **5 类核心任务**（稀疏视角深度、视频深度、多视角 3D 重建、多视角相对位姿、新视角合成）+ 推理效率，跨 **16 个数据集**（Tab. S1 口径）。论文自称 "the first comprehensive benchmark for 3D GFMs"。
- **被测模型的两大架构族**：① Feed-forward ViT（DUSt3R 系及其变体）；② Diffusion-based（Aether、Geo4D、GeometryCrafter）。所有被测模型都是 transformer 架构。
- **明确划在范围外的**：单目深度估计器（MiDaS / Depth Anything / Marigold / UniDepth / Metric3D 等）只作为 **baseline 参照**，不算 GFM，理由是它们不预测内参与位姿、且只能处理单张图；端到端稀疏 SfM（VGGSfM、FlowMap）也排除，理由是聚焦稀疏重建而非稠密几何。

### 我的理解

这篇 benchmark 真正解决的不是「谁最强」，而是**一个领域在爆发期特有的病症：每篇论文自带评测协议**。DUSt3R 系方法在两年内分裂出 memory-augmented、multi-view fusion、appearance-aware、diffusion 四条支线，每条支线的论文都在自己选的数据集上、用自己选的对齐方式报数字。结果是「A 说自己比 B 好、B 说自己比 A 好」这类无法裁决的局面，因为两边的**对齐口径、帧采样、分辨率、是否给真值内参**都不一样。

E3D-Bench 的贡献因此是**协议层**的，而不是发现层的。它做的三件事按价值排序：① 把散落的任务定义**收敛成 5 个**并明确每个任务的输入输出约定；② 把对齐方式**逐任务钉死**（median scaling / sequence-level scale-and-shift / Sim(3) Umeyama，见 2.4）；③ 把「效率」提升为**一等公民**与效果并列——这点在 GFM 论文里长期是附录里的一句话，而这篇把它做成随视角数变化的曲线，直接暴露了 GA 类方法的可扩展性天花板。

第三点值得特别说：把 latency/memory 与精度并列，等于承认这个领域的用户是机器人/AR 而非榜单。论文最后的 Takeaway ④ 明说 "efficiency becomes as critical as accuracy"，而 Takeaway ① 的建议是「把难任务分解成子问题」——这两条合起来实际上在给方法设计者指路，而不只是给读者排名。

### 我的推断风险

- **「首个 benchmark」的声明有时间窗口限制**。论文 v3 定稿于 2025-07，此后 GFM 数量继续翻倍（本仓库已有 40 篇 3D 重建方向论文，其中 $\pi^3$ / DA3 / R³ / MapAnything 等均晚于此），**被测集合已经明显过时**——VGGT 在这篇里是最强，但它之后的 $\pi^3$、DA3 都声称超越 VGGT。把这篇的榜单当作当前 SOTA 图景会严重误判。
- **「统一协议」的承诺与「代码未发布」的现实冲突**。协议本身写得足够细（2.4 节可以逐条复述），但**没有代码就没有真正的统一**：任何人按文字描述重建的实现都会在细节上分叉（有效像素掩码、深度上采样插值方式、Umeyama 是否含尺度的实现差异）。所以严格说，这篇提供的是**协议规范草案**而非可执行的 benchmark。
- **16 个模型的覆盖不均衡**。Tab. 2/3/4/5 里实际参与的模型数各不相同：重建表只有 8 行（扩散模型被整体排除），NVS 表只有 3 行（Splatt3R 因**其评测代码当时未公开**而被剔除——这个理由出现在一篇自己也没公开评测代码的论文里，是我注意到的一处讽刺）。所以「16 个模型」是**并集**，任何单表都不到 16 个。
- **部分参考文献信息可疑**。文中 PointOdyssey 引作 "arXiv preprint arXiv:2402.12345, 2024"（一个明显占位式的编号）、ACID 与 ULTRRA 的引用条目也与常见出处不符（ULTRRA 同时出现 [53] 与 [67] 两条不同条目）。这不影响评测结论，但提示**论文的编辑严谨度有限**，引用不宜直接转引。

<!--SECTION:2-->

## 2. 方法概览

- **核心想法**：把「任务难度」与「域偏移程度」做成两条正交的阶梯，用同一套对齐与采样规则跑遍 16 个 GFM，测出每个方法在哪一格失效。
- **一句话 pipeline**：统一预处理（逐数据集固定帧采样 stride）→ 各模型按**自己的原生输入分辨率**推理 → 输出统一到 512×384（稀疏深度任务用原分辨率）→ 按任务施加对应对齐（median / scale-shift / Sim(3) Umeyama）→ 计算统一指标 → 另在单张 A100 上扫 2–128 视角量 latency 与 peak memory。

### 2.1 评测框架解析

![E3D-Bench 总览：左上为推理效率，右上为深度与位姿估计，右侧为 3D 重建（从极稀疏到稠密），下方为 GFM 演化脉络与全维度评测雷达（来源：arXiv 2506.01933v3, Fig. 1）](../../assets/3d-reconstruction/2025-e3d-bench/overview.png)

**框架是三维的：任务 × 数据集 × 被测方法**。下面逐维拆开。

#### 维度一：任务（5 类 + 效率）

| # | 任务 | 输入 | 输出 / 评测对象 | 指标 | 参评方法数 |
|---|---|---|---|---|---|
| 3.1 | 稀疏视角深度估计 | 极少、**低/无重叠**视角 | 从 pointmap 投影取 z 得到的逐像素深度 | AbsRel, $\delta<1.03$ | 8（+1 专用 baseline） |
| 3.2 | 单目视频深度估计 | 单目视频序列 | 时序一致的深度序列 | AbsRel, $\delta<1.25$ | 15（+4 专用 baseline） |
| 3.3 | 多视角相对位姿估计 | 图像集合 | 相对相机轨迹 | ATE, RPE-trans, RPE-rot（+ RRA@ $\tau$ / RTA@ $\tau$ ） | 11 |
| 3.4 | 多视角 3D 重建 | 2–5 视角（极稀疏）/ 10–50 视角（稠密） | 全局坐标系稠密点云 | Acc, Comp, NC | 8（扩散模型全部排除） |
| 3.5 | 新视角合成 | **固定 2 视角** | 渲染图像 | PSNR, SSIM, LPIPS | 3（LSM / NoPoSplat / FLARE） |
| 3.6 | 推理效率 | 2–128（图中到 256）视角 | — | 单场景推理时间（s）、峰值显存（GB） | 8 |

注意这是一条**刻意排布的难度阶梯**：3.1/3.2 只考单一属性（深度）、3.3 只考单一属性（位姿）、3.4 要求同时把几何与坐标系都做对、3.5 还额外要求外观。论文的 Takeaway ① 正是从这条阶梯上读出来的。

#### 维度二：数据集（16 个，按域偏移分层）

| 数据集 | 域类型 | 用于任务 | 相对 GFM 训练分布的位置 |
|---|---|---|---|
| DTU | 物体中心（桌面） | 稀疏深度、重建、NVS | 多数方法训练集含之，偏 in-domain；但对 NVS 类是 **out-of-domain**（它们只在场景级数据上训） |
| ScanNet / ScanNet++ | 室内静态 | 稀疏深度、位姿、重建、NVS | in-domain（几乎所有 GFM 都训过 ScanNet 系） |
| 7-Scenes / NRGBD / TUM-RGBD | 室内静态 | 重建 | 常见评测集，弱 in-domain |
| ETH3D / Tanks and Temples | 室内外混合、大尺度 | 稀疏深度 | 经典 MVS 集，多数方法未直接训练 |
| KITTI / KITTI Odometry | 街景驾驶（室外） | 稀疏深度、视频深度、位姿 | **out-of-domain**（论文归为 Street Driving 一档） |
| RealEstate10K | 室内静态视频 | 位姿、NVS | NoPoSplat 的训练集之一 → 对它是 in-domain，对别人不是 |
| CO3Dv2 | 物体中心 | 位姿 | 论文明确标为 **In Distribution**（Tab. 4 灰色档） |
| Bonn / TUM Dynamics | 室内 + 人体运动 | 视频深度、位姿 | 动态，部分方法（MonST3R/Align3R）微调过 |
| Sintel | 合成、室内外、复杂运动/遮挡/光照 | 视频深度、位姿 | 常见零样本集 |
| PointOdyssey (val) | 大幅动态运动 + 频繁遮挡 | 视频深度 | **out-of-domain** |
| Syndrone | 无人机航拍（合成、城市） | 视频深度、位姿 | **out-of-domain（航拍）** |
| ACID | 无人机航拍（真实） | 位姿、NVS | NoPoSplat 训练集之一；对其余是 out-of-domain |
| ADT (Aria Digital Twin) | 第一人称 + 运动模糊 | 位姿 | **out-of-domain（egocentric）** |
| ULTRRA | **空地配对轨迹**，大域偏移 | 位姿 | **极端 out-of-domain**，论文单独设一档（Purple） |

论文在 Tab. 4 里用**颜色分档**把域偏移显式编码进表格：灰=In Distribution、蓝=Long Sequence、绿=Street Driving、橙=Indoor-Outdoor、青=Drone、紫=Air-Ground。这个分档是整篇最有信息量的设计，**它把「泛化」从一个形容词变成了六个可测量的格子**。

#### 维度三：被测方法（16 个，按输入类型分组）

论文 Tab. 1 的分组不是按年份而是按**输入形态**，这直接决定了哪些任务它能参加：

| 组 | 方法（arXiv 日期 / 会议） | 输出模态 | Metric scale | 多视角处理 | Backbone | 训练集数 |
|---|---|---|---|---|---|---|
| **成对图像** | [DUSt3R](2023-dust3r.md) (2312/CVPR'24) | PM | ✗ | GA | ViT | 9 |
| | [MASt3R](2024-mast3r.md) (2406/ECCV'24) | PM, M | **✓** | GA | ViT | 14 |
| | LSM (2410/NeurIPS'24) | PM, 3DGS, S | ✗ | GA | ViT | 2 |
| | [MonST3R](2025-monst3r.md) (2410/ICLR'25) | PM | ✗ | GA（滑窗） | ViT | FT 4 |
| | NoPoSplat (2410/ICLR'25) | 3DGS | ✗ | — | ViT | 1–2 |
| | Align3R (2412/CVPR'25) | PM | ✗ | GA | ViT | FT 5 |
| | Splatt3R (2408/arXiv'24) | PM, M, 3DGS | ✗ | GA | ViT | 1 |
| | Easi3R (2503/arXiv'25) | PM | ✗ | GA | ViT | **0**（免训练） |
| **图像序列** | [Spann3R](2024-spann3r.md) (2408/3DV'25) | PM | ✗ | **OR** | ViT | 6 |
| | [CUT3R](2025-cut3r.md) (2501/CVPR'25) | PM, PMc, Pose | **✓** | **OR** | ViT | **32** |
| | Aether (2503/arXiv'25) | PM | ✗ | FF | **Diffusion** | 1 |
| | Geo4D (2504/arXiv'25) | PM, Ray | ✗ | GA | **Diffusion** | 5 |
| | GeometryCrafter (2504/arXiv'25) | PM | ✗ | GA | **Diffusion** | 14 |
| **多视角图像** | [Fast3R](2025-fast3r.md) (2501/CVPR'25) | PM, PMc, Pose | ✗ | **FF** | ViT | 6 |
| | [VGGT](2025-vggt.md) (2503/CVPR'25) | PM, PMc, Pose, M | ✗ | **FF** | ViT | 9 |
| **稀疏视角** | FLARE (2502/CVPR'25) | PM, 3DGS, Pose | ✗ | FF | ViT | 8 |

缩写：PM = 世界坐标 pointmap，PMc = 相机坐标 pointmap，M = matching，S = semantics；GA = Global Alignment，OR = Online Registration，FF = Feed-Forward，FT = 在预训练 DUSt3R 上微调。

**这张表的三列是全篇的解释变量**，后面几乎所有结论都能追回到它们：

- **Metric Scale 列只有两个 ✓**（MASt3R、CUT3R）——所以 metric 档的表只有两行，且两行都塌了。
- **多视角处理列决定效率命运**：GA 慢且早 OOM，OR 最省，FF 居中但一次前向。3.6 节的曲线本质上是这一列的可视化。
- **训练集数量列解释了强弱**：CUT3R 用 32 个数据集，在 metric 深度上明显好过 MASt3R（14 个）；Easi3R 是 0（免训练，基于 DUSt3R）；VGGT 只有 9 个但含大规模合成数据 + DINO backbone。论文用「Fast3R(6) vs VGGT(9) 架构相似而成绩悬殊」来论证 backbone 质量比数据量更关键。

**注意一处口径不一致**：摘要与 Tab. 1 说「5 类核心任务」，但结论段写的是 "across six core tasks"——差的那一个是效率（3.6）。这不是错误，只是论文自己在「效率算不算任务」上前后不统一。

### 2.2 为什么这样设计能区分方法能力

这一节是我认为读这篇 benchmark 最该带走的东西：**每个看起来「随手选的」设置，实际都在瞄准某一类失效**。逐条拆：

**① 稀疏视角 = 有意制造「无重叠」，直接打共视假设。** 论文对稀疏视角的定义是 "views with minimal/no overlap"，重建任务更狠：极稀疏档只给 **2–5 张、刻意选低/无重叠且宽基线**的图。这一设置的设计意图论文说得很明白——传统 COLMAP 一类在此**直接失败**（关键点匹配不足），而 GFM 声称能靠学到的先验补上。所以这一格测的不是精度，而是**先验强度**：当图像间几乎没有可匹配的东西时，模型还剩多少 3D 归纳偏置。为落实「无重叠」，采样 stride 被拉到极端（7-Scenes stride=200、NRGBD stride=500、ScanNet/TUM-RGBD stride=300），与稠密档（stride=30/40）形成 5–15 倍差距。**这不是一个数据集的两个设置，实质是两个不同任务**。

**② 「深度」与「重建」被拆成两个任务，是为了检验单属性能力是否能合成全局能力。** 这是全篇最锋利的设计判断。两个任务用的是**同一批模型的同一次前向输出**——深度是从 pointmap 投影取 z、重建是直接用 pointmap，理论上同源。所以如果一个模型深度好而重建差，唯一的解释是**它的逐视图几何对但全局坐标系装配错了**。MonST3R 就是这个签名（视频深度前三、重建垫底）。**这一对任务实际上构成了一个「局部 vs 全局」的诊断探针**，而这在任何单一任务的评测里都测不出来。

**③ 长序列被单独设档，且靠 stride 与帧数刻意拉长。** 位姿任务里 ScanNet-eval 取前 1200 帧按 stride=30（即 40 帧跨越很长的物理轨迹）、ADT stride=10、TUM-Dynamics stride=30。论文把这三个数据集合并成 "Long Sequence" 档并给出观察：**GFM 在长序列上普遍出现旋转误差上升**。这个设置暴露的是位姿累积漂移与全局帧假设的代价——正是后来 [R³](2026-r3.md) 那类相对位姿参数化要解决的问题。选 stride=30 而不是连续帧是关键：**连续帧会让任何方法看起来都很好**，大 stride 才把帧间基线拉大到暴露漂移。

**④ 动态场景通过「把静态模型拿去测动态数据」来做零样本探针。** 论文明说对 MonST3R/Geo4D 这类动态设计的模型和静态模型**一视同仁地**在 Bonn / TUM-Dyn / PointOdyssey / Sintel 上测，目的是 "assess their zero-shot generalization to real-world dynamics"。之前的惯例是「静态方法只在静态集上报、动态方法只在少量动态集上报」，这种惯例让两类方法永不相遇。**打破它才能回答「专门为动态设计是否真的必要」**——结果颇具讽刺：VGGT（完全静态设计）在 6 个视频深度数据集上全部第一，包括动态的 Bonn 与 PointOdyssey。

**⑤ 域偏移做成阶梯而非二分，才定位得出失效阈值。** 六档（in-dist → 长序列 → 街景 → 室内外混合 → 无人机 → 空地配对）不是随意排列，而是**逐级加大相对训练分布的距离**。设计上的收益是：如果只测 in-dist 与「最难的」，只能得到「难的做不好」；而阶梯能给出**在哪一级开始塌**。实测的答案反直觉——航拍（4 级偏移）居然没塌，空地配对（5 级）才塌。论文因此得出 Takeaway ②：失效不是因为「域偏移大」这个抽象量，而是因为**训练数据里恰好完全没有这类视角关系**（并引 AerialMegaDepth 证明：加了空地配对数据后 DUSt3R 变体的 RRA@5 从 5.50 跳到 55.96，十倍）。这是把「泛化」归因到具体数据缺口而非模型能力的一个漂亮论证。

**⑥ ULTRRA 不给 ATE，是一次诚实的协议让步。** 空地两条轨迹在**各自独立的坐标系**里重建，即使有 RTK-GPS 标定也没有共享参考系，单一 Sim(3) 对齐在数学上不成立，因此 ATE 不适用。论文选择**只报 RPE 并在附录补 RRA@ $\tau$ / RTA@ $\tau$**（相对旋转/平移误差低于阈值的相机对百分比）。这处理得比硬报一个无意义的 ATE 要正确得多，也说明作者对「对齐前提」这件事是清楚的。

**⑦ NVS 强制 2 视角，是被最弱的参与者拉平的。** 原因写在协议里：NoPoSplat 不支持多视角输入，所以**所有方法都降到 2 视角**以保证一致。这是 benchmark 设计里的经典权衡——公平性 vs 上限。代价是 FLARE 这类支持多视角的方法被人为削弱，**它在这张表里的排名不能代表其真实能力**。

**⑧ 效率单独设任务并扫视角数，才把「可扩展性」与「快慢」分开。** 只报单点延迟会掩盖增长曲线的形状。扫 2→128（图到 256）视角、固定单张 80GB A100、10 次取平均，测出来的是**斜率**：GA 类方法的时间随视角数超线性增长并撞 OOM，OR 类近线性且显存几乎平坦。**这一格测的是架构的渐进复杂度，不是实现优化水平**——这也是它的结论比任何单点数字都更耐用的原因。

**设计判断的整体逻辑**，我的总结是：论文在每一格里都刻意让**某一个前提失效**（重叠失效→稀疏、连续性失效→大 stride、静态失效→动态数据、坐标系共享失效→ULTRRA、视角数上界失效→效率扫描），然后看哪些方法依赖那个前提。这比「多找几个数据集平均一下」的做法信息量高一个量级，也是我认为本仓库后续要自建评测时应当照抄的方法论。

**我认为设计上仍有缺口**（这部分是我的判断，不是论文声明）：没有一档专门测**闭环/重访**（同一地点隔很久再回来），而这是长序列 GFM 最典型的失效场景；没有测**输入退化**（运动模糊、曝光变化、压缩伪影）——ADT 带模糊但混在 egocentric 档里，无法单独归因；也没有测**视角数敏感性**（同一场景从 2 张加到 50 张，精度曲线如何变化），只在效率一节扫了视角数但没同步测精度。

### 2.3 指标定义公式

> 论文只给了各指标的**文字定义**（"the mean distance from predicted points to the ground truth" 等），没有写出公式。下面的 LaTeX 是我按论文文字与该指标的标准定义还原的，**符号是我引入的**；凡论文未指明的实现细节（如有效掩码、法向估计方式）我都标注出来。

#### 深度指标（任务 3.1 / 3.2）

**AbsRel（Absolute Relative Error）**，论文定义为「模型输出与真值之间的平均相对误差」：

$$\mathrm{AbsRel}=\frac{1}{|\mathcal{M}|}\sum_{p\in\mathcal{M}}\frac{\bigl|\hat{d}(p)-d^{*}(p)\bigr|}{d^{*}(p)}$$

- 符号： $\hat d(p)$ 是像素 $p$ 上**对齐后**的预测深度， $d^{*}(p)$ 是真值深度， $\mathcal{M}$ 是真值有效的像素集合， $|\mathcal{M}|$ 为其像素数。
- **敏感于**：中近距离的相对偏差；由于分母是 $d^{*}$ ，同样的绝对误差在近处被放大、远处被压缩，所以它本质是一个**近处加权**指标。
- **不敏感于**：全局尺度（已被对齐消除）；单个极远点的绝对误差（被大分母稀释）。
- **陷阱**：它对**离群值不鲁棒**——少量深度接近 0 的真值像素会让分母爆掉，单帧就能污染整段均值。论文报的 MASt3R metric 档 AbsRel 高达 84.904（即 8490%）应当就是这类效应叠加尺度完全错位的结果。另外注意论文表格里 Tab. 2 的 AbsRel 是**百分数**（2.741 表示 2.741%），Tab. 3 是**小数**（0.174 表示 17.4%），**两张表的量纲不一致**，混读会差 100 倍。

**Inlier Ratio $\delta<\tau$ （内点率）**：

$$\delta<\tau \;=\; \frac{100}{|\mathcal{M}|}\Bigl\lvert\Bigl\{\,p\in\mathcal{M}\;:\;\max\Bigl(\tfrac{\hat{d}(p)}{d^{*}(p)},\;\tfrac{d^{*}(p)}{\hat{d}(p)}\Bigr)<\tau\Bigr\}\Bigr\rvert$$

- 符号： $\tau$ 是阈值，取 $\max(\cdot,\cdot)$ 使指标对高估/低估**对称**；结果以百分比报告。
- **两个任务用了不同阈值，这是有意的**：稀疏视角深度用 $\tau=1.03$ （论文原话「3% 相对误差以内的像素百分比」），视频深度用 $\tau=1.25$ 。 $1.03$ 是极严格的阈值（常规深度估计文献用 1.25），选它的效果是**把稀疏视角这一格变成高分辨率的区分器**——在 1.25 下大家可能都是 90+ 分不出高下，在 1.03 下 VGGT 94.305 与 CUT3R 47.421 差出两倍。
- **敏感于**：误差分布的**主体**位置。
- **不敏感于**：尾部严重程度——一个像素错 3.01% 和错 300% 在这个指标里**同等计为失败**。所以 AbsRel 与 $\delta$ 必须一起读：AbsRel 差而 $\delta$ 好 = 少量极端离群；AbsRel 好而 $\delta$ 差 = 普遍性小偏差。
- $\tau=1.03$ 下 $\delta$ **恒为 0.000** 是 metric 档 MASt3R/CUT3R 的实际情况，意味着「几乎没有任何一个像素落进 3% 误差内」——这是尺度整体错位的签名，而非精度问题。

#### 点云重建指标（任务 3.4）

**Accuracy（Acc）**，论文定义「预测点到真值的平均距离」：

$$\mathrm{Acc}=\frac{1}{|\hat{P}|}\sum_{\hat{\mathbf{x}}\in\hat{P}}\min_{\mathbf{x}^{*}\in P^{*}}\bigl\lVert\hat{\mathbf{x}}-\mathbf{x}^{*}\bigr\rVert_{2}$$

**Completeness（Comp）**，论文定义「真值到预测表面的平均距离」：

$$\mathrm{Comp}=\frac{1}{|P^{*}|}\sum_{\mathbf{x}^{*}\in P^{*}}\min_{\hat{\mathbf{x}}\in\hat{P}}\bigl\lVert\mathbf{x}^{*}-\hat{\mathbf{x}}\bigr\rVert_{2}$$

- 符号： $\hat P$ 是**经 Umeyama 对齐后**的预测点云， $P^{*}$ 是真值点云；两者构成经典的双向 Chamfer 分解。单位是场景的物理单位（米），所以 DTU（物体尺度）的 1.731 与 7-Scenes（房间尺度）的 0.146 **不可跨数据集比较**。
- **Acc 敏感于**：伪点、飞点、离群结构（预测了不存在的东西）。**不敏感于**：漏掉整块区域——没预测的地方不产生 Acc 惩罚。
- **Comp 敏感于**：漏检、空洞、覆盖不足。**不敏感于**：多预测的垃圾点。
- **所以必须成对读**。一个有意思的签名是 Spann3R 在稠密档的 DTU：Acc 6.505 但 Comp 3.110（相差 2 倍），说明它**多预测了大量离谱的点**而覆盖尚可；反之若 Comp $\gg$ Acc 则是保守但残缺。
- **陷阱**：这两个指标都在 Umeyama 对齐后计算，所以**它们混合了「几何形状对不对」与「相似变换能否把它拉正」两件事**。一个形状完美但存在非均匀畸变的重建，Umeyama 拉不正，会被记成几何差。

**Normal Consistency（NC）**，论文定义「预测与真值表面法向的平均余弦相似度」：

$$\mathrm{NC}=\frac{1}{2}\Bigl(\frac{1}{|\hat{P}|}\sum_{\hat{\mathbf{x}}\in\hat{P}}\bigl\lvert\langle \hat{\mathbf{n}}(\hat{\mathbf{x}}),\,\mathbf{n}^{*}(\mathrm{nn}(\hat{\mathbf{x}}))\rangle\bigr\rvert+\frac{1}{|P^{*}|}\sum_{\mathbf{x}^{*}\in P^{*}}\bigl\lvert\langle \mathbf{n}^{*}(\mathbf{x}^{*}),\,\hat{\mathbf{n}}(\mathrm{nn}(\mathbf{x}^{*}))\rangle\bigr\rvert\Bigr)$$

- 符号： $\hat{\mathbf{n}},\mathbf{n}^{*}$ 是预测/真值表面法向， $\mathrm{nn}(\cdot)$ 取另一点云中的最近邻，取绝对值消除法向朝向歧义。**论文没有说明它用的是单向还是对称形式、也没说法向如何估计（局部 PCA 的邻域半径未给）**，上式是我按常见实现写的对称版本，属于我的还原而非论文原文。
- **敏感于**：表面的**局部平滑性与朝向正确性**——噪声抖动、阶梯状伪影会显著降 NC。
- **不敏感于**：整体位置偏移与低频形变（法向是微分量，平移不改变它）。
- 因此 NC 与 Acc/Comp 是互补的：**Acc/Comp 测位置、NC 测形状质量**。实测里能看到分离案例——FLARE 在 DTU 极稀疏档 Acc 3.406 好于 CUT3R 6.885，但 NC 0.491 远差于 CUT3R 0.727，说明 FLARE 点位大致对而表面很糙。

#### 位姿指标（任务 3.3）

论文报三个，均在 **Sim(3) Umeyama 对齐后**计算。设对齐后的预测轨迹为 $\{\hat{\mathbf{T}}\_i\}$ 、真值为 $\{\mathbf{T}^{*}\_i\}$ ，其中 $\mathbf{T}=[\mathbf{R}\,|\,\mathbf{t}]\in SE(3)$ 。

**ATE（Absolute Translation Error）**，全局轨迹的 RMSE：

$$\mathrm{ATE}=\sqrt{\frac{1}{N}\sum_{i=1}^{N}\bigl\lVert\hat{\mathbf{t}}_{i}-\mathbf{t}^{*}_{i}\bigr\rVert_{2}^{2}}$$

- **敏感于**：累积漂移与低频弯曲——轨迹整体走偏时数值迅速变大。
- **不敏感于**：高频抖动（会被 Sim(3) 部分吸收）；旋转误差（完全不进入这个式子）。
- **关键前提**：Sim(3) 里含尺度自由度，所以 ATE **不惩罚整体尺度错误**。这也是为什么 Tab. 4 能把 metric 与 normalized 方法放进同一张表——尺度差异已被对齐吃掉。

**RPE-trans / RPE-rot（Relative Pose Error）**，相邻帧相对运动的误差：

$$\Delta\hat{\mathbf{T}}_{i}=\hat{\mathbf{T}}_{i}^{-1}\hat{\mathbf{T}}_{i+1},\qquad \Delta\mathbf{T}^{*}_{i}=\bigl(\mathbf{T}^{*}_{i}\bigr)^{-1}\mathbf{T}^{*}_{i+1},\qquad \mathbf{E}_{i}=\bigl(\Delta\mathbf{T}^{*}_{i}\bigr)^{-1}\Delta\hat{\mathbf{T}}_{i}$$

$$\mathrm{RPE\text{-}trans}=\frac{1}{N-1}\sum_{i}\bigl\lVert\mathbf{t}(\mathbf{E}_{i})\bigr\rVert_{2},\qquad \mathrm{RPE\text{-}rot}=\frac{1}{N-1}\sum_{i}\arccos\Bigl(\frac{\mathrm{tr}\bigl(\mathbf{R}(\mathbf{E}_{i})\bigr)-1}{2}\Bigr)$$

- 符号： $\mathbf{E}_i$ 是第 $i$ 步的相对位姿残差， $\mathbf{t}(\cdot)$ / $\mathbf{R}(\cdot)$ 取其平移/旋转分量；RPE-rot 用旋转矩阵的迹反解测地角，单位为度。
- **敏感于**：逐步的局部运动估计质量（帧间抖动、局部尺度不一致）。
- **不敏感于**：长程累积漂移——只要每一步都错得一致，RPE 可以很小而 ATE 很大。
- **所以 ATE 与 RPE 的组合是诊断性的**：RPE 小 + ATE 大 = 平滑但持续漂移（典型的里程计行为）；RPE 大 + ATE 小 = 抖动但不跑偏。Tab. 4 里 KITTI Odometry 的签名很清楚——DUSt3R 的 ATE 2.935 极大而 RPE-rot 仅 2.832，正是「方向估计还行但轨迹整体偏掉」的漂移模式。
- **论文未说明的细节**：RPE 的**步长**（相邻帧还是固定间隔 $\Delta$ ）、是否只用相邻对、以及是取 RMSE 还是均值都没写。这三处不同会让数值差数倍，是我列为「不可与他篇混用」的主要理由之一。

**RRA@ $\tau$ / RTA@ $\tau$ （仅 ULTRRA 用）**：相对旋转/平移误差低于阈值 $\tau$ 的相机对百分比。

$$\mathrm{RRA@}\tau=\frac{100}{|\mathcal{P}|}\bigl\lvert\{(i,j)\in\mathcal{P}: e^{\mathrm{rot}}_{ij}<\tau\}\bigr\rvert,\qquad \mathrm{RTA@}\tau=\frac{100}{|\mathcal{P}|}\bigl\lvert\{(i,j)\in\mathcal{P}: e^{\mathrm{trans}}_{ij}<\tau\}\bigr\rvert$$

- 符号： $\mathcal{P}$ 是相机对集合， $e^{\mathrm{rot}}\_{ij}$ / $e^{\mathrm{trans}}\_{ij}$ 是该对的相对旋转/平移误差， $\tau\in\{5^\circ,10^\circ,15^\circ\}$ 。
- 用它替代 ATE 的理由：**成对指标不需要全局共享坐标系**，绕开了空地轨迹无公共参考系的问题。**敏感于**：成功/失败的比例。**不敏感于**：失败案例有多糟——一个错 16° 与错 160° 在 RRA@15 里同等。

#### NVS 指标（任务 3.5）

PSNR / SSIM / LPIPS 三件套，论文只引文献未给公式。要点是**三者敏感面不同**：PSNR 是逐像素 MSE 的对数，对**几何微小错位极其敏感**（错一个像素就掉分），这正是论文观察到 DTU 上所有方法 PSNR 都低（17.01–17.91）的原因——附录 D.2 明确归因为「测试时位姿优化未能与真值完美对齐」，即**掉分主要来自位姿而非渲染质量**。LPIPS 用深度特征、对轻微错位更宽容，所以在错位场景下 LPIPS 的排序比 PSNR 更可信。

### 2.4 评测协议细节

> 这是本篇最有价值的部分，也是唯一「即使代码不发布也仍然有用」的部分。下面按对齐 / 输入 / 效率 / 随机性四组整理，全部来自正文 3.x 与附录 B。

#### (a) 对齐方式：三种，逐任务不同——这是跨论文数字不可比的**首要**原因

| 任务 | 对齐方式 | 粒度 | 论文原文依据 |
|---|---|---|---|
| 3.1 稀疏视角深度 | **per-view median scaling**（预测与真值中值之比） | **逐视图** | "we apply per-view median alignment, using the ratio between predicted and ground-truth median depths" |
| 3.2 视频深度 | **scale-and-shift**（仿射对齐） | **逐序列（单一全局 scale + shift）** | "we follow MonST3R and compute a single global scale and shift per video sequence—rather than per frame" |
| 3.3 位姿 | **Sim(3) Umeyama** | 整条轨迹 | "computed after applying Sim(3) Umeyama alignment between predicted and ground-truth trajectories" |
| 3.4 3D 重建 | **Umeyama** | 整个点云 | "Predicted point clouds are aligned to ground truth using the Umeyama algorithm" |
| 3.5 NVS | **测试时位姿优化**（光度损失 PSNR+LPIPS） | 逐目标视角 | 见下文 (a4) |

四点必须留意：

- **(a1) 3.1 用 scale-only、3.2 用 scale-and-shift，这两个不是同一件事。** scale-only 只允许 $\hat d \mapsto s\hat d$ ；scale-and-shift 允许 $\hat d \mapsto s\hat d + b$ ，**多一个自由度**，因此**系统性地给出更好看的数字**。所以同一模型在稀疏深度表与视频深度表上的 AbsRel 不可横向比较，即使数据集相同（KITTI 同时出现在两个任务里！Tab. 2 的 KITTI AbsRel 9.113%（DUSt3R）与 Tab. 3 的 KITTI AbsRel 0.124（=12.4%）看起来接近，但一个是 scale-only 逐视图、一个是 scale-shift 逐序列，**纯属巧合，不是一致性证据**）。
- **(a2) 3.2 刻意选「逐序列」而非「逐帧」对齐，理由是保护时序一致性的可测性。** 论文原话：逐序列对齐 "ensures that temporal consistency is not biased by framewise normalization"。这是正确的设计——如果每帧各自对齐，一个帧间尺度乱跳的方法会被硬拉齐、其时序不一致性被完全掩盖。**代价是这个协议对整段视频里的尺度漂移极其严苛**，也解释了为什么某些方法在视频深度上远差于其自报数字。
- **(a3) Sim(3) 含尺度，所以位姿表里 metric 与 normalized 方法可以同表。** 反过来说，**位姿表完全测不出 metric scale 能力**——CUT3R 的 metric 优势在 Tab. 4 里不产生任何加分。
- **(a4) NVS 的对齐是「优化」而非「解析求解」，这引入了协议自身的误差。** 原始情况是：LSM 与 Splatt3R 用「预测与真值 pointmap 的相对尺度」去 rescale 真值位姿，NoPoSplat 与 FLARE 用光度损失优化测试时位姿。但**因为不是所有数据集都有真值深度**，论文最终**对所有方法统一采用测试时位姿优化**。这意味着 NVS 的分数里混入了一个优化过程的收敛质量——附录 D.2 自己承认 DTU 上「优化后的位姿仍未能与真值完美对齐」，并把 LSM 全面偏低归因为「位姿优化不稳定」。**所以 NVS 表衡量的是「渲染质量 + 位姿优化可优化性」的复合量**，不是纯渲染质量。

#### (b) 关键的非对称设置：内参/位姿给不给

这一条论文分散在各节，容易漏读，但影响极大：

| 任务 | 真值内参 | 真值位姿 | 论文依据 |
|---|---|---|---|
| 3.1 稀疏视角深度 | **给** | **给** | "To isolate geometry quality from camera estimation errors, we use ground-truth camera intrinsics and poses for all models" |
| 3.2 视频深度 | **不给** | **不给** | "Models do not have access to camera intrinsics or ground-truth poses during inference" |
| 3.3 位姿 | 不给 | 不给（就是被测对象） | — |
| 3.4 3D 重建 | **不给** | **不给** | "All models are evaluated without access to ground-truth camera parameters during inference" |
| 3.5 NVS | 不给（pose-free 方法） | 不给 | "these models are all pose-free ... without requiring ground-truth camera intrinsics or extrinsics" |

**3.1 是唯一给真值相机参数的任务，设计意图是把几何质量从相机估计误差中隔离出来**。这是一个合理的消融式设计，但后果是：**3.1 的数字比 3.2 的「更宽松」（有相机先验）同时又比 3.2「更严格」（对齐自由度更少）**，两个方向抵消不清。我的结论是这两张深度表**只能各自内部横向读**。

#### (c) 输入分辨率与帧数

- **分辨率策略是「输入随模型、输出统一」**：论文明确保留每个模型的 **native 输入分辨率**（VGGT 要求长宽被 14 整除，DUSt3R/MASt3R 用 512×384，Spann3R 用 224×224），理由是 "To preserve each model's intended behavior"。但**输出统一到 512×384**，唯一例外是稀疏视角深度任务用**原始分辨率**（且「所有预测在评测前上采样到全分辨率」）。NVS 全部在 **256×256** 下评测。
- **这个策略的代价必须说清楚**：Spann3R 只吃 224×224，其输出被上采样到 512×384 参与比较，**分辨率劣势被计入其成绩**。论文选择「尊重原生设置」而非「统一输入」，等于把「模型愿不愿意支持高分辨率」也算作被测能力的一部分。这是可辩护的设计（部署时确实如此），但**它意味着分辨率与算法质量在成绩里不可分离**。
- **帧采样全部固定 stride，逐数据集写死（附录 Tab. S1）**，这是本篇最实用的可复现资产：

| 任务 | 数据集 | 场景数 | 采样规则 |
|---|---|---|---|
| 稀疏深度 | DTU / ScanNet / KITTI / ETH3D / T&T | 110 / 200 / 93 / 104 / 69 | 遵循 **RobustMVD** 协议 |
| 视频深度 | Bonn | 5 | 取第 30–140 帧，stride=2 |
| | TUM Dynamics | 8 | stride=30 |
| | KITTI | 13 | 前 110 帧，stride=2 |
| | PointOdyssey val | 15 | 前 110 帧，stride=2 |
| | Syndrone | 8 | 前 100 帧，stride=2 |
| | Sintel | 14 | **全部帧** |
| 位姿 | CO3Dv2 / RealEstate10K / ACID | 2511 / 1611 / 1500 | **随机选 10 帧** |
| | ScanNet-eval | 89 | 前 1200 帧，stride=30 |
| | Bonn / TUM-Dyn / KITTI-Odom / Sintel / ADT / Syndrone | 5 / 8 / 11 / 14 / 8 / 8 | 同上各自规则；ADT stride=10 |
| | ULTRRA | 4 | 按 **AerialMegaDepth** 方式构造图像对 |
| 重建（极稀疏） | DTU / 7-Scenes / NRGBD / ScanNet / TUM-RGBD | 22 / 18 / 9 / 20 / 11 | stride = **16 / 200 / 500 / 300 / 300** |
| 重建（稠密） | 同上 | 同上 | stride = **5 / 30 / 40 / 30 / 30** |
| NVS | DTU / RE10K / ScanNet++ / ACID | 16 / 34 / 50 / 11 | 遵循 **NoPoSplat** 协议 |

- **场景数差异巨大（4 到 2511），但论文报的是「场景级平均」**。ULTRRA 只有 4 个场景、NRGBD 只有 9 个，这些格子的**统计不确定性远高于** CO3Dv2 的 2511 个场景，而论文**没有报任何置信区间或方差**。这是我认为最需要打折的地方：小样本格子的排名波动可能大于方法间真实差距。
- **扩散模型的帧数被特殊处理**：Geo4D 固定需要 16 帧，序列不足时**重复最后一帧补齐**；Aether 用其默认的**一次性输出 41 帧**。论文说「后续所有实验沿用同一设置」。这个 padding **是一处真实的偏差源**——重复帧会让时序一致性指标虚高（重复帧之间当然一致），也会污染位姿评测（重复帧的相对运动为零）。这一点论文没有讨论。
- **ULTRRA 上扩散模型直接标 ✗ 退出**，理由是它们需要固定长度输入（16/41 帧），与 ULTRRA 的成对视角设置不兼容。

#### (d) 效率口径

- 硬件：**单张 80GB NVIDIA A100**，所有模型同硬件。
- 视角数：**从 2 扫到 128**（正文口径）；效率图的横轴实际画到 **256**，且正文 4.4 节引用「处理 256 视角仍需数十秒」。
- 指标：**单场景推理时间（秒）** 与 **峰值 GPU 显存（GB）**，**均为 10 次运行的平均**。
- **口径中未说明的**：是否包含模型加载与数据 IO、是否 warm-up、是否含 GA 优化的收敛时间上限（GA 是迭代优化，超时策略未写）、精度模式（fp32 / bf16 / autocast）、batch size。**这几项都能让延迟数字差数倍**，是效率数字不可与他篇混用的原因。

![推理时间（左）与峰值显存（右）随输入视角数变化，单张 A100。纵轴对数刻度。需全局对齐的 DUSt3R / MASt3R / MonST3R 在 32–128 视角区间即攀升至 $10^2$ – $10^3$ 秒并 OOM 退出，而 Spann3R / CUT3R（在线注册）与 VGGT / Fast3R（前馈）在 256 视角仍维持 $10^1$ 秒量级；显存侧 Spann3R 几乎平坦（来源：arXiv 2506.01933v3, Fig. 2）](../../assets/3d-reconstruction/2025-e3d-bench/efficiency.png)

从图上能读出正文没写的细节：**误差棒只在小视角数处明显**（2–4 视角时 DUSt3R/MASt3R/Fast3R 的时间方差很大），说明 10 次平均在小规模下仍不稳定，很可能是启动开销占比高；大视角数处方差收窄。另外**各方法的 OOM 退出点不同**（DUSt3R 在 32 视角、MASt3R 与 MonST3R 在 128、Easi3R 在 128 前后），这些断点是比曲线斜率更硬的可部署性信息。

#### (e) 随机性处理——协议里最薄弱的一环

论文对随机性的处理**只有两处**：

1. **效率数字取 10 次平均**（唯一明确的重复实验）。
2. **视角选择偏差**用 RobustMVD 的 **quasi-optimal source view** 策略控制（3.1 节），并给了一个 fallback：「若全局对齐在 quasi-optimal 视角下不收敛，则退回使用最近邻视角以保证评测连续性」。

其余全部缺失，我逐条列出因为这些直接决定数字能否复现：

- **随机种子未提及**。而 CO3Dv2 / RealEstate10K / ACID 三个数据集（合计 5622 个场景）用的是「**随机选 10 帧**」——没有种子就**无法复现同一帧集合**。这是本篇最大的可复现性缺口。
- **扩散模型的采样随机性未处理**。Aether / Geo4D / GeometryCrafter 是迭代去噪，**每次运行输出不同**，论文既没说固定种子也没说多次平均。所以扩散模型那几行数字**原则上是单次抽样的结果**。
- **GA 优化的随机初始化未提及**。DUSt3R/MASt3R 的全局对齐是非凸优化，初始化影响结果。
- **无方差 / 置信区间 / 多次运行**（效率除外）。所有效果数字都是单次。
- **有一处「按需关闭模块」的处理需要警惕**：MonST3R 的 flow loss 在静态数据集上偶发产生 NaN，论文的处理是**直接禁用 flow loss 模块**（"we disable the flow loss module to maintain evaluation integrity"）。这是可理解的工程妥协，但它意味着 **Tab. 2 里的 MonST3R 与其原论文里的 MonST3R 不是同一个配置**，其偏低成绩有一部分来自被削弱的推理流程。

**我的判断**：对齐、采样、分辨率这三块协议写得足够细，具备被别人照抄的价值；**随机性这块基本没做**，加上代码未发布，导致这篇的具体数字**在统计意义上不可复现**。这两件事的组合决定了本篇的正确用法——**抄协议，不抄数字**。

<!--SECTION:3-->

## 3. 主要贡献

1. **首个覆盖 GFM 全谱的统一横评**：16 个模型 × 5 类任务 × 16 个数据集，跨 feed-forward ViT 与 diffusion 两大架构族，且把三种多视角处理方式（GA / OR / FF）放在同一张表里比较。此前没有任何工作让这些方法在同一协议下相遇。
2. **把「泛化」做成可测的六档阶梯**（in-dist → 长序列 → 街景 → 室内外 → 无人机 → 空地配对），并用它定位出失效阈值。这个分档设计的价值高于任何单个数字——它把定性形容词换成了定量格子，并支撑起 Takeaway ②（失效源于具体数据缺口，而非抽象的「域偏移大」）。
3. **逐任务钉死对齐口径与帧采样规则**（附录 B + Tab. S1）。这是唯一「代码不发布也仍可用」的资产：任何人要重建同口径评测，这套规则可以直接照抄。同时它反向解释了为什么各方法自报数字互不可比。
4. **把效率提升为一等公民并做成随视角数变化的曲线**，从而区分出「快」与「可扩展」。结论（GA 慢且早 OOM，OR 最省，无一够实时）是本篇最耐用的部分，因为它测的是渐进复杂度而非实现细节。
5. **四条对方法设计者有指导性的 Takeaway**：① 难任务应分解为子问题；② 数据多样性与 metric 标注是泛化的瓶颈；③ ViT 与 diffusion 无绝对优劣，但**强 2D backbone（如 DINO）显著提升 3D 表现**；④ 效率与精度同等关键。其中 ③ 的证据链最完整（Fast3R vs VGGT 架构相似、backbone 不同、成绩悬殊）。
6. **一个未兑现的贡献**：论文两次承诺公开全部代码、评测脚本与处理后数据（"All code, evaluation scripts, and processed data will be publicly released"），实际未发布（见第 7 节）。这条我列在这里是因为它**本应是本篇最大的贡献**——一个 benchmark 的核心产出就是可执行的评测工具链。

<!--SECTION:4-->

## 4. 实验与结果

| 维度 | 内容 |
|---|---|
| 被测方法 | 16 个 GFM（DUSt3R / MASt3R / LSM / MonST3R / NoPoSplat / Align3R / Splatt3R / Easi3R / Spann3R / CUT3R / Aether / Geo4D / GeometryCrafter / Fast3R / VGGT / FLARE），各表实际参与数不同 |
| 专用 baseline | RobustMVD（稀疏深度）；DepthAnyVideo / VideoDepthAnything / DepthCrafter / Marigold（视频深度）；AerialMegaDepth 微调版 DUSt3R/MASt3R（ULTRRA） |
| 数据集 | 16 个，见 2.1 |
| 指标 | AbsRel, $\delta<1.03$ , $\delta<1.25$ , ATE, RPE-trans, RPE-rot, RRA@ $\tau$ , RTA@ $\tau$ , Acc, Comp, NC, PSNR, SSIM, LPIPS, 推理时间, 峰值显存 |
| 硬件 | 单张 80GB A100（效率测量） |
| 未提供 | 方差 / 置信区间 / 多次运行（效率除外）、随机种子、消融实验 |

### 4.1 榜单结果解读 + 与各方法自报数字的差异

#### 谁在哪类任务上强

**VGGT 是唯一跨任务一致领先的方法**，而且领先幅度不小：

- **视频深度**：6 个数据集 **全部第一**（AbsRel 0.056/0.068/0.051/0.026/0.075/0.242），其中 PointOdyssey 的 0.026 与第二名 Geo4D 的 0.082 差三倍。
- **稀疏视角深度**：DTU AbsRel 1.085 / $\delta<1.03$ 94.305，第二名 MASt3R 是 3.343/68.301——**在 3% 严阈值下差距被放大到近 1.4 倍内点率**。
- **3D 重建**：稠密档 4/5 个数据集第一（TUM-RGBD Acc 0.065 vs 第二名 MASt3R 0.209，**3 倍差距**），极稀疏档 ScanNet Acc 0.063 vs CUT3R 0.260（**4 倍**）。
- **位姿**：长序列档与无人机档最好（ScanNet ATE 0.070、TUM-Dyn ATE 0.015 是全表最低）。

但**VGGT 也有明确的失效格子**，这些比它的胜利更有信息量：

- **ACID（真实航拍）ATE 0.280，是全表倒数**——CUT3R 0.062、Easi3R 0.109、Spann3R 0.108 都远好于它。同一个 VGGT 在合成航拍 Syndrone 上 ATE 0.206 是最好的。**合成航拍强、真实航拍弱**，这个反差指向 VGGT 训练集里合成数据占比高。
- **ULTRRA（空地）RRA@5 仅 6.73**，被 Spann3R（9.79）反超；RTA@5 只有 1.53，是所有非微调方法里最差之一。
- **KITTI 稀疏视角深度 AbsRel 9.436**，几乎与 DUSt3R（9.113）持平且不如 MASt3R 在该列的表现——**街景是所有 GFM 的共同短板**，VGGT 也没能例外。

**失效模式的规律，我总结出四条**：

1. **「深度好而重建差」= 局部几何对、全局装配错**。MonST3R 是标本：视频深度 Bonn 0.061（第三档水平）却在 DTU 重建 Acc 20.145（极稀疏）/ 14.455（稠密），比 VGGT 差 7 倍。因为两个任务用同一次前向输出，唯一差别就是是否要求全局一致，所以这个签名**直接指向坐标系装配环节**。Align3R、Easi3R 属同类（论文说「MonST3R 作为该组代表」）。
2. **「metric 档全线归零」= 尺度头完全失配，而非精度不足**。MASt3R 与 CUT3R 在稀疏视角 metric 档的 $\delta<1.03$ **全部为 0.000**，AbsRel 84.904–99.069。更值得注意的是：**两者在该表的五个数据集上数字几乎完全相同**（84.904 / 93.584 / 99.069 / 97.021~97.022 / 98.234），这种一致性不太可能是巧合——我倾向认为它反映的是**评测端的某种共同处理**（例如两者的 metric 输出都被以同一方式解释或都退化为某个默认尺度），而不是两个模型独立地犯了同样量级的错。**论文对此没有任何解释，这是我在本篇里最不放心的一处数字。**
3. **「长序列旋转误差上升」= 累积漂移**。论文明确观察 GFM 在 ScanNet-eval / ADT / TUM-Dyn 上旋转误差升高。表里最极端的是 Fast3R 在 ScanNet 的 RPE-rot **26.286**，MonST3R 12.947、Geo4D 10.486、Align3R 9.487，而 VGGT 1.249。这一格几乎是后来相对位姿参数化路线（[R³](2026-r3.md)、[π³](2026-pi3.md)）的问题陈述。
4. **「街景高 ATE」= 前向运动下的尺度/深度歧义**。KITTI Odometry 一列所有方法的 ATE 都异常大（Fast3R 22.109、Spann3R 15.848、DUSt3R 2.935），而同一批方法的 RPE-rot 却不算差。前向平移运动本身基线小、深度歧义大，这是驾驶场景的固有难点。

#### 与各方法自报数字的差异——这一段决定本仓库能否引用它

**这是本篇对本仓库最重要的部分**。E3D-Bench 的数字与各方法原论文的数字**系统性地不一致**，我把已核实的证据与可归因的原因分开列。

**已核实的证据（不是我的推测）**：

- **GitHub issue #2 由 Video Depth Anything 的作者本人提出**（用户 `guohengkai`，2025-06-09），标题 "The results of Video Depth Anything are strange"，正文明确说 "the evaluation results of VDA are inconsistent with those in our paper"，并附上双方表格截图、主动提供官方评测代码链接（`Video-Depth-Anything/tree/main/benchmark`）与协助修复的意愿。**官方至今无回复**。
- 表格里 VideoDepthAnything 的 **TUM-Dyn 一行数值本身自相矛盾**：AbsRel **1.101**（即 110% 相对误差）却 $\delta<1.25$ = **89.0**。这两个数字在数学上难以共存——110% 的平均相对误差意味着预测普遍差了一倍以上，不可能有 89% 的像素落在 25% 误差内，除非存在**极少数极端离群像素把 AbsRel 拉爆**。同一行 Sintel 也是 AbsRel 1.691 / $\delta<1.25$ 45.4。这强烈提示**该 baseline 的评测存在处理问题**，与 issue #2 的指控方向一致。

**可归因的原因（按可信度排序）**：

| 差异来源 | 具体机制 | 影响方向与量级 |
|---|---|---|
| **对齐口径不同** | 视频深度用**逐序列**单一 scale+shift；多数原论文用**逐帧**对齐 | 逐序列**严格得多**，会让所有方法的数字变差，尤其惩罚帧间尺度漂移。这是最可能的主因 |
| **有效像素/深度范围截断不同** | 论文未说明深度上下限截断、天空掩码、稀疏 LiDAR 真值的插值处理 | 在 KITTI 这类有大片无效真值的数据上可轻易造成数倍差异 |
| **帧采样子集不同** | 各原论文用自己的 split；本篇统一为固定 stride（如 TUM-Dyn stride=30、Bonn 第 30–140 帧） | 换子集即换难度，无固定方向 |
| **分辨率不同** | 输入用各模型 native、输出统一 512×384（NVS 用 256×256） | 对低分辨率模型（Spann3R 224×224）不利 |
| **推理置被改动** | MonST3R 的 **flow loss 被禁用**（NaN 规避）；Geo4D **重复末帧补到 16 帧**；Aether 固定输出 41 帧 | 这三处都会让对应方法的数字**低于**其原论文配置 |
| **随机帧选择无种子** | CO3Dv2 / RE10K / ACID「随机选 10 帧」，无种子 | 无法复现同一子集，本身即不可比 |
| **扩散模型采样随机性未控制** | 未提种子、未多次平均 | 单次抽样结果，方差未知 |

**对本仓库的操作性结论（重要）**：

- **不要把 E3D-Bench 的数字与本仓库其他论文分析里的自报数字放进同一张对比表**。例如本仓库 [VGGT](2025-vggt.md)、[CUT3R](2025-cut3r.md)、[Fast3R](2025-fast3r.md) 各自的分析里记录的 Sintel / ScanNet 数字与本篇的**协议不同**，混用会产生虚假结论。
- **E3D-Bench 内部横向比较是可用的**（同一表格内同协议同数据集），这是它唯一可安全引用的层次。
- **跨表也不可比**：稀疏深度表（scale-only、给真值相机）与视频深度表（scale-shift、不给相机）即使数据集同名（KITTI 两处都有）也不可比。
- 引用时**必须标注「E3D-Bench 口径」**，就像引用 DUSt3R 数字时要标注是否用了 GA。

#### 论文自己给出的四条高层结论

1. **任务难度阶梯是真实的**：成对视角推理优于真多视角；单属（深度/位姿）优于完整 3D 重建；相对量优于绝对（metric）量。论文的解释是「多视角需要全局融合几何线索，本质更难」，并用「VGGT 用了含合成数据的大数据集所以在稠密多视角上反超」来论证**数据规模是跨越这一难度的手段**。
2. **域泛化的失效有具体原因**：常见 OOD（航拍、街景、egocentric）表现尚可，极端情形（大高度差、宽基线空地对）崩塌，原因是训练数据里没有这类样本。**AerialMegaDepth 微调后 DUSt3R 的 RRA@5 从 5.50 升到 55.96（十倍）**是这条结论最硬的证据。
3. **架构无绝对优劣，但 2D backbone 很关键**：diffusion 在视频深度与位姿上有竞争力（Geo4D 是视频深度第二强档、Aether 在位姿多档进前列），feed-forward 在输入灵活性与扩展性上更优。而 **VGGT vs Fast3R 的对照**（架构相似、VGGT 用 DINO backbone）被用来论证强 2D 特征提取器的价值——这是一个准消融，但**不是严格消融**（两者训练数据也不同：9 vs 6 个数据集），所以归因不能算干净。
4. **没有一个 GFM 达到实时**：即使最快的 OR 类方法处理 256 视角仍需数十秒。

#### 我认为论文没充分讨论的
 
- **VGGT 在真实航拍（ACID ATE 0.280）远差于合成航拍（Syndrone 0.206 最优）** 这个反差论文只在文字里说「无人机场景意外地好」，没注意到 VGGT 自己在 ACID 上是倒数。这条比它的整体领先更有诊断价值。
- **MASt3R 与 CUT3R metric 档数值几乎全等**（见上文），论文完全未提。
- **VideoDepthAnything 那一行的自相矛盾数值**，论文未察觉，issue 里被作者指出后仍未修正（v3 版本仍保留）。
- **没有任何消融**：这是 benchmark 论文的合理选择（它不提方法），但意味着「DINO backbone 更重要」这类归因**全部是观察性的**，不具备因果强度。

<!--SECTION:5-->

## 5. 局限

**论文明确承认的**：

- **只在 GPU 上评测**（唯一自述局限）。原文：所有评测都用 GPU 配置，未来应探索量化、稀疏化等高效推理技术，并扩展到边缘与移动设备。考虑到本篇把「延迟受限部署」当作核心动机，只测 A100 与这个动机之间存在落差——**机器人/AR 的真实算力不是 80GB A100**。
- **ULTRRA 上 ATE 不适用**，只能报 RPE 与 RRA/RTA（这是协议让步而非缺陷，但确实限制了该档的可比性）。
- **扩散模型不参与 3D 重建评测、GeometryCrafter 不参与位姿评测**，理由是架构原生不支持。
- **Splatt3R 从 NVS 对比中剔除**，理由是「其评测代码在撰写时未公开」。

**我推断的风险**（论文未讨论）：

- **代码未发布使本篇丧失了 benchmark 的核心功能**。一个 benchmark 的价值在于**后续方法能在同一协议下加入榜单**；没有工具链，本篇只是一次一次性的横评快照。issue #1 与 #3 正是在问这件事（"how to submit a model for benchmarking"），均无回复。
- **被测集合已严重过时**。v3 定稿于 2025-07，此后 $\pi^3$ / DA3 / MapAnything / R³ / StreamVGGT 等一批方法出现，其中多个声称超越 VGGT。**把「VGGT 最强」当作当前结论会误判**。而正因为代码未发布，社区无法自行补测新方法——这是「未发布」造成的复合损失。
- **无方差、无种子、单次运行**（详见 2.4e）。小样本格子（ULTRRA 4 场景、NRGBD 9 场景）的排名可能被噪声主导。
- **数据集数量掩盖了任务内覆盖的不均**。位姿任务有 11 个数据集，NVS 只有 4 个且只测 2 视角；重建任务只有室内 + DTU，**完全没有室外重建**（KITTI/T&T 只出现在稀疏深度任务里）。
- **VideoDepthAnything 一行的数值异常未修正**，且这是**由被测方法作者本人**公开指出的。这削弱了「专用 baseline 被 GFM 超越」这条结论的可信度——如果 baseline 的评测有问题，那么「GFM 超过专用模型」的幅度就是未知的。这是我认为本篇最需要打折的实质性结论。
- **在自己也未公开评测代码的情况下，以「评测代码未公开」为由剔除 Splatt3R**，标准不一致。
- **「16 个模型」是并集口径**，无单表达到 16；宣传数字与实际覆盖有落差。
- **部分引用条目可疑**（PointOdyssey 引作 arXiv:2402.12345；ULTRRA 有 [53]/[67] 两条不同条目；ACID/CO3Dv2 的引用与常见出处不符），提示编辑严谨度有限。

**工程落地风险**：

- 想按本篇协议自建评测，需要自行实现全部 loader、对齐与指标，工作量不小（16 个数据集的预处理是最重的一块），且**实现分叉不可避免**，重建出的数字与论文不可严格对齐。
- 16 个模型的环境彼此冲突（DUSt3R 系、VGGT、扩散模型的依赖各不相同），统一跑通需要多套隔离环境。

**许可证 / 数据风险**：

- **仓库无 LICENSE 文件，GitHub license 字段为 None**——即使将来发布代码，当前状态下**没有任何授权声明**，法律上不可假设可用。
- 16 个数据集各有自己的许可（DTU / ScanNet / ScanNet++ / ARKit 系多为研究用途、需申请；KITTI 非商用；ULTRRA 为挑战赛数据）。**评测数据的「processed data」承诺发布，但涉及原数据集再分发权限**，即使作者想发布也可能受限——这或许是未发布的部分原因，但纯属我的推测。

## 方法谱系

> 本篇是 benchmark，不取代任何方法；它的「谱系」是被测对象与评测传统两条线。

- 被测对象（本仓库已有分析）：[DUSt3R](2023-dust3r.md)、[MASt3R](2024-mast3r.md)、[MonST3R](2025-monst3r.md)、[Spann3R](2024-spann3r.md)、[CUT3R](2025-cut3r.md)、[Fast3R](2025-fast3r.md)、[VGGT](2025-vggt.md)
- 评测协议血统：**RobustMVD**（稀疏视角深度的 quasi-optimal source view 策略与数据预处理直接沿用）、**MonST3R**（视频深度的逐序列 scale-shift 对齐口径沿用）、**NoPoSplat**（NVS 数据划分沿用）、**AerialMegaDepth**（ULTRRA 图像对构造方式沿用，同时作为该档的微调对照）、**Umeyama (1991)**（位姿与点云对齐的算法基础）
- 被本篇结论指向的后续方向（时间上晚于本篇，本仓库已有分析）：[π³](2026-pi3.md) 与 [R³](2026-r3.md)（回应长序列位姿漂移）、[StreamVGGT](2025-streamvggt.md) / [TTT3R](2025-ttt3r.md) / [WinT3R](2025-wint3r.md)（回应长序列与效率/显存）、[Depth Anything 3](2025-depth-anything-3.md) / [MoGe-3](2026-moge3.md)（回应 metric scale 与单目几何）、[MapAnything](2025-mapanything.md)（回应多任务统一）
- 同类综述（非 benchmark）：[前馈 3D 重建综述](2025-feedforward-3d-survey.md)——两者互补，综述梳理方法谱系，本篇提供实测口径

<!--SECTION:6-->

## 6. 与相似 benchmark / 评测工作对比

| 工作 | 类型 | 覆盖范围 | 与 E3D-Bench 的关键差异 | 何时用它 |
|---|---|---|---|---|
| **E3D-Bench** | GFM 横评 benchmark | 16 模型 × 5 任务 × 16 数据集 + 效率 | — | 想理解「同口径下 GFM 各任务失效边界」与「协议该怎么设计」 |
| **RobustMVD** [38] | MVS 深度评测 benchmark | 多视角立体深度，跨视角/光照变化 | 只测深度一个任务、面向传统 MVS 而非端到端 GFM；**本篇的稀疏深度协议直接沿用它** | 只关心 MVS 深度、且需要成熟可执行的协议 |
| **DTU / T&T / ETH3D** | 经典重建数据集 | 单域（物体 / 大场景 / 高精度 MVS） | 论文批评它们「任务专一、域窄，且面向需要内参、匹配、深度等中间输入的系统」；E3D-Bench 把它们当作**素材**而非对标 | 需要高质量真值几何做单点评测 |
| **KITTI / ScanNet(++)** | 经典数据集 | 街景 / 室内 | 同上，是被复用的数据源 | 同上 |
| **ULTRRA Challenge** [53] | 空地位姿挑战赛 | 空地配对相对位姿 | 单一极端场景的专项挑战；E3D-Bench 把它作为**最难的一档**纳入，并因坐标系问题改用 RRA/RTA | 专门研究空地/大域偏移配准 |
| **AerialMegaDepth** [55] | 数据集 + 微调方案 | 空地配对 | 不是 benchmark 而是解法；在本篇里作为「加对症数据能解决泛化」的**证据方**（RRA@5 从 5.50→55.96） | 需要实际解决空地泛化问题 |
| **Video Depth Anything 自带 benchmark** | 视频深度评测 | 视频深度 | 由被测方法作者维护、**代码公开可执行**；其结果与本篇不一致且作者已在 issue #2 指出 | 需要可执行的视频深度评测（比本篇更可靠，因为能跑） |
| **[前馈 3D 重建综述](2025-feedforward-3d-survey.md)** | 综述 | 方法谱系与分类 | 梳理思想演化，不做统一实测 | 想快速建立方法地图 |

三条最值得记住的定位差异：

- **对经典数据集 benchmark（DTU / KITTI / ScanNet）**：它们提供**真值**，E3D-Bench 提供**协议**。论文对它们的批评是准确的——那些 benchmark 假设系统需要中间输入（内参、匹配、深度），而 GFM 的定义就是不需要这些，所以旧 benchmark 的评测入口对 GFM 不适用。
- **对 RobustMVD**：这是本篇在稀疏深度任务上的直接前身与协议来源，差别是覆盖面（1 任务 vs 5 任务）与被测对象（传统 MVS vs 端到端 GFM）。**RobustMVD 有可跑代码，E3D-Bench 没有**，这是一个尴尬的对比。
- **对 Video Depth Anything 自带 benchmark**：这是最刺眼的一处对照——一个方法论文自带的评测工具链**可执行**，而一个 benchmark 论文的工具链**不存在**。issue #2 里 VDA 作者直接把自己的评测代码链接贴出来，本质上是在说「用我们的口径可以复现，你们的不行」。

<!--SECTION:7-->

## 7. 复现判断

- Git 地址：<https://github.com/VITA-Group/E3D-Bench>
- **是否开源：否。仓库是仅含 README 的空壳（已核实，2026-07-31）。** 核实方式与结果：
  - `GET /repos/VITA-Group/E3D-Bench/git/trees/main?recursive=1` 返回的 tree **只有 1 个条目**：`README.md`，1354 字节，`truncated: false`（即不是分页截断，确实就这一个文件）。
  - repo metadata：`size: 1`（KB）、`license: null`、`default_branch: main`、**分支只有 `main` 一个**、`tags: []`、无 release、`created_at: 2025-05-27`、**`pushed_at: 2025-06-04`**（建库 8 天后即停止，至今 1 年多无更新）、105 stars、1 fork、3 open issues。
  - README 内容：标题 + Website/arXiv 两个 badge + 一段功能宣传（五大任务、数据集支持、"Reproducible Evaluation Toolkit"、"Modular & Extensible"）。**没有安装说明、没有 usage、没有目录结构、没有 TODO/coming-soon 声明、没有引用 bibtex**。宣传的「标准化 data loader 与预处理」「统一指标实现（Acc, Comp, NC, PSNR, SSIM, latency, memory）」「自动对齐与尺度归一化流程」「即插即用支持任意前馈/扩散 GFM」「新增任务/指标/数据集的清晰 API」**全部无对应代码**。
- **评测脚本：无。数据准备脚本：无。baseline 封装：无。** 仓库里连一个 `.py` 文件都没有。
- 是否开源训练：n/a（benchmark 不训练模型）。
- 权重可用性：n/a。
- **许可证：未核到。** GitHub license 字段为 `None`，仓库内无 LICENSE 文件，README 无授权声明，项目页未核到许可信息。**当前状态下不存在任何明示授权**。
- 处理后数据可获得性：**未发布**。论文承诺 "processed data will be publicly released"，未兑现。
- 项目页 <https://e3dbench.github.io/> 存在（README badge 指向它），但**它不提供代码**；README 本身就是指向论文与项目页的一张名片。
- **三个 open issue 全部无官方回复**，最早的 #1（2025-06-06 问何时上传代码）已 1 年多无人应答，最新的 #3（2026-04-18）问「有进展吗、怎么提交模型参评」同样无回复。结合 `pushed_at` 停在 2025-06-04，**我判断这个项目已实质停止维护**。
- 预计环境成本：若自建复现，需要 16 套（或至少按方法族分组的多套）推理环境 + 16 个数据集的下载与预处理；效率评测需要 80GB A100 才能对齐口径（小显存卡会更早 OOM，改变 OOM 断点这一关键结论）。这是本仓库记录过的**成本最高的一类复现**——不是算力高，而是**工程面铺得极广**。
- **是否值得复现：不值得整体复现，值得局部照抄协议。** 理由：
  - 整体复现的产出（一张 16×16 的表）**已经过时**，而且没有官方代码做基准，重建出的数字与论文不可对齐，投入产出比很差。
  - 但 **2.4 节的协议规范是高价值资产**：对齐方式、帧采样 stride、分辨率约定、给不给真值相机这四组规则可以直接用于本仓库自建的小规模对比实验。
- **推荐的最小可用路径（不是复现论文，而是借用协议）**：
  1. 只选 **2 个任务**（视频深度 + 位姿）与 **3 个数据集**（Sintel、TUM-Dynamics、ScanNet），因为这三个在本仓库其他论文分析里出现频率最高，做出同口径数字最有复用价值。
  2. 严格按本篇协议实现对齐：视频深度用**逐序列单一 scale+shift**，位姿用 **Sim(3) Umeyama**；帧采样按 Tab. S1 的 stride 写死并**固定随机种子**（补上论文缺的那一环）。
  3. 只跑 **3–4 个模型**（VGGT + CUT3R + 一个新方法如 π³/DA3），验证「协议是否能复现出论文报告的相对排序」——注意目标是**排序一致**，不是数值一致。
  4. 若排序能复现，再逐步加数据集；若不能，先排查对齐实现与有效掩码这两处最可能的分叉点。
  5. 顺手做论文没做的：**同一实验重复 3 次并报方差**，用来判断哪些格子的排名其实在噪声里。
- **跟踪建议**：仓库已 1 年多无更新且 issue 全部无回复，我判断代码发布的概率低。若要跟踪，看 `pushed_at` 是否变动比看 issue 更有效。

<!--SECTION:8-->

## 8. 后续动作

- [x] 创建 E3D-Bench 单篇分析
- [x] 核实 GitHub 仓库实际内容（结论：仅 README 空壳，无任何评测代码，`open_source: false`）
- [ ] 在 `comparisons/3d-reconstruction/` 下新建或更新「GFM 评测口径」对比文档，明确记录**哪些数字属于 E3D-Bench 口径、不可与各方法自报数字混用**（这是本篇对本仓库最主要的用途）
- [ ] 回头检查本仓库已有的 VGGT / CUT3R / Fast3R / DUSt3R / MASt3R / MonST3R / Spann3R 分析中引用的数字，标注其口径来源，避免与本篇数字交叉引用
- [ ] 若本仓库要自建同口径小规模评测，按第 7 节的最小路径落地，并把补上的随机种子/方差记录下来
- [ ] 跟踪 `VITA-Group/E3D-Bench` 的 `pushed_at`；若代码发布则回填第 7 节并重估 `open_source`
- [ ] 考虑记录一篇更新的 GFM 评测工作（若出现覆盖 π³/DA3/MapAnything 一代的 benchmark），本篇被测集合已过时

<!--SECTION:Sources-->

## Sources

- Paper: <https://arxiv.org/abs/2506.01933>
- PDF (v3，正文 10 页 + 附录至 S26，本篇内容全部据此): <https://arxiv.org/pdf/2506.01933v3>
- Project page: <https://e3dbench.github.io/>
- GitHub: <https://github.com/VITA-Group/E3D-Bench>
- 仓库 README（唯一文件）: <https://raw.githubusercontent.com/VITA-Group/E3D-Bench/main/README.md>
- 仓库 git tree（核实空壳的依据，返回仅 `README.md` 一项）: <https://api.github.com/repos/VITA-Group/E3D-Bench/git/trees/main?recursive=1>
- Issue #1「Code Upload」（2025-06-06，无回复）: <https://github.com/VITA-Group/E3D-Bench/issues/1>
- Issue #2「The results of Video Depth Anything are strange」（2025-06-09，由 VDA 作者提出并附官方评测代码，无回复）: <https://github.com/VITA-Group/E3D-Bench/issues/2>
- Issue #3「Any progress on this?」（2026-04-18，无回复）: <https://github.com/VITA-Group/E3D-Bench/issues/3>
- 对照：Video Depth Anything 官方评测代码（issue #2 中作者提供）: <https://github.com/DepthAnything/Video-Depth-Anything/tree/main/benchmark>

> 说明：arXiv 未提供本文的 HTML 版（`https://arxiv.org/html/2506.01933v3` 返回 "No HTML for '2506.01933v3'"），本篇全部内容据 PDF 文本提取。所有指标公式为我按论文文字定义还原（论文未给公式），已在 2.3 节标注。
