---
type: direction-insights
title: "Image Matching 方向判断沉淀"
direction: [image-matching]
status: living
confidence: medium
updated: 2026-08-04
---

# Image Matching 方向判断沉淀

> **这个文件存什么**：跨论文成立、且不属于任何单篇的**方向性判断**。每条都指向本目录 comparison 文件里带数字的论证处，不在此重复数据。
> **不存什么**：单篇结论（`papers/image-matching/<slug>.md`）、方法对照表（同目录两份 comparison）、跨方向工作方法（[`KB-MEMORY.md`](../../KB-MEMORY.md)）。
> **可信度标注**：每条末尾标「论文级对照」（同协议同表）或「机制推断」（跨论文拼接）。

## 结论先行：本方向当前最重要的四条判断

1. **成对匹配器的质量仍是整条链路的瓶颈** —— 三篇从三个方向撞到同一面墙。
2. **泛化性与 in-domain 精度是两个可交易的量** —— 已被 46× 量级的量化，不是修辞。
3. **本方向的基准饱和度分化严重** —— MegaDepth-1500 已饱和，难/跨域基准才有区分度。
4. **协议不统一是本方向最大的隐性坑** —— 同一方法同一基准跨论文差 2 点是常态，差 20 点也出现过。

---

## 1. 成对匹配器的质量仍是整条链路的瓶颈

MV-RoMa / VMatcher / DINOv3-Match 三篇动的是三个正交自由度（视图数、算子、特征来源+关联范式），但都在同一面墙上停下：

- **MV-RoMa** 把架构从成对改成多视图联合，Texture-Poor SfM 位姿只换来 **@5° +0.54 / @10° +0.33**（对最强成对基线 RoMa+Dense-SfM）。同一张表上，匹配器从 VGGT 级换到 RoMa 级换来 **12 点以上**。
- **VMatcher** 把注意力换成 Mamba 混合，MegaDepth 精度纹丝不动（69.6 vs ELoFTR 69.4），论文 5.2 节自己写各模型差异 "minimal (≈1.2% in AUC@10°)"。
- **DINOv3-Match** 把监督特征换成冻结 DINOv3，in-domain 被碾压（MegaDepth @5° 33.4 vs 69.6，接近腰斩）。

**读法**：这三篇的贡献都不在「更准」，而在各自那根轴上换到了别的东西（多视图轨迹 / 时间 / 跨分布不塌）。**「架构还能怎么改」这个问法目前回报很低；回报在匹配器本身的质量与在别的轴上做交易。**

论证：[multiview-efficiency-zeroshot-axes.md §3.4](multiview-efficiency-zeroshot-axes.md)（+0.54 vs 12 点的对照最直接）、[§3.2](multiview-efficiency-zeroshot-axes.md)、结论先行段 ｜ 证据强度：三条各为**论文级对照**（MV-RoMa 是同表同协议，最硬），但**「三篇撞同一面墙」这层归纳是本仓的**

## 2. 泛化性与 in-domain 精度是可交易的量

DINOv3-Match 的描述子消融给出了这条判断的量化版本（AUC@5°，同关键点同流程，只换描述子）：

| 数据集 | DINOv3 特征 | SP descriptor | 谁赢多少 |
|---|---|---|---|
| MegaDepth-1500（in-domain） | 33.4 | **44.9** | SP 反超 11.5 点 |
| NAVI-Wild（OOD） | **5.8** | 2.3 | DINOv3 2.5× |
| METU-CC（跨模态） | **13.8** | 0.3 | DINOv3 **46×** |

跨分布退化幅度（NAVI-Multi → NAVI-Wild AUC@20°）同向：MASt3R **−72%**、ELoFTR **−36%**、DINOv3-Match **−26%**。

**两条可迁移的推论**：
- **选型问题应该写成「你的分布已知吗」，不是「哪个更准」。** 分布已知 → 监督专家（跨模态还有 XoFTR 这种域内专家，METU in-domain AUC@20° 61.3 远超 DINOv3-Match 的 45.5）；分布未知 → 通用特征。
- **退化幅度本身是一个该报的指标**，且比绝对精度更能预测上线表现。MASt3R 塌 72% 有明确机制原因：它在 3D 中 grounding 匹配，而 NAVI-Wild 的图像对拍的不是同一个 3D 场景 —— **前提被破坏，不是能力不够**。这个区分很重要，否则会误判为「MASt3R 不鲁棒」。

论证：[multiview-efficiency-zeroshot-axes.md §4 一条横跨两篇的观察](multiview-efficiency-zeroshot-axes.md) ｜ 证据强度：**论文级单变量对照**（同特征提取流程只换描述子）

## 3. 基准饱和度分化严重，选错基准会看不见真实进步

**MegaDepth-1500 已饱和** —— RoMa v2 vs v1 在这里几乎持平（62.8 vs 62.6 @5°），据此会得出「v2 没进步」的错误结论。v2 的真实增益在别处：

- ScanNet-1500（室内）**+1.8/+2.8/+2.9**；
- 困难/跨域 EPE 成倍下降：TartanAir Wide-Baseline **60.61 → 13.82**、ScanNet++ v2 **27.52 → 4.00**、AerialMegaDepth **25.05 → 4.12**（论文称 −84%）。

**同一模式在 VMatcher 上重现**：它在 MegaDepth 上与 ELoFTR 打平，真实卖点是时间 −34%；若只看 MegaDepth AUC 会认为它无贡献。

**推论：本方向报结果应默认带一个难/跨域基准**，否则改进不可见。且**「在饱和基准上持平」不是负面结果**，要看该论文声称在哪根轴上进步。

论证：[image-matching-methods.md §3.1/§3.2/§3.3](image-matching-methods.md) ｜ 证据强度：**论文级**（RoMa v2 论文内自行复算 v1，同协议）

## 4. 协议不统一是本方向最大的隐性坑

已收集到的实例，按严重度排：

- **WxBS 差 20 点以上** —— RoMa v1 论文报 mAA@10px = **80.1**；RoMa v2 论文报 RoMa = **60.8**、v2 = **55.4**。同一方法同一基准，两套数字量级不同（v2 用更难设定）。**绝对值完全不可跨论文引用**；而在 v2 自己的协议下 v2 相对 v1 在 WxBS 上是**退步**的。
- **ELoFTR 在 MegaDepth 上 66.1 vs 69.4**（DINOv3-Match vs VMatcher）—— 差 3.3 点，源于 DINOv3-Match 统一 LO-RANSAC 阈值 1px + 关联数统一 top 1024，VMatcher 未统一匹配数。
- **LightGlue 在 MegaDepth 上 49.9 vs 51.0**（自报 vs RoMa v1 论文报）—— RANSAC 设置不同。
- **HPatches 三重差异不可比** —— MV-RoMa 上采样到 1344²、1 源 + 5 目标、balanced sampling 数量未报；VMatcher 短边 480、两图、半稠密。表面 71.9 vs 70.2 看着接近，**三个变量都不同，只能说都在合理档位**。
- **LoMa 只报相对提升**（HardMatch +18.6 mAA 等，全部相对 ALIKED+LightGlue），且其基准与主流表不重叠 → 当前无法同表对齐。

**由此形成的默认工作规则（三条）**：
1. 引用任何数字必须带来源（自报 / 哪篇论文复算 / 统一 benchmark），三者不可同表并列。
2. **量级差距可信，个位数差距不可比** —— 这是本方向唯一稳的读法。§1 的 69.6 vs 33.4（2 倍）与 §2 的 46× 之所以能作结论，正因为它们是量级。
3. 看到「零样本 vs 监督」的对比先查训练域 —— VMatcher 在 ScanNet 上的 25.0 **本身也是零样本**（它只训 MegaDepth），所以 25.0 vs 14.4 不是「监督 vs 零样本」而是**「跨域的监督特征 vs 完全无监督的通用特征」**，且前者仍领先 10.6 点。这个更精确的读法给出更有价值的结论：**监督学到的细化能力即使换域也迁移得过来。**

同类未决：AspanFormer 训练数据是否含 ScanNet **未说明（unknown）** —— 若含，§3.3 的 26.4 vs 25.0 部分来自训练域而非架构。

论证：[image-matching-methods.md §3.5](image-matching-methods.md)、[multiview-efficiency-zeroshot-axes.md §3.1/§3.2/§3.3/§6](multiview-efficiency-zeroshot-axes.md) ｜ 证据强度：**论文级**（都是两篇论文的数字直接对照）

## 5. 值得当设计缺省的三条机制洞察

三条各有论文级消融，且**都与本方向的既有惯例相反**，所以值得单列：

- **混合算子是超加性的，不是折中** —— VMatcher 等参数量消融：只注意力 64.9、只 Mamba 65.4、混合 **69.5**，即 **7.7 > 3.1 + 3.6**。证明混合是**必要**而非可选。但注意行 b（69.51ms）比行 c（80.14ms）**更快** —— 该分辨率下 Mamba 是负担不是收益，这与下一条呼应。
- **混合架构里 SSM 分支充当隐式位置编码器** —— 去掉自注意力的 RoPE **反而更快更准**（69.7/81.2/88.9 @86.79ms vs 完整 69.5/81.1/88.9 @87.56ms）。**LoFTR / ELoFTR / AspanFormer / LightGlue 全都用位置编码**，这条与全行业惯例相反。同篇另一条：注意力后加标准 MLP **有害**（67.7 @89.77ms，更差且更慢）。
- **m-to-m 关联范式全面优于 1-to-1** —— DINOv3-Match 在**完全相同的 DINOv3 layer-19 特征 + 完全相同的 SuperPoint 关键点**下，只换关联范式（MNN → HCM+MCM），**6 数据集 × 3 阈值 = 18/18 全胜**，METU-CC @5° 7.3→**13.8** 接近翻倍。这是三篇里最干净的单变量实验。且**增益幅度与「设定有多歧义」单调正相关**（MegaDepth +1.1、ScanNet +36%、METU-CC 近翻倍）—— 这个单调关系本身就是机制正确的证据，比单个数字更有说服力。

**一条隔离缺口**：VMatcher 没做「MambaVision 换成同参数量纯卷积或纯线性注意力」的对照，所以「必须是 Mamba」与「任何线性长序列算子皆可」之间**没被隔离**。这是复现该篇时最该补的一个实验。

论证：[multiview-efficiency-zeroshot-axes.md §3.5/§4](multiview-efficiency-zeroshot-axes.md) ｜ 证据强度：**论文级受控消融**（三条都是等参数量或单变量）

## 6. 效率优势通常有分辨率下界，报单点数字会误导

VMatcher 的计时曲线（档分辨率）：

| 分辨率 | ELoFTR | VMatcher-B | VMatcher-T_Opt |
|---|---|---|---|
| 480×640 | **23.92ms** | 24.52ms（**更慢**） | 14.54ms |
| 900×1200 | 99.84ms | 85.77ms | 52.12ms |
| 1200×1600 | 222.46ms | 186.44ms | **107.80ms** |

根因是 Mamba 每层约 **0.8ms 的常数开销**（论文 5.4 节）。**推论：任何声称「快 N×」的方法都要问「在哪个分辨率/序列长度上」** —— 常数开销型的加速在小输入上会翻转为减速。低于约 640 短边不该引入 VMatcher；1200 以上收益 **2.06×**。

**同类的一个反向实例**：MV-RoMa 的 Table 6 显示 **Full budget 比 DF-SfM 还慢**（6 vs 5.5 min），只有 Half budget 才快（3.5 min），而 Table 7 显示预算减半几乎无精度损失。**论文的默认配置不是最优配置** —— 这是读这类论文该有的默认怀疑。

论证：[multiview-efficiency-zeroshot-axes.md §4](multiview-efficiency-zeroshot-axes.md) ｜ 证据强度：**论文级**

## 7. 「更稠密的重建」这类摘要主张要看它在哪个子协议下成立

MV-RoMa 摘要主张更稠密，但 ETH3D **Type B**（排除两视图轨迹后）completeness 只有对手的 **65%**（5cm 处 23.81 vs RoMa+Dense-SfM 的 36.35），accuracy 则更高（85.88 vs 84.79）。

机制解释：MV-RoMa 单组只覆盖 1 源 + 4 目标，能生成的长轨迹（≥3 视图）本身少于「穷举所有成对串联」；一旦排除两视图轨迹密度就掉下来。**所以它实际是精度-密度权衡，而论文没有正面讨论这一点。** 摘要主张只在 Type A（含两视图轨迹）下成立。

**推论**：三角化类结果看到「更稠密/更准」要先问是哪个 Type / 哪个子集，两个指标要一起看。选型上这直接分叉：accuracy 优先 → MV-RoMa；completeness 优先 → RoMa + Dense-SfM。

论证：[multiview-efficiency-zeroshot-axes.md §4](multiview-efficiency-zeroshot-axes.md) ｜ 证据强度：**论文级数字，机制解释为推断**

## 8. 开源与许可：本方向的实际约束比精度更硬

- **无 LICENSE ≠ 宽松** —— MV-RoMa 72 blob 内无 LICENSE 文件 → 按默认版权**保留全部权利**，法律上不可再分发也不可商用，比 CC BY-NC 更严。且它**无训练码**。**结论：MV-RoMa 目前不能作为工程资产**，只在多视图 SfM 这一个用途上比 RoMa 更好；通用稠密匹配要可微调/明确许可就选 RoMa（MIT + 训练开源）。
- **DINOv3-Match 是本仓记录的第五个 README-only 空壳仓库**（2 blob：LICENSE + README）。它的 HCM 理论贡献（单次评估复杂度从 $O(\lvert E\rvert + \lvert E\_{in}\rvert\sqrt{\lvert V\_{in}\rvert})$ 降到 $O(\lvert E\rvert)$ ）值得复现，且**无训练、实现量不大**，长期不放可自行实现。
- **一个原则上无法复现的缺口** —— DINOv3-Match 的 NAVI-Multi / NAVI-Wild 测试对是作者自行下采样、**采样清单未发布**，这两个数据集上的数字**即使代码补上也无法独立复现**。这比「代码未开源」更难补。
- **`partial` 这个档位在本方向有典型实例** —— LightGlue 主仓库仅推理，训练在同组织独立仓库 `cvg/glue-factory`。这不是复现障碍，与 `false` 必须区分开。
- **VMatcher 是本方向唯一工程可用的新作**：MIT、训练+推理全开、**单张 3090Ti × 30 epoch ≈ 60 GPU 小时可复现**。它同时是仓库里成本最低的半稠密匹配训练入口。

核实手法见 skill [`open-source-tracking`](../../.claude/skills/open-source-tracking/SKILL.md)。

## 9. 谱系断裂：本方向已知的承重节点缺口

**ELoFTR / LoFTR / AspanFormer / XoFTR / MASt3R** 五篇在本仓库均无独立条目，两份 comparison 多处只能用 arXiv 链接指过去。它们是本方向的承重节点：

- **ELoFTR / LoFTR** —— VMatcher 的直系对照基线，§3/§5/§6 的所有数字都以它为锚。
- **AspanFormer** —— ScanNet 上唯一明确压过 VMatcher 的半稠密基线（26.4 vs 25.0），但训练域 unknown 使这个对照当前无法定论。
- **XoFTR** —— 跨模态域内专家，是 §2 「分布已知就用专家」这条判断的实证支点。
- **MASt3R** —— §2 里退化 −72% 的机制解释（3D grounding 的前提被破坏）需要它的独立条目才能讲完整。

**补齐后的直接收益**：`multiview-efficiency-zeroshot-axes.md` 的 §3.2 / §3.3 可从「协议未统一，只信量级」升级为同协议直接对比。

## 10. 优先级最高的自建实验

1. **VMatcher 两档计时** —— 跑 480×640 与 1200×1600，验证 0.8ms/层常数开销与 2.06× 加速比。MIT + 训练码齐全 + 单卡可跑，是三篇里唯一能真正动手的，也是验证 §6 的最低成本路径。
2. **补 VMatcher 缺的隔离对照** —— MambaVision 换同参数量纯卷积/纯线性注意力，回答 §5 留下的 unknown。
3. **MV-RoMa 显存实测 + token 数消融** —— 显存**完全未报**而它用 48GB 卡、672² 上采样到 1344²、持 5 视图多级金字塔，能否上消费级卡是复现前第一个要测的量；Table 5A 的 T=64 是否真无损（512/256/64 全是 41.8），若成立是可直接落地的省算力结论。
4. **MV-RoMa 的 V 可扩展性** —— 全部实验 V=5，Table 5B 只比了 5 vs 1，无 V=8/16/32 曲线；像素对齐注意力对 V 是 $O(HW \cdot V^2)$ ，实用上界未知。

## Sources

本文件不引一手论文，所有数字与论证均在以下 comparison 文件内，按 §x 索引：

- [multiview-efficiency-zeroshot-axes.md](multiview-efficiency-zeroshot-axes.md) —— §1/§2/§4/§5/§6/§7/§8/§10 的论证处（三条正交轴）
- [image-matching-methods.md](image-matching-methods.md) —— §3/§4 的论证处（成对精度轴的排序）
- 跨方向的工作方法在 [`KB-MEMORY.md`](../../KB-MEMORY.md)
