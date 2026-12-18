# 知识库记忆（KB-MEMORY）

> 当前 8 个 skill（paper-analysis / material-learning / course-builder / paper-compare / repro-plan / open-source-tracking / frontier-tracking / concept-note）每次运行先读本文件，收尾按需更新。
> 分工：indices/ = 结构化机读事实；本文件 = 叙事性决策与待办。

## 2026-12-08：Pi4 文献与源码分析完成，本地效果验证待办

- **分析与证据已落盘**：[Pi4 深析](papers/3d-reconstruction/2026-pi4.md) 覆盖 `2611.23144v1`、固定源码 `b9f771f02c5d643523773a95c733e7ea2ba6c171`、核心公式、训练／推理、性能协议与开放范围；8 张原文图片及来源清单保存在专属 assets。同日并行独立复核未发现公式、尺度源码、主要数字和许可的实质性错误；核查口径见 [source-check](reports/2026-12-08-pi4-source-check.md)。
- **比较处置**：纳入既有 [visual-geometry-foundation-models §3.14](comparisons/3d-reconstruction/visual-geometry-foundation-models.md)，保留历史表；新增数字限定为 Pi4 作者同协议报告，未进行本地复测。
- **完成边界**：文献与静态源码分析已完成，GPU 推理／效果／速度显存实测未做，`reproduction: none`。完整 loss／训练实现、scorer／split／方差、实际权重加载及训练数据取得与许可仍未验证；代码与权重的非商用及第三方许可限制继续保留。后续本地验证仍登记于 [research-backlog](reports/research-backlog.yaml) 的 `pi4-effect`。

## 2026-11-30：Codex 技能注册与旧清单收尾

- **技能共用同一事实源**：新增 `.agents/skills -> ../skills`，Codex 从仓库发现 8 个公开项目级 skill，均按 `SKILL.md` 描述选择；论文阅读与深度分析已合并为 `paper-analysis`，新增 `material-learning` 和 `course-builder`。`concept-note` 仍须用户要求落盘，不新增后台扫描。旧 `paper-read`、`deep-analysis` ID 只保留工作台兼容映射。
- **旧 Tier-2 33 篇已全部完成**：此前完成 5 篇（iLRM、MetricAnything、LSRM、No Pose No Problem in 4D、RayDer），本次补齐其余 28 篇，均为 `status: analyzed`：3D 重建 6、图像匹配 3、视觉基础模型 4、视觉重定位 4、世界模型 11。保留原历史清单，完成状态见 [扫描记录](indices/frontier-scans/README.md)。本次没有扩展新的扫描窗口。
- **对比处置**：更新 `streaming-3d-reconstruction`、`visual-geometry-foundation-models`、`scene-representation-paradigms`、`image-matching-methods`、`visual-pretraining-paradigms`、`feed-forward-visual-relocalization`、`driving-world-model-objectives` 七份既有对比，并补充世界模型与视觉预训练方向判断。没有为这批另建平行对比。
- **批次核查边界**：独立核查覆盖 28 篇的核心方法、主要公式、代表结果、图注和可取得的官方代码树；修正 AnyMatch 的 AUC@20° 数值归属，GeoWorldAD 已链接现有 StreamVGGT 谱系条目。抽查不等于逐式穷举，也不等于实验复现。Orbis 2 为部分训练公开，缺完整训练入口、DF 实现和 recipe；Genie Sim PanoWorld 未定位可确认的官方发布入口。其余代码、权重、数据和许可缺口保留在各篇复现判断中，不以仓库链接代替可复现性。
- **当前规模与验证**：112 篇（按主目录：3D 重建 60、世界模型 20、图像匹配 11、视觉基础模型 11、视觉重定位 9、高效训练推理 1）；开源三档为未开源 34 / 仅推理 21 / 训练含部分 57，部分公开不等于训练链完整。重建全部索引；28 篇正文结构、链接、谱系、公式格式及 60 张引用图片静态检查通过，`fix_inline_math.py` 残余 0，`pytest` 为 **43 passed**。未下载大模型权重、训练模型或独立复测论文指标。

## 约定与偏好
- 命名：`papers/<direction>/<year>-<slug>.md`，slug 全仓库唯一。
- 风格：结论先行；证据与推断分开标注；中文。
- 对比维度按方向稳定复用（见各 comparisons 文件末尾"建议固定对比维度"）。
- 谱系信息写两处：frontmatter 的 supersedes/builds_on + 正文「方法谱系」小节标准 markdown 链接。
- 新增/改动论文后运行 `python3 scripts/build_indices.py` 重建索引。
- **分析新论文必做横向对比判断**（paper-analysis SOP）：查同方向相似论文，决定纳入现有对比 / 新建对比 / 暂记待攒；正文「## 6.」不留空。
- **分析新论文必挂前置知识**（paper-analysis SOP）：frontmatter 填 `prerequisites: [doc#anchor]`，正文「## 前置知识」每条说明「这篇哪里用到它」。可选锚点见 `indices/prerequisites.md`；`build_indices.py` 校验锚点，**引用错误 exit 1**。

## 方向判断在哪里（2026-08-04 迁出）

**方向性判断不再写在本文件**，改为每方向一个 `comparisons/<direction>/insights.md`（`type: direction-insights`）。它们与该目录的 comparison 文件同级：comparison 存「谁和谁怎么比、数字是多少」，insights 存「从这些数字里得出的、跨论文成立的判断」，每条判断指回 comparison 的 §x 并标注证据强度（论文级对照 / 机制推断）。

| 方向 | insights | 当前最重要的判断（一句话）|
|---|---|---|
| 3d-reconstruction | [insights.md](comparisons/3d-reconstruction/insights.md) | 一致性是分尺度的；短板在全局组织不在网络 |
| image-matching | [insights.md](comparisons/image-matching/insights.md) | 成对匹配器质量仍是整条链路瓶颈；泛化与 in-domain 精度可交易 |
| world-models | [insights.md](comparisons/world-models/insights.md) | 「世界模型」一词已坍缩，先定位输入输出方向 |
| vision-foundation-models | [insights.md](comparisons/vision-foundation-models/insights.md) | 同一设计特性会被相反估值，取决于下游任务 |
| visual-localization | [insights.md](comparisons/visual-localization/insights.md) | 「地图是什么」决定建图成本/精度上限/失败模式 |

**本文件此后只留跨方向的工作方法**（见「跨方向工作方法」节）与项目状态（入库批次、缺口、待办、流程决策）。新得到一条判断时：属于某个方向 → 写进那个 insights.md；跨方向可复用的核查/读表手法 → 写进本文件或对应 skill。

## 跨方向工作方法

这些手法与具体方向无关，任何方向的阅读与核实都适用。**成文的完整 SOP 在 skill 里**（`open-source-tracking` / `frontier-tracking` / `deep-analysis`），这里只留 skill 里没有的判断。

- **要下「零开源」结论必须走四路核法**（单查 arXiv 不足）：arXiv **各版本** Comments → HTML 全文含**脚注/致谢/结论** → `curl "https://api.github.com/search/repositories?q=<名>"` 看 `total_count`（**`total_count: 0` 才是有力否证**）→ 猜几个作者/机构 owner 拉 `raw.githubusercontent.com/.../README.md` 看是否 404。实例：HD-VGGT 四路全空。完整版已入 `open-source-tracking` skill。
- **反向也成立：官方源全无标注就是有力否证，不必悬着标「待核验」。** MUSt3R 的 Highlight 状态即据此定为普通 accept（arXiv comments 只有 "Accepted at CVPR 2025"，官方 README bibtex 与 CVF 页面均无标注）。
- **奖项必须读会议官方 awards 页**，arXiv comments 不含 venue 时只查 arXiv 无法确认。且 **agent 报的奖项级别也要回官方名单对一遍再进 frontmatter** —— 这一条纠出过会议审计报告把 MASt3R-SLAM 误标为 CVPR 2026 best-paper-honorable（实为 CVPR 2025 Highlight + Best Demo HM）。
- **不要凭记忆猜 arXiv id。** 猜过 4 个（2602.03649 / 2601.10510 / 2604.05737 / 2606.17217），`curl` 回来全是无关论文（Ta2O5 相图、编码缓存、PLACES workshop、电力系统随机分配）。正确做法：grep 扫描报告里的标题拿真 id，再用 `citation_title`/`citation_date` meta 标签与 Comments 核。**假 id 进 frontmatter 会污染差分机制。**
- **论文没给的超参先翻官方 config，比标「待核验」有用。** MASt3R-SLAM 正文只写 $\lVert\cdot\rVert\_\rho$ 泛指鲁棒核不给阈值，从官方 `config/base.yaml` 拿到 `huber: 1.345`、`Q_conf: 1.5`、`sigma_ray: 0.003`。
- **散文数字与表格对不上就是信号。** VIDAR 摘要/正文/结论三处宣传的 headline 0.676 在任何表格里都不存在，且与无位姿基线 0.661 几乎重合 → 由此推断出真贡献的位置。
- **跨论文引用数字必须标来源（自报 / 某篇复算 / 统一 benchmark），三者不可同表并列；量级差距可信，个位数差距不可比。** 这条在四个方向各自都撞到实例（各方向 insights 里有具体案例），是本仓最高频的读表规则。
- **`license.spdx_id` 单独看会误导** —— 它只报代码许可，权重可能另有一份更严的（Franca 徽章 Apache-2.0 但 `LICENSE_MODEL` 是 Research-Only RAIL-AMS 禁商用）；反过来**无 LICENSE ≠ 宽松**（作者保留全部权利，比 CC BY-NC 更严）。核仓库时必须查有没有第二份许可文件。
- **工具坑**：未认证 GitHub API 限额 60 次/小时，批量核实很容易打满。fallback 用 WebFetch 看渲染页（能拿文件树/README/TODO，但**版本号之类细节会读错**）。查版本/tag 优先 `git ls-remote --tags --refs <url>`，不吃 API 限额。

## 各方向缺口
- multimodal-learning / reasoning-agents：暂无论文，学习路线待方向有内容再建。
- 3d-reconstruction：历史脉络见 comparisons/3d-reconstruction/development-survey.md（2000-2026 全景）。
  - 已补（2026-07-01）：COLMAP/NeRF/DUSt3R/3DGS/VGGT + MASt3R/MapAnything/CUT3R；前馈链 DUSt3R→MASt3R→VGGT→MapAnything/CUT3R 成形。
  - **全 12 篇已深度化（2026-07-02）**：架构解析/核心原理/关键公式(LaTeX)/训练推理/效果性能小节 + 嵌入 arXiv 关键插图（存 assets/，标来源）。公式经 scripts/fix_inline_math.py 修复 GitHub 渲染。
  - **survey 缺口全部补齐（2026-07-10，+13 篇深度）**：SIFT/KinectFusion/Instant-NGP（历史 landmark）+ Spann3R/Fast3R/MV-DUSt3R/MonST3R/MegaSaM/Stream3R/Wint3R/TTT3R/OmniVGGT/HunyuanWorld-Mirror。development-survey.md 的 🟡/⬜ 已清零，本方向独立分析共 25 篇。注：MegaSaM 非 landmark（强但非奠基）；Fast3R 实为 CVPR 2025（slug 2025-fast3r）。
  - **+3 篇单目/多智能体（2026-07-23，deep-analysis workflow）**：MoGe-3（2026-moge3，单目几何 2D→3D 稀疏体素细化，未开源 code coming soon）、FoundationGeo（2026-foundationgeo，ECCV 2026，单目 metric 逐像素标定场，开源 MIT+训练+HF 权重）、MAGiSt3R（2026-magist3r，多智能体协作前馈重建+PGO，未开源）。本方向独立分析共 28 篇。对比处置：MoGe-3/FoundationGeo 纳入 visual-geometry-foundation-models.md 新增「§3.7 单目几何分支」；MAGiSt3R 纳入 streaming-3d-reconstruction.md 新增「多智能体协作」维度（该线首个多智能体分支）。
  - **+1 篇动态 4D（2026-07-27）**：D4RT（2026-d4rt，Google DeepMind，arXiv 2512.08924）。核心是**查询式统一解码接口**——编码一次得固定 Global Scene Representation，之后任意时空查询 `q=(u,v,t_src,t_tgt,t_cam)` 独立 cross-attend 解码，同一 decoder（仅 144M）覆盖 3D 跟踪/点云/深度/内外参；Fig.3 位姿精度与 200+ FPS 同时最优。本方向独立分析共 29 篇。对比处置：纳入 visual-geometry-foundation-models.md 新增「§3.8 查询式统一接口分支」（与 §3.7 单目分支并列，是稠密逐帧派之外的另一个轴）。**未开源**（项目页与 arXiv 均无仓库入口）。注：`landmark: false`（best paper ≠ landmark，沿用 VGGT 先例）。**CVPR 2026 Best Paper 已于 2026-07-29 经官方 awards 页核实**（`cvpr.thecvf.com/Conferences/2026/News/Best_Papers`），"待核验"标注已从 frontmatter/正文/对比文件全部移除；同页拿到完整名单（Best Student Paper = Native and Compact Structured Latents for 3D Generation；Best Paper HM = NitroGen、SAM 3D），据此还纠出会议审计报告把 MASt3R-SLAM 误标为 CVPR 2026 best-paper-honorable（实为 CVPR 2025 Highlight + Best Demo HM）。**教训**：arXiv comments 字段不含 venue 时只查 arXiv 无法确认奖项，必须读会议官方 awards 页；反过来 agent 报的奖项级别也要回官方名单对一遍再进 frontmatter。
  - **+3 篇谱系承重节点（2026-07-29，单 agent 落盘路径 ×3 并行）**：补的都是「仓库有后代却缺祖先」的断链。MoGe（2024-moge，arXiv 2410.19115，CVPR 2025 Oral，微软）——MoGe 线的根，确立「仿射不变点图 + ROE 对齐求解 + 多尺度局部损失」配方，MoGe-3 的体素细化是加在这套配方之上；**已开源且训练代码齐全**（`docs/train.md`、权重 `Ruicheng/moge-vitl`），与 MoGe-3 权重未发布形成对照。MUSt3R（2025-must3r，arXiv 2503.01661，CVPR 2025，NAVER LABS）——DUSt3R 对称化 + **解码器逐层记忆**（近似 KV-cache）+ 末层→浅层 3D 反馈，是 Spann3R/CUT3R/STream3R 这条 memory-based streaming 分支的技术源头；最有说服力的单点是 CO3Dv2 上无全局优化的 97.0/92.7 反超带 GA 的 DUSt3R-512（96.2/86.8）。MASt3R-SLAM（2024-mast3r-slam，arXiv 2412.12392，CVPR 2025 Highlight + Best Demo HM，帝国理工）——不改网络，把 MASt3R 两视图先验包成完整实时 SLAM（迭代投影匹配把 2000ms→2ms，回环消融 EuRoC ATE 0.029 vs 0.233m 约 8×）；是本仓 streaming 线里唯一有显式后端与回环的方法。本方向独立分析共 32 篇，全仓 49 篇。
    - **对比处置**：MUSt3R + MASt3R-SLAM 合并进 `streaming-3d-reconstruction.md` 新增「§4.5 同任务、不同评测协议」——**不并入 §3 的统一 benchmark 表**，理由与 MAGiSt3R 的处置一致：那张表的数值是 LingBot-Map 论文用同一套脚本重跑各 baseline 得到的，这两篇的 TUM/EuRoC/ETH3D-SLAM 自报数值协议不同源，绝对值不可跨表比较。MoGe 补进 `visual-geometry-foundation-models.md` §3.7 作为该分支谱系锚点 + development-survey 时间线表。
    - **许可证坑**：MUSt3R 不是常见的 CC BY-NC-SA 4.0，而是 **NAVER 自定义 Non-Commercial License**（自带许可自动终止条款 + 第三方贡献无偏授权给 NAVER），商用评估不能套 CC 系列经验；`NOTICE` 另专门警示训练用的 **Map-free 数据集许可尤其严格**（与 MASt3R 同一风险）。
    - **奖项核实（延续 D4RT 的教训）**：agent 给 MUSt3R 写的 venue 带「Highlight 状态未独立核实」，我回官方源核了——arXiv comments 只有 "Accepted at CVPR 2025"，官方 README bibtex 与 CVF 页面均无 Highlight/Oral 标注，据此定为普通 accept。**反向用法成立**：官方源全无标注是有力否证，可以据此下结论，不必悬着。MASt3R-SLAM 的 Highlight + Best Demo HM 则在 arXiv comments 与项目页双源确认。
    - **公式细节补法**：MASt3R-SLAM 正文只写 $\lVert\cdot\rVert\_\rho$ 泛指鲁棒核、不给阈值，agent 据此标了「待核验」。从**官方 `config/base.yaml`** 拿到实证值 `huber: 1.345`（标准 Huber-1.345）、`Q_conf: 1.5`（即 $q\_{\min}$ ）、`sigma_ray: 0.003`。**论文没给的超参先翻官方 config，比标待核验有用**。
  - **+12 篇（2026-08-03，综述/评测 2 + 3D 主线 10）**：R³、Trust3R、AMB3R、StreamVGGT、Dens3R、4D-LRM、E3D-Bench、前馈 3D 综述、Glob3R、HD-VGGT、IGGT4D、VGGT-World。本方向独立分析共 44 篇，全仓 61 篇（未开源 17 / 仅推理 12 / 训练开源 32）。
    - **对比处置**：全部并入 4 个 3d-reconstruction 对比文件，新增 5 个小节。`visual-geometry-foundation-models.md` +§3.10（AMB3R vs Glob3R：表示层 vs 优化层）、+§3.11（Dens3R/HD-VGGT/Trust3R 三个正交增量）、+§3.12（E3D-Bench 评测口径警告）、+§3.13（VGGT-World 声明为边界，不并入总表）。`streaming-3d-reconstruction.md` +§4.6（StreamVGGT vs STream3R 命名易混）、+§4.7（流式四个机制轴），并把 StreamVGGT 从「消融/历史 baseline」提为独立推荐档。`scene-representation-paradigms.md` +§3.5（4D-LRM 第四种范式：前馈 + 可渲染表示）。`development-survey.md` 修时间轴错误 + 重写 §4/§5。
    - **本批的判断已迁出**至 [3d-reconstruction/insights.md](comparisons/3d-reconstruction/insights.md)：一致性分尺度（§1）、声称硬度 ≠ 实现硬度（§4）、E3D-Bench 口径不可混用（§7，含「回查 VGGT/CUT3R/Fast3R 数字来源」的待办）、四个空壳仓库与两个反向发现（§8）、谱系断裂 P0/P1/P2 与时间轴修正（§9）、优先实验（§10）。
    - **Dens3R 的 venue 三方冲突未定**（arXiv 无 Comments / README BibTeX 写 ICLR 2026 / ar5iv 渲染 ACM 模板），slug 与 `venue: arXiv` 暂不动。（该篇的许可证冲突与权重分叉陷阱见 insights §8。）
  - **+4 篇（2026-08-03 第二批，3D 主线）**：OmniX（2026-omnix，ECCV 2026，建在 DA3 上做稠密 4D 轨迹）、LRFM（2026-latent-riemannian-fm，冻结 VGGT latent 上做黎曼流匹配）、VIDAR（2026-vidar，VIO 度量尺度 + DA3 稠密几何的零训练集成）、VidMap（2026-vidmap，非因果视频 SfM，零可学习参数）。本方向独立分析共 48 篇，全仓 **77 篇（未开源 24 / 仅推理 13 / 训练开源 40）**。
    - **对比处置**：全部并入 `visual-geometry-foundation-models.md`（442 行），新增 §3.8.1（OmniX 与 D4RT 同列 4D 分支）、§3.8.2（VidMap + VIDAR 的「不训练」分支），LRFM 并入既有 §3.13 边界节与 VGGT-World 并列；VidMap 另进 `streaming-3d-reconstruction.md` 新增 §4.8（作为**边界与反例**，非因果却打赢该表三个方法）。四篇正文 §6 均加了反向定位段。
    - **本批的判断已迁出**至 [3d-reconstruction/insights.md](comparisons/3d-reconstruction/insights.md)：query 间自注意力冗余而交叉注意力是承重墙（§3，OmniX 与 D4RT 独立同向）、「不训练」是正当贡献形式且短板在全局组织（§2）、LRFM↔VGGT-World 的超球面流形证据链（§6）、VidMap「代码可跑但对不上论文」（§8）、优先实验（§10）。
    - **两篇的可信度分层要记在本文件**（属于读表纪律而非方向判断）：**OmniX 三项风险** —— 259 blob 无 LICENSE；显存 21999 MB 全表最高（St4RTrack 的 6.7 倍）且 $T^2$ 输出规模随帧数二次增长，32 帧泛化只有声明无数据；训练数据源各方法完全不同 + data scaling 陡峭（2.8K→13.9K 场景 APD3D +34%）使**架构贡献与数据贡献无法分离**；且未公开是否冻结 DA3 主干 / 用哪个尺寸 checkpoint，直接决定 568.7M 对应哪个配置。**VIDAR 两类结论差一档不可混引** —— 尺度结论硬（ $\lvert \ln s \rvert$ 0.458→0.009 跨序列一致）；**F-score 结论脆**：Table II 逐序列看 VIO 只在 `V1_02` 压倒性胜出（0.528 vs 0.025，基线近乎崩掉），其余 4 条可比序列全部不如无位姿基线，且表注明写 `V2_02` 被排除在 VIO 均值外 ⇒ **三列均值严格不可比**。
  - beginner 前置知识地图：learning/3d-reconstruction-prerequisites.md。**2026-07-31 重构**：概念正文外迁到 learning/basics-*.md，本文只做编排（读序图 + 每概念一行「在这个方向里为什么需要」+ 链接 + 5 步最短路径），380 行压到 ~135 行。自绘配图仍在 assets/learning/3d-reconstruction-prereq/（脚本 scripts/gen_prereq_figs.py），图注引用路径随正文迁到 basics-3d-geometry.md 与 basics-deep-learning.md，因两者同在 learning/ 下故相对路径不变。
- world-models：X-Mind（2026-x-mind，小鹏 X- 系列，arXiv 2606.28758）已入库并纳入 xpeng-x-series-world-models.md 对比。注意 arXiv 2604.20289 是 X-Cache（已在 efficient-training-inference），非新论文。
  - **+1 篇分层机器人基础模型（2026-08-04，微信推文来源）**：τ0-VLA（2026-tau0-vla，罗剑岚团队 / Shanghai Innovation Institute + Agibot Finch + CUHK，**无 arXiv 编号，只有项目页 PDF**）。核心是把「下一个子任务选哪个」当成可加算力的推理问题：world model 想象每个候选执行完的画面 → value model 打分 → beam search 留 top-B → reflective model 拍板，且用同一次前向的 token 置信度自适应决定要不要走这条贵路径。本方向独立分析共 9 篇，全仓 **83 篇（未开源 25 / 仅推理 15 / 训练开源 43）**。
    - **方向归属判断：不新建方向。** 落 `world-models`（`direction: [world-models, robotics-autonomous-driving, generation-diffusion]`，与 DreamZero 同构）。理由是本方向已不只做驾驶视频生成，`robot-world-action-models.md` 这个对比已把机器人 WAM 收在这里。**触发拆分的条件已写下**：机器人分层 VLA 积累到 5 篇以上（π0.5 / π0.7 / Helix / Gemini Robotics 1.5 / Hi Robot 都是候选）再拆 `robot-foundation-models`；现在拆会让驾驶与机器人两半都变薄。
    - **对比处置**：并入 `robot-world-action-models.md`，并新建一节「世界模型放在链路的哪一环」——这是该表此前没有的区分维度（进动作链路 vs 只进打分）。判断已迁出至 [world-models/insights.md](comparisons/world-models/insights.md) §8（第四种形态 + 「输出流向哪里」这个问法 + 观测不可判定性这类失败原因）、§9（新的开源形态）、§10（π0.5 升 P1、新增 π0.7 与 τ0-WM/LWD）。
    - **本篇最需要记的坑：主页有两个数字在论文里核不到。** 主页宣称「TTC +15–24pp」「revisable memory +11.0pp」；PDF 共 6 表 5 图、实验章节只有 A–D，前者勉强可从 Fig. 4 反推，**后者完全找不到出处**（附录 C-H 提到做了这个消融，但结果没报）。已在正文与对比文件双处标注「引用前必须回论文核，目前核不到」。**无 arXiv 编号 ⇒ 无版本史可查 ⇒ 无法判断这是版本差异还是漏表**，这是「只有项目页 PDF」的论文的系统性风险。
    - **开源核实的新手法（已加进 insights §9）**：把**论文方法节的每个命名组件当关键词去检索完整文件树**。τ0-VLA 仓库 295★/Apache-2.0/158 文件/有 train.py+DeepSpeed 四套配置，任何常规开源度检查都给高分；但 `world`/`value`/`reflect`/`search`/`plan`/`memory`/`ttc` **全部无实现**（唯一命中 `world` 的是数据集名和 `WORLD_SIZE` 环境变量）——开源的只有低层 VLA，论文全部核心贡献零代码零权重。**这比读 README 的 TODO 清单可靠，因为 TODO 可以整条不写**（HF README 明说了缺什么，GitHub README 没说）。Issue #1 就是问高层代码，2026-07-29 提出至今零回复。
    - **中文社区把它当「开源版 π0.7」在用，这个说法只在低层成立**——高层那半边并不存在。已在对比文件结论先行处点明。
- image-matching / visual-localization / vision-foundation-models / world-models（2026-08-03 第二批共 12 篇 + 3 个新对比）：
  - **新建 3 个对比文件**：`comparisons/image-matching/multiview-efficiency-zeroshot-axes.md`（225 行，MV-RoMa / VMatcher / DINOv3-Match 按**三条正交轴**组织——视图数量 / 算子 / 特征与关联方式，不做排名，与既有 `image-matching-methods.md` 互补）、`comparisons/world-models/driving-world-model-objectives.md`（174 行，围绕「术语坍缩」——"world model" 实指生成器+规划器 / 打分器 / 可控编辑器三种不同东西）、`comparisons/vision-foundation-models/visual-pretraining-paradigms.md`（166 行，五种预训练范式）。另更新 `dino-family.md`（204→218 行，补 Franca）与 `robot-world-action-models.md`（补 V-JEPA 2 实证数字，替掉「待补」占位）。
  - **本批的判断已迁出**至三个 insights：
    - [vision-foundation-models/insights.md](comparisons/vision-foundation-models/insights.md) —— GenCeption Table 2 唯一受控跨范式对照 + 「同性质相反估值」读法（§1）、官方 DINOv2 强度很大程度来自蒸馏（§2）、DINOv2/v3 patch 特征混入位置信息（§3，Franca 熵测量 × DINOv3-Match 消融双源）、同参数量对照的价值与边界（§4）、GenCeption 强主张不成立（§5）、许可证与「全开源」名实（§6）。
    - [image-matching/insights.md](comparisons/image-matching/insights.md) —— 成对匹配器仍是瓶颈（§1）、泛化与 in-domain 可交易（§2）、协议不统一的实例全表（§4，含 VMatcher ScanNet 25.0 也是零样本这条原创辨析）、可当设计缺省的三条机制洞察（§5）。
    - [world-models/insights.md](comparisons/world-models/insights.md) —— 术语坍缩（§1）、世界模型帮规划的唯一干净量化（§2）、几何先验显式 vs 隐式注入（§4）、FID/FVD 跨表作废（§5）。
- vision-foundation-models：**DINOv2 科普推文的可用信息已提炼（2026-08-04，无新论文入库）**。用户给的推文（"为什么 DINOv2 成了 SLAM、稠密匹配算法的标配"）绝大部分内容 insights §1/§2/§3 与 `dino-family.md` 已覆盖，只有两条是仓库此前没有的判断，已写入 [vision-foundation-models/insights.md](comparisons/vision-foundation-models/insights.md)：
  - **§3b 全量微调 DINOv2 主干可能反降泛化**——MARCO（CVPR 2026 Oral）发现全量微调在训练集关键点上涨分、但在**未见关键点/类别上掉到冻结版之下**。与 §2 互补：DINOv2 的通用性既不能全记在配方账上、也不能假设微调后它还在。可执行结论：开放集稠密匹配默认冻结主干，要适配走 AdaptFormer（<2% 参数）或 LoRA；**做了全量微调就必须同时报训练集与未见关键点两组数**。**证据等级标为「机制推断（待一手核实）」——MARCO 尚未入库**，已在 §9 记为 P1，落 `papers/image-matching/` 后可升到论文级。
  - **§3c 「CLS + patch 双输出」是它在 SLAM/匹配里被结构性选中的原因**——一次前向同时给全局描述子（"我在哪"/VPR）与逐 patch 稠密特征（"周围长什么样"/跟踪），一个主干覆盖两件事。表里逐个说明替代品缺哪一半，其中信息量最大的一行是 **DUSt3R/MASt3R 自带 ViT 是成对设计、无法对单图产出全局描述子，所以替不掉 VPR 主干**——这就是 MASt3R-SLAM 仍要单独挂检索模块的结构性原因。
- 其余方向缺口随阅读补充。

## 未完成意图
- [ ] **NVIDIA Alpamayo 效果评估**（用户 2026-11-30 指定为后续任务，尚未开始深析/实测）：入口为 [官方开发者中心](https://github.com/NVlabs/alpamayo-recipes) 与 [原始模型仓库](https://github.com/NVlabs/alpamayo)。本次核对官方 README，开发者中心已列出 Alpamayo 2 Super 与 2 Edge，原始仓库提示后续开发迁往新版本；正式执行时重新确认具体版本，不混用 R1/1、1.5、2 的成绩。重点评估推理对轨迹规划的真实收益、开环与闭环指标、长尾场景、延迟/显存，以及代码、权重、训练数据和许可；与本库驾驶世界模型按可比协议对照。
- [ ] **Pi4（π⁴）本地效果验证**（2026-12-08 文献／静态源码分析及独立复核已完成，GPU 实测未做）：[分析](papers/3d-reconstruction/2026-pi4.md)、[来源与独立复核](reports/2026-12-08-pi4-source-check.md) 和既有比较已接入。后续在相同输入／对齐协议下验证几何与运动联合效果、动态场景一致性、原生度量尺度、长序列泛化及速度显存，区分作者报告与本地测量；完整训练实现、scorer／split／方差、权重实际加载和训练数据许可仍有缺口。
  - 两项后续沿用 `deep-analysis` 与 `paper-compare`，按 `open-source-tracking` 的口径区分发布范围；实测前明确数据、硬件与复现步骤。Alpamayo 仍为入口登记，Pi4 已完成文献／源码分析，两者均未启动本地模型评估；未推进常规前沿扫描窗口。
- 复现 planned 列表见 indices/directions.md 各方向「复现状态」。

## 跟踪基础设施（2026-07-23 新增）
- **开源跟踪**：skill `open-source-tracking` + `scripts/scan_open_source.py`。从 frontmatter 的 open_source/training_open_source 分三档（未开源/仅推理/训练开源）写 `indices/open-source.md`；`--stale` 按 `oss_last_checked`（可选 frontmatter 字段）陈旧度列出待重审。每次被问到未开源论文时重新核实 GitHub/Releases，状态变了就回填 frontmatter + oss_last_checked。当前 **83 篇：未开源 25 / 仅推理 15 / 训练开源 43**（2026-08-04，τ0-VLA 并入后）。
  - **核实手法补充（2026-08-04，τ0-VLA 教训）**：文件树存在 ≠ 核心贡献存在。除了「双向都不信 README」，还要**把论文方法节的每个命名组件当关键词去检索完整文件树**，看有没有落点。仓库星数、许可证、文件数、有没有 train.py 这些表面信号会一致给高分，但方法主体可以整块不在。
  - **`--stale` 加了 90 天阈值（2026-07-29）**：原实现只按 `oss_last_checked` 排序、不过滤，清单恒等于「全部 22 篇非训练开源论文」，刚核完的也在列，起不到筛选作用。现默认只列超 90 天或缺失的；`--max-age=all` 看全部，`--max-age=<n>` 自定义。**核验本次回填要用 `--max-age=all | grep <日期>`**（默认视图里刚核的会被正确过滤掉）。踩过的坑：`(_age_days(...) or 10**9)` 在 age=0（当天核实）时被短路成「从未核实」，已改成显式 `is None` 判断，并在 `tests/test_scan_open_source.py` 钉住（新增 6 个测试，共 22 passed）。
  - **全量重审 2026-07-29（18 篇 `never` → 全部回填）**：档位**无一变化**，46 篇分布仍是 11/10/25。逐篇核到的事实：LingBot-Map 有 benchmark/preprocess 但确无训练代码，README 只承诺"更强模型 coming soon"；LoMa README checklist「Provide training code」「Merge training code into main」仍未勾（frontmatter 记 false 正确）；VGGT-Ω 仅 `examples/`+`vggt_omega/`，权重 HF gated 需申请审批；WinT3R TODO 三项（点云位姿估计/评测/训练代码）全未勾；OmniVGGT 的 README TODO 反而**滞后于仓库实况**（`train_omnivggt.py` 已在，TODO 仍标未发布，故 partial 判断正确）；DA3 仓库确为 inference-only，权重分档许可（Base/Small/Metric Apache-2.0，Giant/Large/Nested CC BY-NC 4.0）；MegaSaM 依赖外部 DepthAnything + RAFT 权重，无训练代码；TTT3R 仅 demo/eval，复用 CUT3R 权重；LightGlue 训练代码在同组织独立仓库 `cvg/glue-factory`（正文早已写明，`"\\"` 判断留）；COLMAP 现行版本 **4.1.1**（已从 3.x 大版本跃迁）；PCL `gpu/kinfu` 与 `kinfu_large_scale` 仍在 master；X 系列四篇 + 小米一篇项目页均**无任何代码/权重入口**，且 **X-Mind 项目页 `x-mind.github.io` 已 404**（frontmatter 行尾注明）。
  - **工具坑**：未认证 GitHub API 限额 60 次/小时，批量核实（每篇 1-2 次调用）很容易打满，之后一小时内全部返回 `API rate limit exceeded`。fallback：WebFetch 看渲染页（能拿文件树/README/TODO，但**版本号之类细节会读错**——COLMAP 那次我先怀疑 WebFetch 报的 4.1，实际用 `git ls-remote --tags` 核准确实是 4.1.1，是我的先验过时）。查版本/tag 优先 `git ls-remote --tags --refs <url>`，不吃 API 限额。
  - **重审记录 2026-07-31**（5 篇最老记录 + 5 篇 X 系列，8 篇 `oss_last_checked` 推进到 2026-07-31）：**1 篇记录确实过期已改**——Reloc-VGGT 的 `weights_availability` 还写着 "as of 2026-06-04" 且早于「确认空壳」这个结论，已同时改 `oss_last_checked` 与 `weights_availability`（git tree 仅 1 条 README.md，正文只有标题一行「# Reloc-VGGT」，无代码/无 TODO/无 coming-soon 承诺）。其余状态未变：MoGe-3（README 第 50 行仍写 coming soon，权重表 vitg/vitl 仍标 coming soon）、MAGiSt3R（项目页仍只有 coming soon，页内 GitHub 链接全是模板/他人项目 nerfies、GO-SLAM）、D4RT（arXiv 摘要页只有项目页，页内唯一 github 链接是 antimatter15/splat 查看器；`Kevin-thu/D4RT` raw README 404）、X 系列 5 篇（arXiv 摘要页仍无仓库/项目页/release 承诺）。**尚有 16 篇停在 `2026-07-29`** 未推进（含 SIFT/KinectFusion 这类历史论文，无需跟踪）。
  - **⚠️ `training_open_source: "\\"` 占位值已全量清零（2026-08-03，10 篇）**：这个损坏占位是本仓遗留约定，语义模糊到会误导——它同时被用来表示「训练码未发布」和「本方法不需要训练」两种完全不同的状态。清理时**必须三分而非二分**：(a) `false` = 训练码存在但未发布，是真实复现障碍 → romav2（49 blob 无 train）、vggt-omega（36 blob）、Depth-Anything-3（133 blob）、WinT3R（只有继承自 CroCo 的 `croco/pretrain.py`，本方法自身脚本缺失）、lingbot-map（1027 blob 全是推理与部署）、**MegaSaM**（摘要明写 "careful modifications to **training** and inference"，即确实重训了 DROID-SLAM 谱系网络，只是不发布）；(b) `n/a` = **方法本身无可学习参数**，无 train.py 是正确状态、不构成障碍 → VidMap（正文 2.4 明写「这篇论文没有训练」，全部神经模块是冻结的现成模型）、**MASt3R-SLAM**（274 blob 里 train 脚本全在 `thirdparty/mast3r/` 下，正文第 42 条明写不训练新网络，直接把 MASt3R 冻结权重当黑盒调用）；(c) `partial` = **训练在独立官方仓库** → LightGlue（主仓库仅推理，训练与评测在 `cvg/glue-factory`）；另 TTT3R 核出**有 `src/train.py`** 直接上调为 `true`。**辨别 (a) 与 (b) 的判据是读论文正文有没有训练，不是看仓库有没有 train.py**——MegaSaM 与 MASt3R-SLAM 仓库表现相同（都无自身 train 脚本）但结论相反。`scripts/scan_open_source.py` 把 false/n/a/unknown 都归「仅推理开源」一档，所以这个区分**不影响统计口径，只影响读者是否会误判复现障碍**——这正是它值得花时间做对的理由。三篇正文里引用旧占位值的段落也已同步改写（vidmap 第 464 行、lightglue 第 36 行、romav2 第 36 行）。
  - **新增未开源 4 篇（2026-08-03 批次核实）**：E3D-Bench、Glob3R、IGGT4D 三个是**确认的 README-only 空壳**（核法见下），HD-VGGT 是**零开源已四路核实**（arXiv v1/v2 Comments 空；HTML 全文含脚注致谢结论无 GitHub/项目页/release 承诺；GitHub 搜索 `q=HD-VGGT` → `total_count: 0`；5 个猜测的作者/机构 raw README 全 404）。**四路核法可复用**——单查 arXiv 不足以下「零开源」结论，GitHub 搜索 API 的 `total_count: 0` 才是有力否证。
  - **重审记录 2026-07-27**（4 篇未开源，状态**均未变化**）：MoGe-3 → `microsoft/MoGe` README 仍写 `moge-3-vitg/vitl (coming soon)`，仓库最后推送 2026-07-21；MAGiSt3R → 项目页仍只有 "Code (coming soon)"，无仓库；D4RT → 项目页与 arXiv 均无仓库入口（页面上唯一 GitHub 链接是第三方 splat viewer，非官方实现）；Reloc-VGGT → 仓库是**空壳**（仅 12 字节 README「# Reloc-VGGT」，无任何代码文件，最后推送 2025-12-25）。四篇均已回填 `oss_last_checked: 2026-07-27`。
  - **核实手法**：`curl -sS https://api.github.com/repos/<owner>/<repo>/contents` 列文件树最直接（能识破只有 README 的空壳仓库，WebFetch 看渲染页容易被 star 数和项目页排版误导）；配合 `/repos/<r>` 的 `pushed_at` 判断是否还在维护。
- **前沿跟踪**：skill `frontier-tracking` + `scripts/frontier_scan.py`。search-history 差分：已见 id = 历史扫描记录 ∪ 已入库论文 frontmatter 的 arxiv；`diff` 只回没见过的，`record` 登记本次扫描窗口。状态存 `indices/frontier-scans/history.jsonl`。首扫用长窗、复扫从上次窗口末尾续，起点见 `indices/frontier-scans/README.md`。
- **论文分析**：skill `paper-analysis` 沉淀了本仓多次用过的 workflow SOP（`.superpowers/create-papers.js` 新建 / `deepen-papers.js` 加深，pipeline 起草→核查，效率 high）。注意 verify agent 可能直接落盘文件而非返回完整 markdown——收尾要核实 `papers/` 下文件实际存在与完整性。
  - **⚠️ 已知失效模式（2026-07-27，D4RT）**：`create-papers.js` 的 verify 阶段把完整 markdown 塞进 prompt 并要求逐字返回，论文一大就**必然 stall**——D4RT 那次 6 次重试全部 `no progress for 180s`，烧掉 375k tokens / 223 tool uses / ~9080s，`result: []`，磁盘零产出。**不要重试同一路径**。可行替代：单个 `executor` agent + 明确约束「不要把完整 markdown 作为返回值，直接 Write 到磁盘，只返回 ≤500 字报告」——D4RT 用这条路径一次成功（240 行，质量达标）。已写入 deep-analysis skill。

## 前置知识层（2026-07-31 新增）

会话里问答产出的概念讲解要有地方落盘，且论文能自动关联——这层解决的是「概念正文散落在各方向前置文档里、跨方向复用只能复制」的问题。

- **三层分工**（规范写在 CONTRIBUTING「learning/ 的三层分工」）：`learning/<direction>.md` 学习路线 / `learning/<direction>-prerequisites.md` **只做编排** / `learning/basics-<topic>.md` **概念正文唯一事实源**。basics 不挂在任何 `papers/` 方向下——「基础方向」（SLAM 基础、深度学习原理、LLM）**不建 papers/ 目录**，只作为 basics 文档的 topic 存在，否则会造出一堆永远没论文的空目录。
- **现有三篇**：`basics-3d-geometry`（相机模型/对极/三角化/点图/尺度不确定性/BA，6 锚点）、`basics-deep-learning`（attention/ViT/训练范式，3 锚点）、`basics-llm`（scaling law 五条轴/zero-few-shot，2 锚点）。
- **机制**：basics 小节标题后接 `<a id="kebab-case"></a>`；论文 frontmatter `prerequisites: [basics-3d-geometry#point-map]`；`scripts/lib_basics.py` 扫锚点 + 校验引用 + 聚合反向索引，`build_indices.py` 生成 `indices/prerequisites.md` 并在引用错误时 **exit 1**（三种错：格式错 / 文档不存在 / 锚点不存在）。
- **已回填 5 篇**（DUSt3R 8 条、VGGT 6、COLMAP 5、RoMa 5、NeRF 2）。剩余 44 篇未挂——**这不是欠账**，按 paper-analysis SOP 的前置知识步骤在下次碰到该论文时补即可，不必专门跑一轮全量回填。
- **落盘触发是手动的**：skill `concept-note`，用户喊「记下来」/「落盘」/`/concept-note` 才写。有意不做 Stop hook 自动触发（闲聊轮次也会触发，噪音大）。
- **改锚点名前必须** `rg 'basics-xxx#old-anchor' papers/`——锚点是论文引用的契约，改名会打断引用（好在 build 会 exit 1 报出来）。
- **basics vs 方向学习路线的判断**：会被 ≥2 方向复用、或属于成片基础领域的概念进 basics；只服务单一方向的窄概念写进该方向学习路线。单个孤立概念不新建文件，先塞进最近的那个，攒够 3 节再拆。

## 前沿扫描

**全部扫描记录、续扫起点、Tier 分级与欠账在 [`indices/frontier-scans/`](indices/frontier-scans/README.md)**（2026-07-28 从本文件外迁）。扫描前读那个目录的 README，不要在本文件累积扫描明细。

只在此保留一条跨扫描的方法论教训：

- **会议渠道漏检根因（2026-07-27 审计，已修 frontier-tracking SKILL.md）**：前两轮会议 agent 只做 arXiv 关键词搜索、**没读官方 awards/oral 列表**，导致 40 篇奖项/oral/spotlight 漏检（含 D4RT，CVPR 2026 Best Paper）。SIGGRAPH/3DV 从未扫过且各漏一篇 Best Paper——这两个不是 arXiv-first 社区，只能读 accepted list。ICLR/ICML oral 与 NeurIPS spotlight 几乎全漏。谱系后代要逐个追**原作者**产出，不能只搜方法名（DUSt3R→MASt3R→MUSt3R→S-MUSt3R 改名了就搜不到）。
- **Tier 分级不能只看 venue 和奖项（2026-07-31，GenCeption 2607.09024 触发）**：会议审计把它列为「非奖项漏项、仅登记」，因为它没拿奖。但摘要的 baseline 列表里有 D4RT、VGGT-Omega 这些**本仓已建档论文**并宣称超过。**判断规则：一篇论文的对标对象里出现本仓已建档论文、且宣称超过，就足以进 Tier-1**，与奖项无关。分级时要读摘要的对标段，不只读 venue 字段。
- 候选的 has_code 字段多为 unknown/coming-soon（搜索阶段不核实仓库）——转 deep-analysis 时按 open-source-tracking SOP 现场核实 GitHub/Releases 再回填 frontmatter。

## 近期决策记录
- **2026-09-09（Functional-SLAM 入库；两条流程教训）**：CoRL 2026，清华 + ETH + 大连理工，arXiv 2609.07497。归入 3d-reconstruction，`builds_on: [2024-mast3r-slam]`，开源状态 `open` / `training_open_source: n/a`（training-free：MASt3R/RAM++/SAM3 全冻结、DeepSeek 走 API、唯一「参数」是附录 F 手调阈值），CC BY-NC-SA 4.0 非商用。横向处置：**不新开 comparison**（本库无第二篇功能场景图工作），改为往 [streaming §4.9](comparisons/3d-reconstruction/streaming-3d-reconstruction.md) 补一节正交定位 + [insights §9](comparisons/3d-reconstruction/insights.md) 立一条新判断（非几何地图状态在后端优化下的一致性）。攒到 1–2 篇同类再建 `online-structured-mapping.md`。
  - **教训一：`open_source` 字段只能填 true/false/partial**。`scripts/scan_open_source.py` 的 `_norm()` 不认 `open`，会归成 unknown 并错落进「未开源」分类。SOP 里写的 `open_source: open` 是错的（indices 里显示成 `open` 是脚本渲染结果，不是 frontmatter 原值）。
  - **教训二：Workflow 多维并行 + 对抗核查这个形状会整批 stall**。本次 6 维度 fan-out 只活 1 个（5/6 `no progress for 180000ms` × 6 次重试），烧 4.46M tokens / 1990 tool uses / 199 分钟。与 2026-08-03 记录的 pipeline stall 同一病根：**agent 被要求在 prompt 里吞吐大段结构化文本**（这次是把上游 findings 全量塞进 verify prompt）。深度分析类任务一律走单 agent 落盘，核查另派独立 agent 只读文件、不传正文。
- **2026-08-03（深度分析流程定型：骨架先行 + 单 agent 增量 Edit）**：12 篇批次 **12/12 全部落盘**（332–578 行），对照此前 Workflow pipeline 路径三批 **0/12**、烧掉约 2.7M tokens 零产出。定型做法：**主控先在磁盘建好骨架**（核实过的 frontmatter + 全部小节标题 + `<!--SECTION:xxx-->` 锚点 + 警告 callout），再派**单个 `executor`（model=opus）逐节 Edit 填充**，每次编辑立即落盘。prompt 里必须明写两条：「**绝对不要 Write 整个文件**（会覆盖骨架），**只用 Edit 逐节填充**」+「返回值只要 ≤400 字中文报告，**不要把 markdown 正文当返回值**」。配图**主控预先下好**，agent 省一轮抓取。并发保持约 6 个、完成一个立刻补一个，能吃满而不打爆网关。**单 agent 只动那一个文件**——对比文件、索引、KB-MEMORY 全部要主控自己收尾。
- **2026-08-03（非方法论文的模板映射）**：综述 → 2.1 分类学结构解析 / 2.2 分类背后的判断逻辑 / 2.3 形式化归纳（**须注明非原文公式**）/ 2.4 覆盖范围与方法论 / 4.1 横向性能对照口径差异；benchmark → 2.1 评测框架解析 / 2.2 为什么这样设计能区分方法能力 / 2.3 指标定义公式 / 2.4 评测协议细节 / 4.1 榜单结果解读 **+ 与各方法自报数字的差异**。
- **2026-08-03（教训：不要凭记忆猜 arXiv id）**：我猜了 4 个 id（2602.03649 / 2601.10510 / 2604.05737 / 2606.17217），`curl` 回来全是完全无关的论文（Ta2O5 相图、编码缓存、PLACES workshop、电力系统随机分配）。**正确做法**：grep 扫描报告里记录的标题拿真 id（→ 2603.27222 HD-VGGT、2607.09225 Glob3R、2607.19228 IGGT4D、2603.12655 VGGT-World），再逐个用 `citation_title`/`citation_date` meta 标签与 Comments 字段核。假 id 一旦进 frontmatter 会污染差分机制。
- 2026-07-31（前置知识层）：概念笔记**按基础方向做大文档**（`learning/basics-<topic>.md`），不做「一概念一文件」的原子笔记。理由：原子笔记文件数会长到几十个，`indices/prerequisites.md` 变噪音，且同一基础领域的概念本来就该连贯读。代价是跨方向复用靠锚点而非文件粒度——用 `doc#anchor` 引用 + 脚本校验补上了这个损失。
- 2026-07-31（命名）：拆出来的基础文档用 `basics-` 前缀，不用 `<topic>-prerequisites.md`——因为 `<direction>-prerequisites.md` 已被「方向编排地图」占用，同后缀会混淆两种完全不同的职责。
- 2026-06-30：确立 frontmatter 为唯一事实源 + 脚本生成静态索引 + Dataview 动态视图双轨方案。
- 2026-07-28（结构审计）：撤掉 Dataview 双轨，改为**只保留脚本生成的静态索引**。理由：`dashboards/` 四个页面在 GitHub 渲染为空代码块，内容 100% 被 indices/timeline|landmarks|directions 覆盖；且 `dashboards/.obsidian/` 是第二个 vault，`FROM "papers"` 相对 vault 根解析不到，四张表在该 vault 下永远为空。**Obsidian vault 根 = 仓库根**（唯一 vault，`.obsidian/` 已 gitignore）。
- 2026-07-28（结构审计）：README 改为纯导航首页（方向计数 + survey 入口 + 学习路线 + 对比表 + 开源三档 + 索引层），规范类内容全部外迁 `CONTRIBUTING.md`。原「当前已有资料」手工平铺清单已删——它是 indices/papers.md 的劣化副本，55 篇只列了 28 条。**新增论文不要再往 README 加条目**，只需重跑 build_indices.py。
- 2026-07-28（结构审计）：删除空脚手架 `notes/`（0 内容）、`datasets/`（README 表格是空行占位，信息实际在 papers frontmatter 的 `datasets:` 字段）、`docs/superpowers/`（一次性建库计划书，产物已演进多轮）、`dashboards/`。`tests/README.md` 重写为「scripts/ 的 pytest 单测」（原文档描述的 `tests/<direction>/<method>/` 结构从未落地）。
- 复现线状态：**尚未启动**，`reproductions/` 只有 `_template.md`，46 篇 frontmatter 无一篇 done（none 25 / planned 15 / blocked 6）。papers/ 里 35 个「若开始复现，创建 reproductions/...」checkbox 是常态未勾选，不算待办。
- 2026-07-28（MANUAL 区规则收窄，已落笔）：三个手工区的「漏 N 篇」欠账**取消**，改为把规则收窄到「只记不可由 frontmatter 推导的判断」。
  - `directions.md` MANUAL 从 176 行压到 ~30 行：每方向只留「关注：<范围界定>」+「选型：<定位关联>」两行，删掉 Paper 链接串（自动区已有）、相关方法族（frontmatter 复述）、复现状态（全是 planned/blocked）；无论文方向合并成一行。
  - `methods.md` MANUAL 保留（是唯一记录 per-method 定位/强项/风险 + 固定对比维度的地方），但规则改为「按方法族增删，不追求覆盖全部论文；只有进入过选型候选的方法才写」。
  - `comparisons.md` 人工表补齐 development-survey 与 scene-representation-paradigms 两行（10 行 = comparisons/ 9 个 + reports/ 1 个，与自动清单一致）。
  - **通用原则**：手工区镜像脚本可生成的数据必然漂移。要么删副本，要么把规则窄到只剩判断。
