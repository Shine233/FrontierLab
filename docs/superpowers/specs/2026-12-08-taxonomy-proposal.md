# 分类草案与人工审查候选

2026-12-08。此文与词表均为待确认草案。

## 范围与状态

分类模块、HTTP API、统一搜索及网页交互均已接入；本轮改动不 stage、commit 或 push。
沿用 `runtime.sqlite3`、`AgentManager.create_manual_revision` 与 Publisher 的人工审查、
依赖选择和文件 hash 冲突保护，不建立第二套发布渠道。

`knowledge/taxonomy-proposal.yaml` 的名称、别名和主题归属均未确认；它只包含词表，
不包含全库归类清单。`knowledge/taxonomy.yaml` 是正式词表，结构同草案。
保存草案、查看建议、生成任务均不写正式词表或资料，只有人工保存所选候选才生效。
行业、资料类型、原有 `direction` / `topic` 与未知字段保留。主题可以关联多个方向，
也可以暂不关联方向；主题 ID 与知识点 ID 各自独立。

## API 与持久化

```python
TaxonomyStore(library, agents)
snapshot() -> {"revision": int, "draft": catalog, "approved": catalog | None}
save_draft(catalog, expected_revision) -> snapshot
suggestions(asset_id=None) -> list[dict]
create_review(assignments, expected_revision, include_catalog=True) -> complete_manual_task
read_approved_catalog(root) -> catalog | None
```

`snapshot.draft` 直接是 `{directions: [...], topics: [...]}`，没有额外 `catalog` 层。
`taxonomy_draft` 表复用任务库的 `runtime.sqlite3`，初始版本为 0；每次成功保存递增。
已有正式词表优先作为初始草案，否则读取当前库的 proposal，再回退到模块随附 proposal。
默认词表只提供名称，不向临时库复制论文或编造不存在的代表资料。
草案在重启后保留；`approved` 每次从正式文件读取。缺失正式词表返回 `None`；
存在但非法的 YAML、重复字段、未知方向、软链接或超出边界的文件明确报错，不静默降级。

保存采用文件锁和 SQLite 写事务；陈旧的非负整数版本返回 `WorkspaceError(status=409)`。
缺少版本或类型不正确返回 400。创建审查同样检查草案版本。

词表恰有 `directions` 与 `topics` 两项。方向恰有 `id/name/aliases`；主题另有
`direction_ids`。ID 是 1–64 位小写字母、数字、`_` 或 `-`，首位为字母或数字。
方向最多 128 个、主题最多 512 个；名称和单个别名最多 120 字符，别名最多 32 个。
同组 ID、名称和别名不重复，名称/别名按大小写折叠检查；不接受空值、前后空白、
控制字符或非列表引用。主题关联方向必须存在。词表序列化大小上限 256 KiB。

## 建议的证据与限制

每条建议包含 `asset_id/title/path/scope/kind/status`、
`direction_ids/topic_ids/concept_ids/reasons/uncertainties` 和 `needs_import_review`。
建议来自当前显式分类字段、旧有方向字段或目录、标题术语、Markdown 链接与
`prerequisites` / 已有知识点引用。英文短词有边界匹配，不扫描正文比较对象来猜主旨。
知识点仅解析实际引用与链接，不用常见小标题推断关联；方法名不作为主题同义词。
理由区分显式字段、链接与术语；未知 ID 和无法解析引用进入不确定性说明。
没有支持证据时返回空分类，不凭资料类型或行业补全方向。

`concept_ids` 只使用 `library.concepts()` 当前返回的稳定 ID，例如
`learning/basics-3d-geometry.md#bundle-adjustment`。旧的
`basics-3d-geometry#bundle-adjustment` 仅在实际存在该知识点时解析，绝不发明理论条目。
词表中的 `bundle-adjustment` 是主题，不能直接用作知识点 ID。
名称、别名或链接出现只能说明可能关联，不能认定为资料主旨或已经人工确认。

收件箱建议保持原始 `asset_id/title/path`，`status='needs_import_review'`，
`needs_import_review=true`。即使尚未重建索引，新导入项也能列出。
UI 可据此禁用归类选择/调整，用“先审查原文入库”复用 import-review。
后端拒绝把收件箱原件当正式归类候选；归档线索不进入全量建议列表。

## 明确选择与审查

`assignments` 最多 100 条，每项恰有 `asset_id/direction_ids/topic_ids/concept_ids`。
所有引用必须存在，资料和目标文件不重复。只接收已有正式目录中的 `.md`，
拒绝收件箱、模板、YAML 记录、目录穿越、软链接及消失的文件。
三组分类字段替换为人工明确提交的选择；未知 frontmatter 字段、原分类字段、正文和
行业字段保留。frontmatter 按 YAML 重排，正文保留原始换行；无 frontmatter 的文档新增头部。
非法、重复或未闭合的 frontmatter 拒绝生成候选，避免静默丢字段。

`include_catalog=True` 生成草案词表候选；仅审查词表时可传 `assignments=[]`。
每个所选资料候选依赖 `taxonomy-catalog`。未选资料不生成候选，也不批量写回。
返回的是完整 `template='manual'`、`status='succeeded'`、`review_status='pending'` 任务，
含任务 `id`、`revisions`、原始输入与文件 hash，不排队启动模型。

`include_catalog=False` 要求已有正式词表，并使用正式词表验证所选 ID。
此时不提议草案变更，但保留内容不变的正式词表依赖候选，以便 Publisher 统一检查其
hash；审查时同样需要选择该依赖，或已经在同一修订中接受它。
没有资料又不包含词表的请求报错。

候选 hash 来自生成候选时实际读到的原始字节，包括尚不存在的正式词表的 `None` hash。
`create_manual_revision` 内部会再次扫描文件，模块先通过既有校验器冻结条目，再在发布锁内
建立空候选任务，以一次事务写入冻结条目和原始 hash。中途崩溃最多留下空审查任务，
不会留下绑定错误 hash 的可写候选，避免“生成期间改文件、稍后扫描却把新 hash 绑定到
旧正文”的覆盖窗口。
之后 Publisher 按已有规则检查选中文件的 hash、依赖、未知元数据字段和本地链接。
同一修订中分次接受依赖的行为沿用 Publisher；已经接受的依赖不会作为选中文件再次校验。

## 少量真实代表资料（均待确认）

以下路径已在当前库核对。表格是讨论样本，没有脚本将它自动批量应用到资料。
旧字段中超出五个方向的标签保留，未在本草案中强制映射。
现有高效训练推理与自监督学习路线继续保留，本次不把全部旧标签重构成新方向。

| 实际资料 | 方向候选 | 主题候选 | 已有依据与待确认处 |
|---|---|---|---|
| `papers/3d-reconstruction/2025-vggt.md` | 三维重建 | 前馈三维重建 | 原有 `direction` 与标题 VGGT；知识点只解析实际 prerequisites |
| `papers/image-matching/2023-lightglue.md` | 图像匹配、视觉重定位、三维重建 | 局部特征匹配 | 原有三个方向与 Local Feature Matching 标题；部署用途不等于行业归属 |
| `papers/vision-foundation-models/2025-dinov3.md` | 视觉基础模型 | 视觉自监督学习 | 原有方向含 self-supervised-learning；主题命名仍待确认 |
| `papers/visual-localization/2025-reloc3r.md` | 视觉重定位、三维重建 | 相对位姿回归 | 原有方向与 Relative Camera Pose Regression 标题 |
| `papers/world-models/2026-x-mind.md` | 世界模型 | 自动驾驶世界模型 | 原有方向与 End-to-End Driving 标题；不能将所有世界模型归为自动驾驶 |
| `learning/image-matching.md` | 图像匹配 | 局部特征匹配 | 显式 direction 与 LightGlue 等既有链接；路线并非只覆盖局部特征 |
| `comparisons/3d-reconstruction/streaming-3d-reconstruction.md` | 三维重建 | 流式三维重建 | 显式方向与 Streaming 3D Reconstruction 标题 |
| `comparisons/world-models/driving-world-model-objectives.md` | 世界模型 | 自动驾驶世界模型 | 显式方向与原有“驾驶世界模型”标题；不同目标的比较保留正文差异 |

## 验证

```sh
python -m pytest tests/test_workspace_taxonomy.py -q
python -m pytest tests/test_workspace_agents.py tests/test_workspace_publish.py tests/test_workspace_library.py tests/test_workspace_server.py -q
```

行为测试覆盖草案保存和重启、双实例乐观冲突、非法词表与边界、bundled 默认词表、
实际资料过滤、建议理由/不确定性/稳定知识点、收件箱原件保护、明确选择、完整 manual task、
Publisher 预览/保存/分次依赖、未知字段和正文保留、文件及词表变更冲突、候选生成期间的 hash 竞态。
全部发布测试仅使用临时库，不向真实库写正式词表或资料。

2026-12-08 验证记录：分类模块 60 项行为测试通过；全量 Python 回归
190 passed、6 subtests passed，全量 Node/浏览器回归 28 passed、0 skipped。
新增与修改 Python 文件的 `ruff --select F,E9` 通过。
浏览器临时库覆盖草案编辑、选中资料调整、候选预览/保存、刷新后的主题筛选、
线索编辑/归档/恢复及显式分析排队，并检查明暗主题和四种屏宽。
真实库的正式词表仍不存在，未对论文进行批量归类。
