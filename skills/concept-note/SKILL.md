---
name: concept-note
description: 把本次会话里问答产出的概念讲解，落盘成 learning/basics-*.md 的一节。适用于「记下来」「落盘」「这个存进 learning」「/concept-note」。
---

# 概念落盘 SOP

## 何时用
会话里刚问答完一个概念（scaling law、KV cache、位姿图优化……），用户喊「记下来」/「落盘」/`/concept-note`。**不自动触发**——用户不喊就不写。

## 前置判断（先做，别急着写）

1. **值不值得落盘**：只落「以后读论文还会再撞上」的概念。一次性的事实性问答（某篇论文哪年发的、某个 repo 有没有训练代码）不落——那类信息进 papers frontmatter 或 KB-MEMORY。
2. **落到哪个基础文档**：`ls learning/basics-*.md`。当前有：
   - `basics-3d-geometry.md` — 相机模型、对极几何、三角化、点图、尺度、BA
   - `basics-deep-learning.md` — Transformer/attention、ViT、训练范式
   - `basics-llm.md` — scaling law、zero/few-shot
   判断标准：**这个概念会被哪些方向复用**。只服务一个方向的窄概念，写进该方向的 `learning/<direction>.md` 而不是 basics。
3. **要不要新建基础文档**：现有文档都装不下，且这个概念属于一个**成片的基础领域**（如 SLAM 后端、强化学习、扩散模型）才新建 `learning/basics-<topic>.md`。单个孤立概念不值得开新文件——先塞进最近的那个，攒够 3 节再拆。

## 写作格式（与 deep 分析一致）

每节固定四段，**锚点必须有**：

```markdown
## N. <概念名> <a id="kebab-case-anchor"></a>

**直觉**：不用公式讲清它在干什么。用类比。

**关键公式**：

$$
...
$$

逐符号：

- $x$：是什么，为什么这一项重要。

**在论文里怎么用**：

- 看到什么表述该联想到这个概念。
- 本仓库哪些论文踩这个点（能链就链 papers/）。
```

锚点规则：kebab-case、文档内唯一、语义化（`scaling-law` 而非 `sec-1`）。**改动已有锚点会打断论文引用**——要改先 `rg 'basics-xxx#old-anchor' papers/`。

## 步骤

1. 读 `KB-MEMORY.md`（约定与偏好）。
2. 按上面「前置判断」定文档与小节位置。
3. 写小节：从会话里的问答提炼，**不要照抄对话口气**，按四段格式重组。公式补齐逐符号解释。
4. 更新该文档 frontmatter 的 `updated`。
5. 若新建了文档，frontmatter 用：
   ```yaml
   ---
   type: learning-basics
   topic: <topic-slug>
   maturity: draft
   updated: <YYYY-MM-DD>
   ---
   ```
   并在开头写「本文是基础方向文档，不挂在任何 `papers/` 方向下」+ 锚点引用说明 + 相邻基础文档链接。
6. **反向挂接（关键一步，别省）**：想一遍「仓库里哪些已入库论文读起来需要这一节」，给那些论文的 frontmatter 补 `prerequisites`，正文「## 前置知识」补一行。没有就跳过，但要说明「暂无论文引用」。
7. 跑 `python3 scripts/build_indices.py`，重建 `indices/prerequisites.md`。**exit code 非 0 表示有引用问题**，按报错修。
8. 公式收尾：`python3 scripts/fix_inline_math.py learning/<file>.md --write`（CJK 与 `$` 之间补空格）。
9. 若这个概念改变了某个方向的读序，同步该方向的 `learning/<direction>-prerequisites.md` 编排表（加一行「在这个方向里为什么需要」）。

## 验收

- 新小节有 `<a id="...">` 锚点，且出现在 `indices/prerequisites.md` 的表里。
- `python3 scripts/build_indices.py` exit 0。
- `python -m pytest tests -q` 通过。
- 公式在 GitHub 能渲染：跑过 `fix_inline_math.py`，math mode 无 `#`，`$$` 成对。
- 四段齐全——**「在论文里怎么用」不许空**。这一段是基础文档与教科书的唯一区别，缺了就变成抄书。

## 反模式

- ❌ 把整段对话原样贴进去（含「你问的这个」「刚才说到」这类指代）。
- ❌ 为一个概念新建一个文件（碎片化，`indices/prerequisites.md` 会变噪音）。
- ❌ 只写公式不写直觉，或只写直觉不写「论文里怎么用」。
- ❌ 改已有锚点名而不检查 `papers/` 里的引用。
- ❌ 在方向前置地图（`*-prerequisites.md`）里写概念正文——那里只做编排与链接。
