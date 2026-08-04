---
type: direction-insights
title: "Vision Foundation Models 方向判断沉淀"
direction: [vision-foundation-models]
status: living
confidence: medium
updated: 2026-08-04
---

# Vision Foundation Models 方向判断沉淀

> **这个文件存什么**：跨论文成立、且不属于任何单篇的**方向性判断**。每条都指向本目录 comparison 文件里带数字的论证处，不在此重复数据。
> **不存什么**：单篇结论（`papers/vision-foundation-models/<slug>.md`）、方法对照表（同目录两份 comparison）、跨方向工作方法（[`KB-MEMORY.md`](../../KB-MEMORY.md)）。
> **可信度标注**：每条末尾标「论文级对照」（同协议同表）或「机制推断」（跨论文拼接）。

## 结论先行：本方向当前最重要的五条判断

1. **同一个设计特性会被两篇论文用相反的价值评价** —— 这不是矛盾，是任务依赖，且已有受控数字支撑。
2. **官方 DINOv2 的强度很大程度来自蒸馏链条** —— 第三方三方对照给出的诊断，DINO 家族自己没说。
3. **DINOv2/v3 的 patch 特征混入了绝对位置信息** —— 两篇独立测量互证，做几何/匹配任务前必须知道。
4. **「同参数量」比「更好的数字」更值得信** —— 本方向唯一能干净归因的对照形式。
5. **`license.spdx_id` 在本方向系统性误导** —— 代码许可与权重许可分离已撞到三次。

---

## 1. 同一个设计特性会被相反地评价 —— 任务依赖，有数字

V-JEPA 2 明确说在表示空间预测让「容量不必浪费在草叶、纹理这类不可预测细节上」，把这当作**优于生成式的理由**。GenCeption 反过来指出联合嵌入式「**刻意丢弃像素级细节**」，而几何任务（深度、法向）恰恰需要这些细节。

**两篇说的是同一件事，只是评价相反** —— JEPA 的设计优点在几何任务上变成了缺点。这个张力有数字支撑，不是纯思辨：

| 骨干 | 预训练范式 | 参数量 | 平均 AbsRel（越低越好） |
|---|---|---|---|
| V-JEPA-H | 联合嵌入预测 | 0.6B | 0.281 |
| VideoMAE V2-G | 掩码重建（像素） | 1B | 0.154 |
| **WAN 2.1-S** | **生成式（文生视频扩散）** | 1.3B | **0.122** |

这是本方向**目前唯一一组同源微调数据（7.5K 视频 / 0.9M 帧）下的跨范式受控对照**：下游头相同、任务相同，只有预训练骨干一个变量。

**必须打的折**：规模没对齐（0.6B / 1B / 1.3B）。但规模差距 2.2× 远小于性能差距 2.3×，**方向性结论成立，精确幅度不可信**。

**推论（本方向最该记住的选型规则）**：「哪种预训练更好」这个问法没有答案，只有「对哪类下游任务更好」。**评估一篇新的预训练工作，第一件事是看它在什么任务上报数字，第二件事是看它刻意丢掉了什么。**

论证：[visual-pretraining-paradigms.md §2](visual-pretraining-paradigms.md) ｜ 证据强度：**论文级受控对照**（同源数据只换骨干），机制解释为两篇各自的自述、可交叉验证

**同类模式在另一处重现（同一方法内部）**：Franca 的两个创新都主要作用于 patch 级，于是它的成绩呈现「稠密赢、全局平」的分布 —— 对官方 § 版 DINOv2-B，分类落后（k-NN 79.5 vs 82.1、IN-val 82.6 vs 84.5），稠密互有胜负（VOC 89.4 vs 90.2 略输，但 DAVIS VOS 70.6 vs 68.5、TokenCut VOC12 **59.1 vs 48.3** 明显赢）。**这个分布与方法设计自洽，是加分而非减分** —— 读到这类不均匀成绩，先问它的改动作用在哪一层。

## 2. 官方 DINOv2 的强度很大程度来自蒸馏链条

Franca 做了一件 DINO 三代都没做的事：**用同一套超参在 IN-21K 上重训不加蒸馏的 DINOv2-B/L 当 † 基线**。三方对照：

| | VOC 线性分割 | ADE20K | k-NN |
|---|---|---|---|
| DINOv2-B †（同超参、不蒸馏、IN-21K） | 86.9 | 41.3 | 77.0 |
| **Franca-B**（无 teacher，从头训） | **89.4** | **46.2** | 79.5 |
| DINOv2-B §（官方，蒸馏自 ViT-G、LVD-142M） | 90.2 | 49.7 | 82.1 |

**† 版本掉得很明显，而 Franca-B 在没有 teacher 的条件下就追到了 § 版附近。**

**推论**：判断「DINO 家族的代际提升里方法改进与蒸馏链条各占多少」时，这是唯一的直接证据。**读任何「DINOv2/v3 有多强」的论断，要先问它是 § 版还是 † 版** —— 用官方蒸馏权重当基线，会系统性高估「配方本身」的贡献。

论证：[dino-family.md §2 表后说明](dino-family.md)、[visual-pretraining-paradigms.md §4](visual-pretraining-paradigms.md) ｜ 证据强度：**论文级受控对照**（同数据同超参同「不蒸馏」条件，这是唯一干净的形式）

## 3. DINOv2/v3 的 patch 特征混入了绝对位置信息

**两篇独立测量互证**，这在本方向少见：

- **Franca Figure 6（诊断）**：把 COCO patch k-means 到 65k 簇，统计每簇内 patch 二维坐标的**熵**。DINOv2 有大量**低熵簇**（簇内 patch 来自固定位置）→ 簇分配部分是被**位置**而非语义驱动的。RASA 后训练把熵抬上去。**这把位置偏置从猜测变成了测量。**
- **DINOv3-Match 消融（下游后果）**：`w/o debias` 最伤，ScanNet AUC@5° **14.4 → 6.2（约腰斩）**。

**推论（可直接行动）**：任何要在 DINOv2/v3 特征上做**几何或匹配**任务的工作，都应该先做一次位置去偏。RASA 的实现线性探出可预测 patch 坐标的二维子空间并减掉，迭代 8-9 次，**可折叠进最后一层、推理零开销** —— 代价几乎为零，所以这条不是「值得考虑」而是「没理由不做」。

论证：[dino-family.md §2](dino-family.md)（Franca 侧）+ [image-matching/insights.md](../image-matching/insights.md) 与 DINOv3-Match 条目（下游侧）｜ 证据强度：**论文级双源**（一篇测量成因、一篇量化后果，且互不引用）

**顺带一条相关的机制洞察**：C-RADIOv4 的 shift equivariance 动机是以前的特征蒸馏损失让学生**连教师的固定模式噪声一起学**（SigLIP2 边界「洞」、SAM 的 ViTDet 窗口边缝、DINOv3-H+ 的高幅值噪声斑）。做法是给学生和每个教师**各自独立地按 patch 整数倍随机平移 crop**，让学生无法知道「自己第 $u$ 个 patch 对应教师第几个 patch」。Figure 2 显示 DINOv3 有 out-of-place speckles 而 C-RADIOv4 没有 —— **这是「学生局部超过教师」的具体实例**，与位置偏置是同一类问题（backbone 特征里混了与语义无关的位置相关成分）。

## 4. 「同参数量」比「更好的数字」更值得信

本方向能干净归因的对照只有一种形式：**固定规模，只换方法**。已收集到的实例：

- **C-RADIOv4-H 与 RADIOv2.5-H / C-RADIOv3-H 参数量完全相同（631M）**，报告反复强调「同等计算复杂度」→ ADE20k **+2.45** 可归因于教师质量 + 蒸馏算法，**不掺规模因素**。
- **反例（§1 的折扣）**：GenCeption Table 2 的三档规模不齐，所以只能读方向不能读幅度。
- **V-JEPA 2 Figure 3 是另一种干净形式** —— 四条 scaling 轴逐项隔离：模型规模 **+1.5** > 数据 2M→22M 的 +1.0 > 迭代 +0.8 > 分辨率/时长 +0.7，累计 +4.0。**能看出哪条轴值得投，这比总提升数字有用得多。**

**但「同参数量」也不能自动信到底** —— C-RADIOv4 **全篇零消融**，四项改动（10 档随机分辨率 / shift equivariance / DAMP / balanced summary loss）**无一被隔离评估**。后果很具体：**+2.45 里有多少来自「DINOv3 比 DINOv2 强」这个免费午餐、有多少来自本文方法，读者无法知道**。作者结论里的措辞是「归功于基础模型的进步，**特别是 DINOv3**，以及蒸馏算法的改进」—— 这个排序本身可能就暗示了主次。

**推论**：同参数量给出的是「提升不来自规模」这个否证，不是「提升来自本文方法」这个肯定。**两者之间还差一组消融。**

论证：[visual-pretraining-paradigms.md §4/§5](visual-pretraining-paradigms.md) ｜ 证据强度：**论文级**（参数量与消融存在性直接可查）

## 5. 「少数据也能行」的论断要拆开归因

GenCeption 想证伪「几何能力需要几何专用预训练」这条更窄的主张，这一步**没走通**：

| 方法 | 预训练帧数 | 平均 AbsRel |
|---|---|---|
| GenCeption-L | **1.23M** | 0.071 |
| VGGT-Ω | ~600M | **0.067** |

**仍然是 VGGT-Ω 更好。** 「7×–500× 少数据」买到的是 "comparable" 而非超越。

更关键的是归因：这个 0.071 是**在大量几何 GT 监督下后训练出来的**（Blender 渲染深度/法向 + TartanAir/VKITTI/MVS-Synth）。而论文用来支撑「几何先验来自生成预训练」的 Figure 9 **只是训练损失曲线，不是下游指标** —— 它只能证明「预训练层越多收敛越快越低」，**不能拆分「几何先验来自生成预训练」与「几何监督来自后训练标签」各占多少**。

**正确的表述**：几何先验的**获取成本**可以被生成式预训练大幅摊薄，但几何**监督**这一步一步没省。

**推论（可迁移的读法）**：看到「用 N× 更少数据达到 comparable」，要问两件事 —— (a) comparable 是持平还是仍落后；(b) 省下的是预训练数据还是也省了下游监督。这两问能过滤掉本方向大部分过强的表述。

论证：[visual-pretraining-paradigms.md §3](visual-pretraining-paradigms.md) ｜ 证据强度：**论文级数字 + 明确的证据不足判定**（Figure 9 的性质是可直接核查的）

## 6. 「全开源」在本方向普遍名实不符，且许可证系统性误导

**`license.spdx_id` 只报代码许可，权重常另有一份更严的**。已撞到三次：

- **Franca** —— 仓库 `LICENSE` 是 Apache-2.0（代码），但 `LICENSE_MODEL` 是 **Research-Only RAIL-AMS 明确禁商用**，`LICENSE_DATASET` 引 ImageNet 非商用条款。**把 Franca 当「Apache-2.0 可商用 backbone」是误读，而 GitHub API 只报 Apache-2.0，正是误读的来源。**
- **C-RADIOv4** —— API 报 NOASSERTION，实为 **NVIDIA Open Model License（权重商用可）**，而**代码是 NC**。方向与 Franca 相反，同样不能按 spdx 读。
- **DINOv3** —— 自定义 DINOv3 License，部分权重需申请。

**「训练开源」也要拆两层**：
- **Franca 只成立到「配方可复现」** —— 训练代码、configs、RASA 训练码、`dataset_prep.md` 都齐，但那 128 个 parquet shard 指向的 `laion/laion-coco` **已重定向到 gated 的 `laion/relaion-coco`**，且 LAION 是 **URL 列表**，链接腐烂后**拿不到同一份 599,187,600 张图**。
- **C-RADIOv4 训练不可复现** —— 96 blobs，唯一 train 脚本是下游的 `mmseg/train.py`，README `## Training` 仍写 `_Coming Soon_`，数据组成/batch/lr/迭代数/三项损失权重全部未披露。**当 baseline 没问题，当研究对象要复现则不行。**
- **GenCeption 代码不存在** —— 项目页 Code 按钮是被注释掉的 "Code (TBA)" 占位符、**不含任何 URL**；GitHub 搜索 `q=GenCeption` 仅 2 个结果且**均非本论文**（`EQTPartners/GenCeption` 是 2024 年同名的无关 MLLM benchmark，`genception/genception.github.io` 就是项目页）。**不构造推测仓库地址。**

**本方向唯一「训练全开」的一档是 V-JEPA 2** —— MIT（代码与权重一致）、`app/vjepa` / `app/vjepa_2_1` / `app/vjepa_droid` 三套入口 + 全套 pretrain/cooldown yaml。

核实手法见 skill [`open-source-tracking`](../../.claude/skills/open-source-tracking/SKILL.md)。

论证：[visual-pretraining-paradigms.md §1 总表/§5](visual-pretraining-paradigms.md)、[dino-family.md §2](dino-family.md) ｜ 证据强度：**论文级 + 仓库实查**（2026-08-03 复核）

## 7. 「可行性证明」与「可部署系统」要分开记

V-JEPA 2 的 62 小时后训练确实换来 grasp cup **65%** / pick-and-place cup **80%** 零样本成功率（Octo 对照仅 15%，encoder 全程冻结），但边界必须写清：

- 任务是**桌面单物体的原子技能**；
- **pick-and-place 依赖人给两张子目标图**；
- 目标**只能是图像不能是语言**；
- **相机位置需要人工试出来**（Figure 16 显示推断坐标轴的旋转误差随相机角度近似线性变化）。

**这是可行性证明而非可部署系统。** 但它的两条现实路径**都真的走得通**（已发布权重做下游评测、Droid 复现 AC 后训练），因为训练码与 yaml 全在 —— 这与「代码不存在」是完全不同的状态。

**推论**：本方向报「零样本成功率」时必须同时报**人工介入项**（子目标图、相机位、目标模态）。少了这一列，65%/80% 会被读成通用能力。

论证：[visual-pretraining-paradigms.md §5](visual-pretraining-paradigms.md)、[../world-models/robot-world-action-models.md](../world-models/robot-world-action-models.md) 关键指标行 ｜ 证据强度：**论文级**（限制条件均为论文自述）

## 8. 「聚合模型」的价值在经济性，不在单项峰值

C-RADIOv4 同时蒸 SigLIP2 + DINOv3 + SAM3，**每项单独能力不必然超对应教师**：

- 分割 ADE20k **55.20 vs DINOv3-7B 55.9**（**1/10.6 参数打到教师 98.7%**，1536px 下差距收窄到 0.08）；
- SA-Co/Gold **44.7 vs SAM3 54.1**（差距明显）；
- **SAM3 教师不提升任何选定 benchmark** —— 纯粹为了换掉 SAM3 视觉编码器这个能力而引入，作者自己就是这么说的。

**推论**：评价聚合/蒸馏模型不该用「是否超过每个教师」，该用「同等参数量下能力覆盖面」。这两个问法会给出完全相反的结论。

**一条可直接用的选型结论**：C-RADIOv4-SO400M（412M）的 ADE20k **55.14 vs H（631M）的 55.20 —— 差 0.06 几乎白拿**，但 zero-shot 差 1.08（82.01 vs 83.09）。**稠密任务白拿，全局语义 H 仍有优势。** 这个分裂本身也印证 §1：不同任务对同一模型的排序不同。

论证：[visual-pretraining-paradigms.md §5/§6](visual-pretraining-paradigms.md) ｜ 证据强度：**论文级**

## 9. 谱系断裂：本方向已知的承重节点缺口

- **P0 —— VideoMAE V2**。它是 §1 那张跨范式对照表的**中间档**，本仓无条目导致该表有一档只能引二手数字。补齐后能把「生成式 > 掩码式」这一步的可信度提高，收益最大。
- **P1 —— SigLIP 2**（C-RADIOv4 的教师之一，且是「需要文本 zero-shot 就别选 Franca」这条判断的对照方：Franca IN-R 64.3 vs SigLIP 2 的 95.7）、**WAN 2.1**（GenCeption 的骨干，Apache-2.0 开源开权重，**是绕过 GenCeption 无代码的唯一入口**）、**VGGT-Ω**（§5 的对照方，0.067 那个数字的出处）。
- **待补的两处交叉引用**：在 [dino-family.md](dino-family.md) 里补 Franca（已做，2026-08-03）；在 [robot-world-action-models.md](../world-models/robot-world-action-models.md) 里补 V-JEPA 2 的世界模型侧（已做，2026-08-03）。

## 10. 优先级最高的自建实验

1. **拿 WAN 2.1 复现 GenCeption 的固定 $t=0$ 前馈特征提取**，与 V-JEPA 2（MIT、权重已发布）在同一份深度数据上做 AbsRel 对照。两个骨干都真实可得，**这是绕过 GenCeption 无代码验证其核心主张的唯一路径**。注意 GenCeption 用的不是扩散的**生成能力**而是扩散预训练**留下的表示** —— 固定时间步、喂干净 latent、单次前向。
2. **补 V-JEPA 2 ViT-g 1B 的几何对照** —— 填掉本方向最重要的一条 unknown：§1 用的是 V-JEPA-H **0.6B**，而 V-JEPA 2 旗舰是 **ViT-g 1B**，且其 Figure 3 显示模型规模是贡献最大的一条轴（+1.5）。**拿 0.6B 代表整个 JEPA 路线对该路线不利。** 这个实验只需下游微调不需预训练。
3. **在 DINOv2/v3 特征上做一次 RASA 式位置去偏，测下游几何任务增益** —— §3 的两条证据已经指明方向，RASA 推理零开销，成本极低。
4. **拆 C-RADIOv4 的四项改动** —— **当前做不到**（零消融 + 训练码 Coming Soon）。列在这里是为了记住这条路被堵住了，等 `## Training` 从 `_Coming Soon_` 变成实际内容再动。

## Sources

本文件不引一手论文，所有数字与论证均在以下 comparison 文件内：

- [visual-pretraining-paradigms.md](visual-pretraining-paradigms.md) —— §1/§4/§5/§6/§7/§8/§10 的论证处（跨路线的范式对比）
- [dino-family.md](dino-family.md) —— §2/§3/§6 的论证处（同一条路线内的代际演进）
- [../world-models/robot-world-action-models.md](../world-models/robot-world-action-models.md) —— §7 的机器人侧限制
- 跨方向的工作方法在 [`KB-MEMORY.md`](../../KB-MEMORY.md)
