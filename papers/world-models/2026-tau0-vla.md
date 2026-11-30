---
type: paper-analysis
title: "τ0-VLA: a Hierarchical Robot Foundation Model with World-Model-Guided Test-Time Computation"
short_name: "τ0-VLA"
key_idea: "以置信度路由按需展开候选子任务，用世界模型预测后果、价值打分与反思选择高层指令，再交由低层 VLA 执行。"
year: 2026
venue: "arXiv-less technical report（仅项目页 PDF，无 arXiv 编号；截至 2026-08-04 未见会议信息）"
arxiv: null
paper_url: "https://tau0-vla.github.io/tau0-vla.pdf"
pdf_url: "https://tau0-vla.github.io/tau0-vla.pdf"
code: "https://github.com/sii-research/tau-0-vla"
github: "https://github.com/sii-research/tau-0-vla"
project_page: "https://tau0-vla.github.io/"
open_source: partial
license: "Code + low-level weights: Apache-2.0（仓库 LICENSE 与 HF 一致）。捆绑示例数据单独按 CC BY-NC-SA 4.0（衍生自 AgiBot World Beta）。backbone Qwen3.5-2B / Qwen3.5-9B 与 world model 初始化用的 Step1X-Edit 需各自复核许可。"
training_open_source: "partial"
weights_availability: "仅 low-level VLA 单一 checkpoint 公开于 HF sii-research/tau-0-vla（Apache-2.0，非 gated，model.safetensors，BF16，基座 Qwen3.5-2B）。高层四个模型（proposal / world / value / reflective，基座 Qwen3.5-9B + Step1X-Edit）权重全部未发布，HF README 明确写明「not part of this checkpoint」。2026-08-04 核验。"
data_availability: "40,115 小时低层训练语料未公开：内部 23.4K 小时（AGIBOT G1 21.9K / G2 585 / ARX AC One 578 / Franka 347）不可得；公开部分 9.25K 小时 UMI 数据可自取。高层监督数据由 Gemma4-31B-it 自动标注 + 程序化过滤生成（保留 40.4M 样本），pipeline 在附录 C-E 有描述但脚本未开源。仓库只捆绑一个 AgiBot World Beta「Strike the gong」子集做 post-training 示例。"
direction: [world-models, robotics-autonomous-driving, generation-diffusion]
method_family: [hierarchical-vla, robot-foundation-model, test-time-compute, world-model-guided-search, flow-matching-policy, cross-embodiment-transfer]
tasks: [long-horizon-manipulation, subtask-planning, mobile-whole-body-manipulation, language-conditioned-manipulation, closed-loop-control, next-subtask-prediction]
datasets: [AgiBot-World, AGIBOT-G1-internal, AGIBOT-G2-internal, ARX-AC-One-internal, Franka-internal, UMI-public, RoboMIND]
metrics: [success-rate, milestone-progress, next-subtask-accuracy, test-time-compute-pflops]
status: analyzed
reproduction: partial
confidence: high
updated: 2026-08-04
builds_on: [2026-dreamzero]
---

# τ0-VLA：世界模型引导的测试时计算，用在「下一个子任务是什么」上

## 结论先行

- **一句话定位**：τ0-VLA 把「下一个子任务选哪个」当成一个**可以花更多算力去想清楚**的推理问题。高层策略先出一个直接提案，用同一次前向的 token 置信度自己判断要不要加算力；要加，就让 world model 把每个候选子任务**画出执行完的样子**，value model 给这张想象图打分，beam search 留 top-B，最后由 reflective model 拍板。低层是一个跨本体的 flow-matching VLA，在 40,115 小时真机数据上预训练。
- **和 π0.7 的分岔点是世界模型放在链路的哪一环**（论文 §II-B 自己点明）：π0.7 用世界模型**生成一张目标图当条件**喂给动作专家，是「想好一步、照着走」；τ0-VLA 用世界模型**评估多个候选的后果**，是「动手前先各演一遍再挑」。前者让执行更稳，后者让决策更对——**这两件事不是一个瓶颈**。
- **最硬的一组数字是控制变量的**：四个长程任务上，低层策略、观测接口、动作接口全部固定，只把「条件在整条任务指令上」换成「条件在高层给的有界子任务上」，平均 SR 从 27.5% → 45.0%（progress 80.10% → 87.85%）。这个提升**不来自更强的执行器**，只来自显式追踪进度并决定下一步做什么。
- **TTC 的收益集中在分布漂移处**：Book Organization OOD 上 next-subtask accuracy Plan Once 50.0% / Best-of-N 57.5% / TTC 74.0%。Best-of-N 用**同一套** world/value model 但只做一步选择，收益始终小于 TTC 的多步展开+反思——所以起作用的是**递归展开后果**，不只是「有个打分器」。
- **收益会饱和，作者自己画出来了**：Fig. 5 拟合饱和指数曲线，约 3.5 PFLOPs/sample 处已接近平台。配合置信度路由（式 20），设计意图是**只在不确定时才花钱**。
- **开源状态是本篇最大的坑**：仓库 295 star、Apache-2.0、代码 158 文件看着很齐，但 `world` / `value` / `reflect` / `search` / `plan` / `memory` **在整个文件树里没有任何对应实现**——开源的只有**低层 VLA**（post-training + 部署 server + open-loop eval）。论文的全部核心贡献（TTC、beam search、可修正记忆）**没有一行代码**。Issue #1 就是「where is high level policy code」，2026-07-29 提出，截至 2026-08-04 **零回复**。
- **有一处主页与论文不一致，读的时候要当心**：项目主页宣称「TTC 提升 next-subtask accuracy 15–24 个百分点」「revisable memory 提升 11.0 个百分点」。论文 PDF 共 6 张表 5 张图，实验章节只有 A–D 四节，**没有记忆消融的定量表，也找不到这两个百分点数字的出处**。记忆的作用在正文里只有定性描述（Clean Room「failures without this memory concentrate on handbag hanging and the later room-tidying stages」）。**引用这两个数字前必须回论文核，目前核不到。**
- **复现优先级**：低层 VLA 可以真跑（权重非 gated、有示例数据和 post-training recipe），拿来当跨本体 flow-matching policy 的起点是成立的。但**不要**指望复现论文主结果——45.0% 那一行需要高层四个模型，全部缺失；且低层权重是「预训练初始化」，论文每个部署都做了 task-specific fine-tune。

## 1. 这篇论文解决什么问题？

长程操作任务（收拾房间、做饭、调饮料）持续几分钟到几小时，包含十几到二十几个有序步骤。论文开篇给出的判断是：这类任务**不是「一长串电机指令」，而是「一串有后果的决策」**（"they are sequences of consequential decisions"）。

关键的失败模式不是手不稳，而是**选错了步骤**：

> "An incorrect subtask choice cannot generally be corrected by more precise motor control: the robot may execute the wrong subtask perfectly."

分层 VLA 已经把「子任务」暴露成高低层之间的语言接口，这部分不新。论文指出的真问题是：**大多数分层系统的每个高层决策都是一次固定预算的前向传播**——直接把当前观测和执行历史映射到下一个子任务，既不比较备选方案，也不评估这些方案会导致的物理状态。后果是错误只能在执行之后被发现，而环境已经被改变了，replan 能响应但**收不回那次失败承诺的成本**。

所以论文的问题陈述很克制：

> "the central bottleneck in long-horizon execution is no longer the availability of a hierarchical action interface, but the inference procedure used to generate the next subtask."

为什么把这个搜索放在**子任务**这个粒度上，论文有一段专门的论证（§I），这是全文最值得记的取舍：

- **动作级搜索**能解决局部控制歧义，但只暴露局部物理后果；
- **纯语言推理**跨度够长，但比较备选时**没有 grounding 在它们会产生的物理状态上**；
- **子任务恰好落在两者之间**：稀疏到值得为它单独花算力（决策点少），又时间跨度足够长以致会在环境里造成**有意义且可区分的变化**——因此可以被**视觉地评估**。

最后一句是整篇方法的支点：既然要在执行前比较候选子任务，就必须**预测每个候选会产生的状态**，而生成式未来观测模型正好提供这个能力。

## 2. 方法

### 2.1 架构解析

![τ0-VLA 系统总览：高层用世界模型引导的测试时计算在子任务序列上做 beam search，选定的子任务再喂给在 40,115 小时真机数据上训练的低层 VLA](../../assets/world-models/2026-tau0-vla/overview.png)

*图 1（论文 Fig. 1，τ0-VLA, Shanghai Innovation Institute / Agibot Finch / CUHK）：图示的是 N=3 的单次候选展开。Depth 1 由 VLM 提案「Pick Up Spoon / Place Cup / Pick Up Cup」，每个候选经 W（world model 想象后果）与 V（value model 打分）后剪枝，递归展开到深度 D，最后 F（reflective model）在保留分支上生成最终子任务。*

系统在每个**逻辑推理步**顺序跑两个部分。

**高层策略 $\mu$ 由四个模型组成**，而不是一个：

| 记号 | 角色 | 初始化 | 输入 → 输出 |
|---|---|---|---|
| $P$ | proposal model | robot-pretrained VLM（Qwen3.5-9B） | 上下文 $h\_t$ → 直接提案 $z\_t^{dir}$ **+ 更新后的执行记忆** $M\_t$ |
| $W$ | world model | Step1X-Edit | (头部相机图, 候选子任务) → **执行完的头部相机图** |
| $V$ | value model | 同 $P$ 的 checkpoint 独立微调 | (任务指令, 候选, 想象图) → 标量分数 |
| $F$ | reflective model | 同 $P$ 的 checkpoint 独立微调 | (对齐上下文, 保留分支摘要) → 最终子任务 $z_t^\star$ |

有三个容易被忽略的设计细节：

1. **$P$ 一次前向同时做两件事**：更新记忆和出提案。路由决策 $g_t$ 直接从**这同一次前向已经产生的 token logits** 里算（式 18–20），**不需要额外调用任何模型**。这是「自适应路由」能便宜的原因。
2. **$W$ 只吃单张头部相机图**（"the world model always operates on a single head-camera image"），不是多视角、不是视频。它预测的是子任务**完成时刻**的那一帧，不是中间过程。
3. **搜索过程中的记忆是分支局部的**（ $M\_{t,d}^{b,i}$ ），而且论文明确说搜索内部的提案调用**永远不覆盖持久执行记忆** $M\_t$ （"never overwrite the persistent execution memory"），搜索内产生的路由决策也被忽略。想象不污染真实状态。

![τ0-VLA 分层架构：(a) 高层策略 Qwen3.5-9B 出 think/记忆/候选子任务，(b) 低层 Qwen3.5-2B + MoT 动作专家经条件流匹配出动作块，(c) world model 想象后果 + value model 打分 + beam search 保留 top-B](../../assets/world-models/2026-tau0-vla/method.png)

*图 2（论文 Fig. 2，同上）：(c) 展示根节点展开，N=3、B=2，此时局部分数与累积分数重合。注意低层的输入里除了子任务还有 proprioceptive state $s_t$ 和文本控制元信息 $\eta$。*

**低层策略**是一个 vision-language backbone（Qwen3.5-2B）+ **Mixture-of-Transformers（MoT）动作专家**。MoT 的形态是：在每个 full-attention 层，动作 token 与 backbone token 通过 joint attention 交互，但被**各自独立参数化的 Transformer 流**处理。动作专家用条件流匹配训练一个从噪声到动作块分布的速度场，推理时积分这个场得到可执行动作。

**统一 40 维状态/动作空间**是跨本体的关键接口：覆盖末端执行器、机械臂关节、夹爪、腰部、移动底盘。每个本体把自己可用的通道映射进去，其余槽位 mask 掉。这让**同一个策略**支持固定底座、双臂、全身移动三类形态，且**不需要按本体加输出头**。

**部署时两层是异步流水的**（附录 C-F），这点在论文正文的 Algorithm 1 里被写成顺序过程，但实际不是：一个后台 worker 持续重算下一个子任务并写入 per-episode 缓存（**约每 1 s 刷新一次**），控制循环只读缓存、每 tick 立刻返回动作块，**不等高层**。所以一次慢的或失败的高层决策只是延迟了下一次指令刷新， $\pi_\theta$ 会继续以约 30 Hz 执行当前缓存里的子任务。

### 2.2 核心原理

**为什么 work，核心是三个判断的组合。**

**（一）子任务是唯一同时满足「稀疏」与「视觉可验证」的搜索单元。** 这是 §1 里那段论证的直接后果。要在动手前比较备选，你需要一个粒度：细到能被生成模型准确预测其后果，粗到值得为它单独花一次搜索的算力。动作级太细（后果局部且难判优劣），纯语言太粗（没有物理 grounding）。子任务发生在稀疏的决策边界上、对齐任务的逻辑阶段、并产生**可被视觉区分**的变化——三个性质缺一个这套机制就不成立。

**（二）用「想象出来的图」而不是「文本推理」来打分，是为了把 grounding 拉回视觉。** value model 的输入是 $(\ell, z, \hat{o})$ ——任务指令、候选子任务、**预测出的终态图像**。它评的不是「这句子任务读起来合不合理」，而是「如果画面变成这样，任务进度算好还是不好」。论文对 Best-of-N 弱于 TTC 的解释正卡在这里：Best-of-N 用同一套 $W$ 和 $V$，但只做一步选择，**没有多步展开**，所以看不到两步之后才暴露的死路。

**（三）记忆必须可被推翻，否则闭环会自我强化错误。** 这是本篇最实用的一个机制。长程部署时记忆会滞后（该翻页没翻）、会冒进（以为做完了其实失败了）、会因为一次抓空而彻底记错。训练数据里的记忆**永远和画面对齐**，所以直接训出来的策略会**盲信历史**。

处理办法很省：**只扰动输入记忆，目标记忆直接读 demonstration 里正确的那个**。这不需要任何额外标注，就派生出五类实例（论文 Table VI）：

| 家族 | 采样位置 | 输入记忆 → 目标记忆 | 目标子任务 | 对治的部署失败 | 配比 |
|---|---|---|---|---|---|
| within-subtask | 段 $n$ 内任意处 | $M_n \to M_n$ | 段 $n$ | —（对齐，正常推进） | 58% |
| transition | 段 $n$ 尾部 | $M_n \to M_{n+1}$ | 段 $n{+}1$ | 完成后该切下一个子任务 | 15% |
| catch-up | 段 $n$ 头部 | $M_{n-1} \to M_n$ | 段 $n$ | 记忆滞后于视觉状态 | 10% |
| rollback | 段 $n$ 靠后 | $M_{n+1\ldots n+3} \to M_n$ | 重试段 $n$ | 记忆冒进（过度乐观） | 12% |
| error-think | 标注的失败帧 | $M_n \to$ 视类型而定 | 恢复步骤 | 未被察觉的执行失败 | 5% |

**这张表里最值得学的是那条上限规则**：论文明确写 rollback 实例被**上限在 10–15%**，理由是「避免教会高层策略去不信任正确的记忆」（"to avoid teaching the high-level policy to distrust correct memory"）。也就是说，鲁棒性训练本身有过量风险——扰动占比太高，模型会变成一个见到记忆就怀疑的策略，反而破坏正常推进。**58% 的对齐样本不是凑数，是锚。**

**（四）算力该花在哪由模型自己判断，且判断是免费的。** 置信度路由（式 18–20）复用已经算出来的 logits，不额外调模型。这让「选择性 TTC」在工程上真的可行——如果每次都要跑一遍昂贵的判别器来决定是否跑昂贵的搜索，这个设计就没意义了。

### 2.3 关键公式解析

**（1）高层决策上下文与记忆-子任务联合输出（式 2、3）**

$$h_t = \left(\ell,\; M_{t-1},\; z_{t-1}^\star,\; o_t\right), \qquad (M_t, z_t^\star) = \mu(h_t)$$

- $\ell$：全局任务指令（如 "Make Milk Tea"），整个 episode 不变。
- $M_{t-1}$：**携带过来的**执行记忆，压缩已完成阶段、保留当前子任务的细节。
- $z_{t-1}^\star$：上一推理步生成的子任务。
- $o_t$：当前多视角观测。
- 输出 $M\_t$ 是**与 $o\_t$ 对齐**后的记忆——论文特意强调它**还不包含执行 $z\_t^\star$ 的结果**（"does not yet contain the outcome of executing $z\_t^\star$"）。

这个时序约定是理解整套机制的前提：记忆总是**滞后一步**地反映已观测到的历史，而子任务是**针对当前观测**生成的。所以「记忆与世界同步」这件事必须靠下一步的真实观测回灌来闭环，而不是靠预测。

**（2）低层动作生成（式 4）**

$$a_{t:t+H-1} = \pi_\theta\!\left(o_t,\; s_t,\; z_t^\star,\; \eta\right)$$

- $s_t$：本体感知状态； $\eta$：文本形式的控制元信息（指明控制参数化）。
- 关键行为：**若 $z\_t^\star$ 与 $z\_{t-1}^\star$ 相同则继续执行当前子任务，若变了则开始执行新子任务**。子任务切换是隐式的，没有显式的调度器停顿——这正是「无感切换」的机制来源。

**（3）分支展开与全局 top-B 剪枝（式 9、11）**

$$\hat{o}\!\left(b \oplus z_{t,d}^{b,i}\right) = W\!\left(\tilde{o}(b),\, z_{t,d}^{b,i}\right), \qquad v\!\left(b \oplus z_{t,d}^{b,i}\right) = V\!\left(\ell,\, z_{t,d}^{b,i},\, \hat{o}\!\left(b \oplus z_{t,d}^{b,i}\right)\right)$$

$$A_{t,d} = \left\{ b \oplus z_{t,d}^{b,i} \right\}_{\substack{b \in Q_{t,d-1} \\ i=1,\ldots,N}}, \qquad Q_{t,d} = \mathrm{Top}_B\!\left(A_{t,d}, S\right)$$

- $b$：一个分支，存提案上下文 $h(b)$、想象子任务序列 $\rho(b)$、累积分数 $S(b)$、终态预测图 $\hat{o}(b)$。
- $\tilde{o}(b)$：根分支取 $o_t$ 里的头部相机图，非根分支取该分支**想象出来的** $\hat{o}(b)$ ——所以深度 $\ge 2$ 的展开是**在想象图上继续想象**，误差会累积。
- $N$ 分支因子、 $B$ beam 宽度、 $D$ 深度：**推理预算就是靠这三个数缩放的**。
- 剪枝前 $A_{t,1}$ 有 $N$ 个子节点，之后每次展开最多 $BN$ 个；top-B 是**按累积分数全局排序**（"ranks all children globally"），不是每个分支内部各留几个。

**（4）自适应路由：置信度统计与二值门（式 18–20）**

$$m_i = \lambda_i^{(1)} - \lambda_i^{(2)}$$

$$u_t^{all} = \frac{1}{\lvert I_{all}\rvert} \sum_{i \in I_{all}} p_i, \qquad u_t^{mem} = \frac{1}{\lvert I_{mem}\rvert} \sum_{i \in I_{mem}} m_i$$

$$g_t = \mathbb{1}\!\left[ u_t^{all} \le \delta_{all} \;\lor\; u_t^{mem} \le \delta_{mem} \right]$$

- $p\_i$：位置 $i$ 上生成 token 的概率； $\lambda\_i^{(1)}, \lambda\_i^{(2)}$：最大与次大 logit， $m\_i$ 是它们的 margin。
- $I\_{all}$ 索引**所有**生成 token， $I\_{mem}$ 只索引 `<memory>` 字段内的 token。
- 两个统计量是**不同类型**的： $u\_t^{all}$ 用平均概率衡量整体生成确定性， $u\_t^{mem}$ 用平均 logit margin 专门衡量**记忆字段**的判别裕度。用 $\lor$ 连接意味着**任一项低于阈值就触发搜索**——设计偏向「宁可多花算力」。
- $\delta_{all}, \delta_{mem}$：统计量和路由规则**跨任务共享**，但**阈值按任务在留出验证集上单独校准**。这是一个部署时的隐性成本：换新任务需要重新标定阈值。

**（5）掩码流匹配（式 14）**

$$a_{t+j}^\tau = \tau \mathbf{M}\epsilon_{t+j} + (1-\tau)\mathbf{M}a_{t+j}, \qquad u_{t+j} = \mathbf{M}\!\left(\epsilon_{t+j} - a_{t+j}\right)$$

- $\mathbf{M} \in \{0,1\}^{d\_a \times d\_a}$：对角动作掩码矩阵， $[\mathbf{M}]\_{ii}=1$ 表示通道 $i$ 在当前本体上有效。**同一个矩阵作用于动作块里的每个动作向量。**
- $\tau \in [0,1]$：流时间，**整个 chunk 共享同一个 $\tau$**；采用 $\pi_0$ 的**反时间参数化**， $\tau=1$ 是噪声、 $\tau=0$ 是干净动作。
- $\epsilon\_{t+j} \sim \mathcal{N}(0, I\_{d\_a})$：噪声； $u\_{t+j}$：目标速度场。
- 关键点在于**掩码同时作用于流路径和训练目标**（"we mask both the flow path and its training objective"），且**只监督有效通道**，无效通道在每次速度场评估前和最终输出时都被投影掉。这是让 40 维统一空间不被无关本体的零通道污染的必要条件——如果只 mask 损失不 mask 路径，噪声会从无效通道漏进 attention。

### 2.4 训练与推理细节

**低层策略三阶段训练：**

1. **Stage 1 知识隔离（KI）共训**：多模态数据与机器人动作数据联合训练，MoT 动作专家 attend to 视觉语言 backbone，但**动作损失的梯度在 backbone 接口处被阻断**。目的是让动作专家先学到与控制相关的表征，而**不过早扰动预训练 backbone**，同时用多模态监督稳住训练。
2. **Stage 2 端到端共训**：撤掉 KI，全模型端到端优化，多模态数据保留为辅助监督。这时动作梯度才被允许把 backbone 推向更适合机器人控制的表征。
3. **Stage 3 任务特定适配**：**每个部署任务**都在一小批任务特定演示上微调，适配目标本体、相机视角、物体配置和成功判据。

**这三阶段的顺序本身是个可迁移的结论**：先隔离、后放开、再特化。跳过 Stage 1 直接端到端，风险是 backbone 的语言/视觉能力在动作损失下退化。

**低层数据构成（附录 C-D，比主页更细）：**

| 来源 | 时长 | 说明 |
|---|---|---|
| 内部采集合计 | 约 23.4K 小时 | 遥操作演示 + 自主策略 rollout + UMI 式记录 |
| — AGIBOT G1 | 21.9K 小时 | 主力本体 |
| — AGIBOT G2 | 585 小时 | |
| — ARX AC One | 578 小时 | |
| — Franka | 347 小时 | |
| 公开数据集 | 16.7K 小时 | 含 9.25K 小时开源 UMI 数据 + 其他精选数据集 |
| **合计** | **40,115 小时** | 另交织多模态指令跟随与机器人中心感知样本 |

注意这里的分布极度不均：**AGIBOT G1 单一本体占了内部数据的 94%**。跨本体泛化的证据主要来自 ARX / Franka 上那 925 小时，比例上不到内部数据的 4%。

**高层四个模型各自的监督（§V-C）：**

- **proposal model**：在对齐执行历史 **和** 自动扰动历史上训练，扰动类型/恢复目标/采样配比即 §2.2 的 Table VI。
- **world model**：从 Step1X-Edit 初始化，**独立训练**。每个训练样本是一段标注子任务的**首尾两帧**头部相机 RGB，条件在对应子任务指令上。这些首尾对来自**真实轨迹**。
- **value model**：形式化为**五选一的多选 VQA**——给定全局指令、候选子任务、想象终态图，预测从「明显错」到「明显对」五个序数等级，映射到 $[0.05, 0.95]$ 的标量。训练对来自**离线 rollout**：反复交替调用 $P$ 和 $W$ 生成多步模拟轨迹，候选再对着 ground-truth 下一步打标。**这个设计的要点是训练分布与搜索时的打分分布对齐**——value model 见到的候选就是 proposal model 会产生的候选。
- **reflective model**：用与推理时**相同**的对齐上下文和保留分支摘要训练，候选计划来自同一批离线 rollout（含预测未来状态与分数），每组配对 ground-truth 下一子任务作为自回归目标。论文点明训练意图是教它**修正有缺陷的候选计划，而不是简单复制第一个提案**。

**高层数据构造流水线（附录 C-E）**——这是全文工程含量最高的一段，也解释了「不额外标注」的具体含义：

三层指令记为 L1（任务）、L2（阶段）、L3（可执行子任务）。步骤为：(1) **预标注**：用 `google/Gemma4-31B-it` 作为标注器生成 `<think>`（总结场景状态、进度、约束、失败）和 `<memory>`（压缩已完成阶段、保留活动子任务细节）；目标 `<memory>` 与当前观测对齐，目标 `<subtask>` 直接复用已有的可执行子任务标注。(2) **关键帧抽取**：按子任务时间范围用 ffmpeg 抽三路同步视角（`top_head` / `hand_left` / `hand_right`）。(3) **VQA 组装**。

质量控制分两阶段，且**最终不做逐样本人工检查**：先用固定种子的分层人工抽检暴露失败模式，主要是**跨任务污染**（标注器把无关任务的动作约束幻觉进来，例如奶茶的约束出现在水果上架任务下）；然后把每个已识别的失败模式**硬化成程序化过滤器**在全量上跑——跨任务污染过滤器、空 `<subtask>` 检测器、记忆污染过滤器。

污染过滤器的调参过程被完整报告了，这个记录本身有参考价值：

| 判据 | 丢弃率 | 结果 |
|---|---|---|
| 朴素不相交检验 | 0.33% | 仍有残余污染 |
| 过激的比例阈值 | 2.32% | 误删大量有效但冗长的约束 |
| **最终两规则 + 扩展停用词表** | **0.42%** | 在 3.26M 样本验证集上**零残余污染** |

最终规则是：按 episode 从 L1 与 L3 标注建名词词表，拒绝那些**操作对象完全落在词表外**、或**槽位名词与词表重叠低于 20%** 的约束。

结构性脏数据过滤按任务脏数据比例分三档：**>90% 脏的任务整体剔除，10–90% 的按 episode 级过滤，<10% 的只删空 `<subtask>` 样本**。共丢弃 11.74% 的 episode，保留 **40.4M（88.26%）**干净样本。高层的留出评测集取自训练中未见的帧。

**推理流程（Algorithm 1）：**

每步先观测 $o\_t, s\_t$ → 构造 $h\_t$ → $P$ 出 $(z\_t^{dir}, M\_t)$ → 从提案 token 置信度算 $g\_t$ → 构造对齐上下文 $\bar{h}\_t = (\ell, M\_t, z\_{t-1}^\star, o\_t)$。若 $g\_t=0$ 走快路径 $z\_t^\star = z\_t^{dir}$；否则 $C\_t = \text{Search}(h\_t, P, W, V, N, B, D)$，再由 $z\_t^\star = F(\bar{h}\_t, C\_t)$ 拍板。最后 $\pi\_\theta$ 生成并执行动作块。

**两个容易读漏的点**：一是 $F$ 的输出**可以不在候选集里**（"is not restricted to the candidate set"）——它是生成而非选择，这是 reflective model 与单纯 argmax 打分的本质区别；二是**direct-execution 模式绕过整个高层**，直接把 $\ell$ 喂给低层，这正是 Table I 里 27.5% 那一行的设置。

## 3. 开源与可复现性

**核实时间 2026-08-04。这一节是本篇最需要小心的部分：表面开源度很高，实际缺的正是全部核心贡献。**

**已发布的（都实测过）：**

- 仓库 `sii-research/tau-0-vla`：创建 2026-07-26，最后推送 2026-07-27，295 star / 12 fork，**Apache-2.0**（LICENSE 文件 11358 字节，GitHub API `spdx_id: Apache-2.0`）。文件树 158 个 blob，非 truncated。
- 权重 `huggingface.co/sii-research/tau-0-vla`：**非 gated**（`gated: false`），Apache-2.0，`model.safetensors` 单文件，BF16，`base_model: Qwen/Qwen3.5-2B`，最后更新 2026-07-28，114 次下载。
- 可跑的路径：`scripts/train.sh` + `configs/example_agibot_world_gong/`（post-training recipe，含 `norm_stats.json`）、`deploy/server.py`（policy server）、`deploy/openloop.py`（open-loop eval，20034 字节）、`deploy/check_parity.py`。数据侧有完整的 `src/tau0_vla/data/`（含 `data_spec.py` 82242 字节、`pipeline.py` 50324 字节）与 `DATASET_FORMAT.md`。
- 训练入口真实存在且是自己的：`src/tau0_vla/trainer/train.py`（25370 字节）+ `trainer.py`（65512 字节），配 DeepSpeed zero1/2/3/3_offload 配置。
- 捆绑示例数据：`example_data/` 是 AgiBot World Beta「Strike the gong」子集转成 LeRobot v3.0 格式，含三路视频（合计约 160MB）。**单独按 CC BY-NC-SA 4.0**，与仓库代码许可不同。

**缺失的（这是关键）：**

在完整文件树上按关键词检索，`world` / `value` / `reflect` / `search` / `high` / `plan` / `memory` / `ttc` / `critic` / `hier` **全部无对应实现文件**——唯一命中 `world` 的是 `configs/example_agibot_world_gong/`（AgiBot **World** 数据集名）和 `trainer/train.py` 里的 `WORLD_SIZE`（分布式环境变量）。也就是说：

| 论文组件 | 代码 | 权重 |
|---|---|---|
| 低层 VLA（Qwen3.5-2B + MoT） | ✅ 训练 + 部署 + eval | ✅ Apache-2.0，非 gated |
| proposal model $P$ （Qwen3.5-9B） | ❌ | ❌ |
| world model $W$ （Step1X-Edit 初始化） | ❌ | ❌ |
| value model $V$ | ❌ | ❌ |
| reflective model $F$ | ❌ | ❌ |
| beam search / TTC / 自适应路由 | ❌ | — |
| 记忆扰动数据构造 pipeline | ❌ | — |
| 异步双系统 serving（附录 C-F） | ❌（`deploy/` 只有低层 server） | — |

HF README 对此是**明说的**，不算隐瞒：

> "This repository contains the official pretrained checkpoint for the **low-level vision-language-action policy** … The complete τ0-VLA system additionally uses high-level proposal and reflection models, a world model, and a value model for test-time search. Those high-level components are described in the paper and are not part of this checkpoint."

但 GitHub 侧的 README 没有同等清晰的声明——它写「This repo is the official implementation of τ0-VLA」，Overview 段落描述了完整的高层 TTC 机制，然后 Repository layout 里其实只有低层。**Issue #1 标题就是「where is high level policy code」**（2026-07-29 提出，正文只有一句 "did you have any plan to publish high level policy code?"），截至 2026-08-04 **零回复**。另外三个 issue（LIBERO 训练评测、依赖版本冲突、gong norm_stats 能否做 G1 zero-shot 推理）同样无回复。

**所以 `training_open_source` 判为 `partial`**：低层策略的 post-training 脚本是自己的、可跑、有配套 recipe 和示例数据，这是真的；但**论文主结果那个配置（45.0% 那一行）需要高层四个模型，完全不可复现**，且低层的 40,115 小时预训练也无从复刻（数据 94% 是内部 AGIBOT G1）。这落在 `insights.md §8` 记过的第一种形态上——**训练脚本覆盖的不是论文主结果的配置，只覆盖了一个下游 post-training 参考配置**。

**其余复现障碍：**

- **低层权重的定位是「初始化」不是「可直接用」**：HF README 写 "intended as an initialization for embodiment- and task-specific post-training"，而论文 Stage 3 对每个部署任务都做了任务特定微调。Table I/II 里 τ0-VLA 那两行是**微调后**的结果，不是开箱权重的结果。
- **部署限制被写在 README 里但很容易漏**：「Public v1 serving supports joint-control checkpoints only. Native EEF data may be used for training, but EEF serving is not supported in this release.」——**末端执行器控制的 serving 这一版不支持**，而统一 40 维空间里 EEF 是主要卖点之一。
- **路由阈值需要按任务标定**： $\delta_{all}, \delta_{mem}$ 在留出验证集上逐任务校准，换任务要重新做，且校准脚本未开源。
- **高层标注器是闭源第三方模型**：`google/Gemma4-31B-it` 做预标注、`GPT-5.4` 做 LLM-as-a-judge 评测。后者尤其影响可比性——**主结果的 next-subtask accuracy 全部依赖 GPT-5.4 的语义判定**（协议见附录 C-I，含完整 prompt，三档标签 equivalent/adjacent/wrong，每个元组两次 temperature-0 调用、分歧再第三次、三票全异则第四次，多数表决）。换一个 judge 模型，Fig. 4 的所有数字都不保证可比。
- **许可链需要下游自查**：仓库 Apache-2.0，示例数据 CC BY-NC-SA 4.0（非商用+同方式共享），backbone Qwen3.5-2B/9B 与 world model 初始化用的 Step1X-Edit 各有自己的条款。**混用时最严的那条约束是 CC BY-NC-SA 的 NC**——只要你在流程里用了捆绑示例数据，商用就受限。

## 4. 实验

### 4.1 效果与性能解析

**评测规模先说清楚：全部是真机，每个 method–task 组合 10 次独立试验。** 没有仿真结果。10 次的样本量意味着单任务上 1/10 的差异不具统计意义——**只有跨四个任务的平均和方向一致的趋势值得当证据**。

**（一）最硬的一组：分层带来的增益是控制变量出来的**

论文 Table I，四个长程任务，前四行都是 direct execution（把整条任务指令喂低层），最后一行是分层系统且**关掉 beam search**（Plan Once）：

| 方法 | Clean Room SR | Prepare Ingr. SR | Stir Fry SR | Milk Tea SR | **Avg SR** | **Avg Progress** |
|---|---|---|---|---|---|---|
| GR00T N1.7 | 0/10 | 1/10 | 0/10 | 0/10 | 2.50% | 45.29% |
| LingBot-VLA | 0/10 | 0/10 | 0/10 | 0/10 | 0.00% | 44.43% |
| π0.5 | 4/10 | 2/10 | 0/10 | 3/10 | 22.50% | 73.05% |
| τ0-VLA（direct） | 4/10 | 2/10 | 0/10 | 5/10 | 27.50% | 80.10% |
| **τ0-VLA（分层, Plan Once）** | **5/10** | **4/10** | **4/10** | 5/10 | **45.00%** | **87.85%** |

**读法一：最后两行之间，低层策略、观测接口、动作接口完全相同**（论文明说 "the observation and action interfaces and the low-level policy are fixed"）。唯一变化是条件在整条指令上还是条件在**高层给的有界子任务**上。所以 27.5% → 45.0% 是「显式追踪进度 + 决定下一步」的价值，**不含任何执行器变强**。

**读法二：Stir Fry 那一列是最能说明问题的。** 所有 direct execution 方法**全部 0/10**，分层后到 4/10。论文给了机制解释，这段比数字本身有价值：

> "The decisive bottleneck in Tomato and Egg Stir Fry is seasoning. Adding salt causes little visible change, so the current observation alone cannot reliably reveal whether this step has already been completed."

**加盐几乎不改变画面**，所以从当前观测无法判断这步做过没有，direct execution 就在「反复加盐」和「完全跳过」之间失败，两者都违反成功判据。这是一个**观测不可判定性**问题，不是控制精度问题——**再强的动作专家也解不了**。分层通过显式记录 seasoning 进度绕开它。

**读法三：Milk Tea 那一列分层没有提升（5/10 → 5/10，progress 甚至 96.15% → 91.92%）。** 论文自己给了解释：两个变体都已完成 >91% 的序列，剩余失败集中在**盖盖子和插吸管**，即前面阶段都完成之后的**最终接触密集操作**。也就是说这个任务的瓶颈根本不在「知道该做哪一步」，套一层规划自然没收益，还引入了子任务切换开销。

**这一列比另外三列更重要**，因为它划出了方法的适用边界：**当序列本身没有歧义、低层已经能稳稳跑完时，分层是净成本。** 顺序固定、状态可从画面直接读出的任务不需要这套机制。

**（二）TTC 的收益集中在分布漂移处**

Fig. 4，next-subtask prediction accuracy（开环，GPT-5.4 判定）：

| 设置 | Plan Once | Best-of-N | **TTC** |
|---|---|---|---|
| Make Milk Tea | 64.7% | 70.0% | **87.3%** |
| Book Organization（in-domain） | 66.0% | 83.0% | **88.0%** |
| Book Organization（**OOD**） | 50.0% | 57.5% | **74.0%** |
| Clean Room | 72.0% | 74.0% | **87.0%** |

**关键对照是 Best-of-N 而不是 Plan Once。** Best-of-N 用**同一个** world model 和**同一个** value model，采 N 个候选、各预测一次下一观测、取分最高。它与 TTC 的唯一区别是**只做一步选择，没有多步展开和反思承诺**。四个设置上 Best-of-N 的增益始终小于 TTC——**这就把「起作用的是递归展开后果」和「起作用的是有个打分器」区分开了**。这个对照设计得比大多数 test-time compute 论文干净。

OOD 那一行差距最大（50.0 → 74.0，+24 点），论文的解释是初始书本排布不在训练分布内，直接用微调后的 VLM 预测更容易错；TTC 靠预测后果拿到了**微调分布之外的额外证据**。

**（三）决策质量提升确实传导到闭环成功率**

Table III，低层固定，只开关 TTC：

| 任务 | Plan Once SR | TTC SR | Plan Once Progress | TTC Progress |
|---|---|---|---|---|
| Make Milk Tea | 5/10 | **7/10** | 91.92% | **95.38%** |
| Book Organization | 6/10 | **9/10** | 66.67% | **93.33%** |
| Clean Room | 5/10 | **7/10** | 94.80% | **97.60%** |

Book Organization 增益最大（+3/10，progress +26.7 点）符合预期——**这个任务不存在固定执行计划**（四本书随机初始排列，每步要决定交换哪两本），决策质量就是全部。

**（四）算力—精度关系被显式拟合，且会饱和**

Fig. 5 对 Make Milk Tea 和 Book Organization 拟合**饱和指数函数**（最小二乘）。横轴到约 3.5 PFLOPs/sample。趋势是低预算区间精度快速上升，随后边际收益递减、逼近平台。Plan Once 基线分别是 64.7% 和 55.3%。

**注意 Book Organization 在 Fig. 4 里 in-domain 是 66.0%、OOD 是 50.0%，而 Fig. 5 的 Plan Once 基线标 55.3%**——Fig. 5 应是混合初始排布的设置（Table III 也注明 Book Organization 用 shuffled 初始排布、不做 in-domain/OOD 拆分）。**跨图引用这个任务的数字时必须先确认是哪种初始状态设置**，否则会拿 55.3% 去和 66.0% 比。

**（五）低层策略单独看也是强的**

Table II（全部 direct execution，无高层）：Collect Laundry 上 τ0-VLA **10/10**（π0.5 9/10、GR00T 4/10、LingBot 2/10）；Tidy Makeup Table 三组 10/10、9/10、10/10，progress 95.00%/92.50%/95.00%，三组都是最高。这组结果的价值在于**它证明 Table I 的分层增益不是靠一个弱低层撑出来的**——低层本身在短程任务上已经优于 π0.5。

Tidy Makeup Table 的设计值得一提：**匹配的视觉状态配不同指令**（改变目标物体、活动手臂、动作顺序、目标位置），所以「只看画面猜不出正确动作序列」，专测指令跟随。基线的失败模式被逐一记录：LingBot-VLA 倾向选**视觉上就近**的物体而非被指定的目标，GR00T 会在抽屉动作中停顿或错选粉扑，π0.5 会松手重抓、抽屉关不顺、漏掉化妆棉。

**（六）成本与工程数字**

- 高层决策**远慢于**一个低层控制周期，所以部署必须异步：后台 worker 约 **1 s** 刷新一次子任务缓存，控制环约 **30 Hz** 只读缓存。
- 低层推理：**10 步 flow matching**，输出 $30 \times 40$ 归一化动作块，BF16。
- **论文没有给**：TTC 的绝对墙钟延迟（只给 PFLOPs/sample）、 $N/B/D$ 的具体取值（正文只说图示用 $N=3, B=2$ ）、GPU 型号与数量、总训练 GPU-hours、各模块参数量拆分（只知道高层基座 Qwen3.5-9B、低层 Qwen3.5-2B）。

### 4.2 不确定与未知

**（一）主页有两个数字在论文里找不到出处——这是本篇最需要标红的可比性问题。**

项目主页（`tau0-vla.github.io`）写：

> "This selective test-time computation improves next-subtask accuracy by **15–24 percentage points** across in-domain and distribution-shifted settings."
>
> "The resulting revisable memory improves next-subtask accuracy by **11.0 percentage points**."

我逐项核了论文 PDF：**共 6 张表（I–VI）、5 张图（Fig. 1–5），实验章节 §VI 只有 A–D 四个小节**（Evaluation Setup / Overall System Evaluation / Evaluation Across Embodiments / Test-Time Computation Experiments）。

- 「15–24 pp」勉强可以从 Fig. 4 反推（TTC 减 Plan Once：Milk Tea +22.6、Book in-domain +22.0、Book OOD +24.0、Clean Room +15.0），**范围对得上，但论文正文没有这句总结**。
- 「11.0 pp」**完全找不到对应的表或图**。论文里记忆的作用只有定性描述：Clean Room「retains progress across room transitions, whereas failures without this memory concentrate on handbag hanging and the later room-tidying stages」。附录 C-H 提到「the memory ablation changes only whether execution memory is provided」——说明**这个消融确实做了，但结果没有在 PDF 里报出来**。

**结论：引用 11.0 pp 之前必须找到原始出处，目前这个数字在论文中不可核。** 这可能是主页写在了一个更新版本的论文之上，也可能是消融表被从 PDF 里漏掉了。无论哪种，**现在把它当既成事实引用是不安全的**。

**（二）没有 arXiv 编号，因此没有版本历史可查。** 论文只有项目页 PDF 一份，`arxiv` 字段为 null。这意味着：无法比对不同版本的 Comments 字段来确认投稿状态；无法确认上面那个数字不一致是版本差异；日后论文被静默替换也无法察觉。**`venue` 只能记为技术报告。**

**（三）跨本体泛化的证据比宣称的窄。** 内部 23.4K 小时里 AGIBOT G1 占 21.9K（94%），ARX AC One 578 + Franka 347 = 925 小时（约 4%）。Table II 在 ARX 和 Franka 上的结果确实好，但**这是「用 4% 数据也能带起来」的证据，不是「换一个完全未见的本体也行」的证据**——两个本体都在训练语料里。真正的零样本跨本体没有测。

**（四）低层预训练不可复核，且权重与论文结果之间有一层微调。** 40,115 小时里可自取的只有 9.25K 小时公开 UMI 数据（23%）。而且 Table I/II 的 τ0-VLA 行是 Stage 3 任务特定微调后的，公开权重是 Stage 2 之后的初始化。**所以就算高层代码放出来，Table I 那一行也需要 (a) 内部数据、(b) 每任务的微调演示、(c) 高层四个模型的训练数据——三样都缺。**

**（五）评测判定依赖闭源模型，跨论文可比性受限。** Fig. 4 全部 accuracy 由 **GPT-5.4** 判定（协议在附录 C-I，prompt 完整给出，三档标签，2–4 次调用多数表决）。论文承认精确字符串匹配会显著低估性能，所以用语义判定是合理选择。但代价是：**这些数字与任何用别的 judge（或人工）评测的分层 VLA 论文都不能直接比。** 另外 `adjacent` 标签被保留为诊断类别但**不计入成功**，这是个偏严的口径——换成宽口径数字会更高。

**（六）路由阈值逐任务标定，泛化性未测。** $\delta_{all}, \delta_{mem}$ 在每个任务的留出验证集上单独校准。论文没有报告：阈值对性能的敏感度、跨任务共用一组阈值会掉多少、新任务标定需要多少数据。这直接影响「部署到未见任务」的成本。

**（七）想象图上继续想象的误差累积没有量化。** 深度 $\ge 2$ 的分支是在 world model **自己预测出的图**上再做提案和预测（式 9 里非根分支的 $\tilde{o}(b) = \hat{o}(b)$ ）。论文没有报告 world model 的预测保真度随深度如何退化，也没有报告 $D$ 取到多大就不再有收益。Fig. 5 的饱和曲线**混合了**「搜索空间已充分覆盖」和「想象图失真到无法打分」两种饱和原因，无法区分。

**（八）记忆扰动配比的上限规则只有定性依据。** rollback 被上限在 10–15%，理由是避免教出不信任正确记忆的策略。论文**没有给**扫描配比的实验——58/15/10/12/5 这组数字怎么来的、偏离多少会掉性能，都不知道。这是复现时的一个隐性风险点。

**（九）双机协同没有量化。** 主页视频展示了两台机器人的协作收尾（一台做菜、一台收拾，最后端菜上桌），推文也重点讨论了这段。但**论文正文里 Prepare Ingredients 和 Tomato and Egg Stir Fry 是被当作两个独立任务分开评测的**（"We therefore evaluate and report the two stages as separate tasks"）。**多机时序协调没有任何指标**——视频里两台机器人时间点对得上，是不是靠高层调度，论文没有支撑这个说法的实验。

## 5. 谱系

**低层直接继承 $\pi\_0$ 系**：流匹配动作专家、动作块、条件流匹配目标都来自 $\pi\_0$ （论文式 14 明说 "We use the reverse-time parameterization of the linear flow path in $\pi\_0$"）。知识隔离（KI）来自 Driess et al. NeurIPS 2025 的 knowledge-insulating VLA。

**高层是三条线的汇合**（论文 §II 自述）：generalist VLA 低层控制、hierarchical robot policies（SayCan / RT-H / Hi Robot / Helix / Gemini Robotics 1.5）、world models + test-time compute（o1 / DeepSeek-R1 那条 LLM 推理缩放线，以及 UniPi / video language planning 那条视觉后果预测线）。

**与本仓已有论文的关系：**

- [DreamZero](2026-dreamzero.md)（`builds_on` 记的这一篇）：同为「用生成式未来预测驱动机器人策略」，但两者把生成模型放在**完全不同的位置**。DreamZero 是**单层**的 World Action Model——同一个模型联合去噪未来视频和未来动作，视频预测是「视觉计划」，动作预测是从计划反推控制。τ0-VLA 是**分层**的，world model 不参与动作生成，只用于**评估候选子任务**。这个差别决定了失败模式：DreamZero 的记录是「机器人会忠实执行错误的视频计划」（动作解码器无独立纠错能力，上限被视频模型绑死）；τ0-VLA 把视频预测隔离在决策环里，**低层从不看想象图**，所以 world model 失真只会导致选错子任务，不会直接污染动作——但代价是需要额外三个模型（ $P$/$V$/$F$ ）。
- **π0.7**（论文引 [35]，本仓未收）：τ0-VLA 自己点明的最近对照。π0.7 用世界模型生成目标图**当动作专家的条件**，τ0-VLA 用世界模型**评估候选**。论文的原话是 "[the world model output] informs which subtask to execute in τ0-VLA"。π0.7 无代码无权重，所以这个对照目前只能读论文不能跑。
- **π0.5**（论文引 [5]，本仓未收）：Table I/II 里最强的外部基线，也是本方向的**承重缺口**——τ0-VLA 的 22.5% vs 27.5% vs 45.0% 三个数都以它为参照系。
- **GR00T N1.7 / LingBot-VLA**：Table I/II 的另两个基线，本仓 `comparisons/world-models/robot-world-action-models.md` 已收 GR00T N1.x 一族。

**新增的 `builds_on` 只填了 DreamZero**，因为 π0 / π0.5 / π0.7 / GR00T N1.7 在本仓都还没有独立分析文件，按仓库规矩谱系链接只能指向真实存在的 slug。

## 6. 横向对比中的位置

τ0-VLA 应纳入 [`comparisons/world-models/robot-world-action-models.md`](../../comparisons/world-models/robot-world-action-models.md)（现有成员 DreamZero / GR00T N1.x / pi_0 / pi_0.5 / V-JEPA 2 / Genie / X-Foresight），因为它与 DreamZero 争的是同一个位置：**「机器人基础模型该怎么用生成式未来预测」**。

但它给这个对比引入了一个**此前不存在的维度**，值得单独立一节：**世界模型在链路里的位置——生成条件 vs 评估后果。**

| 方法 | 世界模型的角色 | 输出流向 | 低层是否看想象内容 |
|---|---|---|---|
| DreamZero | 联合去噪未来视频与动作 | 视频=视觉计划，动作=反推控制 | **是**（同一模型内） |
| π0.7 | 生成目标图 | 当动作专家的**条件** | **是** |
| **τ0-VLA** | 预测候选子任务的终态图 | 给 value model **打分** | **否**（只看真实观测 + 子任务文本） |
| X-Foresight | 预测式世界模型接入 VLA/LDM | 条件 | 是 |

**这个维度决定了失败模式的传导路径**，是比「用不用世界模型」更有区分度的问法。放同一个成功率榜单排序会掩盖这件事——这正是 `comparisons/world-models/insights.md §1` 记过的「读之前先问输入→输出方向」的又一个实例。

**关于方向归属：不需要新建方向。** τ0-VLA 落 `world-models`，`direction: [world-models, robotics-autonomous-driving, generation-diffusion]`，与 DreamZero 同构。理由是本仓 `world-models` 已经不是「只做驾驶视频生成」，`robot-world-action-models.md` 这个对比已经把机器人 WAM 收在这里了；τ0-VLA 的世界模型是 image-editing 式的单帧后果预测，仍在这个范畴内。**如果后续机器人分层 VLA 的论文积累到 5 篇以上（π0.5 / π0.7 / Helix / Gemini Robotics 1.5 / Hi Robot 都是候选），再考虑拆出 `robot-foundation-models` 方向**，现在拆会让 `world-models` 剩下的驾驶那半边和机器人这半边都变薄。

## 7. 值得追的问题

1. **「11.0 pp」那个数字到底出自哪里。** 主页有、论文无。如果后续挂 arXiv 或更新 PDF，第一件事是去找记忆消融表。**在找到之前，本仓任何地方都不要引用这个数字。**
2. **高层代码会不会放。** Issue #1 是最直接的观察点。如果放，本篇的 `training_open_source` 可以从 `partial` 升级，且 `reproduction` 从 `partial` 变可行；如果三个月内不放，本篇的定位就固定为「一个可用的低层 VLA + 一篇不可复现的方法论文」。
3. **想象深度与 world model 保真度的关系。** 深度 $\ge 2$ 在预测图上继续预测，误差累积没有量化。Fig. 5 的饱和到底是搜索空间饱和还是想象失真饱和，这个区分对「该不该把 $D$ 调大」是决定性的。
4. **路由阈值能不能跨任务共用。** 现在逐任务标定，这是部署到未见任务的隐性成本。如果能找到一组共用阈值只掉一两个点，工程价值很大。
5. **Milk Tea 那一列的边界能不能刻画出来。** 「序列无歧义时分层是净成本」目只有一个数据点。什么样的任务属于这一类，有没有一个可以事前判断的指标（比如子任务间的观测可判定性），比再刷几个点更有意义。
6. **加盐这类「观测不可判定」步骤有多普遍。** Stir Fry 从 0/10 到 4/10 全靠解决这一个问题。如果长程家务里这类步骤占比很高，那么「显式进度记录」的价值会比 Table I 的平均值显示的更大；如果只是个别，就是个巧合优势。
7. **多机协同的量化。** 视频里两台机器人时序对得上，但论文把两个阶段当独立任务评。高层记忆是否真的在跨机调度里起作用，需要一个显式的多机实验才能说。
