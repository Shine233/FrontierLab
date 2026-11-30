---
name: open-source-tracking
description: 扫描仓库已分析论文的开源程度（未开源/仅推理/训练开源），并对未完全开源的重新核实。适用于「哪些论文开源了」「开源状态更新」「这篇现在放代码了吗」。
---

# 开源状态跟踪 SOP

## 何时用
- 想知道仓库里哪些方法未开源、哪些只放了推理、哪些连训练都开源。
- 隔段时间重新核实：曾经未开源的现在放代码了吗（如 MoGe-3 的 v3、MAGiSt3R 的 repo）。

## 分类阶梯（从 frontmatter 推导，不新增必填字段）
- **未开源**：`open_source` 非 true，或无 `code`/`github`。
- **仅推理开源**：`open_source: true`，但 `training_open_source` 关闭/占位（`false` / `n/a` / `unknown`）。
- **训练(部分)开源**：`open_source: true` 且 `training_open_source` 为 `true`/`partial`。

### `training_open_source` 该填哪个值

`scan_open_source.py` 把 `false`/`n/a`/`unknown` 归同一档，所以这个区分**不影响统计口径，只影响读者会不会误判复现障碍**——这正是它值得做对的理由。

| 值 | 含义 | 判据 |
|---|---|---|
| `true` | 本方法的训练实现和配方已发布 | 检查完整树、训练循环、论文命名核心组件及配置；不是只看到继承的 `train.py`。数据/许可缺口另记，不宣称已复现 |
| `partial` | 本方法训练仅部分公开，或在独立官方仓库 | 写明已覆盖阶段和缺失组件；另仓如 LightGlue → `cvg/glue-factory` 需实际核对，不能仅凭 README 链接 |
| `false` | 训练码存在但未发布 —— **真实复现障碍** | 论文确实训练了网络（读正文/摘要确认），但仓库无对应脚本 |
| `n/a` | **方法本身无可学习参数** —— 不适用而非缺失 | 正文明确说不训练（实例：VidMap 2.4「这篇论文没有训练」、MASt3R-SLAM「不训练新网络」），所有神经模块是冻结的现成模型 |
| `unknown` | 证据不足 | 未定位官方仓库或无法确认覆盖范围；不把搜索失败写成已证实全球无实现 |

**⚠️ 辨别 `false` 与 `n/a` 要读论文正文，不能只看仓库有没有 train.py。** 反例对照：MegaSaM 与 MASt3R-SLAM 仓库表现相同（都无自身训练脚本，train 脚本全在 `thirdparty/` 下）但结论相反——MegaSaM 摘要明写 "careful modifications to **training** and inference"，即确实重训了网络只是不发布（`false`）；MASt3R-SLAM 正文明写把 MASt3R 冻结权重当黑盒调用（`n/a`）。同理要警惕**继承来的训练脚本**：WinT3R 只有 `croco/pretrain.py`（继承自 CroCo），本方法自身脚本缺失 → `false` 而非 `true`。

**历史占位 `"\\"` 已于 2026-08-03 全量清零**（10 篇）。若在旧文档里再见到它，按上表重新定性，不要原样沿用——它当年同时被用来表示 `false` 和 `n/a` 两种相反状态。

## 步骤
1. 先读 `KB-MEMORY.md`。
2. 生成/刷新总表：`python3 scripts/scan_open_source.py` → 写 `indices/open-source.md`（三档分桶 + 上次核实日期）。
3. 列出待重审：`python3 scripts/scan_open_source.py --stale`（未开源 + 仅推理 + partial，且 `oss_last_checked` **超过 90 天或缺失**，按陈旧度排序，`never`=从未核实排最前）。要看全部非训练开源论文（含刚核过的）用 `--stale --max-age=all`；改阈值用 `--max-age=<天数>`。
4. **重新 review**（对 --stale 里挑选的篇目，或用户点名的篇目）：
   - **先查文件树，再看 README**：`curl -sS https://api.github.com/repos/<owner>/<repo>/contents` 列顶层文件，能一眼识破只有 README 的空壳仓库（实例：`dtc111111/Reloc-VGGT` 只有 12 字节 README，但有 20 stars，光看渲染页很容易误判为已开源）。配合 `curl -sS https://api.github.com/repos/<owner>/<repo>` 的 `pushed_at` 判断是否还在维护。
   - 再用 WebFetch 看 README/Releases 内容：代码是否已发布、有无 `train*.py`/训练配置、权重（HuggingFace/checkpoint）、数据、license。多版本共用一个仓库时（如 `microsoft/MoGe` 放 MoGe-1/2/3）要**逐版本确认**，README 里的 `(coming soon)` 标记就是判据。
   - 无仓库只有项目页的（如 MAGiSt3R），核 "Code (coming soon)" 字样；注意项目页上的第三方工具链接不算官方实现（D4RT 页面唯一的 GitHub 链接是个 splat viewer）。
   - **要下「零开源」结论必须走四路核法**（单查 arXiv 不足以下这个结论）：(1) arXiv **各版本**的 Comments 字段（v1/v2 都看，作者常在改版时补链接）；(2) HTML 全文里搜 —— 含**脚注、致谢、结论**三处，代码链接经常只出现在这些地方而不在摘要；(3) `curl -sS "https://api.github.com/search/repositories?q=<方法名>"` 看 `total_count`，**`total_count: 0` 才是有力否证**；(4) 猜几个作者/机构的 owner，拉 `raw.githubusercontent.com/<owner>/<repo>/main/README.md` 看是否 404。四路都空才写「零开源」（实例：HD-VGGT 四路核实）。
   - **反向也成立：官方源全无标注就是有力否证，不必悬着标「待核验」。** MUSt3R 的 Highlight 状态就是这样定的——arXiv comments 只有 "Accepted at CVPR 2025"、官方 README bibtex 与 CVF 页面均无 Highlight/Oral 字样，据此定为普通 accept。
   - **`license.spdx_id` 单独看会误导，必须查有没有第二份许可文件。** GitHub API 报的是代码许可，权重可能另有一份更严的：Franca 徽章是 Apache-2.0，但 `LICENSE_MODEL` 是 Research-Only RAIL-AMS **禁止商用**；C-RADIOv4 报 NOASSERTION 实为 NVIDIA Open Model License。反过来 **无 LICENSE ≠ 宽松**——缺失意味着作者保留全部权利，不可再分发，比 CC BY-NC 更严（实例：AMB3R、OmniX、MV-RoMa）。
   - **「代码可跑」与「跑得出论文数字」是两件事，都要记。** VidMap 是 Apache-2.0、无需训练、可直接跑，但 README 自承 "Results differ from the paper due to a newer COLMAP revision, higher loop-closure loss weights"。这类条目比「未开源」更需要标注，否则读者会以为数字可复现。
   - 判断当前档位是否变化（如「未开源」→「仅推理开源」，或「仅推理」→「训练开源」）。
5. **回填 frontmatter**（**无论状态是否变化都要回填 `oss_last_checked`**，这是下次 --stale 排序的唯一依据；「查过了没变」和「没查过」必须可区分）：
   - 更新 `open_source` / `training_open_source` 为核实后的值；
   - 加/更新 `oss_last_checked: YYYY-MM-DD`（本次核实日期，用于下次 --stale 排序）；行尾用 `# ` 注释写一句核实到了什么，下次不用重新推理。
   - 若代码新发布，顺带更新该 paper「## 7. 复现判断」与 `reproduction` 字段（可转 `planned`）。
   - 用 Edit 精确改 frontmatter 行，**别用正则批量脚本**：多篇 frontmatter 的 `training_open_source` 行尾常带 `# 注释`，正则容易匹到正文里的同名字样、静默写回原内容（脚本照样打印成功）。改完必须 `git diff --stat` 确认真落盘。
6. 重跑 `python3 scripts/scan_open_source.py` 刷新总表；用 `--stale --max-age=all | grep <今天日期>` 确认本次核实的篇目确实录进去了（脚本读的是 frontmatter，插错位置不会报错，只会不生效；带阈值的默认视图里刚核过的篇目会被正确地过滤掉，所以核验必须加 `--max-age=all`）。
7. 在 `KB-MEMORY.md`「跟踪基础设施」下记一句本次核实结论：**变了的档位 + 没变的也要留痕**（哪几篇、核到什么、日期），这样下次回答"未开源的现在怎么样了"不必从零查。

## 与其他 skill 的关系
- 发现代码新发布、值得复现 → 转 `repro-plan`。
- 新论文首次入库时的开源状态由 `deep-analysis`/`paper-read` 在 frontmatter 填好，本 skill 只做**存量跟踪与重审**。

## 验收
- `indices/open-source.md` 三档桶数之和 = 论文总数（与 `build_indices` 的篇数一致）。
- 重审过的篇目 `oss_last_checked` 已回填为本次日期。
- 档位变化的篇目，frontmatter 与「复现判断」小节一致。
