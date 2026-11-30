---
type: paper-analysis
title: 'OmniNWM: Omniscient Driving Navigation World Models'
short_name: OmniNWM
year: 2025
venue: 'ECCV 2026'
arxiv: https://arxiv.org/abs/2510.18313
paper_url: https://arxiv.org/html/2510.18313
code: https://github.com/Ma-Zhuang/OmniNWM
github: https://github.com/Ma-Zhuang/OmniNWM
open_source: true
license: Apache-2.0
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- world-models
method_family: [driving-world-model, video-diffusion, vision-language-action]
tasks: [panoramic-video-generation, trajectory-control, semantic-occupancy, closed-loop-evaluation]
datasets: [nuScenes, nuScenes-Occupancy, nuPlan]
metrics: [FID, FVD, TransErr, RotErr, IoU, mIoU]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Shanghai Jiao Tong University, Ningbo Institute of Digital Twin, Eastern Institute of Technology, PhiGent, National University of Singapore, Tsinghua University, Wuhan University]
key_idea: '联合生成全景视觉状态，以归一化 Plücker 射线控制并用三维占用提供闭环奖励。'
supersedes: []
builds_on: []
prerequisites: [basics-deep-learning#vit, basics-deep-learning#training-paradigms]
updated: '2026-11-30'
---

# OmniNWM: Omniscient Driving Navigation World Models

> 本文以 arXiv v6（2026-06-29）为准；2025 是首发年份，会议名称据官方仓库 README。

## 前置知识

- [Vision Transformer](../../learning/basics-deep-learning.md#vit)：理解 PDiT 对时空 token 的联合注意力。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：理解伪标签监督、预训练和分阶段微调。
- Plücker 射线、流匹配与语义占用尚无对应基础笔记；关键定义见下文。

## 结论先行

- 将 RGB、语义、度量深度联合生成后提升为 3D 语义占用，并以占用奖励连接规划器与模拟器；占用并非直接由扩散模型生成（§3.1）。
- 在相机射线的参考系中表达轨迹；nuScenes 表 3 平移误差由未归一化的 9.75 m 降到 1.18 m，但这并不证明对任意相机系统严格不变。
- 结构化噪声训练缓解自回归漂移：表 6 的 201 帧 FVD 从纯自回归 386.72 降至 25.22，均为论文报告。
- 官方发布代码和多组件权重；生成器训练入口与 VLA 训练材料可见，完整占用训练与联合优化配方未验证，权重许可未明确。

## 1. 这篇论文解决什么问题？

- 问题：真实驾驶需要同时预测环境、依据动作生成反事实未来，并评价规划策略；只生成 RGB 难以直接计算几何安全代价。
- 输入：历史多相机图像及标定、轨迹或规划动作；输出未来多视角 RGB、语义、度量深度、3D 语义占用及轨迹奖励。
- 目标是驾驶场景的长时序模拟、轨迹控制与策略评测；不是证明真实道路安全。

## 2. 方法概览

- 数据流：轨迹和相机标定 → 归一化射线条件 → 联合视频生成 → 3D 占用和奖励；多模态状态 → 规划器 → 下一段轨迹，形成闭环。

### 2.1 架构解析

![OmniNWM 架构](../../assets/world-models/2025-omninwm/figure-2.png)

图：arXiv 2510.18313v6，*OmniNWM: Omniscient Driving Navigation World Models*，Figure 2，状态、动作、奖励与规划闭环。

1. **联合状态生成**：预训练 3D VAE 分别压缩 RGB、调色板编码的语义和深度，通道拼接为联合时空 latent；PDiT 统一去噪。解码后语义颜色以最近邻映射到类别。
2. **动作编码**：轨迹、相机位姿与内参构造逐像素 Plücker 射线，变换到参考相机坐标；射线图下采样、切块后与 latent token 联合处理。
3. **占用提升**：图像特征与生成深度、语义融合成体素特征，经 3D 网络与分类头输出占用；论文描述 EfficientNet-B7 U-Net，仓库实现与配置须单独核对。
4. **规划和奖励**：Tri-MMI 融合 RGB、深度、语义，OmniNWM-VLA 输出含航向角的轨迹；占用网格衡量障碍、可行驶区域及速度，轨迹反馈至生成器。

![轨迹奖励](../../assets/world-models/2025-omninwm/figure-3.png)

图：arXiv 2510.18313v6，*OmniNWM: Omniscient Driving Navigation World Models*，Figure 3，生成占用上的候选轨迹平均奖励。

### 2.2 核心原理

- 联合 latent 中同时优化语义和几何，模型有机会利用跨模态关联；像素对齐是设计目标，不等于数学上保证预测正确。
- 射线将相机光学参数、像素和运动转成空间几何条件，减轻直接使用原始外参的训练域依赖；论文 §3.2 的分布界依赖其假设，不能推成对所有相机域的无条件泛化。
- 训练时对历史上下文注入时间与视角方向的噪声，模拟推理时的历史误差，减少训练和闭环输入分布差距；论文提出局部收缩解释和经验检验，非全局稳定性证明。
- 与只预测像素的视频模型相比，深度与语义支持占用和可解释代价；与直接使用重体素条件的生成方法相比，输入动作是射线图，输出占用仍依赖另一个学习模块。

### 2.3 关键公式解析

**射线（§3.2，式 2、3、6）**：对相机 $k$ 和像素 $(u,v)$，

$$\hat d^{(k)}_{u,v}=\frac{R_kK_k^{-1}[u,v,1]^T}{\|R_kK_k^{-1}[u,v,1]^T\|_2},\quad \hat p^{(k)}_{u,v}=(o^{(k\to0)}\times\hat d^{(k\to0)}_{u,v},\hat d^{(k\to0)}_{u,v}).$$

$K\_k$ 为内参， $R\_k$ 为论文的旋转矩阵， $o^{(k\to0)}$ 和 $\hat d^{(k\to0)}$ 分别是变换到初始参考视角的光心和单位射线；叉积是 Plücker 力矩。论文式 4–5 规定了参考系变换，需注意其旋转约定；式 3 单位化方向，式 4–6 并未单独给出平移尺度除法，不能凭此宣称严格尺度不变。

**奖励（§3.1，式 1）**：

$$\widehat R=1+(R_{col}+R_{bd}+R_{vel})/N_{reward}.$$

其中 $R\_{col}=-0.5 I\_{col}|v|$ 为碰撞惩罚， $R\_{bd}=-0.3 I\_{non-drivable}$ 为越界惩罚， $R\_{vel}=-0.2\tanh(|v-v\_{target}|)I\_v$ 为速度偏差惩罚； $N\_{reward}$ 为归一化量，指标函数表示对应条件成立。论文未充分定义该归一化及指标边界。

**结构化上下文噪声（§3.3，式 8）**：

$$\tilde z^{(t,v)}=z^{(t,v)}+\alpha^{(t)}\epsilon_{temp}+\beta^{(v)}\epsilon_{spat}.$$

$z^{(t,v)}$ 是第 $t$ 帧、第 $v$ 视角的历史 latent；独立标准高斯噪声 $\epsilon_{temp},\epsilon_{spat}$ 分别对应时间漂移与跨视角不一致， $\alpha^{(t)},\beta^{(v)}$ 控制扰动强度。

**生成器流匹配损失（附录 F，式 11）**：

$$\mathcal L_{PDiT}=\mathbb E_{t,X_0,X_1}\left[\left\|f_\theta(X_t,t,C)-(X_1-X_0)\right\|^2\right].$$

$X\_0,X\_1$ 是噪声与数据端点， $X\_t$ 为插值 latent， $t$ 为流时间， $C$ 是射线与参考帧条件， $f\_\theta$ 回归两端间速度；该式用于训练生成器而非占用奖励。

### 2.4 训练与推理细节

- 数据：nuScenes 和 nuScenes-Occupancy；论文未给出本文实际使用的片段总数。语义由 DDRNet 伪标注，训练涉及 Cityscapes、Mapillary Vistas、Waymo Open、Woodscape、BDD100k；深度由 LiDAR 投影、MVS 和深度补全构造（附录 E），不等同逐像素人工真值。
- PDiT 三阶段（§4.1、附录 H）：单视角 17 帧、224×400 训练 10k iterations；六视角与多模态 3k；17/33 帧及 224×400 或 448×800 再训 3k。48 张 A800、batch 48、AdamW 学习率 1e-4、weight decay 0.01；训练总时长和显存未报告。
- VLA 基于 3B Qwen-2.5-VL，12 Hz，预测位置和航向角 token，因果语言模型损失；Tri-MMI 是融合模块。占用训练损失由深度 BCE、体素语义交叉熵、几何 affinity 和类别平衡交叉熵组成，权重具体数值未披露（附录 F、H）。
- 训练次序为预训练生成器与占用模块、再微调规划器、最后联合微调；论文未提供足够细节以保证各阶段完整复现。推理先以历史帧和轨迹条件生成，形成占用、奖励及新轨迹，再逐帧或逐片段自回归；论文展示 321 帧，但未给端到端速度。

## 3. 关键贡献

1. 将全景多模态视频、显式占用及轨迹奖励接入同一闭环。
2. 将参考坐标中的逐像素射线用于动作控制，配合跨相机零样本评测。
3. 在训练上下文中模拟时间与视角误差，并比较不同 rollout 长度。

## 4. 实验与证据

| 维度 | 原文证据 |
|---|---|
| 数据 | nuScenes validation、nuScenes-Occupancy；nuPlan 零样本验证 |
| 视频 | 17 帧、224×400，FID/FVD；表 2 |
| 控制 | COLMAP 恢复相机位姿、Sim(3) 对齐，150 个验证场景；表 3 |
| 几何 | 占用 IoU/mIoU，深度对投影 LiDAR 的 Abs Rel 等；表 4、5 |
| 泛化 | nuPlan 17 帧、未微调；表 7；内部数据仅给定性示例 |
| 消融 | 射线归一化、上下文扰动、占用输入；表 3、6、8 |

### 4.1 效果与性能解析

- 表 2：nuScenes 视频 FID/FVD 为 **5.45/23.63**；DiST-4D 为 7.40/25.55，Epona 为 7.50/82.80。模型输入条件不同，表中汇集多种方法，不能据此断言完全同计算预算。
- 表 3：归一化前后 RotErr 1.71→0.16 rad、TransErr 9.75→1.18 m；轨迹先经 Sim(3) 对齐，指标不是未对齐绝对定位误差。部分基线被适配微调。
- 表 4、5：占用 IoU/mIoU 33.3/19.8；深度 Abs Rel 0.23。占用基线含相机、LiDAR 等不同输入，不应直接理解为相同输入的公平排序。
- 表 6：201 帧 FVD，纯自回归 386.72、普通 scheduled sampling 178.65、结构化 forcing 25.22；长序列稳定性收益明显，但仍依赖论文评测设置。
- 表 7：nuPlan 零样本 FVD 79.24、TransErr 1.65 m；DiST-4D 分别为 118.60、7.12 m。内部数据和不同 rig 的结论主要来自可视化，不是全域安全保证。
- §4.3：占用奖励与真值占用、LiDAR+box 参考奖励的平均 Pearson 相关系数分别为 0.96、0.94；相关性不等同于碰撞率校准或真实策略安全。参数量仅 VLA 的 3B 有报告，整体吞吐、显存及训练耗时未知。

## 5. 局限与风险

- **原文边界**：nuPlan 定量迁移、内部数据和多 rig 可视化覆盖的场景有限；训练和标注仍依赖 nuScenes 等数据（§4、附录 E）。
- **推断**：生成深度、语义或占用错误可能同时污染后续奖励与规划，奖励与生成世界共享误差，可能高估安全性；相关性验证并未排除闭环偏差。
- 结构化扰动与局部收缩的论述不是极端天气、罕见交通参与者和任意时长的稳定性保证。
- 代码与论文的奖励计算并不完全一致；数据、基础模型和权重各自的授权须独立核验，不能用代码 Apache 许可替代。

## 方法谱系

论文以 Open-Sora 风格流匹配视频生成和 Qwen-VL 规划为基础，但仓库内没有已确认对应的谱系节点，因此不虚构 `builds_on` 或 `supersedes`。

## 6. 与相似方法对比

相关方向比较见 [驾驶世界模型的目标差异](../../comparisons/world-models/driving-world-model-objectives.md)；本篇未修改该对比。

| 方法 | 输入 → 输出与监督 | 任务和限制 |
|---|---|---|
| OmniNWM | 历史多相机、轨迹与标定 → RGB/语义/深度/占用、奖励；依赖伪语义与补全深度 | 生成、占用评分与规划闭环；生成偏差可能影响奖励 |
| [Epona](2025-epona.md) | 前视图像和动作 → 未来视频与轨迹；视频及动作监督 | 生成与规划共享建模；无本文这套全景语义占用内生奖励 |
| [GeoDrive](2025-geodrive.md) | 参考观测、轨迹及显式几何 → 指定路径视频；几何与视频监督 | 强调可控场景编辑；不直接提供本文的占用奖励规划闭环 |

任务、训练集、条件信息和评估口径不同，不跨表比较分数。

## 7. 复现判断

- 官方仓库：https://github.com/Ma-Zhuang/OmniNWM ，检查 commit `8e2333ee0dfb7be7a477e51a97e644bf7ec53039`；完整 git 文件树 490 个已跟踪文件。仓库 README 与根 `LICENSE` 标示 Apache-2.0；内含第三方代码及其独立许可。
- 文件树逐组件核验：`omninwm/models/mmdit/model.py` 是生成骨干；`datasets/datasets.py` 构造 Plücker 射线；`tools/train.py`、`configs/train/stage_{1,2,3}.py` 提供生成器分阶段训练；`models/occupancy/` 含占用网络和损失；`models/OmniNWM-VLA/tri_modal_qwen/` 含融合实现及训练材料；`utils/inference.py` 含奖励与闭环相关代码。
- **训练 partial**：可见生成器训练入口与 VLA 专属训练脚本，但尚未找到与论文完整匹配的占用训练入口、最终联合优化配方及全部评测脚本；不能仅以第三方 LLaMA-Factory 通用训练代码认定完整复现。
- **重要差异**：`utils/inference.py` 的 `calculate_rewards` 使用指数型碰撞分数等，和论文式 1 的线性惩罚定义不同；`configs/inference/infer_with_occ_vla.py` 默认 `calculate_reward = False`。未经运行，不能声称论文奖励或数字可复现。
- 官方权重：https://huggingface.co/Arlolo0/OmniNWM ，已核到 `ckpt/dit` 分片、`ckpt/occ/occ.pth`、VLA 基座及 adapter，以及训练/验证 pickle；权重仓库无明确模型卡许可，权重许可 **unknown**。另需 Open-Sora-v2 等基础权重及其许可。
- README 给出 nuScenes、12Hz 深度和语义数据下载位置；原始 nuScenes 需另行取得。论文报告 48 A800 训练；README 推理命令为 8 GPU，并要求手工修改 transformers 版本检查。模型和数据没有实际下载或运行，成本与指标复现均未验证。

## 8. 后续动作

- [ ] 决定是否投入多 GPU 资源，核对生成占用奖励的代码与论文差异并实测闭环。

## 来源与核验记录

- 论文及图表：https://arxiv.org/html/2510.18313v6 ，§3–4、附录 E–H；预印本 https://arxiv.org/abs/2510.18313 。
- 官方项目：https://arlo0o.github.io/OmniNWM/ ；代码及文件树：https://github.com/Ma-Zhuang/OmniNWM/tree/8e2333ee0dfb7be7a477e51a97e644bf7ec53039 。
- 权重与数据清单：https://huggingface.co/Arlolo0/OmniNWM/tree/main ；开源状态核查 2026-11-30。论文页面链接的展示文字与实际项目页地址不同，仓库以项目页 Code 链接为准。
