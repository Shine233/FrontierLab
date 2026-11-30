---
type: paper-analysis
title: 'REDI-Match: Rotation-Equivariant Distillation for Efficient and Robust Dense
  Matching'
short_name: REDI-Match
year: 2026
venue: ''
arxiv: https://arxiv.org/abs/2606.24330
paper_url: https://arxiv.org/html/2606.24330
code: https://github.com/YinjiGe/REDI-Match
github: https://github.com/YinjiGe/REDI-Match
open_source: true
license: Apache-2.0
training_open_source: false
oss_last_checked: '2026-11-30'
direction:
- image-matching
method_family: [dense-matching, equivariant-distillation]
tasks: [dense-matching, relative-pose-estimation, homography-estimation]
datasets: [MegaDepth, ScanNet, HPatches, SatAst]
metrics: [AUC, latency]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Tsinghua University, Southern University of Science and Technology, Beihang University, Zhejiang University]
key_idea: '将视觉基础模型蒸馏到旋转等变编码器，以匹配熵选择离散方向后细化稠密对应。'
supersedes: []
builds_on: [2024-roma, 2025-dinov3]
prerequisites: [basics-3d-geometry#epipolar-geometry, basics-deep-learning#vit, basics-deep-learning#training-paradigms]
updated: '2026-11-30'
---

# REDI-Match: Rotation-Equivariant Distillation for Efficient and Robust Dense Matching

## 前置知识

- [对极几何](../../learning/basics-3d-geometry.md#epipolar-geometry)：对应点经稳健估计可用于计算相对位姿。
- [Vision Transformer](../../learning/basics-deep-learning.md#vit)：DINOv3 ViT-L 是蒸馏教师。
- [训练范式](../../learning/basics-deep-learning.md#training-paradigms)：区分教师特征蒸馏和几何监督匹配训练。

## 结论先行

- REDI 把 DINOv3-L 特征蒸馏给轻量的四方向旋转等变编码器，推理无需教师模型（§3.2、§4.1）。
- 解码器先比较四种旋转假设的匹配熵，再做 GP 粗匹配和多尺度连续细化；严格等变仅针对离散 C4 旋转，并非任意角度的严格保证（§3.1–3.3）。
- 论文表 1 的 SatAst 位姿 AUC@5° 为 41.32%，LoMa-R 为 27.43%，差 13.89 个百分点；这是作者统一协议下结果。
- 表 3 在 RTX 4090、576×576 下报告 24.05 ms、85.40M 参数；常规 ScanNet AUC@5° 为 30.21%，低于 RoMa v2 的 33.27%。
- 官方仓库发布推理、评测及室内外权重，但未发布蒸馏和匹配器训练代码；尚未执行复现。

## 1. 这篇论文解决什么问题？

输入两幅 RGB 图像，输出稠密对应场及匹配置信度，可供相对位姿、单应性估计或重建前端使用。主要挑战是航空遥感等场景中两图存在大幅面内旋转时，普通编码器特征和匹配先验可能失效。本文把大角度旋转拆为四个离散方向选择和余下的小角度细化；目标是同时保留基础模型语义和几何结构（§1、§3.1）。

## 2. 方法概览

先以冻结教师监督等变学生，再冻结学生训练稠密匹配器。推理时由学生提取双图特征，在粗尺度选择相对方向，旋转对齐后求解粗到细对应，最后映射回原始坐标（图 3）。

### 2.1 架构解析

![REDI-Match 两阶段架构](../../assets/image-matching/2026-redi-match/figure-3.png)

图：arXiv 2606.24330，*REDI-Match: Rotation-Equivariant Distillation for Efficient and Robust Dense Matching*，Figure 3。

1. **教师与学生**：冻结 DINOv3-L 多层特征加权聚合作为目标；C4 等变 VGG-FPN 学生提取多尺度特征，普通投影头仅参与蒸馏。
2. **方向估计**：对 B 图粗特征执行空间旋转和群通道置换，四个候选与 A 图比较；池化后由余弦相似度概率分布的平均熵选方向。
3. **稠密匹配**：按选中方向对齐 B 图各尺度特征，GP 核回归与粗匹配头生成初始对应，ConvRefiner 自顶向下修正位移和置信度，最后逆变换回原图。
4. **实现映射**：官方 `inference_encoder.py` 的 `E2CNNEncoderExportedMaxPool` 为导出推理编码器；`matcher.py` 的 `Decoder`、`GP`、`ConvRefiner` 及 C4 方向估计实现对应解码路径；`model_builder.py` 组装模型。

原文图 3 图注写 SE(3)，但 §3.2–3.3、公式和实验具体定义的是二维面内 C4 群作用；不能据图注推断支持三维 SE(3) 等变。

### 2.2 核心原理

- **等变不是旋转不变**：旋转输入后，特征空间位置和方向通道按已知规则一起变换；保留方向信息才能显式比较相对方向。
- **离散加连续**：四向选择先处理大尺度旋转，局部相关与细化网络处理余差。连续角度表现是经验泛化，不是网络对所有角度严格等变的证明；错误选择也可能把匹配送入错误坐标系。
- **蒸馏桥接约束与语义**：教师本身并不严格旋转等变，学生结构施加 C4 对称约束，而普通投影头允许对非等变教师目标做灵活拟合。§4.5 的消融显示强制等变投影头会降低性能。
- **与 RoMa 的差异**：沿用 GP 和多尺度细化的稠密匹配思路，但在教师知识和编码器几何对称性之间加入蒸馏，并显式选择方向；不等同于只对输入做旋转增强。

### 2.3 关键公式解析

**离散等变与网格对齐**（原文式 1–2）：

$$
(i-k)\bmod s=0,\qquad \Phi_S(\mathcal T_g x)=\mathcal R_g\Phi_S(x),\quad g\in C_4.
$$

其中 $i$ 为含 padding 的输入空间尺寸， $k$ 为核尺寸， $s$ 为步幅； $x$ 为输入图像， $\mathcal T\_g$ 是输入变换， $\Phi\_S$ 为学生， $\mathcal R\_g$ 是特征的空间旋转与通道置换。条件用于对齐采样网格，避免下采样破坏离散群的网格一致性；不推出连续旋转严格等变。

**蒸馏目标**（原文式 3、9）：

$$
\Phi_T(x)=\sum_{l\in\mathcal L}w_l\Phi_T^{(l)}(x),\qquad
\mathcal L_{\mathrm{distill}}=\left\|P(\Phi_S(\mathcal T_gx))-\Phi_T(\mathcal T_gx)\right\|_2^2.
$$

 $\Phi\_T^{(l)}$ 是教师第 $l$ 层输出， $\mathcal L$ 为所选层集合， $w\_l$ 为层权重， $P$ 为学生到教师空间的投影头。MSE 约束投影特征与同一旋转视图的教师特征；层权重具体数值正文未公开。

**方向候选与概率**（原文式 4–6）：

$$
Y^{(r)}=\mathcal R_r(F_B),\quad K_{b,ij}^{(r)}=\exp\!\left(\frac{\langle X_{b,i},Y_{b,j}^{(r)}\rangle}{T\|X_{b,i}\|\|Y_{b,j}^{(r)}\|}\right),\quad
P_{b,ij}^{(r)}=\frac{K_{b,ij}^{(r)}}{\sum_{j'=1}^{M}K_{b,ij'}^{(r)}}.
$$

 $F_B$ 为 B 图特征， $r\in\{0,1,2,3\}$ 是四个旋转假设； $X$ 和 $Y$ 是池化后的 A/B token， $b$ 为样本索引， $i,j$ 是 token 索引， $T>0$ 是温度， $M$ 是 B token 数。每一行概率描述某个 A token 对各 B token 的匹配分布。

**最小熵选择**（原文式 7–8）：

$$
\widetilde H_b^{(r)}=-\frac{1}{N\log M}\sum_{i,j}P_{b,ij}^{(r)}\log P_{b,ij}^{(r)},\qquad
r_b=\operatorname*{arg\,min}_{r\in\{0,1,2,3\}}\widetilde H_b^{(r)}.
$$

 $N$ 为 A token 数， $\widetilde H$ 为归一化平均熵， $r_b$ 为选中的方向。该规则假设正确方向的分布更尖锐；低熵本身不保证对应真实正确。

### 2.4 训练与推理细节

- **阶段一**（§4.1）：冻结约 303M 参数的 DINOv3 ViT-L/16，学生约 2.7M，投影头约 1.0M，蒸馏后舍弃投影头。RGB 输入 224×224，MSE、连续旋转增强，100 epochs、3 张 A100 80GB、DDP、bfloat16、LARS、batch 768、学习率 4.0，作者报告约 1 天。图像数、层权重及学习率调度具体值为 unknown。
- **阶段二**：冻结学生，用 RoMa 式分类与回归联合损失监督匹配置信度及稠密 warp 端点误差；使用光度增强，不使用面内旋转增强。560×560、4 张 RTX 4090、EMA，报告约 2 天；匹配训练的优化器、batch、损失权重及数据对数为 unknown。
- **数据**：户外版本用 MegaDepth，室内版本用 MegaDepth 与 ScanNet 混合；论文对蒸馏 RGB 的具体数据组成和规模未清楚说明，不能从匹配训练集推定。
- **推理**：加载 indoor 或 outdoor 合并权重，双图编码，四方向熵比较，对齐、GP 粗匹配、多尺度细化、逆变换并输出对应及置信度。教师与蒸馏投影头不在推理路径；方向模块本身无可训练参数。

## 3. 关键贡献

1. 提出在结构化离散旋转等变学生与非等变视觉教师之间进行特征蒸馏。
2. 用无训练的熵判别选择离散方向，并将连续残差交给稠密粗到细匹配器。
3. 对离散旋转、连续旋转及跨域遥感进行统一分辨率评测与组件消融。

## 4. 实验与证据

| 维度 | 原文证据 |
|---|---|
| 训练 | 户外 MegaDepth；室内 MegaDepth + ScanNet（§4.1，表 2） |
| 测试 | MegaDepth/ScanNet/HPatches 常规和 C4，HPatches Rot360，SatAst（§4.1、表 1、3） |
| 指标 | 位姿或单应性误差阈值 AUC；参数量、单卡推理时延 |
| 比较 | RoMa、RoMa v2、LoMa-R、Steerers 等；表 1、3 统一 576×576 |
| 消融 | 采样网格、蒸馏损失、投影头、教师、方向模块及 GP（表 4） |

### 4.1 效果与性能解析

![旋转匹配定性结果](../../assets/image-matching/2026-redi-match/figure-2.png)

图：arXiv 2606.24330，*REDI-Match: Rotation-Equivariant Distillation for Efficient and Robust Dense Matching*，Figure 2。稠密方法固定采样 10,000 点，稀疏方法按检测点数，故线数并非统一预算的精度度量。

- **旋转测试**（表 1）：SatAst AUC@5°：REDI 41.32、LoMa-R 27.43、RoMa v2 18.40；MegaDepth-C4 分别为 59.22、45.20、53.45。13.89 是相对 LoMa-R 的百分点差，并非相对 RoMa v2。
- **常规测试**（表 3）：MegaDepth AUC@5° 为 59.75，对 RoMa v2 的 60.02；ScanNet 为 30.21 对 33.27。HPatches AUC@3 为 72.08 对 70.74；不能声称其每项常规任务都领先。
- **效率**（表 3）：REDI 85.40M、24.05 ms，RoMa v2 425.42M、45.73 ms，均为论文统一 576×576 和单 RTX 4090 口径，约 1.90 倍时延比。显存、端到端系统吞吐和其他设备速度 unknown；模型参数包含解码器，不是 2.7M 学生编码器参数。
- **消融**（表 4）：移除熵方向模块，SatAst AUC@5° 从 41.32 降到 16.42；MSE 换 KL 降到 17.59，换余弦损失降到 13.67。仅 upright 蒸馏为 40.30，说明蒸馏期旋转增强仍有作用。无蒸馏报告梯度爆炸。
- **可比性**：上述为本文重新评测，输入大小相同，但方法的训练数据、稀疏/稠密输出和权重版本仍不同；这不是对训练成本、所有硬件或其他论文自报成绩的控制实验。

## 5. 局限与风险

- **原文与实验边界**：严格对称性针对 C4；任意角度是离散对齐与细化后的经验效果（§3、§4）。
- **作者归因的局限**：文中将跨域优势归因于 MSE 保留几何信息；表 4 支持该配置下的差异，不单独证明唯一因果机制。
- **推断**：重复纹理、低重叠和动态物体可能造成低熵但错误的方向选择；当前表格未给出这些条件下的专门误判率。
- **部署风险**：第三方数据集、示例图和依赖可能各有条款；模型卡权重许可与代码许可应分开核查。

## 方法谱系

- 基于 [RoMa](2024-roma.md)：沿用 GP 粗匹配及多尺度细化的训练思路。
- 基于 [DINOv3](../vision-foundation-models/2025-dinov3.md)：将冻结 ViT-L 的多层视觉表征作为蒸馏监督；推理不调用教师。

## 6. 与相似方法对比

| 方法 | 输入输出与监督 | 主要区别与限制 |
|---|---|---|
| REDI-Match | 双 RGB → 稠密 warp/置信度；教师蒸馏及几何对应监督 | C4 等变与熵选方向；训练代码未公开 |
| [RoMa](2024-roma.md) | 双 RGB → 稠密 warp/置信度；几何对应监督 | GP 加 coarse-to-fine；无本文的蒸馏等变及熵对齐 |
| [RoMa v2](2025-romav2.md) | 双 RGB → 稠密对应和不确定性；几何监督 | 基础模型特征与匹配解码器；表 1 中极端旋转结果弱于 REDI，常规 ScanNet 更强 |
| [LoMa](2026-loma.md) | 特征点及描述子 → 稀疏对应；监督训练 | 稀疏匹配、依赖检测器；LoMa-R 在本文表 1 比较，训练数据与计算规模不同 |

相关维度见现有 [图像匹配对比](../../comparisons/image-matching/image-matching-methods.md)；上述分数仅引用本论文统一评估，不能与其他论文自报数字直接强排。

## 7. 复现判断

- **核验日期与版本**：2026-11-30；官方 GitHub `4d7c8680466ba0bf3767daf7688fb9708aa9336b`，完整 Git 文件树已检查。
- **代码**：Apache-2.0；推理编码器、C4 方向解码、GP、ConvRefiner、demo 和 benchmark 脚本均存在。`scripts/check_release.py` 显式排除训练/蒸馏目录，README TODO 也未完成训练代码发布，因此 `training_open_source: false`。
- **权重**：官方 Hugging Face `YinjiGe/REDI-Match` 模型仓库公开列有 `indoor.pth`、`outdoor.pth`，模型卡标记 Apache-2.0，仓库版本 `15d13d39999d31fbebf91683c4190f77421fe2b4`；GitHub README 提醒权重和第三方资源可能另受条款约束。未下载并测试权重。
- **数据**：评测脚本提供目录约定，数据不随仓库分发；训练数据准备代码、实际训练样本清单及完整训练 recipe 未发布。
- **最小复现路径**：依 README 配置 Python/CUDA，下载对应权重，先运行 demo，再按官方评测脚本准备数据及协议；本次未运行，因此精度和时延尚未独立验证。完整从头训练暂不可复现。

## 8. 后续动作

- [ ] 是否在目标相机数据上对比 REDI 与 RoMa v2 的旋转误判、匹配内点和耗时？

## 来源与核验记录

- 原文 v2： https://arxiv.org/html/2606.24330v2 ，§3–4、表 1–4、图 2–3。
- 官方代码： https://github.com/YinjiGe/REDI-Match ，README、文件树、`redimatch/models/`、`scripts/check_release.py` 和 `LICENSE`。
- 官方权重及模型卡： https://huggingface.co/YinjiGe/REDI-Match ，检查模型文件、许可标记及版本。
- 会议信息：论文页面未提供已确认 venue，保留空值；没有进行模型运行或数字复算。
