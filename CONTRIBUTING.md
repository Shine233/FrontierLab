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
├── learning/                # 学习路线 + 前置知识地图 + basics-*.md 基础文档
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
open_source: unknown      # true | false | unknown；优先使用布尔值
license: ""
training_open_source: "unknown"  # true | partial | false | n/a | unknown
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
prerequisites: []        # 前置知识锚点，格式 doc#anchor，如 [basics-3d-geometry#point-map]
updated: 2026-07-28
---
```

## learning/ 的三层分工

`learning/` 下三类文件职责不重叠，**概念正文只写一处**：

| 文件 | 类型 | 职责 |
|---|---|---|
| `learning/<direction>.md` | `learning-path` | 方向学习路线：奠基论文 → SOTA 分支 → 动手路径 |
| `learning/<direction>-prerequisites.md` | `learning-prerequisites` | **只做编排**：这个方向要哪些概念、按什么序读、每条一句「在这个方向里为什么需要」+ 链到 basics |
| `learning/basics-<topic>.md` | `learning-basics` | **概念正文唯一事实源**：直觉 → 公式逐符号 → 在论文里怎么用。不挂在任何 `papers/` 方向下，跨方向复用 |

现有基础文档：`basics-3d-geometry`（相机模型/对极/三角化/点图/尺度/BA）、`basics-deep-learning`（attention/ViT/训练范式）、`basics-llm`（scaling law/zero-few-shot）。

**锚点约定**：basics 文档每个小节标题后接 `<a id="kebab-case"></a>`。论文 frontmatter 用 `prerequisites: [basics-3d-geometry#point-map]` 引用，`scripts/build_indices.py` 校验锚点存在（引用错误 exit 1）并生成反向索引 `indices/prerequisites.md`。改锚点名前先 `rg 'basics-xxx#old-anchor' papers/`。

**什么该进 basics**：会被 ≥2 个方向复用、或属于某个成片基础领域（几何、深度学习、LLM、SLAM 后端）的概念。只服务单一方向的窄概念写进该方向的学习路线。单个孤立概念不新建文件，先塞进最近的那个，攒够 3 节再拆。

落盘 SOP 见 [`skills/concept-note/SKILL.md`](skills/concept-note/SKILL.md)（**手动触发**：会话里喊「记下来」/`/concept-note`）。

## Codex 技能发现

`.agents/skills` 链接到本仓库的 `skills/`，与 Claude 复用同一份 SOP。当前公开入口是 8 个独立 skill：`paper-analysis`、`material-learning`、`course-builder`、`frontier-tracking`、`open-source-tracking`、`paper-compare`、`concept-note` 和 `repro-plan`。Codex 按 `SKILL.md` 的描述自动选择匹配技能，也可用这些 skill ID 显式调用。自动选择只响应当前任务，不会启动后台定时扫描；`concept-note` 仍仅在用户要求「记下来 / 落盘」时执行。旧的 `paper-read`、`deep-analysis` 等 ID 只在工作台任务兼容映射中保留，不再作为独立 skill 发现。

批量深度分析采用 `KB-MEMORY.md` 最新决策：核实来源和骨架后，单篇代理逐节直接编辑文件，独立核查读取磁盘；不运行已知会停滞的 `.superpowers/create-papers.js` / `deepen-papers.js`。新增或修改技能可自动发现；若当前客户端未刷新，在下一轮或重启 Codex 后查看 `/skills`。

## 工作流

1. **新论文进入**：复制 [`papers/_template.md`](papers/_template.md) 到 `papers/<direction>/<year>-<slug>.md`。
2. **完成初读**：补齐核心问题、方法、贡献、局限、与已有方法关系、可复现性。
3. **横向对比判断**（必做）：查同方向相似论文，决定纳入现有对比 / 新建对比 / 暂记待攒，正文对应小节不留空。
4. **同方向方法超过 2 个**：创建或更新 `comparisons/<direction>/<topic>.md`，复用该方向已有的对比维度。
5. **重建索引**：运行 `python3 scripts/build_indices.py` 和 `python3 scripts/scan_open_source.py`，重新生成 timeline / landmarks / papers / directions / methods / comparisons / prerequisites / open-source。`build_indices.py` **exit 1 表示 prerequisites 引用了不存在的锚点**，必须修掉。
6. **更新记忆**：把跨会话决策与缺口写进 [`KB-MEMORY.md`](KB-MEMORY.md)。

索引层的自动区（`<!-- AUTO:start -->` 到 `<!-- AUTO:end -->`）由脚本全量重写，勿手改；`timeline.md`、`landmarks.md`、`prerequisites.md` 整个文件都是自动生成。手工叙述写在 `MANUAL` 区。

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

- **能生成的不手写**：论文清单、方向分组、方法族、开源状态、时间线、前置知识反向索引都由 frontmatter 生成，不要在别处维护平行副本。
- **概念正文只写一处**：`learning/basics-*.md` 是唯一事实源，方向前置地图只做编排与链接，论文正文只写「这篇哪里用到它」。
- **结论先行**：每份分析开头给出 3-5 条可复用结论，再展开证据。
- **证据与推断分开**：明确哪些来自论文/代码/实验，哪些是个人判断。
- **开源状态显式记录**：`open_source` / `training_open_source` / `oss_last_checked` 三个字段成组更新。方法确实经过训练而只公开推理/demo/模型代码时，`training_open_source` 记 `false`；仅部分训练公开记 `partial`，无需训练的新方法记 `n/a`，证据不足记 `unknown`。
- **复现诚实记录**：失败、环境不一致、指标无法对齐都要保留。
- **对比维度稳定**：同方向对比复用相同维度，方便持续追加新方法。
- **不提交大文件**：数据集、模型权重、缓存只记录路径、来源、hash、许可证。

## 测试

`tests/` 是 `scripts/` 的 pytest 单测：

```bash
python -m pytest tests -q
```

改动 `scripts/lib_frontmatter.py`、`scripts/lib_render.py`、`scripts/lib_basics.py`、`scripts/build_indices.py` 后必须跑一遍。
