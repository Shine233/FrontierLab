---
sketch: 001
name: knowledge-workspace
question: "知识工作台与图谱优先布局，哪种适合作为个人前沿探索入口？"
winner: null
tags: [layout, lineage, library, comparison, timeline, experiments]
---

# FrontierLab 研究工作台界面样例

**可运行设计样例，完整系统尚未实现。**

```bash
cd /Workspace/FrontierLab
python3 scripts/serve_preview.py --port 8765
```

访问 http://127.0.0.1:8765。顶部切换：

- **A · 知识工作台**：浅色、深绿强调、侧栏导航、阅读与方向入口。
- **B · 探索图谱**：深色、顶部导航、谱系优先。

真实数据由 `scripts/export_knowledge_preview.py` 读取现有 frontmatter/正文、专题文档、复现目录和 Git 历史。服务启动时刷新 `data.js`；生成快照不提交，可随时重建。

主要体验：

1. 搜索 VGGT、机构或数据集 → 按方向/开源筛选 → 打开全文。
2. 方法谱系切换中心节点、直接关系/两跳/全量和关系类型 → 点击节点阅读。
3. 论文库勾选 2–6 篇 → 查看元数据对比或已写好的专题报告。
4. 时间轴按发表年份浏览，landmark 单独标记。
5. 实验室查看真实空状态与待复现队列。
6. 写批注/关联 commit/实验说明 → 保存本浏览器 → 在知识笔记或实验室查看 → 导出 JSON。
7. 查看真实 Git 提交和改动文件。

需要确认：视觉方案、内容密度、阅读/谱系/实验的主次，以及完整系统设计是否符合预期。完整提案：[设计文档](../../../docs/superpowers/specs/2026-11-30-frontierlab-workspace-design.md)。

已实现与边界：草稿不写回仓库，不创建 Git commit；没有真实实验结果；公式/Mermaid 显示源码；谱系未解析关系保留缺口；论文与开源信息沿用现有核查日期。完整系统采用正式 Markdown/math/diagram renderer 与编辑写回流程。

截图：`desktop-a.png`、`desktop-b.png`、`mobile-a.png`。由独立临时无界面浏览器生成；用户浏览器连接宿主当前不可用。

## 验证记录（2026-11-30）

- `python3 -m pytest -q`：46 项通过，涵盖原有脚本、快照导出、元数据保留、日期、未解析关系、草稿导出编码，以及只读服务拒绝私有路径/目录列表/越界链接。
- 独立无界面 Chrome 验证：112 篇加载，搜索与跨方向筛选，三篇元数据对比，论文全文/本地配图，节点阅读，真实待办与复核队列，学习文档和专题对比表格，草稿与 commit 保存/刷新保留，时间轴，12 条真实提交，移动导航及页面无整体横向溢出；没有浏览器运行异常。
- 样例生成 117 条已解析谱系关系、11 份专题对比、5 份方向判断、11 份学习文档；复现记录 0。
