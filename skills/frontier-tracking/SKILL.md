---
name: frontier-tracking
description: 追踪已有方向的前沿新论文与版本更新（CVPR/ICCV best paper、方法新版如 MoGe-3），用 search-history 差分只捞新增，判断哪些值得深度分析。适用于「有什么新论文」「扫一下 3d-recon 最近进展」「MoGe 出新版了吗」。
---

# 前沿跟踪 SOP（含 search-history 差分）

## 何时用
- 想知道某个已有方向（3d-reconstruction / world-models / image-matching ...）最近有什么新论文或新版本。
- 定期复扫：首次可能要扫过去 3 年，之后只扫过去 1 个月甚至 1 天——靠差分避免重复。

## 核心机制：差分
`scripts/frontier_scan.py` 记住「已见/已入库」的 arXiv id（历史扫描记录 ∪ 已入库论文 frontmatter 的 `arxiv`），复扫时只回没见过的。所以**已分析的论文会自动被过滤**，不需手工维护清单。

## 步骤
1. 先读 `indices/frontier-scans/README.md`（续扫起点窗口、Tier-1 未建档欠账、未 record 的 id）与 `KB-MEMORY.md` 的「前沿扫描」节（方法论教训）。`python3 scripts/frontier_scan.py log` 看历史窗口。
2. **定窗**：首扫用长窗（如过去 3 年）；复扫从上次窗口末尾续到今天（如 `2026-06-23..2026-07-23`）。
3. **搜候选**（agent 用 WebSearch，不靠脚本抓网络）：
   - 方向关键词 + 时间窗（"feed-forward 3D reconstruction 2026"、"monocular geometry arXiv July 2026"）。
   - **会议渠道（必须读官方列表，不能只靠 arXiv 关键词搜）** —— 详见下方「会议渠道硬要求」。
   - 版本更新：仓库已有方法的新代次（MoGe-3、DUSt3R→MASt3R、VGGT→VGGT-Ω 这类），查作者/项目页/GitHub releases。
   - **谱系直系后代**：对追踪主线的每个节点，逐个查**原作者**的 Google Scholar / 实验室页 / GitHub releases，找该线最新代次。别只搜方法名——后代常改名（DUSt3R→MASt3R→MUSt3R→S-MUSt3R）。
   - **工业实验室发布页**：DeepMind / FAIR / NVIDIA Research / MSR / Apple ML 的 publications 页。这些组常从项目页发布而不上 arXiv 热榜。
   - 产出候选清单 TSV：每行 `arxiv_id<TAB>标题<TAB>方向`（无 arXiv 的会议论文用 venue-slug 占位）。**第 3 列的方向要填**——否则将来新开方向时这批候选会重新冒出待判。
4. **差分**：`python3 scripts/frontier_scan.py diff < candidates.tsv` → 只剩新条目。
   - **新开一个方向**（本仓从未扫过的方向）用 `diff --direction <方向>`：只把该方向扫过的 + 已入库的算已见，别的方向登记过的会重新冒出来按新方向标准重判。日常续扫不要加这个参数。
   - **核实 id 真伪**：`curl "http://export.arxiv.org/api/query?id_list=ID1,ID2,..."` 批量查，确认每个 id 存在且标题匹配。**记录假 id 会永久压制真论文**（差分把它当已见）。畸形 id（非 `\d{4}\.\d{4,5}`）剔除不记录。
5. **价值判断**（对新条目，人工/agent 评估，不是照单全收）：
   - 是否本仓库已覆盖方向、是否 SOTA/best paper/被广泛引用、是否是已有方法的重要新代次、是否有开源。
   - 分三级：**值得深度分析**（转 `paper-analysis`）/ **仅登记待观察**（记 KB-MEMORY，不建文件）/ **忽略**（增量小/偏题）。
6. **记录本次扫描**：`python3 scripts/frontier_scan.py record --window <窗口> --note "<方向> <频率>扫" < candidates.tsv`（把这次看过的**全部**候选登记为已见，下次不再冒出来）。候选 TSV 带第 3 列方向即自动存入；单方向扫描也可用 `--direction <方向>` 给整批兜底。
7. 值得分析的 → 交给 `paper-analysis` skill 逐篇产出；产出后其 frontmatter 的 `arxiv` 会自动进入「已见」。
8. 更新 `KB-MEMORY.md`：本次新增了哪些、哪些登记待观察、下次续扫的起点窗口。

## 会议渠道硬要求

> 2026-07-27 审计教训：前两轮扫描漏掉 D4RT（CVPR 2026 **Best Paper**）等 40 篇奖项/oral/spotlight 论文，根因是会议渠道只做了 arXiv 关键词搜索、没读官方列表。以下为强制项。

**必扫渠道**（每个都要实际打开官方页面，不是搜索摘要）：

| 渠道 | 入口 |
|---|---|
| CVPR / ICCV / ECCV | 官方站 `News/Best_Papers` 或 awards 页 + `virtual/<year>/events/oral` + `openaccess.thecvf.com/<CONF><year>` |
| NeurIPS / ICLR / ICML | 官方 awards blog post + `openreview.net` 按 venue 筛 oral/spotlight |
| **SIGGRAPH / SIGGRAPH Asia** | ACM 会议页 technical papers awards（**非 arXiv-first 社区，最容易全漏**） |
| **3DV** | 官方 program/awards 页（同上，小会但 3D 方向命中率高） |

**逐项确认**：best paper、best paper honorable mention、best student paper、**oral**、**spotlight/highlight**。只查 best paper 会漏掉大量高价值 oral。

**记录时标注**：奖项级别 + 是否独立二次确认了 venue。确认不了就标 `venue_confirmed=false`，别当事实写进 frontmatter。

**非 arXiv-first 提醒**：SIGGRAPH、3DV、以及部分 ECCV accepted 论文在 arXiv 上排名很低或根本没传。这类只能靠读 accepted list 捞。

## 与其他 skill 的关系
- 捞到值得分析的新论文 → `paper-analysis`（或单篇 `paper-analysis`）。
- 捞到已有方法的新版本、且旧版未开源/新版开源 → 顺带触发 `open-source-tracking` 重审。
- 同方向新论文 ≥2 篇同主题 → 可能要 `paper-compare` 建/更对比。

## 验收
- `frontier_scan.py diff` 的「已见」数与预期一致（已入库论文一定被过滤）。
- 复扫时时间窗与上次衔接，无缝无重叠遗漏。
- 每次扫描都 `record` 了（否则下次会重复冒出同批候选）。
- 值得分析的条目已转 `paper-analysis` 或明确记入 KB-MEMORY 待观察。
- **会议渠道逐个走过官方列表**（awards + oral + spotlight，含 SIGGRAPH/3DV），不是只搜了 arXiv。
- **所有待 record 的 id 经 arXiv API 核实存在且标题匹配**，畸形/查不到的剔除不记录。
- **谱系每条主线都查了原作者最新产出**，不只搜了方法名。
