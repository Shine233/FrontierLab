---
type: paper-analysis
title: 'GeoWorldAD: Geometry World Action Model for Autonomous Driving'
short_name: GeoWorldAD
year: 2026
venue: ''
arxiv: https://arxiv.org/abs/2607.17521
paper_url: https://arxiv.org/html/2607.17521
code: 'https://github.com/wyddmw/GeoWorldAD'
github: 'https://github.com/wyddmw/GeoWorldAD'
open_source: false
license: 'MIT (仓库现有内容；权重许可未知)'
training_open_source: false
oss_last_checked: '2026-11-30'
direction:
- world-models
method_family: [geometry-world-action-model, trajectory-planning]
tasks: [autonomous-driving-planning, future-depth-prediction, video-geometry-reconstruction]
datasets: [NAVSIM, OpenScene, nuScenes, ParallelDomain, RealDriveSim, KITTI]
metrics: [PDMS, EPDMS, NC, TTC, EP, AbsRel]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Nanyang Technological University, Xiaomi EV, Zhejiang University]
key_idea: '以自车坐标系多层几何和未来几何 token 逐步细化驾驶轨迹。'
supersedes: []
builds_on: [2025-streamvggt]
prerequisites: [basics-3d-geometry#point-map, basics-deep-learning#attention, basics-deep-learning#training-paradigms]
updated: '2026-11-30'
---

# GeoWorldAD: Geometry World Action Model for Autonomous Driving

## 前置知识

- [深度图与点图](../../learning/basics-3d-geometry.md#point-map)：理解逐帧自车坐标系中的几何监督。
- [注意力](../../learning/basics-deep-learning.md#attention)：理解未来查询读取当前几何及轨迹查询读取几何。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：区分重建、未来深度与轨迹监督。

## 结论先行

- 论文把流式视频几何主干改成自车对齐表示，让点图和规划轨迹的坐标约定一致，而不是只加一个深度输入。
- 当前多尺度几何提供空间约束，未来几何 token 提供两秒内的场景演化线索；规划器分五步细化 64 条轨迹。
- 表 3 中加入未来几何后，NAVSIM v1 的 EP 从 82.6 升到 85.9，PDMS 从 89.3 升到 91.0；这是作者报告的受控消融，不等于实车安全保证。
- 官方仓库截至 2026-11-30 仅有说明、图和 MIT 许可；训练代码、推理代码和权重均未发布，无法独立复现。

## 1. 这篇论文解决什么问题？

- **问题**：仅靠图像特征或当前帧几何规划，在动态交通中难以同时表达空间约束和未来变化。
- **输入**：连续四帧视频及自车速度、转向状态和高层驾驶指令；输出是未来四秒的八个带航向轨迹点。
- **对象**：自动驾驶场景中的轨迹规划，附带视频几何重建和未来深度训练任务。
- **差异**：预测未来几何潜表示以直接指导规划，不是生成未来 RGB 视频或仅在单层当前几何上规划（§1–3）。

## 2. 方法概览

视频 → EgoStreamVGGT 多尺度自车几何 → 未来几何查询预测 + 当前几何分层聚合 → 候选轨迹逐步细化 → 打分选取。未来深度及重建解码器用于辅助训练，规划推理不需要它们。

### 2.1 架构解析

![GeoWorldAD 架构](../../assets/world-models/2026-geoworldad/figure-2.png)

图：arXiv 2607.17521v2，*GeoWorldAD: Geometry World Action Model for Autonomous Driving*，Fig. 2；图中省略重建和深度解码器。

1. **视频几何模型**：DINOv2 将每帧分块编码，24 层时空 Transformer 的第 4、11、17、23 层输出多尺度 token；DPT 头预测深度、点图，相机 token 预测相机参数。
2. **EgoStreamVGGT**：点图在各自帧的 ego-camera 坐标系表达，相机姿态表示相邻帧间变换；原始 StreamVGGT 使用首帧固定参考系。
3. **几何世界模型**：四个未来时段各有 64 个可学习 token。它们依次跨注意力读取四层当前几何与自车状态，再用因果自注意力聚合先前时段；训练时由共享 DPT 深度头预测未来深度。
4. **几何动作模型**：64 组轨迹查询依次读取四层当前几何，经过共享 MLP 解码；第五次读取未来 token 后再细化。最终时序池化和 MLP 为候选打分。

![几何聚合策略](../../assets/world-models/2026-geoworldad/figure-3.png)

图：arXiv 2607.17521v2，*GeoWorldAD: Geometry World Action Model for Autonomous Driving*，Fig. 3；比较一次聚合、多次末层聚合、四层逐级聚合。

### 2.2 核心原理

- 自车参考系让运动中的车辆规划坐标和每帧点图使用一致的局部约定；这并不意味着不同时间的点图天然处于同一个静态世界坐标系。
- 浅层和深层 token 分别可能携带局部边界与更大范围结构；逐层聚合给轨迹反复吸收几何信息的机会。具体语义解释是论文动机，不能仅凭 token 层号证明。
- 未来 token 按时段因果交互，压缩未来信息；深度是训练监督，规划使用潜在 token，不依赖先解码未来深度图。
- 相比 DVGT-2 的几何规划路线，这里额外建模未来几何并分阶段细化；相较 Epona 的视频生成联合规划，输出方向和监督目标不同（§2、§3、附录 A.3）。

### 2.3 关键公式解析

**多层几何与未来查询**（原文式 1、3）：

$$\mathcal G_t=(G_t^4,G_t^{11},G_t^{17},G_t^{23}),\quad Q_{\rm fut}\leftarrow\operatorname{CausalSelfAttn}(\operatorname{CrossAttn}(Q_{\rm fut},[G_t^\ell;E_{\rm ego}])).$$

其中 $t$ 是当前时刻， $G\_t^\ell$ 是第 $\ell$ 层的几何 token， $Q\_{\rm fut}$ 是分时段未来查询， $E\_{\rm ego}$ 是自车状态嵌入，方括号表示拼接。对四个选定层迭代更新；因果掩码使未来时段只访问自身及更早时段。

**未来深度监督**（原文式 5，保留其记号）：

$$L_{\rm wm}=\sum_{i=t+1}^{t+K}\|\Sigma_i^D\odot(D_i-\hat D_i)\|+\|\Sigma_i^D\odot(\nabla D_i-\nabla\hat D_i)\|-\alpha\log\Sigma_i^D.$$

 $K=4$， $D\_i$ 为预测深度， $\hat D\_i$ 为真值， $\Sigma\_i^D$ 为预测置信度， $\nabla$ 为空间梯度， $\odot$ 为逐元素乘； $\alpha$ 控制置信度项。原文未明确此式范数的具体归约及 $\alpha$ 数值；未来深度损失不更新共享 DPT 深度头。

**轨迹监督**（原文式 6–7）：

$$L_{\rm traj}^{(j)}=\min_{r\in\{1,\ldots,R\}}\|P_r^{(j)}-\hat P_{\rm gt}\|_1,\qquad L_{\rm traj}=\sum_{j=1}^{N_{\rm ref}}\lambda_j L_{\rm traj}^{(j)}.$$

 $P\_r^{(j)}$ 是第 $j$ 次细化的第 $r$ 个候选， $\hat P\_{\rm gt}$ 是真值轨迹； $R=64$， $N\_{\rm ref}=5$， $\lambda\_j$ 对较早阶段指数降权。每阶段只以最接近真值的候选计算轨迹损失。

**打分目标与联合损失**（原文式 8–9）：

$$S_{\rm gt}=\mathrm{NC}\cdot\mathrm{DAC}\cdot\frac{5\mathrm{EP}+5\mathrm{TTC}+2\mathrm{Comf}}{12},\quad L=L_{\rm traj}+L_{\rm score}+L_{\rm recon}+L_{\rm wm}.$$

NC 是无责任碰撞，DAC 是可行驶区域合规，EP 是进度，TTC 是碰撞时间，Comf 是舒适度；目标由 NAVSIM 模拟器获得，打分头使用二元交叉熵。 $L_{\rm recon}=L_{\rm camera}+L_{\rm depth}+L_{\rm pmap}$，分别约束相机、深度和点图。

### 2.4 训练与推理细节

- **阶段一**：从 StreamVGGT 权重初始化，用 OpenScene、nuScenes、ParallelDomain、RealDriveSim 按 10:10:1:1 采样训练 23K 步，监督相机、深度、点图。
- **阶段二**：从阶段一分两支并行训练。未来分支以四帧输入预测未来两秒四帧深度，在 OpenScene 训练 47K 步，同时保留重建监督；规划分支在 NAVSIM navtrain 训练 32K 步，得到仅用当前几何的 GeoAD。
- **阶段三**：合并两支，未来几何聚合块的输出投影零初始化以保持初始规划行为，再在 navtrain 训练 64K 步。
- **优化**：AdamW，全局 batch 64，32 张 NVIDIA H20；前两阶段学习率 $10^{-4}$，第三阶段 $10^{-5}$，余弦调度。论文未给完整训练样本数、数据预处理与全部优化超参。
- **推理**：四帧及状态 → 几何 token → 当前与未来几何迭代细化 → 候选打分选轨迹。八个 waypoint 覆盖四秒；航向通过 tanh 限定在 $[-\pi,\pi]$。具体延迟、显存和参数量未报告。

## 3. 关键贡献

1. 把流式几何重建从首帧参考系改成逐帧自车对齐几何，服务规划坐标。
2. 用带因果时序约束的潜在未来几何查询和未来深度监督表示场景演化。
3. 多尺度当前几何与未来几何共同驱动多候选轨迹的迭代细化及评分。

## 4. 实验与证据

| 维度 | 原文证据 |
|---|---|
| 规划数据 | NAVSIM v1/v2 navtrain 训练、navtest 评测，表 1–4 |
| 几何数据 | OpenScene、nuScenes、ParallelDomain、RealDriveSim；KITTI 另用于深度评价，表 5 |
| 指标 | NC、DAC、TTC、EP、舒适度、PDMS / EPDMS；深度 Abs Rel 和 $\delta<1.25$ |
| 主结果 | v1 PDMS 91.0；v2 EPDMS 90.4，表 1–2 |
| 消融 | 当前几何 GeoAD 与完整模型、参考系和重建监督、几何聚合策略，表 3–4、6 |
| 失败案例 | 正文未给规划失败案例或真实道路部署统计 |

### 4.1 效果与性能解析

- **主表**：v1 navtest 的 GeoWorldAD 91.0 高于 EponaV2 90.4 和 DVGT-2 90.3；但表 1 中使用结构化辅助监督的 iPad 为 91.7，因此不能称整表第一。v2 为 90.4，DVGT-2 为 89.6（表 1–2）。
- **未来几何消融**：GeoAD → GeoWorldAD，v1 EP 82.6 → 85.9、PDMS 89.3 → 91.0；v2 EP 86.3 → 89.1、EPDMS 87.6 → 90.4，NC 均 98.9 → 99.0（表 3）。结果支持组合有效，但不同训练阶段和模型容量也应纳入解释。
- **自车对齐及重建**：表 4 的原始 StreamVGGT + 重建为 84.8，EgoStreamVGGT 无重建为 87.3，加重建为 89.3；前两行同时改变参考系与监督，不能把 2.5 分全部归因于参考系。
- **聚合策略**：24 层一次、末层四次、四层四次的 PDMS 分别为 87.6、88.2、89.3（表 6）；层数和迭代数共同变化，不能视为严格单因素实验。
- **深度**：nuScenes Abs Rel 从 StreamVGGT 的 0.265 降到 EgoStreamVGGT 的 0.117（表 5）；这是深度评测，不是规划分数。
- **协议与效率**：v1 是 4 秒、10 Hz 非反应式仿真，论文称 v2 使用反应式交通；不同数据、传感器、监督和模型配置限制跨方法因果归因。论文未报告规划 FPS、参数量或显存。

## 5. 局限与风险

- **作者明确限制**：虽然几何主干支持连续流，当前规划器使用固定长度视频片段；规划端 KV cache 尚未集成（§5）。
- **推断**：未来潜变量受到数据分布、遮挡和深度监督质量影响，不能保证罕见交互或长时预测；仅两秒未来几何也不覆盖全部四秒规划时域。
- **评测风险**：NAVSIM v2 支持反应车辆，但自车只提交一次整段规划、不接收更新环境再决策；不是完整滚动闭环。指标不能替代真实交通、传感器故障或实车验证，训练和推理细节尚不完整。
- **许可风险**：仓库 MIT 只覆盖其现有内容；论文 CC BY-NC-SA 4.0，权重尚未发布、许可未知；数据各自受原始条款约束。

## 方法谱系

论文以 [StreamVGGT](../3d-reconstruction/2025-streamvggt.md) 初始化几何骨干，将首帧参考系改为逐帧 ego-camera 几何，并追加未来几何和动作模型；这是明确的骨干与训练继承。DINOv2 和 DiffusionDrive 暂无对应独立条目，不虚构链接。

## 6. 与相似方法对比

| 方法 | 输入与输出 | 监督与差异 | 适用与限制 |
|---|---|---|---|
| GeoWorldAD | 视频与自车状态 → 多候选轨迹 | 当前点图/深度和未来深度辅助监督；未来几何潜变量直接指导规划 | 研究几何约束的规划；代码权重未发布 |
| [Epona](2025-epona.md) | 视频和动作条件 → 未来视频及轨迹 | 联合未来视觉生成与规划，非本方法的自车几何 token 主路线 | 需要视频生成与规划；输入、训练配置不同 |
| [World4Drive](2025-world4drive.md) | 视觉观测与驾驶意图 → 候选轨迹选择 | 深度构造空间位置先验，潜在未来表征用于选择；目标与训练协议不同 | 研究潜空间轨迹评分；不应直接跨协议排名 |
| [GeoDrive](2025-geodrive.md) | 输入场景和指定动作 → 可控视频 | 显式几何辅助视频编辑；不输出规划轨迹 | 反事实视频合成，不是规划器 |

方向与目标的已有比较见 [驾驶世界模型目标对比](../../comparisons/world-models/driving-world-model-objectives.md)。

## 7. 复现判断

- **官方仓库**：https://github.com/wyddmw/GeoWorldAD ，检查日期 2026-11-30，HEAD `a84b0398dc1ae2b891857e5e5b1d687de7bc14ea`。
- **完整跟踪文件树**：`README.md`、`LICENSE`、`assets/framework.png`，共 3 个文件；README 声明 inference code、pre-trained model、training code 均 coming soon。
- **核心组件逐项核对**：EgoStreamVGGT、未来几何 Q-Former、轨迹细化与评分头、未来深度及联合训练代码均不在上述文件树；因此不是仅推理开源，而是尚无实现代码。
- **许可**：仓库 LICENSE 是 MIT；论文页面标 CC BY-NC-SA 4.0；模型权重尚未发布，权重许可未知。未发现可用 checkpoint，不能推断权重使用权。
- **数据和训练**：论文列出数据集及三阶段概要，但未发布数据处理、配置、训练脚本、完整参数或训练权重。各数据集可用性与许可须分别核对，不能假定全部可自由取得。
- **复现结论**：论文级架构可用于研究设计，当前无法原样运行或验证论文数字。32 张 H20 是作者训练配置，实际最低成本未知；本次未运行模型。

## 8. 后续动作

- [ ] 若代码与权重发布，优先在相同 NAVSIM 设置下对照 GeoAD 与完整模型，检查进度提升及碰撞指标。

## 来源与核验记录

- 论文原文 v2、§3–5、附录 A、表 1–8、图 2–3：https://arxiv.org/html/2607.17521v2
- 摘要与版本：https://arxiv.org/abs/2607.17521
- 官方完整文件树及发布状态：https://github.com/wyddmw/GeoWorldAD/tree/a84b0398dc1ae2b891857e5e5b1d687de7bc14ea
- NAVSIM 交通策略官方说明（检查 2026-11-30）：https://github.com/autonomousvision/navsim/blob/main/docs/traffic_agents.md
- 官方 README 和许可证：https://github.com/wyddmw/GeoWorldAD/blob/a84b0398dc1ae2b891857e5e5b1d687de7bc14ea/README.md 、https://github.com/wyddmw/GeoWorldAD/blob/a84b0398dc1ae2b891857e5e5b1d687de7bc14ea/LICENSE
