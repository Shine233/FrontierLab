# FrontierLab

前沿视觉论文的深度阅读、方法谱系与横向对比库。**61 篇**逐篇分析（每篇含架构解析、关键公式、训练推理、性能对比与原文插图）、**9 份**横向对比、**8 条**学习路线、**3 篇**跨方向基础文档。

写作与维护约定见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 按方向进入

| 方向 | 论文 | 从这里开始 |
|---|---:|---|
| **3D 重建** | 44 | [发展全景 2000→2026](comparisons/3d-reconstruction/development-survey.md) · [学习路线](learning/3d-reconstruction.md) |
| **世界模型** | 5 | [Robot WAM 对比](comparisons/world-models/robot-world-action-models.md) · [学习路线](learning/world-models.md) |
| **图像匹配** | 5 | [方法横向对比](comparisons/image-matching/image-matching-methods.md) · [学习路线](learning/image-matching.md) |
| **视觉基础模型** | 3 | [DINO 家族对比](comparisons/vision-foundation-models/dino-family.md) · [学习路线](learning/vision-foundation-models.md) |
| **视觉重定位** | 3 | [前馈重定位对比](comparisons/visual-localization/feed-forward-visual-relocalization.md) · [学习路线](learning/visual-localization.md) |
| **高效训练推理** | 1 | [学习路线](learning/efficient-training-inference.md) |

另有一条不挂在具体方向下的 [自监督学习学习路线](learning/self-supervised-learning.md)：DINO 系列的自蒸馏机制、防塌缩（centering + sharpening）、以及「无需显式负样本也能稳定训练」这条线的来龙去脉。

## 前置知识

概念正文放在 **`learning/basics-*.md`**（跨方向复用，直觉 → 公式逐符号 → 在论文里怎么用）：

| 基础文档 | 覆盖概念 |
|---|---|
| [三维几何数学](learning/basics-3d-geometry.md) | 相机模型 · 对极几何 · 三角化 · 深度图vs点图 · 尺度不确定性 · Bundle Adjustment |
| [深度学习架构与训练范式](learning/basics-deep-learning.md) | Transformer/自注意力 · ViT · 监督/自监督/对比学习 |
| [大模型（LLM）概念](learning/basics-llm.md) | Scaling law（五条轴） · zero/one/few-shot |

零基础想读懂 DUSt3R / VGGT 这类前馈重建论文，从 [前馈三维重建前置知识地图](learning/3d-reconstruction-prerequisites.md) 进——它按读序编排上面这些概念，每条说明「在这个方向里为什么需要」，并给出 5 步最短上手路径。

哪个概念被哪些论文列为前置，见 [indices/prerequisites.md](indices/prerequisites.md)。

## 方向发展脉络

3D 重建这条主线从经典多视图几何走到前馈式几何基础模型，[发展全景](comparisons/3d-reconstruction/development-survey.md) 里有完整的 Mermaid 时间轴和 44 篇逐篇状态表：

```text
SIFT(2004) → COLMAP(2016) → NeRF(2020) → 3DGS(2023)
                                              ↓
              DUSt3R(2023) → MASt3R(2024) → VGGT(2025) ★
                                 ↓            ↓
                    MUSt3R / MASt3R-SLAM(2024-25)
                                              ↓
        ┌─────────────────┬───────────────────┼──────────────────┐
   任意视角          在线/流式            单目几何          查询式统一
   DA3, Pi3      CUT3R, LingBot-Map   MoGe(2024) → MoGe-3     D4RT
   MapAnything   Stream3R, TTT3R      FoundationGeo           (2026)
```

★ = landmark。9 篇标为划时代方法，谱系见 [indices/landmarks.md](indices/landmarks.md)。

## 横向对比

| 主题 | 方法 |
|---|---|
| [Any-view 视觉几何基础模型](comparisons/3d-reconstruction/visual-geometry-foundation-models.md) | DA3 / VGGT-Ω / VGGT / Pi3 / MapAnything / LingBot-Map |
| [Streaming 3D 重建](comparisons/3d-reconstruction/streaming-3d-reconstruction.md) | LingBot-Map / Stream3R / WinT3R / TTT3R / CUT3R / MAGiSt3R |
| [场景表示范式](comparisons/3d-reconstruction/scene-representation-paradigms.md) | 经典几何 / 神经渲染 / 显式高斯 |
| [3D 重建发展全景](comparisons/3d-reconstruction/development-survey.md) | 2000→2026 方向 survey |
| [图像匹配方法](comparisons/image-matching/image-matching-methods.md) | RoMa / RoMa v2 / LightGlue / GIM / LoMa |
| [DINO 家族](comparisons/vision-foundation-models/dino-family.md) | DINO v1 / v2 / v3 |
| [前馈式视觉重定位](comparisons/visual-localization/feed-forward-visual-relocalization.md) | Reloc-VGGT / Reloc3r / MARePo / FastForward / ACE / MASt3R |
| [Robot WAM / video-diffusion 策略](comparisons/world-models/robot-world-action-models.md) | DreamZero / GR00T N1.x / π₀ / V-JEPA 2 / Genie |
| [XPeng X 系列世界模型](comparisons/world-models/xpeng-x-series-world-models.md) | X-World / X-Cache / X-Foresight / X-Mind |
| [前馈式三维重建报告](reports/feedforward_3d_reconstruction_compare.md) | MapAnything / Pi3 / HunyuanWorld-Mirror / OmniVGGT |

## 想跑代码

[indices/open-source.md](indices/open-source.md) 把 61 篇按可用度分三档，含核实日期与仓库地址：

- **训练开源** 32 篇 — 有训练代码，可复现或微调
- **仅推理开源** 12 篇 — 有权重和推理代码，无训练代码
- **未开源** 17 篇 — 只有论文（多为 2026 年工业界工作）

## 全部索引

| 索引 | 内容 |
|---|---|
| [papers.md](indices/papers.md) | 61 篇总表：方向、方法族、状态、机构、一句话核心、仓库 |
| [timeline.md](indices/timeline.md) | 按年份排列，★ 标记 landmark |
| [directions.md](indices/directions.md) | 按方向标签分组 |
| [methods.md](indices/methods.md) | 按方法族分组 |
| [landmarks.md](indices/landmarks.md) | 9 篇划时代方法及 supersedes / builds_on 谱系 |
| [comparisons.md](indices/comparisons.md) | 对比报告清单与关键结论 |
| [prerequisites.md](indices/prerequisites.md) | 前置知识反向索引：每个基础小节被哪些论文列为前置 |
| [open-source.md](indices/open-source.md) | 开源状态三档分类 |
| [frontier-scans/](indices/frontier-scans/README.md) | 前沿扫描：差分基线、每次扫描摘要、续扫起点与欠账 |
| [KB-MEMORY.md](KB-MEMORY.md) | 跨会话决策、各方向缺口、待办 |

索引的自动区由 `python3 scripts/build_indices.py` 与 `scripts/scan_open_source.py` 从论文 frontmatter 生成。新增论文后重跑一遍。
