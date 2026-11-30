---
type: paper-analysis
title: 'OpenVision: A Fully-Open, Cost-Effective Family of Advanced Vision Encoders
  for Multimodal Learning'
short_name: OpenVision
year: 2025
venue: arXiv
arxiv: https://arxiv.org/abs/2505.04601
paper_url: https://arxiv.org/html/2505.04601
code: https://github.com/UCSC-VLAA/OpenVision
github: https://github.com/UCSC-VLAA/OpenVision
open_source: true
license: Apache-2.0 (code and checked B/16-224 checkpoint)
training_open_source: true
oss_last_checked: '2026-11-30'
direction:
- vision-foundation-models
method_family:
- contrastive-learning
- caption-generation
- vision-language-pretraining
tasks:
- image-feature-extraction
- multimodal-question-answering
datasets:
- Recap-DataComp-1B
- LCS-558K
- LLaVA-665K
- ImageNet
- MSCOCO
metrics:
- ImageNet top-1
- TextVQA
- ChartQA
- OCRBench
- MMVet
status: analyzed
reproduction: none
confidence: medium
landmark: false
org:
- University of California, Santa Cruz
key_idea: 用原始与合成描述的多正例对比学习、辅助caption解码和渐进分辨率训练，构建可复现的多模态视觉编码器。
supersedes: []
builds_on: []
prerequisites:
- basics-deep-learning#vit
- basics-deep-learning#training-paradigms
updated: '2026-11-30'
---

# OpenVision: A Fully-Open, Cost-Effective Family of Advanced Vision Encoders for Multimodal Learning

> 证据范围：arXiv 2505.04601v1、官方代码快照及一个原代次权重卡；核实于 2026-11-30，未运行训练或下游基准。

## 前置知识

- [ViT](../../learning/basics-deep-learning.md#vit)：理解图像切块、视觉 token 与分辨率带来的序列长度变化。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：区分图文对比损失、caption 自回归损失和下游视觉指令微调。

## 结论先行

- **论文证据**：面向多模态大模型的视觉编码器，ImageNet 分数不是可靠的选型替代指标。Table 1 中 DFN-2B-L/14 的分类 81.4 高于 OpenVision-L/14 的 78.4，但其 TextVQA 为 53.2，低于后者 57.7。
- **机制**：在 CLIPS 双塔框架中同时使用原始/合成 caption 多正例和辅助文本解码；部署到 LLaVA 时丢弃文本塔及解码器，只留下视觉骨干。
- **效率证据**：低分辨率长预训练再升分辨率；论文 §4.2 / Fig.3 报告 336px 路线相对所用 CLIP 参考约 3× 预训练效率，不能推广成任意硬件吞吐倍率。
- **边界**：冻结编码器的 LLaVA-1.5 与全量微调的 Open-LLaVA-Next 必须分开看；后者并非所有指标都胜。例如 L/14-336 的 TextVQA 68.3 低于 CLIP 的 69.4（Table 2）。
- **可复现性**：原代次训练主体、双塔、文本解码器、配置和权重入口存在；当前仓库同时维护 OpenVision 2/3，不能用后继版本的发布状态代替本文。

## 1. 这篇论文解决什么问题？

**问题定义**：开源视觉编码器即使分类/检索很强，接入多模态 LLM 后也可能弱于 CLIP；缺少可公开复建的高质量训练配方。

**训练输入**是图像及其原始和合成描述；**预训练输出**是跨模态嵌入和辅助 caption；**实际部署输出**是视觉 token，由 MLP 投影给 LLM 生成答案。它不直接预测深度、位姿或地图。

**目标场景**：可复现的视觉语言模型、不同算力预算下的视觉骨干选择。本文讨论 from-scratch 视觉编码器的配方与下游迁移，不是新的三维几何架构。

## 2. 方法概览

一句话 pipeline：Recap-DataComp 图文 → ViT 图像塔 / 文本塔 → 多正例对比 + 条件文本解码 → 低到高分辨率训练 → 丢弃文本模块 → 视觉 token + MLP projector + Llama-3-8B → VQA。

基础构件来自 CLIPS 与 CLIPA；论文贡献主要是可公开配方、规模系列和对多模态迁移有效因素的系统验证。

### 2.1 架构解析

1. 图像塔将图像编码为局部 token 及全局向量；文本塔处理最多 80 token 的描述，提供对比目标。
2. 轻量文本解码器接收图像条件，预测最多 128 token 的 caption，给予比全局相似度更细的语言监督。
3. 渐进分辨率阶段复用同一骨干，固定正弦余弦位置编码支持不同 token 长度；patch8 变体也随之改变计算量。
4. 多模态接入时，MLP 对齐视觉 token 与 LLM 维度；冻结或全量微调由下游协议决定。

![OpenVision 模型族与下游效果](../../assets/vision-foundation-models/2025-openvision/figure-1.png)

来源：arXiv 2505.04601v1，OpenVision，Fig.1。原文没有独立的模块结构图，此图是总览而非架构；上面的数据流按 §2.1–2.2 描述。

### 2.2 核心原理

全局对比把图像与语句拉到同一嵌入空间，却不必保留回答细粒度问题需要的全部信息。caption 解码要求视觉表征支持词级预测；合成描述增加细节，减少网页短文本的噪声。两者的贡献由 Fig.2 分别移除解码器、替换回原始 caption 来区分。

渐进分辨率的归纳偏置是先以较少 token 学全局表示，再通过高分辨率适配细节。它节省的是大多数训练样本上的计算，不意味着低分辨率阶段已经获得 OCR 所需的全部信息。

**与前作区别**：它沿用 CLIPS 的监督形式，强调视觉编码器在 LLM 中的实用表现；不同于 DINO 家族的无文本自蒸馏，也不同于 Meta CLIP 2 的全球多语种数据平衡主线。不能把本文称为全新对比损失。

### 2.3 关键公式解析

原文主要用文字描述配方，没有给出带编号的完整损失方程。以下是对 §2.1 与公开代码的**解释性形式化**，不是冒充原文公式。

**(A) 双塔相似度**：

$$
s_{ij}=\frac{f_\theta(x_i)^\top g_\phi(t_j)}{\tau}.
$$

$x\_i$ 为第 $i$ 张图像， $t\_j$ 为第 $j$ 条 caption， $f\_\theta$、 $g\_\phi$ 为归一化图像/文本嵌入， $\tau$ 为温度。作用是形成批内图文对比 logits；同一图像可关联多条正 caption。

**(B) 多正例目标的一种平均正例写法**：

$$
\mathcal L_{I\to T}=-\frac1B\sum_{i=1}^{B}\frac1{|P(i)|}\sum_{j\in P(i)}\log\frac{\exp(s_{ij})}{\sum_k\exp(s_{ik})}.
$$

$B$ 为图像批量， $P(i)$ 为图像 $i$ 的原始/合成正例集合， $k$ 遍历本批文本。它说明“同一图像的两个 caption 都可为正”的机制；实际实现还含反向项及分布式聚合，不能凭该解释式替代代码复现。

**(C) 辅助 caption 自回归损失**：

$$
\mathcal L_{cap}=-\sum_{r=1}^{M}\log p_\psi(w_r\mid w_{<r},f_\theta(x)).
$$

$M$ 为有效文本长度， $w\_r$ 为目标词， $\psi$ 为解码器参数， $w\_{<r}$ 是其前缀。监督从图像全局匹配扩展为条件词预测；部署纯视觉编码器时无需此解码器。

**(D) token 数量与分辨率**：

$$
N=\frac{HW}{p^2}.
$$

$H,W$ 为图像高宽， $p$ 为 patch 边长， $N$ 为 patch token 数，不含特殊 token。相同 patch 下 84→336 的二维 token 数增加 16 倍；真实端到端成本还含文本模块与分片，不能直接推为训练时间增加 256 倍。

### 2.4 训练与推理细节

**原文 §2.1**：Recap-DataComp-1B 来自 DataComp-1B 的重新描述。三个阶段分别处理 12.8B、1.024B、256M 图文对，这是**累计见样本次数，不是三个独立新数据集大小**。

| 阶段 | 大模型分辨率 | 全局 batch | 基础学习率 |
|---|---|---:|---:|
| 主预训练 | 84×84 | 32K | 8e-6 |
| 中分辨率适配 | 224×224 | 16K | 4e-7 |
| 高分辨率适配 | 336×336 或 384×384 | 8K | 1e-7 |

Tiny/Small/Base 从 160×160 开始。采用 cosine 衰减。训练代码为 JAX/TPU 路线，脚本中的并行拓扑和数据路径需按环境配置，不是可原样在普通 GPU 工作站执行的命令。

**下游 §2.2**：LLaVA-1.5 使用 LCS-558K / LLaVA-665K，冻结视觉塔，仅训 projector 与 LLM；Open-LLaVA-Next 约 1M 指令数据，视觉塔、projector、LLM 全部微调，采用 any-resolution。主比较语言骨干为 Llama-3-8B，评测用 lmms-eval、greedy decoding。

**推理**：按对应 checkpoint 的分辨率/归一化提取视觉 token，经 projector 进入已配套训练的 LLM。替换视觉编码器时不能跳过 projector 的重新对齐。

## 3. 关键贡献

1. 发布从 5.9M 到 632.1M 参数、多分辨率/patch 大小的视觉编码器系列。
2. 在受控 LLaVA 接入中验证辅助生成目标和合成 caption 对迁移的价值。
3. 给出公开的渐进分辨率配方，以及 CLIP 分类/检索与多模态效果可能脱节的证据。

## 4. 实验与证据

| 维度 | 证据 |
|---|---|
| 预训练数据 | Recap-DataComp-1B |
| 下游任务 | TextVQA、ChartQA、OCRBench、MME、SEED、MMVet、SQA、GQA、POPE |
| 基线 | OpenAI CLIP、SigLIP、LAION/DataComp/DFN/MetaCLIP 编码器 |
| 协议 | Table 1 冻结视觉塔；Table 2 全量微调，不能混合排名 |
| 消融 | Fig.2 解码器与caption；Table 7 分辨率；Table 8 高分辨率训练预算 |
| 失败/弱项 | 部分全量微调指标仍落后；不是逐项支配 CLIP/SigLIP |

![解码器与合成 caption 消融](../../assets/vision-foundation-models/2025-openvision/figure-2.svg)

来源：arXiv 2505.04601v1，OpenVision，Fig.2；图中是相对完整设置的差值，不能当作绝对分数。

### 4.1 效果与性能解析

**同表、同尺度证据（Table 1，L/14-336，LLaVA-1.5）**：OpenVision 对 CLIP 的 TextVQA 为 61.2 vs 59.1，ChartQA 15.7 vs 13.8，OCR 339 vs 201，MMVet 36.2 vs 35.2。OCR 差为 138 个原指标点，不能误写为 138% 或把它与准确率直接平均。

**反证（Table 2，同 L/14-336，Open-LLaVA-Next）**：OpenVision 的 TextVQA 68.3 / ChartQA 68.0 均低于 CLIP 69.4 / 70.0，而 MMVet 45.3 高于 40.8。这说明“冻结迁移更好”不保证“联合微调每项更好”。

**训练预算消融（Table 8）**：224px/336px 从 512M/128M 增至 1024M/256M，OCR 513→547、ChartQA 66.1→68.0，但 TextVQA 68.6→68.3、MME 部分项下降。多训并非一致提升；最终选择需按任务加权。

**分辨率（Table 7）**：84→336 时 MMVet 38.6→45.3，OCR 508→547，支持高分辨率细节价值；该实验的下游输入也随之变化，不能把增益全归给预训练阶段。

![训练时间与下游平均表现](../../assets/vision-foundation-models/2025-openvision/figure-3.svg)

来源：arXiv 2505.04601v1，OpenVision，Fig.3。作者比较的是估计训练时间与归一化平均指标；硬件、重复运行方差和完整端到端部署显存没有在本次证据里构成统一基准。

**参数与效率**：5.9M–632.1M 是视觉塔参数，不能当作含 Llama-3-8B 的整个系统参数。本文没有给出可直接用于本地 GPU 采购的统一 FPS / 峰值显存测量。

## 5. 局限与风险

- **原文讨论**：CLIP 基准对 MLLM 能力预测有限；高分辨率与caption质量重要。
- **推断**：合成 caption 可能继承生成模型偏差；开放下载入口不保证源图像持续可获取。
- **工程**：训练是 JAX/TPU，权重另有 PyTorch 转换；当前 README 混合多个代次，需固定原代次配置与权重。
- **许可**：代码及抽查原代次 B/16-224 卡为 Apache-2.0；DataComp 源图像、Llama、下游指令数据分别适用各自条款，不能据此宣布整条数据链同许可。

## 方法谱系

本文方法依赖 CLIPS、CLIPA、Recap-DataComp 的训练思想与数据，但本库没有它们的独立论文文件；不填虚构的 `builds_on` slug。与 DINO/Meta CLIP 的横向关系不等于方法继承。

## 6. 与相似方法对比

| 方法 | 相同点 | 关键区别 | 适用选择 |
|---|---|---|---|
| Meta CLIP 2 | 图文对比视觉编码器 | 侧重多语种全球数据配方；本文重点是caption辅助训练和MLLM迁移 | 全球语言覆盖对照 vs 多模态骨干配方 |
| [DINOv3](2025-dinov3.md) | 可复用 ViT 视觉表示 | 无文本自蒸馏与稠密特征主线；本文依赖图文描述 | 稠密感知基线 vs LLM视觉输入 |
| [C-RADIOv4](2026-c-radiov4.md) | 多模态/多任务视觉骨干 | 多教师蒸馏压缩；本文主要从头训练 | 现成部署骨干 vs 可复建预训练 |

纳入 [视觉预训练范式对比](../../comparisons/vision-foundation-models/visual-pretraining-paradigms.md)。此处比较监督与用途，不把不同论文的 OCR、mIoU 或 ImageNet 数字排为同一榜。

## 7. 复现判断

**核验日期**：2026-11-30。官方 [UCSC-VLAA/OpenVision](https://github.com/UCSC-VLAA/OpenVision) HEAD `c3f7d96d89c0bde6cb9ae9dc707e68a753cb7d89`。

| 项目 | 实际检查 |
|---|---|
| 图像/文本双塔 | `src/models/two_towers.py` |
| 辅助解码器 | `src/models/text_decoder.py`，区别于后继的 `text_decoder_v2.py` |
| 本方法训练主体 | `src/main_clip.py`、`src/configs/openvision.py` |
| 损失 | `src/losses/common.py` 的双向对比与文本交叉熵实现 |
| 三阶段 recipe | `scripts/project/openvision/train.sh`，含分辨率、模型、数据和并行配置 |
| 权重 | 官方 HF collection；抽查 `UCSC-VLAA/openvision-vit-base-patch16-224` 卡明确原论文与 Apache-2.0 |
| 数据 | Recap-DataComp-1B 公开入口；本次未下载十亿级图像或检验每个URL |

**最小路径**：固定上述 commit → 选择原代次 B/16-224 权重与转换实现 → 单图视觉 token 提取 → 使用配套 projector/LLM 做少量 VQA → 用论文相同 lmms-eval 配置评测。训练另需配置 JAX/TPU、DataComp shards、ImageNet/COCO/Flickr 路径，再运行原代次 recipe；先做少步小数据 smoke，勿把脚本占位参数当已配环境。

**判断**：值得作为开放 MLLM 视觉塔基线；优先推理迁移验证，再考虑完整预训练。`reproduction: none` 表示本库没有实际运行，训练开源不等于已经复现论文数字。脚本注释与可执行参数应逐一核对，不能只读注释算 batch/样本数。

## 8. 后续动作

- 按相同 LLM、projector、指令数据与图像分辨率比较 OpenVision / CLIP / DINO 视觉塔；先区分冻结与联合微调。
- 若计划训练，核对当前脚本的 batch、模型、阶段预算是否与 §2.1 一致；不把 OpenVision 2/3 recipe 套入原论文。

## 来源与核验记录

1. [原文 v1](https://arxiv.org/html/2505.04601v1)：§2.1–2.2 架构和协议；Tables 1/2/7/8 与 Figs.1–3。
2. [摘要与作者信息](https://arxiv.org/abs/2505.04601)：标题、日期、UCSC作者。
3. [官方代码快照](https://github.com/UCSC-VLAA/OpenVision/tree/c3f7d96d89c0bde6cb9ae9dc707e68a753cb7d89)：本方法命名组件与训练入口。
4. [原代次权重卡](https://huggingface.co/UCSC-VLAA/openvision-vit-base-patch16-224)：模型身份与权重许可。

原图来源URL保存在同目录对应的 `assets/.../sources.json`，不是本库重绘或生成图。
