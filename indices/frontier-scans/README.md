# 前沿扫描记录

`frontier-tracking` skill 的全部扫描资产。差分基线与叙述性摘要都在这里，不再写进 `KB-MEMORY.md`。

## 下次续扫起点

**窗口 `2026-07-31..<今日>`**。注意起点是 **07-31 而非 08-01**：上次扫描时 arXiv 尚未公告 07-31 当日投稿，该日未覆盖。

累计登记 511 条记录 / **457 个唯一 id**（39 基线 + 124 首扫 + 204 回填 + 1 定向 + 120 会议审计 + 3 补登 + 20 续扫，跨窗重叠 54），覆盖 2410–2607。

## 文件

- `history.jsonl` — 差分基线，每行一次扫描（`window` / `note` / `n` / `ids`）。由 `scripts/frontier_scan.py record` 追加，不要手改。
- `<date>.md` / `<date>-<kind>.md` — 每次扫描的摘要报告：候选数、差分结果、Tier 分级与逐条判断理由。无生成脚本，由 skill 的 agent 写。

| 报告 | 窗口 | 结果 |
| --- | --- | --- |
| [2026-07-23.md](2026-07-23.md) | `2026-07-23` | 首次 6 方向正扫，8-agent。候选 137 → 新 122。Tier-1 精选 11 篇 |
| [2026-07-23-backfill.md](2026-07-23-backfill.md) | `2025-05..2026-07-23` | 长窗回填 2505–2604 缺口。候选 215 → 新 152。Tier-1 精选 16 篇 |
| [2026-07-27-conference-audit.md](2026-07-27-conference-audit.md) | `2024-10..2026-07-27` | 会议渠道漏检审计，9-agent。真遗漏 124 篇，其中 40 篇奖项/oral/spotlight |
| （无摘要报告） | `2026-07-29 补登` | 会议审计遗留 3 篇无 arXiv id 的定位补登；同时核实 CVPR 2026 官方 awards 全名单 |
| [2026-07-31.md](2026-07-31.md) | `2026-07-27..2026-07-30` | 首次按修正后 SOP 的常规续扫，8-agent。新 20 篇，Tier-1 仅 1 篇（VidMap）。**谱系无新代次**（多手法交叉确认） |

另有 `window=..2026-07-23` 的初始基线（39 篇已入库论文）和 `2026-07-27 定向`（用户指定 D4RT，n=1）两条只在 `history.jsonl` 里，无摘要报告。

## 差分机制

**日常续扫**：已见 id = `history.jsonl` 全部 id ∪ 已入库论文 frontmatter 的 `arxiv`。`diff` 只回没见过的，`record` 登记本次窗口的**全部**候选（含判断为忽略的，否则下次重复冒出）。

```bash
python3 scripts/frontier_scan.py log                     # 看扫到哪了
python3 scripts/frontier_scan.py directions              # 每个方向扫过多少、其中多少已建档
python3 scripts/frontier_scan.py diff < candidates.tsv   # 只留新的
python3 scripts/frontier_scan.py record --window 2026-07-27..2026-08-27 --note "月扫" < candidates.tsv
```

### 新开方向时用 `--direction`

**问题**（2026-07-31 发现）：纯 id 集合差分意味着一篇论文被**任何**方向登记过，就对**所有**方向变成「已见」。将来新开一个方向（如 `video-generation`），那些登记过但未建档的论文不会再冒出来——可当初那次扫描是按别的方向做的价值判断，对新方向等于没判断过。触发例：`2607.09024`（Video Generation Models are General-Purpose Vision Learners，会议审计归为 vision-foundation-models，仅登记未建档）。

**修法**：`record` 存 `{id, title, direction}`，候选 TSV 第 3 列写方向（或用 `--direction` 给整批兜底）。差分两种语义：

```bash
# 日常续扫：历史全部 id 都算已见（行为与从前一致）
python3 scripts/frontier_scan.py diff < candidates.tsv

# 新开方向：只有「该方向登记过的」+「已入库的」算已见，
# 其他方向登记过的、以及 2026-07-31 前无方向标注的旧 id 会重新冒出待判
python3 scripts/frontier_scan.py diff --direction video-generation < candidates.tsv
```

**已建档论文是例外**：frontmatter 有 `arxiv` 的论文在任何方向下都算已见，不会重复冒出。

**方向回填状况**：457 个 id 中 170 篇已带方向（会议审计 + 07-31 续扫，从当时的 agent 报告回填），287 篇仍无标注。无标注的在 `--direction` 差分时会重新冒出——这是有意行为，不是 bug。语义由 `tests/test_frontier_scan.py` 钉住（9 个测试，含旧裸 id 必须重新冒出的回归）。

**id 必须经 arXiv API 核实**：`curl "http://export.arxiv.org/api/query?id_list=ID1,ID2"`。记录假 id 会永久压制真论文（差分把它当已见）。畸形 id（非 `\d{4}\.\d{4,5}`）剔除不记录。

## 欠账与完成记录

- ~~4 篇无 arXiv id 未 record~~ → **2026-07-29 已清**：VGGT-Motion 定位到 2602.05508；Track3R / UniMapping 经 arXiv API 双路检索确认无 arXiv 版本，用 `neurips2025-track3r` / `icml2026-unimapping` 占位 record；SAM 3D 那条是审计报告自身的重复条目（奖项表里已带 2511.16624 并 record 过），不是欠账。
- 2 篇标题不匹配但 id 正确（副标题级差异）：2504.05692 POMATO、2506.02265 Rig3R。
- ~~谱系承重缺口 MoGe-1 / MASt3R-SLAM / MUSt3R~~ → **2026-07-29 已建档**（见 papers/3d-reconstruction/）。剩余流式/SLAM 分支缺失，按优先级：Light3R-SfM（2501.14914）/ SLAM3R（2412.09401）/ VGGT-SLAM（2505.12549）/ Point3R（2507.02863）/ LONG3R（2507.18255）；直系新代次 S-MUSt3R（2602.04517）/ 4D-VGGT（2511.18416）/ Any4D（2512.10935）。
- 奖项级未建档（已 record，仅登记）：SAM 3D（2511.16624，CVPR 2026 Best Paper HM）、RayZer（2505.00702）、LVSM（2410.17242）、NoPoSplat（2410.24207）等 39 篇，清单见会议审计报告第一节。
- **ECCV 2026 venue 归属待核**（2026-07-31 提出）：会议审计报告里约 25 篇标 `venue="ECCV 2026"` 的条目无官方源佐证——ECCV 2026 至今无公开 accepted list（官方站探测 10 个 URL 变体全 404），OpenReview 该 group `public_submissions=false`。这些标注推测源自 arXiv comments，而 D4RT 的教训正是 comments 不足以确认 venue。建议标为未确认，待 ECCV 发布 program（会期 9/8-12）再定。涉及 VolSplat(2509.19297)、EventVGGT(2603.09385)、WildSplat(2607.05347)、Wat3R(2607.08772)、MetaView(2607.12000)、ReViV(2607.17790) 等。
- **Tier-1 / Tier-2 待深析全清单**（2026-07-31 用脚本对各期扫描报告的 Tier 区与已入库 `arxiv` 求差生成，用户要求「所有方向 Tier-1 + Tier-2 还没 deep analysis 的都分析」）：

  ~~当前批次（3D 主线 12 篇）在办~~ → **2026-08-03 全部完成**：R³、Trust3R、AMB3R、StreamVGGT、E3D-Bench、前馈 3D 综述、Dens3R、VGGT-World、HD-VGGT、Glob3R、IGGT4D、4D-LRM 共 12 篇均 `status: analyzed`（332–578 行），已并入 4 个 3d-reconstruction 对比文件，`build_indices` / `scan_open_source` / `fix_inline_math` / `pytest` 全通过。下一步推 Tier-1 剩余 15 篇。

  ~~Tier-1 剩余 15 篇 + GenCeption~~ → **2026-08-04 全部完成**（16 篇 `status: analyzed`）。同批新建 3 个对比文件（driving-world-model-objectives / multiview-efficiency-zeroshot-axes / visual-pretraining-paradigms），并把方向性判断从 KB-MEMORY 迁出到 5 个 `comparisons/<direction>/insights.md`。下一步推 Tier-2 共 33 篇。原清单：
  - 3d-reconstruction：2607.10840 OmniX、2607.19120 Latent Riemannian Flow Matching、2607.17171 VIDAR、2607.27194 VidMap
  - image-matching：2603.27542 MV-RoMa、2507.23371 VMatcher、2604.23670 Zero-Shot DINOv3-Match
  - vision-foundation-models：2506.09985 V-JEPA 2、2507.14137 Franca、2601.17237 C-RADIOv4
  - visual-localization：2510.00978 FastForward（ICLR 2026）、2603.27170 MultiLoc
  - world-models：2506.24113 Epona、2507.00603 World4Drive、2505.22421 GeoDrive

  **Tier-2 历史清单共 33 篇，已全部完成（2026-11-30）**：iLRM、MetricAnything、LSRM、No Pose No Problem in 4D、RayDer 这 5 篇此前已完成；本次补齐剩余 **28 篇**（3D 重建 6、图像匹配 3、视觉基础模型 4、视觉重定位 4、世界模型 11），均为 `status: analyzed`。原「方向待归」的 FutureSightDrive 归入 world-models，MoGe-2 与 GenSplatCodec 归入 3d-reconstruction。以下保留历史分组，不重建旧清单：
  - 3d-reconstruction（9）：2507.23277 iLRM、2601.22054 MetricAnything、2604.05182 LSRM、2605.22190 No Pose No Problem in 4D、2605.31535 RayDer、2606.05035 Anchor3R、2607.07168 NoDrift3R、2607.14203 Instant NuRec、2607.20417 ATSplat
  - image-matching（3）：2606.24330 REDI-Match、2606.31077 AnyMatch、2607.24024 GeoStereo
  - vision-foundation-models（4）：2505.04601 OpenVision、2507.22062 Meta CLIP 2、2602.22394 ViT Need More Than Registers、2607.05247 Vision Pretraining for Dense Spatial Perception
  - visual-localization（4）：2510.11605 ACE-G、2511.13864 GRLoc、2603.07937 L³、2607.04722 Reference-Induced Consensus
  - world-models（10）：2506.09042 Cosmos-Drive-Dreams、2510.18313 OmniNWM、2605.28544 DriveWAM、2606.03159 OmniDreams、2606.30421 OWMDrive、2607.08375 WCog-VLA、2607.14005 M⁴World、2607.15898 Orbis 2、2607.17521 GeoWorldAD、2607.26646 Genie Sim PanoWorld
  - 方向待归（3）：2505.17685 FutureSightDrive、2507.02546 MoGe-2、2607.24403 GenSplatCodec

  重建方式：`python3` 扫 `indices/frontier-scans/*.md` 的 Tier 小节取 arXiv id，减去 `papers/*/*.md` frontmatter 的 `arxiv` 集合。

  上述 Tier-2 历史清单的 33 个 id 均已入库，深析差集为 **0**。这不代表后续扫描没有新增候选，也不改变上面的续扫窗口。

- **已完成批次的历史优先级（Tier-1 内部加权，保留当时判断）**：
  1. **GenCeption**（2607.09024，ECCV 2026，vision-foundation-models，code coming-soon）——**2026-07-31 从「仅登记」升级**。拿预训练视频生成扩散骨干定义前馈感知模型，文本指令驱动做深度/法向/相机位姿/3D 关键点，对标 D4RT、VGGT-Omega、DepthAnything3、SAM 3 并宣称常超过，训练数据少 7–500×。若成立即是对主线「几何需要几何专用预训练」的**替代路径**，比 VidMap 更承重。方向标签正确：视频生成是预训练手段，对照组是 V-JEPA / VideoMAE。
  2. VidMap（2607.27194，ECCV 2026 待核，ETH CVG，已开源）——时序结构驱动的视频 SfM，恢复 metric 位姿+内参，自述动机是解锁大规模训练数据，属主线上游基础设施。
- **分级教训**：会议审计把 GenCeption 归入「非奖项漏项、仅登记」，只看了 venue 与奖项级别，没读摘要里的对标对象。**当一篇论文的 baseline 列表里出现本仓已建档论文、且宣称超过，就足以进 Tier-1**，与有无奖项无关。已在会议审计报告对应条目就地更正。
