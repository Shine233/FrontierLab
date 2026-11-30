---
type: method-comparison
title: "Feed-forward Visual Relocalization"
direction: [visual-localization, robotics-autonomous-driving, evaluation-benchmarks]
methods: [Reloc-VGGT, Reloc3r, MARePo, FastForward, MultiLoc, ACE, Map-Free, ExReNet, MASt3R, ACE-G, GRLoc, L3, RIC-Loc]
status: initial-completed
confidence: medium
updated: '2026-11-30'
---

# 前馈式视觉重定位方法横向对比

> 证据范围：本报告基于 Reloc-VGGT / Reloc3r / MARePo / FastForward / MultiLoc 论文、公开项目页、公开 GitHub 仓库和本地 read-only repo inspection；尚未本地复跑 benchmark。结论用于方法分型、复现优先级和实验设计，不替代正式复现实验。
>
> **2026-08-03 更新**：FastForward 与 MultiLoc 已完成单篇深度分析（[FastForward](../../papers/visual-localization/2026-fastforward.md)、[MultiLoc](../../papers/visual-localization/2026-multiloc.md)），本轮据此重写了这两者的条目、加入 MultiLoc 一列、并重核了全部开源状态。

## 结论先行

| 推荐排序 | Method | 推荐场景 | 主要理由 | 主要风险 |
|---:|---|---|---|---|
| 1 | Reloc3r | 已有训练/推理公开的 scene-agnostic RPR baseline | 代码、训练脚本、eval scripts、weights 已公开；不需要新场景训练；速度快。也是 FastForward 与 MultiLoc 的直接对照对象 | Late fusion / motion averaging 对共线、弱 overlap、retrieval outlier 和尺度退化敏感；比较需固定参考与检索协议 |
| 2 | FastForward | 建图成本是硬约束、且怕偶发大错的场景 | 把地图压成几百到几千个带 3D 锚点的 ViT 特征，**建图只剩一次检索（3–30 秒）**；输出 2D-3D correspondences + PnP，几何可解释、尺度自然。Wayspots 中位平移 0.17m 把所有对手（≥0.5m）甩开一个数量级 | **代码仍未发布**（项目页已预留 `nianticspatial/fastforward` 但在 HTML 注释里、仓库 404）；严格阈值下不如密集覆盖的 SCR；动态变化室内（RIO10）是结构性短板 |
| 3 | MultiLoc | 追求重定位精度上限、可接受未开源 | 多视图联合回归 + 逐层位姿注入，把 RPR 的精度天花板抬高一档：Cambridge 平均 0.302m/0.334°、WaySpots 0.639m/4.322°、Indoor6 3.5cm/0.42°，**三个数据集全零样本**。参数翻倍到 1.1B 却比 Reloc3r 快约 2×（瓶颈是前向次数不是模型大小） | **代码承诺未兑现**；3.25–4.68 FPS 与自称 real-time 有距离；冻结版已拿走大部分增益，自训价值有限 |
| 4 | MARePo | 有 scene map / ACE head 的 map-conditioned pose regression | 直接 metric pose，训练/测试代码与模型公开；7-Scenes 上显著强于传统 APR | 需要每个场景 ACE-style coordinate map；非商用许可证；不是 zero-shot/no-scene-training |
| 5 | Reloc-VGGT | Reloc3r 的高上限 early fusion 研究路线 | 把 source poses/images 放入 VGGT 内部 early fusion，论文指标优于 Reloc3r | 当前仓库只有占位 README，无代码/权重/license；复现 blocked。MultiLoc 走的是同一条 early-fusion 路线且指标更高 |
| 6 | ACE / MASt3R / feature matching | 强几何或 SCR 对照 | ACE 是 scene-coordinate + RANSAC 强 baseline；MASt3R/feature matching 可构成非 PR 强对照。**7-Scenes 上 ACE 仍压倒性领先（99.5% @10cm/10°、0.01m、5 分钟建图、4MB）** | ACE 需要每场景训练；MASt3R/feature matching 通常 mapping/solver 成本更高 |

**一句话分型**：这六者分属三种「地图是什么」的答案——SCR/APR 把地图**烧进权重**（ACE / GLACE / MARePo），结构化方法把地图**三角化成点云**（hLoc / MASt3R+Kapture），而 2026 这批前馈方法把地图**留在特征域**（Reloc3r 逐对、Reloc-VGGT / MultiLoc 多视图联合、FastForward 特征集合 + 显式 correspondences）。建图成本、精度上限、失败模式三者的取舍基本由这个分型决定。

## 1. 对比目标

- **我们为什么比较这些方法**：Issue 目标是分析 Reloc-VGGT、Reloc3r、MARePo，并加入相近的前馈式视觉重定位方法，避免把“无新场景训练”和“有 scene-specific map 条件”的方法混为一类。
- **目标任务 / 应用场景**：给定 query image，估计其在目标场景坐标系下的 6DoF camera pose；场景包括室内 7-Scenes、室外 Cambridge/Wayspots、机器人/AR/自动驾驶候选定位场景。
- **约束**：优先考虑 query-time feed-forward 或少后处理；显式记录是否需要新场景训练、是否需要 3D map/scene coordinate head、是否开源训练、许可证与复现可行性。

## 2. 一页总表

| 维度 | Reloc3r | Reloc-VGGT | MultiLoc | FastForward | MARePo | ACE / MASt3R 对照 |
|---|---|---|---|---|---|---|
| 基本范式 | Scene-agnostic relative pose regression + motion averaging | VGGT early multi-view fusion + source pose tokens | 多视图联合 RPR：k 张参考图 + query 单次前馈，位姿 token 逐层重注入 | Posed mapping features -> query scene coordinates -> PnP | Map-relative APR conditioned on scene coordinate map | ACE: SCR + RANSAC/PnP；MASt3R: matching/reconstruction + solver |
| 输入 | Query + top-K posed database images | Query + K source images + source poses | Query + 共视性检索出的 top-k=10 posed 参考图 | Query + retrieved posed mapping images/features | Query image -> scene-specific coordinate map + intrinsics | ACE: query + scene-specific head；MASt3R: query/reference images |
| 输出 | Relative poses, fused absolute pose | Direct query pose | query 对每张参考图的归一化相对位姿 + 焦距，再几何优化恢复绝对位姿 | 2D-3D correspondences, then query pose via PnP | Direct metric pose in scene coordinate system | ACE outputs pose via solver；MASt3R outputs matches/points for solver |
| 骨干 | DUSt3R 系 | VGGT | **VGGT（1.1B）** | **DUSt3R 系（encoder/decoder 均从 DUSt3R 权重初始化）** | ACE head + scene-agnostic transformer | ACE 自训 head；MASt3R 为 DUSt3R 系 |
| 是否需要新场景训练 | 否 | 论文声称否 | 否 | 否，使用 mapping images/features/retrieval | 是，需要 ACE-style coordinate head；可选 fine-tune `M` | ACE 是；MASt3R 通常否但需 matching/SfM/PnP |
| 是否需要显式 map | 需要 posed database images，不需要 3D map | 需要 posed source images，不需要 3D map | 需要 posed 参考图，不需要 3D map | 需要 posed mapping images 和 feature map representation（**几百到几千个带 3D 锚点的特征**） | 需要 scene coordinate map / ACE head | ACE 需要 scene coordinate map；MASt3R 可用 image set + solver |
| 建图成本 | 检索索引 | 检索索引 | 检索索引（MegaLoc） | **只剩一次检索：Wayspots 3s / Indoor6 与 7-Scenes 8s / Cambridge ~30s** | 每场景 ACE head，分钟级 | ACE 5min、GLACE 25min；MASt3R+Kapture ~3–4h |
| 检索准则 | 传统 VPR | 传统 VPR | **共视性（MegaLoc）而非地理相近**——本文核心贡献之一，可独立迁移 | GeM-AP 全局描述子，室外 top-20 / 室内 top-10 | n/a | n/a |
| 真实尺度 / 校准 | Metric scale 来自 database poses + triangulation | Metric scale 来自 source poses / early fusion | 参考图外参 + 几何优化（Umeyama 或 motion averaging，附录消融过两者） | Mapping poses + **场景归一化 + 尺度归一化**（消融证明是防大场景崩掉的关键） | Metric scene coordinate system 直接给 scale | ACE scale 由 scene map 给；MASt3R 需 solver/scale handling |
| 数据集 | ScanNet1500、RE10K、ACID、CO3Dv2、7-Scenes、Cambridge | ScanNet1500、CO3Dv2、7-Scenes、Cambridge | 训练 DL3DV/VKITTI2/BlendedMVS/RealEstate10K/ARKitScenes 等；eval Cambridge/WaySpots/Indoor6/MegaDepth-1500/ScanNet-1500/ACID（**六个全部零样本**） | ARKitScenes、WildRGBD、ScanNet++、MegaDepth、BlenderMVS、Map-Free；eval Wayspots/Indoor6/RIO10/Cambridge/7-Scenes | Map-Free、7-Scenes、Wayspots、12-Scenes | ACE: 7/12-Scenes、Cambridge、Wayspots；MASt3R 多几何/定位评测 |
| 指标 | AUC@5/10/20、median pose error、FPS | AUC@5/10/20、RRA/RTA/mAA、median pose error、time | AUC@5/10/20、median pose error、latency、FPS | Median pose error、threshold accuracy、latency、mapping prep time | Median pose error、threshold accuracy、fps、mapping time | Median pose error、inlier/threshold accuracy、mapping/solver time |
| Git 地址 | [ffrivera0/reloc3r](https://github.com/ffrivera0/reloc3r) | [dtc111111/Reloc-VGGT](https://github.com/dtc111111/Reloc-VGGT) | 无（摘要承诺 "Code will be made publicly available"，未兑现） | 无。项目页 <https://nianticspatial.github.io/fastforward/> 存在，但页内 `nianticspatial/fastforward` 链接**在 HTML 注释块里**，且该仓库 API 返回 404 | [nianticlabs/marepo](https://github.com/nianticlabs/marepo) | [nianticlabs/ace](https://github.com/nianticlabs/ace), [naver/mast3r](https://github.com/naver/mast3r) |
| 是否开源 | 是 | 否，当前只有占位 README | **否**（2026-08-03 复核） | **否**（2026-08-03 复核） | 是，非商用 | ACE 是，非商用；MASt3R 是 |
| 是否开源训练 | 是 | 否 | 否 | 否 | 是 | ACE 是；MASt3R 需单独核验 |
| 预训练权重 | Reloc3r-224/512 HF links | 未公开 | 未公开 | 未公开 | ACE heads / MARePo paper models links | ACE encoder/head links；MASt3R weights 需单独核验 |
| 推理成本 | Reloc3r-512 论文/README 报告 24 FPS fp32、40 FPS fp16 on RTX 4090 | ScanNet1500 pair-wise 45ms；mask 版更快但略降精度 | H100 上 308.11ms（512²/518²）/ 213.62ms（512×384），**比 Reloc3r 快约 2×**（Reloc3r 需穷举逐对，MultiLoc 单次联合前馈）；折 3.25–4.68 FPS | V100 上最贵配置（top-20 + N=3000）3D 坐标 0.4s + PnP 0.1s = **0.5s/query** | 论文表 Wayspots 55.6 fps；每新场景准备约分钟级 | ACE query 快但每场景训练；MASt3R solver pipeline 成本高 |
| 训练成本 | 论文报告 | n/a（未开源） | 4×H200 × 1M 迭代 | 8×A100-40G × 5 天（615k 迭代、batch 48、fp16） | 论文报告 | ACE 每场景 5min |
| 许可证 | CC BY-NC-SA 4.0 | unknown | unknown（无仓库） | unknown（无仓库）。**推断**：encoder/decoder 从 DUSt3R 初始化，很可能继承 CC BY-NC-SA 4.0 非商用限制（Reloc3r 即如此） | Niantic non-commercial | ACE non-commercial；MASt3R 需单独核验 |
| 工程风险 | Late fusion、尺度退化、无 correspondences | 无代码/权重，无法复现 | 无开源代码；冻结版已拿走大部分增益（自训 ROI 低）；FPS 与 real-time 宣称有落差 | 无开源代码；仍需 PnP/RANSAC；动态变化室内是结构性短板；置信度阈值 $\tau$ 原文排版存疑（"τ = 1, 5"） | 新场景 map 成本、非商用、数据/环境复杂 | ACE 每场景训练；MASt3R/SfM/solver 工程链较长 |

## 3. 方法逐个分析

### Reloc3r

- **核心思路**：训练一个跨场景 relative pose regression network；query 时对 top-K database images 分别回归相对姿态，再用 motion averaging 得到 absolute pose。
- **优势**：可复现度最高；训练/eval/demo/weights 已公开；不需要新场景训练；速度快；是 Reloc-VGGT 直接 baseline。
- **局限**：多视图信息只在网络外 late fusion；没有 2D-3D correspondences；共线/弱 baseline/错误 retrieval 会影响 scale。
- **复现要点**：优先跑 `wild_relpose.py` / `wild_visloc.py`，再跑 7-Scenes/Cambridge；记录 retrieval top-K、AMP、GPU、checkpoint。

### Reloc-VGGT

- **核心思路**：用 VGGT backbone 让 query/source image tokens 与 source pose tokens 在网络内部 early fusion，直接预测 query pose；sparse mask attention 降低多帧 attention 成本。
- **优势**：论文结果优于 Reloc3r；相较 late fusion，更可能处理复杂多 source 空间关系。
- **局限**：截至 2026-06-04 无可用代码/权重/license；不能安排短期复现。
- **复现要点**：等待 release 后先核验公开 checkpoint 是否对应论文表；重点复跑 Reloc3r 同样 retrieval 设置，比较 7-Scenes/Cambridge 与 source-pose noise robustness。

### MARePo

- **核心思路**：用 ACE-style scene coordinate head 输出 query 的 scene coordinate map，再用 scene-agnostic transformer regressor 直接输出 map-relative pose。
- **优势**：metric coordinate frame 稳定；训练/测试/模型链接公开；对传统 APR 提升很大；可作为 map-conditioned APR/SCR hybrid baseline。
- **局限**：需要每个新场景训练/准备 scene coordinate head；非商用；不是 Reloc3r/Reloc-VGGT 那种 no per-scene training。
- **复现要点**：先用 README 的 pre-trained ACE heads + paper models 跑 7-Scenes/Wayspots；不要把 ACE-head training time 从系统成本里抹掉。

### FastForward

> 已完成深度分析：[papers/visual-localization/2026-fastforward.md](../../papers/visual-localization/2026-fastforward.md)

- **核心思路**：把「视觉地图」压成**几百到几千个带 3D 锚点的图像特征的随机集合**——从 posed mapping images 里随机抽 N 个 ViT 特征，各自附上射线编码（相机位置 + 视线方向），query 与这个集合在一次前馈里做 self/cross attention 直接回归 query 的场景坐标，再 PnP-RANSAC 解位姿。它不是新 backbone，而是对「最小可用地图表示是什么」的一个具体答案。
- **优势**：
  - **建图只剩一次检索**：Wayspots 3s、Indoor6/7-Scenes 8s、Cambridge ~30s，对比 ACE 5min、GLACE 25min、MASt3R+Kapture ~3–4h。这不是把某一步优化了几倍，而是把整个建图阶段换成了另一件事。
  - **地图大小与 mapping 图数量解耦**：固定 N=768 时，用 1 张还是 30 张 mapping 图，地图表示大小完全相同。而 MASt3R / Reloc3r 必须处理所有 mapping-query 组合，开销随图数线性涨。
  - **消除灾难性失败**：Wayspots 中位平移 0.17m（所有对手 ≥0.5m）。困难场景差距最明显——Winter 场景 ACE 4.76m / GLACE 5.03m / Reloc3r 5.01m 而 FastForward 0.47m；Statue 场景对手 5.50–6.21m 而 FastForward 0.54m。
  - **Indoor6 是最强的一组证据**：91.5%（10cm/10°）/ 98.0%（20cm/20°）全场第一，**超过了需要跑 3.5 小时 SfM 的 MASt3R+Kapture**（89.0/93.6）。考点是重复纹理与光照变化，正打在「显式匹配容易匹错、SCR 对光照敏感」的痛处。
  - 输出 2D-3D correspondences + PnP，几何可解释，度量尺度从 mapping poses 自然继承。
- **局限**：
  - **代码未发布**。项目页存在且已预留 `nianticspatial/fastforward` 地址，但该字符串在 HTML 注释块内、仓库 API 返回 404（2026-08-03 复核）。
  - **「中位误差好一个数量级但阈值精度只是持平」**：Wayspots 10cm/10° 上 FastForward 51.4% vs GLACE 52.4% / ACE 51.9%。原因是误差分布形状不同——FastForward 的分布更窄（少出大错，也少达厘米级），SCR 的分布双峰（覆盖到的极准，覆盖不到的彻底崩）。严格阈值只数「多准」不数「多不崩」。**选哪个取决于应用是怕偶发大错还是要极致精度。**
  - **7-Scenes 上 SCR 压倒性领先**：ACE 99.5%（10cm/10°）/ 0.01m / 5min 建图 / 4MB 权重，是任何 Unseen 方法都碰不到的水平。静态、短程、覆盖密集的室内场景满足 SCR 的全部前提。FastForward 不是全场景替代品。
  - **Cambridge 只拿 Unseen 组第二**（0.27m/0.4° vs E5+1(ALKD-LG) 0.18m/0.3°）。论文的解释可信：显式匹配方法高度依赖结构一致性与密集地图覆盖，而 Cambridge 恰好两者都有；同样的方法在 Wayspots / RIO10 那种稀疏环境里会崩。
  - **RIO10（动态变化室内）是结构性短板**：10cm/10° 上 MASt3R 反超（45.1 vs 40.6）。论文自陈稀疏地图表示可能捕捉不到足够细节。
  - 「建图 3 秒」的口径只含检索索引构建，**不含获得 mapping poses 本身的代价**——Cambridge 的位姿本来就是 SfM 产物。
- **成本模型（值得单独记）**：相对 ACE 基线，结构化建图的**盈亏平衡点约在 600 次重定位**。定位是「按需、用量不可预测的自定义地图」，高频热门地点长期看仍该建结构化地图。服务商可以只给高人气点位建重地图。
- **复现要点**：等代码；自行实现要缓存 mapping features、锁定 retrieval top-K（室外 20 / 室内 10）、N（Wayspots/Cambridge 3000、Indoor6 1500）、PnP 置信度阈值 $\tau$ （原文写作 "τ = 1, 5"，**推断为小数点排版丢失、实际 1.5**，但无法交叉验证，这个超参直接影响 PnP 输入）。**两条核心贡献可以零成本单独验证**：尺度归一化那条可直接加到任何 DUSt3R 系定位管线做 A/B；「随机采样 ViT 特征就够用」可以用现成 DUSt3R/MASt3R encoder 做采样实验，不需要训练。

### MultiLoc

> 已完成深度分析：[papers/visual-localization/2026-multiloc.md](../../papers/visual-localization/2026-multiloc.md)

- **核心思路**：把 RPR 从「逐对回归」升级成「多视图联合回归」。一次前馈吃进 k=10 张带位姿的参考图 + 1 张 query；参考图外参展平成 $\mathbb{R}^{12}$ 经 MLP 编码成位姿 token，**在每层 frame attention 后反复重注入**，让 query token 持续被全局几何上下文接地。骨干是 VGGT（1.1B）。
- **优势**：
  - **精度上限抬高一档，且全零样本**：Cambridge 平均 0.302m/0.334°（对比 GeLoc3r-512 的 0.51m/0.52°）、WaySpots 0.639m/4.322°（对比 Reloc3r 1.947m/11.927°）、Indoor6 3.5cm/0.42°（对比 10.67cm/0.80°）。三个重定位数据集与三个相对位姿基准共六个全部不在训练集里。
  - **「越难的场景收益越大」**：Cambridge 最大场景 GreatCourt 从 1.07m 降到 0.44m（-59%），而已经很容易的 ShopFacade 只从 0.13m 到 0.09m。这个模式比平均值更能支持「多视图给全局几何上下文」的动机。
  - **参数翻倍但延迟腰斩**：1.1B（Reloc3r 约 0.43B）却在 H100 上快约 2×（493ms→308ms / 444ms→214ms）。原因是 Reloc3r 要**穷举逐对**处理 k 张参考图，MultiLoc 单次联合前馈——**瓶颈从来不是模型大小而是前向次数**。这条对工程选型很有价值。
  - **共视性检索是可独立迁移的贡献**：用 MegaLoc 替换 DINO-SALAD 做检索，而这两者**架构几乎相同、只差训练范式**（MegaLoc 在含 SfM 数据的多域融合上训练，挖掘共享几何重叠的图像组，而非 GPS 邻近）。同架构、不同训练目标 → 检索语义不同 → 下游位姿精度不同，是很干净的对照。论文的一般性主张：对前馈基础模型而言，共视性准则比传统场景识别更关键。**这一条可以拆下来用在任何 RPR 管线上。**
  - MegaDepth-1500 AUC@20 达 89.34，超过密集匹配方法 RoMa 的 86.30。
- **局限**：
  - **代码承诺未兑现**。摘要末句「Code will be made publicly available」，但 abs 页无链接、未找到仓库（2026-08-03 复核）。
  - **3.25–4.68 FPS 与自称 "real-time" 有距离**（推断）。
  - **自训 ROI 低**：Indoor6 上 MultiLoc\*（**冻结版**，直接用 VGGT 预训练权重与其 camera head，完全不微调）已达 4.15cm/0.56°，远好于 Reloc3r 的 10.67cm/0.80°；微调后只再进到 3.5cm/0.42°。**大部分增益来自「VGGT 主干 + 多视图输入 + 位姿注入」这个推理范式，1M 迭代 × 4×H200 的训练只贡献了剩下一小部分**。这既是范式优雅的证据，也是自己训练价值有限的证据。
  - **基线覆盖与口径混杂**：WaySpots 表只有 Reloc3r 一个对手（GeLoc3r checkpoint 当时不可用），而 Cambridge 上 GeLoc3r 比 Reloc3r 更强，所以 WaySpots 的提升幅度对照基准偏弱。ScanNet-1500 表部分基线引自 Reloc3r 论文，只有 Reloc3r 与 VGGT 是作者自己在统一框架下重测的。
  - 不输出 correspondences，几何可解释性不如 FastForward。
  - 论文用 Springer LNCS 排版（疑投 ECCV）但 arXiv Comments 为空，**venue 只能记 arXiv**。
- **复现要点**：无代码。若自行实现，最值得先单独验证的是**共视性检索替换**（换 MegaLoc 即可，不需要训练）与**冻结版 VGGT + 位姿注入**（论文显示这已拿到大部分增益）。注意冻结版在冻结状态下位姿 token 究竟如何注入，论文未澄清。

### ACE / MASt3R / feature-matching 对照

- **核心思路**：ACE 是 scene coordinate regression + robust pose solver；MASt3R/feature matching 是通过 correspondences / 3D points / solver 得 pose。
- **优势**：几何约束强，可解释，通常是定位任务强 baseline。
- **局限**：不是纯 pose regression；ACE 需要每场景训练；MASt3R/SfM/PnP 工程成本和 latency 可能高。
- **复现要点**：作为“非 PR / solver-based”上限对照；明确 mapping time、storage、solver time、query latency。

## 4. 场景化选择

| 场景 | 推荐 | 原因 |
|---|---|---|
| 快速可跑 baseline | Reloc3r | 唯一代码/权重/训练/eval 全公开的前馈方法；同时是 FastForward 与 MultiLoc 共同的对照对象，做基线信息量最大 |
| 静态、短程、可密集覆盖的室内（7-Scenes 类） | **ACE / GLACE，不要选前馈方法** | ACE 99.5% @10cm/10°、0.01m、5 分钟建图、4MB 权重，前馈方法碰不到这个水平。这是本报告里最明确的一条负面推荐 |
| 建图成本是硬约束 / 大量长尾自定义地图 | FastForward | 建图只剩一次检索（3–30 秒），且地图大小与 mapping 图数量解耦。**盈亏平衡点约 600 次重定位**——用量低于此就别建结构化地图 |
| 怕偶发大错（AR 体验、机器人安全） | FastForward | 误差分布窄，很少灾难性失败：Winter/Statue 场景对手 4.8–6.2m 而它 0.47/0.54m。SCR 的双峰分布在未覆盖区域会彻底崩 |
| 要极致精度、能接受未开源 | MultiLoc | Cambridge 0.302m/0.334°、Indoor6 3.5cm/0.42°，全零样本，且越难的场景收益越大（GreatCourt -59%） |
| 稀疏建图 + 光照/天气变化 | FastForward 或 MultiLoc | Indoor6（重复纹理 + 昼夜变化）两者都远超显式匹配与 SCR；Wayspots（稀疏小型室外点位）显式匹配方法会崩 |
| 动态变化室内（RIO10 类） | MASt3R（全图访问） | 稀疏地图表示是 FastForward 的结构性短板，10cm/10° 上 MASt3R 反超 45.1 vs 40.6 |
| 结构一致 + 密集覆盖的大场景（Cambridge 类） | 显式匹配（E5+1(ALKD-LG)）或 hLoc | 这类条件下显式匹配方法才能发挥；FastForward 在这里只是 Unseen 组第二 |
| 有目标场景地图 / 可训练 ACE head | MARePo + ACE | 显式 scene coordinates 提供稳定 metric pose |
| 自动驾驶/机器人定位前端 | Reloc3r 做 proposal，ACE/FastForward 做有地图对照 | Reloc3r 快且可跑；correspondence-based 方法更适合 metric map consistency |
| 想低成本吃到本轮的方法红利 | **两条可独立迁移的贡献** | （a）MultiLoc 的**共视性检索**（把 VPR 换成 MegaLoc，不需训练）；（b）FastForward 的**尺度归一化**（可直接加到任何 DUSt3R 系定位管线做 A/B）。两条都不需要复现全模型 |

## 5. 证据与不确定性

### 已确认事实

- Reloc3r 仓库公开推理、评测、训练脚本、dataset preprocessing scripts、Reloc3r-224/512 checkpoint 链接，license 为 CC BY-NC-SA 4.0。
- Reloc-VGGT 仓库截至 2026-06-04 只有标题 README，无代码/权重/license。
- MARePo 仓库公开训练/测试/预处理脚本和模型下载链接，license 为 Niantic non-commercial。
- **FastForward（2026-08-03 复核）**：arXiv abs 页无 code 或项目页链接；PDF 页眉确认 Published as a conference paper at **ICLR 2026**。项目页 <https://nianticspatial.github.io/fastforward/> 存在（HTTP 200），页面 HTML 里出现 `github.com/nianticspatial/fastforward` **但位于 HTML 注释块内**（写好了 Code 按钮却先注释掉），且该仓库 API 返回 **404**。穷举 nianticlabs（33 repo）与 nianticspatial（13 repo）全部公开仓库，无 FastForward 条目；GitHub search API 亦无结果。
- **MultiLoc（2026-08-03 复核）**：arXiv abs 页（2603.27170）无 code 或项目页链接；摘要末句为「Code will be made publicly available」，属**承诺未兑现**。论文用 Springer LNCS 排版（疑投 ECCV）但 Comments 字段为空，故 venue 只能记 arXiv。

### 论文确认的关键结果

- Reloc-VGGT vs Reloc3r：ScanNet1500 AUC@5/10/20 为 36.35/58.62/75.90 vs 34.79/58.37/75.56；7-Scenes 平均 0.031m/0.896deg vs 0.041m/1.035deg；Cambridge Average(4) 0.32m/0.37deg vs 0.38m/0.52deg。
- Reloc3r：CO3Dv2 multi-view RRA@15 95.8%、RTA@15 93.7%、mAA@30 82.9%；ScanNet1500 24 FPS fp32 on RTX 4090。
- MARePo：7-Scenes MARePo 3.9cm/1.68deg，MARePoS 3.2cm/1.54deg；ACE 2.8cm/0.93deg；PoseNet 44cm/10.4deg。
- **FastForward**：Wayspots 中位 0.17m / 1.75°（对手全部 ≥0.5m），但 10cm/10° 只 51.4% vs GLACE 52.4% / ACE 51.9%；Indoor6 91.5%/98.0% 全场第一，超过 MASt3R+Kapture 的 89.0/93.6（后者建图 ~3.5h）；Cambridge 0.27m/0.4°（Unseen 组第二，E5+1(ALKD-LG) 0.18/0.3 更好）；7-Scenes 0.04m/1.05°、73.6%/90.2%，而 ACE 0.01m/0.33°、97.1%/99.5%；RIO10 0.18m/5.5°、40.6%/59.7%，MASt3R 10cm/10° 反超 45.1%。建图：Wayspots 3s / Indoor6 与 7-Scenes 8s / Cambridge ~30s。推理：V100 上 0.4s（3D 坐标）+ 0.1s（PnP）。训练：8×A100-40G × 5 天、615k 迭代、batch 48、fp16。
- **MultiLoc**：Cambridge 平均 0.302m/0.334°（GeLoc3r-512 为 0.51m/0.52°），GreatCourt 1.07m→0.44m（-59%）；WaySpots 0.639m/4.322°（Reloc3r 1.947m/11.927°）；Indoor6 3.5cm/0.42°（Reloc3r 10.67cm/0.80°），其**冻结版**已达 4.15cm/0.56°；MegaDepth-1500 AUC@5/10/20 = 68.42/81.16/89.34（RoMa 62.60/76.70/86.30）；ACID AUC = 72.24/84.22/91.52。延迟 H100 上 308.11ms / 213.62ms，约为 Reloc3r 的一半。训练 4×H200 × 1M 迭代。**六个评测基准全部零样本。**

### 推断

- Reloc-VGGT 的真正价值取决于 release 后的 retrieval/source-pose robustness，而不仅是论文表格。**MultiLoc 走的是同一条 early-fusion 路线且指标更高**，若两者都不开源，Reloc-VGGT 的研究价值被进一步压缩。
- **FastForward 与 MultiLoc 是两种不同的野心，不是同一梯队的竞争者**。FastForward 优化的是「建图成本 + 失败模式」，MultiLoc 优化的是「精度上限」。前者输出 correspondences 因而几何可解释、尺度自然；后者是端到端回归。两者在 Indoor6 上都远超前作，但一个的卖点是 8 秒建图，另一个的卖点是 3.5cm 中位误差。
- **「中位误差」与「阈值精度」在这个任务上度量的是不同的东西**，FastForward 的 Wayspots 结果是最清楚的例子：中位误差好一个数量级而阈值精度只是持平，说明两类方法的误差分布形状根本不同（窄单峰 vs 双峰）。**报告定位方法时应同时给两个指标，只给一个会系统性误导。**
- MARePo 不应该与 Reloc3r/Reloc-VGGT 归为同一列「无场景训练」方法，应标为 map-conditioned pose regression。
- **MultiLoc 冻结版已拿走大部分增益这件事，对本方向是个值得注意的信号**：VGGT 这类几何基础模型的预训练表示 + 「多视图 + 位姿注入」的推理范式，本身就已经很强；大规模微调的边际收益在收窄。若此模式在其他前馈定位工作上重现，说明本方向的杠杆点正从「训练配方」移向「推理时如何组织输入与条件」。
- **两条贡献的可迁移性远高于它们在各自论文里的篇幅**：MultiLoc 的共视性检索（换 MegaLoc，零训练成本）与 FastForward 的尺度归一化（可加进任何 DUSt3R 系管线）。在两篇都未开源的情况下，这是唯一能立刻落地的部分。

### 待验证

- Reloc-VGGT 是否会释放完整代码、权重、license、训练数据或 eval protocol。
- **FastForward 是否会把 `nianticspatial/fastforward` 转公开 / 解开项目页的注释**。补开源可能性比一般未开源论文高（仓库地址已预留 + Niantic 有 ace/acezero/marepo/mickey 先例 + ICLR 2026 已录用）。
- **MultiLoc 的代码承诺是否兑现**；若投 ECCV，会议前后是可能的时间点。
- FastForward 的置信度阈值 $\tau$ 确切值（原文 "τ = 1, 5" 疑为小数点排版丢失，`-raw` 与 `-layout` 两种抽取方式下形一致，无法交叉验证）。这个超参直接影响 PnP 输入。
- MultiLoc 冻结版在冻结状态下位姿 token 究竟如何注入（论文未澄清）；k=10 时的峰值显存与消费级硬件延迟（论文未报）。
- Reloc3r 在本地自有视频 / 行车片段上 top-K retrieval、source pose noise、linear motion、low-overlap 的失败边界。
- MARePo 在新场景 ACE head 质量较差或长期变化下的鲁棒性。
- **共视性检索（MegaLoc）替换传统 VPR 能给 Reloc3r 带来多少提升**——这是本报告里最值得优先做、成本最低的一个实验：Reloc3r 可跑、MegaLoc 可用、不需要训练任何模型。若提升显著，说明 MultiLoc 的部分增益可以零成本转移到已开源的基线上。

## 6. 后续动作

- [x] 创建 Reloc-VGGT / Reloc3r / MARePo 单篇分析
- [x] 更新 `indices/papers.md`
- [x] 更新 `indices/directions.md`
- [x] 更新 `indices/methods.md`
- [x] 更新 `indices/comparisons.md`
- [x] 创建 FastForward 深度分析（2026-08-03）
- [x] 创建 MultiLoc 深度分析（2026-08-03）
- [x] 重核全部方法的开源状态（2026-08-03）
- [ ] **优先实验：给 Reloc3r 换上 MegaLoc 共视性检索做 A/B**（可跑、零训练成本、能验证 MultiLoc 的一条独立贡献）
- [ ] 后续优先创建 `reproductions/visual-localization/reloc3r/README.md`
- [ ] 监控 Reloc-VGGT / FastForward / MultiLoc 代码 release（每次回访重核：两个 Niantic org 仓库列表、`nianticspatial/fastforward` 是否转公开、项目页注释是否解开、MultiLoc 是否建仓）

## Sources

- Reloc-VGGT paper: <https://arxiv.org/abs/2512.21883>
- Reloc-VGGT GitHub: <https://github.com/dtc111111/Reloc-VGGT>
- Reloc3r paper: <https://arxiv.org/abs/2412.08376>
- Reloc3r GitHub: <https://github.com/ffrivera0/reloc3r>
- MARePo paper: <https://arxiv.org/abs/2404.09884>
- MARePo project/GitHub: <https://nianticlabs.github.io/marepo/> / <https://github.com/nianticlabs/marepo>
- ACE paper/project/GitHub: <https://arxiv.org/abs/2305.14059>, <https://nianticlabs.github.io/ace/>, <https://github.com/nianticlabs/ace>
- FastForward paper/project: <https://arxiv.org/abs/2510.00978>, <https://nianticspatial.github.io/fastforward/>（ICLR 2026；仓库 `nianticspatial/fastforward` 尚未公开，404）
- MultiLoc paper: <https://arxiv.org/abs/2603.27170>（无仓库）
- 本地深度分析：[FastForward](../../papers/visual-localization/2026-fastforward.md)、[MultiLoc](../../papers/visual-localization/2026-multiloc.md)、[Reloc-VGGT](../../papers/visual-localization/2026-reloc-vggt.md)
- Map-Free paper/repo: <https://arxiv.org/abs/2210.05494>, <https://github.com/nianticlabs/map-free-reloc>
- MASt3R paper/repo: <https://arxiv.org/abs/2406.09756>, <https://github.com/naver/mast3r>

## 7. 2026-11-30 补充：场景参数、度量锚点和拒绝机制

新增四篇后，“前馈”必须拆开表述：骨干一次前向，不等于免建图、免求解器或免每场景学习。下表以实际输入和部署准备分型，不沿用旧表的全局推荐顺序；旧方法代码核查仍保留各自 2026-08-03 时点。

| 方法 | 新场景准备与查询条件 | 位姿形成方式 | 公开状态（2026-11-30） |
|---|---|---|---|
| [ACE-G](../../papers/visual-localization/2025-ace-g.md) | 用带位姿 RGB 优化地图码；查询只需图像与地图码 | DINOv2 + 共享回归器预测场景坐标，筛选后 PnP/RANSAC | 建图/定位和预训练头公开，跨场景预训练未公开；代码非商业，权重独立许可未知 |
| [GRLoc](../../papers/visual-localization/2025-grloc.md) | 本场景真实/3DGS 合成图训练；查询单图；精修另需场景模型 | 射线与规范点图双分支 + 两个 Kabsch；GRLoc-ref 另加 3DGS 精修 | 本次未找到可确认的官方仓库/权重，许可未知；不据搜索缺失推断全球不存在 |
| [L³](../../papers/visual-localization/2026-l3.md) | 无新场景参数训练；需要已知内参及度量位姿参考图，查询也需内参 | 冻结 π³ 在线点云；参考三角化和轨迹一致性恢复尺度，结构优化 + PnP | 方法官方代码/权重未确认；基础骨干开放不等于本方法训练或推理实现开放 |
| [RIC-Loc](../../papers/visual-localization/2026-reference-induced-consensus.md) | 无新场景训练；检索地图系带位姿/标定参考图；轨迹重投影用预测内参 | 冻结 VGGT；逐参考诱导位姿，稳健旋转/中心共识；协方差与离散度只作筛选 | 方法核心源码、评估及测试公开，未见仓库 LICENSE；VGGT/MegaLoc 权重与许可需分别检查；无方法训练阶段 |

### 同一论文中的证据与资源条件

- **ACE-G 表 1/4**：Indoor-6 五分钟组，25 cm/5° 成功率 95%，ACE 70%；但 Cambridge 平均场景中位平移为 35.1 cm，ACE 25.1 cm。强编码器、回归头和跨场景预训练共同改变，不能把收益全部归因地图码设计。地图码容量也不等于包括共享模型、参考资源在内的总存储。
- **GRLoc 表 1–3**：7-Scenes 2.75 cm/0.75°，ACE 1.1 cm/0.34°；GRLoc-ref 0.45 cm/0.14° 包含额外精修。Cambridge 四场景平均 37 cm/0.68°，与包含 Court 的五场景平均不可直接混合。Shop 去掉域适配为 33 cm/1.25°，完整为 15 cm/0.48°；未隔离场景建模成本。
- **L³ 表 1/4**：稠密 7Scenes 为 1.3 cm/0.41°，ACE 1.1 cm/0.34°；12Scenes 仅五参考图为 16.9 cm/2.56°，显示参考稀疏度会改变比较。表中失败横线不提供失败帧数，不能转换成召回率。Cambridge 2.1 s/查询测于 H20，不能与不同硬件的网络前向时间直接排名。
- **RIC-Loc 表 3**：全量严格成功率 7-Scenes 76.5%，同参考 Reloc3r 67.0%；Cambridge 31.1% 对 23.3%，而 hloc 68.8%。它优于某前馈基线不等于优于结构化定位。各数据集严格阈值不同，详见单篇 §4。

### RIC-Loc 的覆盖率不能从表中省去

NAVER-B2/B1 协方差可用率仅 47.3%/74.7%（Table S5），在可用样本内的 AUROC、风险或中位误差不能当作全部查询性能。Table 4 全量 0.25 m/2° 召回分别 24.0%/40.5%，不合格和拒绝计失败；中位误差列却只取可用子集，分母不同。联合可靠性分数也非总是优于单协方差：NAVER 上配对结果为负；其绝对协方差仍过度自信约 4–6 倍，不能解释为已校准安全置信区间。

这些工作共同表明：参考位姿、尺度、相机标定及参考共视性是资源；把它们放在查询输入而不写进模型权重，没有消除其获取成本。报告时至少同时列新场景准备、总查询耗时、全量成功率、拒绝率与条件集精度，再谈方法取舍。
