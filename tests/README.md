# Tests

`scripts/` 的 pytest 单测。运行：

```bash
python -m pytest tests -q
```

- `test_frontmatter.py` — frontmatter 解析（缺 frontmatter、YAML 错误、`_` 前缀跳过）
- `test_render.py` — 各索引片段渲染（表格转义、landmark ★、方向分组）
- `test_build_indices.py` — AUTO/MANUAL 区拼接的幂等性

`fixtures/papers/` 是最小论文样例，不要放真实论文。改动 `scripts/lib_frontmatter.py`、`scripts/lib_render.py`、`scripts/build_indices.py` 后必须跑一遍。

网页样例验证：`node --test tests/test_preview_theme.cjs` 检查主题；先运行 `python3 scripts/export_knowledge_preview.py`，再运行 `node --test tests/test_learning_sketch.cjs`，用已安装 Chrome 验证学习系统样例的搜索、任务/通知/审查、移动尺寸和未确认状态。无 Chrome / Node 22+ 时显式 skip，不安装依赖。
