# Indices

仓库的目录卡片盒。导航入口见 [../README.md](../README.md)。

自动生成（由 `scripts/build_indices.py` 从论文 frontmatter 产出，勿手改 AUTO 区）：

- `papers.md`：46 篇总表。AUTO 区 + 人工说明。
- `directions.md`：按方向标签分组。AUTO 区 + 人工关联分析。
- `methods.md`：方法族与相似方法关系。AUTO 区 + 人工分析。
- `comparisons.md`：对比报告清单。AUTO 区 + 人工关键结论表。
- `timeline.md`：按年份排列，★ 标记 landmark。整个文件自动生成。
- `landmarks.md`：划时代方法及 supersedes/builds_on 谱系。整个文件自动生成。
- `open-source.md`：开源三档分类，由 `scripts/scan_open_source.py` 生成。

前沿跟踪：

- [`frontier-scans/`](frontier-scans/README.md)：扫描差分基线（`history.jsonl`）+ 每次扫描的摘要报告 + 续扫起点与欠账。
