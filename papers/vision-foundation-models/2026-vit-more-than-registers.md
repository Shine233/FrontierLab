---
type: paper-analysis
title: Vision Transformers Need More Than Registers
short_name: ViT Need More Than Registers
year: 2026
venue: CVPR 2026
arxiv: https://arxiv.org/abs/2602.22394
paper_url: https://arxiv.org/html/2602.22394
code: https://github.com/ChengShiest/LAST-ViT
github: https://github.com/ChengShiest/LAST-ViT
open_source: true
license: MIT
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- vision-foundation-models
method_family: [vision-transformer, selective-aggregation]
tasks: [classification, object-discovery, semantic-segmentation, open-vocabulary-detection]
datasets: [ImageNet-1K, Pascal-VOC, COCO, LVIS, Cityscapes]
metrics: [PiB, top-1, mIoU, CorLoc, AP]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [University of Hong Kong, Sun Yat-sen University]
key_idea: '预训练时以通道频率稳定性选择 patch 聚合全局表示，缓解背景伪影。'
supersedes: []
builds_on: [2021-dino]
prerequisites: [basics-deep-learning#attention, basics-deep-learning#training-paradigms]
updated: '2026-11-30'
---

# Vision Transformers Need More Than Registers

## 前置知识

- [Transformer 与自注意力](../../learning/basics-deep-learning.md#attention)：理解 patch 间全局信息传播。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：区分标签、图文和自监督信号。

## 结论先行

- 论文将背景 patch 的高 CLS 相似度定义为一种伪影；作者提出粗粒度监督与全局依赖共同促成「惰性聚合」假说，消融支持该解释，但不是普遍因果证明。
- Register 减少高范数 token，在文中两个 PiB 对照却未提升前景定位：ViT 42.7→41.5，OpenCLIP-ViT 39.8→37.6（表 1）。这不否定 Register 对其他任务的作用。
- LazyStrike 在**预训练期间**改变全局聚合，依赖重新训练或发布的已训练权重；不是对任意现成模型直接免训练修复。
- 表 2 的窗口注意力对照中 PiB 50.1→59.8，但 ImageNet top-1 72.3→63.9；定位和分类之间有明确权衡。
- 代码含标签监督训练和可视化，但图文及 DINO 的完整方法训练代码、权重许可和端到端复现仍不明。

## 1. 这篇论文解决什么问题？

- **问题**：图像级监督的 ViT，其 patch 与全局语义相似度最高的位置可能落在背景，损害稠密预测及目标发现。
- **输入与输出**：输入图像，编码后输出 patch 表示及选择性聚合的全局表示；下游可得到类别、目标位置或分割。
- **评估对象**：论文把高分背景 token 称为 artifact；它与高范数异常有关但并不等价。PiB 仅衡量最高分 patch 是否落在单对象框内，不是像素级分割准确率。

## 2. 方法概览

LazyStrike 在 ViT 编码器输出后对 patch 的通道维做低通滤波，根据稳定性逐通道选择 token，再用聚合结果承担原全局表示的训练职责。训练监督仍采用各自模型的原有目标（§5）。

### 2.1 架构解析

1. 图像切块、嵌入并与 CLS 一起经过标准 Transformer；保留输出 patch，丢弃编码后的 CLS 作为最终聚合输入。
2. 对每个 patch 的特征**通道维**做一维 FFT、Gaussian 频域加权和逆变换，得到低通版本；并非对图像空间做 FFT。
3. 每个通道独立计算稳定性，在 patch 维选择 Top-K；不同通道可选不同位置，对原始特征的对应值求均值，拼成全局向量。
4. 全局向量进入分类头、图文对比或自蒸馏训练目标；下游用 patch 及全局向量构造 patch score，或将 patch 特征用于稠密任务。

论文没有单独标为架构的图；以上是 §5 数据流的文字复述，未将结果图冒充架构图。原始 PDF： https://arxiv.org/pdf/2602.22394v2 。

![高投票 patch 可视化](../../assets/vision-foundation-models/2026-vit-more-than-registers/figure-2.png)

图：arXiv 2602.22394v2，*Vision Transformers Need More Than Registers*，Figure 5；红色为不同相对投票阈值的 patch，不是架构图。

### 2.2 核心原理

- **作者假说**：图像级标签无法指定前景位置；全局注意力允许前景信息扩散到数量较多的背景 patch，分类目标仍可满足。作者据训练轨迹、遮挡及局部注意力消融提出这一解释（§4），并非对全部模型和数据的定理。
- Figure 2 中按高分优先遮挡大量 patch 后分类仍维持，表明高分并不等同于对分类不可替代；遮挡是干预，但不能单独证明所有背景信息的来源。
- 作者假设前景特征沿通道维较平滑，低通后稳定。稳定性是启发式排序，并非前景标签或前景概率；逐通道选择也不保证整个 patch 被完整选中。
- Register 引入专门 token 承接异常特征，本文在预训练时约束聚合路径；表 1 说明其 PiB 衡量的背景偏差仍存在，不能扩大为「Register 所有作用无效」。

![patch 分数与遮挡实验](../../assets/vision-foundation-models/2026-vit-more-than-registers/figure-1.svg)

图：arXiv 2602.22394v2，*Vision Transformers Need More Than Registers*，Figure 2；ImageNet-1K 上的分布与遮挡探针。

### 2.3 关键公式解析

**诊断：patch score（论文式 3）。**

$$s_i=\frac{x_i^\top q}{\lVert x_i\rVert_2\lVert q\rVert_2}.$$

其中 $x\_i$ 是第 $i$ 个 patch 向量， $q$ 是全局表示； $s\_i$ 是余弦相似度。PiB 是单对象验证图中最高分 patch 落在标注框内的比例，框内不一定全是前景。

**频域稳定性（论文式 4–5）。**

$$\hat X=\operatorname{Re}\!\left[\operatorname{IFFT}(\operatorname{FFT}(X)\odot g)\right],\qquad S_{ij}=\frac{\hat X_{ij}}{|\hat X_{ij}-X_{ij}|+\varepsilon}.$$

 $X\in\mathbb R^{N\times D}$ 为编码后的 patch 特征， $N$ 为 patch 数、 $D$ 为通道数； $g$ 为归一化高斯权重， $\odot$ 为逐元素乘， $\varepsilon$ 防止分母为零；FFT 沿通道维。公式保留带符号分子，不能简化成绝对差最小排序。

**逐通道选择（论文式 6–7）。**

$$I_K(j)=\operatorname{TopK}_{i=1,\ldots,N} S_{ij},\qquad q_j=\frac1K\sum_{i\in I_K(j)}X_{ij}.$$

 $I\_K(j)$ 是通道 $j$ 中分数最大的 $K$ 个 patch 索引； $q\_j$ 是该通道原始特征的均值，组成新的全局向量。训练时梯度经选中值回传；离散 Top-K 的索引选择本身不可微。

**投票（论文式 8）。** $v_i=\sum_{j=1}^{D}\mathbf1\{i\in I_K(j)\}$，统计 patch $i$ 被多少通道选中，用于 Figure 5 可视化，不是额外监督。

### 2.4 训练与推理细节

- 方法是在预训练阶段替换全局聚合，不引入前景标注或单独的前景损失；标签监督用分类交叉熵，图文和 DINO 分别沿用各自训练目标。不是说整个方法无需训练。
- 原文涉及 ImageNet-1K、OpenCLIP、DINO 等，模型及训练数据、时长随实验变化；v2 主文未完整给出所有训练 recipe 与成本，不能补猜。
- 标签监督代码 `cls_pretrain/conf.py` 配 ViT-B/16、224 输入、12 层、768 通道、AdamW（lr 0.001、weight decay 0.3）、每进程 batch 512 和 8 GPU 启动示例；这些是仓库配置，不自动等于论文每张表的统一协议。
- 代码设高斯长度 768、sigma 为 $\sqrt{768}$、 $K=1$；表 8、9 分别消融其他 $K$。仓库分数采用原始 $X$ 作分子且没有论文式的 $\varepsilon$，与式 5 不同，需向作者确认及检验数值稳定性。
- 推理时使用训练后的骨干和选择性聚合；无监督目标发现以 patch score 的均值加一个标准差作为阈值（§5.2）。不要求目标框作为该下游算法输入；PiB 评测则需要标注框。

## 3. 关键贡献

1. 以跨监督范式的 patch score 和 PiB 对背景伪影建立统一诊断。
2. 通过遮挡、patch 大小和窗口注意力实验支持惰性聚合假说，并展示定位与分类的权衡。
3. 提出训练期频率引导的通道级聚合，并在分类、目标发现与稠密任务上评估。

## 4. 实验与证据

| 维度 | 原文证据 |
|---|---|
| 诊断 | ImageNet-1K 单对象标注验证集；PiB、patch score（§4.1） |
| 干预 | 图像遮挡、patch 尺度和 ViT-S 窗口注意力（Figure 2、4；表 2） |
| 下游 | VOC、COCO、LVIS、Cityscapes 等；CorLoc、mIoU、AP（表 4–7） |
| 消融 | 不同聚合方法、Top-K 和监督方式（表 8–9） |
| 缺失 | 未给出覆盖所有实验的完整算力、显存、训练时间和多随机种子不确定度 |

### 4.1 效果与性能解析

- **Register 对照，表 1**：监督 ViT 的 PiB 从 42.7 到 41.5，OpenCLIP-ViT 从 39.8 到 37.6；两者高范数标记均从有变无。表中 DINO-ViT 为 45.3，而表 3 DINO-v1 为 44.5，不能把这两行当同一个精确基线。
- **训练干预，表 3**：ViT 的 PiB 42.7→55.1；DINO-v1 44.5→69.7；CLIP 39.8→50.1，分别增加 12.4、25.2、10.3 个百分点。它们是各自组内对照，不说明三个监督范式完全同配方。
- **注意力受控消融，表 2**：ViT-S 无替换时 top-1/PiB 为 72.3/50.1；所有层改窗口后为 63.9/59.8。中间方案为 71.7/52.1，支持限制全局依赖会影响偏差，但也改变架构与分类能力。
- **Top-K，表 8**：文本监督 ViT-B/16，attention pooling 的 ImageNet/VOC/COCO 为 55.8/10.7/3.3； $K=49$ 为 55.8/75.8/18.5， $K=98$ 为 56.2/75.9/18.0。分类和分割指标不同，不应合并排名；最大池化为 53.1/71.9/12.2。
- **下游，表 5**：F-ViT ViT-B/16 的 COCO 新类检测 AP50 从 17.5 到 33.3，LVIS 新类 mask AP 从 11.5 到 22.8。表 7 的 DINO+LazyStrike 在 VOC07 的 CorLoc 为 64.4，LOST 为 61.9；作者报告 55.9 vs 29.4 images/s，未在主文充分说明硬件和统一计时协议，不能视为部署速度保证。
- 论文声称覆盖 12 个 benchmark；这些任务、标注与骨干不同，不宜将跨表数字作为统一排行榜。参数增量、显存和训练额外成本：unknown。

## 5. 局限与风险

- **原文范围**：论文以图像级监督与所测模型/数据解释机制，并报告局部注意力与粗 patch 损害分类；不证明所有 ViT 或所有背景都是无用信息。
- **分析推断**：背景本身能提供真实上下文，强制偏向前景在场景识别、小目标或分布偏移时可能产生取舍；需单独实验。
- PiB 使用框而非分割真值，仅看最高分，难以反映完整轮廓与多目标；通道序列的频率及正负值依赖表示坐标，稳定性与前景的普适关系未被证明。
- 代码与论文稳定性公式不一致，且配置中 `ImageNetValFolder` 未定义 `split` 参数但训练配置传入 `split="train"`，原样训练可能报错；未实际运行。
- 仓库代码 MIT；权重单独许可未找到，第三方基座和数据集各有条款，不能从 MIT 推断全部可商用。

## 方法谱系

- 基于 [DINO](2021-dino.md) 的自监督设置进行对照与改造；本文并非 DINO 的替代版本。
- Register 为论文直接比较的前作，但本仓没有对应独立论文条目，故不虚构谱系 slug。

## 6. 与相似方法对比

| 方法 | 输入 / 输出 | 监督、任务与限制 |
|---|---|---|
| Register | 图像 patch 与额外 token → patch / 全局特征 | 在预训练中添加寄存器，降低高范数异常；本文表 1 的 PiB 仍低，不代表其他任务无效 |
| [DINO](2021-dino.md) | 图像增强视图 → 自蒸馏表征 | 图像自监督，适合对象发现；本文在其训练聚合上加 LazyStrike，非同一目标的新训练范式 |
| [DINOv2](2023-dinov2.md) | 图像 → 通用全局与稠密特征 | 自蒸馏及规模化预训练；Register 可改善异常，但本文未给出与其同数据同算力的全面对照 |
| LazyStrike | 图像 → 选择性聚合全局向量与 patch | 可配标签、图文、自监督；需训练或对应权重，是否适用于现成权重需额外验证 |

跨训练目标的背景见 [visual-pretraining-paradigms](../../comparisons/vision-foundation-models/visual-pretraining-paradigms.md) §9；LazyStrike 是聚合机制，须与数据策展、几何目标和既有监督目标分别讨论。

## 7. 复现判断

- 官方仓库 https://github.com/ChengShiest/LAST-ViT ，检查 HEAD `cdeb884af65e7774f2da80f666d95cf09a76b717`，完整 git 文件树共 12 项（2026-11-30）。
- `cls_pretrain/conf.py` 有 FFT、Gaussian、逐通道 top-k、聚合、分类损失和优化器；`lazy_train.py` 是训练入口。`visualization/visualize_token_selection.py` 有选择和投票，`patch_score.py` / `evaluate_patch_hit.py` 有评估。未找到官方 CLIP/DINO 的 LazyStrike 训练实现或所有下游 benchmark 脚本，故训练开放为 partial。
- README 链接 DINO、CLIP、ViT 三份 release 权重，但前两者的 LazyStrike 训练过程与权重来源对应关系未在仓库充分说明；文件可下载性和具体权重许可未实测。原始数据不随仓库分发。
- 根目录 `LICENSE` 为 MIT，未发现额外权重许可文件；论文自身 CC BY 4.0 不等于权重授权。完整训练需要 ImageNet 等数据、Detectron2/PyTorch 和 GPU；具体成本 unknown。
- 未运行训练或下载权重；由于公式/实现差异和数据加载参数问题，不能声称可直接复现论文数字。

## 8. 后续动作

- [ ] 是否值得在目标数据上比较 Register、原骨干和重新训练的 LazyStrike，并同时报告 PiB、下游精度与算力？

## 来源与核验记录

- 论文 v2 原文： https://arxiv.org/html/2602.22394v2 ，PDF： https://arxiv.org/pdf/2602.22394v2 ，重点 §4–6、Figure 2/5、Table 1–9。
- CVPR 官方论文目录： https://openaccess.thecvf.com/CVPR2026?day=all ；arXiv 摘要页亦标注 accepted CVPR 2026。
- 官方仓库与权重清单： https://github.com/ChengShiest/LAST-ViT ；代码许可证： https://github.com/ChengShiest/LAST-ViT/blob/cdeb884af65e7774f2da80f666d95cf09a76b717/LICENSE 。
