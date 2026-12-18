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

真实本地工作台：`test_workspace_*.py` 覆盖混合资料索引/解析、任务生命周期、隔离、审查发布与备份；`node --test tests/test_workspace_browser.cjs` 使用独立临时库和真实 HTTP 服务完成导入/审查/保存/刷新检索、通知、主题、响应式及备份下载，不修改当前知识库或 Git。

研究待办与 Codex 配置还覆盖：扫描历史 ID 去重求差、旧标题来源、已完成基线排除、模型缓存降级与认证不泄露、入队继承配置冻结、显式摘要交接/截断/重启保留，以及浏览器的候选预填不自动提交、模型强度保存与配置详情。

任务模板检查包含 7 个独立研究 skill 可选、3 个无独立 skill 的模板置灰、旧入口回退至可用 skill，以及任务说明留空时通过真实表单/API 创建任务并冻结默认指令；非字符串说明仍拒绝。

研究线索暂存覆盖 URL/字段校验、CSRF、重复检测、刷新/重启恢复、收件箱搜索与长链接布局；全局自动分析开启时暂存仍不创建任务。浏览器使用临时资料库验证真实表单及研究待办直达入口，不向当前知识库写入测试线索。

分类与线索闭环：`test_workspace_taxonomy.py` 覆盖草案版本冲突、严格词表校验、选中资料候选、正文和未知元数据保留、依赖及发布 hash 竞态；分类建议不把正文比较对象和通用小标题当作归类依据。`test_workspace_research.py` 覆盖并发编辑/分析去重、原件保留、归档恢复、任务状态和备份还原。完整网页回归包含编辑草案→调整归类→审查保存→主题搜索，以及线索编辑/归档/恢复→显式排队。

阅读工作台：`test_workspace_reading.py` 覆盖附件/版本/锚点、修订冲突/幂等、下载安全及重启持久化；备份测试包含原稿与批注空环境还原。`test_workspace_server.py` 验证阅读路由、CSRF、附件读取和 AI 只发送显式选区。浏览器真实 PDF、排版和交互检查：

```sh
node --test tests/test_workspace_renderer.cjs tests/test_workspace_pdf.cjs tests/test_workspace_browser.cjs tests/test_workspace_reading_browser.cjs
```

浏览器检查包含草稿保存竞态、保存期间编辑后切换文章再返回提交、换文档上传、选区邻近文字不入模型、同资料不同附件/页码链接、明暗和四种屏宽。刷新等待新页面初始化，避免操作已卸载的旧文档。使用临时资料库；不会提交或向真实库插入测试批注。
