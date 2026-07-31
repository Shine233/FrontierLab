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
- **仅推理开源**：`open_source: true`，但 `training_open_source` 关闭/占位（`false` / `"\\"` / `n/a` / `unknown`）。
- **训练(部分)开源**：`open_source: true` 且 `training_open_source` 为 `true`/`partial`。

## 步骤
1. 先读 `KB-MEMORY.md`。
2. 生成/刷新总表：`python3 scripts/scan_open_source.py` → 写 `indices/open-source.md`（三档分桶 + 上次核实日期）。
3. 列出待重审：`python3 scripts/scan_open_source.py --stale`（未开源 + 仅推理 + partial，且 `oss_last_checked` **超过 90 天或缺失**，按陈旧度排序，`never`=从未核实排最前）。要看全部非训练开源论文（含刚核过的）用 `--stale --max-age=all`；改阈值用 `--max-age=<天数>`。
4. **重新 review**（对 --stale 里挑选的篇目，或用户点名的篇目）：
   - **先查文件树，再看 README**：`curl -sS https://api.github.com/repos/<owner>/<repo>/contents` 列顶层文件，能一眼识破只有 README 的空壳仓库（实例：`dtc111111/Reloc-VGGT` 只有 12 字节 README，但有 20 stars，光看渲染页很容易误判为已开源）。配合 `curl -sS https://api.github.com/repos/<owner>/<repo>` 的 `pushed_at` 判断是否还在维护。
   - 再用 WebFetch 看 README/Releases 内容：代码是否已发布、有无 `train*.py`/训练配置、权重（HuggingFace/checkpoint）、数据、license。多版本共用一个仓库时（如 `microsoft/MoGe` 放 MoGe-1/2/3）要**逐版本确认**，README 里的 `(coming soon)` 标记就是判据。
   - 无仓库只有项目页的（如 MAGiSt3R），核 "Code (coming soon)" 字样；注意项目页上的第三方工具链接不算官方实现（D4RT 页面唯一的 GitHub 链接是个 splat viewer）。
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
