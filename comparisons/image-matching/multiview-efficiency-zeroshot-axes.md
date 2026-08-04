---
type: method-comparison
title: "图像匹配的三条正交轴线：MV-RoMa（多视图一致性）/ VMatcher（效率）/ DINOv3-Match（零样本）"
direction: [image-matching, vision-foundation-models, 3d-reconstruction]
methods: [MV-RoMa, VMatcher, DINOv3-Match, RoMa, ELoFTR, LightGlue, MASt3R]
status: initial-completed
confidence: medium
updated: 2026-08-03
---

# 图像匹配的三条正交轴线：MV-RoMa / VMatcher / DINOv3-Match

> 这三篇不是同一战线的竞争者。它们各自动的是匹配问题里**不同的一个自由度**——问题设定的视图数、架构的算子选择、特征来源与关联范式——所以本文的组织方式不是「谁更强」，而是「各自把哪根轴推了多远、代价是什么、什么时候该动哪根」。
>
> 既有对比 [image-matching-methods.md](./image-matching-methods.md) 覆盖 RoMa / RoMa v2 / LightGlue / GIM / LoMa，是**同一条轴（成对匹配精度）上的排序**。本文与它互补，不重叠。

## 结论先行

| 轴线 | Method | 动的自由度 | 净收益（作者数字） | 真实代价 | 可用性 |
|---|---|---|---|---|---|
| 视图数 | **[MV-RoMa](../../papers/image-matching/2026-mv-roma.md)** | 1→1 改成 1→V-1 联合估计 | Texture-Poor SfM 位姿 **@5° 仅 +0.54** vs RoMa+Dense-SfM | ETH3D Type B completeness 掉到对手 **65%** | 推理开源，**无训练码、无 LICENSE** |
| 算子 | **[VMatcher](../../papers/image-matching/2025-vmatcher.md)** | 注意力换成 Mamba+注意力混合 | MegaDepth 精度打平 ELoFTR，**时间 −34%** | **低分辨率下优势消失**（480×640 反而更慢） | MIT，训练+推理全开，**60 GPU 小时可复现** |
| 特征+关联 | **[DINOv3-Match](../../papers/image-matching/2026-zeroshot-dinov3-match.md)** | 监督特征→冻结 DINOv3；1-to-1→m-to-m | 同特征同关键点下 m-to-m **18/18 格全胜** | **秒级/对**；@5° 无一基准第一 | **2-blob 空壳仓库，代码不存在** |

**一句话**：想要更准 → 都不是答案（三者在 @5° 上都不是 SOTA）；想要**同精度更省时间** → VMatcher，且这是三篇里唯一工程可用的；想要**跨分布不塌** → DINOv3-Match 的思路（但要自己实现）；想要**多视图稠密轨迹** → MV-RoMa 是目前唯一选项，但要接受法律风险与 Type B 的密度损失。

**一条贯穿三篇的共同信号**：**成对匹配器的质量仍是整条链路的瓶颈**。MV-RoMa 换了架构只吃到最后 1-3 点；VMatcher 换了算子精度纹丝不动；DINOv3-Match 换了特征来源在 in-domain 上被碾压。三篇从三个方向撞到同一面墙，这比任何单篇的结论都更有信息量。

## 1. 为什么把这三篇放一起

不是因为它们可比，恰恰是因为它们**不可比**——而「不可比」本身需要被说清楚，否则读者会误以为三个数字能排序。

| | MV-RoMa | VMatcher | DINOv3-Match |
|---|---|---|---|
| 输入设定 | 1 源 + V-1 共视目标 | 两张图 | 两张图 |
| 输出稠密度 | 稠密 warp（跨视图一致） | 半稠密 | 稀疏（SuperPoint 关键点上） |
| 是否训练 | 是（MegaDepth+ScanNet） | 是（**仅** MegaDepth） | **否**（零训练） |
| 主要评测轴 | 三角化 acc/comp + SfM 位姿 | **时间** + 位姿 AUC | 跨分布位姿 AUC |
| 论文自我定位 | 首个多视图稠密对应 | 「主要区别在计算效率」（原文） | 「不是专用匹配器的竞争者，而是构建它们的基础」（原文） |

**三篇都在摘要之外有一段诚实的自我限定**，而这段限定往往比摘要更重要：VMatcher 5.2 节直接写各模型差异 "minimal (≈1.2% in AUC@10°)"；DINOv3-Match 写 "We do not aim to close this gap"；MV-RoMa 没有明写但 Table 3 的 +0.54 自己说了话。

## 2. 一页总表

| 维度 | MV-RoMa | VMatcher | DINOv3-Match |
|---|---|---|---|
| 年份 / venue | 2026 / CVPR 2026 | 2025 / arXiv | 2026 / arXiv |
| 直系父辈 | [RoMa](../../papers/image-matching/2024-roma.md)（组件全盘沿用） | ELoFTR（协议与 Opt 变体）+ MambaVision | DINOv3 + [LightGlue](../../papers/image-matching/2023-lightglue.md) 的关键点协议 |
| 骨干 | 冻结 DINOv2 + VGG19（同 RoMa） | 轻量 VGG **1.5M** + 混合主干 | 冻结 DINOv3 ViT-L/16 **第 19 层** |
| 参数量 | 未报（≈RoMa + track 模块） | **B 型 9.5M / T 型 6.9M** | 0（无训练参数） |
| 训练数据 | MegaDepth + ScanNet | **仅 MegaDepth**（故 ScanNet 全为零样本） | 无 |
| 训练成本 | 200K 步 × batch 4，估数百–千 GPU 小时（未验证） | **单张 3090Ti × 30 epoch ≈ 60 GPU 小时** | 无 |
| 推理硬件 | RTX 6000 Ada / A6000（48GB），**显存未报** | GPU + Triton（附录 H 硬依赖） | **单 CPU 核**（DINOv3 前向另算 GPU） |
| 推理耗时 | 单组 5 对 **280ms**（vs RoMa 340ms） | MegaDepth 协议 **87.56ms**；Opt 66.16ms | **611–1195 ms/对**（不含 DINOv3 前向） |
| 主战场基准 | HPatches / ETH3D / Texture-Poor SfM / IMC | HPatches / MegaDepth / ScanNet / Aachen / InLoc | ScanNet / MegaDepth / NAVI×2 / METU×2 |
| Git 地址 | [IceTea-CV/MV-RoMa](https://github.com/IceTea-CV/MV-RoMa) | [ayoussf/VMatcher](https://github.com/ayoussf/VMatcher) | [LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching](https://github.com/LIAS-CUHKSZ/Zero-Shot-DINOv3-Image-Matching) |
| 是否开源推理 | 是（demo.py + eval_hpatches.py） | 是 | **否（2 blob：LICENSE + README）** |
| 是否开源训练 | **否**（72 blob 内无任何 train 脚本） | **是** | 不适用（无需训练） |
| 许可证 | **无 LICENSE 文件 → 默认保留全部权利** | **MIT** | 有 LICENSE 但无代码 |
| 权重 | Google Drive | 仓库内 | 不适用 |
| 最大工程风险 | 法律（不可再分发/商用）+ 显存未知 | Triton 依赖 + 低分辨率无收益 | 代码不存在 + 秒级延迟 |

## 3. ⭐ 可直接对比的部分（以及不可比的部分）

三篇**没有任何一个数据集 + 指标 + 协议三者全同的交集**。这一点必须先讲清楚，下面分层说明。

### 3.1 HPatches：MV-RoMa 与 VMatcher 都报了，但阈值不同 → 不可比

| 方法 | 指标定义 | 数字 |
|---|---|---|
| MV-RoMa | 四角重投影 AUC@**1/3/5px**，DLT solver | 46.1 / 71.9 / 80.1 |
| MV-RoMa | 同上，RANSAC solver | 47.2 / 73.2 / 81.8 |
| VMatcher-T | 四角重投影 AUC@**3/5/10px** | 70.2 / 79.3 / 87.4 |
| VMatcher-B | 同上 | 69.8 / 79.1 / 87.5 |

**唯一有重叠的是 3px 与 5px 两档**：MV-RoMa 71.9/80.1（DLT）vs VMatcher-T 70.2/79.3。看着接近，但**不能下结论**，原因有三条：
1. **分辨率不同**：MV-RoMa 上采样到 $1344 \times 1344$ ；VMatcher 短边 480。
2. **视图数不同**：MV-RoMa 的 HPatches 评测用 1 源 + **5** 目标，VMatcher 是两图。MV-RoMa 拿到的信息本来就多。
3. **匹配数量控制方式不同**：MV-RoMa 用 balanced sampling 控数量但**未报具体数量**；VMatcher 是半稠密，数量由粗匹配阈值决定。

**推断**：这两个 71.9 vs 70.2 属于「同一个基准的不同协议」，放在一起只能说明两者都在合理档位，不能排序。

### 3.2 MegaDepth-1500 位姿：VMatcher 与 DINOv3-Match 都报了，可比性有限但差距足够大

| 方法 | AUC@5° | AUC@10° | AUC@20° | 说明 |
|---|---|---|---|---|
| VMatcher-B | **69.6** | 81.1 | 88.9 | 监督训练，in-domain |
| ELoFTR（两篇共同基线） | 69.4 | 80.8 | 88.7 | 监督训练，in-domain |
| DINOv3-Match | **33.4** | 未列 | 未列 | 零样本，无训练 |
| DINOv3-Match + SP descriptor | 44.9 | — | — | 换描述子后**反超 11.5 点** |

**这个 69.6 vs 33.4 的 2 倍差距是本对比里最有信息量的一组数字**，因为两者共享同一个 ELoFTR 基线锚点（DINOv3-Match Table I 里 ELoFTR 是 66.1，与 VMatcher 报的 69.4 有 3.3 点差异——**协议不完全同**，见下），所以量级可信。

**协议差异必须标注**：DINOv3-Match 统一用 LO-RANSAC 阈值 1px、min/max 迭代 $10^3/10^5$ 、置信度 0.9999、**关联数统一取 top 1024**；VMatcher 用 LO-RANSAC 但未统一到 1024 匹配。这解释了 ELoFTR 在两篇里 66.1 vs 69.4 的偏差。**读法：数量级差距（2 倍）可信，个位数差距不可比。**

**这组数字的含义**：零样本的代价在 in-domain、纹理丰富的场景上是**接近腰斩**。DINOv3-Match 自己给了根因——它只**插值** DINOv3 特征，而 16×16 patch 内特征均匀，没有学习式 coarse-to-fine 细化。这个**粒度天花板**是结构性的，不是调参能补的。

### 3.3 ScanNet-1500：三篇里两篇报了，但都不是自己的主场

| 方法 | AUC@5° | 训练域 | 读法 |
|---|---|---|---|
| AspanFormer | **26.4** | 未说明（可能含 ScanNet，**unknown**） | 若含则不公平 |
| VMatcher-B | 25.0 | 仅 MegaDepth → **跨域零样本** | 与 ELoFTR 25.0 打平 |
| ELoFTR | 25.0 | 仅 MegaDepth | — |
| SP+LG | 19.2 | 监督 | DINOv3-Match 的对照 |
| DINOv3-Match | 14.4 | 无训练 | 低于 SP+LG 4.8 点 |

**注意一个容易被漏掉的对称性**：VMatcher 在 ScanNet 上的 25.0 也是**零样本**（它只训 MegaDepth）。所以 25.0 vs 14.4 不是「监督 vs 零样本」，而是**「跨域的监督特征 vs 完全无监督的通用特征」**——前者仍领先 10.6 点。这比表面读法更精确，也更能说明「监督到底加了什么」：即使换了域，监督学到的**细化能力**仍然迁移得过来。

### 3.4 MV-RoMa 独有：最诚实的一组数字

Texture-Poor SfM 位姿 AUC@3°/5°/10°：

| 方法 | @3° | @5° | @10° |
|---|---|---|---|
| VGGT | 39.23 | 52.74 | 71.26 |
| RoMa + Dense-SfM | 49.94 | 66.23 | 81.41 |
| **MV-RoMa** | **51.79** | **66.77** | **81.74** |

对前馈 3D 方法（VGGT）领先 12 点以上，对最强成对基线只领先 **@5° +0.54 / @10° +0.33**。**这一组对照单独解释了 3.1 的结论为什么重要**：架构从成对改成多视图，只换来最后 1-3 点；而匹配器本身从 VGGT 级换到 RoMa 级，换来 12 点。**瓶颈在匹配器质量，不在「成对 vs 多视图」这个架构选择上。**

### 3.5 三篇各自的「反直觉最强证据」

这三条是各篇最值得单独记住的因果证据，也是三条轴线各自的真正贡献所在。

| 论文 | 受控对照 | 结果 | 为什么是强证据 |
|---|---|---|---|
| MV-RoMa | Table 4：无组件（=原版 RoMa）→ 仅 MV-Encoder → 二者齐用 | ETH3D acc 75.58 → 77.80 → **81.91** | 同一代码库同一权重初始化，逐组件加，**「无组件」行就是原版 RoMa** |
| VMatcher | 消融行 b/c/完整：只注意力 64.9 / 只 Mamba 65.4 / 混合 **69.5** | **7.7 > 3.1 + 3.6**，超加性 | 等参数量对照，证明混合是**必要**而非可选；且行 b（69.51ms）比行 c（80.14ms）**更快**，说明该分辨率下 Mamba 是负担不是收益 |
| DINOv3-Match | Fig. 6 / Table III：MNN(1-to-1) vs HCM+MCM(m-to-m)，**完全相同的 DINOv3 layer-19 特征 + 完全相同的 SuperPoint 关键点** | **6 数据集 × 3 阈值 = 18/18 全胜**；METU-CC @5° 7.3→**13.8** 接近翻倍 | 只差关联范式一个变量，是三篇里**最干净的单变量实验** |

**DINOv3-Match 这条尤其值得注意**：增益幅度与「设定有多歧义」高度正相关——MegaDepth（纹理丰富、歧义小）只 +1.1，METU-CC（跨模态、歧义大）接近翻倍，ScanNet（弱纹理室内）+36%。**这个单调关系本身就是机制正确的证据**，比单个数字更有说服力。

## 4. 三条轴线的代价结构（各自最该知道的一条）

### MV-RoMa：精度-密度权衡，论文没有正面讨论

ETH3D Type B（排除两视图轨迹后）：

| 方法 | accuracy @1/2/5cm | completeness @1/2/5cm |
|---|---|---|
| RoMa + Dense-SfM | 84.79 / — / — | **7.38 / 17.06 / 36.35** |
| MV-RoMa | **85.88 / 92.99 / 98.05** | 3.95 / 9.94 / 23.81 |

**5cm 处 completeness 只有对手的 65%。** 推断：MV-RoMa 单组只覆盖 1 源 + 4 目标，能生成的长轨迹（≥3 视图）数量本身就少于「穷举所有成对再串联」；一旦排除两视图轨迹，密度就掉下来。**摘要主张的「更稠密的重建」只在 Type A（含两视图轨迹）下成立。**

附带一条工程判断：Table 6 显示 **Full budget 比 DF-SfM 还慢（6 vs 5.5 min），只有 Half budget 才快（3.5 min）**，而 Table 7 显示预算减半几乎无精度损失（60.71/74.66/85.88 vs 59.97/74.60/86.23）。**论文的默认配置不是最优配置**——真要用，起点应该是 Half budget。

### VMatcher：效率优势有明确的分辨率下界

| 分辨率 | ELoFTR | VMatcher-B | VMatcher-T_Opt |
|---|---|---|---|
| 480×640 | **23.92ms** | 24.52ms（**更慢**） | 14.54ms |
| 900×1200 | 99.84ms | 85.77ms | 52.12ms |
| 1200×1600 | 222.46ms | 186.44ms | **107.80ms** |

根因是 Mamba 每层约 **0.8ms 的常数开销**（论文 5.4 节）。**这条曲线直接决定选型**：目标分辨率低于约 640 短边，VMatcher 不值得引入；1200 以上收益翻倍（222→108ms，**2.06×**）。

另有两条反直觉消融，值得作为可迁移的设计洞察记住：
- **去掉自注意力的 RoPE 反而更快更准**（69.7/81.2/88.9 @86.79ms vs 完整 69.5/81.1/88.9 @87.56ms）。论文解释：混合架构里 SSM 分支本身充当隐式位置编码器。**这与 LoFTR / ELoFTR / AspanFormer / LightGlue 全都用位置编码的惯例相反。**
- **注意力后加标准 MLP 有害**（67.7 @89.77ms vs 不加 69.5 @87.56ms），更差且更慢。

留一个 **unknown**：论文没做「MambaVision 换成同参数量的纯卷积或纯线性注意力」的对照，所以「必须是 Mamba」与「任何线性长序列算子皆可」之间没被隔离。

### DINOv3-Match：秒级延迟 + 粒度天花板

Table II（单 Intel i7-14700KF CPU 核，关联上限 1024，**不含 DINOv3 前向**）：MCM 866–1563 ms/对、HCM 582–1205 ms/对、Alg.1 611–1195 ms/对。HCM 比 MCM 便宜 1.4–1.6×，Alg.1 端到端快 16–29%——**这些都是相对改善，绝对量级仍与学习式匹配器差几个数量级**（且 CPU 单核 vs GPU 的可比性本身问题）。

理论上的贡献是实打实的：单次评估复杂度从 $O(\lvert E\rvert + \lvert E\_{in}\rvert\sqrt{\lvert V\_{in}\rvert})$ 降到 $O(\lvert E\rvert)$ ——省掉的是 MCM 用 Hopcroft–Karp 求最大基数匹配那一项。

一条实用的附带收益，论文没大声强调：**两阶段设计把超参敏感性吸收掉了**。Alg. 1 随 $q \in [0.05, 0.9]$ 变化 < 0.8 点、随 $\delta \in [0.001, 0.3]$ 变化 < 0.9 点，234 个网格点中 **229 个不低于**与参数无关的 MCM 实例；而单机制 HCM 漂移可达 3.7 / 3.6 点。原因是最终选择由参数无关的 MCM 做，HCM 只负责筛候选池。

### 一条横跨两篇的观察：特征来源与分布的匹配度

DINOv3-Match 的描述子消融给了一组极端数字（AUC@5°）：

| 数据集 | DINOv3 特征 | SP descriptor | 倍率 |
|---|---|---|---|
| MegaDepth-1500（in-domain） | 33.4 | **44.9** | SP 反超 11.5 点 |
| NAVI-Wild（OOD） | **5.8** | 2.3 | DINOv3 2.5× |
| METU-CC（跨模态） | **13.8** | 0.3 | DINOv3 **46×** |

**这不是「谁更好」，是「泛化性与 in-domain 精度是两个可交易的量」的直接量化。** 跨分布退化幅度（NAVI-Multi → NAVI-Wild 的 AUC@20°）：MASt3R **−72%**、ELoFTR **−36%**、DINOv3-Match **−26%**。MASt3R 塌得最狠有明确原因——它在 3D 中 grounding 匹配，而 NAVI-Wild 的图像对拍的不是同一个 3D 场景，前提被破坏。

## 5. 场景化选择

| 场景 | 推荐 | 理由 |
|---|---|---|
| 高分辨率（≥1200）两视图匹配，要上线 | **VMatcher-T_Opt** | 107.80ms vs ELoFTR 222.46ms，精度打平；MIT 可商用 |
| 低分辨率（≤640）两视图匹配 | **ELoFTR，不要选 VMatcher** | 480×640 上 VMatcher-B 反而更慢，Mamba 常数开销吃掉收益 |
| 室内相对位姿、离线、精度优先 | **AspanFormer** | ScanNet 上 26.4 是唯一明确压过 VMatcher 的半稠密基线（但慢一倍） |
| 多视图 SfM 前端，要跨视图一致稠密轨迹 | **MV-RoMa（Half budget）** | 目前唯一选项；但需接受无 LICENSE 的法律风险 |
| 通用两视图稠密匹配，需要可微调 / 明确许可 | **RoMa，不要选 MV-RoMa** | RoMa 是 MIT、训练开源；MV-RoMa 只在多视图 SfM 这一个用途上更好 |
| 三角化 accuracy 优先、可牺牲密度 | **MV-RoMa** | ETH3D Type B accuracy 85.88 最高 |
| 三角化 completeness 优先 | **RoMa + Dense-SfM** | Type B completeness 高出 MV-RoMa 53%（5cm 处 36.35 vs 23.81） |
| 跨模态（RGB-热成像）且明确知道是这个任务 | **XoFTR** | METU 上 in-domain AUC@20° 61.3/50.8，远超 DINOv3-Match 的 45.5/38.2；但换模态即无效 |
| 跨模态 / 未知分布，不想为每个域训一个专家 | **DINOv3-Match 的思路（需自己实现）** | METU-CC 上比 SP descriptor 强 46×，跨分布退化仅 −26% |
| 物体中心、同一 3D 场景、需 3D 一致对应 | **MASt3R** | NAVI-Multi AUC@20° 58.1 第一；但换场景塌 72% |
| 想亲手跑通一条半稠密匹配训练链路（学习目的） | **VMatcher** | 仓库里成本最低的入口：单张 3090Ti、30 epoch × ~2h ≈ 60 GPU 小时、MIT |
| 需要工程资产 / 二次开发基座 | **只有 VMatcher 合格** | MV-RoMa 无 LICENSE 无训练码；DINOv3-Match 代码不存在 |

## 6. 证据与不确定性

**证据强度分层**：
- **强（受控单变量）**：DINOv3-Match 的 m-to-m 对照（18/18，同特征同关键点）；VMatcher 的混合超加性消融（等参数量）；MV-RoMa 的 Table 4 组件消融（「无组件」行即原版 RoMa）。
- **中（同表但协议未完全统一）**：3.2 的 MegaDepth 跨篇对比（ELoFTR 锚点 66.1 vs 69.4 有 3.3 点偏差，故只信量级）。
- **弱（不可比）**：3.1 的 HPatches 跨篇对比（分辨率、视图数、匹配数量三重差异）。

**已知的不可比与缺口**：
- 三篇**无任何三者全同的（数据集 × 指标 × 协议）交集**，本文所有跨篇比较都已在 3.x 标注可比性等级。
- MV-RoMa **显存占用完全未报（unknown）**，而它用 48GB 卡、基础 672² 上采样到 1344² 且持有 5 视图多级金字塔——能否上消费级卡是复现前第一个要实测的量。
- MV-RoMa 的**视图数 V 可扩展性未验证**：全部实验 V=5，Table 5B 只比了 5 vs 1，无 V=8/16/32 曲线。像素对齐注意力复杂度对 V 是 $O(HW \cdot V^2)$ ，实用上界未知。
- VMatcher 未报**显存占用**；未做「Mamba vs 同参数量纯卷积/纯线性注意力」的隔离对照。
- AspanFormer 的训练数据**是否含 ScanNet 未说明（unknown）**——若含，则 3.3 的 26.4 vs 25.0 部分来自训练域而非架构。
- DINOv3-Match 的 **NAVI-Multi / NAVI-Wild 测试对是作者自行下采样、采样清单未发布**，这两个数据集上的数字**原则上无法被独立复现，即使代码补上也不行**。
- 三篇的开源状态差异极大且是选型的第一约束，已在第 2 节总表逐项记录。**MV-RoMa 无 LICENSE 需特别注意**：不是「宽松许可」，是**默认保留全部权利**，法律上不可再分发也不可商用。

## 7. 后续动作

- [ ] **优先实验（低成本、能验证一条独立主张）**：跑 VMatcher 的 480×640 与 1200×1600 两档计时，验证 0.8ms/层常数开销与 2.06× 加速比。MIT + 训练码齐全 + 单卡可跑，是三篇里唯一能真正动手的。
- [ ] **优先实验（MV-RoMa）**：跑 demo 实测**显存占用**与**单组 280ms** 是否成立；再跑 Table 5A 的 token 数消融验证 **T=64 是否真的无损**（512/256/64 全是 41.8）——若无损，这是可直接落地的省算力结论。
- [ ] 追踪 DINOv3-Match 仓库（当前 2 blob）。它是本仓库记录的**第五个 README-only 空壳仓库**，HCM 的理论贡献值得在代码放出后复现；若长期不放，可考虑照 Alg. 1 自行实现（复杂度 $O(\lvert E\rvert)$ ，无训练，实现量不大）。
- [ ] 追踪 MV-RoMa 是否补 LICENSE 与训练代码。当前状态下它无法作为工程资产。
- [ ] **待攒的对比**：ELoFTR / LoFTR / AspanFormer / XoFTR / MASt3R 在本仓库均无独立条目，本文多处只能用 arXiv 链接。这五篇是 image-matching 方向的承重节点，补齐后本文的 3.2 / 3.3 可以升级为同协议直接对比。
- [ ] 与 [image-matching-methods.md](./image-matching-methods.md) 的关系：那份是「成对精度轴」的排序，本文是「三条正交轴」。若日后 RoMa v2 / LoMa 也报了多视图或效率数字，两份需要合并考虑。
