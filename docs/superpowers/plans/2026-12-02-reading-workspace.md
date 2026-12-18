# 阅读工作台实施计划

> 执行方式：主代理负责路由、界面与整体验证；独立子代理负责存储、排版和 PDF 组件。用户已授权实现，全部改动保持未提交。

**Goal:** 在固定 8766 本地工作台完成宽屏阅读、真实 PDF、公式排版、持久批注和阅读书桌。

**Architecture:** 复用纯浏览器应用、Python HTTP 服务和 runtime.sqlite3。新增阅读存储模块，前端通过 reader/renderer/pdf 三个职责接入；第三方资源锁版、本地分发。

**Tech Stack:** Python 标准库/SQLite，Markdown-it + KaTeX + Mermaid，Mozilla PDF.js。

**Spec:** `docs/superpowers/specs/2026-12-02-reading-workspace-design.md`。

## Global Constraints

- 既有未提交改动保留，不 commit/push，不变服务地址，不批量下载资料。
- 原件、分析、个人批注分别保存；AI 仅明确选择的上下文，不因阅读自动运行。
- 同版本准确定位，不同版本有歧义标待定位；草稿和冲突不能静默丢失。
- 所有依赖本地加载，资源来源、版本、许可可追溯。

## Review Focus

- 附件 ID、下载重定向、DNS/内网地址、文件头/大小、路径穿越与备份完整性。
- Markdown HTML/XSS、危险链接/图、公式错误及代码里的数学定界符。
- 长文和宽表/公式的小屏溢出、浏览器返回、刷新和多标签页修改冲突。
- PDF 文本顺序、扫描页、旋转缩放后的区域锚点及缺失原稿。
- 批注保存/回复/删除恢复/导出、原稿与运行库在空环境还原。

## Task 1: 阅读数据与原稿

Files: `scripts/workspace_reading.py`, `scripts/workspace_backup.py`, `tests/test_workspace_reading.py`, `tests/test_workspace_backup.py`。

接口：`ReadingStore(root,state_dir,library)`；`document(asset_id)`, `desk(q='',state='')`, `upload(asset_id,name,data,source_url='',version='')`, `start_download(asset_id,url='',version='')`, `download_status(id)`, `file(attachment_id)`, `save_position(data)`, `save_annotation(data)`, `update_annotation(data)`, `reply(data)`, `bookmark(data)`, `export(asset_id,format='json')`。

document 输出 `{asset,source_hash,attachments,source_candidates,position,annotations,bookmarks}`；附件 `{id,asset_id,name,sha256,path,source_url,version,size,created_at,available}`；批注 `{id,asset_id,attachment_id,anchor,quote,body,color,kind,tags,resolved,deleted,revision,replies,created_at,updated_at}`。定位包含 `{type:'markdown'|'pdf'|'document',source_hash,heading,exact,prefix,suffix,start,end,page_index,quads}`；PDF 另含 attachment_id、source_hash。写操作 operation_id 支持幂等；更新 expected_revision 冲突 409。

- [x] 测试先覆盖附件校验/去重/版本、原稿缺失保留批注、批注与回复冲突/幂等、持久重启与备份还原、受限联网下载。
- [x] 实现接口，SQLite 与现有运行库共存，sources 入备份白名单并沿用完整性与配额验证。
- [x] 定向 pytest 全绿，报告接口与限制。

## Task 2: Markdown/公式排版

Files: `web/renderer.js`, `web/renderer.css`, `web/vendor/markdown-it/`, `web/vendor/katex/`, `web/vendor/mermaid/`, `tests/test_workspace_renderer.cjs`。

接口：`window.FrontierRenderer.render(markdown,path,assets)` 返回 HTML；`enhance(element)` 异步图表；`headings(element)` 返回 `{id,text,level}`。安全链接沿用 `/api/media` 和资产阅读入口。公式块保留原 TeX 与源码定位；不改原资料。

- [x] 固定版本和许可，本地资源，不增加框架/构建系统。
- [x] 测试嵌套列表/表格/脚注/旧锚点/四种数学定界符/矩阵/错误回退/危险 HTML。
- [x] 替换正式阅读路径与候选预览的旧解析器，现有资产跳转行为保持。

## Task 3: PDF 阅读与锚点

Files: `web/pdf-reader.js`, `web/pdf-reader.css`, `web/vendor/pdfjs/`。

ESM 接口 `mountPDF(container,{url,attachment,position,annotations,onSelection,onPosition,onNavigate,onError}) -> Promise<controller>`。controller 提供 `destroy()`, `setAnnotations(notes)`, `goTo(anchor)`, `getPosition()`。组件内部提供页码/缩放/搜索/旋转/连续单页双页/目录与缩略图/区域模式/纸张亮度/下载原件。onSelection 输出 `{anchor,quote,rect}`；anchor 使用附件 hash + 零基页 + PDF 坐标 quads。onPosition 输出页码/缩放/旋转/滚动。

- [x] 根据官方文档复用 PDF.js viewer/text 层，禁用 PDF 脚本与外部资源执行。
- [x] 真 PDF 验证文本选区和扫描页区域、缩放旋转后锚点、搜索导航和组件清理。

## Task 4: 服务、阅读页面和书桌整合

Files: `scripts/serve_workspace.py`, `web/index.html`, `web/app.js`, `web/style.css`, `web/reader.js`, `web/reader.css`, `tests/test_workspace_server.py`, `tests/test_workspace_reading_browser.cjs`。

GET `/api/reading/document?id=`, `/api/reading/desk?q=&state=`, `/api/reading/file?id=`, `/api/reading/download?id=`, `/api/reading/export?id=&format=`。POST `/api/reading/upload` `{asset_id,name,data(base64),source_url,version}`, `/download` `{asset_id,url,version}`, `/position`, `/annotation`, `/annotation/update`, `/reply`, `/bookmark`；均复用 CSRF。

- [x] `/read/<asset-id>` 独立路由及刷新/返回/定位；全宽布局、设置持久、目录/批注抽屉、专注和响应式；替换全部“阅读”入口。
- [x] 文档评论、Markdown 选区高亮、PDF 区域/文字批注、回复/编辑/删除恢复、过滤/导出、草稿保护；版本变更明确待定位。
- [x] 显式 PDF 获取/上传/版本选择和缺失/错误状态；对照独立滚动、可调整分隔与窄屏切换；有明确锚点才联动。
- [x] 阅读书桌继续阅读/队列/原稿状态/批注搜索，读取真实数据；书签和阅读位置持久。
- [x] AI 上下文预览并显式提交，复用队列；不自动分析/改知识。

## Task 5: 验证和交付

- [x] 现有与新增 Python tests、Node browser/renderer tests、JS syntax、diff check。
- [x] 一篇真实 PDF 单篇下载与离线阅读、真实资料公式/图表、笔记批注重启恢复及空环境备份还原。
- [x] 固定 8766 安全重启前检查没有活跃任务；检查实际桌面/手机/明暗与对照截图。
- [x] 更新 DESIGN/使用说明/测试说明，记录未实现边界，不 commit/push。

## 执行记录

- 2026-12-02：用户确认方案，开始实现；HEAD 7dbf3c5，全部既有改动保留。


### 验证记录（2026-12-02）

- 全量 `python3 -m pytest tests -q`：117 passed，6 subtests passed。
- Node 六组：renderer、PDF、现有工作台、阅读集成、主题、旧学习样例，最终全量 27 passed；新增阅读覆盖保存竞态、保存期间编辑后切换文章再返回提交、换文档上传、AI 选区范围、PDF 页码刷新和源码变更后人工确认。
- 最后 PDF 工具栏/手机目录/书桌列宽调整后，全量 Node 再次通过；修正旧浏览器测试刷新时误用旧页面的等待条件。JS 语法、Python 编译、`git diff --check` 通过。
- Pi³ 真实 arXiv v3 从显式来源单篇获取成功，8,208,110 字节、17 页，SHA-256 `3391e1f931803de70868b1639e75ae97931708ddd360279a83777a846deec5cc`。`pdftotext` 与 PDF 元数据确认题名和 v3；真实服务 Chrome 渲染 17 页并读取第一页 128 个文本节点，未出现失败资源/未处理异常。
- 真实库备份 `.frontierlab/backups/b4bddfc90bea412a93246976c14f18b3.zip`，恢复到独立空目录后 112 篇索引、Pi³ PDF hash/字节及可用状态一致。临时库测试另覆盖批注/回复持久与附件一同还原。
- 8766 服务更新前确认无活跃任务；保持用户级 systemd 常驻。实际截图保存在忽略目录 `.frontierlab/reading-verification/`。
- 最终真实页面复核覆盖 1920px 深色对照、1440px 浅色原稿/分析/书桌、390px 手机分析；手机目录默认关闭，阅读页面无横向或外层纵向溢出。无脚本异常、HTTP 错误或 CSP 错误；切离 PDF 时两次未完成的文件流由浏览器明确取消。
- 独立审查发现的 AI 锚点邻近文字、保存期间新输入、上传换文档、回复新草稿、附件/页码深链接与源码变更重定位已修复并有回归。
- HEAD 保持 `7dbf3c5`，未 stage、commit、push；用户验收后的提交另行操作。

### 交付边界

- 批注保存/导出为应用数据，不写回 PDF；扫描件区域批注可用，无 OCR。双栏文本提取顺序取决于原稿。
- AI 明确提交后进入现有队列，线程关联任务；结果查看/审查在 Agent 中心，不自动回写批注或知识。未为本轮 UI 验证调用真实模型。
- 每份 PDF 20 MiB、原稿预算 1 GiB；下载限定六个官方域名。其他来源可手动上传，下载失败可重试。没有批量下载112篇。
- 本轮未实现跨 PDF/分析自动精确对齐、自由手绘、多用户协作或 PPTX 到 PDF 转换；原 PPTX 继续保留并提供提取文字/下载。

### 字号、模型配置与对比设计补充（2026-12-02）

- 阅读滑块改为中文字号和磅数下拉选择，默认四号 14 磅；旧像素值保留为对应磅数原设置，手机不再额外缩小。回归覆盖字号计算、刷新保持及旧设置兼容。
- 模型预设为 `gpt-6.3-astra`、`gpt-6-astra`、`gpt-6.1-sol`、`gpt-5.6-sol`、`gpt-6.2-sol`，默认使用 `gpt-6.3-astra`，推理强度默认 `ultra`、可选 `xhigh`；保留缓存及自定义输入、显式 CLI 继承和入队配置冻结。预设不依赖过期模型缓存。
- 当前提供方、Codex CLI 0.172.0 的四模型乘两档强度共八次最小隔离调用全部通过，exit 0 且返回有效结构化响应。记录位于忽略目录 `.frontierlab/reading-verification/model-smoke-2026-12-02.json`。只能证明请求可调用，不能证明提供方内部模型映射、实际推理档位或长任务质量；未修改宿主 CLI 配置。
- 字号/配置改动后 Python 全量 118 passed、6 subtests passed，Node 六组 28 passed；随后新增只读设计路由，服务器六项测试通过。实际 Chrome 验证字号、刷新、模型列表、默认强度、看板四视图/证据链接/演示按钮、1440/1920/768/390/375px 及明暗/系统主题，无页面横向溢出、资源错误、脚本异常或 CSP 错误；看板没有写请求。截图与 JSON 位于 `.frontierlab/reading-verification/`。
- 对比看板仅产出[设计](../specs/2026-12-02-comparison-dashboard-design.md)和[交互样例](../../../.planning/sketches/004-comparison-dashboard/README.md)，在固定 8766 的 `/designs/comparison/` 只读展示。正式集合、写回和 AI 审查功能等待用户确认后实施。
- 当前正式论文资产 112 篇，已下载一篇 Pi³ PDF，7.83 MiB。按每篇 3/8/15 MiB 的假设，总量分别约 0.33/0.88/1.64 GiB，仅容量情景估算；未测量全部远端 PDF，也未批量下载。现有原稿预算 1 GiB、单文件 20 MiB 未改动。推荐正文/索引/来源进 Git，原稿保存在本地忽略目录并独立备份。
- GitHub 官方文档核实日期为 2026-12-02：[大文件](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)记录普通 Git 的 50 MiB 警告、100 MiB 阻止及仓库 1 GB/5 GB 建议；[仓库限制](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits)另列 `.git` 10 GB 建议及单次 push 2 GB 硬限制；[LFS 计费](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)列个人 Free 的 10 GiB 存储与每计费周期 10 GiB 下载带宽。仓库建议值不等于个人账号全部仓库的固定总配额。
- HEAD 仍为 `7dbf3c5`；未 stage、commit 或 push。

### PDF 本地策略与方向/主题补充（2026-12-02）

- 用户明确原稿下载链接应保留，按需下载到本地，不同步 Git。复用已有 `.frontierlab/` 忽略规则与下载流程；论文模板补充 `pdf_url`，阅读来源面板始终可查看链接并说明本地原稿不进 Git。没有批量下载或删除既有原稿。
- 修复原稿丢失后仅保存在附件记录中的来源不出现在候选列表的问题：恢复已记录来源、按 URL 去重并保留版本。新增回归先证明缺失，再验证重启、重新下载同 hash 保持附件身份。正式论文里的链接仍随 Markdown 管理；手动关联的本地来源不冒充已写入正式论文。
- 方向沿用比较文档多标签，新增待确认的主题层，组织为方向 → 主题 → 比较集合。样例含 11 篇既有方法比较、8 个候选主题、五个主方向与其他关联方向；主题与行业/场景、资料类型分开。分类详细规则见看板设计，未改写任何既有论文/比较 frontmatter。
- Python 相关测试 24 passed；阅读浏览器 17 passed。真实 8766 Chrome 检查 PDF 链接、11 个比较入口、方向与主题联动、跨方向筛选、切集合后四视图及来源、自动主题与 375/390/768/1440/1920px 页面，无 HTTP/脚本/CSP 错误或页面横向溢出；样例没有写请求。原稿下载及缓存恢复在临时测试库验证，未用真实论文发起额外下载。
- 已核实 `git ls-files '*.pdf'` 无跟踪原稿，`git check-ignore .frontierlab/sources/example.pdf` 命中。固定 8766 服务安全重启并健康；HEAD 与暂存区保持不变。
