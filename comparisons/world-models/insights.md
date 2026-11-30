---
type: direction-insights
title: "World Models 方向判断沉淀"
direction: [world-models]
status: living
confidence: medium
updated: 2026-08-04
---

# World Models 方向判断沉淀

> **这个文件存什么**：跨论文成立、且不属于任何单篇的**方向性判断**。每条都指向本目录 comparison 文件里带数字的论证处，不在此重复数据。
> **不存什么**：单篇结论（`papers/world-models/<slug>.md`）、方法对照表（同目录三份 comparison）、跨方向工作方法（[`KB-MEMORY.md`](../../KB-MEMORY.md)）。
> **可信度标注**：每条末尾标「论文级对照」（同协议同表）或「机制推断」（跨论文拼接）。

## 结论先行：本方向当前最重要的六条判断

1. **「世界模型」这个词在本方向已坍缩到无法比较** —— 读任何一篇前先定位它是生成器 / 评分器 / 可控编辑器 / 内嵌推理步。
2. **除了「是什么」还要问「输出流向哪里」** —— 进动作链路（让执行更稳）还是只进打分（让决策更对）是两个不同的瓶颈，见 §8。
3. **世界模型确实帮到规划，有一次干净的量化** —— 但目前只有一篇给出了这个消融。
4. **本方向已把标注成本整体转移到通用基础模型的预训练上** —— 三篇独立同向，是 2025 年的时代特征。
5. **几何先验有显式渲染与隐式编码两种注入方式，取舍已被量化** —— 显式贵在可解释，隐式的错误会静默传播。
6. **FID/FVD 在本方向跨表跨篇一律作废** —— 同一基线在三处报出三个值。

---

## 1. 「世界模型」这个词在本方向已坍缩

Epona、World4Drive、GeoDrive 都在 2025 年前后发表、都自称「驾驶世界模型」，但要解决的问题**几乎没有交集**：

| 目标 | 方法 | 世界模型在系统里干什么 | 输入 → 输出方向 |
|---|---|---|---|
| **生成器 + 规划器** | Epona | 既画未来又出轨迹，共享一个潜表示 | 双向都做 |
| **评分器** | World4Drive | 想象 K 个意图下的未来潜表示，用特征距离选轨迹，**完全不解码像素** | 观测 → 动作 |
| **可控编辑器** | GeoDrive | 按给定轨迹渲染「那条轨迹下会看到什么」，**完全不出轨迹** | 动作 → 观测 |

X 系列又给出第四种：**X-Mind 把预测式世界模型压成 VLA 内部的一个推理步**（12 帧未来 → 96 token 的 world-model sketch）。X-World / X-Cache / X-Foresight 则是**同一链路的四个环节而非互斥 baseline**（仿真器 / 加速层 / 接入规划 / 内嵌推理）。

**推论（本方向读论文的第一动作）**：先问「输入输出方向是什么」。GeoDrive 是动作→观测，**绝不可能用来规划**；World4Drive 是观测→动作，**永远给不出可视化**。把三者放同一榜单排序没有意义。

论证：[driving-world-model-objectives.md](driving-world-model-objectives.md) 全篇（该文的立意就是解决术语坍缩）、[xpeng-x-series-world-models.md 方法定位](xpeng-x-series-world-models.md) ｜ 证据强度：**定义层面**（读各篇输入输出即可确认，非推断）

**同类隐患已撞到一次**：`Genie` 这个名字指代多个不同工作（Genie 1/2/3、Genie-Envisioner…），引用前必须先拆到具体论文与 arXiv id，否则数字无归属。这条已记为 triage。

## 2. 世界模型确实帮到规划 —— 目前唯一一次干净的量化

Epona Table 5：关掉视频预测分支、只训轨迹分支，NAVSIM **PDMS 86.2 → 78.1（−8.1）**，五个细项全跌（NC 97.9→94.5、DAC 95.1→89.7、TTC 93.8→88.1、EP 80.4→74.7）。同一模型同一数据只砍一个分支。

**这是「世界模型帮规划」这件事目前最直接的量化证据** —— 共享潜表示里由视觉预测任务塞进去的世界知识，实打实转化成了规划质量。

**一条反向证据同样重要**：World4Drive Table 3 ID 5（有意图但无世界模型）给出 **0.61 / 0.36，反而比基线 0.61 / 0.30 更差**。这排除了「多模态意图本身就够」的替代解释 —— 收益必须靠世界模型选出来才成立。

**两条合读的价值**：正向消融证明世界模型有用，反向消融证明有用的不是它的附属组件。这在本方向是罕见的双向闭合。

**但要注意 Epona 那 8.1 点的适用边界**：它是单目前视 + 从零训练 2.5B 的设定，能否迁移到多相机或微调路线未知。

论证：[driving-world-model-objectives.md §3](driving-world-model-objectives.md) ｜ 证据强度：**论文级单变量消融**（两篇各自表内，最硬的一档）

## 3. 标注成本已整体转移到通用基础模型的预训练上

Epona / World4Drive / GeoDrive **都不需要人工感知标注，都靠某个预训练大模型顶掉了标注的位置**：Metric3D v2（度量深度）/ 视频生成先验 / MonST3R + CogVideoX。

这不是巧合，是 2025 年驾驶世界模型的时代特征。两篇的规划结果坐实了它的可行性：**零感知标注也能达到甚至超过有标注方法**（Epona PDMS 86.2、World4Drive 碰撞 0.16 vs 需标注的 LAW / GenAD），且各自表内有公平对照支撑。

**推论**：本方向选型时「需要什么标注」应当作为一列硬指标写进对照表，它现在比 backbone 规模更能区分方法。相应地，**评估一篇新作时该问的是它把标注成本转移到哪个预训练模型上、那个模型的失效域是什么**（见 §4 的夜间失效）。

**GeoDrive 给出的额外证据**：冻结 CogVideoX-5B-I2V 只训 **6% 参数**、**8×A100 四天**、**nuScenes 5h 数据**（vs Vista 1740h）就能做到米级轨迹可控 —— 转移得越彻底，自己要付的训练成本越低。

论证：[driving-world-model-objectives.md](driving-world-model-objectives.md) 结论先行段 + §1 总表 + §2.1 ｜ 证据强度：**论文级**（三篇的训练设定与规划表直接读出），**「时代特征」这层归纳是本仓的**

## 4. 几何先验的两种注入方式：取舍已被量化

GeoDrive 与 World4Drive 都用一个 3D 基础模型提供几何（MonST3R vs Metric3D v2），但用法完全相反：

| | GeoDrive（显式） | World4Drive（隐式） |
|---|---|---|
| 注入形式 | 几何**渲染成图像**当生成条件 | 几何**编码成位置编码**注入特征 |
| 可解释性 | **可视化** —— 渲染图能直接看 | 不可视化 |
| 代价 | 渲染伪影（拉伸、重影、空洞） | **几何错误无法被发现** |
| 硬约束程度 | 强（只能在渲染基础上修，改不了大结构） | 弱（只是一路特征，可被忽略） |

**这是本方向一条可迁移的设计判断**：显式渲染保留可解释性但把渲染质量变成瓶颈；隐式编码更紧凑但错误会静默传播。

GeoDrive Table 4 恰好量化了显式路线的代价：去掉 dynamic editing 后 **ADE 1.62 → 3.68（差两倍多）而 FID 反而更好**（7.01 vs 7.17）—— ADE 与 FID 反向变动，干净地把「可控性」与「画质」两个维度分离开。

而 World4Drive 的**夜间失效**（L2 0.76 输 LAW 的 0.67，是 Table 4 里唯一 L2 输的条件，且夜间恰是最难场景）**可能**正是隐式几何静默出错的表现 —— 但论文没给能区分「深度估计夜间失效」与「模型变保守」的证据。**这条是明确的 unknown，也正是隐式路线的结构性问题：出了错你查不出是哪一环。**

论证：[driving-world-model-objectives.md §5](driving-world-model-objectives.md) ｜ 证据强度：取舍框架为**机制推断**，GeoDrive 的代价量化为**论文级消融**，夜间归因为 **unknown**

**另一条同源判断（X 系列）**：JointWM 走「重建先验约束生成」（4D Gaussian scene state 约束 WorldGen），X-World 走「纯视频空间可控生成」。这与上面是同一根轴在系统层面的复现 —— 显式几何锚定 vs 纯生成。两条路线在闭环中的取舍尚无对照实验。

## 5. FID/FVD 在本方向跨表跨篇一律作废

**同一基线 Vista 在三处报出三个值**：Epona 表内 FID 6.9；GeoDrive Table 1（subset）8.35；GeoDrive Table 2（fullset）6.6。三套协议互不相同。

**更要注意 GeoDrive 自己的两个表也不可跨比**：同一方法 FID **7.17 vs 4.1**。机制推断：Table 1 的 subset 按轨迹均衡采样，刻意提高转弯、变道等非直行比例；直行画面变化小、生成容易，均衡采样后难样本占比上升，所有方法 FID 都被推高。**含义：Table 1 的 subset 是更难、更能区分方法的口径，而「GeoDrive FID 4.1」这个最漂亮的数字只在 fullset 下成立。**

**同类问题在规划指标上也存在**：GenAD 在 Epona 与 World4Drive 两篇里报 **0.91 vs 0.52**，说明两篇 nuScenes 开环协议不完全相同。

**由此形成的读表规则**：
1. FID/FVD **只在同一张表内比**，跨表跨篇作废。
2. 看到「均衡采样 subset」与「fullset」并列时，**subset 通常是更难的口径**，不要只引 fullset 的漂亮数字。
3. 规划指标跨篇比较前先找共同基线锚点，锚点不一致就只信量级 —— 例如 Epona 单目 L2 1.25 vs World4Drive 6 相机 0.50，**视角数差一个量级，方法贡献与视角贡献无法分离**；PDMS 86.2 vs 85.1 差 1.1 在两套不同实现下落在噪声内。可以说的是「两篇都证明零标注可行」，**不能说的是谁的规划更好**。

论证：[driving-world-model-objectives.md §2](driving-world-model-objectives.md) ｜ 证据强度：**论文级**（三个 Vista 值直接对照）

## 6. 论文的主结果常常不是最优配置，也不总与摘要措辞一致

已撞到的实例，都值得当默认怀疑：

- **World4Drive 的最优配置没当主结果** —— Table 6 里 ResNet-50 + hidden dim **384** 给出 L2 0.49 / 碰撞 **0.10**（比主表 0.50/0.16 全面更好，碰撞好 38%）。**推断**：为严格对齐 VAD-Tiny 配置（hidden dim 256）。这属于**主动的保守，是加分而非减分**，但主表里加一行会更好。
- **限定词藏反例** —— World4Drive 正文写「consistently outperforms LAW across **almost all** environmental scenarios」，技术上没说谎（4/5 更好），但把唯一反例（夜间）藏进限定词且完全没解释。
- **「substantially improves」实为取舍** —— World4Drive Table 3 的 4→6 是**用 0.01m 的 L2 换 0.10 个百分点碰撞率**，不是全面提升。
- **GeoDrive 正文与数据两处出入** —— Waymo NVS 写「achieves lower FID & FVD compared to reconstruction-based baselines」，但 Left@3m FID **67.13 输给 StreetGS 的 63.84**；且这组比较**口径本身不对等**（零样本前馈 vs 逐场景优化重建，计算预算差几个数量级）。
- **GeoDrive Table 4 的反常论文零解释** —— `w/o dual-branch` 的 FVD **74.76 明显优于**完整模型 85.22。**推断**：该消融表注写明「微调骨干」即**解冻了 CogVideoX**，画质不再受冻结约束。**所以冻结策略本质是拿画质换可控性与训练成本，这个 trade-off 论文没明说。**
- **延迟与精度可能不是同一配置** —— Epona 的 20 Hz（MST+TrajDiT ~0.05s）与 86.2 PDMS 很可能不同采样步数，论文未交叉说明。VisDiT 10 步 ~0.3s / 100 步 ~2s 是唯一瓶颈。

**一条正面的读法示范**：Epona **FID 7.5 输 Vista 6.9**，但正确读法不是「更差」—— Vista 类方法**微调**大规模预训练的视频扩散模型，Epona 的 next-frame DiT 是 **from scratch**、只用公开 NuPlan + nuScenes 700 场景。**它以更弱的数据与初始化拿到了更好的 FVD（82.8 vs 89.4）与可持续长度（120s vs 15s）**。对世界模型来说后者才是该优先的方向。

论证：[driving-world-model-objectives.md §4](driving-world-model-objectives.md) ｜ 证据强度：**论文级**（读表与正文对照得出）

## 7. 开环指标好 ≠ 会开车；本方向的闭环表现基本是空白

**Epona 碰撞率最低（0.36）而 L2 偏高（1.25）** —— 推断它学到的是「安全、符合交通常识的行驶方式」而非「精确模仿这段录像里司机的走线」。**这两件事在开环指标下是背离的**，所以 L2 单独看会给出错误排序。

更硬的一条：**三篇全部只在开环 nuScenes 或非反应式 NAVSIM 上评测过，CARLA / Bench2Drive 这类反应式仿真的表现全部未知。** 这不是某篇的缺陷，是本方向当前的整体空白。

**推论**：本方向任何「规划更好」的结论目前都带一个未验证前提。选型上，**需要反应式闭环验证时三篇都不选**。

论证：[driving-world-model-objectives.md §4/§6/§7](driving-world-model-objectives.md) ｜ 证据强度：**论文级**（评测设定直接读出）

**同类问题在加速层也存在**：X-Cache 报 71% skip / 2.65–2.70× DiT speedup / 7-cam SSIM ≈ 0.999，但**它只对 full-compute reference 做保真度对照，不证明世界的真实性**。加速方法的正确评价标准是「与不加速的自己有多像」，这与「世界模型对不对」是两个问题。

## 8. 机器人侧：中间表示是显式视频还是 latent，决定了失败模式

robot WAM 一侧的主要分野不在架构而在中间表示：

| | 显式未来视频（DreamZero） | 直接动作（VLA：GR00T / pi_0.5） | latent 预测（V-JEPA 2） |
|---|---|---|---|
| 中间表示 | 未来视频 + action chunks | action tokens | 未来 latent，可不输出动作 |
| 泛化来源 | video diffusion 的物理/动态先验 | VLM 语义先验 + demonstration scaling | 视频世界动态表征 |
| **失败模式** | **错误的视频计划会被动作忠实执行** | 语义对但接触失败，或未见任务泛化弱 | 预测看起来合理但动作不可执行 |

**「错误计划被忠实执行」是显式路线特有的风险**，与 §4 显式几何的「渲染伪影会传下去」是同一类问题的另一面 —— 显式中间表示让错误可见，但也让错误可执行。

**证据支撑**：DreamZero DROID unseen task 49% task progress / 22.5% success，优于 GR00T N1.6（31% / 12.5%）与 pi_0.5（33% / 7.5%）。

**但这组对比有一个必须打的折**：GR00T 与 pi_0.5 的数字都来自 DreamZero 论文表内，需回到原始材料核验 checkpoint 与协议。且 **V-JEPA 2 的指标与它们不可等价比较** —— V-JEPA 2 主体不输出机器人动作，任务是桌面单物体原子技能，pick-and-place **依赖人给两张子目标图**、目标只能是图像不能是语言、**相机位置需人工试出**（旋转误差随相机角度近似线性）。它的 65%/80% 零样本成绩很强（Octo 对照仅 15%、仅用 < 62 小时无标注视频、encoder 全程冻结），但那是另一个问题设定的强。

论证：[robot-world-action-models.md 方法差异 + 关键指标](robot-world-action-models.md) ｜ 证据强度：失败模式对照为**机制推断**；各方法数字为**论文级但跨篇协议不齐**

**新增第四种形态（2026-08-04，τ0-VLA）：世界模型可以不进入动作链路，只当评估器。** 上面那张表隐含一个前提——世界模型的输出总要流向动作生成（当计划、当条件、或当 latent）。τ0-VLA 打破了这个前提：它的 world model 预测候选子任务的终态图，**只喂给 value model 打分**，低层动作生成**从不看想象图**（只吃真实观测 + 子任务文本）。

于是失败传导路径变了：**想象图失真只导致选错子任务，不直接污染动作**。这是对「错误计划被忠实执行」这个风险的一种结构性规避——代价是要多养三个模型（proposal / value / reflective），且**深度 ≥ 2 的分支是在想象图上继续想象**，误差累积论文未量化。

**由此浮现的一条更普适的问法**，应该加进读这个方向论文的清单：不只问「中间表示是什么」，还要问 **「世界模型的输出流向哪里 —— 进动作，还是只进打分」**。这两者拉开的是完全不同的取舍：

- **进动作**（DreamZero / π0.7）→ 目标是让**执行更稳**，上限被生成保真度锁死。
- **只进打分**（τ0-VLA）→ 目标是让**决策更对**，生成失真被隔离在决策环内。

**「执行更稳」和「决策更对」不是同一个瓶颈**——这是 τ0-VLA §II-B 自己点明的分岔，并且它给出了瓶颈错配时的反例：Make Milk Tea 上分层后 SR 5/10 → 5/10、progress 甚至 96.15% → 91.92%，论文的解释是两个变体都已完成 >91% 序列、剩余失败集中在**盖盖子和插吸管**这类最终接触密集操作。**序列本身无歧义、低层已能稳稳跑完时，套一层评估式规划是净成本。** 这条边界比那个 27.5% → 45.0% 的主结果更值得记。

**另一个方向上的补充**：τ0-VLA 的 Stir Fry 那一列（所有 direct execution 方法**全部 0/10**，分层后 4/10）暴露了一类此前没有被这张表覆盖的失败原因——**观测不可判定性**。论文原话是加盐「causes little visible change, so the current observation alone cannot reliably reveal whether this step has already been completed」，于是策略在「反复加盐」与「完全跳过」之间失败。**这不是控制精度问题，再强的动作专家也解不了**，只能靠显式的进度记录绕开。读到「某任务所有 VLA 都是 0」时，先问是不是这一类。

论证：[robot-world-action-models.md「世界模型放在链路的哪一环」](robot-world-action-models.md) ｜ 证据强度：链路位置的分类为**机制推断**（各篇自述可交叉验证）；Milk Tea 与 Stir Fry 两条边界为 **τ0-VLA 内部控制变量对照（论文级，但每格仅 10 次真机试验，且 accuracy 侧依赖 GPT-5.4 判定）**

## 9. 开源与许可：本方向可复现的只有少数几篇

**可动手的**：
- **Epona** —— MIT + `scripts/train_deepspeed.py` + 两套 config + 训练数据全公开（NuPlan + nuScenes）。三篇驾驶线里唯一能真正跑通完整世界模型的。
- **World4Drive** —— Apache-2.0 + `docs/train_eval.md`。**但 clone 时分支是 `master` 不是 `main`**，且仓库从 VAD 改造未完全改名（文档仍写「Train VAD with 8 GPUs」、引用 `projects/configs/VAD/VAD_base.py`）。另：Metric3D v2 giant 在**推理时也不可省**
- **V-JEPA 2** —— MIT（代码与权重一致）、三套训练入口 + 全套 yaml，**本仓最好一档**。

**不可动手的**：
- **GeoDrive 是空壳** —— 5 KB / 1 blob，两个 TODO（inference code、checkpoints）均未勾选，最后 push 2025-06-08 停滞近 14 个月，**无 LICENSE**（= 保留全部权利）。
- **X 系列四篇 + JointWM 全部 blocked** —— 无公开 GitHub、无权重、内部数据、license Unknown。当前只适合方法跟踪与设计借鉴。

**许可证的两个坑**（都是 `spdx_id` 看不出来的）：
- **GR00T N1.x**：代码 Apache-2.0，但**权重 model card 无 license 字段** —— 不可推定与代码同许可，商用前须向 NVIDIA 确认。
- **pi_0 / pi_0.5**：代码 Apache-2.0 + **单列 `LICENSE_GEMMA`**（backbone 含 Gemma，须另守其条款）。
- **DreamZero**：代码 Apache-2.0，但 **DROID weights 是 CC-BY-NC-4.0**（AgiBot weights 才是 Apache-2.0）—— 同一仓库两档许可。

**一条比「未开源」更需要标注的状态**：DreamZero 代码权重齐全，但 **AgiBot 500h internal data 未公开** → **论文级复现不可完成**，只能做 DROID 分支的 inference / fine-tune sanity check。这与「代码不存在」是不同的障碍，要分开记。

**又一种新形态（2026-08-04，τ0-VLA）：开源的是配角，缺的是全部核心贡献。** 这比上面 DreamZero 那条更需要警惕，因为**从仓库外观完全看不出来**：295 star、Apache-2.0、158 个文件、有 `trainer/train.py`（25KB）+ `trainer.py`（65KB）+ DeepSpeed 四套配置 + 完整 data pipeline + 部署 server + open-loop eval + 捆绑示例数据，任何一项开源度检查都会给高分。

但在完整文件树上检索 `world` / `value` / `reflect` / `search` / `high` / `plan` / `memory` / `ttc` / `critic` / `hier`，**全部无对应实现**（唯一命中 `world` 的是数据集名 `example_agibot_world_gong` 和 `WORLD_SIZE` 环境变量）。开源的只有**低层 VLA**；论文的全部核心贡献——TTC、beam search、四个高层模型、可修正记忆的数据构造——**一行代码都没有**，四个高层模型的权重也全部未发布。

**HF 侧是明说的**（"Those high-level components are described in the paper and are not part of this checkpoint"），**GitHub README 侧没有同等清晰的声明**——它写「official implementation of τ0-VLA」，Overview 段完整描述了高层 TTC 机制，然后 Repository layout 里只有低层。Issue #1 标题就是「where is high level policy code」，2026-07-29 提出，截至 2026-08-04 **零回复**（其余三个 issue 同样无回复）。

**由此得到一条应加进核实流程的动作**：`insights.md §8`（vision-foundation-models 侧记的「查文件树，双向都不信 README」）在这里要再推一步——**不只查文件树是否比 README 更乐观/更悲观，还要逐一核对「论文的每个命名组件在树里有没有落点」**。方法是把论文方法节的模块名当关键词直接检索文件树；缺哪个，那部分主张就是不可验证的。**这比读 README 的 TODO 清单可靠，因为 TODO 清单可以整条不写。**

**顺带一条许可提醒**：τ0-VLA 代码与权重 Apache-2.0，但捆绑的 `example_data/` **单列 CC BY-NC-SA 4.0**（衍生自 AgiBot World Beta）。**NC 是这条链上最严的约束**——只要流程里用了这份示例数据，商用就受限。这是本方向第四次撞到「同一仓库内多档许可」（前三次：GR00T 权重无 license 字段、pi_0 单列 LICENSE_GEMMA、DreamZero 两档权重许可）。

核实手法见 skill [`open-source-tracking`](../../.claude/skills/open-source-tracking/SKILL.md)。

## 10. 谱系断裂：本方向已知的承重节点缺口

按「缺它则已入库论文的数字无锚点」排序：

- **P0 —— Vista**。它是本方向被引最多的基线，**在三处各报一套数字**（6.9 / 8.35 / 6.6）。补齐它能把 §5 的「完全不可比」升级为「有共同锚点的可比」，收益最大。
- **P1 —— CogVideoX**（GeoDrive 的冻结骨干，6% 参数训练这条经济性主张的前提）、**LAW**（World4Drive 夜间失效对照的另一方，且**其数字全部由 World4Drive 作者自行复现、backbone 还不同**，双重折扣）、**DiffusionDrive**（PDMS 88.1 仍领先 World4Drive 三点，但 camera+lidar）、**DrivingWorld**、**StreetGaussians**（GeoDrive 的 Waymo NVS 对照方）。
- **P1（新增，2026-08-04）—— π0.5 升到 P1，且新增 π0.7**。理由变了：原先只是「机器人侧常用 baseline」，现在它是 **τ0-VLA 全部三个主结果的参照系**（Table I 里 22.5% vs 27.5% vs 45.0%、Table II 里 Collect Laundry 9/10 vs 10/10 都以它为对照）。**π0.7 更关键**——它是 τ0-VLA 自己点明的最近对照方，是 §8 那条「世界模型进动作还是只进打分」区分维度的另一极；且中文社区正在把 τ0-VLA 当作「开源版 π0.7」使用，**这个说法只在低层成立**，需要一篇 π0.7 条目才能把差异钉清楚。π0.7 无代码无权重，只能做论文级分析。
- **P2 —— GR00T N1.x** 单篇（需核验开源范围、权重许可与原始指标）；**OpenVLA / RDT / Diffusion Policy / Octo** 纳入统一 robot policy 表；**Waymo World Model / GAIA-2 / MagicDrive-V2 / Genesis** 纳入驾驶线表。
- **P2（新增）—— τ0-WM / LWD**（同一团队的前两篇）。τ0-VLA 的 value + reflective 这套「生成式裁判」不是凭空出现的，罗剑岚团队三个月三篇是一条连续线（LWD 把评价从人打分变成模型打分 → τ0-WM 把评价搬到世界模型的推理阶段 → τ0-VLA 把裁判搬进分层高层）。**补齐这两篇才能判断「推理阶段评估」这条主线是逐步收敛还是各做各的**。注意这条线索目前来自二手中文解读，两篇的 arXiv 编号与开源状态**均未核实**，建档前必须先核。

**另有一件已定的待办**：把「驾驶世界模型的三种目标」这条分类沉淀到 `learning/world-models.md`，作为读这个方向论文前的前置认知 —— 它是 §1 的直接产物。

## 11. 优先级最高的自建实验

1. **跑 Epona Table 5 消融** —— 关掉视频预测分支只训轨迹分支，验证 PDMS 是否真从 86.2 掉到 78.1。MIT + 训练脚本 + 数据全公开，是本方向**唯一能独立验证核心主张**的条目，也是 §2 那条判断的唯一支点。
2. **跑 Epona 的 Chain-of-Forward 开关对照**（Fig. 8）—— 实现只是式 (7) 一行，40 帧自回归算力可承受。要验的是「差距从 0.76 **单调扩大**到 6.62」这个趋势是否稳健 —— **单调性本身就是机制正确的证据，比单点差值更可信**。
3. **World4Drive 补 Table 6 那行主表** —— 用 hidden dim 384 重跑，确认 0.49/0.10 成立（§6）。顺带回答「保守对齐 VAD-Tiny」这个推断对不对。
4. **World4Drive 夜间失效归因** —— 单独换掉 Metric3D v2 的夜间深度输入（或注入 GT 深度），区分「深度估计失效」与「模型变保守」，回答 §4 留下的 unknown。

## Sources

本文件不引一手论文，所有数字与论证均在以下 comparison 文件内：

- [driving-world-model-objectives.md](driving-world-model-objectives.md) —— §1/§2/§3/§4/§5/§6/§7/§11 的论证处（学术侧驾驶线的目标分野）
- [xpeng-x-series-world-models.md](xpeng-x-series-world-models.md) —— §1/§4/§7/§9 的论证处（工业线系统链路）
- [robot-world-action-models.md](robot-world-action-models.md) —— §8/§9 的论证处（机器人侧）
- 跨方向的工作方法在 [`KB-MEMORY.md`](../../KB-MEMORY.md)
