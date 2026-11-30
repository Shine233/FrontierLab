---
type: method-comparison
title: "Robot World Action Models / video-diffusion robot policies 横向对比"
direction: [world-models, robotics-autonomous-driving, generation-diffusion, evaluation-benchmarks]
methods: [DreamZero, GR00T N1.x, pi_0, pi_0.5, V-JEPA 2, Genie]
status: initial-completed
updated: 2026-07-29
---

# Robot World Action Models / video-diffusion robot policies 横向对比

## 结论先行

- **DreamZero 是当前最值得优先跟进的 robot WAM 路线**：它把 pretrained video diffusion backbone 改成 joint video-action policy，并公开代码、DROID/AgiBot 权重、DROID 预处理数据和训练脚本；但 AgiBot 主训练数据未公开，完整论文级复现不可直接完成。
- **和 VLA baseline 的核心差异**：GR00T N1.x、pi_0 / pi_0.5 更偏“视觉语言输入到动作”的策略模型；DreamZero 把未来视频作为显式中间世界计划，再和动作联合去噪。
- **证据强项在真实机器人泛化**：DreamZero 论文报告 DROID unseen task 49% task progress / 22.5% success，优于 GR00T N1.6 和 pi_0.5；AgiBot unseen task 也显著高于 pretrained VLA baseline。
- **最大风险不是代码不可得，而是复现范围**：公开 DROID 分支可做 inference / fine-tune sanity check；AgiBot 500h internal data、真实机器人 rollout 环境和 GB200 低延迟路径仍难外部复刻。
- **研究判断**：如果目标是机器人策略泛化，DreamZero 应和 pi_0.5 / GR00T 一起作为策略 baseline；如果目标是世界模型机制，则应和 V-JEPA 2、Genie、X-Foresight 这类“未来预测/交互世界”路线对照。
- **新增（2026-08-04）：τ0-VLA 引入了一个此前这张表没有的区分维度 —— 世界模型是当「生成条件」还是当「评估器」**，见下面单独一节。DreamZero / π0.7 是条件式（想好一步照着走，让**执行更稳**），τ0-VLA 是评估式（动手前各演一遍再挑，让**决策更对**）。这两件事不是同一个瓶颈，放同一个成功率榜单排序会掩盖它。
- **τ0-VLA 的工程可用性要拆开看**：低层 VLA 真能跑（Apache-2.0、权重非 gated、有示例数据与 post-training recipe，短程任务上已优于 π0.5）；但**论文的全部核心贡献（TTC / beam search / 可修正记忆）零代码零权重**，Issue #1 就是问高层代码，2026-07-29 提出至今零回复。**拿它当「开源版 π0.7」是拿低层换低层，高层那半边并不存在。**

## 方法定位

| Method | 主问题 | 输入 | 输出 | 关键机制 | 当前角色 |
|---|---|---|---|---|---|
| [DreamZero](../../papers/world-models/2026-dreamzero.md) | 让 pretrained video diffusion 成为零样本机器人策略 | 视觉历史、语言指令、proprioceptive state | 未来视频帧 + action chunks | Wan video diffusion backbone、joint video-action denoising、chunk-wise AR、真实观测写回 KV cache、DreamZero-Flash | robot WAM / video-diffusion policy 主候选 |
| GR00T N1.x | 通用 humanoid / robot foundation policy | 多模态观测、语言、机器人状态 | 动作 / action tokens | VLA/action model scaling、机器人数据混合训练 | 强机器人策略 baseline；DreamZero 论文中的 DROID 对照之一 |
| pi_0 / pi_0.5 | 通用 VLA / action expert policy | 图像、语言、机器人状态 | 动作序列 | VLM/VLA backbone + action expert / diffusion action modeling | 开源生态和评测常用 baseline；DreamZero 论文中的 DROID 对照之一 |
| V-JEPA 2 | latent predictive world model for robotics | 图像/视频上下文、任务相关条件 | latent future / representation，结合控制头使用 | 自监督 latent predictive learning | 世界模型表征路线参照；不是 pixel video-action joint denoising |
| Genie / video world models | 从视频学习可交互环境动态 | 视频/动作或 latent interaction condition | 未来视频/交互世界 rollout | generative interactive world model | 世界模拟和交互预测参照；通常不直接输出真实机器人动作 |
| X-Foresight | 自动驾驶 VLA/LDM 内部预测式世界模型 | 多相机历史、指令、动作/状态 tokens | 未来动作、camera tokens、未来图像 | chunk-wise AR foresight、CLEF、TIS、diffusion renderer | 自动驾驶 future-prediction policy 参照，不是机械臂 manipulation 主线 |
| [τ0-VLA](../../papers/world-models/2026-tau0-vla.md) | 长程操作里「下一个子任务选哪个」 | 任务指令、多视角观测、可修正执行记忆 | **子任务文本**（高层）→ action chunk（低层） | world model 想象候选后果 + value model 打分 + beam search + reflective 拍板；置信度自适应路由；跨本体统一 40 维空间 | 分层 robot foundation model 主参照；**世界模型在此只做评估不做条件** |

## 世界模型放在链路的哪一环 —— 本对比新增的区分维度（2026-08-04）

前面那张表按「主问题/输入/输出」排，会把 DreamZero 和 τ0-VLA 排得很近（都用生成式未来预测、都是机器人基础模型）。但它们的生成模型**接在完全不同的位置**，而这个位置决定了失败模式怎么传导：

| 方法 | 世界模型的角色 | 预测结果流向哪里 | 低层动作生成是否看想象内容 | 失败传导路径 |
|---|---|---|---|---|
| [DreamZero](../../papers/world-models/2026-dreamzero.md) | 联合去噪未来视频与动作 | 视频=视觉计划，动作=从计划反推控制 | **是**（同一模型内联合去噪） | 视频计划错 → **动作忠实执行错误计划**（论文 Figure 16 记录） |
| π0.7（本仓未收） | 生成目标图 | 当动作专家的**条件** | **是** | 目标图失真 → 直接污染动作 |
| [τ0-VLA](../../papers/world-models/2026-tau0-vla.md) | 预测候选子任务的**终态图** | 只给 value model **打分** | **否**（低层只吃真实观测 + 子任务文本） | 想象图失真 → **只导致选错子任务**，不直接进动作 |
| [X-Foresight](../../papers/world-models/2026-x-foresight.md) | 预测式世界模型接入 VLA/LDM | 条件 | 是 | 预测偏差进入动作与渲染 |

**这个维度比「用不用世界模型」有区分度得多**，而且给出了一条可选型的规则：

- 想让**执行更稳**（动作跟随一个明确的视觉目标）→ 生成条件式（DreamZero / π0.7）。代价是**上限被生成模型的保真度锁死**，且失真直接进动作。
- 想让**决策更对**（在动手前比较几个方案）→ 评估式（τ0-VLA）。代价是要多养三个模型（proposal / value / reflective），且**深度 ≥ 2 的分支是在想象图上继续想象**，误差累积未被量化。

**「执行更稳」和「决策更对」不是同一个瓶颈**——这是 τ0-VLA 论文 §II-B 自己点明的分岔，也是本条的依据。τ0-VLA 的 Milk Tea 那一列（分层后 SR 5/10 → 5/10，progress 96.15% → 91.92%）正是「瓶颈在执行不在决策」时评估式无收益的实例。

## 开源与复现状态

| Method | GitHub / Project | 是否开源 | 是否开源训练 | 权重 | 数据 | License | 复现状态 |
|---|---|---|---|---|---|---|---|
| DreamZero | [dreamzero0/dreamzero](https://github.com/dreamzero0/dreamzero) | 是 | 是 | DreamZero-DROID / DreamZero-AgiBot public on Hugging Face | DROID preprocessed public；AgiBot internal data 未释放 | Code Apache-2.0；DROID weights CC-BY-NC-4.0；AgiBot weights Apache-2.0 | planned |
| GR00T N1.x | [NVIDIA/Isaac-GR00T](https://github.com/NVIDIA/Isaac-GR00T)（7.7k★，活跃） | 是 | 是（微调/post-training：`examples/*finetune.py` + `getting_started/finetune_new_embodiment.md`；非从零预训练） | `nvidia/GR00T-N1.5-3B` 等，HF 上**未 gated**可直接下 | 训练数据部分公开（`nvidia/PhysicalAI-Robotics-GR00T-X-Embodiment-Sim` 是仿真集，真机数据未全放） | 代码 Apache-2.0；**权重 model card 无 license 字段**，不可推定与代码同许可，商用前须向 NVIDIA 确认 | baseline-only |
| pi_0 / pi_0.5 | [Physical-Intelligence/openpi](https://github.com/Physical-Intelligence/openpi)（13k★） | 是 | 是（`scripts/train.py` JAX + `scripts/train_pytorch.py` PyTorch 双实现） | HF `lerobot/pi0_base`、`pi05_base` 等多档（pi05_base 下载量最高） | PI 内部真机数据未公开；DROID 等公开集可用 | 代码 Apache-2.0 + **单列 LICENSE_GEMMA**（backbone 含 Gemma，须另守其条款） | baseline-only |
| V-JEPA 2 | [facebookresearch/vjepa2](https://github.com/facebookresearch/vjepa2)（4.4k★，最后推送 2026-03） | 是 | 是（`app/vjepa`、`app/vjepa_2_1`、`app/vjepa_droid` 三套 + `configs/` + `main_distributed.py`） | `facebook/vjepa2-vitl-fpc64-256` 等，MIT，未 gated | 预训练用大规模公开视频；`vjepa_droid` 对接 DROID | MIT（代码与权重一致） | baseline-only（**注意**：主体不输出机器人动作，指标与 action model 不可等价比较） |
| Genie / video world models | 无官方开源实现（DeepMind Genie 系列未放代码/权重） | 否 | 否 | 未公开 | 未公开 | Unknown | **triage —— 名称指代多个不同工作**（Genie 1/2/3、Genie-Envisioner 等），引用前须先拆到具体论文与 arXiv id，否则数字无归属 |
| X-Foresight | [project](https://x-foresight-1.github.io/en/)（无公开 GitHub） | 否 | 否 | 未公开 | XPeng internal | Unknown | blocked-code-unavailable |
| τ0-VLA | [sii-research/tau-0-vla](https://github.com/sii-research/tau-0-vla)（295★，2026-07-27 推送后无更新） | **partial —— 只有低层 VLA** | partial（低层 post-training 可跑；**高层四个模型零代码**） | 仅 low-level checkpoint（HF `sii-research/tau-0-vla`，Apache-2.0，非 gated）；proposal/world/value/reflective **权重全部未发布** | 40,115h 中仅 9.25K UMI 公开；内部 23.4K（94% 为 AGIBOT G1）不可得；仓库只捆绑一个 AgiBot World Beta「Strike the gong」子集 | 代码+权重 Apache-2.0；**示例数据单列 CC BY-NC-SA 4.0**（NC 是这条链上最严约束）；backbone Qwen3.5-2B/9B 与 Step1X-Edit 需另核 | **partial —— 低层可跑，论文主结果不可复现** |

## 关键指标和证据强度

| Method | 论文/公开材料中的强证据 | 证据强度 | 主要缺口 |
|---|---|---|---|
| DreamZero | AgiBot seen task 62.2% average task progress；AgiBot unseen task 39.5%；DROID unseen task 49% task progress / 22.5% success；Flash 1-step 74% vs vanilla 1-step 52% | 高：真实机器人主表、消融和代码/权重较完整 | AgiBot internal data 未公开；真实 rollout 环境不可完全复刻；README 与脚本命名有漂移 |
| GR00T N1.x | DreamZero 论文中 DROID unseen task 对照：GR00T N1.6 31% task progress / 12.5% success | 中：作为 DreamZero 论文 baseline 有数值 | 需要回到 GR00T 原始材料核验训练数据、模型版本和开源范围 |
| pi_0.5 | DreamZero 论文中 DROID unseen task 对照：33% task progress / 7.5% success | 中：作为 DreamZero 论文 baseline 有数值 | 需要回到 pi_0.5 原始材料核验具体 checkpoint、数据和评测协议 |
| [V-JEPA 2](../../papers/vision-foundation-models/2025-vjepa2.md) | 新实验室**零样本**：grasp cup 65%、pick-and-place cup 80%（Octo 对照仅 15%）；仅用 **< 62 小时无标注机器人视频**后训练，encoder 全程冻结 | 中高：有真实机器人主表与 Octo 对照，训练代码与全套 yaml 开源（MIT） | **任务是桌面单物体原子技能**；pick-and-place **依赖人给两张子目标图**；目标只能是图像不能是语言；**相机位置需人工试出**（Figure 16 旋转误差随相机角度近似线性）。与 DreamZero 的 AgiBot / DROID 协议不同，指标不可等价比较 |
| Genie / video world models | 可交互视频世界建模思想与 DreamZero 有方法关联 | 待补 | 多数不是直接机器人 action policy，需要拆具体论文和任务 |
| X-Foresight | 自动驾驶 predictive world model 报告 collision rate 0.228% -> 0.191% | 高：原论文有规划/渲染表格 | 内部数据、代码、权重未公开；任务域和机器人 manipulation 不同 |
| [τ0-VLA](../../papers/world-models/2026-tau0-vla.md) | **控制变量的分层增益**：低层/观测/动作接口全固定，只换「整条指令」→「有界子任务」，四任务平均 SR 27.5% → 45.0%（progress 80.10% → 87.85%）。**TTC 三方对照**：Book Organization OOD next-subtask acc. Plan Once 50.0% / Best-of-N 57.5% / **TTC 74.0%**（Best-of-N 用同一套 world+value model，只差多步展开）。低层单独看 Collect Laundry 10/10（π0.5 9/10） | 高：真机、每格 10 次独立试验、控制变量干净，且 Best-of-N 这个中间对照把「递归展开后果」与「有个打分器」区分开了 | **主页有两个数字在论文里核不到**（「TTC +15–24pp」勉强可从 Fig. 4 反推，「revisable memory +11.0pp」**完全无出处**——PDF 共 6 表 5 图，实验章节只有 A–D，无记忆消融定量表）；accuracy 全依赖 **GPT-5.4** 判定，跨论文不可比；无 arXiv 编号故无版本史可查；每格仅 10 次试验，单任务 1/10 差异无统计意义 |

## 方法差异

| 维度 | DreamZero | VLA/action-policy baseline | Latent/video world model baseline |
|---|---|---|---|
| 中间表示 | 显式未来视频 + action chunks | 通常直接预测动作或 action tokens | 未来 latent/video，可不直接输出动作 |
| 训练信号 | video/action 联合 flow matching，teacher forcing | 行为克隆、action expert、diffusion/flow action modeling 等 | 自监督预测、视频生成或交互 rollout |
| 泛化来源 | pretrained video diffusion 的物理/动态先验 + 机器人动作对齐 | VLM/VLA 语义先验 + 机器人 demonstration scaling | 视频/世界动态表征，但控制闭环需另接 policy |
| 闭环执行 | 每个动作 chunk 后注入真实观测，更新 KV cache | 取决于具体 policy loop | 多数先做 rollout/representation，控制闭环需额外设计 |
| 失败模式 | 错误视频计划会被动作忠实执行 | 语义理解对但动作/接触失败，或未见任务泛化弱 | 预测可视化合理但动作不可执行，或 latent 与控制脱节 |
| 工程成本 | 高：video diffusion + 多 GPU + 机器人数据 | 中到高：取决于模型尺寸和 policy stack | 中到高：常需要额外 policy/control bridge |

## 推荐使用方式

1. **做公开可复现 robot WAM**：优先 DreamZero-DROID。先跑 inference sanity check，再做 LoRA / small-step fine-tune，不从 AgiBot 主结果开始。
2. **做机器人策略 baseline**：DreamZero 应与 GR00T N1.x、pi_0/pi_0.5、OpenVLA 类模型同表比较，维度固定为 task progress、success、训练数据公开度、动作频率和硬件需求。
3. **做世界模型机制研究**：把 DreamZero 和 V-JEPA 2、Genie、X-Foresight、X-World 分开对照，重点比较“未来预测是否直接参与动作决策”。
4. **做系统落地**：必须单独审查 license、Wan base model、DROID checkpoint 非商用限制、GPU/latency 路径和真实机器人安全边界。

## 后续待补

- [x] **V-JEPA 2 已建档**（2026-08-03）：[papers/vision-foundation-models/2025-vjepa2.md](../../papers/vision-foundation-models/2025-vjepa2.md)，448 行。开源状态复核：MIT、4424 stars、`app/vjepa` / `app/vjepa_2_1` / `app/vjepa_droid` 三套训练入口 + 全套 pretrain/cooldown yaml，**训练与推理均开源，本仓最好一档**。预训练范式侧的横向定位见 [visual-pretraining-paradigms.md](../vision-foundation-models/visual-pretraining-paradigms.md)。
- [ ] 为 GR00T N1.x、pi_0.5 分别建立单篇分析，核验开源训练、权重、license 和原始指标。
- [ ] 建立 DreamZero-DROID 复现记录：环境、checkpoint、WebSocket inference、sim/API sanity check、训练脚本最小步数。
- [ ] 把 OpenVLA、RDT、Diffusion Policy、Octo 等机器人策略 baseline 纳入同一张更完整的 robot policy 表。
- [ ] 单独做 DreamZero license audit：代码、DROID weights、AgiBot weights、DROID data、Wan base weights 的组合使用边界。

## Sources

- DreamZero paper: <https://arxiv.org/abs/2602.15922>
- DreamZero project: <https://dreamzero0.github.io/>
- DreamZero GitHub: <https://github.com/dreamzero0/dreamzero>
- DreamZero-DROID checkpoint: <https://huggingface.co/GEAR-Dreams/DreamZero-DROID>
- DreamZero-AgiBot checkpoint: <https://huggingface.co/GEAR-Dreams/DreamZero-AgiBot>
- DreamZero-DROID-Data: <https://huggingface.co/datasets/GEAR-Dreams/DreamZero-DROID-Data>
- X-Foresight paper/project: <https://arxiv.org/abs/2605.24892>, <https://x-foresight-1.github.io/en/>
