---
type: paper-analysis
title: 'Anchor3R: Streaming 3D Reconstruction with Transient Anchors for Long-Horizon
  Visual Mapping'
short_name: Anchor3R
year: 2026
venue: 'CoRL 2026'
arxiv: https://arxiv.org/abs/2606.05035
paper_url: https://arxiv.org/html/2606.05035
code: https://github.com/polar-explorer/Anchor3R
github: https://github.com/polar-explorer/Anchor3R
open_source: true
license: 'VGGT License v1; third-party terms apply'
training_open_source: false
oss_last_checked: '2026-11-30'
direction:
- 3d-reconstruction
method_family: [streaming-3d-reconstruction, pose-graph]
tasks: [camera-pose-estimation, dense-reconstruction]
datasets: [KITTI, VBR, TUM RGB-D, Oxford Spires, Waymo, 7Scenes, Virtual KITTI]
metrics: [ATE, RRE, RTE, Chamfer Distance, F1]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Chinese Academy of Sciences, University of Chinese Academy of Sciences, Horizon Robotics, HKUST-GZ]
key_idea: '以当前帧为临时锚点预测窗口相对位姿和局部点图，再用运动图恢复全局轨迹。'
supersedes: []
builds_on: [2025-vggt]
prerequisites: [basics-3d-geometry#point-map, basics-3d-geometry#scale-ambiguity, basics-deep-learning#attention]
updated: '2026-11-30'
---

# Anchor3R: Streaming 3D Reconstruction with Transient Anchors for Long-Horizon Visual Mapping

> 基于 arXiv v2 和 2026-11-30 官方代码核验；未独立运行模型。

## 前置知识

- [点图](../../learning/basics-3d-geometry.md#point-map)：理解当前帧逐像素局部三维输出。
- [尺度不确定性](../../learning/basics-3d-geometry.md#scale-ambiguity)：理解共同尺度训练、Sim(3) 评估和非米制输出。
- [注意力](../../learning/basics-deep-learning.md#attention)：理解图像缓存与临时位姿查询的交互。

## 结论先行

- 每个窗口改以当前帧为临时锚点，预测局部相对位姿，网络不必在注意力中持续携带全局坐标系（§3.1）。
- 仅缓存图像侧状态；位姿查询随窗口重建，减少旧坐标系状态跨窗口混入（§3.2、Table 5）。
- KITTI 表 1 的 Sim(3) 对齐平均 ATE：严格在线 40.89 m，LongStream 51.90 m；加入闭环离线优化后为 25.03 m，不能把它当作在线成绩。
- 48 帧训练可处理超过万帧序列；论文报告完整模型 12.7 FPS、峰值 GPU 显存 11.9 GB，但图和点图存储仍随序列增长（§4.3）。
- 官方公开推理及评估代码与权重，不公开训练；发布检查点与论文检查点的结果略有差异，离线检索器也与论文描述不同。

## 1. 这篇论文解决什么问题？

长时在线视觉建图需要持续估计相机运动与场景几何，同时控制计算和显存。论文 §1 指出，持续维护历史坐标系会让局部几何推理与坐标系传播耦合，并可能产生早期锚点注意力偏置及累计漂移。

输入为连续图像帧；方法在当前帧坐标系中预测窗口内相对位姿和局部点图，再利用重叠窗口的相对位姿图恢复轨迹并对齐局部几何。在线轨迹更新和可选的离线闭环优化应分开理解。

## 2. 方法概览

数据流：图像流 → DINOv2 图像 token → 当前参考帧与历史源帧的分组位姿查询 → 窗口相对位姿及当前帧点图 → 重叠窗口构图 → 在线位姿估计；可选闭环检索和离线运动平均 → 全局点图对齐。

### 2.1 架构解析

![Anchor3R 架构](../../assets/3d-reconstruction/2026-anchor3r/figure-1.png)

图：arXiv:2606.05035，*Anchor3R: Streaming 3D Reconstruction with Transient Anchors for Long-Horizon Visual Mapping*，Figure 2。

1. **图像编码**：DINOv2 提取当前图像 patch token；历史窗口帧提供缓存图像状态。
2. **查询初始化**：窗口每帧各有一个 pose token 和 31 个 register token；当前帧采用 reference 模板，其他帧采用 source 模板，明确相对坐标系。
3. **交替注意力**：解耦帧注意力更新当前图像并让每组查询读取对应帧；当前中心窗口注意力联合当前 patch 与窗口查询，读取窗口图像侧键值。
4. **双头输出**：camera head 联合解码所有窗口相对位姿；DPT 风格 point head 从多层图像特征预测当前帧局部点图和置信度。
5. **图恢复**：窗口前移后，重叠观测构成冗余相对边；在线聚合先前位姿得到当前位姿，离线可插入闭环帧并优化整图，最终用全局位姿变换点图（§3.2–3.4）。

### 2.2 核心原理

固定首帧坐标系要求远离首帧的预测持续依赖历史状态；当前中心坐标系使每次神经预测集中处理局部相对几何，跨时间的一致性转交显式运动图。此设计并不自动消除漂移：在线结果依然依赖历史估计，长程纠偏需要可用闭环和全局优化。

![窗口注意力对比](../../assets/3d-reconstruction/2026-anchor3r/figure-3.png)

图：arXiv:2606.05035，*Anchor3R: Streaming 3D Reconstruction with Transient Anchors for Long-Horizon Visual Mapping*，Figure 3；固定首帧基线持续关注首帧，本文的注意力支持随窗口前移。

图像条件化状态作为可复用视觉证据缓存；与某个当前参考系绑定的位姿查询每个窗口重新生成。Table 5 比较保留/去除查询缓存，支持这一设计，但并非证明所有场景均改善。

与 VGGT 的多视图全局联合预测相比，本文改变了预测参考系、缓存与后端接口；与 STream3R 类历史固定 gauge 流式预测相比，将局部测量与全局坐标恢复显式分开。由多条窗口边形成图使闭环可作为额外测量，而不是直接修改网络的单条输出轨迹。

### 2.3 关键公式解析

**局部相对变换**（§3.1，式 1）：

$$
\mathcal W_t=\{\max(1,t-W+1),\ldots,t\},\quad
T_{i\leftarrow t}=T_iT_t^{-1},\quad T_{t\leftarrow t}=I.
$$

其中 $t$ 是当前帧， $W$ 是窗口长度， $i$ 是窗口内帧， $T\_i$ 是世界到帧 $i$ 的位姿； $T\_{i\leftarrow t}$ 将当前相机坐标变换到帧 $i$。重叠窗口对同一帧产生多条相对测量。

**离线旋转与位置平均**（§3.4，式 2）：

$$
\min_{\{R_i\}}\sum_{(i,t)\in\mathcal E}\rho_R\!\left(\left\|\operatorname{Log}(\hat R_{i\leftarrow t}^{\top}R_iR_t^{\top})\right\|_2\right),\quad
\min_{\{c_i\}}\sum_{(i,t)\in\mathcal E}\|c_i-c_t+\hat v_{i,t}\|_1.
$$

$\mathcal E$ 为预测及闭环边； $R\_i,c\_i$ 为待求全局旋转和相机中心； $\hat R\_{i\leftarrow t}$ 为预测相对旋转， $\hat v\_{i,t}$ 为转换到世界方向的相对位移； $\rho\_R$ 为鲁棒代价， $\operatorname{Log}$ 为旋转群到李代数映射。论文用 IRLS 求旋转、ADMM 求位置，第一帧固定 gauge。

**共同尺度与多任务监督**（§3.5）：

$$
s^*=\arg\min_s\sum_t\|X_t^{\mathrm{local}}-s\hat X_t^{\mathrm{local}}\|_1,\qquad
\mathcal L=\lambda_{\mathrm{cam}}\mathcal L_{\mathrm{cam}}+\mathcal L_{\mathrm{pmap}}.
$$

$X\_t^{\mathrm{local}}$ 与 $\hat X\_t^{\mathrm{local}}$ 分别为真值和预测局部点图； $s^*$ 是对齐尺度，同样作用于预测平移； $\mathcal L\_{\mathrm{cam}}$ 监督相对旋转四元数与缩放后平移， $\mathcal L\_{\mathrm{pmap}}$ 包含置信度加权点图误差、梯度正则和对数置信度项， $\lambda\_{\mathrm{cam}}$ 是权重。共同尺度约束使相机与点图的尺度相容，但不保证米制尺度。

### 2.4 训练与推理细节

- **训练**：VGGT 初始化、24 层、约 1.2B 参数；每样本展开 48 帧，活跃窗口 $W=10$，每查询组 1 个 pose 和 31 个 register token。
- **优化**：AdamW、余弦衰减、峰值学习率 $10^{-4}$、预热 2k 步，总计 80k 步；32 张 NVIDIA A800，约 12 天。图像长边不超过 518 像素，并进行宽高比扰动；论文未给样本总数及损失权重具体值。
- **训练数据**：WildRGB、ScanNet、HyperSim、Mapillary、Replica、Mapfree、TartanAir、MVS-Synth、Virtual KITTI、Aria Synthetic Environments、Spring、Waymo Open、BlendedMVS、Co3Dv2、MegaDepth、DL3DV。无序数据按位姿采样重叠序列，视频随机间隔采样并块打乱；确切版本及各来源配比未知。
- **在线**：顺序处理帧；对各历史邻帧形成当前旋转与中心候选，分别使用李代数中位数和逐坐标中位数。严格在线不做闭环检测或重插帧。
- **论文离线**：每 5 帧选关键帧，用 NetVLAD 检索 top-3 并过滤时间邻近匹配，将候选作为临时锚点重新预测长程边，再做运动平均（§4.1）。发布版采用 SALAD/DINOv2，必须记录该协议差异。

## 3. 关键贡献

1. 以短暂当前帧 gauge 表达多帧相对位姿，使前馈局部几何测量可累积成显式运动图。
2. 将可复用的图像缓存与每窗口重建的位姿查询解耦，避免直接跨 gauge 沿用位姿查询。
3. 将重叠窗口边用于在线鲁棒聚合，并通过可选闭环与运动平均进行全局漂移重分配。

## 4. 实验与证据

| 维度 | 原文设置 |
|---|---|
| 位姿数据 | KITTI、VBR、TUM RGB-D、Oxford Spires、Waymo；主评估序列不用于训练，Waymo 使用官方训练集的留出子集 |
| 重建数据 | 7Scenes、TUM RGB-D；点云做 Sim(3) 对齐后计算 CD 与 F1@0.25 |
| 对照 | CUT3R、STream3R、StreamVGGT、LongStream，及 VGGT-Long、MASt3R-SLAM 等优化方法 |
| 诊断 | Virtual KITTI、ViT-Small；窗口长度、位姿缓存、注意力以及闭环后端 |
| 指标 | ATE 越低越好；诊断包含 RRE、RTE；点云 CD 越低越好、F1 越高越好 |

### 4.1 效果与性能解析

**长轨迹位姿。** Table 1 对每条 KITTI 轨迹作相似变换对齐；在线 Anchor3R 平均 ATE 40.89 m，LongStream 51.90 m；离线加入闭环后为 25.03 m。失败案例排除在平均值外，因此比较各方法平均值时必须同时检查失败数。各方法不都采用相同后端，不能将离线优化的全部收益归因于网络。

Table 2 的 VBR 七条轨迹约 8,815–18,846 帧，在线平均 ATE 76.21 m，离线 19.60 m；Pi3-Chunk 为 63.38 m。因此在线并非该表最优，离线收益与数据中的重访机会有关。Table 3 的在线 TUM/Oxford Spires/Waymo ATE 分别为 0.091/17.661/0.425；LongStream 为 0.076/19.815/0.737，室内 TUM 并非本文占优。

**稠密重建。** Table 4 的 7Scenes CD/F1 为 1.848/0.707，LongStream 为 2.260/0.641；TUM 为 0.108/0.933，MASt3R-SLAM 为 0.057/0.954。点云和轨迹均经过 Sim(3) 对齐，不能据此声称原始输出具有米制精度。

**缓存和窗口。** Table 5 的 vKITTI 五场景平均 ATE：带位姿查询缓存 3.517，不带 2.642；RTE 0.146→0.097，RRE 0.092→0.090，但 scene 06 的 ATE 从 0.285 增至 0.424。窗口 5→10 的平均 ATE/RRE/RTE 从 3.23/0.12/0.15 降到 2.64/0.09/0.10；增至 15 后为 2.55/0.08/0.10，速度从 27.5 降至 22.9 FPS。此为 ViT-Small 消融，不等同完整模型性能。

**性能边界。** §4.3 报告完整模型 12.7 FPS、峰值 11.9 GB；到 10k 帧 GPU 显存近似恒定、运行时间近线性；CPU/磁盘累积图和点图线性增长。论文报告离线运动平均 12k 帧 11.88 秒、18.8k 帧 17.24 秒，硬件细节未明确。发布 README 的 chunk_size=1 显存 8.2 GB 是另一实现配置，不能直接与论文数值混用。

**闭环对照。** 论文 §4.3 给 LongStream 和 VGGT 施加相同关键帧间隔 5 和运动平均后端：Anchor3R 在 VBR 分别赢 7/7 和 6/7 条序列；这一控制支持网络测量质量有贡献，但不是严格在线性能比较。

## 5. 局限与风险

- **原文 §5**：历史点图首次预测后不更新；相对尺度不一致可能损害运动平均；未专门评测高度动态场景，也未在真实机器人部署。
- **原文 §5**：闭环检索和全局对齐与网络分离，并非端到端学习的全局建图。
- **推断**：少重访、弱纹理、遮挡或错误闭环可能减少约束有效性或引入错误；真实场景还需验证闭环误检和尺度变化。
- **工程风险**：完整输出与离线检索/图优化并非恒定内存；发布版初始化首 10 帧为一个 chunk，即使后续 `chunk-size=1` 也不是从第 1 帧开始逐帧输出。
- **数据与许可**：各训练集授权、精确版本及混合比例需分别确认；代码与权重许可不同，第三方组件另有授权要求。

## 方法谱系

- 基于 [VGGT](2025-vggt.md)：论文明确使用其初始化、24 层交替注意力主干及多任务监督思路；Anchor3R 增加当前中心查询、局部相对位姿图与流式处理。并非声称替代 VGGT 的全部多视图任务。

## 6. 与相似方法对比

| 方法 | 输入与输出 | 监督与任务 | 主要差异和限制 |
|---|---|---|---|
| Anchor3R | 顺序 RGB → 当前局部点图、窗口相对位姿图、在线轨迹；可选离线闭环 | 相对相机与点图监督；长程视觉建图 | 图像侧缓存、临时 gauge；离线闭环依赖检索，局部点图不重估 |
| [STream3R](2025-stream3r.md) | 顺序 RGB → 流式相机及几何 | 几何监督；流式重建 | 历史固定参考/因果状态；论文 §4.3 以其类似架构分析首帧注意力偏置 |
| [StreamVGGT](2025-streamvggt.md) | 顺序 RGB → 流式相机及几何 | 从双向 VGGT 蒸馏；流式重建 | 因果缓存与教师蒸馏；非本文的临时查询加显式相对运动图 |
| [VGGT](2025-vggt.md) | 多视图图像 → 联合相机及点图等几何 | 多任务几何监督；多视图重建 | 非同一严格流式协议；作为初始化来源而不是在线闭环系统 |

详见既有 [流式三维重建对比](../../comparisons/3d-reconstruction/streaming-3d-reconstruction.md)；跨论文、不同数据与在线/离线协议的指标不直接排名。

## 7. 复现判断

- **仓库**：https://github.com/polar-explorer/Anchor3R ，2026-11-30 浅克隆并检查完整跟踪文件树，commit `b2aa0ecec5f7f47ae03d08345007ecca7666f82c`。README 自报 CoRL 2026 接收。
- **核心代码**：`anchor3r/model/stream_aggregator.py` 实现窗口、查询和缓存；`model/heads/camera.py`、`model/heads/dpt_head.py` 实现两类预测头；`runtime/inference.py` 与 `geometry/camera.py` 提供推理和几何；`loop/retrieval.py` 实现 SALAD 检索。`scripts/evaluate_trajectory.py` 提供轨迹评估。源码存在不代表本次已运行或确认论文数字。
- **训练**：仓库 `docs/REPRODUCIBILITY.md` 明确不提供训练代码；完整树没有 Anchor3R 训练入口、训练配置及优化器状态。数据版本、精确拆分和配比未公开，论文原始训练目前无法完整复现。
- **权重**：Hugging Face `polar-explorer/Anchor3R` 公开非 gated，包含 `Anchor3R.pt`；固定 revision `aae563ce2831699554b5f83bf1c5e31775959d49`，仓库记录 SHA256 `41771b2295fdace078fe391a62276f0ee671d44af72cc290b6c3e2bfad23d3eb`。未下载大权重或验证哈希；维护者说明该版本与论文 checkpoint 结果略有差异。
- **配置差异**：论文 §3.5 称每组 1 个 pose 加 31 个 register token；发布版 `anchor3r/configs/infer.yaml` 设 `num_pose_tokens: 16`。两者对结果的影响未知，需按所用 checkpoint 的配置核对。
- **许可**：代码原创部分默认 VGGT License v1，第三方代码依各自许可；模型卡列权重 Apache-2.0。额外 SALAD/DINOv2 权重及训练数据需另核授权。
- **复现路径**：获取授权数据和对应检查点，先以在线模式和 `--chunk-size 1` 处理有序图像；按数据集选择标定裁剪（KITTI）或中心裁剪（VBR），记录帧数、模型修订、硬件和峰值显存。输出为 world-to-camera，反变换后按 Sim(3) 评估相机中心；离线需要显式启用闭环并提供额外权重。官方检索器 SALAD 与论文 NetVLAD 不同，不能假设闭环边一致。
- **本次验证**：仅核查论文、公开代码、仓库树和模型元数据；未下载权重、跑推理或复现表格。

## 8. 后续动作

- [ ] 需要部署决策时，在目标长序列上比较在线与闭环轨迹，记录重访次数、错误闭环、GPU 峰值与 CPU/磁盘增长。
- [ ] 需要论文数字对齐时，先确认原论文检查点与 NetVLAD 检索协议是否可获得，再决定是否投入完整评测。

## 来源与核验记录

- 论文原文 v2（§3–5、附录 A–F）：https://arxiv.org/html/2606.05035v2
- 摘要与版本：https://arxiv.org/abs/2606.05035
- 官方源码及固定版本：https://github.com/polar-explorer/Anchor3R/tree/b2aa0ecec5f7f47ae03d08345007ecca7666f82c
- 训练与复现限制：https://github.com/polar-explorer/Anchor3R/blob/b2aa0ecec5f7f47ae03d08345007ecca7666f82c/docs/REPRODUCIBILITY.md
- 发布权重及许可：https://huggingface.co/polar-explorer/Anchor3R/tree/aae563ce2831699554b5f83bf1c5e31775959d49
- 核验日期：2026-11-30；表中均为论文报告值，非独立实验。
