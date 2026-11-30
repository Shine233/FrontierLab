---
type: method-comparison
title: "驾驶世界模型的三种目标：生成器（Epona）/ 评分器（World4Drive）/ 可控编辑器（GeoDrive）"
direction: [world-models, robotics-autonomous-driving, generation-diffusion]
methods: [Epona, World4Drive, GeoDrive, Vista, DrivingWorld, LAW, X-World, JointWM, Cosmos-Drive-Dreams, OmniNWM, DriveWAM, OmniDreams, OWMDrive, WCog-VLA, M4World, GeoWorldAD]
status: initial-completed
confidence: medium
updated: '2026-11-30'
---

# 驾驶世界模型的三种目标：生成器 / 评分器 / 可控编辑器

> **本文要解决的问题是术语坍缩**。Epona、World4Drive、GeoDrive 都在 2025 年前后发表，都自称「驾驶世界模型」，但它们要解决的问题**几乎没有交集**——一个生成像素并顺便规划，一个只给候选轨迹打分而完全不生成像素，一个只按指定轨迹生成视频而完全不规划。三者放在同一张榜单上排序是没有意义的；说清楚「世界模型」这个词在各篇里指什么，比任何单篇的细节都更有助于理解这个方向。
>
> 相邻对比：[xpeng-x-series-world-models.md](./xpeng-x-series-world-models.md)（X 系列工业线，多相机 + 蒸馏加速）、[robot-world-action-models.md](./robot-world-action-models.md)（机器人侧的 video-diffusion policy）。本文是**学术侧驾驶线的目标分野**，与两者不重叠。

## 结论先行

| 目标 | Method | 世界模型在系统里扮演什么 | 输入 → 输出方向 | 开源状态 | 一句话选型 |
|---|---|---|---|---|---|
| **生成器 + 规划器** | [Epona](../../papers/world-models/2025-epona.md) | 既画未来又出轨迹，两者共享一个潜表示 | 双向都做 | **MIT，训练+推理全开** | 唯一能真正动手跑通的完整世界模型 |
| **评分器** | [World4Drive](../../papers/world-models/2025-world4drive.md) | 想象 K 个意图下的未来潜表示，用特征距离选轨迹。**不解码像素** | 观测 → 动作 | **Apache-2.0，训练+推理全开**（注意 `master` 分支） | 只要零标注规划、算力紧、不需要可视化 |
| **可控编辑器** | [GeoDrive](../../papers/world-models/2025-geodrive.md) | 按给定轨迹渲染出「那条轨迹下会看到什么」 | 动作 → 观测 | **空壳仓库，不可复现** | counterfactual 分析 / 闭环渲染器；完全不能用来规划 |

**原三篇的任务入口**：Epona 联合视频与规划，World4Drive 潜空间选轨迹，GeoDrive 按动作编辑视频；代码状态保留 2026-08-03 核查时点。2026-11-30 新增的数据生成、流式闭环传感器仿真和占据规划路线见 §9，不把这些不同输出放入同一总排名。

**三篇共同的时代特征，也是本文最该记住的一条**：**都不需要人工感知标注，都靠某个预训练大模型顶掉了标注的位置**（Metric3D v2 / 视频生成先验 / MonST3R + CogVideoX）。这不是巧合——2025 年的驾驶世界模型基本都在做同一件事：**把标注成本转移到通用基础模型的预训练上**。

## 1. 一页总表

| 维度 | Epona | World4Drive | GeoDrive |
|---|---|---|---|
| 年份 / venue | 2025 / **ICCV 2025** | 2025 / **ICCV 2025** | 2025 / arXiv |
| org | 清华 + 小米汽车 + 中科大 | 中科院大学 + 自动化所 | 北大 + 理想 + UC Berkeley |
| **它到底要什么** | 长时序视频生成 **+** 端到端规划，两个输出 | **只要规划**。世界模型是轨迹评分器 | **只要生成**。不出轨迹，不做规划 |
| 输出形态 | 下一帧图像 + 3 秒轨迹 | K 条候选里选一条（潜空间打分） | 25 帧视频 |
| 建模范式 | 时间维自回归 + 空间维整帧扩散 | 潜空间世界模型（无像素解码） | 单次视频扩散（非自回归） |
| **几何怎么处理** | **隐式**。单目前视，动作是 3-DoF 平面位移 | **半显式**。Metric3D v2 度量深度前投影成 3D 位置图当位置编码 | **完全显式**。MonST3R 点云 + 投影渲染，几何可计算 |
| 动作条件形式 | 数值动作向量（AdaLN modulation） | 驾驶意图（K 个离散模式） | **渲染图像**（视觉条件） |
| 可控粒度 | 整体运动方向 | 不可控（它是选择器不是生成器） | **米级 ego 轨迹 + 他车 2D 框轨迹** |
| 长时序能力 | **最强**，120s / 600 帧，Chain-of-Forward 抗漂移 | 不适用 | **弱**，25 帧；首帧点云覆盖范围是硬上限 |
| 是否从零训练 | **是**（next-frame DiT from scratch） | 端到端规划器规模 | 否（冻结 CogVideoX-5B-I2V，只训 **6%** 参数） |
| 训练规模 | 2.5B 总参，48×A100×2 周 | 8×3090，12 epoch | **8×A100 四天**，25,109 对 |
| 数据量 | NuPlan + nuScenes 700 场景 | nuScenes | **nuScenes 5h**（vs Vista 1740h） |
| 场景编辑能力 | 无 | 无 | **有**（物体增删替换、他车轨迹控制） |
| 分布外轨迹泛化 | 未报告 | 不适用 | **强**（倒车、平移 3 米可做） |
| 关键指标口径 | FVD 82.8 / NAVSIM PDMS 86.2 | L2 0.50 / 碰撞 0.16 / PDMS 85.1 | FID 4.1 / FVD 61.6 / ADE 1.62 |
| Git | [Kevin-thu/Epona](https://github.com/Kevin-thu/Epona) | [ucaszyp/World4Drive](https://github.com/ucaszyp/World4Drive) | [antonioo-c/GeoDrive](https://github.com/antonioo-c/GeoDrive) |
| 许可证 | **MIT** | **Apache-2.0** | **无 LICENSE** |
| 开源状态 | **完整**（`scripts/train_deepspeed.py` + 两套 config） | **完整**（`docs/train_eval.md`；但**分支是 master**、文档未从 VAD 改名） | **空壳**（1 blob = README，两个 TODO 均未勾选，停滞 14 个月） |

## 2. ⭐ 可比与不可比

**三篇没有任何一组（数据集 × 指标 × 协议）三者全同的交集**，这是本方向读表时最容易踩的坑。

### 2.1 唯一的两方交集：Epona 与 World4Drive 都报了 nuScenes 规划与 NAVSIM PDMS

| 方法 | nuScenes L2 avg | 碰撞率 avg | NAVSIM PDMS | 需要什么标注 | 视角 |
|---|---|---|---|---|---|
| Epona | 1.25 | **0.36** | **86.2** | **None** | 单目前视 |
| World4Drive | **0.50** | **0.16** | 85.1 | **None** | 多视角（6 相机） |
| LAW（perception-based） | 0.49 | 0.19 | — | 需要 | 多视角 |
| GenAD | 0.91（Epona 表内）/ 0.52（W4D 表内） | 0.19 | — | Map & Box & Motion | — |

**这组数字看起来 World4Drive 全面更好，但不能这么读**，原因有三条：
1. **视角数不同**：Epona 是**单目前视**，World4Drive 是 **6 相机环视**。信息量本身差一个量级，L2 1.25 vs 0.50 里有多少来自视角、多少来自方法，无法从这两篇里分离。
2. **GenAD 在两篇里的数字不一致**（0.91 vs 0.52），说明两篇的 nuScenes 开环协议不完全相同——这是一个明确的**跨篇不可比信号**。
3. **PDMS 的 86.2 vs 85.1 差 1.1**，来自不同实现和 backbone（Epona 2.5B from scratch vs World4Drive ResNet-50/34）；缺少统一重测与重复实验，不能判断显著性或称其落在已知噪声范围内。

**可以说的**：两篇都证明了「零感知标注也能达到甚至超过有标注方法」，这是共同结论且都有各自表内的公平对照支撑。**不能说的**：谁的规划更好。

### 2.2 Epona 与 GeoDrive 都报了 nuScenes FID/FVD → 完全不可比

| 方法 | FID | FVD | 口径 |
|---|---|---|---|
| Epona | 7.5 | **82.8** | nuScenes，from scratch，自回归长视频 |
| Vista（两篇共同基线） | **6.9** | 89.4 | Epona 表内 |
| Vista | 8.35 / 6.6 | 163.7 / 167.7 | GeoDrive Table 1（subset）/ Table 2（fullset） |
| GeoDrive | 7.17 / **4.1** | 85.22 / **61.6** | 同上两个口径 |

**Vista 这个共同基线在两篇里的数字是 6.9 vs 8.35 vs 6.6 三个值**，直接证明三套协议互不相同。更要注意 **GeoDrive 自己的两个表也不可跨比**：Table 1 用「1087 段均衡采样轨迹的 subset」，Table 2 用 validation **fullset**，同一方法 FID 7.17 vs 4.1。

**推断**（来自 GeoDrive 条目的分析）：Table 1 的 subset 按轨迹均衡采样，刻意提高了转弯、变道等非直行轨迹的比例；直行场景画面变化小、生成容易，均衡采样后难样本占比上升，所有方法 FID 都被推高。**含义：Table 1 的 subset 是更难、更能区分方法的口径。** 「GeoDrive FID 4.1」这个最漂亮的数字只在 fullset 下成立。

**所以本方向读 FID/FVD 的规则**：只在同一张表内比，跨表跨篇一律作废。

## 3. 三条轴线各自的真正贡献（受控证据）

| 论文 | 最强受控证据 | 结果 | 为什么强 |
|---|---|---|---|
| Epona | Table 5：关掉视频预测分支、只训轨迹分支 | PDMS **86.2 → 78.1**（-8.1），五个细项全跌（NC 97.9→94.5、DAC 95.1→89.7、TTC 93.8→88.1、EP 80.4→74.7） | 同一模型同一数据，只砍一个分支。**这是「世界模型帮规划」这件事目前最直接的量化证据**——共享潜表示 $F$ 里由视觉预测任务塞进去的世界知识，实打实转化成了规划质量 |
| Epona | Fig. 8：Chain-of-Forward 开关，自回归 40 帧 | w/ CoF 的 FID 9.05→18.54，w/o 9.81→**25.16**；差距从 0.76 **单调扩大**到 6.62 | 单调扩大的趋势本身就是机制正确的证据，比单点差值更可信。且 CoF 实现只是式 (7) 一行 |
| World4Drive | Table 3 消融 ID 5：有意图但无世界模型 | **0.61 / 0.36，反而比基线 0.61/0.30 更差** | 证明「多模态意图」单独加进来是有害的，收益必须靠世界模型选出来才成立——这排除了「意图本身就够」的替代解释 |
| GeoDrive | Table 4 `w/o D.E.`：去掉 dynamic editing | ADE **1.62 → 3.68**（差两倍多），而 FID 反而更好（7.01 vs 7.17） | ADE 与 FID 反向变动，干净地把「可控性」与「画质」两个维度分离开 |

## 4. 各自的代价与必须打的折

### Epona：FID 输 Vista，且 20 Hz 与 86.2 PDMS 可能不是同一配置

- **FID 7.5 输 Vista 6.9**，论文自己归因于 DCAE 的高压缩（下采样 32×）。但这组数字的正确读法是**「单帧精细度略逊于微调过的大视频模型，时序连贯性（FVD 82.8 vs 89.4）和可持续长度（120s vs 15s）显著更强」**——对世界模型来说后者才是该优先的方向。
- **可比性折扣（对 Epona 有利的方向）**：Vista 那类方法**微调**在大规模数据上预训练过的视频扩散模型，Epona 的 next-frame DiT 是 **from scratch** 训的，训练数据只有公开的 NuPlan + nuScenes 700 场景。**它以更弱的数据与初始化拿到了更好的 FVD。**
- **延迟**：MST ~0.02s（只跑一次）+ TrajDiT 10 步 ~0.03s → MST+TrajDiT 可到 ~0.05s（20 Hz 量级）；VisDiT 10 步 ~0.3s / 100 步 ~2s 是唯一瓶颈。**但 20 Hz 与 86.2 PDMS 很可能不是同一采样步数配置**，论文未交叉说明。
- **碰撞率低而 L2 高**（0.36 最低 / 1.25 偏高）。**推断**：它学到的是「安全、符合交通常识的行驶方式」而非「精确模仿这段录像里司机的具体走线」——这两件事在开环指标下是背离的。

### World4Drive：正文措辞两处遮住了反例

- **夜间 L2 明确输给 LAW**：0.76 vs 0.67（本文差 **13.4%**），是 Table 4 里唯一一个 L2 输的条件，而夜间恰是最难的场景。正文写「consistently outperforms LAW across **almost all** environmental scenarios」——技术上没说谎（4/5 个条件更好），但把唯一反例藏进了限定词且完全没解释。
- **Table 3 的 4→6 被说过头了**：ID 4（无意图）L2 0.49 / 碰撞 0.26，ID 6（完整）L2 0.50 / 碰撞 0.16。论文写「substantially improves planning quality」，实际是**用 0.01m 的 L2 换 0.10 个百分点的碰撞率**，是取舍而非全面提升。
- **主结果不是最优配置**：Table 6 里 ResNet-50 + hidden dim **384** 给出 L2 0.49 / 碰撞 **0.10**（比主表 0.50/0.16 全面更好，碰撞好 38%），却没当主结果。**推断**：为了严格对齐 VAD-Tiny 配置（正文写「Following the VAD-Tiny configuration」，其 hidden dim 是 256）。这属于**主动的保守，是加分而非减分**，但在主表里加一行会更好。
- **LAW 的两组对照数字都是本文作者自行复现的**（LAW 未开源），且 **LAW 用 Swin-Tiny backbone、本文用 ResNet-50**。这两条都要计入折扣。
- **DiffusionDrive 的 PDMS 88.1 仍领先本文的 85.1 三个点**，但它是 camera+lidar。

### GeoDrive：论文正文与数据有两处出入，且代码不存在

- **Table 4 的反常现象，论文正文零解释**：`w/o D.E.` 的 FID **7.01 优于**完整模型 7.17；`w/o dual-branch` 的 FVD **74.76 明显优于**完整模型 85.22。完整模型只在 ADE 上压倒性领先（1.62 vs 3.68 / 3.45）。
  **推断**：`w/o dual-branch` 的表注写明是「调整输入通道以适配渲染并**微调骨干**」，即**解冻了 CogVideoX**——画质不再受冻结骨干约束、FVD 自然更好，代价是丢掉预训练可控性与 6% 参数的经济性。**所以冻结策略本质上是在拿画质换可控性与训练成本**，这个 trade-off 论文没有明说。
- **Waymo NVS 不是全胜**：Left@3m FID **67.13 输给** StreetGS 的 63.84，只在另外三项领先。正文写「achieves lower (and thus better) FID & FVD scores compared to the reconstruction-based baselines」，与那一格不符。此外这组比较**口径本身不对等**：GeoDrive 是只训过 nuScenes 的零样本前馈，StreetGS 是逐场景优化的重建方法，计算预算与信息量差几个数量级。
- **长时序是硬上限**：只有 25 帧，且首帧点云的覆盖范围就是上限——深度被裁到 [0.1, 100.0] m，**远处天空与远景在渲染里是空的**，只能靠扩散模型编。
- **代码不存在**：仓库 5 KB / 1 blob，两个 TODO（inference code、checkpoints）均未勾选，最后 push 2025-06-08 停滞近 14 个月，**无 LICENSE**。

## 5. 一个值得单独琢磨的交叉点：几何先验的两种注入方式

GeoDrive 与 World4Drive 都用一个 3D 基础模型提供几何（[MonST3R](../../papers/3d-reconstruction/2025-monst3r.md) vs Metric3D v2），但**用法完全相反**：

| | GeoDrive | World4Drive |
|---|---|---|
| 注入形式 | 把几何**渲染成图像**当生成条件 | 把几何**编码成位置编码**注入特征 |
| 可解释性 | **显式、可视化**——渲染图能直接看 | **隐式、不可视化** |
| 代价 | 引入渲染伪影（拉伸、重影、空洞） | **几何错误无法被发现** |
| 硬约束程度 | 强（模型只能在渲染基础上修，改不了大结构） | 弱（只是一路特征，可被忽略） |

**这个取舍是本方向一条可迁移的设计判断**：显式渲染保留了可解释性但把渲染质量变成瓶颈；隐式编码更紧凑但错误会静默传播。GeoDrive 的 Table 4 恰好量化了显式路线的代价（画质小幅受损），而 World4Drive 的隐式路线在夜间条件下的失效（L2 0.76 输 0.67）**可能**正是隐式几何静默出错的表现——但论文没给能区分「深度估计夜间失效」与「模型变保守」的证据，这是一条 **unknown**。

## 6. 场景化选择

| 场景 | 推荐 | 理由 |
|---|---|---|
| 想动手跑通一个完整可训的驾驶世界模型 | **Epona** | 三篇里唯一 MIT + 训练脚本 + 训练数据全公开（NuPlan + nuScenes）。48×A100×2 周虽贵，但架构与配置都在，缩水复现可行 |
| 只要零标注规划，算力预算紧，不需要可视化 | **World4Drive** | 不生成像素，链路便宜一个量级；Apache-2.0 + 训练文档齐全。**注意 clone 时分支是 `master` 不是 `main`** |
| 需要单帧画质最高的驾驶视频生成 | **Vista，不要选 Epona** | FID 6.9 vs 7.5，Epona 自己归因 DCAE 高压缩 |
| 研究长时自回归漂移本身 | **Epona** | Fig. 8 的双曲线消融是干净的量化靶子，CoF 实现只是式 (7) 一行，代码开源可直接改 |
| counterfactual 分析（「如果当时向左避让会怎样」） | **GeoDrive 的思路** | 唯一支持米级 ego 轨迹 + 他车框轨迹精确控制的；**但代码不存在，需自行实现** |
| 要按指定轨迹做闭环仿真渲染器 | **GeoDrive 思路**（同上） | 分布外轨迹泛化强（倒车、平移 3m 都能做） |
| 需要环视多相机一致性 | **[X-World](../../papers/world-models/2026-x-world.md) 或 [JointWM](../../papers/world-models/2026-xiaomi-auto-world-model.md)，三篇都不行** | Epona 是单目前视；两个工业方案都不开源。Epona 的分解原理上不排斥多视角（把 MST 的 spatial layer 扩到跨相机），这是明确的开放方向 |
| 需要显式几何、可 rasterize 的场景记忆 | **JointWM** | 前馈 3DGS + 因果 DiT，重建先验锚定生成 |
| 直接用来规划 | **Epona 或 World4Drive，绝不用 GeoDrive** | GeoDrive 是动作→观测方向，完全不出轨迹 |
| **需要在反应式闭环里验证** | **三篇都不选** | 全部只在开环 nuScenes 或非反应式 NAVSIM 上评测过，CARLA / Bench2Drive 这类反应式仿真的表现**全部未知** |

## 7. 证据与不确定性

**证据强度分层**：
- **强（同模型单变量消融）**：Epona Table 5（关视频分支 PDMS -8.1）、Epona Fig. 8（CoF 双曲线单调扩大）、World4Drive Table 3 ID 5（意图无 WM 反而更差）、GeoDrive Table 4 的 ADE/FID 反向变动。
- **中（同表跨方法，但 backbone / 视角 / 复现来源不齐）**：2.1 的 nuScenes 与 NAVSIM 对比（Epona 单目 vs World4Drive 6 相机；LAW 数字为作者自行复现且 backbone 不同）。
- **弱（不可比）**：2.2 的所有 FID/FVD 跨篇对比（Vista 基线在三处是 6.9 / 8.35 / 6.6）；GeoDrive Table 1 与 Table 2 之间（同方法 7.17 vs 4.1）。

**已知缺口与 unknown**：
- **视角数与方法贡献无法分离**：Epona 单目 vs World4Drive 6 相机，L2 1.25 vs 0.50 里两者各占多少，从现有材料无法判断。
- **Epona 的 20 Hz 与 86.2 PDMS 是否同一配置未交叉说明**。
- **World4Drive 夜间失效的归因未定**：深度估计夜间失效 vs 模型变保守，论文未提供能区分的证据。
- **World4Drive 内部数字不一致**：摘要/引言/正文出现 18.1% / 18.2% / 18.0% 三处；正文「from 125 to 256」应为 128（笔误）。
- **AspanFormer 式的问题也存在于此**：GenAD 在两篇里 0.91 vs 0.52，协议差异未被任何一篇说明。
- **三篇的反应式闭环表现全部未知**。
- **GeoDrive 的置信阈值 $\tau$ 无消融**（默认 0.65）；式 (4) 「selectively fused」的具体机制未明；推理耗时论文无数据。
- 本仓库缺 **Vista / CogVideoX / StreetGaussians / DrivingWorld / LAW / DiffusionDrive / ControlNet-VideoPainter** 的独立条目，本文多处只能提名字或用外链。这批是驾驶世界模型方向的承重节点。

## 8. 后续动作

- [ ] **优先实验（唯一真正可动手的一条）**：跑 Epona 的 Table 5 消融——关掉视频预测分支只训轨迹分支，验证 PDMS 是否真的从 86.2 掉到 78.1。MIT + 训练脚本 + 数据全公开，是本方向唯一能独立验证核心主张的条目。
- [ ] **次优先（低成本）**：跑 Epona 的 Chain-of-Forward 开关对照（Fig. 8）。实现只是式 (7) 一行，40 帧自回归的算力可承受，能验证「单调扩大」这个趋势是否稳健。
- [ ] World4Drive 复现时**先核对配置路径**：仓库从 VAD 改造而来但未完全改名，`docs/train_eval.md` 仍写「Train VAD with 8 GPUs」并引用 `projects/configs/VAD/VAD_base.py`。另外 Metric3D v2 giant 在**推理时也不可省**。
- [ ] 追踪 GeoDrive（当前 1 blob，停滞 14 个月）。两个 TODO 未勾选、无 LICENSE，属承诺未兑现。它的显式几何注入思路值得在代码放出后复现。
- [ ] **待攒的条目**：Vista 是本方向被引最多的基线且在三篇里各报一套数字，补齐它能把 2.2 的「完全不可比」升级为「有共同锚点的可比」。优先级高于其他缺失条目。
- [ ] 建议把「驾驶世界模型的三种目标」这条分类沉淀到 `learning/world-models.md`，作为读这个方向论文前的前置认知。
- [ ] 与 [xpeng-x-series-world-models.md](./xpeng-x-series-world-models.md) 的关系：那份是工业线（多相机 + 蒸馏加速 + 不开源），本文是学术线（目标分野 + 可复现性）。X-World 与 JointWM 在本文只作为「三篇都做不到多相机」的对照出现，不重复展开。

## 9. 2026-11-30 补充：数据生产、传感器仿真与动作策略

旧文的三种目标可作为入口，但新增工作显示它们可以组合；应逐组件说明输入输出，不能因为统一称为世界模型就比较总分。

| 工作及原文 | 在系统中的作用 | 输入 → 输出 | 必须保留的条件 |
|---|---|---|---|
| [Cosmos-Drive-Dreams](../../papers/world-models/2025-cosmos-drive-dreams.md) §2–4 | 合成训练数据生产 | 布局/框/相机/文本或视频 → 多视角带标签视频、可选 LiDAR | 下游策略是另训模型；自动标注、布局保持和 VLM 筛选仍可能错误；完整内部 RDS 不等于发布子集 |
| [OmniNWM](../../papers/world-models/2025-omninwm.md) §3 | 多模态状态生成 + 占据奖励 + VLA 闭环 | 参考图、射线动作条件 → RGB/语义/度量深度 → 占据和轨迹奖励 | 占据来自独立学习模块；默认代码闭环未启用奖励，奖励实现与论文公式不同 |
| [OmniDreams](../../papers/world-models/2026-omnidreams.md) §3–7 | 流式闭环传感器生成；另行后训练驾驶策略 | 仿真器更新的地图/动态状态、相机、文本、历史 → 下一块同步视频 | 其他车辆状态来自外部仿真设置；渲染器吞吐不等于闭环决策时延，也不等于模型独立学习交通反应 |
| [DriveWAM](../../papers/world-models/2026-drivewam.md) §3–4 | 共享骨干世界-动作生成 | 前视、历史状态、路线/文本 → 未来视频，再条件生成动作 | 论文路线类别由未来真值派生，部署需独立导航输入；PhysicalAI 测试是作者筛选子集 |
| [OWMDrive](../../papers/world-models/2026-owmdrive.md) §III–IV | 未来占据条件化扩散规划 + 奖励优化 | 当前/历史占据表示 → 未来场景 token → 轨迹 | NAVSIM 表用相机与 LiDAR，nuScenes 表用相机；“causality-aware”不等于经过因果干预验证 |

### 9.1 数字放回各自任务与来源

| 同一论文的证据 | 报告结果 | 可以支持的判断 |
|---|---|---|
| Cosmos-Drive-Dreams 表 1/3/4 | 雨天车道 F1 0.458→0.506；LiDAR mAP 0.289→0.297；定向增广 All minADE 0.920→0.923 | 合成数据有任务和配比依赖，不能由部分收益推成全任务单调提升；离线误差不是驾驶成功率 |
| OmniNWM 表 3/6 | 射线归一化平移误差 9.75→1.18 m；201 帧 FVD 386.72→25.22 | 分别支持该设置的动作条件和历史噪声训练；不同帧数/分辨率 FVD 不可跨表混合；不能推成无条件相机/尺度不变 |
| OmniDreams 表 2/3/6 | 单视角 1×GB300 68 FPS；四视角 16×GB300 每相机 105 FPS；长上下文教师末段 FVD 409.2→268.4 | 多视角“实时”依赖昂贵并行硬件；教师质量和加速学生必须分开列，不能组合最优质量与最优速度 |
| DriveWAM 表 1/2/5 | NAVSIM v1 PDMS 90.1；筛选集 4 秒 ADE/FDE 0.83/2.47；full/FIFO/selective ADE 0.83/1.40/0.89 | 缓存以精度换内存，selective 不是比 full 更准；缓存 GB/GFLOPs 测 300 秒，精度测 20 秒，NAVSIM 主结果仅一块 |
| OWMDrive 表 I–V | nuScenes 平均 L2 0.18 m、碰撞 0.05%；NAVSIM PDMS 90.8；奖励模块 PDMS 88.4→90.8 | 占据未来与奖励模块各有消融，但表 III 正文与表格冲突需先核；不与 DriveWAM 单前视 PDMS 直接排名 |

OmniDreams §7.2 报告另训策略碰撞率 4.2% 对 6.9%；它不是传感器生成模型的直接输出指标。旧三篇缺反应式验证的结论仅限旧三篇；新增模型能接闭环也不自动证明生成交通参与者会按自车决策作出反应，需检查动态状态来源、控制分布及外推范围。

### 9.2 代码、权重、训练链分别核查

Cosmos-Drive-Dreams、OmniNWM、OmniDreams 与 DriveWAM 均查到官方实现，代码 Apache-2.0；完整训练覆盖均有缺口，详见各篇固定 commit 的 §7。Cosmos 权重受 NVIDIA Open Model License；OmniDreams 权重门控且具体条款/多视角覆盖未确认；OmniNWM 和 DriveWAM 未确认独立权重许可。OWMDrive 本次未找到可核验的官方仓库，源码树、权重与许可保持未知。这里的代码公开不等于已复现训练，也不等于底座、数据和 checkpoint 全部同许可。

### 9.3 联合轨迹与多传感器编辑继续分型

[WCog-VLA](../../papers/world-models/2026-wcog-vla.md) 的世界生成层输出自车与周车轨迹，不生成未来视频；语义层的 agent/BEV 表征、world head 和 85k Game-CoT 为联合轨迹扩散提供条件。NAVSIM v1 四阶段 PDMS 92.9 与 v2 三阶段 EPDMS 85.9 是不同配置和指标；Table 5 的三阶段 5 步 ADDT 为 89.3 / 0.106 秒，不能将四阶段最高分配上该速度。Game-CoT 训练标注由真值动作提示生成，属于事后辅助标注，不是驾驶者真实思考或因果忠实性的证据。官方仓库完整树只有 README 与框架图，无核心实现、训练数据、checkpoint 或 LICENSE（2026-11-30）。

[M⁴World](../../papers/world-models/2026-m4world.md) 是对象图文外观、几何、地图及运动共同条件化的环视视频/LiDAR 生成器，不输出规划。双向教师 Table 2 FID/FVD 34.8/288.7，不能归到四步因果学生；八张 A100 上六相机加 LiDAR 的高分辨率吞吐为 0.7 FPS（§9.1），分钟级生成展示不等于实时闭环。VLM 表 3 的一致性是回答 yes 的比例，Oracle 亦不足 100%，且小于 100 px 的对象裁剪不覆盖。表 4 的稀有运树卡车召回 1.0%→69.7% 来自 99 个标注框，不能推广一般道路风险。未定位可确认的官方方法代码、权重或数据发布，许可未知。

两者分别针对交互轨迹表示和传感器数据可控性；PDMS、FVD、VLM yes 比例与目标召回不应合并排名。共同值得验证的是输入条件是否在部署时可得、训练标签是否给出额外信息，以及生成或认知组件是否在相同训练预算下带来下游收益。

### 9.4 GeoWorldAD：从当前几何到未来几何规划

[GeoWorldAD](../../papers/world-models/2026-geoworldad.md) 将 StreamVGGT 改为每帧 ego-camera 参考系，当前多层几何与未来两秒 latent 一起细化 64 条、覆盖四秒的轨迹。它不用生成未来 RGB，未来深度头只作辅助训练；和 World4Drive 的潜空间评分、OWMDrive 的占据条件扩散分别代表不同表示与规划接口。

其 Table 3 的 GeoAD→完整模型，NAVSIM v1 EP 82.6→85.9、PDMS 89.3→91.0；v2 EPDMS 87.6→90.4。不同训练阶段、容量也参与变化，不能把收益完全归因未来 token 本身。Table 1 的 iPad 为 91.7，高于本文 91.0；Table 4 的参考系/监督同时变化，亦非单变量证据。官方仓库固定提交只有 README、MIT LICENSE 和框架图，推理、训练和权重均待发布（2026-11-30），现有 MIT 文件不能代表未发布权重许可。

**NAVSIM 版本边界**：v1 使用日志回放的非反应式交通；v2 支持 IDM 反应车辆，但自车规划器不会接收更新环境并再次决策，仍一次提交整段计划，行人/静态等代理继续回放。必须明确具体交通策略和版本，不能把 v2 一概写作无反应，也不能把它称为完整滚动闭环。来源：官方 `navsim/docs/traffic_agents.md` 与 `docs/metrics.md`，检查于 2026-11-30（https://github.com/autonomousvision/navsim/blob/main/docs/traffic_agents.md）。
