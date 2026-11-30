---
type: paper-analysis
title: 'GenSplatCodec: Feed-Forward Gaussian Splatting Compression via One-Step Diffusion'
short_name: GenSplatCodec
year: 2026
venue: ''
arxiv: https://arxiv.org/abs/2607.24403
paper_url: https://arxiv.org/html/2607.24403
code: ''
github: ''
open_source: false
license: ''
training_open_source: unknown
oss_last_checked: '2026-11-30'
direction:
- 3d-reconstruction
method_family: [gaussian-splatting, feed-forward-3d-reconstruction, generative-compression]
tasks: [novel-view-synthesis, 3d-scene-compression]
datasets: [DL3DV, RealEstate10K]
metrics: [PSNR, SSIM, LPIPS, FID, MUSIQ, MANIQA]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Shanghai Jiao Tong University]
key_idea: '双码流压缩高斯结构和参考外观，以几何引导单步扩散恢复新视角。'
supersedes: []
builds_on: [2023-3dgs]
prerequisites: [basics-3d-geometry#camera-model, basics-deep-learning#training-paradigms]
updated: '2026-11-30'
---

# GenSplatCodec: Feed-Forward Gaussian Splatting Compression via One-Step Diffusion

> 基于 arXiv v1 原文；尚未发现官方实现，实验数值均为论文报告，未独立复现。

## 前置知识

- [相机模型](../../learning/basics-3d-geometry.md#camera-model)：将压缩高斯投影到查询和参考相机以渲染颜色与深度。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：理解跨场景训练、冻结模块与有监督新视角重建。
- 高斯泼溅、熵编码与扩散先验的基础笔记尚无对应锚点；以下按本文所需解释。

## 结论先行

- 双码流分别保存场景结构和参考外观；两者均计入传输大小，最终输出是生成的新视角图像而非仅解码的高斯渲染（§III-A）。
- DL3DV Table I 中，Mid 为 20.02 dB、0.376 MB；YoNoSplat+SOGS 为 20.04 dB、1.199 MB，质量近似但大小不是完全匹配的码率点。
- Table V 的逐步消融中，固定 0.577 MB，朴素生成到完整方法的 LPIPS 从 0.343 降到 0.332；这是累计添加组件，不能单独归因于几何控制。
- 作者报告编码 1.58 s、解码 1.80 s/场景，单步生成 0.12 s；硬件和计时细节不足以据此认定实时（§IV-C）。
- 当前未找到官方代码入口；权重、训练配方及代码许可未知，不能复刻论文数字。

## 1. 这篇论文解决什么问题？

输入是少量带相机参数的场景图像，目标是在低存储/传输预算下，从码流和查询相机合成新视角。前馈 3DGS 避免每场景迭代训练，但稠密高斯及属性仍昂贵；强压缩常丢纹理。本文把结构保存在显式高斯里，用参考视角码流和生成先验补细节。它面向静态场景 NVS，生成的纹理不自动等同于真实观测。

## 2. 方法概览

稀疏图像与相机 → 结构/细节双分支预测高斯 → 率失真剪枝与几何、属性分别编码；参考图像经 VAE 编码并压缩 → 解码高斯并渲染深度和粗 RGB → 多尺度几何控制与跨视角潜变量交互 → 单步 U-Net 与 VAE 解码生成查询图（Fig. 1–2）。

### 2.1 架构解析

![整体架构](../../assets/3d-reconstruction/2026-gensplatcodec/figure-1.png)

图：arXiv 2607.24403，GenSplatCodec，Fig. 1，整体数据流及三阶段训练。

1. **高斯预测**：局部—全局注意力聚合结构与跨视角上下文；预训练 DINO 中间特征经轻量 MLP 提供细节，两分支共同预测位置、尺度、旋转、不透明度和颜色。
2. **结构码流**：按视觉贡献与估计编码成本排序并保留指定比例；高斯中心交给 G-PCC，其他属性变换、量化并经主潜变量和超先验熵编码。
3. **外观码流**：候选参考视角按相机距离选取，VAE latent 量化、字节平面拆分并熵编码。查询相关参考的选择与多个候选如何计费需要实现细节进一步核验。
4. **生成解码**：重建高斯渲染查询粗图与查询/参考深度；粗图编码为查询 latent，参考码流解码得到参考 latent。深度经归一化和尺度变换形成几何条件，在 U-Net 多层注入；两分支 token 在注意力中混合，输出查询 latent，再经 VAE 解码。

![双码流](../../assets/3d-reconstruction/2026-gensplatcodec/figure-2.png)

图：arXiv 2607.24403，GenSplatCodec，Fig. 2，结构与外观两条编码路径。

### 2.2 核心原理

3D 高斯为多视角提供共享结构锚点，参考 latent 提供仅靠粗高斯难保存的纹理；多层深度条件约束外观跨视角传递。与将扩散网络直接附加在高斯渲染之后不同，第三阶段用实际解码后的双码流条件训练生成器，减少训练和编码失真后的输入差距。与 CodecSplat 的压缩中间特征、确定性恢复高斯不同，本文还明确传输参考外观并生成目标图像（§II-C、§III-C）。这些设计是归纳偏置，不能保证遮挡区域内容或跨视角一致性绝对正确。

### 2.3 关键公式解析

**双码流与输出（原文 Eq. 2–3）**

$$ (B_G,B_R)=\mathcal E(\mathcal I),\qquad \tilde I_q=\mathcal D(B_G,B_R,\pi_q,\pi_r). $$

其中 $\mathcal I$ 为输入图像和相机集合， $\mathcal E$ 为编码器， $B\_G$ 为高斯结构码流， $B\_R$ 为参考外观码流， $\pi\_q,\pi\_r$ 为查询及参考相机， $\mathcal D$ 输出新视角 $\tilde I\_q$ 。总大小同时包含两条码流；相机和模型传输成本是否计入原文未明确。

**几何条件注入（原文 Eq. 13–14）**

$$ \{\Delta H_v^\ell\}_{\ell=1}^{L}=C_\phi(g_v),\qquad H_v^\ell=U_\omega^\ell(H_v^{\ell-1})+\Delta H_v^\ell. $$

 $v\in\{q,r\}$ 表示查询或参考分支， $g\_v$ 是对应渲染深度的几何嵌入， $C\_\phi$ 是几何控制器， $L$ 为控制层数； $H\_v^\ell$ 和 $U\_\omega^\ell$ 分别是第 $\ell$ 层特征与 U-Net 模块， $\Delta H\_v^\ell$ 是注入的几何特征。多尺度约束作用于潜变量，注意力层再混合两视角 token。

**压缩训练目标（原文 Eq. 19–21）**

$$ \mathcal L_{codec}=\mathcal L_{fid}(\hat I_q^g,I_q)+\lambda_{rate}\frac{R_m+R_h}{M_rD_a}. $$

 $\hat I\_q^g$ 是重建高斯渲染图， $I\_q$ 是真值， $\mathcal L\_{fid}$ 由 MSE 与 SSIM 项构成； $R\_m,R\_h$ 是主属性和超先验估计码率， $M\_r$ 为保留高斯数， $D\_a$ 为每个高斯编码属性数， $\lambda\_{rate}$ 控制折中。**此训练代理不包含**不可微的 G-PCC 中心码流和参考码流；实验总大小计入它们。

**最终码率（原文 Eq. 23）**

$$ R_{total}=R_G+R_R. $$

 $R\_G$ 包括中心、主属性和超先验， $R\_R$ 为参考外观码流；不要把仅属性代理损失等同实际总传输成本。

### 2.4 训练与推理细节

1. 阶段一不剪枝、不量化：查询渲染以 MSE、LPIPS 和高斯不透明度稀疏正则训练预测器。
2. 阶段二冻结预测器，优化剪枝、量化及分层熵模型；MSE+SSIM 约束粗渲染，属性潜变量熵受率项约束。Table VI 的 $\lambda_{rate}$ 为 0.002、0.05、0.1、1.0。
3. 阶段三冻结高斯编码路径，以真实解码高斯、参考 latent 和渲染几何训练几何控制器与单步多视角 U-Net；损失为保真与感知目标（§III-D）。

推理不做逐场景优化或多步采样；数据集、分辨率及视角数见 §4。训练场景数、batch、学习率、迭代数、训练硬件及损失权重在论文正文中未明确，不能补猜。

## 3. 关键贡献

1. 将前馈高斯压缩与显式计费的参考外观结合，提供双码流结构。
2. 用多层几何控制和跨视角 latent 交互，将单步生成引入解码路径。
3. 提出冻结上游的三阶段训练，以实际编码退化条件适配生成器。

## 4. 实验与证据

| 维度 | 论文协议与证据 |
|---|---|
| 数据 | DL3DV：224×224、518×518，2/4/6 输入视角；RealEstate10K：224×224、2 输入视角；使用官方或常用测试划分（§IV-A） |
| 基线 | DepthSplat、AnySplat、YoNoSplat 及其与 FCGS/SOGS 串接版本；FCGS 使用发布模型、λ=0.0001，SOGS 默认配置 |
| 质量与大小 | PSNR、SSIM、LPIPS、FID、MUSIQ、MANIQA；每场景平均码流 MB，含两条码流 |
| 一致性 | SIFT 匹配、CLIP、跨视角 LPIPS 及 VBench 的 MS/BC/SC（Table III） |
| 消融与效率 | Table V 累积组件消融；Table VI 码流比例；§IV-C 计时 |

### 4.1 效果与性能解析

![率失真曲线](../../assets/3d-reconstruction/2026-gensplatcodec/figure-3.png)

图：arXiv 2607.24403，GenSplatCodec，Fig. 3，DL3DV 与 RealEstate10K 的率失真曲线。

| 数据集 / 方法 | PSNR ↑ | LPIPS ↓ | FID ↓ | 大小 MB ↓ |
|---|---:|---:|---:|---:|
| DL3DV YoNoSplat+SOGS | 20.04 | 0.213 | 58.03 | 1.199 |
| DL3DV Ours-Mid | 20.02 | 0.209 | 53.20 | 0.376 |
| DL3DV Ours-High | 20.76 | 0.184 | 50.51 | 0.830 |
| RE10K YoNoSplat | 23.31 | 0.136 | 36.39 | 6.508 |
| RE10K Ours-High | 23.33 | 0.125 | 32.45 | 0.748 |

数值来自 Table I，均为 224×224；DL3DV Mid 比 YoNoSplat+SOGS 大小低约 68.6%，PSNR 低 0.02 dB。RE10K 同表有 DepthSplat 的 SSIM 0.800，高于 Ours-High 的 0.791，因此不能声称后者在该数据集所有指标最优。该对照是论文给定操作点，不是完全等码率比较。

Table II：DL3DV 四视角 24.26 dB/0.989 MB，六视角 23.83 dB/1.089 MB；这不是固定输入场景增加视角的因果实验。Table IV：518×518 下 18.71 dB、0.332 LPIPS、0.577 MB，对比 DepthSplat+SOGS 的 18.65 dB、0.372、19.741 MB；不能与 224×224 表格直接排名。

Table V 是**累积**消融：解耦编码从 15.784 MB 降至 4.679 MB，再加剪枝降至 0.577 MB；之后朴素单步 SD 的 LPIPS/FID 为 0.343/79.32，双流适配后 0.334/74.31，再加几何控制为 0.332/67.95。它支持该组合在测试设置下有效，但不隔离所有交互效应。Table III 报告 SIFT 匹配 90.88、跨视角 LPIPS 0.332；一致性指标不能证明物理真实或绝无闪烁。

Table VI 显示主属性流占 67.59%–76.47%，几何中心占 21.31%–29.35%，超先验与参考流合计不超过 3.06%。§IV-C 报告平均编码/解码 1.58/1.80 秒，生成步骤 0.12 秒；GPU 型号、图像数与完整计时协议未明确，不能外推到实时系统。模型大小、峰值显存、训练资源未知。

## 5. 局限与风险

**原文可见边界**：评测覆盖两个数据集、指定分辨率和有限视角；提供有限码率点与累积消融，未公开可直接运行的官方实现。码率按场景码流统计，论文未明确模型权重、相机元数据、多个候选参考图及传输协议的完整开销。

**推断风险**：生成细节可能合理但与未观测真实场景不同；深度失准、遮挡、反射、宽基线或相机误差可能导致纹理错位和跨帧闪烁。上述场景未由本文提供逐项失败率，不应当作已量化结论。

**工程风险**：参考视角随查询选择，若多个候选需传输，应按实际总字节核算；多次查询可能重复生成，缓存与延迟尚未验证。代码和权重许可证未知，不能推断商用许可。

## 方法谱系

- 基于 [3D Gaussian Splatting](2023-3dgs.md) 的显式高斯表示与可微渲染；原版逐场景优化，本文跨场景训练并前馈预测。
- 论文还讨论 CodecSplat、TinySplat 等前馈压缩工作；本仓尚无已核实对应分析文件，不构造谱系链接。

## 6. 与相似方法对比

| 方法 | 输入、输出与监督 | 任务及主要限制 |
|---|---|---|
| GenSplatCodec | 稀疏带位姿图像 → 结构/参考码流 → 生成查询图；跨场景图像监督，三阶段训练 | 静态场景低码率 NVS；需生成先验，真实性与开源状态待验证 |
| CodecSplat（论文 §II-C 描述） | 稀疏图像 → 编码高斯生成中间特征 → 确定性解码深度和高斯；训练细节需查原论文 | 前馈高斯压缩；不是本文主表同协议对照，不比较跨论文分数 |
| YoNoSplat+SOGS（本文 Table I） | 输入图像预测高斯，再用 SOGS 压缩并确定性渲染；预测器为跨场景训练 | 同表 NVS 对照，组合为串接压缩而非生成解码，操作点大小不同 |
| [3DGS](2023-3dgs.md) | 带位姿图像和点云 → 每场景图像监督优化高斯 → 新视图 | 显式场景渲染基线；原始任务不约束本文的前馈编码和码率预算 |

更广的表示与任务边界见 [场景表示范式对比](../../comparisons/3d-reconstruction/scene-representation-paradigms.md)。

## 7. 复现判断

截至 2026-11-30，论文 HTML 全文和摘要未提供官方仓库；GitHub 仓库搜索页无匹配，API 搜索因匿名限流未返回结果。**未找到官方实现**，不等同于证明全球不存在代码；无法获取官方仓库文件树、commit，也无法逐项核验双分支、剪枝、熵模型、几何控制与单步 U-Net 实现。 `open_source: false` 表示当前未找到已发布官方代码，训练代码状态记 unknown。

论文数据集名称和评测协议已给出，但具体划分文件、训练配方、预训练权重与模型 checkpoint 未确认；代码许可和权重许可均未知。没有官方代码和完整配方，当前无法严格复现论文训练或数值；本分析未运行实验。

## 8. 后续动作

- [ ] 若需部署，先判断生成纹理是否允许用于测量或取证，并在目标数据上检验跨视角一致性、总字节数和端到端延迟。

## 来源与核验记录

- 原文： https://arxiv.org/abs/2607.24403 ，全文 https://arxiv.org/html/2607.24403v1 ，§III-A–D、§IV-A–C、Fig. 1–3、Table I–VI；本地缓存完整文本与 HTML 已核对。
- 仓库搜索： https://github.com/search?q=GenSplatCodec&type=repositories （2026-11-30）；GitHub API 返回匿名请求限流，无法验证其搜索计数。
- 机构、日期和版本来自 arXiv v1；期刊或会议接收状态未在原文确认，venue 留空。
