---
type: paper-analysis
title: 'Meta CLIP 2: A Worldwide Scaling Recipe'
short_name: Meta CLIP 2
year: 2025
venue: NeurIPS 2025
arxiv: https://arxiv.org/abs/2507.22062
paper_url: https://arxiv.org/html/2507.22062
code: https://github.com/facebookresearch/MetaCLIP
github: https://github.com/facebookresearch/MetaCLIP
open_source: true
license: CC-BY-NC-4.0
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- vision-foundation-models
method_family: [contrastive-language-image-pretraining, multilingual-data-curation]
tasks: [zero-shot-classification, multilingual-image-text-retrieval, visual-question-answering]
datasets: [ImageNet, Babel-ImageNet, XM3600, CVQA, Dollar-Street, GeoDE, GLDv2]
metrics: [accuracy, recall-at-1]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Meta, MIT, Princeton University, New York University]
key_idea: '按语言构造元数据和长尾采样阈值，联合扩大训练样本与模型容量，实现全球多语种图文对比预训练。'
supersedes: []
builds_on: []
prerequisites: [basics-deep-learning#training-paradigms, basics-deep-learning#vit, basics-llm#zero-few-shot]
updated: '2026-11-30'
---

# Meta CLIP 2: A Worldwide Scaling Recipe

> 基于 arXiv v3 和官方仓库指定版本的文献分析；未执行模型训练或评测。

## 前置知识

- [对比学习](../../learning/basics-deep-learning.md#training-paradigms)：图文正负样本构成双向对比目标。
- [Vision Transformer](../../learning/basics-deep-learning.md#vit)：ViT-L/H 图像编码器容量影响多语种结果。
- [Zero-shot](../../learning/basics-llm.md#zero-few-shot)：通过图文相似度直接分类及检索。

## 结论先行

- 核心是**按语言策展和控制概念长尾**，不是新的视觉骨干或自蒸馏方法。原文 §3。
- 在论文设置下，H/14 的全球数据加 29B 次训练样本使 ImageNet 达 81.3%，高于同架构英文 80.4%；L/14 却从 79.5% 降至 78.8%。表 1。
- H/14 全球模型在 Babel-ImageNet 为 50.2%，XM3600 图检文 Recall@1 为 64.3%；跨方法需注意骨干、分辨率和数据不同。表 1。
- 官方公开元数据构造、策展、训练和模型权重，但原始训练数据未随仓库发布，且策展脚本存在待修问题，故完整数值复现不可直接保证。

## 1. 这篇论文解决什么问题？

- **问题**：英文网络数据的 CLIP 配方不能直接扩展到语言分布差异很大的全球数据；有限容量与训练预算也会使英文效果下降。
- **输入与输出**：训练输入为网络图像及其原始替代文本；输出为共享嵌入空间的图像和文本编码器。
- **场景**：跨语言图文检索、文本提示零样本分类及选择题式视觉问答；不输出稠密几何或分割结果。
- **前作差异**：Meta CLIP 1 使用英文词表和全局阈值；本工作按语言组织概念、匹配与阈值，并配合多语 tokenizer、更多 seen pairs 和更大模型。

## 2. 方法概览

按语言建立视觉概念词表 → 识别 alt-text 语言并匹配 → 各语言按概念频率采样 → 图像/多语文本双塔对比训练 → 用相似度完成零样本任务。原文 §3、算法 1。

### 2.1 架构解析

![全球数据策展与训练流程](../../assets/vision-foundation-models/2025-metaclip2/figure-2.png)

图 2：全球元数据、策展与训练总体流程。来源：arXiv 2507.22062v3，*Meta CLIP 2: A Worldwide Scaling Recipe*。

1. 元数据：31 种语言 WordNet synset；2024 年 5 月 Wikipedia 329 种语言文本的 unigram、bigram 与页面标题。标题按 40 个随机日期的页面浏览量排序。
2. 数据策展：语言识别（LID）将文本路由到对应词表；同一 LID 语言可合并多个维基语言，无法对应的归入 other。匹配得到词条计数，再按语言求平衡阈值。
3. 训练：原始 alt-text 和图像进入文本、ViT 图像编码器，图文嵌入以 CLIP 对比损失对齐；推理只需编码、归一化并计算相似度。
4. 词表构造中的中文、日文、泰文等无空格语言使用专门分词；这一步与训练文本的 XLM-V tokenizer 不同，且不是 alt-text 匹配时的分词器。附录 A 表 5。

### 2.2 核心原理

Meta CLIP 1 将人工知识词表作为筛选锚点，而非使用预训练 CLIP 分数筛选，长尾条目保留概率更高。它使用约 50 万英文词条、英文阈值 170k；早期 OpenAI CLIP 的阈值为 20k。原文 §3.1。

Meta CLIP 2 继承此逻辑：不同语言的同形词不必共享意义，且语料规模差异使统一计数阈值失效。它从英文阈值对应的**尾部匹配次数占比**计算参考比例，再按语言反求阈值；这里均衡的是概念匹配统计，不是强制每种语言样本数相同。原文 §3.2–3.3。

规模同样重要：英文占全球数据约 44%，因而将 batch 和 seen pairs 扩为约 2.3 倍，意在保持英文训练曝光量；H/14 在该实验中跨过容量拐点，L/14 未跨过。这是针对论文实验范围的结论，而非所有模型和语言均成立。图 1、表 1。

![英文和非英文训练的互益](../../assets/vision-foundation-models/2025-metaclip2/figure-1.png)

图 1：不同训练数据及 ViT 容量下的互益结果，并非架构图。来源：arXiv 2507.22062v3，*Meta CLIP 2: A Worldwide Scaling Recipe*。

### 2.3 关键公式解析

**尾部参考比例**（原文算法 1 的形式化）：

$$p=\frac{\sum_{j:c_{\mathrm{en},j}<t_{\mathrm{en}}}c_{\mathrm{en},j}}{\sum_j c_{\mathrm{en},j}}.$$

其中 $c\_{\mathrm{en},j}$ 是英文条目 $j$ 的匹配次数， $t\_{\mathrm{en}}$ 是英文阈值， $p$ 是尾部匹配次数占全部匹配次数的比例；不是尾部词条数量比例。

**各语言阈值和条目采样率**（对应算法 1，排序累积后取最近值）：

$$t_\ell=\operatorname{NearestThreshold}(p,\{c_{\ell,j}\}_j),\quad q_{\ell,j}=\min\!\left(1,\frac{t_\ell}{c_{\ell,j}}\right).$$

其中 $\ell$ 是语言， $c\_{\ell,j}$ 是该语言条目计数， $t\_\ell$ 的选择使排序后的累计匹配占比接近 $p$； $q\_{\ell,j}$ 是有匹配的词条采样概率。零计数条目不参与样本采样。

**多条目命中保留率**（由算法 1 中独立采样形式化，官方数据加载器亦直接实现）：

$$P(\mathrm{keep}\mid x)=1-\prod_{j\in M(x)}(1-q_{\ell,j}).$$

其中 $x$ 是文本， $M(x)$ 是匹配条目集合；至少一次采样成功便保留，空集合则不保留。多个命中并不等于只用最大概率。

**双向 CLIP 损失**（为说明既有训练目标而自行形式化，不宣称原文给出该式）：

$$L=\frac{1}{2B}\sum_{i=1}^B\left[-\log\frac{e^{s_{ii}/\tau}}{\sum_j e^{s_{ij}/\tau}}-\log\frac{e^{s_{ii}/\tau}}{\sum_j e^{s_{ji}/\tau}}\right].$$

其中 $B$ 为 batch 大小， $s_{ij}$ 为归一化图像 $i$ 与文本 $j$ 的点积， $\tau$ 为温度；两项分别以图找文、以文找图，其他 batch 项为负例。

### 2.4 训练与推理细节

- **数据规模**：训练数据来自公开网络图文，英文约 44%；29B 是训练中累计见过的图文对次数，不能当作 29B 个独立数据。原文未给出全球去重后精确总对数。
- **超参**：H/14、224 px、QuickGELU、batch 75,366、29B seen pairs、学习率 4e-4、warmup 2,000 步；英文基线 batch 32,768、12.8B seen pairs。表 6。
- **tokenizer**：比较 mT5、Gemma、XLM-R、XLM-V；论文主配方使用 900k 词表的 XLM-V。不是把所有文本翻译成英文。
- **成本**：附录 B 报告 800 个每个 40 GB CPU 内存的作业，约 1 小时完成所有 alt-text 的子串匹配和计数；这不是完整策展或模型训练成本。GPU 型号、总 GPU 小时、峰值训练显存与推理吞吐：原文未披露。
- **数据治理**：论文称使用 NSFW 分类器、面部检测移除生物信息与个人信息，并以特征投影生成的 64 位哈希排除 ImageNet 评测重叠；不能推断已覆盖所有测试集或所有风险。附录 A.2。
- **推理**：图像及候选文本分别编码、归一化后计算相似度，按任务取最大类别或排列检索结果；本分析未实际运行。

## 3. 关键贡献

1. 将英文元数据策展扩展到语言识别路由、跨来源语言对齐与语言专属长尾阈值。
2. 联合验证英文曝光和模型容量对多语性能的作用，给出可复用训练配方。
3. 在全球文化和多语言任务上测试图文嵌入，并发布代码及模型。

## 4. 实验与证据

| 维度 | 原文设置 |
|---|---|
| 英文 | ImageNet val、SLIP 26、DataComp 37；zero-shot accuracy |
| 多语 | Babel-ImageNet 280 语言分类；XM3600 36 语言双向检索 Recall@1；CVQA 英文/本地语言准确率 |
| 对照 | 英文/非英文/全球数据，L/14 与 H/14，13B 与 29B seen pairs；另列 mSigLIP、SigLIP 2 |
| 文化 | Dollar Street、GLDv2、GeoDE 零样本分类及少样本地理定位 |
| 失败边界 | L/14 或 H/14 未扩训练时英文下降；原文未列逐样本失败案例 |

### 4.1 效果与性能解析

| 表 1 模型与数据 | ImageNet | Babel-IN | XM3600 文检图 / 图检文 | CVQA 英文 / 本地 |
|---|---:|---:|---:|---:|
| L/14 英文 13B | 79.5 | — | — | — |
| L/14 全球 29B | 78.8 | 44.2 | 45.3 / 58.2 | 59.2 / 55.1 |
| H/14 英文 13B | 80.4 | — | — | — |
| H/14 非英文 17B | 71.4 | 49.9 | 46.9 / 59.9 | 59.8 / 56.8 |
| H/14 全球 13B | 79.5 | 47.1 | 49.6 / 62.6 | 59.9 / 56.0 |
| H/14 全球 29B | 81.3 | 50.2 | 51.5 / 64.3 | 61.5 / 57.4 |

数值均为百分数；表中 13B 为 12.8B 四舍五入。H/14 全球 29B 比同系列英文高 0.9 个百分点；若比较 Meta CLIP 1 H/14 的 80.5 则高 0.8。固定全球数据提高 seen pairs 时英文和多语均改善，但 batch 也同步变化，不能将收益仅归因于样本曝光。

**策展消融，表 2**：B/32、mT5、全球 1× 下，共用英文阈值的分语言方案 ImageNet 61.1、Babel 31.5；换成语言专属阈值分别为 64.7、31.5。英文 1× 基线为 67.5，说明策展改善不意味着小模型已解除英文损失。

**tokenizer 消融，表 3**：同为 B/32 全球 1×，mT5 的 Babel-IN 31.5、XM3600 图检文 50.0；XLM-V 分别 32.7、51.4，ImageNet 均 64.7。两者词表大小分别 250k 和 900k，不是单独控制词表大小的实验。

**文化评测，表 4**：H/14 英文 13B 与全球 13B 的 GLDv2 分别 52.8、65.8；全球 29B 为 69.0。GeoDE 对应 93.4、94.3、93.4，更多训练并非各项单调提升。

![文化多样性地理定位](../../assets/vision-foundation-models/2025-metaclip2/figure-3.svg)

图 3：文化多样性基准上的少样本地理定位。来源：arXiv 2507.22062v3，*Meta CLIP 2: A Worldwide Scaling Recipe*。

**跨方法可比性**：表 1 的 mSigLIP SO400M 为 256 px、40B seen pairs，ImageNet 80.6；本方法 H/14 是 224 px、29B，81.3。数据来源、架构和目标不同，不能作为单变量因果对照。速度与显存未知。

## 5. 局限与风险

- **作者指出**：全球评测仍受地区、图像来源及标注质量偏置影响，例如 XM3600 来源图像可能偏西方或旅游内容（附录 C）。
- **证据限制**：容量拐点仅在报告的 L/H 模型、数据及预算内成立；原文未报告每种语言和人群均有提升。
- **推断**：LID 错误、Wikipedia 覆盖不足及词条匹配偏差可能排除低资源语言或错误匹配；语种平衡不等于人群公平。
- **工程与许可**：网络数据版权、可访问性和隐私仍需独立审查；代码和 H/14 权重均为非商业许可，部分依赖另有许可。

## 方法谱系

Meta CLIP 1 是明确前作，但本仓无其独立论文条目，因此 frontmatter 不填不存在的 slug。它继承 CLIP 双塔及原版元数据平衡机制，扩展全球语言、tokenizer 和训练规模。

## 6. 与相似方法对比

| 方法 | 输入输出与监督 | 任务及区别 | 限制 |
|---|---|---|---|
| Meta CLIP 1 | 英文网络图文 → 图文共享嵌入；对比监督 | 英文零样本分类/检索；英文词表与统一阈值 | 非全球多语配方；论文表 1 |
| mSigLIP | 多语图文 → 图文嵌入；sigmoid 图文训练 | 多语分类/检索；论文表 1 用 WebLI、SO400M、256 px、40B | 数据及预算不同，不是严格单变量对照 |
| SigLIP 2 | 多语图文 → 图文嵌入；SigLIP 系训练 | 同类跨模态任务；论文称其训练数据约 90% 英文 | 训练配方和任务能力不同；不与几何或纯视觉任务分数混排 |

相关路线和训练信号见 [visual-pretraining-paradigms](../../comparisons/vision-foundation-models/visual-pretraining-paradigms.md)；该对比覆盖不同目标，不能将其不同任务指标强行排名。

## 7. 复现判断

- **代码**：官方仓库 commit `f47f7841f6a91cc5676729a3d125519393d87d1e`；`metaclip/metadata/` 构造 WordNet、ngram、标题及语言映射，`metaclip/curation/` 做匹配、计数和平衡。
- **训练链**：`configs/metaclip_v2.py`、`src/training/main.py`、`src/training/train.py`、`src/training/data_metaclip_v2.py` 和 `src/mini_clip/model_worldwide.py` 均存在；`clipeval/` 提供 CVQA 与 XM3600 等评测代码。不是仅有旧版训练入口。
- **部分开源的原因**：策展脚本 `metaclip/curation/curate.py` 的 `curate()` 引用了函数内未定义的 `self.args.t`，且读取 `per_lang_t` 与上游写入的 `per_lang_prob` 不一致；文档中命令也需结合真实 CLI 检查。未运行训练，不宣称修复后即可复现。
- **权重**：官方 README 给出 H/14 224px 下载地址及 XLM-V tokenizer；Hugging Face 官方模型卡标注 CC-BY-NC-4.0。仓库主 LICENSE 为 CC-BY-NC-4.0，OpenCLIP 部分另有 `openclip_LICENSE`；论文文本标 CC-BY-NC-SA 4.0，不应混同。
- **数据**：公开的是构建脚本与配方，未找到论文所用完整网络图文快照、有效 UUID 清单及全部过滤产物；上游数据变动妨碍精确复现。
- **最小路径**：先取得许可允许的网络图文及评测数据，按官方文档构建语言元数据、修正并验证策展链，再用训练配置启动；或直接使用官方 checkpoint 做下游评测。完整预训练成本未知。

## 8. 后续动作

- [ ] 判断是否用官方 H/14 权重，在目标语种和自有授权数据上评测图文检索及英文回归。

## 来源与核验记录

- 论文原文、算法 1、图 1–3、表 1–6 与附录 A–C：https://arxiv.org/html/2507.22062v3
- 官方仓库及完整文件树（检查 2026-11-30）：https://github.com/facebookresearch/MetaCLIP/tree/f47f7841f6a91cc5676729a3d125519393d87d1e
- 官方策展说明：https://github.com/facebookresearch/MetaCLIP/blob/f47f7841f6a91cc5676729a3d125519393d87d1e/docs/metaclip2.md
- 官方 H/14 模型卡及权重许可：https://huggingface.co/facebook/metaclip-2-worldwide-huge-quickgelu
- 官方 README 同时列出 2025-11-21 训练代码更新和后续 TODO；上述判断基于实际文件而非仅据 TODO。未下载权重，未核对文件哈希、真实训练数据或跑通全流程。
