---
type: paper-analysis
title: 'GeoStereo: A Unified Stereo Geometry Estimation Framework for Disparity and
  Surface Normal'
short_name: GeoStereo
year: 2026
venue: ''
arxiv: https://arxiv.org/abs/2607.24024
paper_url: https://arxiv.org/html/2607.24024
code: https://github.com/qz-wei/GeoStereo
github: https://github.com/qz-wei/GeoStereo
open_source: true
license: '代码仓库无顶层许可；权重卡标注 Apache-2.0，组件许可需另核'
training_open_source: partial
oss_last_checked: '2026-11-30'
direction:
- image-matching
method_family: [stereo-matching, diffusion]
tasks: [stereo-disparity, surface-normal-estimation]
datasets: [Hypersim, DREDS, KITTI, ScanNet, NYUv2, IRS, iBims-1, DIODE]
metrics: [EPE, D1, normal-angular-error]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Beijing Institute of Technology, BAAI, Wuhan University, Beihang University, INSAIT, Tsinghua University]
key_idea: '以双目视差构造法线先验和右图对齐条件，结合扩散模型预测表面法线。'
supersedes: []
builds_on: []
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#epipolar-geometry]
updated: '2026-11-30'
---

# GeoStereo: A Unified Stereo Geometry Estimation Framework for Disparity and Surface Normal

> 论文 v2 与公开代码在联合训练细节上存在重要差异，见 §7。

## 前置知识

- [相机模型](../../learning/basics-3d-geometry.md#camera-model)：理解视差、深度与相机坐标。
- [对极几何](../../learning/basics-3d-geometry.md#epipolar-geometry)：校正双目将匹配约束到同一行。

## 结论先行

- 输入是已校正双目，输出左视角稠密视差和表面法线；已知相机参数时可恢复度量点云，非无姿态通用匹配。
- 双目视差产生法线先验和对齐右图，两者为扩散法线估计提供几何与外观条件（论文 §3，图 3）。
- 论文表 1：零样本 Hypersim EPE 0.3979，对照 FoundationStereo 为 0.4618；表 2 的 ScanNet 平均法线误差为 14.21°，Marigold 为 15.10°。
- 论文提出双分支联合优化；检查到的公开训练脚本冻结双目分支，不能据此声称完整复现论文训练。

## 1. 这篇论文解决什么问题？

校正双目在弱纹理、透明及反射区域存在歧义；法线估计也会受单图深度歧义影响。输入左右图，输出参考左图坐标下视差及法线；视差是像素位移，不是度量深度。论文关注零样本双目和法线泛化，不估计任意两图相对位姿。

## 2. 方法概览

先用 FoundationStereo 风格网络估计视差，再由视差生成粗法线与右图到左图的重采样条件，以扩散网络输出法线。论文训练时通过这两条可微路径把法线监督传给双目分支；推理时并无描述为法线直接更新视差的反馈迭代。

### 2.1 架构解析

![GeoStereo 网络结构](../../assets/image-matching/2026-geostereo/figure-3.png)

图源：arXiv 2607.24024v2，GeoStereo，Figure 3。

1. 权重共享编码器提取左右特征，构建并聚合混合代价体，soft argmin 得初始视差，再由 ConvGRU 更新得到最终视差。
2. 论文图 3 和 §3.3–3.4 用初始视差分别构造粗法线及对齐到左图的右图；前者提供结构约束，后者提供补充外观。
3. 公开实现 `GeoStereo_pipeline.py` 实际使用 FoundationStereo 的 `disp_pred` 构造条件；`warp_controlnetvae.py`、`normal_controlnetvae.py` 提供两个条件分支，U-Net 与 VAE 预测、解码法线。代码选用哪个中间视差与论文表述需进一步对齐。

### 2.2 核心原理

视差诱导的局部几何缩小法线解空间；对齐避免未校正的右图内容与左视角像素错位。相比 FoundationStereo 只直接输出双目视差，本方法加入生成式法线分支；相比单目法线网络，它使用第二视角，但也依赖双目校正与有效视差。论文 §3 的训练反馈是可微条件上的梯度，不等于推理时扩散模型逐步优化视差。

![双目几何输出示例](../../assets/image-matching/2026-geostereo/figure-1.jpg)

图源：arXiv 2607.24024v2，GeoStereo，Figure 1；为定性案例，不是架构图。

### 2.3 关键公式解析

论文 §3.3，式 (9)–(11)：

$$\bar D=\operatorname{clip}(D_{init}/d_{max},\epsilon,1),\quad Z=-\log\bar D,\quad P=(xZ,yZ,Z)^T.$$

其中 $D\_{init}$ 为初始视差， $d\_{max}$ 为最大视差， $\epsilon$ 防止数值异常， $(x,y)$ 是归一化图像坐标。 $Z$ 是论文构造的相对深度式代理，**不是**由焦距和基线计算的真实度量深度。

$$N_{init}=\frac{t_x\times t_y}{\lVert t_x\times t_y\rVert_2}.$$

 $t_x,t_y$ 是平滑后的点图沿水平、竖直方向的中心差分切向量；归一化叉积得到粗法线，再按论文约定统一朝向。

论文式 (12)： $I\_{r\to l}(u,v)=I\_r(u-D\_{init}(u,v),v)$ 。 $I\_r$ 为右图， $(u,v)$ 为左图坐标，以双线性采样获取对齐右图；遮挡或越界处不保证提供有效对应。

论文式 (13)–(14)： $\mathcal L=\mathcal L\_{disp}+\lambda\_{norm}\mathbb E\lVert x\_0-\mu\_\zeta^{x\_0}(x\_t,t,N\_{init},f\_\chi(I\_{r\to l}))\rVert\_2^2$ 。其中 $x\_0$ 是真值法线的干净 latent， $x\_t$ 是加噪 latent， $t$ 为扩散时间， $\mu\_\zeta^{x\_0}$ 预测干净 latent， $f\_\chi$ 编码右图条件， $\lambda\_{norm}$ 平衡损失； $\mathcal L\_{disp}$ 是初始与最终视差的加权 L1。具体权重论文未给出。

### 2.4 训练与推理细节

- 论文 §4.1–4.2：视差训练约 150 万对，包含 FSD、SceneFlow、IRS 等及自采数据；法线训练超过 60 万对，包括 Hypersim、IRS、Structured3D 等及新渲染的 200 场景、6 万图。自采及新渲染数据下载地址未找到。
- 视差分支从 FoundationStereo 初始化，AdamW 初始学习率 $2\times10^{-5}$ ，80% 训练进度后降为 0.1 倍；4 张 H20，总 batch 16。法线分支基于 Stable Diffusion v2.1，AdamW 固定 $10^{-5}$ ，4 张 H20，总 batch 32。总训练步数、联合阶段配置和损失权重在论文中未明确。
- 论文称先分别训练再联合训练；公开 `train_GeoStereo.py` 则冻结 FoundationStereo、VAE 和文本编码器，训练 U-Net 和两个 ControlNet，固定时间步 999，包含 latent MSE 及可选法线余弦损失。两者不能视为同一训练配方。
- 推理输入已校正图对，先计算视差和两路条件，再由法线模型输出法线；代码 `infer.py` 保存的视差 PNG 是按分位数着色的可视化，Python 输出对象才暴露原始视差张量。

## 3. 关键贡献

1. 把双目对应与法线估计组织为统一框架，分别输出视差和法线。
2. 用视差到法线初始化和右图对齐提供两类互补条件。
3. 论文提出双任务联合优化，并用跨数据集评估和消融检验组件。

## 4. 实验与证据

| 项目 | 论文证据 |
|---|---|
| 双目 | 表 1：Hypersim、DREDS、KITTI、ScanNet、NYUv2；EPE 和 D1 |
| 法线 | 表 2：iBims-1、NYUv2、DIODE、ScanNet；平均/中位角误差与角度阈值准确率 |
| 对照 | FoundationStereo、S2M2、Monster；DSINE、StableNormal、Marigold |
| 消融 | 表 3–5：架构、右图对齐与视差法线初始化 |
| 定性 | 图 1、5：室内、反射等场景；不能替代困难区域量化 |

### 4.1 效果与性能解析

- 表 1：Hypersim EPE 0.3979、D1 1.64%，FoundationStereo 为 0.4618、1.93%；KITTI EPE 0.8642 对 0.8679，差距很小。S2M2 在 ScanNet EPE 1.0559 优于 GeoStereo 的 1.0655，因此不应说所有数据集均第一。
- 表 2：ScanNet 平均角误差 GeoStereo 14.21°、Marigold 15.10°；iBims-1 GeoStereo 17.00°，高于 Marigold 的 16.26°，不是每个指标都最优。法线基线多为单目，而本文使用双目，属于不同输入条件。
- 表 4：IRS 上右图对齐的平均角误差 18.63°，直接右图 19.57°；表 5 的 IRS 消融中加 D2N 后 EPE 由 1.18 降至 1.11，法线平均误差由 19.02° 降至 17.56°。这些是各自实验设置的结果，不能与表 1 的不同模型配置混成一次实验。
- 表 3 中扩散并行变体的 IRS EPE 1.1091、法线平均 17.56°，但其法线中位数 13.45° 高于并行前馈变体的 12.55°，收益并非每一项一致。
- 同表数字是论文报告的零样本结果；Hypersim 同时出现在论文训练数据列表，需核对具体 split，不能仅凭数据集名称断言场景不重叠。论文未给可核实的延迟、显存或参数量；结论明确承认扩散分支增加成本。

## 5. 局限与风险

- 论文承认扩散法线分支带来额外计算；未量化实际部署延迟。
- 推断：错误视差、遮挡与反射导致对齐错误，可能同时污染两路条件；伪深度生成的法线先验并非标定相机下严格度量法线。
- 工程上依赖双目校正、已知内参与基线才能得到度量深度；论文和仓库训练差异及数据路径阻碍精确复现。
- 仓库无顶层许可证，且 `GeoStereo/core/utils/utils.py` 含 NVIDIA 限制性版权声明；模型卡的 Apache-2.0 标签不能自动覆盖代码和第三方组件。

## 方法谱系

论文以 FoundationStereo 初始化双目分支，法线分支基于 Stable Diffusion v2.1；当前仓库没有已核实的对应论文 slug，因此不虚构谱系链接。

## 6. 与相似方法对比

| 方法 | 输入与输出 | 监督和限制 | 适用场景 |
|---|---|---|---|
| GeoStereo | 已校正双目 → 左图视差、法线 | 视差及法线监督；需要双目，非任意姿态匹配 | 已标定双目感知、几何与法线联合输出 |
| [RoMa](2024-roma.md) | 一般图像对 → 稠密对应和置信度 | 对应监督；不直接输出双目法线或度量深度 | 宽基线、位姿与 SfM 前端 |
| [LightGlue](2023-lightglue.md) | 图像特征点及描述子 → 稀疏匹配 | 匹配监督；依赖检测器，不生成稠密法线 | 稀疏定位和高效匹配 |

这些方法任务和输入约束不同，不能用双目 EPE 与位姿 AUC 跨任务排名。通用匹配的同协议比较见 [image-matching 方法对比](../../comparisons/image-matching/image-matching-methods.md)。

## 7. 复现判断

- 官方仓库 https://github.com/qz-wei/GeoStereo ，检查 commit `9b13879530d5a23eb2557da17f5b9c747b673130` 的完整 Git 树：`infer.py`、`GeoStereo/GeoStereo_pipeline.py`、`GeoStereo/core/foundation_stereo.py`、`GeoStereo/warp_controlnetvae.py`、`GeoStereo/normal_controlnetvae.py`、`train_GeoStereo.py`、`dataloaders/` 均存在，核心组件有实现。
- 权重 https://huggingface.co/qz-wei/GeoStereo ，模型仓库 revision `0d54785a9135a3e8002df8f5b0eaf88b0f0e4d93` 包含 U-Net、两个 ControlNet、VAE、文本编码器和 FoundationStereo 的 safetensors；模型卡标 Apache-2.0。未下载或验证权重。
- 训练开源判为 **partial**：脚本和部分数据加载器存在，但冻结双目分支，缺论文所述联合微调完整配方；README 示例调用不存在的 `train.py`，实际文件为 `train_GeoStereo.py`；数据加载器含作者本地绝对路径。新渲染数据和划分未核实公开。
- 代码仓库无顶层 LICENSE；Depth Anything 子目录有单独许可证，另有 NVIDIA 版权限制声明。模型卡标签不证明所有上游组件均可按 Apache-2.0 使用。
- 未运行推理或训练。最小复现先核对数据、许可、脚本参数和权重，再在 README 所述 Python 3.11 / PyTorch 2.4.1 / CUDA 12.1 环境做单对校正图推理；完整论文结果目前不可认定可复现。

## 8. 后续动作

- [ ] 决定是否针对目标双目数据评估遮挡、反光区域，并测量推理耗时及标定误差敏感性。

## 来源与核验记录

- 原文： https://arxiv.org/html/2607.24024v2 ，§3–4、表 1–5、图 1 和 3；论文 HTML 显示 ACM Multimedia 会议模板与占位 DOI，正式录用状态未独立确认，venue 留空。
- 项目主页： https://qz-wei.github.io/GeoStereo.github.io/ 。代码和权重分别按上述 commit/revision 核查，日期 2026-11-30。
