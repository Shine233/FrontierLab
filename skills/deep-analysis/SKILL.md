---
name: deep-analysis
description: 按仓库深度模板（架构/原理/公式/性能+配图）分析一篇或多篇前沿论文，含事实核查与 GitHub 公式渲染修复。适用于「deep analysis 这几篇」「深度分析 arxiv xxxx」「补全这批论文」。
---

# 深度分析 SOP（已沉淀的多次实践）

## 何时用
给定 1+ 篇论文（链接/arXiv id/PDF），要在 `papers/<direction>/` 产出**深度**分析——不是摘要，是架构解析 + 核心原理 + 逐符号公式 + 训练推理 + 性能解读 + 嵌入 arXiv 配图。单篇也可直接用 `paper-read`；**多篇或需要独立核查时使用本 skill 的批量流程**。

## 深度标准（每篇必须达到）
对齐 `papers/_template.md`：
- **2.1 架构解析**：模块分解 + 数据流 + 关键设计选择，**配架构图**（arXiv HTML 取图）。
- **2.2 核心原理**：为什么 work、关键机制/归纳偏置、与前作本质区别。
- **2.3 关键公式解析**：LaTeX，逐符号解释 + 说明作用（2-4 个核心公式；论文无严格公式则形式化并注明）。
- **2.4 训练与推理细节**：损失/数据规模/超参/推理流程。
- **4.1 效果与性能解析**：解读结果（非搬数字）+ 速度/显存/参数量 + 消融关键因素 + 可比性。
- 结论先行 3-5 条；证据与推断分开标注；中文。

## 执行路径：骨架先行、逐篇落盘、独立核查

按 `KB-MEMORY.md` 的最新流程执行；本节适用于 Codex，也可供其他支持文件编辑的代理使用。

1. 读 `KB-MEMORY.md`、`CONTRIBUTING.md` 和模板，核实 arXiv 标题/id/版本、方向与唯一 slug；谱系只引用已存在条目。
2. 先取原文和真实插图，再建立 frontmatter 与全部小节的磁盘骨架。原文无架构图时说明，不能把结果图冒充架构。
3. 单篇直接完成；多篇可用 Codex 原生子代理分配独立单篇，显式设 `agent_type: executor`，最多 6 个并发。每个代理只编辑分配的论文和专属 assets；不改共享对比、索引或 KB。
4. 增量编辑各节，保留每次磁盘进展，不以全文覆盖骨架；代理返回简短证据/unknown/完成报告，不返回完整 markdown。
5. 核查代理直接读取最终文件与原始来源，检查公式、数字、图注、完整代码树/核心组件、权重及许可；不把起草全文塞入 prompt 要求重写。主控处理发现的问题并统一收尾。

不要运行 `.superpowers/create-papers.js` / `deepen-papers.js`：项目已记录多次起草→全文回传核查导致停滞，重试无效。无需依赖旧 `Workflow` API；缺少子代理时逐篇直接完成同样流程。

## GitHub 公式渲染规范（务必，收尾必跑）
1. 行内 `$...$` 与中文之间留 ASCII 空格（`：$x$` 不渲染 → `： $x$`）。
2. math mode 内禁用 `#`（用 `\lvert\{\dots\}\rvert` 等替代）。
3. **同一行 ≥2 个含下划线的行内公式必须 `_`→`\_`**（GitHub 把同行多个 `_` 配对成斜体，吃掉下划线）。
4. `\text{}` 内不放中文；展示公式用成对 `$$`，花括号平衡。
5. 收尾跑 `python3 scripts/fix_inline_math.py <file> --write`，再复查残余为 0。

## 收尾（每次都做）
1. `python3 scripts/build_indices.py` 重建索引（确认新论文进 papers.md / timeline.md）。
2. `python3 scripts/scan_open_source.py` 刷新开源状态（新论文 frontmatter 的 open_source/training_open_source 要填对）。
3. 横向对比判断（paper-read 步骤 8）：纳入既有对比 / 新建对比 / 暂记待攒；正文「## 6.」不留空。
4. 更新 `KB-MEMORY.md`：方向缺口、对比处置、本批结论。
5. 无 broken 链接、`$` 成对、公式残余 0、图片路径可解析。

## 验收
- 每篇 2.1-2.4、4.1 非空且达深度标准；嵌入图片真实存在、图注标来源（arXiv id + 标题）。
- frontmatter 可被 `lib_frontmatter.py` 解析；谱系 frontmatter 与正文链接一致且指向真实 slug。
- `build_indices.py`、`scan_open_source.py`、`fix_inline_math.py` 均跑通、残余 0。
