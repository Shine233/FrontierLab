# 知识库记忆（KB-MEMORY）

> 六个 skill（paper-read / paper-compare / repro-plan / deep-analysis / open-source-tracking / frontier-tracking）每次运行先读本文件，收尾按需更新。
> 分工：indices/ = 结构化机读事实；本文件 = 叙事性决策与待办。

## 约定与偏好
- 命名：`papers/<direction>/<year>-<slug>.md`，slug 全仓库唯一。
- 风格：结论先行；证据与推断分开标注；中文。
- 对比维度按方向稳定复用（见各 comparisons 文件末尾"建议固定对比维度"）。
- 谱系信息写两处：frontmatter 的 supersedes/builds_on + 正文「方法谱系」小节标准 markdown 链接。
- 新增/改动论文后运行 `python3 scripts/build_indices.py` 重建索引。
- **分析新论文必做横向对比判断**（paper-read SOP 步骤 7）：查同方向相似论文，决定纳入现有对比 / 新建对比 / 暂记待攒；正文「## 6.」不留空。

## 各方向缺口
- multimodal-learning / reasoning-agents：暂无论文，学习路线待方向有内容再建。
- 3d-reconstruction：历史脉络见 comparisons/3d-reconstruction/development-survey.md（2000-2026 全景）。
  - 已补（2026-07-01）：COLMAP/NeRF/DUSt3R/3DGS/VGGT + MASt3R/MapAnything/CUT3R；前馈链 DUSt3R→MASt3R→VGGT→MapAnything/CUT3R 成形。
  - **全 12 篇已深度化（2026-07-02）**：架构解析/核心原理/关键公式(LaTeX)/训练推理/效果性能小节 + 嵌入 arXiv 关键插图（存 assets/，标来源）。公式经 scripts/fix_inline_math.py 修复 GitHub 渲染。
  - **survey 缺口全部补齐（2026-07-10，+13 篇深度）**：SIFT/KinectFusion/Instant-NGP（历史 landmark）+ Spann3R/Fast3R/MV-DUSt3R/MonST3R/MegaSaM/Stream3R/Wint3R/TTT3R/OmniVGGT/HunyuanWorld-Mirror。development-survey.md 的 🟡/⬜ 已清零，本方向独立分析共 25 篇。注：MegaSaM 非 landmark（强但非奠基）；Fast3R 实为 CVPR 2025（slug 2025-fast3r）。
  - **+3 篇单目/多智能体（2026-07-23，deep-analysis workflow）**：MoGe-3（2026-moge3，单目几何 2D→3D 稀疏体素细化，未开源 code coming soon）、FoundationGeo（2026-foundationgeo，ECCV 2026，单目 metric 逐像素标定场，开源 MIT+训练+HF 权重）、MAGiSt3R（2026-magist3r，多智能体协作前馈重建+PGO，未开源）。本方向独立分析共 28 篇。对比处置：MoGe-3/FoundationGeo 纳入 visual-geometry-foundation-models.md 新增「§3.7 单目几何分支」；MAGiSt3R 纳入 streaming-3d-reconstruction.md 新增「多智能体协作」维度（该线首个多智能体分支）。
  - **+1 篇动态 4D（2026-07-27）**：D4RT（2026-d4rt，Google DeepMind，arXiv 2512.08924）。核心是**查询式统一解码接口**——编码一次得固定 Global Scene Representation，之后任意时空查询 `q=(u,v,t_src,t_tgt,t_cam)` 独立 cross-attend 解码，同一 decoder（仅 144M）覆盖 3D 跟踪/点云/深度/内外参；Fig.3 位姿精度与 200+ FPS 同时最优。本方向独立分析共 29 篇。对比处置：纳入 visual-geometry-foundation-models.md 新增「§3.8 查询式统一接口分支」（与 §3.7 单目分支并列，是稠密逐帧派之外的另一个轴）。**未开源**（项目页与 arXiv 均无仓库入口）；venue 标「CVPR 2026 Best Paper（待核验）」——仅项目页自述，WebSearch 持续 500 未能独立交叉验证。注：`landmark: false`（best paper ≠ landmark，沿用 VGGT 先例）。
  - beginner 前置知识地图：learning/3d-reconstruction-prerequisites.md（几何数学→Transformer/ViT→自监督→SfM/BA/NeRF/3DGS，deep 格式 + matplotlib 自绘配图，脚本 scripts/gen_prereq_figs.py）。
- world-models：X-Mind（2026-x-mind，小鹏 X- 系列，arXiv 2606.28758）已入库并纳入 xpeng-x-series-world-models.md 对比。注意 arXiv 2604.20289 是 X-Cache（已在 efficient-training-inference），非新论文。
- 其余方向缺口随阅读补充。

## 未完成意图
- 复现 planned 列表见 indices/directions.md 各方向「复现状态」。

## 跟踪基础设施（2026-07-23 新增）
- **开源跟踪**：skill `open-source-tracking` + `scripts/scan_open_source.py`。从 frontmatter 的 open_source/training_open_source 分三档（未开源/仅推理/训练开源）写 `indices/open-source.md`；`--stale` 按 `oss_last_checked`（可选 frontmatter 字段）陈旧度列出待重审。每次被问到未开源论文时重新核实 GitHub/Releases，状态变了就回填 frontmatter + oss_last_checked。当前 46 篇：未开源 11 / 仅推理 10 / 训练开源 25。
  - **重审记录 2026-07-27**（4 篇未开源，状态**均未变化**）：MoGe-3 → `microsoft/MoGe` README 仍写 `moge-3-vitg/vitl (coming soon)`，仓库最后推送 2026-07-21；MAGiSt3R → 项目页仍只有 "Code (coming soon)"，无仓库；D4RT → 项目页与 arXiv 均无仓库入口（页面上唯一 GitHub 链接是第三方 splat viewer，非官方实现）；Reloc-VGGT → 仓库是**空壳**（仅 12 字节 README「# Reloc-VGGT」，无任何代码文件，最后推送 2025-12-25）。四篇均已回填 `oss_last_checked: 2026-07-27`。
  - **核实手法**：`curl -sS https://api.github.com/repos/<owner>/<repo>/contents` 列文件树最直接（能识破只有 README 的空壳仓库，WebFetch 看渲染页容易被 star 数和项目页排版误导）；配合 `/repos/<r>` 的 `pushed_at` 判断是否还在维护。
- **前沿跟踪**：skill `frontier-tracking` + `scripts/frontier_scan.py`。search-history 差分：已见 id = 历史扫描记录 ∪ 已入库论文 frontmatter 的 arxiv；`diff` 只回没见过的，`record` 登记本次扫描窗口。状态存 `indices/frontier-scan-history.jsonl`（已 seed 初始基线 39 篇，window ..2026-07-23）。首扫用长窗、复扫从上次窗口末尾续。
- **深度分析**：skill `deep-analysis` 沉淀了本仓多次用过的 workflow SOP（`.superpowers/create-papers.js` 新建 / `deepen-papers.js` 加深，pipeline 起草→核查，效率 high）。注意 verify agent 可能直接落盘文件而非返回完整 markdown——收尾要核实 `papers/` 下文件实际存在与完整性。
  - **⚠️ 已知失效模式（2026-07-27，D4RT）**：`create-papers.js` 的 verify 阶段把完整 markdown 塞进 prompt 并要求逐字返回，论文一大就**必然 stall**——D4RT 那次 6 次重试全部 `no progress for 180s`，烧掉 375k tokens / 223 tool uses / ~9080s，`result: []`，磁盘零产出。**不要重试同一路径**。可行替代：单个 `executor` agent + 明确约束「不要把完整 markdown 作为返回值，直接 Write 到磁盘，只返回 ≤500 字报告」——D4RT 用这条路径一次成功（240 行，质量达标）。已写入 deep-analysis skill。

## 前沿扫描记录
- **2026-07-23 首次正扫**（8-agent workflow：6 方向 + 会议 + 版本渠道）：候选 137→去重 124→差分后新 122（已入库过滤 2）。全部 122 经 arXiv API 核实存在；tier-1 的 30 篇标题逐一比对无错配。摘要见 `indices/frontier-scan-2026-07-23.md`。
  - **Tier-1 精选 11 篇待深析**（追踪谱系直系新代次/已核实会议/开源）：HD-VGGT(2603.27222)、Glob3R(2607.09225)、OmniX/ECCV2026(2607.10840)、IGGT4D(2607.19228)、Latent Riemannian Flow Matching(2607.19120)、Trust3R/ICML2026(2605.19539)、VIDAR(2607.17171)、MV-RoMa(2603.27542)、MultiLoc(2603.27170)、C-RADIOv4(2601.17237,开源)、VGGT-World(2603.12655)。
  - Tier-2（agent 建议深析、本次降为待观察）19 篇，Tier-3 待观察 92 篇——全部已 record 入 scan-history，下次不复现。
  - **注意**：候选 has_code 多为 unknown/coming-soon（搜索时未逐一核实仓库）——转 deep-analysis 时按 open-source-tracking SOP 现场核实 GitHub/Releases 再回填 frontmatter。
  - **下次续扫起点窗口**：`2026-07-23..<今日>`（复扫从此窗口末尾续，无缝衔接）。
- **2026-07-23 回填长窗**（window `2025-05..2026-07-23`，补首扫遗漏的 2505–2604 早期缺口）：候选 215→去重 205→差分后新 152（已见 53）。151 规范 id 全经 arXiv 核实、deep-analyze 标题零错配；畸形 id `2604.15`（SceneGlue 截断）已剔除。摘要见 `indices/frontier-scan-2026-07-23-backfill.md`。
  - **Tier-1 精选 16 篇待深析**：MUSt3R(2503.01661)、Dens3R(2507.16290)、AMB3R(2511.20343)、R3(2605.26519)、Streaming-4D-VGGT(2507.11539)、4D-LRM(2506.18890)、ZeroShot-DINOv3-Match(2604.23670)、VMatcher(2507.23371)、V-JEPA2(2506.09985)、Franca(2507.14137)、FeedFwd-CamLoc(2510.00978)、Epona(2506.24113)、World4Drive(2507.00603)、GeoDrive(2505.22421)、前馈重建综述(2507.14501)、E3D-Bench(2506.01933)。
  - Tier-2 降级 11 篇、Tier-3 待观察 125 篇——全部 record 入 scan-history。两次扫描累计已登记 328 篇（124+204），去重后覆盖 2505–2607 全窗。
- **2026-07-27 定向**（window `2026-07-27 定向`，n=1）：用户指定 <https://d4rt-paper.github.io/>，已深度分析入库为 2026-d4rt，`diff` 复验返回「新 0 篇」（已入库自动过滤，机制正常）。
- 差分机制：已见 id = scan-history ∪ 已入库 frontmatter.arxiv；`diff` 只回新的，`record` 登记本次窗口。首扫长窗、复扫续窗。

## 近期决策记录
- 2026-06-30：确立 frontmatter 为唯一事实源 + 脚本生成静态索引 + Dataview 动态视图双轨方案。
