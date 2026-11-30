---
type: paper-analysis
title: 'FutureSightDrive: Thinking Visually with Spatio-Temporal CoT for Autonomous
  Driving'
short_name: FutureSightDrive
year: 2025
venue: NeurIPS 2025
arxiv: https://arxiv.org/abs/2505.17685
paper_url: https://arxiv.org/html/2505.17685
code: https://github.com/MIV-XJTU/FSDrive
github: https://github.com/MIV-XJTU/FSDrive
open_source: true
license: unknown
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- world-models
method_family: [autoregressive-world-model, visual-chain-of-thought, vision-language-action]
tasks: [trajectory-planning, future-frame-generation, visual-question-answering]
datasets: [nuScenes, NAVSIM, DriveLM, OmniDrive-nuScenes]
metrics: [L2, collision-rate, PDMS, FID, DriveLM-GVQA]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Xi'an Jiaotong University, Amap Alibaba Group, DAMO Academy Alibaba Group]
key_idea: 使用包含未来场景、车道线和三维框的统一视觉思维链引导自回归轨迹规划。
supersedes: []
builds_on: []
prerequisites: [basics-deep-learning#attention, basics-deep-learning#training-paradigms]
updated: '2026-11-30'
---

# FutureSightDrive: Thinking Visually with Spatio-Temporal CoT for Autonomous Driving

> 论文现标题为 FutureSightDrive，文中方法和官方仓库仍称 FSDrive；不是两个不同方法。

## 前置知识

- [注意力与 Transformer](../../learning/basics-deep-learning.md#attention)：理解多模态上下文中的自回归 token 预测。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：区分无标注未来帧预测与标注驱动的渐进预训练和监督微调。

## 结论先行

- FSDrive 把未来前视画面、车道线和 3D 框合为一张视觉中间推理图，再基于当前观测和该图输出轨迹；这不是完整多视角视频模拟器（§3.3）。
- 图像理解仍使用预训练多模态模型的连续视觉特征；图像生成则扩展词表预测离散 MoVQGAN token，避免把所有视觉输入都替换成离散码（§3.2）。
- nuScenes 上 Qwen2-VL-2B 无 ego 状态、UniAD 口径平均 L2 为 0.96 m、碰撞率 0.40%；NAVSIM navtest PDMS 为 85.1（表 1、2）。
- 官方仓库公开训练入口，但其提供的数据构造脚本未展示论文全部渐进监督和 VQA 数据生成；未找到官方 FSDrive 权重或项目根许可证，完整复现仍有缺口。

## 1. 这篇论文解决什么问题？

文本思维链把密集的空间与运动信息压成符号描述，可能遗漏车距、车道边界与未来运动关系。作者希望令视觉语言行动模型先预测与驾驶有关的未来视觉状态，再规划路径，而非只把文本解释接在感知和规划之间。论文将这一过程描述为世界模型与逆动力学模型的组合；这里的“物理约束”是由训练目标引入的先验，并非硬性物理可行性证明。

## 2. 方法概览

一个共享的多模态自回归模型处理语义理解、未来图像生成与轨迹生成。预训练用分步生成引导结构学习，规划微调时压缩为单张统一未来图，减少中间生成步骤。

### 2.1 架构解析

![FSDrive 架构](../../assets/world-models/2025-futuresightdrive/figure-2.png)

图：arXiv 2505.17685，FutureSightDrive，图 2：预训练和规划数据流。

1. **输入**：当前环视图像经原多模态模型视觉编码器，指令、可选导航命令和自车状态进入语言上下文。
2. **理解支路**：使用连续视觉特征完成驾驶场景 VQA；主干保留原预训练权重及结构。
3. **生成支路**：扩展语言词表以容纳图像码本，依次预测视觉 token；MoVQGAN 解码器可还原像素。
4. **渐进预训练**：预测未来车道分隔线，再预测未来 3D 目标框，最后以这些结构为上下文预测未来帧。
5. **规划**：预测将未来背景、车道线和框叠合的前视图 token；随后结合当前图像、条件和该视觉思维链预测鸟瞰坐标航点。

![思维链比较](../../assets/world-models/2025-futuresightdrive/figure-1.png)

图：arXiv 2505.17685，FutureSightDrive，图 1：文本、图文和时空视觉思维链的表示差异。

### 2.2 核心原理

车道线提供静态可行驶区域线索，目标框提供动态参与者线索，未来纹理则承载时间演化。统一叠加图使几何提示与场景处于同一视觉坐标系，避免文本描述与视觉内容再次对齐。论文认为这种表征改善碰撞风险识别；表 6 支持该实验条件下的相关性，不证明每个中间元素都具有独立因果效果。

与仅以 VQ-VAE 离散 token 作为视觉输入的生成语言模型不同，本方法保留视觉理解编码器并仅为输出扩展码本；与使用单一未来原始帧的视觉 CoT 相比，论文在预训练时加入车道和框结构，微调时再将其叠入单帧。车道和框来自标注数据，因此整套渐进训练并非纯无标注。

### 2.3 关键公式解析

**视觉 token 的语言模型损失（原文式 2）**：

$$
\mathcal L_{\rm img}=-\sum_{i=1}^{hw}\log P_\theta(q_i\mid q_{<i}).
$$

其中 $q\_i$ 是按栅格顺序排列的第 $i$ 个离散视觉码， $q\_{<i}$ 是前缀， $h,w$ 是编码网格尺寸， $\theta$ 是模型参数。条件图像和指令在原式中省略；不是额外的显式物理损失。

**渐进生成（原文式 5，统一乘积下标）**：

$$
P(Q_f\mid Q_l,Q_d)=\prod_{i=1}^{hw}P_\theta(q_i\mid q_{<i},Q_l,Q_d).
$$

 $Q\_l$、 $Q\_d$ 分别是未来车道线和 3D 框的视觉 token 序列， $Q\_f$ 是未来帧 token；原文乘积下标写作 $t$ 而条件使用 $i$，这里仅统一为 $i$。实际还有输入图像和指令作为上下文。该式表达软条件生成，不保证满足物理定律。

**轨迹生成（原文式 6）**：

$$
P(W_t\mid I_t,Q_{CoT},C)=\prod_{i=1}^{n}P_\theta(w_i\mid w_{<i},I_t,Q_{CoT},C).
$$

 $I\_t$ 为当前多视角图像， $Q\_{CoT}$ 为预测的统一未来视觉序列， $C=opt(T\_{com},T\_{ego})$ 为可选导航和自车状态， $w\_i=(x\_i,y\_i)$ 是未来 BEV 航点， $W\_t$ 是全部 $n$ 个航点。原文把该条件规划称为逆动力学，实际并未证明模型能恢复唯一真实动力学。

### 2.4 训练与推理细节

- **数据**：nuScenes 为 1,000 个约 20 秒场景；论文列训练 28,130、验证 6,019、无标注 193,082 样本。预训练图像来自 nuScenes，VQA 来自 OmniDrive-nuScenes；监督微调用 nuScenes 规划与 DriveLM GVQA。具体混合比例、去重策略及全部划分细节未完整报告。
- **阶段一**：Qwen2-VL-2B 初始化，冻结编码器、全量训练语言模型；共同训练 VQA、未来帧、未来车道与 3D 框、带中间步骤的未来帧生成。论文报 32 epochs；公开 `configs/pretrain.yaml` 的学习率为 5e-4。
- **阶段二**：12 epochs、8 张 RTX A6000、学习率 1e-4；论文写 batch size 16。公开配置则写每设备 batch 16、梯度累积 2，若使用 8 卡有效全局 batch 通常为 256，不能假定与论文的 16 是同一口径。
- **损失**：原文明确使用 next-token prediction；视觉 token 自回归负对数似然见式 2。论文没有报告完整多任务损失加权比例，不应补造。
- **推理**：输入当前图像及任务提示，生成未来前视视觉 token，利用生成结果继续输出航点；需要可视化时由 MoVQGAN 解码。官方构造脚本将未来时间写为 0.5 秒，但论文主文未据此声明所有实验预测时距均相同。
- **未报告**：完整训练耗时、推理 FPS、端到端延迟、显存和所有超参数；2B 是所用语言模型量级，不能当成全系统精确参数量。

## 3. 关键贡献

1. 以叠加未来图作为规划可见的视觉中间变量，结合时间演化与显式空间提示。
2. 在既有多模态语言模型上扩词表，联合理解、未来帧生成和结构先验，避免从头训练整个多模态模型。
3. 对轨迹、图像生成和驾驶问答分别评测，并比较不同思维链与预训练任务组合。

## 4. 实验与证据

原文 §4 分别给出 nuScenes 轨迹、NAVSIM navtest、未来帧 FID、DriveLM 问答和三组消融。以下均为论文报告，未在本仓运行复现。

### 4.1 效果与性能解析

| 场景与口径 | 论文报告 | 解读 |
|---|---|---|
| nuScenes，Qwen2-VL-2B，无 ego，ST-P3 口径 | 平均 L2 0.53 m；碰撞率 0.17% | 表 1；论文正文同段误写 0.19%，表中 0.19% 属于 LLaVA 无 ego 行。 |
| nuScenes，同模型同输入，UniAD 口径 | 平均 L2 0.96 m；碰撞率 0.40% | 每时刻独立计算；不能与 ST-P3 先对历史时刻求平均的结果混比。 |
| nuScenes，Qwen2-VL-2B，有 ego，UniAD 口径 | 0.45 m；0.16% | 与无 ego 差异明显，跨方法必须匹配输入。 |
| NAVSIM navtest，相机输入 | PDMS 85.1，LAW 84.6 | 表 2；论文称伪闭环评测，不等于真实道路闭环部署。 |
| nuScenes 未来图 | 128×192，FID 10.1 | 表 3；Doe-1 的 15.9 对应 384×672，分辨率和训练设置不同，不可视为严格同条件优势。 |
| DriveLM GVQA | 最终分数 0.57，OmniDrive 0.56 | 表 4；是场景问答指标，不是规划安全指标。 |

表 5（UniAD、无 ego）：无预训练的平均 L2 / 碰撞为 1.22 m / 0.67%，仅未来帧预训练为 1.02 m / 0.60%，所有列出的任务合用为 0.98 m / 0.58%。表 6：无 CoT 为 0.98 m / 0.58%，文本 CoT 为 0.97 m / 0.53%，时空 CoT 为 0.96 m / 0.40%；碰撞相对下降约 31%，L2 变化较小。表 7：约 200k 样本时渐进生成将 FID 从 12.7 降到 10.1；这说明该实验配置下有效，不证明真实驾驶安全性。

![CoT 定性结果](../../assets/world-models/2025-futuresightdrive/figure-3.png)

图：arXiv 2505.17685，FutureSightDrive，图 3：红色预测轨迹、绿色真值；错误指令的例子使用正确指令生成 CoT，却以错误指令规划，不能据此断言错误指令下全链路鲁棒。

## 5. 局限与风险

- **原文承认**：仅生成前视未来帧；生成图像质量仍受训练数据与统一训练范式限制。
- **评测边界**：nuScenes 是离线指标，NAVSIM 是伪闭环；均不能替代真实车流中的闭环安全验证。论文未给可核验延迟，因此无法确认实时运行。
- **推断**：低分辨率与离散码可能抹掉远处小目标；错误或幻觉车道/框也可能误导规划，现有表格不能排除。
- **复现风险**：公开脚本与论文渐进标注训练、叠加式 CoT 之间存在可见缺口，且 checkpoint、项目代码许可证未核实到公开文件。

## 方法谱系

建立在 Qwen2-VL、MoVQGAN 的公开模型和视觉量化思路之上；论文也讨论 OmniDrive、Doe-1、VLIPP。当前仓库没有核实为这些直接前作的对应谱系 slug，故 `builds_on` 保持空，不把相似方向误记为直接继承。

## 6. 与相似方法对比

| 方法 | 输入与输出 | 监督与任务 | 与本方法的关键边界 |
|---|---|---|---|
| [Epona](2025-epona.md) | 当前视觉与动作条件，生成未来画面并规划 | 视频及轨迹训练；生成与规划共享表示 | 视频生成与规划双目标；FSDrive 使用带车道/框的单张视觉 CoT，不等同于长时视频生成。 |
| [World4Drive](2025-world4drive.md) | 观测与候选意图，输出候选轨迹评分/选择 | 潜空间未来表示用于规划 | 不解码未来像素；FSDrive 输出可视未来帧和轨迹。 |
| [GeoDrive](2025-geodrive.md) | 观测及指定轨迹，输出受控未来视频 | 视频生成与几何条件 | 轨迹是输入而非规划输出，任务方向不同。 |

方向定位见已有[驾驶世界模型目标对比](../../comparisons/world-models/driving-world-model-objectives.md)。各方法协议、数据、输入及目标不同，不作跨任务分数排名。

## 7. 复现判断

截至 2026-11-30，官方仓库 `main` commit `7e95702d0bc8a8a6e87a9cad8595d8423a61f1ee` 的递归树未截断；已检查 README、全部路径及具体实现：

| 组件 | 实际公开内容 | 判断 |
|---|---|---|
| 主干与训练 | `LLaMA-Factory/`、`configs/pretrain.yaml`、`configs/sft.yaml`，README 给出两阶段命令 | 有训练框架、全参配置与执行入口。 |
| 图像编码与解码 | `MoVQGAN/pretrain_data.py`、`MoVQGAN/sft_data.py`、`MoVQGAN/movqgan/models/vqgan.py`、`MoVQGAN/vis.py` | 可提取未来帧码及可视化，使用第三方 270M MoVQGAN 权重。 |
| 数据与 CoT | `create_data/pretrain_data.py` 生成前视未来帧任务；`create_data/sft_data.py` 拼接未来帧码和轨迹 | 已检脚本未找到车道线/3D 框渲染与渐进任务构造，也未展示论文的 VQA 混合；不能视为完整论文 recipe。 |
| 预测与评估 | `LLaMA-Factory/scripts/vllm_infer.py`、`tools/match.py`、`tools/evaluation/metric_uniad.py` 和 `metric_stp3.py` | 存在推理、结果匹配与两套规划指标代码；未实际执行。 |
| 数据与权重 | README 指向 nuScenes 和缓存数据；MoVQGAN 指向第三方权重 | 未发现官方 FSDrive 训练后 checkpoint；Hugging Face 的 `FSDrive/FSDrive` 仅有 README 和属性文件，不能确认其与作者关系，也不含权重。 |
| 许可 | 项目根目录无 LICENSE，GitHub API 显示 license null；嵌入的 `LLaMA-Factory/LICENSE` 仅覆盖其自身 | FSDrive 项目代码许可 unknown；FSDrive 权重未找到，其许可亦 unknown。第三方依赖与数据各有独立条款。 |

`training_open_source: partial` 指存在实际训练代码与配置，但完整论文流程尚不能从公开脚本确认；`reproduction: none` 表示没有执行训练或评测。公开仓库不是完整训练可复现的充分证据。

## 8. 后续动作

- [ ] 在补齐车道/框叠加及对应训练数据后，按两套指标重跑并比较是否达到表 1、5、6。
- [ ] 测量端到端生成加规划延迟，并检查远距离小目标、幻觉框和错误导航指令下的闭环表现。

## 来源与核验记录

- 论文 v3（2025-11-11），§3–4、图 1–3、表 1–7：https://arxiv.org/html/2505.17685v3
- 官方实现、README 与代码树：https://github.com/MIV-XJTU/FSDrive/tree/7e95702d0bc8a8a6e87a9cad8595d8423a61f1ee
- 完整递归树：https://api.github.com/repos/MIV-XJTU/FSDrive/git/trees/7e95702d0bc8a8a6e87a9cad8595d8423a61f1ee?recursive=1
- 官方仓库列出 NeurIPS 2025 spotlight；项目与论文均沿用 FSDrive 方法名。
- 待核实来源边界：https://huggingface.co/FSDrive/FSDrive 及 https://huggingface.co/ai-forever/MoVQGAN 。检查日期 2026-11-30；模型页面存在不等于作者 checkpoint 存在。
