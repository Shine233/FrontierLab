---
type: direction-insights
title: "3D Reconstruction 方向判断沉淀"
direction: [3d-reconstruction]
status: living
confidence: medium
updated: 2026-09-09
---

# 3D Reconstruction 方向判断沉淀

> **这个文件存什么**：跨论文成立、且不属于任何单篇的**方向性判断**。每条都指向 `comparisons/` 里带数字的论证处，不在此重复数据。
> **不存什么**：单篇的结论（在 `papers/<slug>.md`）、方法横向对照表（在同目录各 comparison 文件）、时间轴与缺口清单（在 [development-survey.md](development-survey.md)）、跨方向的工作方法（在 [`KB-MEMORY.md`](../../KB-MEMORY.md)）。
> **可信度标注**：每条末尾标「论文级对照」（同协议同表的直接证据）或「机制推断」（跨论文拼接，需重跑才能作决策依据）。

## 结论先行：本方向当前最重要的五条判断

1. **一致性是分尺度的** —— 粗尺度在表示层最便宜，细尺度目前只有优化层给得出。
2. **短板在全局组织，不在网络能力** —— 前馈模型的局部结构质量已够用，下一步该做更好的后端而非更大的模型。
3. **时空解码里 query 之间的互看是冗余的** —— 两篇独立验证；但交叉注意力是承重墙。
4. **「声称硬度」与「实现硬度」默认要分开查** —— 论文说的硬约束，拆开常只有一条真硬。
5. **分辨率的边际收益按输出量的局部性分层** —— 局部量吃分辨率，全局量已饱和。

---

## 1. 一致性是分尺度的

AMB3R 与 Glob3R 摘要读起来是同一件事（给前馈模型加后端），但加的**位置**完全不同：AMB3R 在**表示层**（稀疏体素离散化 + 同体素特征强制平均，一致性成为硬约束），Glob3R 在**优化层**（前馈匹配头 + 经典 BA）。

两组数字必须合读才成立：ETH3D RTA@1 **35.55 vs 73.27**（差 2× 以上），但 TUM ATE **3.2 vs 3.2 cm 完全相同**。机制解释是体素聚合的**精度地板就是体素边长** —— 粗尺度矛盾（同一点被两帧放到差半米远）能抹掉且代价极小（一次前馈无迭代），但半个体素以内的误差它根本不表达。

**所以不该问「谁更强」，该问「你需要哪个精度档位」。** 由此指出一个两篇都没做的公开空白：**级联** —— 体素约束提供粗一致初值，再上轻量 BA 精化，理论上同时拿到 AMB3R 的成本与 Glob3R 的精度。两篇互不引用。

**2026-08-04 新增第三层：渲染目标层。** [RayDer](../../papers/3d-reconstruction/2026-rayder.md) 两层都不属于——它**不产出显式几何**，一致性只由渲染损失隐式施加（自监督 NVS，位姿也是学出来的）。这一层的性质与前两层都不同：

- **没有 AMB3R 式的离散化精度地板**（无体素、无显式表示可离散化）；
- **但有另一种地板**：回归目标的**低频均值坍缩** —— 由 $L\_\infty > 0$ 量化，且**不随缩放消失**。也就是说堆数据堆算力解决不了它，与体素地板「换更细体素即可下降」的性质相反。

**三层各自的地板形态不同，这是选型时真正该看的东西**：表示层地板可用参数换（体素边长）、优化层地板可用迭代换（BA 收敛精度）、渲染目标层地板**换不掉**（是目标函数本身的性质）。

论证：[VGFM §3.10](visual-geometry-foundation-models.md) ｜ 证据强度：**机制推断**（前两层两篇未互为 baseline，协议是否一致未核；第三层是单篇定性 + 我的归类，均需重跑才能作决策依据）

## 2. 短板在全局组织，不在网络能力

这是本方向证据最一致的一条线索，由三组互相独立的工作从不同角度指向同一结论：

- **VidMap** 说短板是**对应关系的信任结构** —— 标准全局 SfM（GLOMAP）用传递性合并轨迹后顺序边与回环边不可区分，一个错误回环就能把两段本来正确的顺序链焊成一条拆不开的坏轨迹。
- **VIDAR** 说短板是**度量尺度** —— DA3 原生尺度误差均值 0.458（约 58% 偏差）、标准差 0.561，极不稳定；接入 VIO 后压到 0.009（σ 0.012）。
- **§1 的分尺度结论**说细尺度一致性只有优化层给得出。

**三者的共同点是都不需要更强的网络。** VidMap 与 VIDAR 甚至零可学习参数，把冻结模型当零件用就补上了。这对「下一步该训更大模型还是该做更好的后端」是一个直接的方向信号 —— 目前证据偏向后者。

论证：[VGFM §3.8.2](visual-geometry-foundation-models.md)（不训练分支）、[§3.10](visual-geometry-foundation-models.md)（分尺度）、[streaming §4.8](streaming-3d-reconstruction.md)（VidMap 作为反例）｜ 证据强度：三条各自有论文级消融（VidMap 拿掉深度先验 LaMAR 100m AUC 89.3→13.6；VIDAR 尺度跨序列一致），但**「三者指向同一结论」这层归纳是本仓的**

**推论（同样值得记）**：「不训练」是一种正当的贡献形式，但要用对的问法评价 —— 这两篇都不该问「模型强不强」，只能问「范式对不对」。VIDAR 论文自己写得很清楚："The objective is not to claim that either module dominates universally, but to establish the complementary roles required by VIDAR"。用「新方法 SOTA」的期待读它们一定会失望。

### 2026-08-04 重要限定：这条只在「有全局组织可做」时成立

[MetricAnything](../../papers/3d-reconstruction/2026-metric-anything.md) 是一个**部分反驳**，迫使这条判断拆成两支：

| 设定 | 短板在哪 | 证据 |
|---|---|---|
| **多帧 / 有外部度量锚**（VIDAR、VidMap） | 全局组织。网络能力够用，冻结模型当零件即可 | VIDAR 把 DA3 尺度误差 0.458 → 0.009 |
| **单帧 / 无外部锚**（MetricAnything） | **网络的度量先验本身，且远未饱和** | KITTI 8× 数据 AbsRel 5.22 → 2.34 单调下降；DA3 单目 δ₁ 在 KITTI/ETH3D 为 **0.00** |

**两者对 DA3 的判断不矛盾** —— 说的是同一个模型在两种设定下的不同状态：多帧下它的局部结构够好、只差全局锚定；单帧下它的原生度量能力接近不可用。**所以「该做后端还是该训更大模型」这个问题没有统一答案，取决于有没有外部锚可用。**

由此得到一个两篇都没做的具体空白：把 VIDAR 流水线里的 DA3 换成 MetricAnything 的 Student-PointMap，看全局组织带来的增益是否会因为基座度量先验变强而缩小。

论证：[VGFM §3.7](visual-geometry-foundation-models.md)（单目分支）｜ 证据强度：**论文级 scaling 曲线**（MetricAnything 自报，teacher 权重未发布故 prompt 侧不可独立复核）+ **拆两支这层归纳是本仓的**

## 3. 时空解码里 query 之间的互看是冗余的

OmniX 与 D4RT **互不引用、架构相反**（稠密逐帧 vs 查询式）、评测集不同，却在同一个设计点上给出同向结论：

- OmniX 的 SSA 消融：带 query 间自注意力 **0.293**、不带 **0.297**，论文原文 "Surprisingly, these self-attention layers... yield negligible performance gains"，最终模型**直接把这些层删了**换效率。
- D4RT 独立把「查询之间不做自注意力」写成 "deliberate design decision"，并报告早期实验中开启会**明显掉性能**。

**但交叉注意力是承重墙** —— OmniX 一去掉就从 0.293 崩到 0.171（−41.6%）。两篇合起来把「哪部分能砍、哪部分不能」定位得很清楚：时空推理已被「query→图像 token 的交叉注意力 + 时间嵌入」两件事完全承担。

**2026-08-04 精确化（iLRM 提供的反例）**：这条判断不能推广成「自注意力普遍冗余」。[iLRM](../../papers/3d-reconstruction/2025-ilrm.md) 的承重消融恰恰是去掉 self-attention —— **−5.91 dB**，远超它三个 headline 设计各自的 0.34–0.77 dB。差别在**自注意力作用在什么 token 上、有没有对齐职责**：iLRM 的 self-attention 跑在 **viewpoint token 之间、承担跨视角一致化**（去掉后多视角信息无处交换）；OmniX / D4RT 的 SSA 跑在**解码 query 之间、不承担任何对齐职责**（每个 query 独立解码，互看没有信息增益）。

**所以正确的读法是**：看到「自注意力可删」的结论，先问它作用的 token 之间**本来是否需要互相协商**。需要协商的（跨视角、跨帧对齐）删不掉；纯粹并行解码的（独立时空查询）才是冗余。

论证：[VGFM §3.8.1](visual-geometry-foundation-models.md) ｜ 证据强度：**三篇论文级消融**（OmniX / D4RT 同向 + iLRM 反向，三者互不引用；反例的存在使这条判断的适用边界比原先清楚）

## 4. 「声称硬度」与「实现硬度」默认要分开查

读这类论文该有的默认动作：论文声称的约束，拆开看有几条是结构性的、几条只是加权损失项。已撞到两个实例：

- **Dens3R 的「内在一致性」**拆成四条通路后，只有**深度—点图是硬约束**（结构上没有独立深度头，`pre_depth = points_3d[..., -1]`）；法向—点图靠一个权重仅 **0.1** 的损失项、法向头—点图靠特征拼接、点图—匹配靠联合训练 —— 三条都是软耦合。
- **IGGT4D 的「实例与几何协同」**实为**几何单向支撑实例** —— 论文**没有**做去掉实例损失看几何的消融；且训练是 6 epoch 纯几何 → 9 epoch 联合、实例分支 lr 是几何的 **20×**，语义上在保护几何不被扰动。实例真正帮到几何是在离线数据管线（动态掩膜剔除后 TSDF），不在网络里。

**同类还有一条**：「显存恒定」要问清是哪个模块 —— IGGT4D 的恒定显存只覆盖聚类模块，backbone KV cache 不在其内。

**2026-08-04 补一条相邻纪律：消融的单项数字不反映承重程度。** 两个新实例说明「拆开看」还要拆一层——不只看某设计声称多硬，还要看**它是精度增益项还是可训练性前提**：

- **[NoPo4D](../../papers/3d-reconstruction/2026-nopo4d.md)**：速度分解单独移除只掉 **−1.5 PSNR**（看着像可选优化），但**与光流损失同时移除会直接训崩**。它是地基，不是增益项。
- **[iLRM](../../papers/3d-reconstruction/2025-ilrm.md)**：三个 headline 设计各值 0.34–0.77 dB，而论文没当卖点的 self-attention 值 **−5.91 dB**（详见 §3 的精确化）。

**含义**：逐项消融表按数字大小排序，读出来的重要性次序常与论文叙事相反；而「移除后训不起来」这种失败模式在只报最终指标的表里根本看不见。判断一个设计能不能砍，要问的是**移除后还能不能训出来**，不是它值几个点。

论证：[VGFM §3.11](visual-geometry-foundation-models.md)、[streaming §4.7](streaming-3d-reconstruction.md) ｜ 证据强度：**论文级**（读实现与训练配置得出，非推断）

## 5. 分辨率的边际收益按输出量的局部性分层

HD-VGGT 把「继续堆分辨率还能换到什么」量化成三档：**薄结构完整性是质变**（NRGBD Comp. −61%）、边界锐度是量变、**位姿增益≈0**（RRA@30 99.97→99.99 已饱和）。

机制解释：全局推理仍跑在 518 分辨率，且位姿是全局量、位姿榜本身已饱和（π³ 不提分辨率也到 AUC@30 85.90）。**推论：分辨率投入应该用几何完整性指标衡量，拿位姿榜看不出来。**

另一条同源佐证：ScanNet 只涨 13% 而 NYUv2 涨 44%，说明 **GT 质量本身就是可测增益的上界**。

**2026-08-04 独立佐证 + 细化（LSRM）**：[LSRM](../../papers/3d-reconstruction/2026-lsrm.md) 在完全不同的设定下（物体级、稀疏体素 SDF、Meta）复刻了同一分层，并把「吃分辨率的是哪一侧」再拆了一层——**宿主侧（体素 token）比来源侧（图像 token）更吃分辨率**：砍体素 token −0.25 dB，砍图像 token 只 −0.11 dB。含义是投分辨率预算应优先给**表示本身的容量**，而不是喂更高清的输入图。

这条同时把本节的可复核性提上来了：LSRM 代码（23195 行）与权重均可得，**这个分层结论可以独立重跑验证**，不再只能依赖 HD-VGGT 单篇的自报数字。

论证：[VGFM §3.11](visual-geometry-foundation-models.md) ｜ 证据强度：**论文级数字，但不可独立复核**（HD-VGGT 零开源已四路核实；且高分支的实际分辨率论文全文从未给出，与 VGGT 的对比混杂了分辨率/新增 9 个数据集/参数量/架构四个变量）

## 6. 预训练编码器的 latent 常有球面结构，当欧氏空间做生成会掉性能

LRFM 与 VGGT-World 构成一条完整的「现象 + 机制」证据链：

- **VGGT-World（现象）**：独立发现速度预测式流匹配在 VGGT latent 空间不稳定，但没给机制。
- **LRFM（机制）**：latent 定义为最后 DPT 头的输入，而每一路特征进头前都过一个 LayerNorm —— LayerNorm = 减均值（投影到零均值超平面）+ 缩放到固定范数（投影到球面），于是 latent **精确落在 $\mathcal{S}^{C-2}$ 上**；四路特征拼接 ⇒ 四个超球面的**乘积流形**。在 $\mathbb{R}^{4C}$ 上做欧氏流匹配会强迫概率路径穿过这些球的**低密度内部** → mode collapse 与解码歧义。

消融坐实：换回欧氏流匹配后 Table 5 每个指标都退化，外观受损最重（LPIPS 约 +44%、RGB FID 约 +29%）。

**可迁移面远大于这两篇** —— LRFM 引用的并行工作发现 DINOv2 embedding 同样在超球面上、需要黎曼流匹配才不 mode collapse。凡是要在冻结 backbone 的 latent 上做生成，先查归一化层把 latent 约束到了什么流形。

论证：[VGFM §3.13](visual-geometry-foundation-models.md) ｜ 证据强度：机制有 LRFM 的**论文级消融**支撑，但**「LRFM 的机制就是 VGGT-World 不稳的原因」这一步是本仓推断**（两篇互不引用）

## 7. 统一 benchmark 的数字与各方法自报数字不可混用

E3D-Bench 在统一协议下重跑了本方向多个方法，但它的口径**无法被独立复核**：仓库是确认的空壳（`git/trees/main?recursive=1` 返回 `truncated: false`，**仅 1 条 README.md**，1354 B），而论文两次承诺 "All code, evaluation scripts, and processed data will be publicly released"。

硬证据来自其 issue #2 —— **由 Video Depth Anything 的作者本人提出**，指出 benchmark 中 VDA 的数字与原论文不符并主动提供官方评测脚本，**至今无人回复**；同时 VDA 的 TUM-Dyn 行 AbsRel 1.101 却 δ<1.25 = 89.0，这两个数在数学上很难共存。

**三条使用规则**：(1) 每个数字都要标明来源是论文自报还是统一 benchmark，两者不能同表并列；(2) 三种对齐约定会显著改变绝对值，跨表引用前先核对齐方式；(3) 该口径不可复核这件事**使规则 1、2 更重要，不是更不重要**。

论证：[VGFM §3.12](visual-geometry-foundation-models.md) ｜ 证据强度：**论文级 + 第三方独立质疑**

**待办**：回查本仓已有 VGGT / CUT3R / Fast3R 分析里数字的来源出处，确认无混用。

## 8. 「有仓库链接」不等于「已开源」

本方向已撞到四个 **README-only 空壳**：E3D-Bench（仅 1 条 README.md）、Glob3R（仅 2399 B README，BibTeX 作者仍写 `Anonymous Authors`，**训练码甚至不在 TODO 承诺范围内**）、IGGT4D（项目页 Code/Checkpoint/Dataset 按钮是**无 URL 的占位符**）、Reloc-VGGT（正文仅标题一行）。

以及两个**反向**发现，说明这件事要双向核：

- **VGGT-World 的结论与初判相反** —— 论文正文/脚注/摘要页均无代码链接，但 GitHub 搜索定位到官方仓库 `SimonSun0810/VGGT-World`（创建于论文提交同日，README 作者与 BibTeX 吻合），含完整两阶段训练 + 4 个 eval 脚本 + OneDrive 权重 → 改判 `open_source: true`。**但** yaml 引用的 `data` 包在仓库中不存在（已 404 核实）→ 训练开箱不可跑。
- **AMB3R 的许可证是缺失而非宽松** —— `LICENSE`/`LICENSE.md`/`LICENSE.txt`/`NOTICE` 全部 404，按默认版权作者保留全部权利，比 CC BY-NC 更严。同类：OmniX（259 blob 无 LICENSE）。

**还有一种比「未开源」更需要标注的状态**：代码可跑但官方自承跑不出论文数字 —— VidMap 是 Apache-2.0、无需训练、可直接跑，README 却写 "Results differ from the paper due to a newer COLMAP revision, higher loop-closure loss weights"。

**一个已知的复现陷阱（Dens3R，论文没提）**：权重分叉 —— `unify.pth`（2.38 GB）是无内部数据版，`normal.pth`（1.75 GB）才对应论文法向指标。**用 unify.pth 复现 Tab. 1/6 不会对上。** 同篇还有许可证冲突：仓库 LICENSE 正文是 CC BY-NC-SA 4.0（继承 croco/dust3r/mast3r）而 ModelScope 模型页标 Apache-2.0，**按更严一侧处理**。

**2026-08-04 新增第三种形态：`training_open_source: true` 但训不出论文主结果。** 前两种是「空壳仓库」与「能跑但自承有偏差」（VidMap），这是第三种 —— 训练通路真实存在且是自有实现，**缺的是论文主打配置的那条路径**：

- **[iLRM](../../papers/3d-reconstruction/2025-ilrm.md)**：main 分支训练通路完整（`mode=="train"` → `trainer.fit`、四个自有损失实现、数据管线），但 `CrossAttention` 是 `nn.Linear(dim, dim)` 无 token uplifting，**只对应参考配置 (2,F,F)**；论文主打的 (V,H,F) 解耦变体在 `wide` 分支，而**该分支只有 `inference.py`/`finetune.py`、无训练脚本**；mini-batch cross-attention 两分支都无实现。权重侧同样只放了 2-view checkpoint，最强的 (8,H,F) 未发布。**记 `true` 没错，但直接按它复现主表会卡在移植上。**
- 同篇附带一个**罕见的许可倒挂**：代码两分支均无 LICENSE（= 保留全部权利），而 HuggingFace 权重标 MIT —— 通常是代码宽松权重受限，这里反过来。
- **[LSRM](../../papers/3d-reconstruction/2026-lsrm.md)** 是另一种卡点：代码 23195 行确实完整（含 Triton kernel、FSDP、四份损失 config 与论文式子逐项吻合），**障碍在数据与审批** —— 600K curated 3D 资产未发布且无生成脚本，权重 HuggingFace `gated: manual` 需人工审批，代码与权重同为 CC BY-NC 4.0 禁商用（与论文自述「工业级数字孪生」定位相冲突）。

**读 `training_open_source: true` 时该追问的**：训练脚本覆盖的是**论文主结果那个配置**，还是只覆盖某个参考配置？训练**数据**拿得到吗？这两问不成立时，`true` 只意味着「代码在」，不意味着「复现得出」。

一个反向记录（核完确认无问题也值得留）：LSRM 的 `LICENSE_MODEL` / `LICENSE_WEIGHTS` / `MODEL_LICENSE` 三个候选名实测全 404 → 许可证**未分叉**，代码与权重同一份。双份检查不是每次都会命中，记下来免得下次重复怀疑。

**2026-08-04 又一种反向：README 比仓库更悲观。** 前面所有实例都是「README 承诺了但仓库没有」，[RayDer](../../papers/3d-reconstruction/2026-rayder.md) 是第一个反过来的 —— README 明写 "training code coming soon"，但**文件树里已有可运行的 `train.py`**（21 KB，DDP + WebDataset/PyAV loader + `RayDerTrainingWrapper` + dynamic-state-dropout）。按文件树定 `true` 是对的，但要在正文写清它是 **minimal 训练循环**而非论文全量配方（缺 WSD 三段调度、感知损失权重、 $576^2$ 微调阶段）。

**所以核查口径应统一为「查文件树，不信 README」——双向都不信**：README 说有要验证，README 说没有也要验证。

**同篇还有一个比 `spdx_id` 更隐蔽的许可陷阱**：GitHub API 报 **`NOASSERTION`**，看着像「未声明许可」（按默认版权处理即可），实际 LICENSE.md 是 LMU/CompVis 自定义许可（SPDX `LicenseRef-LMU-CompVis-NC-Research-1.0`），**排除一切商用含商业研究**，且带署名与下游传染义务 —— 比「无许可」更需要主动读全文。HuggingFace 侧报 `license: other`，同样看不出内容。**`NOASSERTION` / `other` 都只意味着「机器没认出来」，不意味着「没有约束」。**

权重侧另一种不完整：RayDer 只发布了 L 档（743M），**XS/S/B 未发布 → 论文的缩放曲线无法用官方权重复核**。这与 iLRM 只发 2-view checkpoint 是同一类问题 —— **发布的权重档位决定了论文哪些主张可被独立验证**。

核实手法见 skill [`open-source-tracking`](../../.claude/skills/open-source-tracking/SKILL.md)（四路核法、`false` vs `n/a` 判据、许可证双份检查）。

## 9. 一旦地图里存了非几何断言，后端优化就成了新的一致性问题

本方向绝大多数工作只维护几何状态，这掩盖了一个结构性问题：**位姿被后端改写时，几何可以无痛重投影，离散断言不行。** 点图跟着新位姿重算即可；但「这个把手属于那个抽屉」这类断言一旦写死在世界坐标里，后端每次优化都可能让它悄悄失效——而且失效不报错，只是变成一条错边。

[Functional-SLAM](../../papers/3d-reconstruction/2026-functional-slam.md) 是本库第一篇正面处理它的工作，答案有两层，都可移植：

- **几何存在锚定关键帧的局部坐标系里**，全局位置每次从该锚帧最新位姿动态恢复，而不是一次写死世界坐标。这样后端一改历史位姿，存量语义节点的几何自动跟上。
- **离散断言不靠单帧提交，靠跨帧证据累积**：单帧只产生「支持度」，累加到足够且近期最优选择一致才提交成边。这治的是另一半问题——单帧视角下遮挡/重叠导致的归属歧义。

两层对应两种不同的失效源（后端改写 vs 单帧歧义），消融里因果分离得很干净：去掉时序边后验只影响边（triplet R@5 −9.59，node R@3 仅 −0.47），去掉节点稳定化则同时抬 ATE 和掉召回。

**这条判断的适用面远超功能场景图**：任何在流式几何管线上挂开放词表实例、物体级 ID、语义标签或拓扑关系的方法都会遇到同一问题。本库已入库的 [IGGT4D](../../papers/3d-reconstruction/2026-iggt4d.md) 维护开放词表实例分支，但它没有后端，因此尚未暴露这个问题——一旦给它接上位姿图优化就会撞上。

**同时记住一个负面证据**：附录 E 把基线统一换成 SAM3 前端后，离线方法的数字普遍**变差**（OpenFunGraph 在 SceneFun3D 上 node R@3 从 50.16 掉到 43.57），论文解释是离线管线与其原前端的输出分布（候选数量、框尺度、父子包含、尺寸过滤阈值）深度耦合。含义是**这一族方法的公开数字跨前端不可迁移**——本库任何「换前端做横向比较」的分析都得先验证这一点，不能默认换个更强的分割器就是公平升级。

论证：[Streaming 对比 §4.9](streaming-3d-reconstruction.md) ｜ 证据强度：**单篇 + 论文自报消融**（anchor 锚定与证据累积的收益只有本篇一组数字，未经第三方复现；前端耦合那条是论文自己做的对照实验，方向可信但幅度需重跑）

## 10. 谱系断裂：本方向已知的承重节点缺口

按「缺它则已入库论文挂不上根」排序（两篇独立诊断一致）：

- **P0**：Splatt3R / NoPoSplat（pointmap 线与 3DGS 线之间的缝 —— 缺它，已入库的 HunyuanWorld-Mirror 与 4D-LRM 都挂不上根）、**GS-LRM**（4D-LRM 直接前身；**2026-08-04 加权：它同时是 iLRM 的主要靶子，缺它 iLRM 的「相对算力 1 : 0.08」与「28.10 vs 28.65」两个核心断言没有参照系**）、**Long-LRM**（iLRM 540×960 主要对照 + 去畸变数据来源脚本出处）、**LIRM**（LSRM 的 +2.4 dB 是相对它算的，缺它同样悬空）、**GLOMAP**（§1 讨论经典后端能给到什么时无处可指，且是本方向优先级最高自建实验的一半）。
  - **这四篇构成一个连片缺口**：iLRM 与 LSRM（两篇 2026 新入库）的**主要靶子与主要对照全部不在库里**，「前馈 3DGS / LRM」这条支线目前是悬空的。补 GS-LRM + Long-LRM + LIRM 三篇的收益高于继续铺 Tier-2 新论文。
- **P1**：PixelNeRF / LRM / MVSNeRF（前馈 NeRF 根，LRM 同时是 4D-LRM 的根）、PixelSplat / MVSplat / AnySplat、IGGT(2510.22706)、4D-GS、VGGT4D / AnyUp / MoGe-2。
- **P2**：3D-free 分支与 mesh/SDF/occupancy —— **建议声明为范围边界，不留成无限欠账**。

**另有一处时间轴认知已修正**：本方向此前把「前馈范式」起点定在 2023 DUSt3R，**错了** —— 按「一次前向、跨场景泛化」的定义 PixelNeRF（2021）已满足，综述定在约 2020。DUSt3R 的正确定位是「前馈 + pointmap + 无位姿」这一支的起点。缺的不是一两篇而是**整段 2020–2022 前馈史**。

缺口全表与补齐路线：[development-survey.md](development-survey.md)

## 11. 优先级最高的自建实验

按「成本 ÷ 结论通用性」排序，均不需要训练：

1. **给现成前馈模型接经典全局 SfM 后端**（VGGT/DA3 + GLOMAP 或 Instant-SfM），测位姿提升与代价。**无需训练，结论跨论文通用**，同时填 Glob3R 空壳留下的空白 + 验证 §1 级联假设的前半段。
2. **VidMap 复现差异定位** —— 分别固定 COLMAP revision 与回环损失权重两个变量，定位 README 所说差异各占多少。许可宽松、无需训练，结论对所有引用 VidMap 数字的地方都有效。
3. **Trust3R 证据头迁移到 VGGT/DA3** —— 只训两个轻头（约 10.5 GPU·h），验证闭式不确定性是否与 backbone 无关。若成立，本方向所有前馈模型都能低成本获得可信度输出。
4. **query 间自注意力的第三次独立验证**（见 §3）—— 若三方一致，这条就可以当设计缺省，不必每篇重测。
5. **FM 模块单插开源 VGGT** —— HD-VGGT 声明的 w/o-FM 消融在五张表中都不存在，而 Feature Modulation 是 training-free 的

完整清单（含各条的注意事项）：[VGFM §4](visual-geometry-foundation-models.md)

## Sources

本文件不引一手论文，所有数字与论证均在以下 comparison 文件内，按 §x 索引：

- [visual-geometry-foundation-models.md](visual-geometry-foundation-models.md) —— §1/§2/§3/§4/§5/§6/§7/§8/§11 的论证处
- [streaming-3d-reconstruction.md](streaming-3d-reconstruction.md) —— §2/§4/§9 的论证处
- [development-survey.md](development-survey.md) —— §10 的缺口全表与时间轴
- [scene-representation-paradigms.md](scene-representation-paradigms.md) —— 表示范式分类
- 跨方向的工作方法（四路核法、arXiv id 核实、奖项核实）在 [`KB-MEMORY.md`](../../KB-MEMORY.md)
