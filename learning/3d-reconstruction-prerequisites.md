---
type: learning-prerequisites
direction: 3d-reconstruction
maturity: draft
updated: 2026-07-31
---

# 前馈三维重建 · 前置知识地图（Beginner 版）

> 这份文档是 [三维重建学习路线](./3d-reconstruction.md) 的「第 0 步」。目标读者：想读懂 DUSt3R / VGGT 这类前馈重建论文，但缺几何 / 深度学习底子的初学者。
>
> **本文只做编排**：说明每个概念在这个方向里为什么需要、按什么顺序读。概念的正文（直觉 + 公式逐符号 + 配图）在 `learning/basics-*.md` 里，被多个方向复用，以那边为准。
>
> 不必线性读完全部，遇到卡壳再回查即可——最短上手路径见文末。

## 0. 为什么需要这些前置知识

结论先行：

- 前馈三维重建的本质是 **「用一次 Transformer 前向，替代传统 SfM/MVS 的整条几何优化管线」**。所以你要同时懂两头：被替代的**几何管线**（相机模型、对极几何、三角化、BA），和用来替代它的**架构**（Transformer、ViT）。
- 论文的公式几乎全部建立在**相机投影**和 **point map** 这两个概念上。搞不清「深度图 vs 点图」，就读不懂 DUSt3R 的损失函数。
- backbone 一律是 **自监督 ViT（DINO 系）**。不懂「自监督为什么能学出几何特征」，就无法理解这些模型的特征从哪来。

下面这张读序图贯穿全文（箭头 = 建议先读）：

```text
第-2层 几何数学:  相机模型 ──> 对极几何 ──> 三角化 ──> 深度图/点图 ──> 尺度不确定性
                      │
第-1层 架构:      Transformer ──> ViT
                      │
第 0层 训练范式:  监督/自监督/对比学习
                      │
第 0.5层 特征基座: DINO ──> DINOv2 ──> DINOv3   (仓库已有深度分析)
                      │
第 1层 传统范式:  SfM/COLMAP ──> MVS ──> Bundle Adjustment ──> NeRF ──> 3DGS
                      │
第 2层 前馈谱系:  DUSt3R ──> MASt3R / CUT3R ──> VGGT ──> Pi3 / VGGT-Ω
```

---

## 第 -2 层：三维几何数学

正文见 **[基础：三维几何数学](./basics-3d-geometry.md)**。这一层不是论文，是所有几何重建论文的「通用语言」，最容易卡初学者。

| 概念 | 正文 | 在这个方向里为什么需要 |
|---|---|---|
| 相机模型（ $K$ 、 $[R\,\vert \,t]$ ） | [§1](./basics-3d-geometry.md#camera-model) | 论文说的 "uncalibrated" 就是「不要你事先给 $K$ 」；VGGT 一次前向同时吐 $K$ 与 $[R\,\vert \,t]$ 。「投影丢了深度」解释了单图重建为何病态 |
| 对极几何（ $F$ / $E$ ） | [§2](./basics-3d-geometry.md#epipolar-geometry) | DUSt3R 的卖点是「无需显式估计 $F$/$E$ 、无需匹配」。不知道这是传统两视图的必经步骤，就不懂绕过它有多激进 |
| 三角化 | [§3](./basics-3d-geometry.md#triangulation) | 传统 MVS 逐像素三角化，前馈方法直接回归 point map 跳过它。「三角化需先有位姿」揭示了传统管线的先后依赖 |
| **深度图 vs 点图** | [§4](./basics-3d-geometry.md#point-map) | **本方向最关键的一条**。DUSt3R 的开创性就在输出 point map 而非 depth map——一张点图隐式打包了深度 + 内参 + 相对位姿 |
| 尺度不确定性 | [§5](./basics-3d-geometry.md#scale-ambiguity) | 解释了为什么点图损失要带尺度因子、为什么多数前馈输出是 up-to-scale、评测表里 scale alignment 意味着什么 |
| Bundle Adjustment | [§6](./basics-3d-geometry.md#bundle-adjustment) | 论文常说「无需 BA」或「轻量 BA 精修」。懂 BA 有多贵才懂免掉它省了什么 |

## 第 -1 层：架构基座

正文见 **[基础：深度学习架构与训练范式](./basics-deep-learning.md)**。前馈重建 = Transformer 在几何上的应用，不懂 attention 读不动 VGGT 的架构。

| 概念 | 正文 | 在这个方向里为什么需要 |
|---|---|---|
| Transformer / 自注意力 | [§1](./basics-deep-learning.md#attention) | VGGT 的 global / frame attention 交替就是把 attention 分别作用于「全部 token」与「单帧 token」；**cross-attention 是 DUSt3R 两分支隐式对齐的机制根源**； $O(n^2)$ 解释了流式/线性变体为何存在 |
| ViT / patch embedding | [§2](./basics-deep-learning.md#vit) | point map 是逐 patch 回归的，要懂 patch token ↔ 图像位置的对应；patch 尺寸就是分辨率-精度权衡的旋钮 |

## 第 0 层：训练范式

| 概念 | 正文 | 在这个方向里为什么需要 |
|---|---|---|
| 监督 / 自监督 / 对比学习、DINO 自蒸馏 | [§3](./basics-deep-learning.md#training-paradigms) | 解释 DINOv2 特征为何空间稠密、几何一致（比 CLIP 更贴几何），以及「frozen DINO backbone」为什么冻得住 |

## 第 0.5 层：特征基座（仓库内深度分析）

[DINO](../papers/vision-foundation-models/2021-dino.md) → [DINOv2](../papers/vision-foundation-models/2023-dinov2.md) → [DINOv3](../papers/vision-foundation-models/2025-dinov3.md)。这条线的展开见 [自监督学习学习路线](./self-supervised-learning.md)。

---

## 第 1 层：传统与表征范式（被替代 / 被继承的那些）

前馈重建要么替代它们（SfM/MVS/BA），要么以它们为输出目标（NeRF/3DGS）。仓库已有深度分析，这里只点「为什么必读」。

- **SfM / COLMAP**——从一堆无序图片里同时估计所有相机位姿 + 稀疏点云（SIFT → 匹配 → 几何验证 → 增量式 BA）。前馈重建的全部卖点都是相对 SfM 说的：快（一次前向 vs 迭代小时级）、鲁棒（低纹理不崩）、免标定。不懂 SfM 慢在哪、崩在哪，就 get 不到前馈的价值。→ [COLMAP](../papers/3d-reconstruction/2016-colmap.md)
- **Bundle Adjustment**——传统管线最后的联合优化，公式与代价见 [基础 §6](./basics-3d-geometry.md#bundle-adjustment)。
- **NeRF**（隐式）——用 MLP 表示场景 $(x,y,z,\theta,\phi) \mapsto (\text{color},\sigma)$ ，靠体渲染 $C=\int T(t)\sigma(t)c(t)\,dt$ 积分出像素。per-scene 优化，慢但连续。→ [NeRF](../papers/3d-reconstruction/2020-nerf.md)
- **3DGS**（显式）——一堆 3D 高斯球 + 光栅化，快；是当下很多前馈方法的**输出目标**。→ [3DGS](../papers/3d-reconstruction/2023-3dgs.md)
- 为什么必读：理解「per-scene 优化」vs「一次前馈」的根本对立。全景对比见 [场景表征范式对比](../comparisons/3d-reconstruction/scene-representation-paradigms.md)。

---

## 第 2 层：前馈谱系（正式入口）

到这里前置知识齐了，可以正式进主线。严格按谱系顺序读：

```text
DUSt3R ──> MASt3R ──> MapAnything
  │
  ├──> CUT3R (流式/在线)
  └──> VGGT ──> Pi3 / VGGT-Ω
             └──> Depth-Anything-3
```

- **DUSt3R**（范式奠基，必读第一篇）：两图直接回归 point map，取消显式匹配与标定。深度分析：[DUSt3R](../papers/3d-reconstruction/2023-dust3r.md)。
- **MASt3R**：加匹配头，精度/定位大幅提升。[MASt3R](../papers/3d-reconstruction/2024-mast3r.md)。
- **CUT3R**：状态化/流式，支持在线增量。[CUT3R](../papers/3d-reconstruction/2025-cut3r.md)。
- **VGGT**（当前大一统标杆，必读）：单次前向出相机/深度/点图/轨迹。[VGGT](../papers/3d-reconstruction/2025-vggt.md)。
- **Pi3 / VGGT-Ω**：VGGT 的置换等变 / 空间预训练强化。[Pi3](../papers/3d-reconstruction/2026-pi3.md)、[VGGT-Ω](../papers/3d-reconstruction/2026-vggt-omega.md)。
- 全景谱系：[任意视角视觉几何基础模型对比](../comparisons/3d-reconstruction/visual-geometry-foundation-models.md)。

---

## 最短上手路径（别想着读完全部再开始）

作为 beginner，最容易犯的错是「想把 A-B-C 全啃完才动手」，结果卡在《MVG》第一章劝退。推荐这条 5 步最小路径，其余**遇到卡壳再回查对应基础小节**：

1. **相机模型 + 三角化 + 点图**（[基础几何 §1](./basics-3d-geometry.md#camera-model)、[§3](./basics-3d-geometry.md#triangulation)、[§4](./basics-3d-geometry.md#point-map)，约 1 天）——搞懂 $K$ 、 $[R\,|\,t]$ 、point map 是什么。
2. **Transformer + ViT**（[基础深度学习 §1](./basics-deep-learning.md#attention)、[§2](./basics-deep-learning.md#vit)，约 2 天）——attention 公式 + patch token。
3. **COLMAP**（[深度分析](../papers/3d-reconstruction/2016-colmap.md)）——建立「传统全流程」对照。
4. **DINOv2**（[深度分析](../papers/vision-foundation-models/2023-dinov2.md)）——搞清「特征从哪来、为什么能冻」。
5. **DUSt3R → VGGT**（[DUSt3R](../papers/3d-reconstruction/2023-dust3r.md) → [VGGT](../papers/3d-reconstruction/2025-vggt.md)）——正式进入前馈范式。

对极几何、BA、NeRF/3DGS、对比学习细节等，都可以在读到相关论文、被某个术语卡住时再回来查。

## 常见误区（前置知识层面）

- **误区**：以为 point map 就是 depth map。→ 点图是逐像素 3D 坐标，深度图是逐像素标量，差一个内参反投影（[基础几何 §4](./basics-3d-geometry.md#point-map)）。读 DUSt3R 损失函数必须分清。
- **误区**：以为懂 CNN 就够了。→ 前馈重建 backbone 是 ViT + attention，CNN 直觉（局部感受野）会误导你理解「全局 token 交互」。
- **误区**：以为前馈输出自带 metric 尺度。→ 单目/前馈普遍有尺度不确定性（[基础几何 §5](./basics-3d-geometry.md#scale-ambiguity)），多数方法输出 up-to-scale 几何，需对齐或外部先验。
- **误区**：跳过传统几何直接读前馈。→ 论文的卖点（免标定、免 BA、免匹配）全是相对传统说的，不懂传统就 get 不到创新点在哪。
