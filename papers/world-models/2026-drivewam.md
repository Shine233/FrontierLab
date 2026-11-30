---
type: paper-analysis
title: 'DriveWAM: Video Generative Priors Enable Scalable World-Action Modeling for
  Autonomous Driving'
short_name: DriveWAM
year: 2026
venue: NeurIPS 2026
arxiv: https://arxiv.org/abs/2605.28544
paper_url: https://arxiv.org/html/2605.28544
code: https://github.com/chenshi3/DriveWAM
github: https://github.com/chenshi3/DriveWAM
open_source: true
license: Apache-2.0
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- world-models
method_family: [world-action model, video diffusion, flow matching]
tasks: [autonomous driving, trajectory prediction, video generation]
datasets: [NAVSIM v1, PhysicalAI-Autonomous-Vehicles]
metrics: [PDMS, ADE, FDE]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [The Chinese University of Hong Kong Shenzhen, Voyager Research Didi Chuxing]
key_idea: '用视频生成先验联合生成未来场景和驾驶动作，并以分块语义引导及选择性缓存支持滚动预测。'
supersedes: []
builds_on: []
prerequisites: [basics-deep-learning#attention, basics-llm#scaling-law]
updated: '2026-11-30'
---

# DriveWAM: Video Generative Priors Enable Scalable World-Action Modeling for Autonomous Driving

> 本文依据 arXiv v1 与官方代码静态核验，未实际训练或评测。

## 前置知识

- [自注意力](../../learning/basics-deep-learning.md#attention)：理解视频、动作和文本条件的掩码及 KV 缓存。
- [Scaling Law](../../learning/basics-llm.md#scaling-law)：理解固定训练步数下的数据规模实验及其外推限制。

## 结论先行

- DriveWAM 将视频扩散 Transformer 改为先预测未来视频、再以其为条件生成自车动作的共享世界-动作模型；视频不是独立的可视化附属分支（§3.1）。
- 冻结的 Qwen3-VL-8B 根据当前观测、近期轨迹和路线指令生成逐块文本，掩码避免不同时间块的引导串用（§3.2）。
- 推理时视频和动作分别维护有限 KV 池，以相关性与冗余评分淘汰历史；论文在长序列剖析中显著降低缓存量，但 NAVSIM 主实验本身仅预测一个块（§3.3、表 5）。
- NAVSIM v1 单前视 PDMS 为 90.1；PhysicalAI 作者筛选的 1000 段测试集上 4 秒 ADE/FDE 为 0.83/2.47，不能直接外推到完整测试集（表 1、2）。
- 官方公开训练、模型和权重，但权重许可证未明确；评估使用预生成引导及未来真实位姿派生路线，在线部署的因果性与复现条件需单独审视。

## 1. 这篇论文解决什么问题？

自动驾驶要求同时理解道路语义、连续运动和路线意图。以静态图文预训练为核心的策略未必具备足够的运动先验；仅做视频预测又不能直接产生驾驶动作。论文探索能否让预训练视频生成模型承担策略主干，同时引入高层语义与可控历史长度（§1、§2）。

## 2. 方法概览

输入是前视视频、自车历史和路线语义；输出是未来视频及自车坐标系中的平移与航向增量。每块时长 4 秒，闭环滚动时再写入真实观测。训练和评估细节依数据集不同而不同（§3–4）。

### 2.1 架构解析

![DriveWAM 总体架构](../../assets/world-models/2026-drivewam/figure-1.png)

图：arXiv 2605.28544，*DriveWAM: Video Generative Priors Enable Scalable World-Action Modeling for Autonomous Driving*，Figure 1，统一视频动作策略及两项扩展。

1. 视频通过预训练 VAE 编码并投影到 Transformer 隐空间；归一化自车平移和 yaw 增量通过动作 MLP 编码；速度、加速度、曲率等状态由独立 MLP 和交叉注意力注入。
2. 基于 Wan2.2-TI2V-5B、LingBot-VA base 初始化的共享 DiT 对交错的视频和动作 token 建模。先以历史、状态和文本生成未来视频 latent，再以该 latent 为条件生成动作。
3. 冻结 VLM 从最新帧、近期轨迹和路由生成块级文字；块内视频和动作通过局部文本交叉注意力读取对应文字。
4. 自回归预测逐块执行，真实新观测可写回；每层分别维护视频和动作 KV 池，按预算淘汰旧 token。此模块只用于推理。

![块级注意力掩码](../../assets/world-models/2026-drivewam/figure-2.svg)

图：arXiv 2605.28544，*DriveWAM: Video Generative Priors Enable Scalable World-Action Modeling for Autonomous Driving*，Figure 2，训练注意力掩码。缓存元数据中 figure-3 与此图重复，故不将其当作 Figure 3。

### 2.2 核心原理

视频先验提供动态场景表示；动作生成条件于未来视觉 latent，相当于借预测世界进行逆动力学读出，而非让轨迹头完全独立。训练时该条件为真实未来 latent，推理时来自生成，因此论文使用 noisy-history augmentation 缓解训练/推理差异。视觉未来和动作共同训练使生成先验持续受到约束（§3.1、表 4）。

因果教师强制掩码允许整段并行训练，同时约束条件依赖；逐块文本掩码避免模型利用其他时间块的文本。这里“无未来信息”仅对 VLM 的图像与历史输入成立：附录 B 明确路线命令由未来 4 秒真实 ego pose 分类得到。部署时需要独立提供不依赖未来真值的路线指令，不能将论文评测原样视为严格在线结果。

双池避免数量更多的视频 token 挤占动作历史；评分偏向当前注意力高、和其他键不重复的 token。它是启发式压缩，保留路口参与者并非安全保证（§3.3）。

### 2.3 关键公式解析

以下为原文 §3.1、§3.3 公式，符号与论文一致。

**视频和动作编码（式 1）**

$$
z_k=\mathrm{VAE}(x_k),\quad u_k=E_a(a_k),\quad H_k=\{(z_i,u_i)\}_{i\leq k}.
$$

其中 $x\_k$ 是视频块， $a\_k$ 是动作块， $z\_k$ 是 VAE latent， $E\_a$ 是动作编码 MLP， $H\_k$ 为此前视频及动作历史；视频 latent 另经输入嵌入映射到 Transformer 维度。

**动作流预测（式 3）**

$$
\hat v^a_{k+1,\tau}=D_a\!\left(T_\omega(u_{k+1,\tau};\tilde z_{k+1},H_k,e_k,g_k,\tau)\right).
$$

 $T\_\omega$ 是共享 Transformer， $D\_a$ 是动作解码 MLP， $u\_{k+1,\tau}$ 是加噪动作的嵌入， $e\_k$ 是状态， $g\_k$ 是文本， $\tau$ 是流时间。 $\tilde z\_{k+1}$ 训练时取真实未来 latent、推理时取生成 latent；噪声端为 1，干净端为 0。

**联合流匹配损失（式 4）**

$$
\mathcal L=\mathbb E_{k,\tau}\!\left[\|\hat v^z_{k+1,\tau}-v^z_{k+1,\tau}\|_2^2+\beta_a\|\hat v^a_{k+1,\tau}-v^a_{k+1,\tau}\|_2^2\right].
$$

 $v^z$、 $v^a$ 分别为视频和动作目标速度，帽号表示预测， $\beta_a=1$ 控制动作损失权重。两项联合约束共享骨干。

**缓存评分（式 6–7）**

$$
\rho_j^m=\frac{1}{|Q_k^m|}\sum_{q\in Q_k^m}\left[\operatorname{softmax}_{\ell\in H_k^m}\!\left(\frac{q^\top k^m_\ell}{\sqrt d}\right)\right]_j,\quad
\eta_j^m=\operatorname{mean}_{\ell\ne j}\cos(k_j^m,k_\ell^m),\quad
s_j^m=\lambda\rho_j^m-(1-\lambda)\eta_j^m.
$$

 $m$ 表示视频或动作池， $Q$ 为当前查询集合， $k_j$ 是历史键， $d$ 是维度； $\rho$ 是平均注意力相关性， $\eta$ 是余弦冗余，低分被淘汰。论文取 $\lambda=0.07$ 。代码 `compress_kv.py` 还对相关性做局部最大池化、对冗余做 softmax，故不能把公式当作逐行实现。

### 2.4 训练与推理细节

- **训练数据**：NAVSIM 103k trainval、12k test 样本；PhysicalAI 全集约 1700 小时、306152 段 20 秒片段，官方 train/val/test 分别 153625/90928/61599。作者以 VLM 过滤筛出 100k 训练片段和均衡的 1000 测试片段，另从训练集采 4k、20k 子集（§4.1、附录 A）。
- **训练配置**：论文 §4.2 使用 48 张 H20、256×448、AdamW，学习率 1e-5，β=(0.9,0.95)，weight decay 0.1，单卡 batch 1；动作 MLP 隐层 3072。完整微调视频 DiT 与新动作、状态模块，VLM 冻结。
- **数据时间尺度**：PhysicalAI 从 20 秒片段随机截取 12 秒，视频 1 Hz、动作 10 Hz，每块 4 秒；NAVSIM 使用当前帧预测未来 4 秒，只有一个预测块。
- **训练步数**：原文 NAVSIM 为 100k，50k/70k/90k 时学习率各乘 0.5；PhysicalAI 为 50k。官方 README 的统一表格写两者均 50k，与论文冲突；README 更新记录另称 8 H20、batch 6、100k 步达到 89.9 PDMS，不能视作原论文相同配置。
- **推理**：Euler ODE 视频 3 步、动作 10 步；视频积分时间从 1 至 0.6，动作从 1 至 0。视频/动作缓存预算分别 448/160 token。训练文本预计算；论文描述推理每块查询一次 VLM，公开 PhysicalAI 评估脚本则读预生成 prompt。

## 3. 关键贡献

1. 将预训练视频生成模型用于共享视频-动作流，并通过未来视觉条件产生动作。
2. 提出时序局部的场景演化语义引导及相应训练掩码。
3. 针对模态密度差异设计有界选择性 KV 记忆，并分析数据规模、组件和计算开销。

## 4. 实验与证据

主要证据来自论文 §4 的两套基准及 PhysicalAI 上的消融；评测均为作者报告，本笔记未复现。

### 4.1 效果与性能解析

| 设定 | 结果 | 可比性 |
|---|---|---|
| NAVSIM v1，表 1 | DriveWAM PDMS 90.1，Epona 86.2，WorldDrive 89.0 | 均为单前视；DriveVLA-W0 多轨迹锚点版本 90.2，不能笼统称所有方法最高 |
| PhysicalAI 筛选 1000 段，表 2 | DriveWAM ADE/FDE@3s 0.47/1.35，@4s 0.83/2.47；Alpamayo-1.5 分别 0.80/2.31、1.44/4.18 | 同一作者筛选集、单前视、单轨迹；训练数据、模型规模不一致，VaVAM checkpoint 仅支持 3 秒 |
| 100k，50k 步，表 3–4 | 块级引导使 ADE@4s 0.92→0.83；无预训练为 1.10，无视频监督为 1.23，完整模型 0.83 | 都是作者的 PhysicalAI 消融，不能单独断言因果机制完全成立 |
| 4k→20k→100k，表 3 | 使用引导的 ADE@4s 1.01→0.94→0.83 | 固定 50k 更新，样本重复次数随数据规模变化，不能直接外推更大规模 |
| KV，表 5 | Full / FIFO / selective 的 ADE@4s 为 0.83 / 1.40 / 0.89；缓存 3.07 / 0.25 / 0.25 GB | 精度测 20 秒序列；内存和单层注意力 GFLOPs 测 300 秒，非整模型总算力 |

论文表 5 的 GFLOPs 为 full 17.37、selective 1.44，selective 比 FIFO 的 1.05 更高；其优势是同预算下精度而非最低算力。附录 C 单 H20 下默认 125+372+765=1262 ms/4 秒块；动作 5 步为约 871 ms，ADE@4s 从 0.83 变 0.84。该时延为作者报告的分阶段测量，不等同车端闭环系统端到端时延。

## 5. 局限与风险

- 作者筛选测试集不代表 PhysicalAI 全部 61599 个测试片段；路线指令来自未来真实轨迹，带有规划侧信息，必须核对部署可获得性。
- NAVSIM 单块实验不能验证长程缓存；300 秒是资源剖析，精度只报告 20 秒。没有真实车辆闭环安全验证。
- 论文以生成未来作为动作条件，生成错误可能传递给策略；视觉质量并不等价于可执行性或安全性，此为推断。
- 代码和论文实验配置存在差异，训练数据原始许可、前置权重许可、资源及环境要求可能限制复现。

## 方法谱系

论文基于 Wan2.2 视频骨干及 LingBot-VA 的预训练 checkpoint 和代码框架；选择性缓存借鉴 FlowCache（§3、§4.2）。这些名称未对应本仓库已确认的谱系 slug，因此 frontmatter 不强行建立谱系链接。

## 6. 与相似方法对比

| 方法 | 输入与输出 | 监督与任务 | 边界 |
|---|---|---|---|
| DriveWAM | 前视、状态、路线及文本 → 未来视频和自车轨迹 | 视频与动作联合流匹配；自动驾驶 | 评测使用未来真值派生的路线类别 |
| [Epona](2025-epona.md) | 驾驶视觉上下文与条件 → 世界视频和驾驶动作 | 驾驶世界动作建模 | 论文表 1 NAVSIM 单视角 PDMS 86.2；架构和训练条件不同 |
| [DreamZero](2026-dreamzero.md) | 视觉、语言和机器人状态 → 未来视频与动作块 | 机器人操作的视频动作联合生成 | 任务和硬件不同，不能按驾驶指标排名 |

驾驶侧关系见 [驾驶世界模型目标对比](../../comparisons/world-models/driving-world-model-objectives.md)；机器人侧的不同任务背景见 [Robot World Action Models 对比](../../comparisons/world-models/robot-world-action-models.md)。

## 7. 复现判断

**静态检查日期 2026-11-30**：官方仓库 https://github.com/chenshi3/DriveWAM ，完整递归树以浅克隆检视，HEAD `14d16d2412dc4d70af59a921cc450299f5207f10`；`LICENSE.txt` 为 Apache-2.0。官方 README 声称 NeurIPS 2026 接收，故 venue 使用该来源。

| 论文组件 | 官方实现证据 |
|---|---|
| 共享视频动作网络、状态注入及块文本 | `src/modules/model.py`、`src/modules/physicalai_model.py`、`src/modules/navsim_model.py` |
| 训练及联合损失 | `src/physicalai/train.py`、`src/navsim/train.py`、对应 `src/configs/` 和 `scripts/drivewam_*_train.sh` |
| 引导及数据筛选 | `src/physicalai/vlm_preprocess/generate_scene_evolving_guidance.py`、`vlm_captioner.py`、`generate_route.py`、`vlm_data_sample/` |
| 双池选择 KV | `src/modules/compress_kv.py` 的 `selectiveKV_score_tokens`；`model.py` 的 `WanAttentionSelectiveKV`；`physicalai_model.py` 的 `WanTransformer3DPhysicalAIModelSelectiveKV` |
| 推理、数据及评估 | `src/physicalai/eval.py`、`src/navsim/eval.py` 及各自 `process_data.py` |

权重仓库 https://huggingface.co/chenchenshi/DriveWAM 提供 `navsim/` 和 `physicalai/` safetensors、配置、三种规模训练 CSV、预生成训练引导和 NAVSIM metric cache，HF revision `c4fb6d2c5d26ee3018a9ee1507f36fd02b85b1ce`；未见模型卡或 API 指定权重许可，故权重许可 **unknown**，不能自动套用代码许可。PhysicalAI 原始数据需单独接受数据许可，基础模型及 Qwen 权重也有各自条款。公开评测脚本读取预计算引导，尚未确认开箱即用的在线 VLM 与 selective KV 完整接线；`training_open_source: partial` 表示代码和 recipe 可见，但论文级数据、许可和完整端到端复现仍未验证。

## 8. 后续动作

- [ ] 用部署时可获得的导航路线替换真实未来轨迹派生的路线，评估对预测与闭环驾驶的影响。
- [ ] 在相同片段、计算预算和在线引导条件下复现 selective KV 与 FIFO 的长程对比。

## 来源与核验记录

- 论文 v1： https://arxiv.org/html/2605.28544v1 ，§3–4、附录 A–C，表 1–6、图 1–2。
- 官方项目： https://chenshi3.github.io/drivewam.github.io/
- 官方代码与完整文件树： https://github.com/chenshi3/DriveWAM/tree/14d16d2412dc4d70af59a921cc450299f5207f10
- 模型及附属数据： https://huggingface.co/chenchenshi/DriveWAM/tree/main
