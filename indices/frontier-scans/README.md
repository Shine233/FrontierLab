# 前沿扫描记录

`frontier-tracking` skill 的全部扫描资产。差分基线与叙述性摘要都在这里，不再写进 `KB-MEMORY.md`。

## 下次续扫起点

**窗口 `2026-07-27..<今日>`**（复扫从上次窗口末尾续，无缝衔接）。

累计登记 491 条记录 / **437 个唯一 id**（39 基线 + 124 首扫 + 204 回填 + 1 定向 + 120 会议审计 + 3 补登，跨窗重叠 54），覆盖 2410–2607。

## 文件

- `history.jsonl` — 差分基线，每行一次扫描（`window` / `note` / `n` / `ids`）。由 `scripts/frontier_scan.py record` 追加，不要手改。
- `<date>.md` / `<date>-<kind>.md` — 每次扫描的摘要报告：候选数、差分结果、Tier 分级与逐条判断理由。无生成脚本，由 skill 的 agent 写。

| 报告 | 窗口 | 结果 |
| --- | --- | --- |
| [2026-07-23.md](2026-07-23.md) | `2026-07-23` | 首次 6 方向正扫，8-agent。候选 137 → 新 122。Tier-1 精选 11 篇 |
| [2026-07-23-backfill.md](2026-07-23-backfill.md) | `2025-05..2026-07-23` | 长窗回填 2505–2604 缺口。候选 215 → 新 152。Tier-1 精选 16 篇 |
| [2026-07-27-conference-audit.md](2026-07-27-conference-audit.md) | `2024-10..2026-07-27` | 会议渠道漏检审计，9-agent。真遗漏 124 篇，其中 40 篇奖项/oral/spotlight |
| （无摘要报告） | `2026-07-29 补登` | 会议审计遗留 3 篇无 arXiv id 的定位补登；同时核实 CVPR 2026 官方 awards 全名单 |

另有 `window=..2026-07-23` 的初始基线（39 篇已入库论文）和 `2026-07-27 定向`（用户指定 D4RT，n=1）两条只在 `history.jsonl` 里，无摘要报告。

## 差分机制

已见 id = `history.jsonl` 全部 id ∪ 已入库论文 frontmatter 的 `arxiv`。`diff` 只回没见过的，`record` 登记本次窗口的**全部**候选（含判断为忽略的，否则下次重复冒出）。

```bash
python3 scripts/frontier_scan.py log                     # 看扫到哪了
python3 scripts/frontier_scan.py diff < candidates.tsv   # 只留新的
python3 scripts/frontier_scan.py record --window 2026-07-27..2026-08-27 --note "月扫" < candidates.tsv
```

**id 必须经 arXiv API 核实**：`curl "http://export.arxiv.org/api/query?id_list=ID1,ID2"`。记录假 id 会永久压制真论文（差分把它当已见）。畸形 id（非 `\d{4}\.\d{4,5}`）剔除不记录。

## 未处理的欠账

- ~~4 篇无 arXiv id 未 record~~ → **2026-07-29 已清**：VGGT-Motion 定位到 2602.05508；Track3R / UniMapping 经 arXiv API 双路检索确认无 arXiv 版本，用 `neurips2025-track3r` / `icml2026-unimapping` 占位 record；SAM 3D 那条是审计报告自身的重复条目（奖项表里已带 2511.16624 并 record 过），不是欠账。
- 2 篇标题不匹配但 id 正确（副标题级差异）：2504.05692 POMATO、2506.02265 Rig3R。
- ~~谱系承重缺口 MoGe-1 / MASt3R-SLAM / MUSt3R~~ → **2026-07-29 已建档**（见 papers/3d-reconstruction/）。剩余流式/SLAM 分支缺失，按优先级：Light3R-SfM（2501.14914）/ SLAM3R（2412.09401）/ VGGT-SLAM（2505.12549）/ Point3R（2507.02863）/ LONG3R（2507.18255）；直系新代次 S-MUSt3R（2602.04517）/ 4D-VGGT（2511.18416）/ Any4D（2512.10935）。
- 奖项级未建档（已 record，仅登记）：SAM 3D（2511.16624，CVPR 2026 Best Paper HM）、RayZer（2505.00702）、LVSM（2410.17242）、NoPoSplat（2410.24207）等 39 篇，清单见会议审计报告第一节。
