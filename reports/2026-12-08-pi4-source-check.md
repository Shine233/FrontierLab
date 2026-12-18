# Pi4 官方来源核查（2026-12-08）

对应分析：[2026-pi4](../papers/3d-reconstruction/2026-pi4.md)。本报告记录原文／固定源码证据、并行独立复核与整合复核结果，以及尚未验证的研究缺口。静态文献和源码检查不等于模型实验复现。

## 1. 来源与固定版本

| 对象 | 当次确认 |
|---|---|
| 标题 | π⁴: A Foundation Model for 4D Scene Geometry and Motion |
| arXiv | `2611.23144v1`；版本历史仅列 v1 |
| 首次提交 | 2026-11-17 17:59:52 UTC，和 `citation_date=2026/11/17` 一致 |
| 作者 | Yifan Wang、Weiguang Zhao、Ni Yang、Haoyu Guo、Junting Dong、Weinan Zhang、Chunhua Shen |
| 机构 | Shanghai Artificial Intelligence Laboratory、Shanghai Jiao Tong University、Zhejiang University |
| venue | 当次所核官方源未见会议接收声明，记 arXiv |
| GitHub revision | `b9f771f02c5d643523773a95c733e7ea2ba6c171`，2026-12-07T06:55:21Z |
| 远端 refs | `git ls-remote --heads --tags https://github.com/yyfz/Pi4.git` 当次仅返回该 SHA 的 `refs/heads/main`，未见 tag |
| 包版本 | `pyproject.toml` 为 `0.1.0`；与论文 v1 分开记录 |

使用的外部来源仅限 [arXiv 摘要/版本页](https://arxiv.org/abs/2611.23144)、[完整 v1](https://arxiv.org/html/2611.23144v1)、[官方项目页](https://yyfz.github.io/pi4/) 和 [yyfz/Pi4 固定源码树](https://github.com/yyfz/Pi4/tree/b9f771f02c5d643523773a95c733e7ea2ba6c171)。Pi3 前文是本库背景，其历史分支和许可状态没有被包装为本次更新核查结果。

GitHub API 当次返回 403 rate limit；改用只读 `git ls-remote`、filtered no-checkout clone 的 `git ls-tree` 和固定 commit 的 raw 文件。未以 API 限流推断代码不存在。临时原文/源码保存在工作区外的 `/tmp/frontierlab-pi4-20261208/`，不属于交付或仓库依赖。

## 2. 核心机制逐项对回

| 分析中的断言 | 官方定位 | 结论／边界 |
|---|---|---|
| 输入无内外参，允许无序图像 | 论文 §3.1、§3.3 | 无参考视图不等于无共同场景坐标系 |
| DINOv3 特征层 11/17 | 论文 §6.3；`encoder.py` 14–18、45–50 行 | 源码索引 `(11,17)`；不擅自换成另一套层编号 |
| 分支内部 loop 权重共享 | 论文 §3.2；`decoder.py` 19–55、72–103 行 | 几何与运动解码器独立参数；推理固定 16/8 轮 |
| 几何条件化运动 | 论文 §3.2、§6.5 | Spatial AdaLN；论文训练时停止几何梯度，公开 forward 全程 inference mode |
| ray/log-depth 表达与三轮精化 | 论文 Eqs.2–3；`refiner.py` 143–169 行 | 保留 ray，只更新 log-depth；稀疏坐标含像素行列及 log-depth bins |
| 相机是 camera-to-world | 论文 Eq.4；`pi4.py` 153–173 行 | `m*(R@P+t)`，平移与点一起缩放 |
| 三维轨迹由二维对应提升 | 论文 Eq.5；`pi4.py` 153–173 行 | `grid_sample`、`align_corners=False`；图外结果 NaN；visibility 单独报告 |
| query-independent mask | 论文 §3.4；官方 docs Outputs | 序列级移动物体语义，暂停也可为正；当前 API 只有传 query 才计算并返回 |
| 梯度归一化 | 论文 Eq.11 | 只在相机平移分母停止点范数梯度，不 detach 相机预测；不同于 ROE 对齐尺度与 metric scale |
| loss 与数据 recipe | 论文 §3.5、§4、§6 | 披露不等于已发布训练实现；缺精确逐阶段完整配置 |
| 训练规模 | 论文 §4.6 | 64 A800，几何约 300k updates，运动另约 100k；没有总训练 GPU 小时 |

固定代码链接：[pi4.py](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/pi4/models/pi4.py)、[encoder.py](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/pi4/models/encoder.py)、[decoder.py](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/pi4/models/decoder.py)、[refiner.py](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/pi4/models/refiner.py)。

## 3. 数字与协议核对

| 官方定位 | 关键数字 | 应保留的限定 |
|---|---|---|
| Table 2 四组汇总 | Pi3/Pi3X/Pi4 综合名次 3.85/3.10/3.00 | 先 panel 内指标名次平均，再四组等权；不是平均误差，未给显著性 |
| Table 2 参数 | Pi3 959M、Pi3X 992M、Pi4 geometry 343M；完整 Pi4 约 0.5B | loaded params 含冻结模块；完整构造器不等于 geometry-only benchmark 口径 |
| Table 2 深度 | Sintel 视频 AbsRel 0.211/0.189/0.160；KITTI 0.037/0.034/0.036 | 视频整序列 scale-and-shift；单目另为逐帧 median scale |
| Table 2 轨迹 | Sintel ATE 0.0733/0.1255/0.0318；TUM 0.0142/0.0107/0.0127 | 不是每项都随代次单调改善；未凭空补完整 gauge alignment 实现 |
| Table 2 重建 | DTU Pi4 accuracy 1.0452mm、completeness 1.7915mm | Pi4 accuracy 最好不等于 completeness 全表最好；DA3 completeness 1.6118mm |
| Table 2 独立尺度 | Pi3X/Pi4 均值 16.92%/20.11% | 点云半径相对误差，无尺度拟合、无 ICP，三数据集等权，不进入几何总名次 |
| Table 3 长序列 | 六条 Oxford Spires，361–800 帧；Pi4 ATE 0.7337m、CD 1.1573m | 单次完整组 forward；OOM 方法没有完整六路线均值 |
| Table 4 单视图 | Pi4 2D AJ 72.43，CoWTracker+VGGT-Ω 72.42；Pi4 3D AJ 47.68，ARROW 48.61 | 3D 用 GT 可见点尺度/平移对齐；0.01pp 不构成显著性证据 |
| Table 4 GameRealm Long | 45×256 帧 clip；Track4World 37/45 | 其它方法 45/45，不能把缺覆盖 Average 排名；游戏/源序列分层平均 |
| Table 4 多视图 | 58 scene–rig case，4 cameras×24 timesteps | 3D 对齐后 median rescale，Kubric 单位近似；Pi4 3D AJ 33.70，ARROW 41.84 |
| Table 5 mask | Pi4/GMOS/GMOS-S J&F 85.04/87.48/82.65 | baseline 来自 GMOS 论文舍入值，不是本次作者统一重跑 |
| §6 消融 | 条件运动 EPE 少 7.17px／大基线少 8.10px | 像素绝对变化；其它 loss 百分比属于开发配置，不是最终 benchmark 增益 |
| §6.9 refiner | 零/随机条件 XYZ L1 增加 8.77%/7.47% | 结构变顺滑与位置变准是两件事 |

独立尺度分项：Pi3X/Pi4 在 7-Scenes 为 5.41/11.05%，ETH3D 为 26.98/24.83%，NRGBD 为 18.37/24.44%。均值分别为 16.92/20.11%。

官方 [inference.md 固定版本](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/docs/inference.md) 的资源表是仓库维护者测量，未冒充本地数据：A800 80GB、512×288、stride 1、跟踪开启、25 帧 warm-up、时间排除加载/导出、进程显存每 0.25 秒采样。25/50/75/150 帧分别为 4.1/8.6/14.1/48.7 秒和 4.13/5.22/7.26/12.03 GiB；750 帧为 223.7 秒、33.99 GiB（allocator expandable_segments），同次 PyTorch allocated 为 27.61 GiB；默认 allocator 的进程峰值另为 50.24 GiB。没有本次同硬件 Pi3/Pi3X/Pi4 速度比较。

## 4. 开源、权重、数据和许可

- `git ls-tree -r --name-only HEAD` 检查全部 **73 个 tracked 文件**，其中 22 个 Python 文件；另外核对远端仅 main refs。完整 tree 覆盖模型、I/O、example、viewer、HF demo 与许可目录，不是只看 README。
- `pi4/models/` 包含 encoder、geometry/motion decoder、heads、sparse refiner；`example.py`、`viewer/serve.py`、导出和托管 demo 公开。未见完整训练 loop、optimizer/loss 实现、训练 configs、训练数据处理与 Tables 2–5 重跑入口。
- 因此 frontmatter 记 `open_source: true`、`training_open_source: false`、`reproduction: none`。论文有 recipe 不记 partial training code；这是源码发布分类，不是 OSI 审核结论。
- 官方 README 明确链接 `yyfz233/Pi4` 与 `model.safetensors`，官方 loader 使用 strict state-dict 加载。但本次没有请求 HF 的对象、元数据或权重文件；只确认官方入口与实现，不确认远端字节/hash或模型可实际加载。
- README 链接 GameRealm，论文给 native geometry/tracks 与 mixture；未越出本次允许来源去核 GameRealm 外站数据包、许可、splits。Funes/Sketchfab 场景资产清洗、视频伪标签、完整数据快照也未见对应公开链路。不能据链接写“全量数据已开放”。
- [LICENSE](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/LICENSE) 与 [LICENSE_MODEL](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/LICENSE_MODEL) 均明确 CC BY-NC 4.0；[NOTICE](https://github.com/yyfz/Pi4/blob/b9f771f02c5d643523773a95c733e7ea2ba6c171/NOTICE) 明示第三方保留上游条款，尤其 CoWTracker 的 FAIR Noncommercial Research License。
- arXiv rights 链接声明论文 CC BY 4.0，和代码/权重 CC BY-NC 区分。8 张图来自原文 Figure 1/3/4/5/6/7/10/11，保留标题、编号与图中第三方场景说明；[sources.json](../assets/3d-reconstruction/2026-pi4/sources.json) 包含 URL、尺寸、字节和 SHA-256。

## 5. 尚未验证的研究缺口

1. 未安装模型环境、下载模型/权重或训练数据，未导入模型、跑 CUDA、测 benchmark；静态源码检查无法证明本机端到端推理成功。
2. 完整训练超参、训练数据发布闭环、GT 对齐 scorer、baseline 精确预处理及测试集去重仍有缺口；Pi3/Pi3X 历史分支与许可未重新审计。
3. 实际权重加载、训练数据取得与许可、精确 split 和实验方差尚未验证。文献／源码分析完成不代表这些实验和发布缺口已解决。

## 6. 本地文档检查

本次已运行的最小文档验证：

- `python3 scripts/fix_inline_math.py papers/3d-reconstruction/2026-pi4.md --write`；再次调用同一修复逻辑对比，残余变动为 **0**。
- 使用仓库原有 `lib_frontmatter.parse_paper` 解析成功；4 个 prerequisites 通过 `lib_basics.validate`；`supersedes: [2026-pi3]` 唯一定位已有文件。
- 对两份 Markdown 的本地相对链接及指定 anchor 作存在性检查，**20 个本地目标通过**；8 个图片引用全部解析到本任务目录。
- 8 张图片均用 Pillow 完整解码，尺寸、字节数和 SHA-256 与 `sources.json` 一致；另已目视检查架构图和全部图片 contact sheet，图像内容与图注角色相符。
- 公式检查直接使用磁盘源码与实际 Markdown-it／KaTeX renderer；解析成功本身不作为下标语义正确的依据。行内下标修正与渲染结果见 §9。
- 从原始 arXiv HTML 的 Table 2 结构化单元格重新提取参数、四组及综合名次、Pi3/Pi3X/Pi4 视频深度、ATE、DTU/NRGBD 和尺度行；与正文逐项回对。Table 3 的 Pi4 整行与派生 15.3%/47.2%/24.1% 变化亦复核通过。
- 两份新增 Markdown 的行尾空格和末尾换行通过；限定路径 `git diff --check` 无输出。新增文件的空白还另行直接检查，避免仅靠 Git 对未跟踪文件的 diff。

静态文档验证的临时日志位于上述 `/tmp/` 目录，正式交付文件保留论据与图源。共享比较与索引已完成集成，见 §8；未启动模型或 GPU。

## 7. 独立复核结果（2026-12-08）

**核查口径**：2026-12-08 的并行独立复核直接读取 Pi4 正文，重新取得一手原文及固定 revision `b9f771f02c5d643523773a95c733e7ea2ba6c171` 的 8 个代码文件；与 `/tmp/frontierlab-pi4-20261208/` 中原始核查材料逐字节一致。整合复核将结论与原文、源码定位和最终文档对回，记录结果与证据边界；未运行模型。

- **复核结论**：正文核心公式、度量尺度源码、主要数值和许可均未发现实质性错误。核查对象为上述论文版本与固定代码，不代表对后续上游更新的审计。
- **继续保留的限制**：完整 loss／训练实现、全套 scorer／精确 split／实验方差、实际权重加载和训练数据可得性／许可尚未验证；8 个文件字节一致不等于完整训练或 benchmark 链路可复现。
- **实验状态**：独立静态审查未改变 `reproduction: none`。本仓未安装模型、下载 PDF／权重、运行训练或 GPU 推理；所有性能数字仍为论文作者或官方维护者报告，本地 GPU 效果与资源实测继续待办。

## 8. 共享研究文档与索引集成（2026-12-08）

- [既有比较 §3.14](../comparisons/3d-reconstruction/visual-geometry-foundation-models.md) 新增 Pi4 作者 Table 2 同协议比较，保留原有 143 行表格内容，区分独立尺度与对齐后几何指标，并明确非流式与许可边界。
- [KB-MEMORY](../KB-MEMORY.md) 更新分析完成／GPU 实测未做的事实与未完成意图；[research-backlog](research-backlog.yaml) 的 `pi4-effect` 保持 `kind: evaluation`，`paper_ids: [2026-pi4]`，以证据链接说明本地验证仍待办。
- 实际执行 `python3 scripts/fix_inline_math.py <file> --write`，其中 `<file>` 依次为 `comparisons/3d-reconstruction/visual-geometry-foundation-models.md`、`KB-MEMORY.md`、`reports/2026-12-08-pi4-source-check.md`；再不带 `--write` 复查这三份及 Pi4 正文，均为 `changed lines: 0`，exit 0。之后按 §9 修正正文行内下标与过时交接措辞，assets 未改。
- 随后依次执行 `python3 scripts/build_indices.py`（exit 0：**113 篇论文、3 篇基础文档**）与 `python3 scripts/scan_open_source.py`（exit 0：**未开源 34／仅推理 22／训练含部分 57**）。后者从 frontmatter 生成分类，不代表重新在线审计了所有上游仓库。
- 生成差异涉及 `indices/{directions,methods,open-source,papers,prerequisites,timeline}.md` 六份：新增 Pi4 条目、方法族、前置知识反向引用及相应计数；`comparisons.md`、`landmarks.md` 无内容差异。四份半自动索引的手工区均完整保留。
- YAML／本地链接／前置知识与公式格式检查通过。未下载 PDF／权重或执行 GPU 实验，文档集成不改变模型实测状态。

## 9. 行内数学修正与语义渲染验证（2026-12-08）

- 将同行多个含下标的行内公式拆为独立 Markdown 行／条目，恢复数学下标所需的裸 `_`；展示公式保持原样。再次运行 `fix_inline_math.py` 检查，残余为 `changed lines: 0`。
- 执行 `POST /api/reindex` 后，真实内置浏览器重载 Pi4 阅读页：**58 个 KaTeX 节点、0 parse errors、0 转义下标**，所有 annotation 的 `escapedSubscripts=[]`。
- 截图确认 B 的 frame／cross 下标及 r、P 的 i 下标正常显示；主题保持跟随系统。该检查同时核对实际下标显示，不以解析成功代替数学语义验证。
