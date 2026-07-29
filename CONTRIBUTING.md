# 维护约定

本文件是 FrontierLab 的写作与维护规范。日常导航见 [README.md](README.md)。

## 目录结构

```text
FrontierLab/
├── README.md                # 导航首页
├── CONTRIBUTING.md          # 本文件：写作与维护约定
├── indices/                 # 索引层（部分自动生成）
├── papers/<direction>/      # 单篇论文分析
├── comparisons/<direction>/ # 横向对比与方向 survey
├── learning/                # 各方向学习路线
├── reports/                 # 长文报告归档
├── reproductions/           # 复现记录（尚未启动，仅模板）
├── tests/                   # scripts/ 的 pytest 单测
├── scripts/                 # 索引生成与辅助脚本
├── skills/                  # 人/AI 可读 SOP
└── assets/<direction>/      # 论文插图
```

## 命名规范

### 方向 slug

短横线小写，保持稳定。当前有论文的方向：`3d-reconstruction`、`world-models`、`image-matching`、`vision-foundation-models`、`visual-localization`、`efficient-training-inference`。

frontmatter 的 `direction` 是多值标签，可以额外使用尚无独立目录的方向词，例如 `dense-vision`、`self-supervised-learning`、`robotics-autonomous-driving`、`generation-diffusion`、`evaluation-benchmarks`、`monocular-depth`、`multi-agent`、`online-streaming`。

### 文件路径

```text
papers/<direction>/<year>-<short-title>.md
comparisons/<direction>/<comparison-topic>.md
reproductions/<direction>/<method>/README.md
reproductions/<direction>/<method>/runs/<yyyy-mm-dd>-<experiment>.md
```

示例（均为仓库内真实文件）：

```text
papers/3d-reconstruction/2025-mapanything.md
papers/world-models/2026-x-world.md
comparisons/3d-reconstruction/visual-geometry-foundation-models.md
comparisons/image-matching/image-matching-methods.md
```

slug 全仓库唯一，不含连字符拆分的品牌名（`2025-mapanything` 而不是 `2025-map-anything`）。

## 论文 frontmatter

每个 `papers/<direction>/*.md` 顶部使用 YAML frontmatter，是 `scripts/build_indices.py` 与 `scripts/scan_open_source.py` 的唯一事实源：

```yaml
---
type: paper-analysis
title: ""
short_name: ""           # 索引表显示名
year:
venue: ""
arxiv: ""
code: ""
github: ""
open_source: unknown      # open | closed | unknown
license: ""
training_open_source: "unknown"  # open | closed | n/a | unknown
oss_last_checked: ""     # YYYY-MM-DD，开源状态核实日期
direction: []
method_family: []
tasks: []
datasets: []
metrics: []
status: triage        # triage | reading | analyzed | compared | archived
reproduction: none    # none | planned | blocked | blocked-code-unavailable
confidence: medium    # low | medium | high
landmark: false          # true = 划时代/奠基方法，时间线与 landmarks 索引加 ★
org: []                  # 机构/团队，如 [Meta, ByteDance]
key_idea: ""             # 一句话核心，用于索引表与悬浮预览
supersedes: []           # 取代/改进的前作 slug，如 [2024-roma]
builds_on: []            # 依赖但不取代的前作 slug，如 [2023-dinov2]
updated: 2026-07-28
---
```

## 工作流

1. **新论文进入**：复制 [`papers/_template.md`](papers/_template.md) 到 `papers/<direction>/<year>-<slug>.md`。
2. **完成初读**：补齐核心问题、方法、贡献、局限、与已有方法关系、可复现性。
3. **横向对比判断**（必做）：查同方向相似论文，决定纳入现有对比 / 新建对比 / 暂记待攒，正文对应小节不留空。
4. **同方向方法超过 2 个**：创建或更新 `comparisons/<direction>/<topic>.md`，复用该方向已有的对比维度。
5. **重建索引**：运行 `python3 scripts/build_indices.py` 和 `python3 scripts/scan_open_source.py`，重新生成 timeline / landmarks / papers / directions / methods / comparisons / open-source。
6. **更新记忆**：把跨会话决策与缺口写进 [`KB-MEMORY.md`](KB-MEMORY.md)。

索引层的自动区（`<!-- AUTO:start -->` 到 `<!-- AUTO:end -->`）由脚本全量重写，勿手改；`timeline.md` 与 `landmarks.md` 整个文件都是自动生成。手工叙述写在 `MANUAL` 区。

## 检索方式

```bash
# 查方向
rg "3d-reconstruction|world-models" indices papers comparisons reports

# 查某个方法或作者
rg "MapAnything|VGGT|Hunyuan" papers comparisons

# 查复现状态
rg "^reproduction: (planned|blocked)" papers

# 查方法族
rg "method_family:|feed-forward|3DGS|test-time" papers comparisons
```

## 维护原则

- **能生成的不手写**：论文清单、方向分组、方法族、开源状态、时间线都由 frontmatter 生成，不要在别处维护平行副本。
- **结论先行**：每份分析开头给出 3-5 条可复用结论，再展开证据。
- **证据与推断分开**：明确哪些来自论文/代码/实验，哪些是个人判断。
- **开源状态显式记录**：`open_source` / `training_open_source` / `oss_last_checked` 三个字段成组更新。公开仓库若只是推理/demo/模型代码而非训练代码，`training_open_source` 记 `closed`。
- **复现诚实记录**：失败、环境不一致、指标无法对齐都要保留。
- **对比维度稳定**：同方向对比复用相同维度，方便持续追加新方法。
- **不提交大文件**：数据集、模型权重、缓存只记录路径、来源、hash、许可证。

## 测试

`tests/` 是 `scripts/` 的 pytest 单测：

```bash
python -m pytest tests -q
```

改动 `scripts/lib_frontmatter.py`、`scripts/lib_render.py`、`scripts/build_indices.py` 后必须跑一遍。
