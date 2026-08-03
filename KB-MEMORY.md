# 知识库记忆（KB-MEMORY）

> 七个 skill（paper-read / paper-compare / repro-plan / deep-analysis / open-source-tracking / frontier-tracking / concept-note）每次运行先读本文件，收尾按需更新。
> 分工：indices/ = 结构化机读事实；本文件 = 叙事性决策与待办。

## 约定与偏好
- 命名：`papers/<direction>/<year>-<slug>.md`，slug 全仓库唯一。
- 风格：结论先行；证据与推断分开标注；中文。
- 对比维度按方向稳定复用（见各 comparisons 文件末尾"建议固定对比维度"）。
- 谱系信息写两处：frontmatter 的 supersedes/builds_on + 正文「方法谱系」小节标准 markdown 链接。
- 新增/改动论文后运行 `python3 scripts/build_indices.py` 重建索引。
- **分析新论文必做横向对比判断**（paper-read SOP 步骤 7）：查同方向相似论文，决定纳入现有对比 / 新建对比 / 暂记待攒；正文「## 6.」不留空。
- **分析新论文必挂前置知识**（paper-read SOP 步骤 4b）：frontmatter 填 `prerequisites: [doc#anchor]`，正文「## 前置知识」每条说明「这篇哪里用到它」。可选锚点见 `indices/prerequisites.md`；`build_indices.py` 校验锚点，**引用错误 exit 1**。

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
    - **本批最有价值的结论——「一致性是分尺度的」**：AMB3R 与 Glob3R 摘要都说「给前馈模型加后端」，但 AMB3R 加在**表示层**（稀疏体素离散化 + 同体素特征强制平均，一致性成为硬约束），Glob3R 加在**优化层**（前馈匹配头 + 经典 BA）。两组数字合读才成立：ETH3D RTA@1 35.55 vs 73.27（差 2× 以上），但 TUM ATE 3.2 vs 3.2 cm 完全相同。机制解释是体素聚合的**精度地板就是体素边长**——粗尺度矛盾能抹掉且代价极小（一次前馈），亚度级误差它根本不表达。**推论**：粗尺度一致性在表示层最便宜，细尺度目前只有优化层给得出。两篇互不引用，也都没做「体素初值 + 轻量 BA 精化」的级联——这是一个明确的公开空白。注：两篇未互为 baseline，协议是否一致未核，此论是机制推断非论文级对照。
    - **⚠️ 时间轴错误已修（development-survey）**：本页此前把「前馈范式」起点定在 2023 DUSt3R，**错了**。按「一次前向、跨场景泛化」的定义 PixelNeRF（2021）已满足，综述定在约 2020。DUSt3R 的正确定位是「前馈 + pointmap + 无位姿」这一支的起点。缺的不是一两篇而是**整段 2020–2022 前馈史**（PixelNeRF / LRM / MVSNeRF / SRT）。
    - **⚠️ 跨篇数据完整性问题（E3D-Bench 发现，影响已有分析）**：该 benchmark 的统一口径数字与各方法自报数字**不可混用**。硬证据是其 issue #2 —— Video Depth Anything 作者本人指出 benchmark 中 VDA 数字与原论文不符并主动提供官方评测脚本，**至今无回复**；且 VDA 的 TUM-Dyn 行 AbsRel 1.101 却 δ<1.25 = 89.0，数学上很难共存。**待办：回查本仓已有 VGGT / CUT3R / Fast3R 分析里数字的来源出处**（论文自报 vs 引自 benchmark），确认无混用。
    - **四个 README-only 空壳仓库**（「有仓库链接 ≠ 已开源」的具体实例）：E3D-Bench（`git/trees/main?recursive=1` 返回 `truncated: false` **仅 1 条 README.md**，1354 B，论文两次承诺全量发布未兑现）、Glob3R（仅 2399 B README，BibTeX 作者仍写 `Anonymous Authors`，**训练码甚至不在 TODO 承诺范围内**）、IGGT4D（项目页 Code/Checkpoint/Dataset 按钮是**无 URL 的占位符**，自建 InsScene4D-147K 亦未发布）、Reloc-VGGT（正文仅标题一行）。
    - **两个反向发现**：VGGT-World 的开源结论与骨架初判**相反**——论文正文/脚注/摘要页均无代码链接，但 GitHub 搜索定位到官方仓库 `SimonSun0810/VGGT-World`（创建于论文提交同日，README 作者与 BibTeX 吻合），含完整两阶段训练 + 4 个 eval 脚本 + OneDrive 权重 → 改判 `open_source: true`；但 yaml 引用的 `data` 包在仓库中不存在（已 404 核实）→ **训练开箱不可跑**。AMB3R 反向：`LICENSE`/`LICENSE.md`/`LICENSE.txt`/`NOTICE` **全部 404**，按默认版权作者保留全部权利，比 CC BY-NC 更严。
    - **Dens3R 两处影响复现的冲突**：(a) 许可证冲突——仓库 LICENSE 正文 CC BY-NC-SA 4.0（继承 croco/dust3r/mast3r）vs ModelScope 模型页标 Apache-2.0，按更严一侧处理；(b) **权重分叉论文未提**——`unify.pth`(2.38 GB) 是无内部数据版，`normal.pth`(1.75 GB) 才对应论文法向指标，**用 unify.pth 复现 Tab. 1/6 不会对上**。另 venue 三方冲突未定（arXiv 无 Comments / README BibTeX 写 ICLR 2026 / ar5iv 渲染 ACM 模板），slug 与 `venue: arXiv` 暂不动。
    - **两处「声称硬度 ≠ 实现硬度」**：Dens3R 的「内在一致性」拆成四条通路后只有**深度—点图是硬约束**（结构上无独立深度头，`pre_depth = points_3d[..., -1]`），法向/匹配三条都是软耦合（其中法向损失权重仅 0.1）。IGGT4D 的「实例与几何协同」实为**几何单向支撑实例**——论文**没有**做去掉实例损失看几何的消融，且训练是 6 epoch 纯几何 → 9 epoch 联合、实例分支 lr 为几何的 20×，语义上在保护几何；实例真正帮到几何是在离线数据管线（动态掩膜剔除后 TSDF），不在网络里。**读这类论文默认要查这一点**。
    - **本仓谱系断裂（两篇独立诊断一致）**：P0 = **Splatt3R / NoPoSplat**（pointmap 线与 3DGS 线之间的缝，缺它已入库的 HunyuanWorld-Mirror 与 4D-LRM 都挂不上根）、**GS-LRM**（4D-LRM 直接前身）、**GLOMAP**（VGFM §3.10 讨论经典后端时无处可指）。P1 = PixelNeRF/LRM/MVSNeRF（前馈 NeRF 根，LRM 同时是 4D-LRM 的根）、PixelSplat/MVSplat/AnySplat、IGGT(2510.22706)、4D-GS、VGGT4D/AnyUp/MoGe-2。P2 = 3D-free 分支与 mesh/SDF/occupancy —— **建议声明为范围边界，不留成无限欠账**。
    - **优先级最高的自建实验**：给现成前馈模型（VGGT/DA3）接 GLOMAP 或 Instant-SfM 后端，测位姿提升与代价。**无需训练**，结论跨论文通用，同时填 Glob3R 空壳留下的空白并验证 §3.10 的级联假设前半段。
  - beginner 前置知识地图：learning/3d-reconstruction-prerequisites.md。**2026-07-31 重构**：概念正文外迁到 learning/basics-*.md，本文只做编排（读序图 + 每概念一行「在这个方向里为什么需要」+ 链接 + 5 步最短路径），380 行压到 ~135 行。自绘配图仍在 assets/learning/3d-reconstruction-prereq/（脚本 scripts/gen_prereq_figs.py），图注引用路径随正文迁到 basics-3d-geometry.md 与 basics-deep-learning.md，因两者同在 learning/ 下故相对路径不变。
- world-models：X-Mind（2026-x-mind，小鹏 X- 系列，arXiv 2606.28758）已入库并纳入 xpeng-x-series-world-models.md 对比。注意 arXiv 2604.20289 是 X-Cache（已在 efficient-training-inference），非新论文。
- 其余方向缺口随阅读补充。

## 未完成意图
- 复现 planned 列表见 indices/directions.md 各方向「复现状态」。

## 跟踪基础设施（2026-07-23 新增）
- **开源跟踪**：skill `open-source-tracking` + `scripts/scan_open_source.py`。从 frontmatter 的 open_source/training_open_source 分三档（未开源/仅推理/训练开源）写 `indices/open-source.md`；`--stale` 按 `oss_last_checked`（可选 frontmatter 字段）陈旧度列出待重审。每次被问到未开源论文时重新核实 GitHub/Releases，状态变了就回填 frontmatter + oss_last_checked。当前 **61 篇：未开源 17 / 仅推理 12 / 训练开源 32**（2026-08-03，12 篇批次并入后）。
  - **`--stale` 加了 90 天阈值（2026-07-29）**：原实现只按 `oss_last_checked` 排序、不过滤，清单恒等于「全部 22 篇非训练开源论文」，刚核完的也在列，起不到筛选作用。现默认只列超 90 天或缺失的；`--max-age=all` 看全部，`--max-age=<n>` 自定义。**核验本次回填要用 `--max-age=all | grep <日期>`**（默认视图里刚核的会被正确过滤掉）。踩过的坑：`(_age_days(...) or 10**9)` 在 age=0（当天核实）时被短路成「从未核实」，已改成显式 `is None` 判断，并在 `tests/test_scan_open_source.py` 钉住（新增 6 个测试，共 22 passed）。
  - **全量重审 2026-07-29（18 篇 `never` → 全部回填）**：档位**无一变化**，46 篇分布仍是 11/10/25。逐篇核到的事实：LingBot-Map 有 benchmark/preprocess 但确无训练代码，README 只承诺"更强模型 coming soon"；LoMa README checklist「Provide training code」「Merge training code into main」仍未勾（frontmatter 记 false 正确）；VGGT-Ω 仅 `examples/`+`vggt_omega/`，权重 HF gated 需申请审批；WinT3R TODO 三项（点云位姿估计/评测/训练代码）全未勾；OmniVGGT 的 README TODO 反而**滞后于仓库实况**（`train_omnivggt.py` 已在，TODO 仍标未发布，故 partial 判断正确）；DA3 仓库确为 inference-only，权重分档许可（Base/Small/Metric Apache-2.0，Giant/Large/Nested CC BY-NC 4.0）；MegaSaM 依赖外部 DepthAnything + RAFT 权重，无训练代码；TTT3R 仅 demo/eval，复用 CUT3R 权重；LightGlue 训练代码在同组织独立仓库 `cvg/glue-factory`（正文早已写明，`"\\"` 判断留）；COLMAP 现行版本 **4.1.1**（已从 3.x 大版本跃迁）；PCL `gpu/kinfu` 与 `kinfu_large_scale` 仍在 master；X 系列四篇 + 小米一篇项目页均**无任何代码/权重入口**，且 **X-Mind 项目页 `x-mind.github.io` 已 404**（frontmatter 行尾注明）。
  - **工具坑**：未认证 GitHub API 限额 60 次/小时，批量核实（每篇 1-2 次调用）很容易打满，之后一小时内全部返回 `API rate limit exceeded`。fallback：WebFetch 看渲染页（能拿文件树/README/TODO，但**版本号之类细节会读错**——COLMAP 那次我先怀疑 WebFetch 报的 4.1，实际用 `git ls-remote --tags` 核准确实是 4.1.1，是我的先验过时）。查版本/tag 优先 `git ls-remote --tags --refs <url>`，不吃 API 限额。
  - **重审记录 2026-07-31**（5 篇最老记录 + 5 篇 X 系列，8 篇 `oss_last_checked` 推进到 2026-07-31）：**1 篇记录确实过期已改**——Reloc-VGGT 的 `weights_availability` 还写着 "as of 2026-06-04" 且早于「确认空壳」这个结论，已同时改 `oss_last_checked` 与 `weights_availability`（git tree 仅 1 条 README.md，正文只有标题一行「# Reloc-VGGT」，无代码/无 TODO/无 coming-soon 承诺）。其余状态未变：MoGe-3（README 第 50 行仍写 coming soon，权重表 vitg/vitl 仍标 coming soon）、MAGiSt3R（项目页仍只有 coming soon，页内 GitHub 链接全是模板/他人项目 nerfies、GO-SLAM）、D4RT（arXiv 摘要页只有项目页，页内唯一 github 链接是 antimatter15/splat 查看器；`Kevin-thu/D4RT` raw README 404）、X 系列 5 篇（arXiv 摘要页仍无仓库/项目页/release 承诺）。**尚有 16 篇停在 `2026-07-29`** 未推进（含 SIFT/KinectFusion 这类历史论文，无需跟踪）。
  - **新增未开源 4 篇（2026-08-03 批次核实）**：E3D-Bench、Glob3R、IGGT4D 三个是**确认的 README-only 空壳**（核法见下），HD-VGGT 是**零开源已四路核实**（arXiv v1/v2 Comments 空；HTML 全文含脚注致谢结论无 GitHub/项目页/release 承诺；GitHub 搜索 `q=HD-VGGT` → `total_count: 0`；5 个猜测的作者/机构 raw README 全 404）。**四路核法可复用**——单查 arXiv 不足以下「零开源」结论，GitHub 搜索 API 的 `total_count: 0` 才是有力否证。
  - **重审记录 2026-07-27**（4 篇未开源，状态**均未变化**）：MoGe-3 → `microsoft/MoGe` README 仍写 `moge-3-vitg/vitl (coming soon)`，仓库最后推送 2026-07-21；MAGiSt3R → 项目页仍只有 "Code (coming soon)"，无仓库；D4RT → 项目页与 arXiv 均无仓库入口（页面上唯一 GitHub 链接是第三方 splat viewer，非官方实现）；Reloc-VGGT → 仓库是**空壳**（仅 12 字节 README「# Reloc-VGGT」，无任何代码文件，最后推送 2025-12-25）。四篇均已回填 `oss_last_checked: 2026-07-27`。
  - **核实手法**：`curl -sS https://api.github.com/repos/<owner>/<repo>/contents` 列文件树最直接（能识破只有 README 的空壳仓库，WebFetch 看渲染页容易被 star 数和项目页排版误导）；配合 `/repos/<r>` 的 `pushed_at` 判断是否还在维护。
- **前沿跟踪**：skill `frontier-tracking` + `scripts/frontier_scan.py`。search-history 差分：已见 id = 历史扫描记录 ∪ 已入库论文 frontmatter 的 arxiv；`diff` 只回没见过的，`record` 登记本次扫描窗口。状态存 `indices/frontier-scans/history.jsonl`。首扫用长窗、复扫从上次窗口末尾续，起点见 `indices/frontier-scans/README.md`。
- **深度分析**：skill `deep-analysis` 沉淀了本仓多次用过的 workflow SOP（`.superpowers/create-papers.js` 新建 / `deepen-papers.js` 加深，pipeline 起草→核查，效率 high）。注意 verify agent 可能直接落盘文件而非返回完整 markdown——收尾要核实 `papers/` 下文件实际存在与完整性。
  - **⚠️ 已知失效模式（2026-07-27，D4RT）**：`create-papers.js` 的 verify 阶段把完整 markdown 塞进 prompt 并要求逐字返回，论文一大就**必然 stall**——D4RT 那次 6 次重试全部 `no progress for 180s`，烧掉 375k tokens / 223 tool uses / ~9080s，`result: []`，磁盘零产出。**不要重试同一路径**。可行替代：单个 `executor` agent + 明确约束「不要把完整 markdown 作为返回值，直接 Write 到磁盘，只返回 ≤500 字报告」——D4RT 用这条路径一次成功（240 行，质量达标）。已写入 deep-analysis skill。

## 前置知识层（2026-07-31 新增）

会话里问答产出的概念讲解要有地方落盘，且论文能自动关联——这层解决的是「概念正文散落在各方向前置文档里、跨方向复用只能复制」的问题。

- **三层分工**（规范写在 CONTRIBUTING「learning/ 的三层分工」）：`learning/<direction>.md` 学习路线 / `learning/<direction>-prerequisites.md` **只做编排** / `learning/basics-<topic>.md` **概念正文唯一事实源**。basics 不挂在任何 `papers/` 方向下——「基础方向」（SLAM 基础、深度学习原理、LLM）**不建 papers/ 目录**，只作为 basics 文档的 topic 存在，否则会造出一堆永远没论文的空目录。
- **现有三篇**：`basics-3d-geometry`（相机模型/对极/三角化/点图/尺度不确定性/BA，6 锚点）、`basics-deep-learning`（attention/ViT/训练范式，3 锚点）、`basics-llm`（scaling law 五条轴/zero-few-shot，2 锚点）。
- **机制**：basics 小节标题后接 `<a id="kebab-case"></a>`；论文 frontmatter `prerequisites: [basics-3d-geometry#point-map]`；`scripts/lib_basics.py` 扫锚点 + 校验引用 + 聚合反向索引，`build_indices.py` 生成 `indices/prerequisites.md` 并在引用错误时 **exit 1**（三种错：格式错 / 文档不存在 / 锚点不存在）。
- **已回填 5 篇**（DUSt3R 8 条、VGGT 6、COLMAP 5、RoMa 5、NeRF 2）。剩余 44 篇未挂——**这不是欠账**，按 paper-read SOP 步骤 4b 在下次碰到该论文时补即可，不必专门跑一轮全量回填。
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
