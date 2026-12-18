# 个人学习系统实施记录

2026-12-01：用户要求先提交当前改动，再按 v2 方案实现，**实现结果保留未提交，整体效果确认后再提交**。回退点 `7dbf3c5`。本次以 L1/L2 可用闭环为核心，同时接入已有研究技能入口、实践证据和目标视图；不启动未选中的研究/实验，不推送。

## 实施与验证

1. 复用现有解析器，新增本地索引、分组搜索、受管导入；保留现有全部字段和正文。覆盖文本、PDF、PPTX、图片与明确选择的项目文档；缺失提取器明确报状态。
2. 持久 Codex 队列、精确会话续聊、事件、通知、取消/超时/重启；在隔离输入工作目录运行，禁用用户 hooks/MCP/子代理与 shell。验证实际 CLI 能力，不以提示词充当隔离。
3. 不可变候选、行动选择、diff、条目级采纳、hash 冲突、串行可恢复写回。当前用户要求实现不提交，因此网页 Git 提交在本次验收期间禁用。
4. 实现 A 布局的八个页面、主题、真实数据/空状态、导入/任务/对话/审查/备份。旧原型保留。
5. API 与可控假 CLI 回归、现有全量测试、浏览器桌面/移动检查、最小真实 Codex smoke、备份还原校验；记录未验证边界。

## 模块接口（并行任务共同合同）

- `scripts/workspace_common.py`：`WorkspaceError(message, status=400)`；`connect(path)` 返回配置 Row/busy_timeout 的 sqlite3 Connection；`now()`、`digest(bytes|str)`、`atomic_write(path, bytes|str)`、`safe_path(root, relative)`；`FORMAL_DIRS` 为允许知识目录。
- `scripts/workspace_library.py`：`KnowledgeLibrary(root, state_dir)`；`reindex()`、`snapshot()`、`search(q='',scope='formal',kind='',direction='',industry='',concept='',learning_state='')` 返回 dict；`asset(id)` 返回完整单条 dict，`list_imports()` 返回 list；`import_text(title,text,kind='note',source_url='')`、`import_file(name,data:bytes,kind='note')` 返回导入 dict；`preview_project(path,files)`、`import_project(path,files,origin='personal',contribution='')`；`original_path(id)` 返回受管原件 Path；`concepts()`、`capabilities()`、`goals()`、`extractors()`。导入 dict 至少含 `id,title,kind,status,scope,markdown,metadata,duplicate`，正文保存持久；所有资产有 `id,title,kind,scope,path,markdown,metadata`。search 返回 `results,total,groups,engine`，results 有 `excerpt,locator,match_reason`。
- `scripts/workspace_agents.py`：`AgentManager(root,state_dir)`；`start()`、`stop()`、`settings()`、`update_settings(dict)`、`probe()`；`create_task(template,prompt,inputs:list[dict],title='')`、`list_tasks()`、`task(id)`、`chat(id,message)`、`cancel(id)`、`retry(id)`、`events(id,after=0)`、`notifications()`、`read_notifications(ids=None)`；`revision(id,number=None)`；`decide(id,number,decision,item_ids)`；`select_actions(id,number,action_ids)`。所有对象用 dict/list，任务详情含 `revisions,messages,attempts`。配置持久，`commit_enabled` 固定 false，默认全局 2/单模板 1。`runtime.sqlite3` 保存运行数据。CLI 路径只允许本机可信可执行文件，不接受任意 shell 参数。
- 候选 JSON：`summary:str, items:[{id,title,kind,path,content,dependencies:[id],sources:[str]}], actions:[{id,title,template,prompt,input_ids:[str],reason}], uncertainties:[str]`。服务在提交任务时冻结全部允许目标文件 hash（`base_hashes`），候选项在验证后增加 `base_hash`；新文件为 null。revision 包含 `task_id,number,items,actions,summary,uncertainties`，不可变。限制写路径为正式目录中的 Markdown/YAML，不允许脚本/配置/游标/扫描历史写入；扫描报告保留为候选，不推进正式游标。
- `scripts/workspace_publish.py`：`Publisher(root,state_dir)`；`preview(revision,selected:list[str],edits:dict=None)` 返回 `files:[{path,before,after,diff,base_hash}],commit_enabled:false`；`apply(revision,selected,edits=None,operation_id='')` 返回 `operation_id,paths,status`；`recover()`。依赖/路径/现有 hash 校验，串行锁，多文件 journal，幂等；同一路径多个候选禁止歧义；前置变更不覆盖。
- `scripts/workspace_backup.py`：`create_backup(root,state_dir)` 返回 `id,path,manifest`；`restore_backup(archive,target)`，只还原到空新目录，校验 hash 和路径/软链接；SQLite backup API，恢复任务不自动重跑。HTTP 仅返回 id/manifest，不暴露私有路径。
- `scripts/serve_workspace.py`：主线程整合 API、loopback/Origin/token、受限静态与原件、读写接口、后台调度。入口 `python3 scripts/serve_workspace.py --port 8766`；数据位于 `.frontierlab/`，默认忽略 Git。
- `web/`：独立正式页面，沿用 v2 布局与主题；只有此目录静态公开，主题专门映射原有文件。所有 API 路径 `/api/...`，Bootstrap 返回 `snapshot,stats,imports,concepts,capabilities,goals,settings,skills,tasks,notifications,git,extractors`。

## HTTP 接口

GET `/api/bootstrap`、`/api/search?q=&scope=&kind=&direction=&industry=&concept=&learning_state=`、`/api/asset?id=`、`/api/file?id=`、`/api/tasks`、`/api/task?id=`、`/api/events?task_id=&after=`、`/api/notifications`、`/api/backup?id=`。

POST `/api/tasks` `{template,prompt,input_ids,title}`；`/api/tasks/chat` `{task_id,message}`；`/api/tasks/cancel|retry` `{task_id}`；`/api/notifications/read` `{ids?}`；`/api/settings`；`/api/probe`；`/api/reindex`；`/api/import/text` `{title,text,kind,source_url?}`；`/api/import/file` `{name,data:base64,kind}`；`/api/import/project/preview` `{path,files}`；`/api/import/project` `{path,files,origin,contribution}`；`/api/actions` `{task_id,revision,action_ids}`；`/api/review/preview|apply` `{task_id,revision,selected,edits,operation_id}`；`/api/review/decision` `{task_id,revision,decision,item_ids}`；`/api/backup`。

JSON 错误 `{error:str}`；bootstrap 提供 `csrf_token`，所有 POST 必须同源 + `X-FrontierLab-Token`；前端不使用任意文件路径作为读取 API。原件通过资产 id 查受管文件。GET JSON 也检查 host/origin，防止私有内容跨站读。

## 进展

- [x] 回退点提交；46 Python + 4 Node 测试通过。
- [x] 本地资料与索引：当前 112 篇论文、143 条正式资料、86 个知识小节；保留显式锚点与未知元数据字段。
- [x] Agent 与候选运行数据：持久轮次/尝试/会话、事件和通知；全局/模板限流；真实 CLI 两轮候选 smoke 通过。
- [x] 可恢复审查写回与备份：条目采纳、hash 冲突、幂等及交换后 SIGKILL 恢复；实际库 576 个文件 ZIP 下载并还原，143 条正式资料一致。
- [x] 真实网页/API 集成：八页、统一搜索、导入/项目范围预览、任务/对话/行动/提醒/审查、逐模板设置、能力/目标/实验候选、谱系/时间轴。
- [x] 验证与用户可访问入口：`http://127.0.0.1:8766`；新增实现未提交、未暂存、未推送，等待用户确认整体效果。

## 本轮验证证据

- `python3 -m pytest tests -q`：94 passed、6 subtests passed。覆盖混合输入、真实 PDF 提取、PPTX 页码/备注与限额、重复/路径校验、队列与会话、取消/超时/重启、同状态目录独占、过期候选、冲突/恢复和备份。
- `node --test tests/test_preview_theme.cjs tests/test_learning_sketch.cjs tests/test_workspace_browser.cjs`：5 passed、无 skip。独立 HTTP 库验证导入→原文审查→保存→刷新检索、通知、三主题既有规则、四宽度八页、谱系节点/基础锚点导航、模板设置持久化、备份下载，Git index 未创建。
- Python 编译、JS 语法、Ruff F 检查与 `git diff --check` 通过。
- 本机 Codex 0.172.0 在 bwrap 下完成新会话结构化输出和准确 UUID 续聊；真实 AgentManager 生成两版候选、两条通知，来源均为明确选中临时资料，未写正式文件。最后增加的禁用宿主技能配置另做真实调用通过。
- 当前真实库 HTTP 备份下载并恢复到独立空目录：576 个文件、336,156,525 字节 ZIP，SQLite quick_check 正常，143 条正式资产可重建，私有认证/CLI 状态未包含。备份是数据快照，不含 Git 历史。
- 检查点始终为 `7dbf3c5`；原论文/learning/对比/报告/复现/indices/资产没有内容改动，新增服务和 UI 保留工作区状态。

## 未覆盖与后续

- 最终视觉和完整用户工作流由用户验收；未自行导入尚未明确选择的真实课程/项目目录。
- 图片原件可保留；当前缺 Tesseract，真实 OCR 未验证；旧 `.ppt` 需转换为 `.pptx`。受管导入累计上限当前为 100 MB。
- 公式和 Mermaid 暂时显示源码；谱系图单次最多 40 条方法边。行业矩阵根据人工记录关联证据，尚未验证真实行业研究质量。
- 当前 8 个研究 skill 均可创建候选任务；完整前沿扫描渠道覆盖、自动更新扫描窗口/游标尚未验收，因此扫描先形成报告候选，不推进正式历史。
- 未运行用户实验/项目代码，计划、作者报告和本地实测分开。真实 Codex smoke 只验证接口与状态，不代表论文分析结论质量。
- 外部编辑器与发布器不共享文件事务；冲突保留 inode 并提示人工核对，已打开旧 inode 的进程可继续写保留版本。备份与正式写回遵循运行说明中的边界。

## 2026-12-02：研究待办、模型配置与会话交接

- 新增 `reports/research-backlog.yaml`，记录 2 项一手分析、2 项效果评估和 11 组比较缺口，保留来源路径与行号；已有分析自动排除。历史 33 篇（包括曾剩余的 28 篇）已完成。扫描历史去重为 457 个 ID，其中 106 个已有论文条目，351 个尚未独立建档；候选池与优先缺口有重叠，不能相加或全部视作承诺 TODO。旧扫描报告仅用于补题名，未重新核实其前沿或奖项结论。
- 首页增加待办入口，探索页增加分组清单及默认折叠的历史候选池；点击创建任务只预填，不启动研究。设置增加模型候选、自定义 ID、推理强度和模板覆盖；缓存不是账号可用性保证。每轮入队冻结实际模型和强度，任务可查看该轮配置。
- 保持每任务独立且默认保留的 Codex 会话，续聊原 UUID，每轮进程结束释放槽位。新任务可显式选择最多 5 个完成任务摘要，保留版本、审查状态、时间、hash、截断和不确定项；行动子任务继承父摘要。摘要不是正式知识，完整资料仍需明确选择。未实现自动检索、摘要刷新或会话归档删除。
- 接口补充：bootstrap 返回 `research_backlog` 与 `model_catalog`；POST `/api/tasks` 支持 `context_task_ids`；任务详情返回冻结交接上下文及各轮/尝试配置。旧数据库自动增加 context 字段。
- 最新全量验证：`python3 -m pytest tests -q` 为 106 passed、6 subtests passed；三个 Node 测试文件合计 5 passed、0 skipped。针对工作台的 Ruff F 检查、编译、JS 语法与 `git diff --check` 通过。全仓 Ruff 样式检查仍有既有 E 类问题，未做无关格式改动。
- 已确认真实库无活动任务后重启 `http://127.0.0.1:8766`，bootstrap 验证 112 篇论文、15 个优先条目、351 个历史候选和 0 个任务。真实 Chrome 在 1440/390 宽度检查并查看首页、待办、历史候选、任务预填及模型设置截图，无页面横向溢出或浏览器异常；没有创建真实模型任务。
- 检查点仍为 `7dbf3c5`，新增实现保持未暂存、未提交、未推送。原有正式研究内容没有修改；本轮新增的研究内容文件仅为待办 YAML。未做新的论文效果评估、模型账号可用性测试或实验，私有 Codex 会话仍排除在备份之外。

## 2026-12-02：固定地址与常驻服务修复

- 复现原故障：8766 无监听进程，HTTP 连接被拒绝；原启动没有常驻托管。地址保持 `http://127.0.0.1:8766`，不改端口绕过问题。
- 在本机 `~/.config/systemd/user/frontierlab.service` 安装用户级服务，使用当前 Python、Node/Codex 路径与 CODEX_HOME，独立于工具会话；已启用默认启动及用户 linger，异常退出自动恢复。未修改应用运行代码或开放非 loopback 访问。
- `systemd-analyze --user verify` 通过；独立后续命令验证 unit enabled、active、用户 linger=yes。首页和全部静态资源 HTTP 正常，bootstrap 返回 112 篇论文、0 个任务。确认无实际任务后模拟主进程异常退出，NRestarts 从 0 增至 1，新 PID 在相同地址恢复，运行 cgroup 归属于用户服务。
- README 和本地说明改为固定服务入口，记录状态、启动、重启、停止、日志命令及跨电脑 SSH 转发。当前无法连接用户浏览器，因此只确认服务所在机器的 HTTP 可达；未验证另一台电脑的转发链路，也未重启整台机器测试开机启动。未提交。
