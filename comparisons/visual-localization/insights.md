---
type: direction-insights
title: "Visual Localization 方向判断沉淀"
direction: [visual-localization]
status: living
confidence: medium
updated: 2026-08-04
---

# Visual Localization 方向判断沉淀

> **这个文件存什么**：跨论文成立、且不属于任何单篇的**方向性判断**。每条都指向 [feed-forward-visual-relocalization.md](feed-forward-visual-relocalization.md) 里带数字的论证处，不在此重复数据。
> **不存什么**：单篇结论（`papers/visual-localization/<slug>.md`）、方法对照表（同目录 comparison）、跨方向工作方法（[`KB-MEMORY.md`](../../KB-MEMORY.md)）。
> **可信度标注**：每条末尾标「论文级对照」（同协议同表）或「机制推断」（跨论文拼接）。
>
> 本方向目前 5 篇、1 份 comparison，是仓库里最薄的一个方向，判断条数相应较少。

## 结论先行：本方向当前最重要的四条判断

1. **「地图是什么」这一个选择决定了建图成本、精度上限、失败模式三者** —— 分三型即可读懂本方向大部分论文。
2. **中位误差与阈值精度度量的是不同的东西** —— 只报一个会系统性误导。
3. **杠杆点正从「训练配方」移向「推理时如何组织输入」** —— 冻结版已拿走大部分增益。
4. **本方向最有价值的两条贡献都可以零成本单独迁移** —— 在两篇都未开源的情况下这是唯一能落地的部分。

---

## 1. 「地图是什么」决定了三件事

本方向六个方法分属三种对「地图是什么」的回答，而**建图成本、精度上限、失败模式三者的取舍基本由这个分型决定**：

| 地图形态 | 代表 | 建图成本 | 强在哪 | 崩在哪 |
|---|---|---|---|---|
| **烧进权重**（SCR / APR） | ACE / GLACE / MARePo | ACE 5min、GLACE 25min，**每场景** | 静态密集覆盖下精度无对手 | 覆盖不到的区域彻底崩（双峰分布） |
| **三角化成点云**（结构化） | hLoc / MASt3R+Kapture | **~3–4h** | 结构一致 + 密集覆盖的大场景 | 稀疏环境、重复纹理会匹错 |
| **留在特征域**（前馈） | Reloc3r（逐对）/ Reloc-VGGT、MultiLoc（多视图联合）/ FastForward（特征集合 + 显式 correspondences） | **一次检索：3–30s** | 长尾自定义地图、稀疏环境、少出大错 | 动态变化室内；密集覆盖场景下不如显式匹配 |

**两条最明确的负面推荐（都比正面推荐更有用）**：
- **静态、短程、可密集覆盖的室内（7-Scenes 类）不要选前馈方法** —— ACE **99.5% @10cm/10°、0.01m、5 分钟建图、4MB 权重**，前馈方法碰不到这个水平（FastForward 0.04m / 73.6%）。这类场景满足 SCR 的全部前提。
- **结构一致 + 密集覆盖的大场景（Cambridge 类）该用显式匹配** —— FastForward 在这里只是 Unseen 组第二（0.27m vs E5+1(ALKD-LG) 0.18m）。论文的解释可信：显式匹配高度依赖结构一致性与密集覆盖，而 Cambridge 恰好两者都有。

**成本模型（值得单独记）**：相对 ACE 基线，结构化建图的**盈亏平衡点约在 600 次重定位**。定位是「按需、用量不可预测的自定义地图」这类业务，所以服务商的正确做法是**只给高人气点位建重地图**，长尾走前馈。

**一个必须打的折**：「建图 3 秒」的口径**只含检索索引构建，不含获得 mapping poses 本身的代价** —— Cambridge 的位姿本来就是 SfM 产物。这条不否证成本优势，但读的时候要知道分母是什么。

**另一条分类纠正**：MARePo 不该与 Reloc3r/Reloc-VGGT 归为同一列「无场景训练」方法，它是 **map-conditioned pose regression** —— 需要每场景的 ACE-style coordinate head。**把 ACE-head 训练时间从系统成本里抹掉是常见的读法错误。**

论证：[feed-forward-visual-relocalization.md 结论先行 + §2 总表 + §4](feed-forward-visual-relocalization.md) ｜ 证据强度：分型为**定义层面**；各数字为**论文级但跨篇协议不齐**（详见 §5）

## 2. 中位误差与阈值精度度量的是不同的东西

FastForward 的 Wayspots 结果是最清楚的例子：**中位平移 0.17m 把所有对手（≥0.5m）甩开一个数量级，但 10cm/10° 阈值精度只有 51.4% vs GLACE 52.4% / ACE 51.9%（持平甚至略输）**。

机制解释：**两类方法的误差分布形状根本不同** —— FastForward 的分布**窄单峰**（少出大错，也少达厘米级），SCR 的分布**双峰**（覆盖到的极准，覆盖不到的彻底崩）。**严格阈值只数「多准」，不数「多不崩」。**

困难场景把这个差异放到最大：Winter 场景 ACE 4.76m / GLACE 5.03m / Reloc3r 5.01m 而 FastForward **0.47m**；Statue 场景对手 5.50–6.21m 而 FastForward **0.54m**。

**两条推论**：
- **报告定位方法时应同时给中位误差与阈值精度，只给一个会系统性误导。** 这是本方向可以立刻执行的一条规范。
- **选哪个取决于应用是怕偶发大错还是要极致精度。** AR 体验、机器人安全 → 怕大错，选窄分布；离线高精度测绘 → 选 SCR。这个问法比「哪个更准」有用。

论证：[feed-forward-visual-relocalization.md §3 FastForward 局限 + §5 推断](feed-forward-visual-relocalization.md) ｜ 证据强度：**论文级**（同表两个指标直接对照），分布形状为**机制推断**

## 3. 杠杆点正从「训练配方」移向「推理时如何组织输入」

MultiLoc 的 Indoor6 消融给出了这条判断的支点：**冻结版 MultiLoc\***（直接用 VGGT 预训练权重与其 camera head，**完全不微调**）已达 **4.15cm / 0.56°**，远好于 Reloc3r 的 10.67cm / 0.80°；微调后只再进到 3.5cm / 0.42°。

**含义：大部分增益来自「VGGT 主干 + 多视图输入 + 位姿注入」这个推理范式，1M 迭代 × 4×H200 的训练只贡献了剩下一小部分。** 这既是范式优雅的证据，也是自己训练价值有限的证据（自训 ROI 低）。

**同向的第二条证据（工程侧）**：MultiLoc 参数量 **1.1B**（Reloc3r 约 0.43B）却在 H100 上**快约 2×**（493ms→308ms / 444ms→214ms）。原因是 Reloc3r 要**穷举逐对**处理 k 张参考图，MultiLoc 单次联合前馈 —— **瓶颈从来不是模型大小而是前向次数**。这对选型很有价值：本方向优化延迟应先看前向次数，再看模型规模。

**推论（若此模式在其他前馈定位工作上重现）**：本方向的杠杆点正从「训练配方」移向「推理时如何组织输入与条件」。这条目前只有一篇的证据，**是猜想而非结论**，但它可检验 —— 见 §6 的实验 2。

**一处未澄清**：冻结版在冻结状态下位姿 token 究竟如何注入，论文未说明。这直接影响这条判断能不能被复现。

论证：[feed-forward-visual-relocalization.md §3 MultiLoc + §5 推断](feed-forward-visual-relocalization.md) ｜ 证据强度：**论文级消融**（冻结 vs 微调是干净的单变量），**「杠杆点转移」这层推广是本仓的猜想**

## 4. 两条可零成本迁移的贡献

本方向 2026 两篇新作都未开源，但**它们各有一条核心贡献可以脱离全模型单独验证**，这是当前唯一能立刻落地的部分：

**(a) 共视性检索替代传统 VPR（MultiLoc）** —— 把 DINO-SALAD 换成 MegaLoc。这两者**架构几乎相同、只差训练范式**：MegaLoc 在含 SfM 数据的多域融合上训练，挖掘**共享几何重叠**的图像组，而非 GPS/地理邻近。同架构、不同训练目标 → 检索语义不同 → 下游位姿精度不同，是很干净的对照。论文的一般性主张是：**对前馈基础模型而言，共视性准则比传统场景识别更关键。**

这条**不需要训练任何模型**，且 Reloc3r 可跑、MegaLoc 可用 —— 是本方向成本最低、信息量最高的实验（见 §6）。

**(b) 尺度归一化（FastForward）** —— 消融证明它是防大场景崩掉的关键。可**直接加到任何 DUSt3R 系定位管线**做 A/B。

**同篇还有第三条可零成本验证的**：「随机采样 ViT 特征就够用」可以用现成 DUSt3R/MASt3R encoder 做采样实验，不需要训练。

**为什么这条值得单列成方向判断**：这两条贡献的**可迁移性远高于它们在各自论文里的篇幅**。读这类论文时该主动问「哪一部分能脱离全模型单独用」—— 在开源状态普遍不佳的方向里，这个问法直接决定能不能吃到红利。

论证：[feed-forward-visual-relocalization.md §3 两篇的复现要点 + §4 最后一行 + §5 推断](feed-forward-visual-relocalization.md) ｜ 证据强度：**论文级消融**（两条各有本篇消融支撑），可迁移性判断为**机制推断**

## 5. 基线覆盖与口径混杂是本方向读表的主要风险

已收集到的实例：

- **MultiLoc 的 WaySpots 表只有 Reloc3r 一个对手**（GeLoc3r checkpoint 当时不可用），而 Cambridge 上 GeLoc3r 比 Reloc3r 更强 → **WaySpots 的提升幅度对照基准偏弱**，那个 0.639m vs 1.947m 的差距被高估了。
- **MultiLoc 的 ScanNet-1500 表部分基线引自 Reloc3r 论文**，只有 Reloc3r 与 VGGT 是作者自己在统一框架下重测的 → 同表内混了两种来源。
- **FastForward 与 MultiLoc 不是同一梯队的竞争者** —— FastForward 优化「建图成本 + 失败模式」，MultiLoc 优化「精度上限」。两者在 Indoor6 上都远超前作，但一个的卖点是 **8 秒建图**，另一个的卖点是 **3.5cm 中位误差**。放同一榜单排序没有意义。

**推论**：本方向引用任何提升幅度前，先查该表的基线是否包含当时最强对手、以及基线数字是自测还是引用。

**venue 一并留痕**：MultiLoc 用 Springer LNCS 排版（疑投 ECCV）但 arXiv Comments 为空 → **venue 只能记 arXiv**。这是「官方源全无标注就是有力否证」这条通用规则在本方向的一次应用。

论证：[feed-forward-visual-relocalization.md §3 MultiLoc 局限 + §5](feed-forward-visual-relocalization.md) ｜ 证据强度：**论文级**（表的构成直接可查）

## 6. 开源现状：本方向可跑的只有两个

**可跑**：
- **Reloc3r** —— 唯一代码/权重/训练/eval 全公开的前馈方法（CC BY-NC-SA 4.0）。**同时是 FastForward 与 MultiLoc 共同的直接对照对象，做基线信息量最大。**
- **MARePo / ACE** —— 训练测试与模型链接公开，但均为 Niantic **非商用**许可。

**不可跑（三个都是承诺未兑现或空壳）**：
- **Reloc-VGGT** —— 仓库只有标题一行 README（12 字节），无代码/权重/license。**注意它有 20 stars，光看渲染页很容易误判为已开源。**
- **MultiLoc** —— 摘要末句「Code will be made publicly available」，abs 页无链接、未找到仓库。
- **FastForward** —— 最特殊的一例：项目页存在（HTTP 200），页面 HTML 里出现 `github.com/nianticspatial/fastforward` **但位于 HTML 注释块内**（写好了 Code 按钮却先注释掉），且该仓库 API 返回 **404**。穷举 nianticlabs（33 repo）与 nianticspatial（13 repo）全部公开仓库无此条目，GitHub search API 亦无结果。

**FastForward 补开源的可能性明显高于一般未开源论文**（仓库地址已预留 + Niantic 有 ace/acezero/marepo/mickey 先例 + ICLR 2026 已录用）—— **回访时该重核的具体项**：两个 Niantic org 的仓库列表、该仓库是否转公开、项目页注释是否解开。

**一条许可证推断**：FastForward 的 encoder/decoder 从 DUSt3R 初始化，**很可能继承 CC BY-NC-SA 4.0 非商用限制**（Reloc3r 即如此）。这是无仓库情况下能做的最有用的预判。

**一处影响复现的排版疑点**：FastForward 的 PnP 置信度阈值 $\tau$ 原文写作 "τ = 1, 5"，**推断为小数点排版丢失、实际 1.5**，但 `-raw` 与 `-layout` 两种抽取方式下形一致，**无法交叉验证**。这个超参直接影响 PnP 输入，自行实现时必须自己扫。

核实手法见 skill [`open-source-tracking`](../../.claude/skills/open-source-tracking/SKILL.md)（本方向的 Reloc-VGGT 就是「先查文件树再看 README」这条规则的来源实例）。

论证：[feed-forward-visual-relocalization.md §5 已确认事实 + 待验证](feed-forward-visual-relocalization.md)（2026-08-03 复核）｜ 证据强度：**仓库实查**

## 7. 谱系断裂：本方向已知的承重节点缺口

本方向只有 5 篇，缺口相对明确：

- **P0 —— ACE**。它是 §1 两条负面推荐的核心对照方（99.5% @10cm/10°）、§2 双峰分布的一方、§1 成本模型的基线，**在 comparison 里被引用的密度最高却无立条目**。
- **P1 —— MASt3R**（结构化建图一档的代表，且是 RIO10 上唯一反超 FastForward 的方法）、**GLACE**（25min 建图那一档，§2 阈值精度对照的另一方）、**MegaLoc**（§4(a) 的主角，是唯一能零成本落地的那条贡献的载体）。
- **P2 —— Map-Free / ExReNet**（comparison 的 methods 已列但正文未展开）。

**补齐 ACE 后的直接收益**：§1 的分型表与 §2 的误差分布对照都能从「引用二手数字」升级为有独立条目支撑。

## 8. 优先级最高的自建实验

1. **给 Reloc3r 换上 MegaLoc 共视性检索做 A/B** —— 本方向**成本最低、信息量最高**的实验：Reloc3r 可跑、MegaLoc 可用、**不需要训练任何模型**。若提升显著，说明 MultiLoc 的部分增益可以**零成本转移到已开源的基线上**，同时也检验 §3 那条「杠杆点在推理时组织输入」的猜想。
2. **FastForward 的尺度归一化 A/B** —— 直接加到 Reloc3r 管线，验证「防大场景崩掉」这条消融是否与 backbone 无关。同样零训练成本。
3. **「随机采样 ViT 特征就够用」的采样实验** —— 用现成 DUSt3R/MASt3R encoder 做，不需要训练。这条验证的是 FastForward 最核心的表示假设（地图大小与 mapping 图数量解耦：固定 N=768 时用 1 张还是 30 张 mapping 图，地图表示大小完全相同）。
4. **Reloc3r 的失败边界摸底** —— 在自有视频/行车片段上扫 top-K retrieval、source pose noise、linear motion、low-overlap 四个维度。它的 late fusion 对共线、弱 overlap、retrieval outlier、尺度退化敏感，但**具体边界在哪没有公开数据**。

## Sources

本文件不引一手论文，所有数字与论证均在以下文件内：

- [feed-forward-visual-relocalization.md](feed-forward-visual-relocalization.md) —— 全部论证处（本方向唯一的 comparison，含 §2 一页总表、§3 逐方法、§4 场景化选择、§5 证据与不确定性）
- 单篇：[FastForward](../../papers/visual-localization/2026-fastforward.md)、[MultiLoc](../../papers/visual-localization/2026-multiloc.md)、[Reloc-VGGT](../../papers/visual-localization/2026-reloc-vggt.md)
- 跨方向的工作方法在 [`KB-MEMORY.md`](../../KB-MEMORY.md)
