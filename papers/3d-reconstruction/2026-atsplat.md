---
type: paper-analysis
title: 'ATSplat: Compact Feed-forward 3D Gaussian Splatting with Adaptive Token Expansion'
short_name: ATSplat
year: 2026
venue: ''
arxiv: https://arxiv.org/abs/2607.20417
paper_url: https://arxiv.org/html/2607.20417
code: ''
github: ''
open_source: false
license: ''
training_open_source: false
oss_last_checked: '2026-11-30'
direction:
- 3d-reconstruction
method_family: [feed-forward-3dgs, adaptive-tokens]
tasks: [novel-view-synthesis, 3d-reconstruction]
datasets: [RealEstate10K, DL3DV]
metrics: [PSNR, SSIM, LPIPS]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Yonsei University, National University of Singapore]
key_idea: '从粗深度初始化三维锚点，以渲染误差监督不确定度并自适应扩展 token，生成紧凑高斯场景。'
supersedes: []
builds_on: [2023-3dgs]
prerequisites: [basics-3d-geometry#camera-model, basics-deep-learning#vit]
updated: '2026-11-30'
---

# ATSplat: Compact Feed-forward 3D Gaussian Splatting with Adaptive Token Expansion

> 基于 arXiv v2 原文分析；论文指标均为作者报告，未独立复现。

## 前置知识

- [相机模型](../../learning/basics-3d-geometry.md#camera-model)：用已知相机射线和深度反投影三维锚点。
- [Vision Transformer](../../learning/basics-deep-learning.md#vit)：理解多视图 patch 编码、全局自注意力及跨注意力解码。
- 三维高斯光栅化及 alpha 合成是本文另一必需概念，基础笔记暂无专节；参见 [3DGS](2023-3dgs.md)。

## 结论先行

- 已知相机的多视图图像先形成粗深度三维锚点，再预测相对位置自由的局部高斯；不再将所有高斯中心绑定输入像素射线（§4）。
- 自适应 token 扩展以训练时渲染误差监督的分数选择困难区域，推理无需中间渲染或反向传播（§5）。
- RealEstate10K 双视图为 28.46 dB、23K 高斯；iLRM 为 28.65 dB、131K，因此紧凑但并非各指标最优（表 1）。
- DL3DV 六视图为 27.28 dB、120K 高斯，DepthSplat 为 24.19 dB、688K；固定比例只改变场景内分配，默认总预算仍依赖输入规格（表 2、附录 A.3）。
- 官方项目页的 Code 和 Models 均标 soon，尚无可核验的官方训练实现或模型权重；GitHub 搜索接口限流，不能断言互联网上不存在任何代码。

## 1. 这篇论文解决什么问题？

- 输入：多张静态场景图像及已知相机内外参；输出：可由高斯光栅化器从新视角渲染的三维高斯集合。
- 目标是减少像素对齐预测在简单区域的冗余，同时为复杂区域增加表示能力；侧重新视角合成而非直接监督的几何重建。
- 每场景一次网络前向，不做传统 3DGS 的逐场景优化；精度和效率依据指定数据集及视角数衡量。

## 2. 方法概览

粗尺度多视图编码 → 深度反投影与邻域聚合 → 逐块选择和扩展锚点 token → 交叉注意力读取细尺度图像 → 局部高斯解码与渲染（§4–6）。

### 2.1 架构解析

![ATSplat 整体架构与自适应扩展](../../assets/3d-reconstruction/2026-atsplat/figure-2.png)

图：arXiv 2607.20417v2，*ATSplat: Compact Feed-forward 3D Gaussian Splatting with Adaptive Token Expansion*，Figure 2。

1. **粗图像分支**：冻结 DINOv2-B 提取 patch 特征，注入 Plücker 射线编码；12 层多视图全局自注意力交流视图信息。
2. **锚点初始化**：两层 MLP 从每个粗 patch 预测深度，沿对应相机射线反投影得到三维坐标，配对特征并以 PointNet 风格的 kNN 聚合注入局部几何上下文。
3. **细图像分支**：轻量逐视图编码器提取更细网格特征，融合射线与上采样的粗编码上下文，供解码器查询。
4. **图像到三维解码**：四个 block 对锚点做图像跨注意力、自注意力和前馈变换；除首块外均使用 ATE。每次选高不确定度锚点，线性投影生成子 token，保留父坐标并继续细化。
5. **高斯头**：每个最终 token 解码 16 个高斯的相对中心、旋转、尺度、透明度和球谐系数；相对偏移允许子 token 在父锚点周围形成不同空间分布。

### 2.2 核心原理

- 三个归纳偏置分别对应传统 3DGS 的稀疏初始化、自由位置和自适应密度控制，但均在网络前向内实现；并非真的执行梯度驱动的逐场景增密。
- 高不确定度分数由中间高斯渲染误差提供二维监督；训练时合成不确定度图与 D-SSIM 误差图对齐，推理时只使用预测分数。误差是代理信号，不等同经过校准的概率不确定度。
- 相比 iLRM 均匀降低输出网格分辨率，ATE 在有限 token 中偏向细节困难区域；相比 pixelSplat 的射线上深度，锚点偏移可离开初始射线。不同方案仍需依赖相机及训练分布。
- 图 3 以解码高斯中心均值展示子 token 的位置分化；锚点本身在扩展时没有移动（§7.4）。

![扩展 token 行为](../../assets/3d-reconstruction/2026-atsplat/figure-3.png)

图：arXiv 2607.20417v2，*ATSplat: Compact Feed-forward 3D Gaussian Splatting with Adaptive Token Expansion*，Figure 3。

### 2.3 关键公式解析

**1. 几何锚点与高斯中心（原文式 3、5）**

$$
\mathbf p_i=\mathbf o_{v_i}+\hat d_i\mathbf r_{v_i}(\mathbf x_i),\qquad
\boldsymbol\mu_{i,k}=\mathbf p_i+\Delta\boldsymbol\mu_{i,k}.
$$

- $i$ 是 patch/锚点， $v\_i$ 为其视角， $\mathbf x\_i$ 为图像位置； $\mathbf o$ 是相机中心， $\mathbf r$ 是射线方向， $\hat d\_i$ 是预测深度。
- $\mathbf p\_i$ 是三维锚点， $k$ 是局部高斯编号， $\Delta\boldsymbol\mu\_{i,k}$ 是网络预测的三维偏移， $\boldsymbol\mu\_{i,k}$ 是最终高斯中心。深度只用于初始化，偏移使中心不受射线限制。

**2. 选择与扩展（原文式 6、7）**

$$
u_i=g_\phi(\mathbf f_i),\qquad
[\Delta\mathbf f_{i,1},\ldots,\Delta\mathbf f_{i,M}]=W\mathbf f_i,\qquad
\mathbf f_{i,m}=\mathbf f_i+\Delta\mathbf f_{i,m}.
$$

- $\mathbf f\_i$ 为锚点特征， $g\_\phi$ 是不确定度 MLP， $u\_i$ 是其分数；每层选最高的比例 $\rho\_l$ 。
- $W$ 是扩展投影， $M$ 是子 token 数， $\Delta\mathbf f_{i,m}$ 为第 $m$ 个残差；子 token 共用父锚点位置，未选 token 直接保留。

**3. 误差监督与训练目标（原文式 8–10）**

$$
\mathcal L_{\rm unc}^{(l)}=\left\|\hat U^{(l)}-\operatorname{sg}(U^{(l)})\right\|_1,\qquad
\mathcal L=\mathcal L_{\rm render}+\sum_l\left(\lambda_{\rm int}\mathcal L_{\rm interm}^{(l)}+\lambda_{\rm unc}\mathcal L_{\rm unc}^{(l)}\right).
$$

- $l$ 是解码块； $\hat U$ 是 token 分数附着高斯后 alpha 合成的预测图， $U$ 是中间渲染与真值的 D-SSIM 误差图； $\operatorname{sg}$ 截断梯度，论文说明该损失只更新不确定度头。
- $\mathcal L\_{\rm render}$ 是最终 MSE 加 0.5 倍感知损失； $\mathcal L\_{\rm interm}$ 是中间渲染损失，感知项换成 D-SSIM；两个系数分别为 0.5 和 0.1。

**4. 固定比例预算（附录式 11）**

$$
N_{\rm final}=N_{\rm init}\prod_{l=1}^{L_{\rm ATE}}\left[1+\rho_l(M-1)\right],\qquad G=K N_{\rm final}.
$$

- $N\_{\rm init}$ / $N\_{\rm final}$ 是初始/最终 token 数， $L\_{\rm ATE}$ 是扩展层数， $K$ 是每 token 的高斯数， $G$ 为总高斯数。
- 该式体现固定比例时总量取决于输入及预设比例；位置选择自适应不意味着总预算自动随场景复杂度变化。

### 2.4 训练与推理细节

- **结构**：特征维度 768；粗/细分支 patch 大小分别为 14/8；四个解码块中前两块各一层、后两块各两层跨注意力模块。主设置三次选择比例为 0.5、0.5、0.25，扩展倍数 2，每锚点输出 16 个高斯（§7.1、附录 A.2）。
- **训练数据**：采用 RealEstate10K 与 DL3DV 既有预处理和划分，正文未给本方法实际训练场景数与具体迭代步数，不能从数据集名推算。
- **阶段及资源**：先用 4 张 RTX 4090 在 RealEstate10K 双视图训练约两天；再用 4 张 H200 在 DL3DV 六视图训练两天；高分辨率以 10 输入视图、8 张 H200 微调不到两天。高分辨率评测使用 12 视图，训练与测试视图数不同。
- **优化**：PyTorch BF16、AdamW，权重衰减 0.05，初始学习率 $2\times10^{-4}$ ，warm-up 后余弦衰减；总 batch 分别报告为 RealEstate10K 32、DL3DV 64。精确 warm-up 步数和各阶段样本数未公开（附录 A.1）。
- **推理**：相机序列以平均位姿归一化；编码、预测深度与锚点、逐块扩展、生成高斯，最后在目标视角光栅化。高分辨率实验中首个 ATE 的选择比例改为 0.8，粗分支输入下采样（§7.3）。

## 3. 关键贡献

1. 将数据条件化的粗三维锚点与可自由偏移的局部高斯结合，避免从零直接回归绝对坐标的困难。
2. 设计由渲染误差监督的 token 选择与可学习扩展，在前馈解码过程中给困难区域分配更多计算和表示。
3. 在两类数据与不同视角数下评估质量、高斯数和耗时，并分析锚点、扩展选择、预算与跨域泛化。

## 4. 实验与证据

| 维度 | 作者实验及协议 |
|---|---|
| 数据 | RealEstate10K 室内视频；DL3DV 室内外场景，沿用既有预处理和划分。 |
| 输入 | RealEstate10K 双视图；DL3DV 常规 2/4/6 视图，高分辨率 12 视图、100 帧基线。 |
| 指标 | PSNR、SSIM、LPIPS；高斯数和推理时间；默认 RTX 3090，例外另注。 |
| 对照 | pixelSplat、MVSplat、DepthSplat、iLRM 等；高分辨率还包括逐场景优化 3DGS 和 Mip-Splatting。 |
| 消融 | 三维锚点设计、选择策略、是否扩展、阈值动态预算、每 token 高斯数。 |
| 评测 | 相同协议优先引用既有结果，否则运行可获得的公开 checkpoint；不同训练/权重配置须留意。 |

### 4.1 效果与性能解析

| 设置与出处 | 方法 | PSNR / SSIM / LPIPS | 高斯数 | 推理时间 |
|---|---|---|---|---|
| RE10K，2 视图，256×256，表 1 | ATSplat | 28.46 / 0.894 / 0.118 | 23K | 0.022 s |
| 同上 | iLRM | 28.65 / 0.900 / 0.110 | 131K | 0.025 s |
| DL3DV，6 视图，256×448，表 2 | ATSplat | 27.28 / 0.868 / 0.138 | 120K | 未列 |
| 同上 | DepthSplat | 24.19 / 0.823 / 0.147 | 688K | 未列 |
| DL3DV，12 视图，512×960，表 3 | ATSplat | 24.85 / 0.794 / 0.241 | 311K | 0.677 s |
| 同上 | iLRM | 24.35 / 0.781 / 0.256 | 1474K | 0.700 s |

- 表 1 中 ATSplat 的 23K 比 131K 少约 5.7 倍，但 PSNR 比 iLRM 低 0.19 dB；不能概括为所有基准都最优。
- 表 2 的 DL3DV 六视图相较 DepthSplat 多 3.09 dB 且高斯少约 5.7 倍；与同表 iLRM 的 25.60 dB、172K 比，也更高且更紧凑。六视图 iLRM 数字为论文给定的有限公开条件，非各视图设置均可比较。
- 表 3 的 DepthSplat 使用 A6000 测时，因默认设备显存不足；其 checkpoint 为 448×768 训练版本，不应与 RTX 3090 时间当成同硬件比较。表中逐场景优化使用稀疏 SfM 初始化、30K 次迭代，超过 10 分钟；输入和优化方式与前馈方法不同。
- 作者在 Figure 1 报告 311K 高斯时 1136 FPS 渲染；这是渲染帧率，不是重建吞吐量；其硬件及测时细节在该图注中未说明。表 3 的 0.677 秒是重建耗时。
- 表 4：锚点加偏移 28.46 dB，射线深度 27.35，直接回归绝对坐标 20.87。表 5：不确定度选择 28.46，随机 27.97，最远点 27.98，不扩展 27.02；选择策略间同高斯预算，不扩展不属于同预算比较。
- 附录表 12：把固定比例改成阈值无需重训，平均高斯数从固定 23K 变为 13K、19K 或 39K，质量分别 27.90、28.35、28.64 dB；阈值是质量与资源权衡，不保证每场景更少。
- 附录表 13 中每 token 高斯数从 16 增至 64，PSNR 从 28.46 增至 28.73，但数量从 23K 增至 92K，边际收益递减。峰值显存、参数量及统一硬件渲染配置未完整报告。

## 5. 局限与风险

- **原文承认**（§8）：目前只扩展不剪枝；更大场景、更多输入与更高分辨率的可扩展性，以及无位姿输入，都留待后续研究。
- **机制推断**：误差监督主要指向渲染困难区域，不能直接保证几何精度、可见性以外的结构正确或不确定度统计校准。
- **工程风险**：输入位姿误差、弱纹理、遮挡与动态物体会影响深度锚点及图像一致性；论文未给出这些扰动的系统鲁棒性评测。
- **成本风险**：多视图全局注意力与扩展 token 增长会消耗计算和显存，尚不能外推到长序列或大范围建图。
- **许可**：论文文本标 CC BY 4.0，不等于代码和权重许可；后两者未知。数据使用受各数据集自身条款约束。

## 方法谱系

基于 [3D Gaussian Splatting](2023-3dgs.md) 的可渲染高斯表示与自适应密度控制思想；并非逐场景优化算法的直接实现或替换。iLRM 是对照，不声称本方法直接建立在其代码之上。

## 6. 与相似方法对比

| 方法 | 输入与输出 | 监督 / 任务 | 关键区别及限制 |
|---|---|---|---|
| ATSplat | 已知相机多视图 → 自适应锚点解码的高斯 | 渲染监督；前馈新视角合成 | 困难区域扩展；依赖位姿，默认预算固定。 |
| [iLRM](2025-ilrm.md) | 已知相机多视图 → 低分辨率 viewpoint token 解码高斯 | 渲染监督；前馈新视角合成 | 迭代读取图像并均匀降低输出分辨率；缺少本文误差引导的 token 扩展。 |
| [3DGS](2023-3dgs.md) | 多视图和相机及初始化点 → 逐场景优化高斯 | 多视图图像重建损失；新视角合成 | 有实际优化梯度、增密和剪枝；每场景耗时显著，非单次前馈。 |
| DepthSplat（原文 §2.2、表 2） | 已知相机多视图 → 像素对齐高斯 | 结合多视图深度先验进行新视角合成 | 密集射线对齐产生更多高斯；具体数据预处理和 checkpoint 影响公平比较。 |

相关背景见 [场景表示范式对比](../../comparisons/3d-reconstruction/scene-representation-paradigms.md)；该已有对比并非 ATSplat 专项评测。本表不跨任务排名。

## 7. 复现判断

- **官方入口**：https://join16.github.io/page-atsplat/ ，2026-11-30 检查时 Code 和 Models 均为禁用的 soon 链接；正文、摘要缓存未提供官方代码库。
- **代码与训练**：目前未发现可确认的官方仓库，故无法取得完整文件树、commit，也无法逐项核验锚点、ATE、渲染监督或训练脚本；frontmatter 的 false 表示官方实现未确认公开，不是全球零代码的断言。
- **检索限制**：GitHub 仓库搜索 API 返回 rate limit exceeded，未获得有效搜索列表。项目页内其他 GitHub 链接属于网站模板，不能当成 ATSplat 实现。
- **权重和许可**：项目页模型入口未发布；训练 checkpoint、代码许可证、权重许可证和其下载路径均未知，论文 CC BY 4.0 不可代替它们。
- **数据**：论文指向 RealEstate10K 与 DL3DV，但没有随论文提供本方法完整数据清单、预处理代码或实际训练样本数；访问和许可须另行核对。
- **复现成本**：论文训练用 4×4090、4×H200 及 8×H200 的多阶段流程；缺代码、权重及完整 recipe，当前无法可靠复现论文训练或验证数字。未进行实验。

## 8. 后续动作

- [ ] 是否等待官方发布训练实现和 checkpoint 后，优先复核 RE10K 双视图固定预算与阈值预算的质量、显存和端到端耗时？
- [ ] 目标应用若提供相机位姿，是否以真实数据评估位姿误差、低重叠和动态物体对渲染与几何的影响？

## 来源与核验记录

- 论文 v2 正文、公式、图与表：https://arxiv.org/html/2607.20417v2 ，重点 §3–7、附录 A–C，表 1–5、12–13。
- 元信息与版本：https://arxiv.org/abs/2607.20417 ；本文使用的本地全文缓存为 `/tmp/frontierlab-sources/2607.20417/html.html` 和 `text.txt`。
- 官方项目与资源状态：https://join16.github.io/page-atsplat/ （检查于 2026-11-30）。
- GitHub 搜索接口：https://api.github.com/search/repositories?q=ATSplat （检查时触发 API 限流；无法依据搜索结果推断零仓库）。
