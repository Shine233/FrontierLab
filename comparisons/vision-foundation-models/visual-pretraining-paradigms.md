---
type: method-comparison
title: "视觉预训练范式对比：自蒸馏 / 联合嵌入预测 / 掩码重建 / 生成式 / 多教师聚合"
direction: [vision-foundation-models, self-supervised-learning, dense-vision]
methods: [DINOv3, Franca, V-JEPA 2, GenCeption, C-RADIOv4, VideoMAE V2, SigLIP 2, OpenVision, Meta-CLIP-2, LazyStrike, LingBot-Vision]
status: initial-completed
confidence: medium
updated: '2026-11-30'
---

# 视觉预训练范式对比：预训练信号该选什么

> **本文比的不是模型，是预训练目标**。同一个 ViT 骨干，喂不同的自监督信号，学出来的表示在稠密任务、几何任务、全局语义任务上的强弱分布完全不同。这个方向 2025-2026 年出现了一次真正的分歧：[GenCeption](../../papers/vision-foundation-models/2026-genception.md)（Google DeepMind, ECCV 2026）直接主张**生成式预训练优于掩码式与联合嵌入式**，并给出了同源微调数据下的受控对照。这个主张值不值得信、信到什么程度，是本文的核心问题。
>
> 相邻对比：[dino-family.md](./dino-family.md) 是**同一条路线内**（DINO v1→v2→v3）的代际演进。本文是**跨路线**的范式对比，两者互补。

## 结论先行

| 范式 | 代表 | 学习信号 | 强在哪 | 弱在哪 | 开源 |
|---|---|---|---|---|---|
| **特征自蒸馏** | [DINOv3](../../papers/vision-foundation-models/2025-dinov3.md) / [Franca](../../papers/vision-foundation-models/2025-franca.md) | student 匹配 EMA teacher 的簇分配 | 稠密语义、无监督发现，是当前**稠密任务事实基线** | 需要蒸馏链条（DINOv2 的强度很大程度来自蒸馏）；有位置偏置 | DINOv3 自有许可 / Franca **权重禁商用** |
| **联合嵌入预测** | [V-JEPA 2](../../papers/vision-foundation-models/2025-vjepa2.md) | 在**表示空间**预测被遮挡区域 | 理解+预测+规划三合一；62h 机器人视频即可后训练成世界模型 | GenCeption 对照里**几何最差**（AbsRel 0.281） | **MIT，训练全开，本仓最好一档** |
| **掩码重建** | VideoMAE V2 | 重建被遮挡的时空块（像素） | 居中 | 重建局部块不要求全局物理一致 | 本仓无独立条目 |
| **生成式** | GenCeption（WAN 2.1 基座） | 文生视频扩散预训练 | 同源数据下几何**最好**（AbsRel 0.122）；一套权重七类输出 | **代码不存在**；强版本论断证据不足 | **否**（Code TBA 占位） |
| **多教师聚合蒸馏** | [C-RADIOv4](../../papers/vision-foundation-models/2026-c-radiov4.md) | 同时蒸 SigLIP2 + DINOv3 + SAM3 | **部署经济性**：1/10.6 参数打到教师 98.7% 分割精度 | 每项单独能力不必然超对应教师；**零消融、训练不可复现** | 权重商用可 / **训练 Coming Soon** |

**任务入口**：稠密语义基线可考察 DINOv3；教师能力聚合可考察 C-RADIOv4；机器人视频预测可考察 V-JEPA 2。新增的 MLLM 接入、多语策展、全局聚合与边界预训练见 §9，分别回答不同问题；这里的旧模型发布状态保留 2026-08-03 检查时点。

**证据边界**：GenCeption Table 2 给出同源微调数据的跨骨干对照，在报告的几何任务上 WAN 2.1-S 优于 VideoMAE V2-G 和 V-JEPA-H；架构、容量、预训练数据仍不同，不能据此证明范式本身的普遍排序。其「不需要几何专用预训练」强论断也需限定——见 §3。

## 1. 一页总表

| 维度 | DINOv3 | Franca | V-JEPA 2 | GenCeption | C-RADIOv4 |
|---|---|---|---|---|---|
| 年份 / venue | 2025 / arXiv tech report | 2025 / arXiv | 2025 / arXiv | 2026 / **ECCV 2026** | 2026 / arXiv tech report |
| org | Meta | Valeo + 阿姆斯特丹大学 | Meta | **Google DeepMind** | NVIDIA |
| 预训练范式 | 特征自蒸馏 | 特征自蒸馏（改聚类头 + 去位置偏置） | 联合嵌入预测（表示空间掩码去噪） | **生成式**（文生视频扩散） | **多教师聚合蒸馏** |
| 是否需要 teacher | 是（自蒸馏 + 大模型蒸小模型） | **否**（ViT-B/L/G 全从头训） | 是（EMA teacher） | 否（复用现成扩散骨干） | 是（三个外部教师） |
| 模态 | 图像 | 图像 | **视频**（1M 小时） | **视频** | 图像 |
| 规模 | 至 7B | 至 ViT-G | 至 ViT-g **1B** | WAN 2.1-S 1.3B / L | SO400M **412M** / H **631M** |
| 训练算力 | 未在本文对照 | **~20K H100-hours**（G） | 60 GPU-年压到约 1/8.4（progressive resolution） | **256 块 v6e TPU** | 与前代**同等算力**（H 均为 631M） |
| 关键数字 | ADE20k 55.9（7B） | ADE20K 46.2 vs † 基线 41.3 | Figure 3 累计 +4.0（模型规模贡献最大 +1.5） | 平均 AbsRel **0.071**（L，1.23M 帧） | ADE20k **55.20**（631M） |
| Git | — | [valeoai/Franca](https://github.com/valeoai/Franca) | [facebookresearch/vjepa2](https://github.com/facebookresearch/vjepa2) | **不存在** | [NVlabs/RADIO](https://github.com/NVlabs/RADIO) |
| 开源推理 | 是 | 是 | 是 | **否** | 是 |
| 开源训练 | 是 | **是**（含 RASA 训练码） | **是**（三套入口 + 全套 yaml） | 否 | **否**（README `## Training` = `_Coming Soon_`） |
| 许可证 | DINOv3 License | 代码 Apache-2.0 / **权重 Research-Only RAIL-AMS 禁商用** | **MIT** | — | 权重 NVIDIA Open Model（**商用可**）/ 代码 NC |
| 2026-08-03 复核 | — | 279 stars，7.4MB，push 2026-07-31 | 4424 stars，7.9MB，push 2026-03-23 | GitHub 搜索 2 结果**均非本文** | 1909 stars，96 blobs，唯一 train 脚本是 `mmseg/train.py` |

## 2. 跨骨干对照：GenCeption Table 2

这是本文存在的理由。**在完全同源的微调数据（7.5K 视频 / 0.9M 帧）下**，只换预训练骨干：

| 骨干 | 预训练范式 | 参数量 | 平均 AbsRel（越低越好） |
|---|---|---|---|
| V-JEPA-H | 联合嵌入预测 | 0.6B | 0.281 |
| VideoMAE V2-G | 掩码重建（像素） | 1B | 0.154 |
| **WAN 2.1-S** | **生成式（文生视频扩散）** | 1.3B | **0.122** |

**可以支持什么**：同源微调数据、下游头与任务减少了下游协议混杂；报告的两个 AbsRel 比值约 2.3。这里替换的是整个预训练骨干系统，不能排除容量、架构和预训练数据造成的差异，亦未报告足以判断实现噪声的重复实验。

**必须打的折**：模型规模未对齐（0.6B / 1B / 1.3B），规模贡献未被隔离；参数量之比不能与误差之比相减或据此排除规模解释。方向性结果只适用于表中具体系统，不能推广为目标函数的单独因果效应。

**一个必须指出的口径问题**：这里用的是 **V-JEPA-H 0.6B**，而 V-JEPA 2 的旗舰是 **ViT-g 1B**，且 V-JEPA 2 自己的 Figure 3 显示 **ViT-L→ViT-g 单项贡献 +1.5 点，是四条 scaling 轴里最大的一条**。所以拿 0.6B 的 V-JEPA 代表整个 JEPA 路线，对该路线是不利的口径。**这条 unknown 值得记住：JEPA 在 1B 规模下的几何表现，从现有材料无法判断。**

**范式差异的机制解释**（各篇自己的说法，可交叉验证）：
- V-JEPA 2 明确说在表示空间预测让「容量不必浪费在草叶、纹理这类不可预测细节上」，这被它当作优于生成式的**理由**。
- GenCeption 反过来指出联合嵌入式「**刻意丢弃像素级细节**」，而几何任务（深度、法向）恰恰需要这些细节。
- **两篇说的是同一件事，只是评价相反**——JEPA 的设计优点在几何任务上变成了缺点。这个张力是本方向最值得琢磨的一处，而且它有 Table 2 的数字支撑，不是纯思辨。

## 3. GenCeption 的强版本论断：证据不足

论文想证伪的不只是「掩码式是主路」，还有更窄的「几何能力需要几何专用预训练」（VGGT → VGGT-Ω → D4RT 这条线）。这一步没走通：

| 方法 | 预训练帧数 | 平均 AbsRel |
|---|---|---|
| GenCeption-L | **1.23M** | 0.071 |
| VGGT-Ω | ~600M | **0.067** |

**仍然是 VGGT-Ω 更好。** 「7×–500× 少数据」买到的是 "comparable" 而非超越。

更关键的是**归因问题**：这个 0.071 是在**大量几何 GT 监督下后训练出来的**（Blender 渲染的深度/法向 + TartanAir/VKITTI/MVS-Synth）。而论文用来支撑「几何先验来自生成预训练」的 Figure 9 **只是训练损失曲线，不是下游指标**——它只能证明「预训练层越多收敛越快越低」，**不能拆分「几何先验来自生成预训练」与「几何监督来自后训练标签」各占多少**。

**正确的表述**：几何先验的**获取成本**可以被生成式预训练大幅摊薄，但几何**监督**这一步本文一步没省。

## 4. 三条各自的真正贡献（受控证据）

| 论文 | 最强受控证据 | 结果 | 为什么强 |
|---|---|---|---|
| Franca | 自己用同一套超参在 IN-21K 重训**不加蒸馏**的 DINOv2-B/L 当 † 基线 | VOC 线性分割 **89.4 vs 86.9**、ADE20K **46.2 vs 41.3**、k-NN 79.5 vs 77.0 | 同数据同超参同「不蒸馏」条件，这是唯一干净的对照。**增益可归因于方法** |
| Franca | Figure 6：把 COCO patch k-means 到 65k 簇，测每簇内 patch 二维坐标的**熵** | DINOv2 有大量**低熵簇**（簇内 patch 来自固定位置）；RASA 后熵被抬上去 | 这是「位置偏置真实存在」的**直接测量**，不是猜测。诊断先于方法 |
| C-RADIOv4 | **H 变体参数量与 RADIOv2.5-H / C-RADIOv3-H 完全相同（631M）**，报告反复强调「同等计算复杂度」 | ADE20k +2.45 | 提升可干净归因于教师质量 + 蒸馏算法，**不掺规模因素** |
| V-JEPA 2 | Figure 3 四条 scaling 轴逐项拆解 | 模型规模 +1.5 > 数据 2M→22M 的 +1.0 > 迭代 +0.8 > 分辨率/时长 +0.7，累计 +4.0 | 四轴分别隔离，能看出哪条轴值得投 |
| GenCeption | Table 2（见 §2） | 0.281 / 0.154 / 0.122 | 同源微调数据，只换骨干 |

## 5. 各自的代价与必须打的折

### Franca：「全开源」名实不符，且许可证有陷阱

- **数据侧只成立到「配方可复现」**：仓库确实给了完整训练代码、configs、RASA 训练码与 `dataset_prep.md` 里的 LAION-600M 下载命令；但那 128 个 parquet shard 指向的 `laion/laion-coco` **已重定向到 `laion/relaion-coco`（HF 上 gated: auto）**，且 LAION 类数据集是 **URL 列表**——图片要自己从原始 URL 重爬，**链接腐烂后拿不到同一份 599,187,600 张图**。
- **许可证陷阱**：仓库 `LICENSE` 是 Apache-2.0（**代码**），但 `LICENSE_MODEL` 是 **Research-Only RAIL-AMS，明确禁止商用**，`LICENSE_DATASET` 引用 ImageNet 的非商用条款。**把 Franca 当「Apache-2.0 可商用 backbone」是误读**——GitHub API 的 license 字段只报 Apache-2.0，正是误读的来源。
- **「稠密赢、全局平」**：对官方 § 版 DINOv2-B（蒸馏自 ViT-G、LVD-142M 预训练），Franca-B 在分类上仍落后（k-NN 79.5 vs 82.1、IN-val 82.6 vs 84.5），稠密任务互有胜负（VOC 89.4 vs 90.2 略输，但 DAVIS VOS 70.6 vs 68.5、TokenCut VOC12 **59.1 vs 48.3** 明显赢）。**这个分布和它的两个创新（都主要作用于 patch 级）是自洽的**，是加分而非减分。

### V-JEPA 2：62 小时的边界必须说清

62 小时确实换来 grasp cup **65%** / pick-and-place cup **80%** 的零样本成功率（Octo 对照仅 15%），但代价是：
- 任务是**桌面单物体的原子技能**；
- **pick-and-place 依赖人给两张子目标图**；
- 目标**只能是图像不能是语言**；
- **相机位置需要人工试出来**（Figure 16 显示推断坐标轴的旋转误差随相机角度近似线性变化）。

**这是「可行性证明」而非「可部署系统」。** 另外 1M 小时预训练需 A100/H100 集群规模，普通团队只能走「已发布权重做下游评测」或「Droid 复现 AC 后训练」两条路——但**这两条路都真的走得通**，因为训练码与 yaml 全在。

### C-RADIOv4：零消融使方法贡献无法拆解

- **全篇零消融**。四项改动（10 档随机分辨率 / shift equivariance / DAMP / balanced summary loss）**无一被隔离评估**。后果很具体：**读者无法知道 +2.45 的 ADE20k 提升里有多少来自「DINOv3 比 DINOv2 强」这个免费午餐、有多少来自本文方法**。作者在结论里的措辞是「归功于基础模型的进步，**特别是 DINOv3**，以及蒸馏算法的改进」——这个排序本身可能就暗示了主次。
- **SAM3 教师不提升任何选定 benchmark**，纯粹为了换掉 SAM3 视觉编码器这个能力而引入——作者自己就是这么说的。
- **每项单独能力不必然超对应教师**：分割 55.20 vs DINOv3-7B 55.9；SA-Co/Gold **44.7 vs SAM3 54.1**（差距明显）。它的价值在**聚合与经济性**，不在单项峰值。
- **训练不可复现**（2026-08-03 复核：96 blobs，唯一 train 脚本是下游的 `mmseg/train.py`，README `## Training` 仍写 `_Coming Soon_`，数据组成/batch/lr/迭代数/三项损失权重全部未披露）。**当 baseline 用没问题，当研究对象要复现则不行。**
- **一个技术亮点值得单独记**：shift equivariance 的动机是以前的特征蒸馏损失让学生**连教师的固定模式噪声一起学**（SigLIP2 边界「洞」、SAM 的 ViTDet 窗口边缝、DINOv3-H+ 的高幅值噪声斑）。做法是给学生和每个教师**各自独立地按 patch 整数倍随机平移 crop**，让学生无法知道「自己的第 $u$ 个 patch 对应教师的第几个 patch」，从而只能学输入相关的语义。Figure 2 显示 DINOv3 有 out-of-place speckles 而 C-RADIOv4 没有——**这是「学生局部超过教师」的具体实例**。

### GenCeption：代码不存在，且方法创新在「表示」而不在「架构」

- **代码状态（2026-08-03 复核）**：项目页 Code 按钮是被注释掉的 "Code (TBA)" 占位符、**不含任何 URL**；GitHub 搜索 `q=GenCeption` 仅 2 个结果且**均非本论文**（`EQTPartners/GenCeption` 是 2024 年同名的无关 MLLM benchmark，`genception/genception.github.io` 就是项目页本身）。**不构造推测仓库地址。**
- 唯一现实的自建复现入口是骨干 **WAN 2.1（Apache-2.0，开源开权重）**，但 **256 块 v6e TPU** 的训练配置个人不可及。
- **方法创新的位置要说准**：论文刻意**不动骨干**（不加 task head、不改注意力、不用多损失），把任务差异全部下推到**数据格式**——稠密任务统一压进 3 通道 RGB [0,1]，6 通道 raymap 用「中心放射线原点、四周放射线方向」的空间拼贴（Figure 5 的 "Rothko"）硬塞进 3 通道，深度用中位数归一化 + $\text{clip}(\alpha\log(d+1),0,1)$ 消掉尺度歧义，于是全局只需要一个 L2 损失、任务平衡只靠数据配比。**这是把 LLM 的「万物皆 token 串」搬到视觉的「万物皆 RGB 视频」。**
- 另一个值得注意的实现选择：把多步扩散采样**退化成前馈特征提取器**（固定时间步 $t=0$ 、喂干净 latent、单次前向）。所以它用的不是扩散的**生成能力**，而是扩散预训练**留下的表示**。

## 6. 场景化选择

| 场景 | 推荐 | 理由 |
|---|---|---|
| 稠密语义分割 / 无监督发现的默认基线 | **DINOv3** | ADE20k 55.9（7B）是本表峰值；生态成熟 |
| 同等精度但要**部署经济性** | **C-RADIOv4-H** | 631M 打 DINOv3-7B 的 98.7%（55.20 vs 55.9）；1536px 下差距收窄到 0.08 |
| 稠密任务上想省参数到极限 | **C-RADIOv4-SO400M** | ADE20k 55.14 vs H 的 55.20（**差 0.06 几乎白拿**）；但 zero-shot 差 1.08（82.01 vs 83.09）——**稠密白拿、全局语义 H 仍有优势** |
| 需要文本 zero-shot / 开放词表 / 抗风格偏移 | **SigLIP 2 系，不要选 Franca** | Franca IN-R 64.3 vs SigLIP 2 的 95.7 |
| 需要稠密语义 + 几何感知，且**必须完全公开可复现配方** | **Franca** | 唯一给出完整训练码 + RASA 码 + 不需要 teacher 的；**但权重禁商用、数据拿不到同一份** |
| 商用产品的 backbone | **C-RADIOv4**（权重 NVIDIA Open Model License 商用可）；**绝不用 Franca 权重** | Franca 权重是 Research-Only RAIL-AMS |
| 机器人 / 世界模型 / 需要视频时序表示 | **V-JEPA 2** | MIT + 三套训练入口 + 全套 yaml，本仓最好一档；62h 后训练路径真的可走 |
| 几何任务（深度 / 法向）的预训练骨干 | **VGGT-Ω 仍更好**（0.067 vs 0.071） | GenCeption 的优势在数据效率不在峰值；且代码不存在 |
| 想验证「生成式预训练更适合几何」这个主张 | **自己拿 WAN 2.1（Apache-2.0）复现** | GenCeption 无代码；WAN 2.1 开源开权重，是唯一入口 |
| 想拆解 C-RADIOv4 四项改动各值多少 | **做不到** | 全篇零消融，且训练码 Coming Soon |

## 7. 证据与不确定性

**证据强度分层**：
- **受控方法证据**：Franca 的 † 基线对照（同数据同超参都不蒸馏）；新增 LingBot-Vision Table 1 的同配置消融（§9）。
- **诊断或系统证据**：Franca Figure 6 的位置熵测量；C-RADIOv4 固定参数量对比仍同时改变教师与算法，不能拆解每项贡献。
- **跨骨干系统证据**：GenCeption Table 2 同源下游数据，但 0.6B / 1B / 1.3B 及预训练条件不同，只支持具体系统的报告结果。
- **弱（不能支撑所声称的结论）**：GenCeption Figure 9 是**训练损失曲线而非下游指标**，不能支撑「几何先验来自生成预训练」的归因。

**已知缺口与 unknown**：
- **JEPA 在 1B 规模下的几何表现未知**。GenCeption 用的是 V-JEPA-H 0.6B，而 V-JEPA 2 的旗舰是 ViT-g 1B，且其 Figure 3 显示模型规模是贡献最大的一条轴。这是本文最重要的一条 unknown。
- **C-RADIOv4 四项改动的各自贡献不可拆解**（零消融）；训练数据组成、batch size、学习率、迭代数、三项损失权重全部未披露。
- **GenCeption 的几何先验归因未拆分**：生成式预训练 vs 后训练几何 GT 各占多少，现有材料无法判断。
- **Franca 的训练数据无法拿到同一份**（LAION URL 列表 + 链接腐烂 + HF gated），所以「完全公开可复现」只成立到配方层。
- **本仓缺 VideoMAE V2 / SigLIP 2 / WAN 2.1 / VGGT-Ω 的独立条目**，本文多处只能引用二手数字。**VideoMAE V2 尤其关键**——它是 §2 那张表的中间档，补齐后能把「生成式 > 掩码式」这一步的可信度提高。
- 各篇的评测任务集互不相同（ADE20k linear probe / VOC 线性分割 / 深度 AbsRel / 机器人成功率），**本文所有跨篇数字都已标注来源表**，未做任何跨表合并。

## 8. 后续动作

- [ ] **优先实验（唯一能独立验证核心主张的一条）**：拿 WAN 2.1（Apache-2.0 开源开权重）在小规模上复现 GenCeption 的固定 $t=0$ 前馈特征提取，与 V-JEPA 2（MIT、权重已发布）在同一份深度数据上做 AbsRel 对照。两个骨干都真实可得，**这是绕过 GenCeption 无代码的唯一路径**。
- [ ] **补 V-JEPA 2 ViT-g 1B 的几何对照**，填掉 §7 那条最重要的 unknown。V-JEPA 2 权重已发布，这个实验只需下游微调不需预训练。
- [ ] **优先建档 VideoMAE V2**。它是 §2 跨范式对照的中间档，本仓无条目导致那张表有一档只能引二手数字。
- [ ] 追踪 C-RADIOv4 的 `## Training` 是否从 `_Coming Soon_` 变为实际内容。当前状态下它只能当 baseline 不能当研究对象。
- [ ] 追踪 GenCeption 是否发布代码（当前项目页 Code 是注释掉的 TBA 占位）。ECCV 2026 已接收，发布概率中等。
- [ ] **在 [dino-family.md](./dino-family.md) 里补 Franca**：它是 DINOv2 配方的公开数据重跑 + 两处实质改动（Matryoshka 聚类头 + RASA 去位置偏置），且给出了「DINOv2 的强度很大程度来自蒸馏」这个诊断结论——这条对理解 DINO 家族的代际归因很关键。
- [ ] **在 [robot-world-action-models.md](../world-models/robot-world-action-models.md) 里补 V-JEPA 2 的世界模型侧**（该文件 methods 已列 V-JEPA 2，需核对内容是否已展开）。本文只从预训练范式角度覆盖它，不重复机器人侧细节。

## 9. 2026-11-30 补充：目标、数据、聚合与几何监督是不同轴

新增四篇的作用层级不同，不能用一个分类榜单判断优劣。以下数字均回到各自原文同表，发布状态按 2026-11-30 实际代码树检查；详证及版本见各单篇 §7。

| 工作 | 改变的轴与输出 | 原文可核对的证据 | 复现边界 |
|---|---|---|---|
| [OpenVision](../../papers/vision-foundation-models/2025-openvision.md) | 图文多正例对比 + caption 解码 + 渐进分辨率；部署保留视觉 token 给 MLLM | Table 2，L/14-336 同 LLaVA-1.5 配置 TextVQA 61.2，CLIP 59.1；换全量微调的 Open-LLaVA-Next 后为 68.3 对 69.4 | 原代次训练主体、配置及权重入口可得；当前仓库含 2/3 代，须固定论文代次；只检查了原代 B/16-224 权重 Apache-2.0 卡 |
| [Meta CLIP 2](../../papers/vision-foundation-models/2025-metaclip2.md) | 按语言的元数据/长尾阈值与容量、曝光联合扩展；输出图文共享嵌入 | Table 1，H/14 全球 29B seen pairs 的 ImageNet/Babel-IN 为 81.3/50.2；L/14 英文到全球却由 79.5 降至 78.8 | 训练主体与权重公开，但策展脚本变量/字段不一致、完整数据快照缺失；代码及已查权重 CC-BY-NC-4.0 |
| [LazyStrike](../../papers/vision-foundation-models/2026-vit-more-than-registers.md) | 在预训练中以通道 FFT 稳定性选 Top-K patch 聚合；不是无训练替换器 | Table 2，窗口注意力对照 PiB 50.1→59.8，同时 top-1 72.3→63.9；Table 1 中加 Register 的 ViT PiB 42.7→41.5 | 标签监督训练部分可得，DINO/图文完整训练缺口；论文稳定性公式与公开实现差异需核实；MIT 代码不代表权重许可已确认 |
| [LingBot-Vision](../../papers/vision-foundation-models/2026-dense-spatial-pretraining.md) | DINO/iBOT 语义自蒸馏加在线验证的边界场和强制掩码；输出稠密特征而非度量 3D | Table 1，同配置 NYUv2 RMSE 0.474→几何目标 0.446→完整含 RoPE 0.440；仅强制掩码为 0.481 | Apache-2.0 骨干及四种权重可得；边界 head、角点/统计验证、融合目标生成和 EMA 训练链未公开 |

**机制联系**：OpenVision 和 Meta CLIP 2 都借助语言监督，但前者研究视觉 token 对 MLLM 的迁移，后者研究全球图文覆盖。LazyStrike 与 LingBot-Vision 都关注局部信息，却分别修改全局训练聚合和逐位置几何目标；PiB 的框内最高分 patch 命中率与深度 RMSE 不是同一评价。Register 的高范数问题与高 CLS 相似度背景问题也不等价。

**对原有结论的修正**：分类或多语检索强不能替代 MLLM、稠密边界或深度验证；同分辨率、同骨干亦不足以隔离预训练数据和算力。LingBot-Vision 的小模型消融比其跨数据大模型榜单更适合解释目标函数；OpenVision 则显示冻结与全量微调会改变相对结果。代码可见、训练链完整、数据可得和权重许可应分别记录，不能由一个 LICENSE 或 `train.py` 概括。
