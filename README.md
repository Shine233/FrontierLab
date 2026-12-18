# FrontierLab

前沿视觉论文的深度阅读、方法谱系与横向对比库。截至 **2026-12-08**，共 **113 篇**论文分析、**11 份**方法横向对比、**1 份**方向综述、**5 份**方向判断、**8 条**学习路线、**3 篇**跨方向基础文档。

写作与维护约定见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 本地学习工作台（实现待验收）

访问固定地址 `http://127.0.0.1:8766`，使用真实统一搜索、资料导入、Codex 任务/对话/通知及候选审查。本机已配置常驻服务，可用 `systemctl --user start frontierlab.service` 启动，后端更新后用 `systemctl --user restart frontierlab.service` 重启；前台调试入口仍为 `python3 scripts/serve_workspace.py --port 8766`，同端口只能启动一份。浏览器与服务不在同一台电脑时需 SSH 端口转发。现有知识文件保留，私有原件和运行数据存于 Git 忽略的 `.frontierlab/`。实现改动暂不提交，等待整体效果确认；网页 Git 提交入口同步禁用。[使用、边界与备份说明](docs/local-workspace.md)。

研究待办可从首页进入探索页，清单指回原始记录；设置支持模型与推理强度选择，任务保留独立会话，跨任务可显式引用来源摘要。长期共享知识需经人工审查入库。

“分类整理”支持编辑方向／主题草案、检查归类依据并选择资料进入审查；正式词表与资料标签在审查保存后生效。“研究线索”支持临时收藏、编辑备注、归档恢复和显式发起分析，并区分任务完成、待审查与已入库。

当前实现按本地个人学习与能力系统接入资料、搜索及 Codex 候选审查，整体效果等待用户验收。见 [设计入口](DESIGN.md) · [完整方案 v2](docs/superpowers/specs/2026-12-01-personal-learning-system-design.md) · [本地优先路线图](ROADMAP.md) · [实施记录](docs/superpowers/plans/2026-12-01-personal-learning-implementation.md)。开源发版暂缓。

阅读工作台已接入独立阅读页、PDF 原稿、公式/图表、对照、批注/comment 与阅读书桌。原稿按单篇获取或上传，版本及批注独立保存；浅色/深色/跟随系统均支持。[阅读设计与边界](docs/superpowers/specs/2026-12-02-reading-workspace-design.md)。

[新版 UI 与看板交互样例](.planning/sketches/002-personal-learning/README.md)保留为设计参考；8765 的样例继续只作演示，8766 使用真实本地服务。用户已授权按方案实施，尚未确认最终效果。

## 网页工作台设计样例

运行 `python3 scripts/serve_preview.py --port 8765`，打开 `http://127.0.0.1:8765`，默认使用 A 知识工作台布局，可切换 B 探索图谱布局；右上角独立选择跟随系统、浅色或深色。样例读取真实论文、谱系、对比与 Git 历史；批注和实验说明仅保存为本浏览器草稿。

[交互样例说明](.planning/sketches/001-knowledge-workspace/README.md) · [新版系统方案（待审阅）](docs/superpowers/specs/2026-12-01-personal-learning-system-design.md) · [旧论文工作台提案](docs/superpowers/specs/2026-11-30-frontierlab-workspace-design.md)

## 按方向进入

| 方向 | 论文 | 从这里开始 |
|---|---:|---|
| **3D 重建** | 61 | [发展全景 2000→2026](comparisons/3d-reconstruction/development-survey.md) · [学习路线](learning/3d-reconstruction.md) |
| **世界模型** | 20 | [驾驶世界模型目标对比](comparisons/world-models/driving-world-model-objectives.md) · [Robot WAM 对比](comparisons/world-models/robot-world-action-models.md) · [学习路线](learning/world-models.md) |
| **图像匹配** | 11 | [方法横向对比](comparisons/image-matching/image-matching-methods.md) · [学习路线](learning/image-matching.md) |
| **视觉基础模型** | 11 | [预训练范式对比](comparisons/vision-foundation-models/visual-pretraining-paradigms.md) · [学习路线](learning/vision-foundation-models.md) |
| **视觉重定位** | 9 | [前馈重定位对比](comparisons/visual-localization/feed-forward-visual-relocalization.md) · [学习路线](learning/visual-localization.md) |
| **高效训练推理** | 1 | [学习路线](learning/efficient-training-inference.md) |

另有一条不挂在具体方向下的 [自监督学习学习路线](learning/self-supervised-learning.md)：DINO 系列的自蒸馏机制、防塌缩（centering + sharpening）、以及「无需显式负样本也能稳定训练」这条线的来龙去脉。

上表按论文所在目录计数；跨方向标签见 [方向索引](indices/directions.md)。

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

3D 重建这条主线从经典多视图几何走到前馈式几何基础模型，[发展全景](comparisons/3d-reconstruction/development-survey.md) 提供 Mermaid 时间轴与历史状态表；后续增补见 [论文索引](indices/papers.md) 和下面的专题对比：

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
| [Any-view 视觉几何基础模型](comparisons/3d-reconstruction/visual-geometry-foundation-models.md) | DA3 / VGGT-Ω / VGGT / Pi3 / Pi4 / MapAnything / LingBot-Map |
| [Streaming 3D 重建](comparisons/3d-reconstruction/streaming-3d-reconstruction.md) | LingBot-Map / Stream3R / WinT3R / TTT3R / CUT3R / MAGiSt3R |
| [场景表示范式](comparisons/3d-reconstruction/scene-representation-paradigms.md) | 经典几何 / 神经渲染 / 显式高斯 |
| [3D 重建发展全景](comparisons/3d-reconstruction/development-survey.md) | 2000→2026 方向 survey |
| [图像匹配方法](comparisons/image-matching/image-matching-methods.md) | RoMa / RoMa v2 / LightGlue / GIM / LoMa |
| [多视图、效率与零样本匹配](comparisons/image-matching/multiview-efficiency-zeroshot-axes.md) | MV-RoMa / VMatcher / Zero-Shot DINOv3-Match |
| [DINO 家族](comparisons/vision-foundation-models/dino-family.md) | DINO v1 / v2 / v3 |
| [视觉预训练范式](comparisons/vision-foundation-models/visual-pretraining-paradigms.md) | V-JEPA 2 / Franca / C-RADIOv4 / GenCeption / OpenVision / Meta CLIP 2 / LazyStrike / LingBot-Vision |
| [前馈式视觉重定位](comparisons/visual-localization/feed-forward-visual-relocalization.md) | Reloc-VGGT / Reloc3r / MARePo / FastForward / ACE / MASt3R |
| [驾驶世界模型目标](comparisons/world-models/driving-world-model-objectives.md) | 数据生成 / 传感器仿真 / 占据预测 / 轨迹规划 / 联合轨迹生成 |
| [Robot WAM / video-diffusion 策略](comparisons/world-models/robot-world-action-models.md) | DreamZero / GR00T N1.x / π₀ / V-JEPA 2 / Genie |
| [XPeng X 系列世界模型](comparisons/world-models/xpeng-x-series-world-models.md) | X-World / X-Cache / X-Foresight / X-Mind |
| [前馈式三维重建报告](reports/feedforward_3d_reconstruction_compare.md) | MapAnything / Pi3 / HunyuanWorld-Mirror / OmniVGGT |

## 想跑代码

[indices/open-source.md](indices/open-source.md) 把 113 篇按代码发布情况分三档，含核实日期与仓库地址：

- **训练（含部分）开源** 57 篇 — 训练实现全部或部分公开；完整训练仍可能缺数据、配方或权重
- **仅推理开源** 22 篇 — 代码公开但未公开本方法训练，或方法无需训练；权重需逐篇确认
- **未开源** 34 篇 — 未按完整方法确认公开，含未定位实现、占位仓库或仅公开非核心部分

这些档位表示代码发布范围，不等于复现实验已通过，也不保证代码、权重和数据具有相同许可。

## 全部索引

| 索引 | 内容 |
|---|---|
| [papers.md](indices/papers.md) | 113 篇总表：方向、方法族、状态、机构、一句话核心、仓库 |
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
