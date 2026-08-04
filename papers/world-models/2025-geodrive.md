---
type: paper-analysis
title: "GeoDrive: 3D Geometry-Informed Driving World Model with Precise Action Control"
short_name: "GeoDrive"
year: 2025
venue: "arXiv"
arxiv: "2505.22421"
paper_url: "https://arxiv.org/abs/2505.22421"
pdf_url: "https://arxiv.org/pdf/2505.22421"
code: ""
github: "https://github.com/antonioo-c/GeoDrive"
open_source: false
license: ""  # 仓库无 LICENSE 文件
training_open_source: "false"
oss_last_checked: 2026-08-03  # 2026-08-03 复核：antonioo-c/GeoDrive 仍是空壳仓库——仓库体积仅 5KB，git tree 只有 1 个 blob（README.md），无 LICENSE。README 的 TODO List 中「Release inference code」与「Release model checkpoints」两项均未勾选，最后 push 2025-06-08，已停滞近 14 个月。arXiv Comments 仅写「code will be released at this https URL」，属承诺未兑现。60 stars，需持续追踪
direction: [world-models]
method_family: [video-diffusion-world-model, geometry-conditioned-generation, point-cloud-rendering, dual-branch-control, dust3r-based]
tasks: [driving-video-generation, action-controllable-generation, novel-view-synthesis, scene-editing]
datasets: [nuScenes, Waymo]
metrics: [FID, FVD, LPIPS, PSNR, SSIM, ADE, FDE]
status: analyzed
reproduction: none
confidence: medium
landmark: false
org: [Peking University, Li Auto, UC Berkeley]
key_idea: "不让扩散模型自己从 ego action 里悟出几何，而是把几何显式喂给它：先用 MonST3R 从首帧重建度量尺度点云，按用户给定的相机轨迹投影渲染出一段「几何正确但画质破碎」的引导视频，再用冻结的 CogVideoX-5B-I2V 通过一个轻量 condition encoder（仅占总参数 6%）把它精修成照片级视频。训练时额外用 2D 检测框把渲染里的车辆位置改成动态的（dynamic editing），弥合静态点云渲染与真实动态场景的差距。只用 5 小时 nuScenes 数据，就在轨迹跟随精度上大幅超过用 1740 小时数据的 Vista。"
supersedes: []
builds_on: [2025-monst3r, 2023-dust3r]
prerequisites: [basics-3d-geometry#camera-model, basics-3d-geometry#point-map, basics-3d-geometry#scale-ambiguity, basics-deep-learning#attention]
updated: 2026-08-03
---

# GeoDrive: 3D Geometry-Informed Driving World Model with Precise Action Control

<!--SECTION:prereq-->

## 前置知识

> 基础概念正文在 `learning/basics-*.md`，此处只说明「这篇论文哪里用到它」。仓库外的概念（视频扩散、latent diffusion、DiT、VAE、z-buffering、可微光栅化、FID/FVD/LPIPS、ADE/FDE、NVS、focal loss、3DGS）在下面就地解释，不另设锚点。

- [相机模型](../../learning/basics-3d-geometry.md#camera-model) — **本篇的核心工具，不懂这个就读不懂 3.2 节**。GeoDrive 的「动作条件」不是一串数字，而是「把点云按用户给的外参 $(R\_t, T\_t)$ 与焦距 $f\_t$ 做透视投影得到的图像」。整篇论文的立论——渲染图比数值控制向量是更强的控制信号——完全建立在「相机参数 → 像素位置」这个确定性映射上。式（3）里的投影算子 $\pi$、3.2 节的 $p\_i = (f\_t P\_i^{cx}/P\_i^{cz} + W/2, \dots)$ 都是标准针孔模型的直接写法。
- [深度图 vs 点图（point map）](../../learning/basics-3d-geometry.md#point-map) — MonST3R 的输出 $O_t^{i,j} \in \mathbb{R}^3$ 就是点图：每个像素直接给一个 3D 坐标，而不是给一个深度标量。点图表示的好处正是本篇要的：加上颜色就直接是彩色点云，可以立刻投影渲染，不需要先反投影再重建。
- [尺度不确定性（scale ambiguity）](../../learning/basics-3d-geometry.md#scale-ambiguity) — **这条决定了本篇的卖点能不能成立**。论文反复强调 metric-scale（度量尺度）与「meter-level trajectory control」。若重建只有相对尺度，用户说的「左移 3 米」就无从落地——「3」是相对哪个单位的 3？MonST3R 给出度量尺度点云，才使得「left@3m / up@3m」这种以米为单位的轨迹指令有确定语义。反过来说，NVS 实验里还得「 LiDAR 点云的深度尺度对齐原始轨迹」（附录 B.3），这暴露了单目度量尺度并非完全可信。
- [Transformer 与自注意力](../../learning/basics-deep-learning.md#attention) — 出现在两处。一是 MonST3R 的 decoupler：用**可学习 prompt token 去拆分注意力图**，静态 token 关注大平面、动态 token 关注紧凑运动区，从而把静态几何与运动物体分离（3.1）。二是主干 DiT 本身就是注意力堆栈，式（4）的注入点是「某层的特征输出」，而层间信息流全靠注意力；论文说的「时序连贯性自然来自视频 transformer 的动态建模能力」，指的就是时空注意力在跨帧上的作用。

**就地补的外部概念**（后文直接用，不再解释）：

- **视频扩散模型 / latent diffusion（LDM）**：扩散模型学一条把高斯噪声搬到数据分布的路径（前向加噪 $x\_t = \alpha\_t x\_0 + \sigma\_t \epsilon$，反向用网络 $\epsilon\_\theta$ 逐步去噪）。LDM 不在像素空间做，而是先用一个**冻结的 VAE 编码器** $\mathcal{E}$ 把视频压成低维潜张量 $z = \mathcal{E}(x)$，全部扩散过程在潜空进行，最后用解码器 $\mathcal{D}$ 解回像素。本篇的 $z\_t$ （noisy latent）、 $z\_R$ （渲染视频的潜）、 $\hat{I}\_t = \mathcal{D}(z\_t^{(0)})$ 都在这个框架下。
- **DiT（Diffusion Transformer）**：把扩散去噪网络从 U-Net 换成 Transformer。本篇基座 CogVideoX-5B-I2V 就是一个图像到视频的 DiT， $M$ 层，式（4）在其中若干层的输出上做残差式注入。
- **VAE（变分自编码器）**：这里只当「图像/视频 ↔ 潜表示」的压缩编解码器用，全程冻结，不训练。Figure 2 里三个 VAE 方块（编码噪声输入、编码参考帧、编码渲染视频）都标着雪花。
- **z-buffering（深度缓冲）**：点云投影时多个 3D 点可能落到同一像素，z-buffer 为每个像素记录当前最近点的深度，后来的点若更远就丢弃。这是处理遮挡的标准图形学手段，本篇用它保证渲染图里前景挡住背景。
- **可微光栅化器（differentiable rasterizer）**：把 3D 图元投影成像素、且投影过程对输入参数可求导的渲染器。本篇训练时用它生成渲染条件（4.1 节明确写了 differentiable rasterizer），但要注意——**梯度并不需要回传到点云**，因为 MonST3R 是冻结的现成模型，可微性在这里不是必需，更像是工程上顺手用了现成库。
- **FID / FVD / LPIPS / PSNR / SSIM**：PSNR/SSIM 是逐像素/逐结构的重建保真度，需要 GT 对齐；LPIPS 用深度特征衡量感知相似度（越低越好）；FID 比较生成帧与真实帧在 Inception 特征空间的分布距离，**只看单帧画质、对时序完全不敏感**；FVD 换成视频特征网络，**同时惩罚时序不一致**（闪烁、结构跳变）。FID 与 FVD 可以互相背离，本篇消融表就是典型例子。
- **ADE / FDE（Average / Final Displacement Error）**：本篇用它们量化**轨迹跟随精度**——把生成视频重新跑一遍 MonST3R 估出相机轨迹 $\hat{y}\_t$，与条件轨迹 $y\_t$ 比： $\text{ADE} = \frac{1}{T}\sum\_t \|y\_t - \hat{y}\_t\|\_2$， $\text{FDE} = \|y\_T - \hat{y}\_T\|\_2$ （式 6）。注意这个度量本身依赖 MonST3R，与本文的生成条件同源，属于**自评自**的口径（见 5 节）。
- **NVS（novel view synthesis，新视角合成）**：给定观测，渲染出未观测过的相机位置看到的画面。本篇的 NVS 设定是把原始轨迹**水平平移 3 米**（左/右）或上移 3 米，因此没有 GT，只能报 FID/FVD。
- **focal loss**：为类别极不平衡的分类问题设计的损失，通过 $(1-p)^\gamma$ 因子压低易分样本的权重。MonST3R 用它训练置信图 $D_0$，对抗「序列内有效匹配远少于无效匹配」的不平衡。
- **3D Gaussian Splatting（3DGS）/ StreetGaussians**：用一堆带位置、协方差、颜色、不透明度的 3D 高斯球表示场景，通过 splatting 光栅化渲染，**需要对每个场景单独优化数分钟到数十分钟**。StreetGaussians 是它在动态街景上的代表工作（静态背景 + 动态车辆分别建模）。本篇把它当 NVS 基线，但两者的口径本质不同：**逐场景优化 vs 零样本前馈**。
- **零样本前馈（zero-shot feed-forward）**：模型只在 nuScenes 上训练，直接拿去跑 Waymo，不做任何 per-scene 优化或微调，一次前向出结果。

<!--SECTION:conclusion-->

## 结论先行

- **一句话定位**（证据：论文 1 节 + 2 节 Related Work 末段）：GeoDrive 的全部主张可以压成一句——**动作条件不该以数字形式塞进骨干网络，而该先渲染成图像再喂进去**。Vista / GAIA / Terra 把控制向量直接注入生成骨干，论文批评这类信号「没有 grounded 在视觉潜空间里」，因此控制弱、易漂移、需要极大数据才收敛。GeoDrive 把「向左 3 米」这条指令变成一张几何正确的渲染图，条件与被条件的东西在同一个模态、同一个潜空间里，控制信号自然强得多。
- **系统是三段式，而且只有中间那段是新的**（证据：3.1-3.3）：① 冻结的 MonST3R 从**单张**参考帧重建度量尺度彩色点云；② 按用户轨迹投影渲染出「几何正确但画质破碎」的引导视频，并用 2D 检测框做 dynamic editing 让车辆动起来；③ 冻结的 CogVideoX-5B-I2V 通过一个轻量 condition encoder 把它精修成照片级视频。①③ 都是现成组件，真正属于本文的贡献集中在②与③的注入方式。
- **只训 6% 参数，5 小时数据打赢 1740 小时**（证据：Table 1 + 4.1 节 + 附录 B.1/B.2）：condition encoder 只克隆预训练 DiT 的**前两层**，占骨干参数 6%；训练 28,000 步、lr 1e-5、8×A100-80G 跑 4 天、共 25,109 个 video-condition 对。相比 Vista 的 1740 小时数据，训练数据少 **99.7%**，而 Table 1 七项指标全胜。**我的解读**：几何被显式给出之后，模型不再需要用海量数据去隐式学「相机怎么动、世界就怎么变」这条映射——数据效率的提升几乎全部来自这个「不用学的部分被外包了」。
- **优势最大的是可控性，不是画质**（证据：Table 1 + Table 4）：Table 1 里 ADE 1.62 vs Vista 2.77（-41%）、FDE 3.1 vs 5.28（-41%），是全表最大的相对差距；而 FID 7.17 vs 8.35（-14%）、LPIPS 0.303 vs 0.351（-14%）只是中等幅度。更直接的证据在消融表：**完整模型在 FID 和 FVD 上都不是最好的**（见下条）。
- **消融表暴露了一个论文没解释的反常现象**（证据：Table 4，⚠️ 论文正文对此零解释）：`w/o D.E.` 的 FID 7.01 **优于**完整模型 7.17；`w/o dual-branch` 的 FVD 74.76 **明显优于**完整模型 85.22。完整模型只在 ADE 上压倒性领先（1.62 vs 3.68 / 3.45）。**我的推断**：两个组件的价值几乎全在动作可控性而非画质上；dynamic editing 让训练分布更贴近真实动态，但编辑本身会引入拉伸、重影这类瑕疵（Figure 3 底行的车辆已经明显模糊变形），画质因此小幅受损。`w/o dual-branch` 的表注写明是「调整输入通道以适配渲染并**微调骨干**」，即解冻了 CogVideoX——画质不再受冻结骨干约束、FVD 自然更好，代价是丢掉预训练可控性与 6% 参数的经济性。**所以冻结策略本质上是在拿画质换可控性与训练成本**，这个 trade-off 论文没有明说。
- **Waymo NVS 不是全胜，论文措辞与数据有出入**（证据：Table 3 vs 4.3 节文字，⚠️）：GeoDrive 在 Left@3m 的 FID 上 **67.13 输给** StreetGS 的 63.84，只在另外三项（Left FVD、Right FID、Right FVD）领先。但正文写的是「our method achieves lower (and thus better) FID & FVD scores compared to the reconstruction-based baselines」——这句话与 Left@3m FID 那一格不符。此外这组比较的**口径本身不对等**：GeoDrive 是只训过 nuScenes 的零样本前馈，StreetGS 是逐场景优化的重建方法，两者的计算预算与信息量差了几个数量级。
- **能控别的车，这是与 Vista / GAIA 的一条硬性能力差**（证据：3.2 节 + 4.4 节 + Figure 7）：给定其他车辆的 2D 框序列，就能在渲染阶段把它们摆到指定位置，从而控制它们的运动轨迹。论文明确说这是 Vista 和 GAIA「fail to achieve」的能力。⚠️ 但要注意工程条件：**dynamic editing 训练时必需、推理时可选**（Figure 3 标注），且为公平比较，Table 1 的轨迹跟随实验里**没有开物体控制**（附录 B.3）。
- **开源承诺未兑现，当前无法复现**（证据：2026-08-03 复核）：`antonioo-c/GeoDrive` 仓库体积仅 5 KB，git tree 只有 README.md 一个 blob，无 LICENSE。README 的 TODO List 里「Release inference code」与「Release model checkpoints」两项**均未勾选**，最后 push 停在 2025-06-08，已停滞近 14 个月。60 stars。arXiv Comments 只写「code will be released at this https URL」。这是本仓库 world-models 方向里典型的「方法可读、代码不可得」条目。

<!--SECTION:problem-->

## 1. 这篇论文解决什么问题？

**问题定义**。给定一张初始参考图像 $I\_0 \in \mathbb{R}^{H \times W \times 3}$ 与一条用户指定的 ego 车辆轨迹 $\{C\_t\}\_{t=1}^{L}$ （一串相机配置，含旋转、平移、焦距），合成一段**严格沿这条轨迹行驶**的、照片级真实的未来视频。

- 输入：单张前视图像 + 相机位姿序列（可选：场景中其他车辆的 2D 检测框序列）。
- 输出：25 帧、480×720 的驾驶视频。
- 关键要求：**轨迹要能被精确执行，而不是「大致朝那个方向」**，而且轨迹可以是训练分布外的（左移 3 米、上移 3 米、甚至倒车）。

**论文给可靠驾驶世界模型开的三条标准**（1 节）：① 静态基础设施与动态 agent 上的刚性时空一致性；② 对 ego 轨迹的 **3D 控性**；③ 非 ego agent 的运动符合运动学约束。

**已有两条路线各自的死结**（1 节 + 2 节 Related Work，这是本篇立论的全部）：

- **稠密标注条件式**（DriveDreamer、DrivingDiffusion 等）依赖 HD-map 序列与长段 3D 框轨迹来换取可控性。论文的批评很直接：这类方法「only reproduce prescribed motions without truly understanding vehicle dynamics」——它们能复现你规定的运动，但不理解车辆动力学；而且标注成本极高，限制了可扩展性。
- **数值动作向量条件式**（Vista、Terra、GAIA-1/2）把原始控制向量直接注入生成骨干。论文的批评是核心论点：**控制向量没有显式 grounded 在视觉潜空间里**，因此动作信号弱、控制不稳定、需要更大的训练集才收敛。附录 C.1 给了最直观的证据——喂一条倒车轨迹，Vista 只会继续往前开，因为倒车在训练数据里极罕见，隐式动作控制无法泛化；GeoDrive 则先往前再往后，因为渲染图直接把「后退」画了出来。

**GeoDrive 的答案**：不让扩散模型自己从动作里悟出几何，而是把几何算出来画成图再喂进去。用论文的原话，这是一个 **hybrid neural-geometric framework**——先从单目输入建 3D 结构先验，再沿用户轨迹做投影渲染得到「geometrically grounded conditioning signals」，最后用视频扩散把这些投影精修。

**目标场景**（Figure 1 的四格已经把应用面画完了）：轨迹一致的未来预测、训练分布外的新轨迹泛化（left@3m / up@3m / reverse）、物体编辑（增删替换车辆）、物体轨迹控制（指定其他车怎么走）。4.4 节还多给一条：为 VLA 规划器提供交互式仿真环境，让它逐条模拟候选轨迹的后果，迭代到最优决策。

![图：GeoDrive 的四类能力总览。左上「3D Geometry Consistent Generation」——给定输入帧与 GT 轨迹，生成结果与 GT 视频逐帧对齐；左下「Novel Trajectory Generalization」——同一输入帧配 left@3m / up@3m / reverse 三条训练分布外轨迹，各自生成对应视角的未来；右上「Object Editing」——把场景里的蓝色轿车替换成红色卡车后继续预测未来；右下「Object Trajectory Control」——用 2D 框指定前方车辆的转向轨迹并生成对应结果。来源：arXiv 2505.22421, GeoDrive: 3D Geometry-Informed Driving World Model with Precise Action Control（Figure 1）](../../assets/world-models/2025-geodrive/teaser.png)

**与现有方法的本质差异**：Vista 那条路线是「让网络学会 action → pixel 的映射」，GeoDrive 是「用几何把 action 直接算成 pixel，网络只负责把粗糙像素修好」。前者把几何当成需要学的知识，后者把几何当成可以调用的工具。这个差别决定了两者的数据需求量、分布外泛化能力、以及可控粒度都不在同一个量级上。

<!--SECTION:overview-->

## 2. 方法概览

**核心想法一句话**：把动作条件「编译」成视觉条件——用现成的几何模型把单张图变成度量尺度点云，按用户轨迹投影出一段几何绝对正确、画质绝对糟糕的引导视频，再用冻结的大视频扩散模型把它「翻译」成照片级画面。几何正确性由投影几何保证（不学），照片真实感由预训练模型保证（不训），只有中间「怎么把引导视频喂进去」这一环需要学。

**一句话 pipeline**：

单张参考帧 $I\_0$ （复制一份以满足 MonST3R 跨视图匹配）→ 冻结 MonST3R 出点图 $\{O\_t\}$ 与置信 $\{D\_t\}$ → 按 $\tau = 0.65$ 过滤得彩色点云 $P\_0$ → 沿用户给的 $\{C\_t\}$ 逐帧透视投影 + z-buffering → 静态渲染 $\{\tilde{I}\_t\}$ → 用 2D 车辆框改写车辆位置（dynamic editing）→ 动态渲染 → 冻结 VAE 编码成 $z\_R$ → 与 noisy latent $z\_t$ concat → condition encoder $\gamma\_\phi^{enc}$ （DiT 前两层的克隆，唯一可训模块）→ 特征经零初始化线性层 $W$ 残差注入冻结 DiT 的对应层 → 冻结 VAE 解码器出最终视频 $\hat{I}\_t$。

**三个必须一起看的设计选择**：

1. **为什么显式给几何而不是让扩散自己悟**：因为「相机怎么动、像素怎么变」是一个**有闭式解的确定性问题**，交给网络学是浪费。让网络学它的代价是需要海量数据覆盖各种轨迹（Vista 的 1740 小时），而且分布外轨迹（倒车）必然失效。算出来喂进去的代价只是一个渲染器，收益是 99.7% 的数据节省与任意轨迹的泛化。
2. **为什么冻结骨干只训 6% 参数**：CogVideoX-5B-I2V 的照片级真实感是在海量视频上预训练出来的资产，全量微调 25,109 对驾驶数据必然损伤它（也就是灾难性遗忘）。冻结骨干把这份资产原封保住，让新学的东西全部集中在「读懂渲染条件」这一件事上。论文的表述是「maintain the pre-trained model's photorealism and gain precise camera control」——两件事同时要，只有冻结 + 旁路才做得到。
3. **为什么渲染必须是动态的而不是静态的**：只用首帧点云 → 渲染出的场景全程静止 → 与真实驾驶场景（车辆持续运动）存在**显著分布差异**。如果拿静态渲染去条件化、却用真实动态视频做监督，模型会被迫学会「无视条件里静止的车、自己编一个动的出来」，这恰恰摧毁了条件的可信度。dynamic editing 就是为了消掉这个 gap（3.2 节的 Limitations of Static Rendering 段落把这条动机写得很清楚）。

<!--SECTION:arch-->

### 2.1 架构解析

![图：GeoDrive 训练流程总览。左侧冻结的 MonST3R 从参考帧序列得到首帧点云与相机轨迹；点云沿轨迹渲染出 Dynamic Aware Renders；上路是加了高斯噪声的 noisy latent、中路是参考帧、下路是渲染视频，三者各经一个冻结 VAE 编码后按图中的 C（concat）汇合；唯一带火焰标记（可训练）的橙色 Condition Encoder 吃 concat 结果，其输出以箭头形式注入冻结的 Video Diffusion Transformers 的多个层；右端冻结 VAE 解码出最终视频。右下小图单独说明 Dynamic Aware Rendering：static renders 加上 vehicle positions（红框）后得到 dynamic renders。来源：arXiv 2505.22421, GeoDrive: 3D Geometry-Informed Driving World Model with Precise Action Control（Figure 2）](../../assets/world-models/2025-geodrive/pipeline.png)

**模块分解表**

| 模块 | 来源 | 输入 | 输出 | 训练状态 | 在系统里的角色 |
|---|---|---|---|---|---|
| MonST3R | 现成（[MonST3R](../3d-reconstruction/2025-monst3r.md)，ICLR 2025） | 复制成两帧的参考图 $I\_0$ （推理时）/ clip 全部帧（训练时） | 点图 $\{O\_t\}$、置信 $\{D\_t\}$、相机位姿 $\hat{C}\_t$ | **冻结** | 提供**度量尺度**几何脚手架与训练用的 GT 轨迹 |
| 置信过滤 | 本文（阈值 $\tau = 0.65$ ） | $O\_0$、 $D\_0$、 $I\_0$ | 彩色点云 $P\_0$ | 无参数 | 剔掉不可靠重建点，避免噪点污染渲染 |
| 投影渲染器 | 现成（可微光栅化） | $P\_0$、用户轨迹 $\{C\_t\}$ | 静态渲染 $\{\tilde{I}\_t\}$ | 无参数 | 把动作指令**编译**成图像；深度裁到 $[0.1, 100]$ m，z-buffer 处理遮挡 |
| Dynamic Editing | **本文核心贡献** | 静态渲染 + 车辆 2D 框序列 | 动态渲染 $R$ | 无参数 | 消除「静态渲染 vs 动态真实场景」的分布差；顺带获得他车轨迹控制能力 |
| VAE 编码器 $\mathcal{E}$ | CogVideoX 自带 | 动态渲染 / 参考帧 / 噪声视频 | 潜表示 $z\_R$、 $z\_t$ 等 | **冻结** | 压到潜空间，让条件与被条件在同一空间 |
| Condition Encoder $\gamma\_\phi^{enc}$ | 本文（借鉴 VideoPainter） | $[z\_t, z\_R]$ concat | 每两层一组的条件特征 | **唯一可训（骨干参数的 6%，克隆 DiT 前两层）** | 从渲染里抽出背景与几何线索 |
| 零初始化线性层 $W$ | 本文 | condition encoder 特征 | 残差项 | 可训（属 encoder 一侧） | 训练早期输出恒为 0，防止噪声塌陷 |
| DiT 骨干 $\delta_\phi$ | CogVideoX-5B-I2V | noisy latent + 条件注入 | 去噪后潜表示 | **冻结** | 提供照片级真实感与时序动态建模 |
| VAE 解码器 $\mathcal{D}$ | CogVideoX 自带 | $z\_t^{(0)}$ | 最终视频 $\hat{I}\_t$ | **冻结** | 潜 → 像素 |

**数据流（训练时，与 Figure 2 一致）**

三条支路在潜空间汇合，这是本篇架构最需要看清的地方：

1. **噪声支路**：GT 视频经 VAE 编码后加高斯噪声，得 $z_t$。这是扩散过程要去噪的对象。
2. **参考帧支路**：参考帧经 VAE 编码，走 CogVideoX-I2V 原生的 image-to-video 条件通路。**这条支路本文没改**，属于基座能力。
3. **渲染支路**：动态渲染经 VAE 编码得 $z\_R$，与 $z\_t$ concat 后送进 condition encoder。这是本文新增的通路。

condition encoder 的输出不是直接替换骨干特征，而是**加**上去（式 4 是残差形式），且只加到部分层——`i // (M/2)` 这个索引映射决定了哪个 encoder 层管哪些骨干层（详见 2.3）。

**三个设计理由的展开**

**为什么显式给几何，而不是让扩散自己悟？** 关键在于「哪些知识值得学」。给定点云与相机参数，「这个 3D 点落在哪个像素」是一个初中几何题， $\pi(C_t P)$ 一行就算完。让 5B 参数的网络从数据里逼近这个函数，等于用统计方法拟合一个已知的解析函数——数据要海量，精度还不保证，分布外必崩。论文的实验从两侧都验证了这点：正面是 5 小时打 1740 小时，反面是附录 C.1 的倒车轨迹（Vista 完全不会，GeoDrive 直接照做）。**这条推理的适用边界要看清**：只有当条件与目标之间存在确定性几何映射时，这套「算出来喂进去」才成立；场景语义、他车意图、光照变化这些没有闭式解的部分，仍然只能靠扩散模型学。

**为什么冻结骨干只训 6% 参数？** 三层理由。① **保资产**：预训练照片真实感是 CogVideoX 在大规模视频上学到的，25,109 对驾驶数据不足以支撑全量微调而不损伤它。② **保可控性**：论文这句「maintain the pre-trained model's photorealism and gain precise camera control」暗含一个假设——骨干已经会画视频，缺的只是「听指挥」，所以只需要在旁边加一个翻译官。③ **省成本**：6% 参数 + 28,000 步 + 8×A100 四天，对一个 5B 模型来说是极低的预算。**但要注意代价**：消融里 `w/o dual-branch`（解冻骨干微调）的 FVD 74.76 比完整模型 85.22 更好，说明冻结确实压住了画质上限（详见 4.1）。

**为什么 $W$ 要初始化为零？** 这是 ControlNet 系工作的标准技巧，论文给的理由是「prevent noise collapse in early training」。展开讲：训练第一步时 condition encoder 的参数是随机的（虽然克隆了 DiT 前两层，但输入通道变了、且要接一个新的输出投影），它输出的特征相当于结构化噪声。如果直接加进冻结骨干的中间特征，会把一个本来能正常去噪的模型瞬间打乱，梯度信号变成「先把骨干被破坏的部分补回来」而不是「学会读条件」。 $W = 0$ 让模型在第 0 步与原始 CogVideoX 完全等价，随后 $W$ 从零逐渐长出来，条件影响是**平滑增强**的。这个设计与冻结骨干是配套的——正因为骨干不能改，注入端才必须温和。

<!--SECTION:principle-->

### 2.2 核心原理

![图：Dynamic Edit 设计对比。顶行 GroundTruth——白色轿车在后续帧中逐渐驶近、在画面里显著变大；中行 Default rendering（论文标注为 ViewCrafter、Gen3C 那类做法）——只用首帧点云投影，白车始终停在原地，红框标注「Misaligned vehicle motion」；底行 Dynamic rendering（本文）——额外输入 Vehicle bounding-boxes（标注为 Required during training; Optional during inference），白车位置被按框序列改写，红框标注「Aligned vehicle motion」，与 GT 的运动趋势一致。可以看到底行被编辑过的车辆本身有明显模糊与拉伸痕迹。来源：arXiv 2505.22421, GeoDrive: 3D Geometry-Informed Driving World Model with Precise Action Control（Figure 3）](../../assets/world-models/2025-geodrive/dynamic-edit.png)

**为什么这套方法 work——三层机制**

**第一层：条件与被条件在同一个模态、同一个潜空间。** 这是全篇最本质的一点。扩散模型的 cross-attention / 特征注入本质上是在潜空间做特征对齐，如果条件是一个 6 维向量 $(R, T)$，它必须先被某个 MLP 投影到潜空间，而这个投影关系是**要从数据里学的**——网络得学会「这 6 个数字对应到画面里就是所有像素按某种视差场移动」。而 GeoDrive 的条件已经是一张图，经过同一个 VAE 编码器压到同一个潜空间，与 $z_t$ 直接 concat。**「哪块像素该在哪」这件事在条件里已经是空间对齐的了**，网络只需要做局部的外观修复，不需要做全局的空间推理。

**第二层：几何一致性是「结构性保证」而非「学习目标」。** 生成的所有帧共享同一个点云 $P_0$，投影用的是同一套几何。这意味着不同帧看到的建筑物、路面、树木在 3D 中是**同一批点**，跨帧一致性不是靠损失函数惩罚出来的，而是构造上就成立的。论文在 4.2 节末尾提到「thanks to our 3D geometric condition, the building structure remains exactly the same across generation」——这个 exactly 是几何给的，不是学出来的。同理，Vista 那类方法的跨帧一致性只能靠时序注意力软性维持，长序列必然漂移。

**第三层：dynamic editing 消掉的是一个训练时的条件-目标失配。** 这一层的逻辑比表面上更微妙，值得展开。假设不做 dynamic editing：条件是全程静止的渲染，监督目标是真实的动态视频。模型在这种数据上学到的最优策略是**部分忽略条件**——因为条件里那辆静止的车与目标里那辆运动的车矛盾，模型必须学会「条件里的车位置不可信，得自己编」。而一旦模型学会了「条件的某些部分不可信」，这种不信任会溢出到本该信任的部分（静态背景、ego 运动），整体控制强度被削弱。dynamic editing 把条件里的车也摆到正确位置，条件与目标一致，模型可以无保留地信任条件。**这条推理与消融表的现象吻合**：`w/o D.E.` 的 ADE 是 3.68 而完整模型是 1.62——差了两倍多，恰恰是「控制强度」这个维度。

**关键归纳偏置**

1. **投影几何作为硬先验**：世界是 3D 的、相机运动导致的画面变化服从透视投影。这个偏置被以「渲染图」的形式注入，是**不可绕过的硬约束**（模型只能在渲染的基础上修，改不了大结构）。
2. **首帧点云足以覆盖短时未来的静态结构**：25 帧（约 2 秒）内 ego 车的位移有限，首帧看到的静态场景足以支撑这段渲染。这个偏置对长时序**必然失效**（走出首帧视野范围就没点了），是本篇不能做长视频的根本原因。
3. **动态物体可以近似为刚性 2D 位移**：dynamic editing 只在图像平面按 2D 框改写车辆位置，不改车辆的 3D 姿态、不重渲染朝向。这是一个粗糙但够用的近似——Figure 3 底行被编辑的车确实出现了模糊拉伸，说明这个近似有代价。
4. **预训练视频模型已具备照片真实感与时序动态，只缺可控性**：冻结骨干这一决定完全建立在这个偏置上。它大体成立，但消融显示解冻后 FVD 更好，说明「只缺可控性」这个判断偏乐观。

**与 Vista 那类「纯从 action 隐式学几何」的本质区别**

这不是「条件形式不同」这种表面差异，而是**任务被分解到了不同的地方**：

| | Vista / GAIA / Terra | GeoDrive |
|---|---|---|
| 「动作 → 画面变化」这个映射 | **网络要学** | **几何算出来，网络不学** |
| 需要多少数据 | 大（1740h）。因为要覆盖各种轨迹分布 | 小（5h）。只需覆盖「破碎渲染 → 照片画面」这一个映射 |
| 分布外轨迹（倒车） | **失败**（附录 C.1：Vista 只会往前开） | 成功。渲染器对任意轨迹都能算 |
| 跨帧几何一致性 | 靠时序注意力软性维持 | 共享同一点云，构造上成立 |
| 控制粒度 | 整体运动方向 | **米级**，且可分别控 ego 与他车 |
| 失效模式 | 控制漂移、结构不连贯 | 渲染空洞、点云错误传导（见 5 节） |

一句话概括：**Vista 把几何当成需要从数据里学的知识，GeoDrive 把几何当成可以直接调用的工具**。前者的上限受数据规模制约，后者的上限受几何模型（MonST3R）精度制约。这个差别也解释了为什么 GeoDrive 的局限清单第一条就是「依赖 MonST3R 的深度与位姿估计精度」——它把风险从「数据不够」搬到了「上游模型不准」。

<!--SECTION:formula-->

### 2.3 关键公式解析

**（1）MonST3R 前馈：一次拿到点图与置信**

$$\{O_t\}_{t=0}^{T}, \ \{D_t\}_{t=0}^{T} = \text{MonST3R}\big(\{I_t\}_{t=0}^{T}\big)$$

- $\{I\_t\}\_{t=0}^{T}$：输入 RGB 帧序列。训练时是完整 clip；**推理时只有一张 $I\_0$，论文的做法是把它复制一份**凑成两帧，以满足 MonST3R 的跨视图匹配要求。
- $O_t^{i,j} \in \mathbb{R}^3$：第 $t$ 帧像素 $(i,j)$ 的 3D 坐标，**处在度量空间**（metric space，单位是米）。这就是点图表示——不是深度标量而是完整 3D 坐标。
- $D_t^{i,j} \in [0,1]$：该像素的重建可靠度。MonST3R 用 **focal loss** 训练这张置信图，理由是序列内有效匹配远少于无效匹配，普通交叉熵会被大量易分的无效样本淹没。
- 「跨视图特征匹配」（cross-view feature matching）是 MonST3R 继承自 DUSt3R 的机制：两支 ViT 分支通过交叉注意力互看，把两帧的信息融进同一坐标系下的点图预测。

**（2）置信过滤得彩色点云**

$$P_t = \big\{ (O_t^{i,j},\ I_t^{i,j}) \ \big|\ D_t^{i,j} > \tau \big\}$$

- 每个保留下来的元素是一个「3D 坐标 + RGB 颜色」的二元组，即**彩色点**。颜色直接取原图对应像素，没有任何外观建模。
- $\tau$ 是置信阈值，**典型值 0.65**。这个阈值是一个直接的质量-密度权衡：调高则点更可靠但空洞更多（渲染图更破碎），调低则覆盖更全但噪点会被投影成飞点。论文没有给这个阈值的消融，**这是一个未核实的敏感超参**。
- 实际系统里只用 $t = 0$，即 $P_0$ 作为「几何脚手架」（geometric scaffold）。

**（3）只用静态匹配求相机位姿**

$$\hat{C}_t = \arg\min_{C_t} \sum_{(i,j) \in F_{static}} \big\| \pi(C_t O_t^{i,j}) - p_t^{i,j} \big\|_2^2$$

逐符号：

- $C_t$：待求的第 $t$ 帧相机位姿（外参）。
- $O\_t^{i,j}$：3D 点； $C\_t O\_t^{i,j}$ 把它变换到相机坐标系。
- $\pi$：**透视投影算子**，把相机系 3D 点映射到图像平面 2D 坐标（就是前置知识里的相机模型）。
- $p_t^{i,j}$：该点在第 $t$ 帧被观测到的 2D 像素位置。
- 目标函数是标准的**重投影误差平方和**，形式上就是一个小规模 bundle adjustment，但只优化位姿、点固定。
- $F\_{static}$ （**这是全式的关键**）：只有被判定为静态的特征匹配才进求和。为什么必须这样？因为重投影误差的前提是「同一个 3D 点在不同帧被观测」，运动物体违反这个前提——它在两帧之间自己动了，把它的匹配纳入优化会把物体运动误算成相机运动。
- 静态/动态的划分来自 MonST3R 的 **transformer-based decoupler**：它处理参考帧的初始特征（这些特征已被跨视图上下文丰富过），用**可学习 prompt token 拆分注意力图**——静态 token 关注大平面（路面、墙面），动态 token 关注紧凑的运动密集区域（车、人）。
- 论文称此策略在动态城市场景下比传统 SfM 降低位姿误差 **38%**。⚠️ **这个 38% 是引用 MonST3R 原文 [81] 的数字，不是 GeoDrive 的实测**，不要当成本篇的实验结果。

**（4）点云投影渲染**

刚体变换到相机系： $P_i^c = R_t P_i^w + T_t$，然后透视投影：

$$p_i = \left( \frac{f_t P_i^{cx}}{P_i^{cz}} + \frac{W}{2}, \ \ \frac{f_t P_i^{cy}}{P_i^{cz}} + \frac{H}{2} \right)$$

- $C_t = (R_t, T_t, f_t)$：**用户给定**的相机配置——旋转、平移、焦距。这就是「动作指令」的全部内容，米级、可任意指定。
- $P\_i^w$ 是世界系 3D 点， $P\_i^c = (P\_i^{cx}, P\_i^{cy}, P\_i^{cz})$ 是相机系坐标。
- 除以 $P_i^{cz}$ 就是透视除法（近大远小的来源）；加 $W/2, H/2$ 是把原点从图像中心平移到左上角，即主点位于图像正中的简化假设。
- **有效深度范围 $P_i^{cz} \in [0.1, 100.0]$ 米**：太近的点（<0.1 m）会因除以接近零的深度而爆炸，太远的点（>100 m）深度不可靠且对画面贡献小。这个 100 m 上限意味着**远处天空与远景在渲染里是空的**，只能靠扩散模型编。
- **z-buffering** 解决多个点投到同一像素的问题：保留深度最小（最近）的那个，从而产生正确的遮挡关系。
- 输出 $\tilde{I}_t$ 是「几何正确但画质破碎」的渲染图——正确在于每个像素的位置严格由几何决定，破碎在于点云稀疏、有空洞、新视角下会露出未观测区域（Figure 3 中行地面的马赛克状纹理就是点云稀疏的直接表现）。

**（5）双分支注入（本文最核心的一式）**

$$\delta_\phi(z_t, t, C)^i = \delta_\phi(z_t, t, C)^i + W\!\left( \gamma_{\phi}^{enc}\big([z_t, z_R], t\big)^{i \,//\, \frac{M}{2}} \right)$$

- $\delta\_\phi$：DiT 骨干，**冻结**。 $\delta\_\phi(\cdot)^i$ 是它第 $i$ 层的特征输出。
- $z\_t$：时间步 $t$ 的 noisy latent； $z\_R$：动态渲染视频经冻结 VAE 编码器 $\mathcal{E}$ 得到的潜表示。
- $[z_t, z_R]$：两者 **concat**。这一步是「同一潜空间」这个设计能成立的落点——渲染图和噪声视频经过同一个 VAE，通道拼起来在空间维度上天然对齐。
- $\gamma_\phi^{enc}$：condition encoder，**唯一可训模块**，克隆预训练 DiT 的前两层，参数量占骨干的 6%。
- $W$：**初始化为零的可学习线性变换**。作用见 2.1 末尾——让训练第 0 步与原始 CogVideoX 严格等价，条件影响从零平滑长出，避免噪声塌陷。
- $M$：DiT 骨干的总层数。
- **$i \,//\, \frac{M}{2}$ 是全式最容易读漏的地方**：`//` 是整除。condition encoder 只有 2 层，而骨干有 $M$ 层，需要一个多对一的层映射。整除 $M/2$ 的结果只能是 0 或 1（当 $i < M/2$ 时得 0，当 $M/2 \le i < M$ 时得 1）。**即：骨干前一半的层全部接收 condition encoder 第 0 层的特征，后一半的层全部接收第 1 层的特征。** 这解释了为什么 encoder 只需要克隆两层——它不是要逐层配对，而是给骨干的浅层和深层各提供一份条件表示。
- 论文说特征被「selectively fused（选择性融合）」进冻结 DiT，「ensuring that only relevant contextual information guides the generation process」。⚠️ 但论文没有说明选择性具体指什么机制（是否所有层都注入、还是只注入部分层），**这一点未核实**。

**（6）解码**

$$\hat{I}_t = \mathcal{D}\big(z_t^{(0)}\big)$$

$z_t^{(0)}$ 是去噪完成（ $t \to 0$ ）的潜表示， $\mathcal{D}$ 是**冻结的** VAE 解码器。整个流程里没有任何一处在像素空间训练，损失就是标准的潜空间扩散损失。

<!--SECTION:training-->

### 2.4 训练与推理细节

**训练配置表**（证据：4.1 节 + 附录 B.1/B.2）

| 项 | 值 | 备注 |
|---|---|---|
| 训练数据集 | **仅 nuScenes** | 论文明确 "train exclusively on nuScenes"；对应 Table 1/2 里的 5h 数据规模 |
| 训练对数量 | **25,109 个 video-condition 对** | 每对 = 一段 GT 视频 + 对应的动态渲染条件 |
| 基座模型 | **CogVideoX-5B-I2V**，全程冻结 | 选它的理由：I2V 能力天然匹配「从单张图预测未来」这个任务（附录 A.1） |
| 可训模块 | condition encoder，克隆预训练 DiT 的**前两层** | 占骨干参数 **6%** |
| 训练步数 | **28,000 步** | |
| 学习率 | **1e-5** | |
| 优化器 | AdamW | |
| batch size | **1** | 极小，说明显存吃紧（5B 模型 + 视频潜表示） |
| 分辨率 | **480 × 720** | |
| 视频长度 | 25 帧 | 与 Vista 协议一致 |
| 硬件与耗时 | **8 × A100 80GB，4 天** | 约 768 GPU·小时 |

**训练数据是怎么造出来的**（这一段决定了复现难度）

1. 取一段 nuScenes clip，整段送进 MonST3R，得到度量尺度 3D 重建 + 相机轨迹。**注意训练时的「用户轨迹」不是人给的，而是 MonST3R 从 GT 视频估出来的**——这样条件轨迹与监督视频天然一致。
2. 取首帧重建 $P_0$，用**可微光栅化器**沿这条估计轨迹逐帧投影，得静态渲染序列。
3. 用 nuScenes 自带的 **2D 检测框标注**做 Dynamic Editing，把渲染里的车辆位置改写成随时间移动的。
4. （GT 视频，渲染条件）成对，共 25,109 对。

**推理流程**（附录 B.3，与训练有三处实质差异）

1. 输入：一张条件帧 + 一条轨迹（相机位姿序列）。
2. **⚠️ 关键工程细节：把输入图像复制一份**，凑成一段「视频」喂给 MonST3R，才能满足它的跨视图匹配要求。这是把一个多视图模型用在单图上的 hack，论文两处都提到（3.1 与 B.3）。**这意味着 MonST3R 拿到的是零视差的两帧**——它的跨视图匹配在这种输入下实际退化成了单目深度估计，几何精度必然低于真实多视图输入。这一点论文没有讨论，是我认为最值得警惕的隐含折扣项。
3. 沿用户位姿渲染图像序列。
4. **Dynamic Editing 在推理时是可选的**（Figure 3 明确标注 "Required during training; Optional during inference"）。给了 2D 框就能控他车轨迹，不给就退化成静态渲染。
5. **Table 1 的轨迹跟随实验里没有开物体控制**——因为 Vista / Terra 不接受 2D 框输入，为公平比较而关掉。所以那组数字反映的是 GeoDrive 的「基础配置」，不含它最独特的他车控制能力。

**两个评测设定里轨迹是怎么来的**（这里有个口径问题）

- **轨迹跟随（4.2）**：用每段视频首帧作条件帧，**用 MonST3R 从 GT 视频估出条件轨迹**。而 ADE/FDE 的计算又是「把生成视频跑一遍 MonST3R 估出轨迹，与条件轨迹比」。**⚠️ 这是同一个模型既定标准又当尺子**——如果 MonST3R 在某类场景系统性偏差，这个偏差会在条件端与评测端同时出现、部分抵消，使 GeoDrive 的 ADE 被系统性低估（即看起来更好）。Vista / Terra 是从传感器与标定数据算轨迹的，没有这个抵消。论文说「the trajectories for all methods are extracted from the same ground-truth video clip, ensuring aligned action conditions」，但这只保证了轨迹本身对齐，没有消除评测器与条件生成器同源的问题。
- **NVS（4.3）**：先用 MonST3R 估原始轨迹，**再用 LiDAR 点云的深度尺度对齐它**，然后左移/右移/上移得到新轨迹。⚠️ 需要 LiDAR 对齐这一步本身就说明单目度量尺度不够准——若真的可靠，直接平移 3 米即可，不需要外部尺度校正。

<!--SECTION:contrib-->

## 3. 关键贡献

按「真实分量」排序，不按论文的自述顺序：

1. **把动作条件从「数值」改成「渲染图」，并给出这条路线的完整可行性证明**（最实的贡献）。这个想法本身在通用视频生成里已有先例（ViewCrafter、Gen3C 都做点云渲染引导，Figure 3 把它们标为 "Default rendering"），GeoDrive 的贡献是**把它落到驾驶场景并证明它在轨迹跟随上碾压隐式控制**：ADE 1.62 vs Vista 2.77，同时数据量只有 1/348。这不是一个「小改进」，而是一条路线的可行性判决。

2. **Dynamic Editing——本文唯一严格新颖的模块**。前人的点云渲染引导都是静态的（首帧点云投影），因此在动态场景（驾驶正是最动态的场景之一）里条件与目标必然失配。GeoDrive 用 2D 框把渲染里的车辆挪动起来，把这个失配消掉。消融证据：`w/o D.E.` 的 ADE 3.68 → 完整模型 1.62，**可控性提升 56%**。附带一个前人拿不到的能力：**控制他车轨迹**（Figure 7），论文明确指出 Vista 与 GAIA 做不到。

3. **证明了「几何显式给出 → 数据需求塌缩」这个定量结论**。5 小时 vs 1740 小时（-99.7%），同时七项指标全胜（Table 1）。这个数字的价值不在于「我们更省」，而在于它反向刻画了 Vista 那 1740 小时里有多大比例是花在**隐式学几何**上的。**我的解读**：既然显式给几何后 5 小时就够，那么隐式路线的绝大部分数据消耗都在学一个本可以直接计算的映射。这对整个驾驶世界模型方向的资源分配是一条有价值的判断。

4. **6% 参数的注入式适配方案在驾驶世界模型上被验证可行**。方法论借自 VideoPainter（视频修复），本文的改动是「用 dynamic renderings 而非静态渲染来捕捉时序与上下文细微差别」。工程价值明确：8×A100 四天就能把一个通用视频模型改造成可控驾驶世界模型。⚠️ 但要如实标注代价——消融显示解冻骨干（`w/o dual-branch`）的 FVD **更好**（74.76 vs 85.22），说明这是拿画质换可控性与成本。

5. **零样本跨数据集 NVS 能力，且给出了「生成派 vs 重建派」的一组直接对照**。只训 nuScenes，直接前馈跑 Waymo。⚠️ Table 3 是**混合结果不是全胜**（Left@3m FID 输给 StreetGS），且前馈与逐场景优化的口径不对等。但定性证据（Figure 6）说服力更强：StreetGaussians 在视角偏移下有明显的几何畸变与重影（图中橙色放大框里的车辆几乎糊成一团），GeoDrive 的对应区域仍然清晰可辨。**论文由此提出的判断值得记住**：稀疏观测下的 3D 重建有根本局限（无法解决遮挡边界与低纹理区域的监督缺失），而生成模型可以「编」出合理内容。

6. **三个应用把「可控性」变现**（4.4 节）：物体轨迹控制（给 2D 框序列）、物体编辑（用现成图像编辑模型如 FLUX 改首帧，几何管线自动跟随）、辅助 VLA 规划（逐条模拟候选轨迹的后果，让 VLA 迭代到最优决策）。**其中「物体编辑」这条设计得很巧**：因为几何是从首帧算出来的，改了首帧就等于改了整个 3D 场景，不需要任何额外训练。

**不算贡献的部分**（避免高估）：MonST3R、CogVideoX、可微光栅化、VideoPainter 式注入都是现成的；投影几何是教科书内容；2D 框标注来自 nuScenes 而非本文产出。本文的原创性集中在第 2 条，其余是**系统组装的洞察**——这个洞察本身有价值，但要与算法创新区分开。

<!--SECTION:experiments-->

## 4. 实验与证据

**实验矩阵**

| 实验 | 数据集 / 设定 | 基线 | 指标 | 表 |
|---|---|---|---|---|
| 轨迹跟随 | nuScenes validation **subset**（1087 段轨迹均衡采样） | Vista、Terra | LPIPS / PSNR / SSIM / FID / FVD / ADE / FDE | Table 1 |
| 生成质量 | nuScenes validation **fullset** | 8 个驾驶世界模型 | FID / FVD | Table 2 |
| 新视角合成 | Waymo validation subset（5 个场景，零样本） | StreetGaussians | FID / FVD（无 GT 故不报 PSNR 等） | Table 3 |
| 消融 | nuScenes validation subset | w/o D.E.、w/o dual-branch | FID / FVD / ADE | Table 4 |
| 分布外轨迹 | 倒车轨迹（定性） | Vista | — | Figure 10 |
| 应用 | 物体轨迹控制 / 物体编辑 / VLA 规划（全定性） | — | — | Figure 7/8/9 |

**Table 1（nuScenes validation subset，1087 段均衡采样轨迹）**

| Method | Data | LPIPS ↓ | PSNR ↑ | SSIM ↑ | FID ↓ | FVD ↓ | ADE×10² ↓ | FDE×10² ↓ |
|---|---|---|---|---|---|---|---|---|
| Vista | 1740h | 0.351 | 20.086 | 0.621 | 8.35 | 163.7 | 2.77 | 5.28 |
| Terra | 1740h | 0.455 | 18.42 | 0.553 | 26.73 | 787.54 | 5.57 | 11.8 |
| **GeoDrive** | **5h** | **0.303** | **21.979** | **0.6535** | **7.17** | **85.22** | **1.62** | **3.1** |

**Table 2（nuScenes validation fullset，只报 FID/FVD）**

| Model | Data | FID ↓ | FVD ↓ |
|---|---|---|---|
| DriveGAN | 160h | 73.4 | 502.3 |
| DriveDreamer | 5h | 14.9 | 340.8 |
| DriveDreamer-2 | 5h | 25.0 | 105.1 |
| WoVoGen | 5h | 27.6 | 417.7 |
| Drive-WM | 5h | 15.8 | 122.7 |
| GenAD | 1740h | 15.4 | 184.0 |
| Vista | 1740h | 6.6 | 167.7 |
| GEM | 4000h | 10.5 | 158.5 |
| **GeoDrive** | **5h** | **4.1** | **61.6** |

**Table 3（Waymo validation subset，NVS，零样本前馈）**

| Method | Left@3m FID ↓ | Left@3m FVD ↓ | Right@3m FID ↓ | Right@3m FVD ↓ |
|---|---|---|---|---|
| StreetGS（逐场景优化） | **63.84** | 1438.89 | 69.55 | 1526.62 |
| GeoDrive（零样本前馈） | 67.13 | **1245.23** | **65.67** | **1422.63** |

**Table 4（消融，nuScenes validation subset）**

| Method | FID ↓ | FVD ↓ | ADE×10² ↓ |
|---|---|---|---|
| w/o D.E. | **7.01** | 88.68 | 3.68 |
| w/o dual-branch（解冻骨干微调） | 8.83 | **74.76** | 3.45 |
| GeoDrive（完整） | 7.17 | 85.22 | **1.62** |

**定性证据清单**（论文的说服力有相当一部分在图上）

- Figure 4：同一条件帧与动作控制下，Vista「fail to precisely follow condition」、出现 completely misaligned 与 car crash；GeoDrive 沿参考线准确跟随。
- Figure 5：左半是画质对比（GeoDrive 更锐、伪影更少）；右半是场景动态理解——同一场景下 Vista 让车加速撞上前方公交（crash into front car），GeoDrive 正确地等前车先动（wait until front car moves）。**这一格是全文最有说服力的定性证据**，因为它触及的是「世界模型是否理解物理与交互」，而不只是画得像不像。
- Figure 6：Waymo NVS 对比，见 4.1。
- Figure 10（附录 C.1）：倒车轨迹。Vista 只会往前开，GeoDrive 先前进后倒退，准确执行。论文的归因是「倒车轨迹在训练数据里罕见，Vista 的隐式动作控制无法泛化」。
- Figure 7/8：他车轨迹控制、车辆移除/替换后的未来预测。
- Figure 9：VLA 迭代规划的流程示意（三条候选轨迹逐条模拟，前两条分别被判「离前车太近」与「开上车道线」而否掉）。⚠️ 这是一张**概念示意图，没有任何量化实验支撑**，不能算作 VLA 辅助有效的证据。

<!--SECTION:performance-->

### 4.1 效果与性能解析

**先说三个读表前必须知道的口径问题**，否则数字会被读错：

**① Table 1 与 Table 2 是不同评测子集，绝对不能跨表比较。** Table 1 用的是「1087 段均衡采样轨迹的 subset」，Table 2 用的是 validation **fullset**。同一个方法在两表上的数字明显不同：GeoDrive FID **7.17 vs 4.1**，Vista FID **8.35 vs 6.6**，Vista FVD **163.7 vs 167.7**。所以「GeoDrive FID 4.1」这个最漂亮的数字只在 fullset 口径下成立，不能和 Table 1 里任何数字并排放。**为什么会差这么多？** 我的推断是 Table 1 的 subset 是**按轨迹均衡采样**的，即刻意提高了转弯、变道等非直行轨迹的比例。直行场景画面变化小、生成容易，均衡采样后难样本占比上升，所有方法的 FID 都被推高。这也意味着 **Table 1 的 subset 是更难、更能区分方法的口径**，而 Table 2 的 fullset 更接近「平均场景」。

**② Waymo NVS 那组比较的口径本身不对等。** GeoDrive 是只在 nuScenes 上训练、**零样本前馈**跑 Waymo——单次前向、不看该场景的任何其他帧、不做任何优化。StreetGaussians 是**逐场景优化**方法，要对每个 Waymo 场景单独跑数分钟到数十分钟的优化，且优化过程见过该场景的全部帧。两者的计算预算与信息输入量差了几个数量级。所以「GeoDrive 赢了三项」这件事的分量比表面上大（弱条件赢强条件），但也不能反过来说 GeoDrive 在 NVS 任务上「更强」——它们解决问题的方式不同，见第 6 节。

**③ ADE/FDE 的评测器与条件生成器同源。** 条件轨迹是 MonST3R 从 GT 视频估的，生成视频的轨迹也是 MonST3R 估的（附录 B.4 式 6）。**MonST3R 的系统性偏差会在两端同时出现、部分抵消**，使 GeoDrive 的 ADE 有被低估（看起来更好）的可能。Vista / Terra 的轨迹来自传感器与标定数据，没有这个抵消。这不是说 41% 的优势是假的——定性证据（Figure 4、Figure 10）独立支持了控制精度的巨大差距——但精确的百分比数字要打折看。

**Table 1：优势结构比数字本身更值得看**

七项全胜，但胜幅差异极大：

| 指标类型 | 指标 | 相对 Vista 的提升 |
|---|---|---|
| **动作保真** | ADE | **-41%**（2.77 → 1.62） |
| **动作保真** | FDE | **-41%**（5.28 → 3.1） |
| 时序质量 | FVD | -48%（163.7 → 85.22） |
| 单帧质量 | FID | -14%（8.35 → 7.17） |
| 感知相似 | LPIPS | -14%（0.351 → 0.303） |
| 像素保真 | PSNR | +9.4%（20.086 → 21.979） |
| 结构相似 | SSIM | +5.2%（0.621 → 0.6535） |

**这个梯度本身就是结论**：动作保真（ADE/FDE）与时序一致性（FVD）提升巨大，而单帧画质（FID/LPIPS/PSNR/SSIM）只是中等幅度。这与方法的机制完全吻合——几何条件直接决定「像素该在哪」（位置 → 动作保真、跨帧一致 → FVD），但「像素该长什么样」仍然由冻结的 CogVideoX 决定（画质 → FID）。**换句话说，GeoDrive 改善的是「对不对」而不是「好不好看」。**

Terra 是一个有意义的反例：同样 1740 小时数据，各项都比 Vista 差一大截（FVD 787.54 vs 163.7），说明数据规模不能自动换来质量，架构与条件方式才是主因。

**Table 2：FID 4.1 与 FVD 61.6 都是断层第一，但要注意基线的年份跨度**

FID 4.1 相对第二名 Vista 6.6 是 **-38%**；FVD 61.6 相对第二名 DriveDreamer-2 的 105.1 是 **-41%**。⚠️ 但 DriveGAN（FID 73.4）是 2021 年的 GAN 方法，把它放进同一张表更多是历史陈列而非有效对照。真正有信息量的对照是 Vista（1740h，FID 6.6）与 GEM（**4000h**，FID 10.5）：**GEM 用了 800 倍的数据却比 GeoDrive 差 2.5 倍 FID**。这条比 5h vs 1740h 更说明问题——数据规模与生成质量之间根本不是单调关系，条件设计的杠杆远大于数据量。

**Table 3 + Figure 6：混合结果，且论文措辞与数据有出入**

![图：Waymo 上的新视角合成定性对比。首行 Ground Truth；中间两行 StreetGaussians 在 Left shift @ 3m 与 Right shift @ 3m 下的结果，橙色虚线框区域被放大到右上角，可以看到路边车辆糊成一团彩色噪点、结构完全崩塌，画面整体还有明显的色偏与朦胧感；末两行是 GeoDrive 在同样两条偏移轨迹下的结果，对应放大框里的车辆轮廓清晰、颜色正常，整体画面锐度接近 GT。来源：arXiv 2505.22421, GeoDrive: 3D Geometry-Informed Driving World Model with Precise Action Control（Figure 6）](../../assets/world-models/2025-geodrive/nvs-waymo.png)

⚠️ **必须如实指出的一处张力**：论文 4.3 节写「our method achieves lower (and thus better) FID & FVD scores compared to the reconstruction-based baselines」，但 Table 3 里 **Left@3m FID 是 67.13 vs StreetGS 的 63.84——GeoDrive 输了**。四项里赢三项输一项，正文措辞的「achieves lower FID & FVD」是一个过度概括的表述。

不过定性证据（Figure 6）的说服力显著强于这组数字，原因值得说清：**FID 衡量的是特征分距离，对「整体色调偏移」和「局部结构崩塌」的惩罚权重不匹配**。StreetGaussians 的输出有严重的局部几何畸变（放大框里车辆糊成噪点）但整体色调与纹理统计仍接近训练场景；GeoDrive 是生成模型，局部结构清晰但整体色调与 Waymo 的真实分布有偏（它只在 nuScenes 上训过，颜色风格带 nuScenes 味）。FID 会重罚后者的分布偏移而轻罚前者的局部崩塌。**对下游用途来说，局部结构正确远比色调匹配重要**——所以我认为这里 FID 不是一个好的裁判，Figure 6 才是。

论文由此提出的判断值得单独记住：StreetGaussians 生成「投影上正确」的渲染，但在视角偏移下有严重几何畸变，这暴露了**稀疏观测下 3D 重建的根本局限——无法解决遮挡边界与低纹理区域的监督缺失**。重建方法只能重建它看见过的东西，看不见的地方（被前车挡住的路面、平移 3 米后新露出的侧面）没有监督，只能糊掉。生成模型可以「编」出合理内容。

**Table 4：全文最需要如实解读的地方**

⚠️⚠️ **完整模型在 FID 和 FVD 上都不是最好的**：

- FID：`w/o D.E.` 的 **7.01** 优于完整模型 7.17；
- FVD：`w/o dual-branch` 的 **74.76** 明显优于完整模型 85.22（差 12%）；
- 完整模型只在 ADE 上压倒性领先：1.62 vs 3.68（-56%）/ 3.45（-53%）。

**论文正文对此没有任何解释**，只写了「we report the performance with and without this component」和「the results are shown in Table 4」。以下是我的推断（标为推断，非论文观点）：

**关于 dynamic editing 让 FID 变差**：编辑操作是在图像平面按 2D 框改写车辆位置，这个操作本身会引入瑕疵——Figure 3 底行被编辑的白车已经明显模糊、拉伸、边缘有黑块。训练时条件里带这些瑕疵，模型会学到「条件里的车辆区域可能是脏的」，生成时对该区域的处理会更保守/更模糊，单帧画质因此小幅下降 0.16 FID。这是一笔**明确的交换**：用 0.16 FID 换 56% 的 ADE。**这笔交易对世界模型来说显然值**（世界模型的用途是仿真与安全评估，动作执行错了画面再好也没用），但论文应该明说而不是留白。

**关于解冻骨干让 FVD 变好**：`w/o dual-branch` 的表注原文是「adjust input channels to adapt renders and **finetune backbone**」——**它解冻了 CogVideoX 并全量微调**。这就解释了 FVD 为什么更好：全量微调让模型能把整个骨干都往 nuScenes 的视频分布上拉，时序统计（FVD 敏感的正是这个）自然更贴近 nuScenes；而冻结骨干只能通过一个 6% 的旁路施加影响，骨干的时序先验仍来自通用视频数据，与驾驶视频分布有 gap。**代价是 ADE 3.45 vs 1.62（差一倍多）与 FID 8.83 vs 7.17（更差）**——全量微调在 25,109 对数据上损伤了预训练的照片真实感（FID 变差正是灾难性遗忘的征兆），同时因为条件不再走独立分支而是混进输入通道，条件信号被稀释、可控性大跌。

**这两条合起来给出一个本篇没写但很重要的结论**：**冻结策略是在拿画质换可控性与训练成本**。如果目标只是「生成好看的驾驶视频」，解冻骨干反而更优；只有当目标是「精确执行给定动作」时，冻结 + 旁路注入才是正确选择。**这也划出了本方法的适用边界**——它是一个为可控性优化的系统，不是为画质优化的系统。

**5h vs 1740h 的真实含义**

数据效率 99.7% 的提升，我认为可以基本归因于「几何被外包了」，理由有三条：

1. **机制上讲得通**：Vista 需要覆盖各种轨迹分布才能学会 action → pixel 的映射，GeoDrive 只需学「破碎渲染 → 照片画面」这一个与轨迹无关的映射。后者的数据需求本质上与轨迹多样性无关。
2. **分布外泛化的证据支持**：如果 GeoDrive 只是「在小数据上更会拟合」，它在倒车轨迹上也该失败；但 Figure 10 显示它照做无误，而 Vista 完全不会。这说明它的控制能力不是拟合出来的，是算出来的。
3. **反面证据也一致**：GEM 用 4000 小时数据、FID 仍然 10.5，比 GeoDrive 的 4.1 差 2.5 倍。数据规模明显不是瓶颈。

**但要打的折扣**：① GeoDrive 只在 nuScenes 上训、也只在 nuScenes 上做定量评测（Waymo 只做了 NVS 定性 + FID/FVD），**它在 nuScenes 之外的场景多样性上是否够用没有证据**；② 冻结的 CogVideoX 本身是在海量视频上预训练的，所以「5 小时」只是**微调阶段**的数据量，把预训练成本算进来两者不可直接比；③ 5 小时数据能撑起来，也可能部分因为任务被限定得很窄（25 帧、480×720、单相机前视）。

<!--SECTION:limits-->

## 5. 局限与风险

**A. 论文自陈的局限（Conclusion 与 3.2 节明写）**

1. **性能依赖 MonST3R 的深度与位姿估计精度**（Conclusion 原文：「our performance depends on the accuracy of depth and pose estimation from MonST3R」）。这是把风险从「数据不够」搬到了「上游模型不准」——几何错了，渲染就错，扩散模型只会把错误的几何画得更逼真。
2. **仅靠图像与轨迹输入做世界预测本身是个挑战**（原文：「the reliance solely on image and trajectory input for world prediction poses a challenge」）。没有语言、没有语义、没有 HD-map，模型对场景的理解上限受限。未来工作方向明确写了：引入文本条件与 VLA 理解。
3. **静态渲染的固有缺陷**（3.2 节 Limitations of Static Rendering）：只用首帧点云导致渲染场景全程静止，与真实驾驶场景（车辆持续运动）存在显著差异，「fails to capture the dynamic essence」。这条是 dynamic editing 的动机，论文认为已被解决。

**B. 我的推断（论文未讨论或讨论不足）**

1. **Dynamic editing 只是缓解而非解决静态问题**。它只动了**有 2D 框标注的车辆**。背景与所有无标注的动态元素——行人、自行车、树叶摆动、其他车辆的形变与转向、交通灯变化、阴影移动——在渲染里仍然全程静止。所以 3.2 节那条「fails to capture the dynamic essence」的批评对本文自己也部分成立，只是程度轻些。
2. **需要 2D 框标注是一个被淡化的依赖**。论文 1 节批评 DriveDreamer 那类方法「depend on dense annotations (HD-map sequences and 3D bounding box tracks)」，但 GeoDrive 训练时**必需** 2D 框序列（Figure 3 明确写 Required during training）。虽然 2D 框比 HD-map + 3D 框轨迹便宜得多，但这仍是一种标注依赖，论文的对比叙述在这一点上不够坦诚。
3. **首帧点云的信息上限是硬约束**。25 帧（约 2 秒）内还够用，一旦 ego 车驶出首帧视野覆盖范围，渲染就没有点可投影，条件退化成空白，模型只能自由发挥——**几何可控性随时长衰减**。这解释了本篇为什么只做 25 帧、以及为什么没有像 Epona / Vista 那样报告长时序 rollout 能力。
4. **深度裁到 100 米、点云空洞与遮挡边界**。 $[0.1, 100]$ m 的裁剪意味着远景（远处建筑、天空、地平线附近车辆）在渲染里是空的。同时点云本身稀疏（Figure 3 中行地面呈马赛克状）、新视角下会露出未观测区域（首帧被前车挡住的路面平移后就露出来了，那里没有点）。这些区域全靠扩散模型编，**恰恰是几何最不可控的部分**。
5. **推理时把参考图复制一份喂 MonST3R，几何精度必然打折**。复制得到的是零视差两帧，MonST3R 的跨视图匹配在这种输入下实际退化成单目深度估计。论文对此没有讨论，也没有给「用真实多视图输入 vs 复制单图」的对照实验。**这可能是推理质量的一个隐性瓶颈**。
6. **消融显示两个核心组件对画质无正面贡献**（Table 4）。完整模型在 FID 与 FVD 上都不是最好，这在方法论上是一个需要正面回应的问题，论文选择了留白。评估这篇工作时应清楚：它买到的是可控性，画质是被牺牲的一侧。
7. **CogVideoX 冻结带来的能力天花板**。骨干的分辨率（480×720）、视频长度（25 帧）、风格先验都被锁死。想提升任一项都需要换基座重训，而不是渐进改进。
8. **ADE/FDE 的评测器与条件生成器同源**（详见 4.1）。MonST3R 的系统性偏差在两端部分抵消，GeoDrive 的轨迹精度可能被系统性低估（看起来更好）。
9. **只在 nuScenes 上训练与定量评测**。nuScenes 是波士顿与新加坡的城市驾驶数据，5 小时、1000 段。场景多样性（恶劣天气、夜间、高速、乡村）的覆盖情况没有证据。Waymo 只做了 NVS 定性对比，没有做轨迹跟随的定量评测。
10. **VLA 辅助规划只有概念示意图**（Figure 9），没有任何量化实验（没有规划成功率、没有碰撞率、没有与不用 GeoDrive 的 VLA 对照）。这条应用当作愿景而非成果来读。
11. **计算成本未报告**。论文没给单段视频的推理耗时。粗略估算：MonST3R 前馈 + 点云投影渲染 25 帧 + CogVideoX-5B 的多步去噪，**大概率是秒到十秒量级**，远达不到闭环仿真需要的实时性。这对 4.4 节「辅助 VLA 迭代规划」这个应用是实质障碍——要迭代验证多条候选轨迹，每条都要跑一遍完整 pipeline。⚠️ 未核实，论文无数据。
12. **无 LICENSE 与代码，安全评估类用途无法验证**。论文反复强调「reliable safety assessment in autonomous navigation」，但一个不可复现、不可审计的模型无法用于任何真实的安全评估。这不是技术局限，是可用性风险。

<!--SECTION:lineage-->

## 方法谱系

- **直接依赖（几何前端，冻结使用）**：[MonST3R](../3d-reconstruction/2025-monst3r.md) — GeoDrive 的整个几何脚手架由它提供：度量尺度点图、置信图、以及排除动态对应后的相机位姿。**这是一条硬依赖**——论文自陈的第一条局限就是「性能依赖 MonST3R 的深度与位姿估计精度」。选 MonST3R 而不是 DUSt3R/MASt3R 的理由很明确：驾驶场景全是动态的，需要它的静态/动态解耦能力。
- **范式源头（MonST3R 的父节点）**：[DUSt3R](../3d-reconstruction/2023-dust3r.md) — 「跨视图注意力 + 点图前馈」这套范式的起点。GeoDrive 依赖的两个性质都是 DUSt3R 立起来的：点图表示（加颜色就直接是点云，可立即投影渲染）与免标定前馈（不需要相机内外参输入）。论文引用 [51] 时把 DUSt3R 当作「conventional structure-from-motion」的对照物，位置略有含混（DUSt3R 不是传统 SfM），但依赖关系是清楚的。
- **同一方向的邻居（本仓库同批分析，最重要的对照）**：[Epona](2025-epona.md)、[World4Drive](2025-world4drive.md) — 三者都叫「驾驶世界模型」但目标完全不同，详见第 6 节。
- **被对标的基线（隐式动作条件路线）**：Vista、Terra、GAIA-1/2 — 本篇的主要靶子，论文批评它们「控制向量没有 grounded 在视觉潜空间里」。本仓库暂无这些条目。
- **被对标的基线（稠密标注条件路线）**：DriveDreamer、DriveDreamer-2、DrivingDiffusion、WoVoGen、Drive-WM、GenAD、GEM、DriveGAN — Table 2 的对照组。本仓库暂无条目。
- **被对标的基线（重建派）**：StreetGaussians — 逐场景优化的动态街景重建方法，Table 3 与 Figure 6 的唯一对照。本仓库有其技术基础 [3DGS](../3d-reconstruction/2023-3dgs.md) 条目。
- **基座模型**：CogVideoX-5B-I2V — 冻结使用，提供照片真实感与时序动态建模。本仓库暂无条目。
- **注入方法论来源**：VideoPainter — 「轻量 condition encoder 克隆骨干前几层 + 零初始化线性层残差注入冻结 DiT」这套做法直接来自它（视频修复任务）。本文的改动是用 **dynamic renderings** 而非静态渲染做条件，以捕捉时序与上下文细微差别。更早的源头是 ControlNet（零初始化卷积 + 旁路注入的原始形态）。本仓库暂无这两个条目。
- **同类做法的前作（点云渲染引导视频生成）**：ViewCrafter、Gen3C — Figure 3 明确把它们标为 "Default rendering"，即**只用首帧点云做静态渲染引导**的做法。GeoDrive 相对它们的增量正是 dynamic editing。本仓库暂无条目。
- **应用侧关联**：FLUX（用于物体编辑的现成图像编辑模型）、DriveVLM 等 VLA 工作（4.4 节的辅助规划场景）。本仓库暂无条目。

**谱系上的位置判断**：GeoDrive 处在「几何基础模型」与「视频生成模型」两条独立发展的技术线的**交汇点**上，它本身没有推进任何一条线，而是发现了两者相乘的价值。这类工作的生命周期通常与上游绑定——MonST3R 被更好的动态几何模型替代、或 CogVideoX 被更强的视频基座替代时，同样的思路可以直接换件重跑，且大概率立刻更好。**所以这篇的持久价值在于它的方法论主张（动作条件应渲染成视觉条件），而不在于这个具体的组合。**

<!--SECTION:compare-->

## 6. 与相似方法对比

本节有两条主线：一是**「驾驶世界模型」这个名字下藏着三个完全不同的目标**（GeoDrive vs Epona vs World4Drive），二是**「生成派」与「重建派」的分工**（GeoDrive vs StreetGaussians / 3DGS 类）。

### 6.1 三个都叫「驾驶世界模型」，目标完全不同

这三篇是本仓库同批分析的条目，放在一起看最能说明这个方向的实际分化：

| 维度 | [Epona](2025-epona.md) | [World4Drive](2025-world4drive.md) | **GeoDrive** |
|---|---|---|---|
| **它到底要什么** | 长时序视频生成 **+** 端到端规划，两个输出 | **只要规划**。世界模型是轨迹评分器，不出像素 | **只要生成**。不出轨迹，不做规划 |
| 输出形态 | 下一帧图像 + 3 秒轨迹 | K 条候选轨迹里选一条（潜空间打分） | 25 帧视频 |
| 建模范式 | 时间维自回归 + 空间维整帧扩散 | 潜空间世界模型（无像素解码） | 单次视频扩散（非自回归） |
| 几何怎么处理 | **隐式**。单目前视，动作是 3-DoF 平面位移 | **半显式**。Metric3D v2 的度量深度前投影成 3D 位置图当位置编码 | **完全显式**。MonST3R 点云 + 投影渲染，几何是可计算的条件 |
| 动作条件形式 | 数值动作向量（走 AdaLN modulation） | 驾驶意图（K 个离散模式） | **渲染图像**（视觉条件） |
| 可控粒度 | 整体运动方向 | 不可控（它是选择器不是生成器） | **米级 ego 轨迹 + 他车 2D 框轨迹** |
| 长时序能力 | **最强**，120s / 600 帧，自回归 + Chain-of-Forward 抗漂移 | 不适用 | **弱**，25 帧。首帧点云覆盖范围是硬上限 |
| 训练成本 | 大（2.5B 从零训） | 中（端到端规划器规模） | **小**（6% 参数、8×A100 四天） |
| 数据量 | NuPlan + nuScenes | nuScenes | nuScenes 5h |
| 场景编辑能力 | 无 | 无 | **有**（物体增删替换、他车轨迹控制） |
| 分布外轨迹泛化 | 未报告 | 不适用 | **强**（倒车、平移 3 米都能做） |
| 关键指标口径 | FVD 82.8、NAVSIM PDMS 86.2 | 规划 L2 / 碰撞率 | FID 4.1 / FVD 61.6 / ADE 1.62 |
| 开源状态 | **完整**（MIT，含训练脚本） | **完整** | **空壳仓库** |

**这张表最重要的一行是「它到底要什么」**。三者共用「驾驶世界模型」这个标签，但：

- **World4Drive 根本不生成像素**——它把世界模型当成一个「想象未来潜表示、然后给候选轨迹打分」的评分器。评价它的标准是规划质量（L2、碰撞率），画质无从谈起。
- **Epona 两头都要**，代价是从零训 2.5B 模型、需要 NuPlan 级数据，且它的动作控制仍是隐式的（数值向量走 modulation），可控粒度远不如 GeoDrive。但它的长时序能力（120 秒）是 GeoDrive 结构上做不到的。
- **GeoDrive 只做生成、且只做短片段**，但在「让画面严格服从指定动作」这一件事上做到了另外两者都没做到的精度与灵活度（米级、可控他车、支持分布外轨迹）。

**怎么选**：需要闭环长时序 rollout 或需要模型自己出轨迹 → Epona；需要的是一个更好的端到端规划器而非视频 → World4Drive；需要按精确指定的动作合成短片段（造训练数据、做反事实场景、验证候选轨迹的后果）→ GeoDrive。

**一个值得注意的互补性**：Epona 的弱项（动作可控性弱、控制信号是数值向量）恰是 GeoDrive 的强项，而 GeoDrive 的弱项（不能长时序）恰是 Epona 的强项。**把 GeoDrive 的渲染条件接到 Epona 的自回归框架里，理论上能同时拿到米级可控与长时序**——每步自回归前用当前帧重建点云、按下一段轨迹渲染、作为该步的条件。据我所知目前还没有论文这么做，这是一个清楚的空档。⚠️ 但有一个实际障碍：逐步重建点云的开销会累加，且自回归生成的帧质量下降会污染点云。

### 6.2 生成派 vs 重建派：不是竞争，是分工

| 维度 | StreetGaussians / [3DGS](../3d-reconstruction/2023-3dgs.md) 类（重建派） | **GeoDrive**（生成派） |
|---|---|---|
| 工作方式 | **逐场景优化**，每个场景单独训数分钟到数十分钟 | **零样本前馈**，单次前向 |
| 需要什么输入 | 该场景的**多帧观测**（越多越好）+ 通常需要标定与 LiDAR | **单张图** + 轨迹 |
| 看不见的区域怎么办 | **没办法**。无监督 → 糊掉、崩塌（Figure 6 橙框） | **编出来**。扩散先验补全 |
| 几何精度 | 高（在观测覆盖的区域内） | 受 MonST3R 精度限制 |
| 外观保真 | 在观测视角附近极高（重投影级） | 照片级但不是该场景的精确外观 |
| 视角偏移的耐受度 | **差**。3 米平移就明显畸变 | **好**。Figure 6 里 3 米平移仍清晰 |
| 动态物体 | 需专门建模（StreetGS 静态背景 + 动态高斯分离） | 靠 2D 框编辑 + 扩散生成 |
| 能改场景吗 | 难（改高斯球等于重新优化） | **容易**（改首帧图即可） |
| Waymo Left@3m FID | **63.84**（赢） | 67.13 |
| Waymo 其余三项 | 输 | 赢 |

**这组对比的真正含义**：两者在**信息来源**上就不同。重建派从观测里恢复真实几何与外观，它的输出在观测充分的地方是**可信的**（真的是那个场景长的样子）；生成派从先验里编合理内容，它的输出是**似真的**（看起来像那么回事，但不保证是真的）。

**所以适用区间是清楚分开的**：

- **需要「这个场景真实的样子」→ 重建派**。比如离线做高精度地图、做仿真资产、评测感知算法在真实几何上的表现。稀疏观测下会崩，但崩的地方你知道它崩了。
- **需要「一个合理的、按我指定的动作演化的场景」→ 生成派**。比如造训练数据、做反事实推演（如果当时我往左躲会怎样）、验证规划候选。它不保证真实，但保证可控且不崩。
- **需要大幅视角偏移（≥3 米）→ 生成派**，这是 Figure 6 的直接证据，也是论文的核心论点：稀疏观测下的 3D 重建有根本局限（遮挡边界与低纹理区域无监督）。
- **需要精确复现某个真实场景的外观 → 重建派**。GeoDrive 生成的画面只保证语义与几何合理，具体的车牌、招牌文字、路面细节都是编的。

⚠️ **读 Table 3 时的两个提醒**：① 口径不对等（前馈 vs 逐场景优化，计算预算差几个数量级）；② 论文正文「achieves lower FID & FVD compared to the reconstruction-based baselines」的表述与 Left@3m FID 那一格不符，四项里输了一项。

### 6.3 逐方法对照

| Method | 相同点 | 不同点 | 何时选它 |
|---|---|---|---|
| Vista（本仓库无条目） | 都做单图 + ego 动作条件的驾驶视频生成，都是本篇的直接对照，都基于预训练视频扩散 | **动作条件形式是唯一但决定性的差别**：Vista 把数值控制向量注入骨干，GeoDrive 渲染成图像。后果：ADE 2.77 vs 1.62、数据 1740h vs 5h、倒车轨迹 Vista 完全失败（Figure 10）。**但 Vista 的场景与轨迹多样性覆盖远超 GeoDrive**（1740 小时数据），且它没有 2D 框标注依赖 | 需要广覆盖、需要现成可用的开源模型、不需米级精确控制 → Vista；需要精确执行指定轨迹（尤其分布外轨迹）、需要控他车 → GeoDrive（但代码不可得） |
| Terra（本仓库无条目） | 同样是单图 + 动作条件路线，同样 1740h 数据 | 各项指标都明显落后 Vista（FVD 787.54 vs 163.7）。**它的存在价值是证明「数据规模不能自动换质量」** | 无明显场景 |
| GEM（本仓库无条目） | 同为驾驶世界模型，同样做多种控制（ego motion、object dynamics、scene composition） | **数据 4000h（本表最多）但 FID 10.5 比 GeoDrive 的 4.1 差 2.5 倍**。这条比 5h vs 1740h 更能说明数据不是瓶颈 | 需要多模态细粒度控制且能接受画质折扣 → GEM |
| DriveDreamer / DriveDreamer-2 / DrivingDiffusion（本仓库无条目） | 同为可控驾驶视频生成 | **依赖 HD-map 序列 + 3D 框轨迹**这类稠密标注，论文批评它们「only reproduce prescribed motions without truly understanding vehicle dynamics」。GeoDrive 只要 2D 框（且推理时可选）。但要注意 DriveDreamer-2 的 FVD 105.1 在 Table 2 里是第二好 | 已有 HD-map 与 3D 标注、需要多视角一致的多相机生成 → DriveDreamer 系；只有单图与轨迹 → GeoDrive |
| StreetGaussians / [3DGS](../3d-reconstruction/2023-3dgs.md) | 都能沿新轨迹产出画面，都被用于驾驶场景 NVS | **重建 vs 生成**，见 6.2 全表 | 需要真实几何与外观 → 重建派；需要大幅视角偏移或可编辑 → GeoDrive |
| [MonST3R](../3d-reconstruction/2025-monst3r.md) | GeoDrive 的几何前端就是冻结的它 | MonST3R 只出几何（点图、位姿、深度），不生成任何新画面；GeoDrive = MonST3R + 渲染 + 视频扩散。**这是本篇最干净的归因关系**：所有几何正确性来自 MonST3R，所有照片真实感来自 CogVideoX，本文的贡献是把两者接起来的方式 | 只需要动态场景的几何/深度/位姿 → MonST3R（且它开源）；需要生成新视角的照片级画面 → GeoDrive |
| [Epona](2025-epona.md) | 都是驾驶世界模型，都基于扩散，都做未来视频预测 | 见 6.1 全表。**核心差别是「要不要出轨迹」与「长时序 vs 精确可控」** | 长时序 rollout / 需要规划输出 → Epona；短片段精确可控 → GeoDrive |
| [World4Drive](2025-world4drive.md) | 都用视觉基础模型注入几何先验（Metric3D v2 vs MonST3R），都强调度量尺度 | **World4Drive 不生成像素**，世界模型只在潜空间当轨迹评分器；GeoDrive 只生成像素不出轨迹。两者在系统里的位置正交，理论上可以串联（GeoDrive 造数据 → World4Drive 训规划） | 要的是端到端规划器 → World4Drive；要的是可控数据生成器 → GeoDrive |
| ViewCrafter / Gen3C（本仓库无条目） | **方法框架几乎相同**：点云渲染引导 + 视频扩散精修。Figure 3 把它们标为 "Default rendering" | **唯一差别是渲染是否动态**：它们只用首帧点云静态渲染，GeoDrive 加了 dynamic editing。在静态场景（它们的目标域）里这个差别不存在，在驾驶场景里差 56% 的 ADE | 静态场景的相机可控视频生成 → ViewCrafter / Gen3C；动态驾驶场景 → GeoDrive |

**总的适用区间判断**：GeoDrive 是一个**短片段、高可控、几何一致的驾驶视频生成器**，最适合的三个用途是——① 按指定轨迹批量造训练数据（尤其是真实数据里罕见的轨迹）；② 反事实推演（同一起点换不同动作，看后果分叉）；③ 大幅视角偏移的 NVS（重建派在这里会崩）。**最不适合的三个用途**是——① 长时序闭环仿真（25 帧上限）；② 追求最高画质的视频生成（消融显示解冻骨干画质更好）；③ 任何需要「真实场景精确外观」的用途（它是生成不是重建）。

<!--SECTION:repro-->

## 7. 复现判断

**结论：无法复现。空壳仓库，承诺未兑现。**

**开源状态（2026-08-03 复核）**

| 项 | 状态 |
|---|---|
| 仓库 | `antonioo-c/GeoDrive` |
| 仓库体积 | **5 KB** |
| git tree | **只有 1 个 blob（README.md）** |
| LICENSE | **无** |
| 推理代码 | README 的 TODO List 里「Release inference code」**未勾选** |
| 模型权重 | 「Release model checkpoints」**未勾选** |
| 训练代码 | 无 |
| 数据构建脚本 | 无 |
| 最后 push | **2025-06-08**（已停滞近 14 个月） |
| stars | 60 |
| arXiv Comments | 仅「code will be released at this https URL」 |

论文 2025-05-29 上 arXiv（v2），仓库最后一次 push 是 2025-06-08，之后 14 个月无动静。**属于典型的承诺未兑现**。论文本身也未被任何会议接收（PDF 首页标 "Preprint. Under review."，venue 就是 arXiv）。

**可替代的验证路径（理论上可自行拼装）**

所有组件都是开源的，这是本篇少有的好消息：

| 组件 | 开源可得性 | 备注 |
|---|---|---|
| MonST3R | [开源](../3d-reconstruction/2025-monst3r.md)（CC BY-NC-SA 4.0，**非商用**） | 直接可用；注意许可限制 |
| CogVideoX-5B-I2V | 开源（Apache 2.0 / CogVideoX License） | 权重公开可下载 |
| VideoPainter 式注入 | 开源 | 「克隆前 N 层 + 零初始化线性层残差注入」的实现可参考 ControlNet / VideoPainter 代码 |
| 点云投影渲染 | 现成（PyTorch3D / gsplat 等） | z-buffering + 深度裁剪都是标准功能 |
| nuScenes + 2D 框标注 | 公开 | 2D 框可从 nuScenes 3D 框投影得到 |

**但自行拼装的真实成本要交代清楚**：

1. **数据构建是最大的隐性工作量**。25,109 对 video-condition，每对都要跑一遍 MonST3R（整段 clip，不是单帧）+ 渲染 25 帧 + dynamic editing。粗估 MonST3R 单段几秒到几十秒，25,109 段就是**数十到上百 GPU 小时**，且要存下 25,109 段渲染视频（480×720×25 帧，不做压缩的话是 TB 量级）。
2. **训练成本明确但不低**：8×A100-80G × 4 天 ≈ **768 GPU·小时**。按公有云价格粗估是四位数美元量级。
3. **未公开的关键细节会成为障碍**：① condition encoder 的确切结构（论文只说克隆前两层，输入通道怎么改、输出怎么投影没写）；② 式（4）里「selectively fused」的具体机制（是否所有层都注入）；③ dynamic editing 的具体实现（2D 框内的点云如何平移、是刚性移动点还是图像空间 warp、编辑后的空洞怎么填）——**这一条最关键，因为它是本文唯一的原创模块，而论文只用了一段文字描述**；④ 置信阈值 $\tau$ 之外的其他超参（渲染点大小、点云降采样策略）。
4. **复现出来也无法与论文数字对齐比较**：Table 1 用的「1087 段均衡采样轨迹 subset」没有公开采样列表，Table 3 的「5 个 Waymo 场景」也没说是哪 5 个。**这意味着即使拼装成功，也只能验证方法方向是否正确，无法验证具体数值。**

**建议的最小验证实验**（如果只想验证核心主张而非复现全部数字）：

跳过 dynamic editing 和完整训练，只验证「渲染条件是否比数值条件控制更强」这一条。做法：用 MonST3R + 点云渲染造几百段静态渲染条件，在 CogVideoX-5B-I2V 上用 LoRA 或小 condition encoder 训几千步，与一个把数值位姿注入的对照组比 ADE。**这个实验的成本大概是完整复现的 1/50，但能回答最重要的那个问题。** 注意这只对应论文的 `w/o D.E.` 配置（ADE 3.68），不含 dynamic editing 的贡献。

**追踪建议**

- **仓库监控**：`antonioo-c/GeoDrive` 的 TODO List 勾选状态与 commit 活动。已停滞 14 个月，转正的概率**低**。
- **作者动向更值得追**：第一作者 Anthony Chen（PKU）、通讯 Shanghang Zhang（PKU），合作方 Li Auto。工业界合作的论文代码不放通常与内部资产相关，**更现实的期待是看这个思路以另一个名字出现在后续工作里**，而不是本仓库开源。
- **替代关注对象**：任何做「点云/几何渲染引导 + 视频扩散」的驾驶世界模型（ViewCrafter/Gen3C 的驾驶版本、或后续把这套思路接到更强基座上的工作）。这条路线的价值已被本篇证明，跟随者会比原作更快可用。
- 本仓库已有 `open-source-tracking` 流程，下次复核时**继续按空壳仓库处理**，不需要改 `open_source: false`。

<!--SECTION:next-->

## 8. 后续动作

**本仓库内的补齐项（按价值排序）**

1. **补 Vista 条目**（优先级最高）。它是本篇、Epona、以及几乎所有驾驶世界模型的公共对照物，本仓库目前只能「提名字不加链接」。Vista 开源且有权重，是这个方向唯一现成可跑的强基线。
2. **补 CogVideoX 条目**。它是本篇的基座，也是当前开源视频生成的主力模型之一。理解 GeoDrive 的能力上限必须理解 CogVideoX 的能力边界。
3. **补 StreetGaussians 条目**，或至少在 [3DGS](../3d-reconstruction/2023-3dgs.md) 条目里补一个「动态街景」的分支说明。6.2 节那组「生成派 vs 重建派」的分工判断值得沉淀成一个跨方向的横向小节。
4. **补 ControlNet / VideoPainter 条目**（可合并成一条「零初始化旁路注入」方法论笔记）。这套「冻结骨干 + 轻量条件编码器 + 零初始化注入」的模式在本仓库已多次出现，值得单独抽出来写一次，之后各篇直接引用。
5. **考虑写一个「驾驶世界模型的三种目标」横向对比小节**。6.1 那张表的信息量超出单篇范围——「都叫世界模型但一个不出像素、一个不出轨迹、一个两个都出」这件事对读这个方向的人是首要的认知框架。放在 `learning/world-models.md` 里比放在单篇里更合适。

**值得继续追的技术问题**

1. **渲染条件 + 自回归 = 米级可控的长时序？** 6.1 末尾提到的空档。核心难点是逐步重建点云的开销累加与生成帧质量下降污染点云。如果有人做出来了，这会是这条路线的下一个里程碑。
2. **换掉 MonST3R 会怎样？** 本仓库有大量更新的几何基础模型条目（[VGGT](../3d-reconstruction/2025-vggt.md)、[π³](../3d-reconstruction/2026-pi3.md)、[Depth Anything 3](../3d-reconstruction/2025-depth-anything-3.md)、[MoGe-3](../3d-reconstruction/2026-moge3.md)）。GeoDrive 自陈第一条局限就是依赖 MonST3R 精度，**换成更强的前端应该能直接受益**，且这个实验很便宜（前端是冻结的，换了不用重训）。值得留意有没有后续工作做这件事。
3. **推理时复制单图喂 MonST3R 这个 hack 有多大代价？** 论文没做对照。这是一个便宜且有信息量的实验：同一条轨迹，分别用「复制单图」与「真实多视图」的重建结果做条件，比 ADE 与 FID。
4. **dynamic editing 能不能扩展到无标注动态物体？** 现在只覆盖有 2D 框的车辆。用现成的视频分割 + 光流或点跟踪自动发现动态区域并编辑，理论上可以去掉标注依赖。这是本篇最明显的改进方向。
5. **消融里「解冻骨干 FVD 更好」这件事值得独立验证**。如果这个现象稳健，说明冻结策略的代价被低估了，可能存在「先冻结训可控性、再小幅解冻微调画质」的两阶段方案。

**对本仓库判断的沉淀**

- 记一条方法论判断：**当条件与目标之间存在确定性映射时，把映射算出来喂进去，比让网络学它更省数据、更能泛化**。这条在 GeoDrive 上得到了 99.7% 数据节省 + 分布外轨迹泛化的双重验证，值得在读其他「条件生成」类工作时当作检查项——问一句「这个条件能不能直接算成目标模态？」
- 记一条评估判断：**FID/FVD 不是驾驶世界模型的好裁判**。Table 4 的反常（完整模型画质不是最好）与 Table 3 的口径问题（FID 重罚色调偏移、轻罚局部崩塌）都说明这一点。这个方向缺一个能同时衡量「动作执行精度」与「结构可信度」的指标，ADE/FDE 只覆盖了前者且评测器同源。
- 记一条追踪判断：**工业界合作 + 空壳仓库 + 停滞 14 个月，基本可判定不会开源**。以后遇到同类模式（arXiv Comments 写 code will be released、但 TODO 全未勾选且停滞超一年）可以直接降低期待，把精力放在跟随者工作上。
