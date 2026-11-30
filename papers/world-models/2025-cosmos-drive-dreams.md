---
type: paper-analysis
title: 'Cosmos-Drive-Dreams: Scalable Synthetic Driving Data Generation with World
  Foundation Models'
short_name: Cosmos-Drive-Dreams
year: 2025
venue: ''
arxiv: https://arxiv.org/abs/2506.09042
paper_url: https://arxiv.org/html/2506.09042
code: https://github.com/nv-tlabs/Cosmos-Drive-Dreams
github: https://github.com/nv-tlabs/Cosmos-Drive-Dreams
open_source: true
license: Apache-2.0
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- world-models
method_family: [diffusion, synthetic-data-generation, world-model]
tasks: [driving-video-generation, lidar-generation, data-augmentation]
datasets: [RDS, RDS-HQ, Waymo Open Dataset]
metrics: [F1, LET-AP, mAP, minADE]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [NVIDIA]
key_idea: '以布局控制、多视角视频生成与筛选构建驾驶合成数据，增强下游感知和策略训练。'
supersedes: []
builds_on: []
prerequisites: [basics-3d-geometry#camera-model, basics-deep-learning#attention]
updated: '2026-11-30'
---

# Cosmos-Drive-Dreams: Scalable Synthetic Driving Data Generation with World Foundation Models

## 前置知识

- [相机模型](../../learning/basics-3d-geometry.md#camera-model)：将三维地图和目标投影为各相机的控制视频。
- [自注意力](../../learning/basics-deep-learning.md#attention)：联合各视角 token，以学习跨视角关联。

## 结论先行

- 这是**合成数据生成（SDG）管线，不是直接输出控制的规划器**；策略模型是使用生成数据训练的下游模型。
- 结构化地图、物体框和相机轨迹构成布局约束；文本改变天气与时间，生成视频后扩展固定相机阵列视角并过滤明显伪影（§2–3）。
- 表 1 的 RDS-HQ 2k 雨天车道 F1 从 0.458 提升至 0.506；表 2 中多视角检测并非合成比例越大越好。
- 截至 2026-11-30，工具、视频生成调用和 LiDAR 专项后训练公开；视频标注模型和 VLM 过滤的完整实现未在所核仓库确认，不能视为完整训练复现。

## 1. 这篇论文解决什么问题？

驾驶场景的多相机视频、几何标注及罕见天气样本昂贵。输入可以是带 3D 地图、框、轨迹和相机标定的数据，也可以是无标注的公开视频；输出为受布局和文本约束的驾驶视频及可复用标签，另有 LiDAR 生成分支。目标是改善下游模型的数据覆盖，而不是在线规划或证明闭环安全（§1、§3）。

## 2. 方法概览

先以 Cosmos-1 驾驶域后训练得到模型族，再将地图条件、环境文本、多视角扩展与质量过滤连接成数据流水线。输入标签和生成视频组成训练样本；独立的车道、目标检测或策略网络消耗这些样本。

### 2.1 架构解析

![合成数据生成管线](../../assets/world-models/2025-cosmos-drive-dreams/figure-2.png)

图 2，arXiv:2506.09042，Cosmos-Drive-Dreams：从结构化标签或视频到条件视频、单视角、多视角和筛选。

![模型族](../../assets/world-models/2025-cosmos-drive-dreams/figure-3.png)

图 3，同文：布局控制、多视角扩展、视频标注和 LiDAR 生成的关系。

1. **条件形成**：标注数据中的车道、路沿、交通设施及动态 3D 框依各帧相机内外参投影；无标注视频则经论文的 Annotate 模型估计 HDMap 和深度。前者标签来自原数据，后者来自模型预测，不能混称人工真值。
2. **前视生成**：Qwen2.5-7B-Instruct 重写天气和时间，尽量保持布局与动作；HDMap ControlNet 和可选 LiDAR ControlNet 引导视频扩散。
3. **扩展视角**：将干净前视 token、待去噪视角 token、视角标识和输入/输出标识输入 DiT；所有视角联合自注意力，每个视角独立文本交叉注意力。固定相机阵列可一次生成另外五个视角。
4. **筛选与训练**：Qwen2.5-VL-7B-Instruct 判别明显视觉伪影；保留视频配合原始地图、框、轨迹训练下游任务。另有 HDMap 或三路 RGB 条件的 LiDAR 生成，非必须经过多视角视频流水线。

### 2.2 核心原理

- 像素对齐的地图投影比仅用文本更直接地指定道路和物体布局，文本则提供同一几何下的环境变化。条件一致性仍是学习目标，不能当作逐像素或物理真实性保证。
- 多视角联合注意力让模型跨视角交换信息；这是一种学习到的一致性，论文没有证明严格的三维几何或遮挡一致性。
- Cosmos-1 提供通用物理视频先验，本文添加驾驶域后训练、地图/LiDAR 控制及数据生产和任务验证；ControlNet 分支训练时冻结已适配驾驶的基础模型（§2.2–2.4）。
- 视频标注模型将输入视频 token 与去噪 token 沿通道拼接，用可训练的模态嵌入替换文本交叉注意力，分别预测地图和深度类输出；自动标注误差可能传至后续生成。

### 2.3 关键公式解析

**原文式 (1)，§2.6：LiDAR 球坐标。**

$$r=\sqrt{x^2+y^2+z^2},\qquad \phi=\operatorname{atan2}(y,x),\qquad \theta=\arcsin(z/r).$$

其中 $(x,y,z)$ 是点坐标， $r$ 是距离， $\phi$ 是方位角， $\theta$ 是仰角。它把点云变为距离图；实际传感器的非均匀 128 线仰角、逐线方位偏移和扫描时运动补偿还必须处理，不能仅套球坐标。

**下式为本文分析者形式化，并非论文原式：地图投影。**

$$\tilde{\mathbf u}_t\sim K_t [R_t\mid \mathbf t_t]\tilde{\mathbf X}.$$

 $\tilde{\mathbf X}$ 为齐次地图点， $R\_t,\mathbf t\_t$ 是世界到相机变换， $K\_t$ 是针孔内参， $\tilde{\mathbf u}\_t$ 是齐次像素。工具也支持 f-theta，相应投影不能直接用该针孔式。

**下式为分析者形式化：每轮采样比例。**

$$R_{s2r}=N_{\mathrm{synthetic}}/N_{\mathrm{real}}.$$

两项分别为每个训练 epoch 抽取的合成与真实片段数， $R_{s2r}=1$ 表示等量，并非整个数据集中合成/真实总数（§4）。

### 2.4 训练与推理细节

- 数据：RDS 约 360 万段、每段 20 秒、六视角，约 2 万小时；RDS-HQ 750 小时、30 FPS，带 HDMap、3D 框和同步 LiDAR（§2.1）。
- 前视基座：batch 64、140k steps、学习率 $1.5\times10^{-5}$；布局控制分支：冻结基座、batch 64、25k steps、 $5\times10^{-5}$。
- 单转多视角：内部 2000 小时，batch 32、30k steps、 $5\times10^{-5}$；再冻结基座训练多视角控制分支 20k steps，同 batch 和学习率。训练时一输入加任意三个输出视角，推理同时生成五个。
- 标注模型：RDS-HQ，batch 32、30k steps、 $2\times10^{-5}$。论文未完整列出各模型损失展开、优化器、计算量及 LiDAR 训练超参；这些为 unknown，不以通用扩散公式冒充论文配方。
- 生成：每个源片段按七类天气/时间生成变体；前视 704×1280、121 帧、30 FPS；取前 57 帧扩展为 576×1024 多视角。VLM 丢弃 3%，不是可泛化的真实失败率（§3.3）。

## 3. 关键贡献

1. 将驾驶域后训练、精确布局控制和多视角扩展组合成可扩展的 SDG 数据管线。
2. 研究由公开视频预测布局及生成 LiDAR，让数据来源与模态扩展；论文中这两支的公开程度不同。
3. 用车道、相机及 LiDAR 检测与轨迹预测检验生成数据，而非仅给出视频观感。

## 4. 实验与证据

| 维度 | 协议与证据 |
|---|---|
| 车道 | RDS-HQ 不同规模和 Waymo；Waymo 筛后训练 504、验证 144 段；RDS 测试 2.8k 段，LATR；表 1 |
| 相机 3D 检测 | 单/多视角，LET-AP、LET-APH、LET-APL；表 2 |
| LiDAR 检测 | TransFusion-LiDAR，生成 150k 帧，20 epoch；表 3 |
| 策略 | 前视历史 9 帧预测 5 秒轨迹，3k 段独立测试，minADE；表 4 |
| 失败案例 | 图 13–14 示意对象消失、变形、纹理与时间不连续；总体拒绝 3%，未给分类数、筛选精确率或漏检率。 |

### 4.1 效果与性能解析

- **车道，表 1 同列**：RDS-HQ 2k 雨天 F1 真实数据 0.458，Albumentations（比例 1）0.483，SDG（比例 1）0.506；总体分别 0.532、0.546、0.566。相对真实数据的雨天提升约 10.5%，不是 10.5 个百分点。
- **3D 框，表 2 同列**：RDS-HQ 2k 多视角 LET-AP 为 0.333（无 SDG）、0.345（比例 0.5）、0.335（比例 1）；不同任务与比例不保证单调改善。Waymo 全集 LET-APL 在比例 1 时从 0.446 降到 0.439，不能宣称所有列均提升。
- **LiDAR，表 3**：RDS-HQ 2k mAP 0.289→0.297，但 car AP 0.402→0.399；各类收益不同。
- **策略，表 4**：30k 真实片段 minADE 1.307→1.183（比例 3）；定向增广的 VRU 0.774→0.692、左转 1.269→1.186，但 All 从 0.920 变 0.923。是离线预测误差，不是闭环驾驶成功率。
- 实验中 Waymo 使用额外适配版本；不同数据集、任务、输入及训练成本不能跨表强排。§7 承认扩散生成计算昂贵；本文未给全管线吞吐、显存与成本。

## 5. 局限与风险

- 论文明确指出大规模扩散生成耗时耗算力（§7）；没有报告全管线资源基准。
- **推断**：布局标注偏差、预测标注错误、多视角幻觉及质量筛选漏检均可能污染训练；视觉自然不等价于物理可靠。
- 内部 RDS 全量数据不可假定公开，发布子集不足以重建完整训练分布；真实部署须检查模型、数据和第三方依赖各自许可。

## 方法谱系

本文基于 Cosmos-1 和 Cosmos-Transfer1；仓库未确认与之对应的现有论文 slug，因此不虚构谱系链接。

## 6. 与相似方法对比

| 方法 | 输入 / 输出 | 监督与限制 |
|---|---|---|
| Cosmos-Drive-Dreams | 地图、框、相机、文本或视频 → 带标签的多视角视频及可选 LiDAR | 驾驶视频与几何标签后训练；主要面向数据增广，不直接规划 |
| [GeoDrive](2025-geodrive.md) | 场景观测及给定轨迹 → 新轨迹下视频 | 几何渲染引导生成；强调轨迹编辑，非本文多模态 SDG 任务；训练/测试口径不同 |
| [World4Drive](2025-world4drive.md) | 观测 → 轨迹 | 世界模型用于规划评分，不产出本文式标注视频；指标不能直接排序 |

任务边界参见 [驾驶世界模型目标对比](../../comparisons/world-models/driving-world-model-objectives.md)。

## 7. 复现判断

- 仓库 `nv-tlabs/Cosmos-Drive-Dreams`，检查 commit `915f79f2e34b5420c654ca9851e466c823409459` 的完整 Git tree，日期 2026-11-30。
- 布局渲染 `cosmos-drive-dreams-toolkits/render_from_rds_hq.py`，提示词改写与单/多视角生成在 `scripts/`；后两者调用 `cosmos-transfer1` 子模块。README 的 VLM filtering 标记 Coming soon，不能声称开源完整过滤链。
- `cosmos-transfer-lidargen/` 包含 tokenizer、RGB 条件 LiDAR 扩散推理及后训练代码、配置和示例；2025-10-22 发布。它支持部分训练，不能证明前视/多视角/标注模型论文完整训练配方齐全。HDMap 条件 LiDAR 分支的公开训练覆盖未确认。
- Annotate 模型在论文表 5 为 under review；当前仓库 README 的该条被注释为待发布，未发现其专用实现及权重；不能推断全球不存在其他发布渠道。
- 公开前视、单转多视角及 LiDAR 权重；单转多视角模型卡列出 base、HDMap 和 LiDAR 控制权重，需同意 NVIDIA Open Model License。仓库代码根许可 Apache-2.0；模型权重另受 NVIDIA Open Model License，不能混同；各数据集许可独立核查。
- 论文 §6 报告 5,843 段真实子集及 81,802 段合成前视视频；不等于完整 RDS/RDS-HQ。可按 README 用示例数据渲染条件并执行单视角/多视角推理，完整结果复现受数据、筛选及模型训练缺口限制。未实际下载权重或运行训练。

## 8. 后续动作

- [ ] 若需要数据增广，先在自有标注与独立测试集上比较真实数据、常规增强及不同比例 SDG，并抽查布局和跨视角一致性。

## 来源与核验记录

- 论文 v3，§2–4、表 1–5、图 2–3、13–14：https://arxiv.org/html/2506.09042v3
- 官方仓库及组件：https://github.com/nv-tlabs/Cosmos-Drive-Dreams
- 前视权重：https://huggingface.co/nvidia/Cosmos-Transfer1-7B-Sample-AV
- 多视角权重及许可：https://huggingface.co/nvidia/Cosmos-Transfer1-7B-Sample-AV-Single2MultiView
- 数据：https://huggingface.co/datasets/nvidia/PhysicalAI-Autonomous-Vehicle-Cosmos-Drive-Dreams
