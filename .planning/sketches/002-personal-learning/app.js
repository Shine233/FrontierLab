'use strict';

const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const D = window.FRONTIER_DATA;
const badge = (text, kind = '') => `<span class="badge ${kind}">${esc(text)}</span>`;
const demoBadge = () => badge('演示', 'demo');
const sourceURL = path => '../../../' + String(path).split('/').map(encodeURIComponent).join('/');
const oldURL = page => '../001-knowledge-workspace/index.html#' + page;
const names = {home:'学习首页', library:'知识库与搜索', concepts:'知识点与能力', projects:'项目与实验', explore:'探索与行业', agents:'Agent 中心', review:'收件与审查', settings:'设置'};
const icons = {home:'◫',library:'▤',concepts:'⌘',projects:'⌁',explore:'◎',agents:'◇',review:'▧',settings:'⚙'};
const types = {theory:'基础理论与学习笔记',course:'课程与宣讲',paper:'相关论文',external:'开源项目',personal:'个人项目',experiment:'实验与排障',report:'对比与行业观察'};
const shortTypes = {theory:'理论 / 笔记',course:'课程 / PPT',paper:'论文',external:'开源项目',personal:'个人项目',experiment:'实验',report:'报告 / 对比'};
let state = {page:'home', query:'', type:'all', scope:'formal', demos:false, agentView:'board', taskId:null, taskTab:'result', reviewTab:'inbox', reviewVersion:2, reviewStatus:'pending', importMode:'file', paused:false, concurrency:2, templateConcurrency:1, model:'跟随本机配置', network:true, messages:[]};
let noticeTimer;
let restoreFocus;
let nextTask = 5;
// shortcut: new workflows are in-memory demonstrations; replace only after v2 approval.
const tasks = [
  {id:'demo-1',title:'整理束调整课程资料',template:'资料分析',state:'done',review:'pending',stage:'分析完成，等待你选择行动',input:'课程笔记与宣讲片段（演示）',time:'本次演示 · 结果 v2'},
  {id:'demo-2',title:'三维重建方向 · 前沿巡检',template:'frontier-tracking',state:'running',review:'none',stage:'核对一手来源 · 已核 3 条线索',input:'三维重建 · 示例日期窗',time:'运行阶段示意 · 无真实进程'},
  {id:'demo-3',title:'整理图像匹配方法对比',template:'paper-compare',state:'queued',review:'none',stage:'等待可用运行槽位',input:'已有论文分析 · 仅选中方法',time:'排队示意'},
  {id:'demo-4',title:'项目文档关联知识点',template:'项目分析',state:'blocked',review:'none',stage:'待选择项目文档范围',input:'尚未访问任何项目目录',time:'待补充输入'}
];
const notifications = [
  {id:1,title:'课程资料分析完成，待你选择行动',body:'分类、已有知识关联与 3 项行动建议已生成。',task:'demo-1',read:false,target:'actions'},
  {id:2,title:'候选结果 v2 可审查',body:'继续对话后形成的新版本；审查与通知已读分开。',task:'demo-1',version:2,read:false,target:'review'}
];
const sampleAssets = [
  {id:'sample-course',title:'束调整课程 · 从重投影误差到优化',kind:'course',format:'PPTX',path:'',locator:'课程幻灯片 · 第 6 页（示意）',text:'束调整 Bundle Adjustment BA：联合优化相机位姿与三维点，最小化重投影误差。本页及笔记为界面示意，无真实课程原件。',demo:true,scope:'formal'},
  {id:'sample-open',title:'视觉几何开源实现 · BA 模块记录',kind:'external',format:'Repository',path:'',locator:'仓库 / 版本 / src/optim（字段示意）',text:'Bundle Adjustment 束调整 BA：记录可参考的优化模块、实现入口与来源版本；此示例未核实具体开源项目。',demo:true,scope:'formal'},
  {id:'sample-project',title:'我的稀疏重建项目 · 优化与排障',kind:'personal',format:'Project',path:'',locator:'个人贡献 / 代码版本 / 产物（待填写）',text:'束调整 Bundle Adjustment BA：计划关联相机标定、尺度恢复和优化排障。示例未接入个人项目，不构成用户已有能力证据。',demo:true,scope:'formal'},
  {id:'sample-exp',title:'束调整参数验证 · 实验记录结构',kind:'experiment',format:'Markdown',path:'',locator:'数据 / 参数 / 环境 / 指标（待填写）',text:'BA 束调整：实验协议和本地测量分开。当前没有该实验的实测结果；仅演示记录结构。',demo:true,scope:'formal'},
  {id:'sample-inbox',title:'待分析课程笔记 · 束调整',kind:'course',format:'Markdown',path:'',locator:'收件箱 / 导入样例',text:'束调整 Bundle Adjustment BA 课程笔记示例。尚未审查，不能进入默认正式知识检索。',demo:true,scope:'inbox'}
];

const assets = D ? [
  ...D.papers.map(p => ({id:p.id,title:p.short_name || p.title,kind:'paper',format:'Markdown',path:p.path,locator:p.path,text:`${p.title}\n${p.key_idea || ''}\n${p.markdown}`,demo:false,scope:'formal',year:p.year})),
  ...D.documents.map(d => ({id:d.id,title:d.title,kind:d.kind==='learning'?'theory':'report',format:'Markdown',path:d.path,locator:d.path,text:d.markdown,demo:false,scope:'formal'}))
] : [];

function toast(text) {
  $('#toast').textContent = text;
  $('#toast').hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { $('#toast').hidden = true; }, 5000);
}

function showDialog(title, subtitle, body) {
  restoreFocus = document.activeElement;
  $('#modal').innerHTML = `<header class="dialog-head"><div><h2 id="modal-title">${esc(title)}</h2><p>${esc(subtitle)}</p></div><button class="icon-button" data-action="close-modal" aria-label="关闭窗口">×</button></header><div class="dialog-body">${body}</div>`;
  if (!$('#modal').open) $('#modal').showModal();
}

function closeDialog() {
  $('#modal').close();
  restoreFocus?.focus();
}

function head(title, description, actions = '', eyebrow = 'MY LEARNING WORKSPACE') {
  return `<div class="page-head"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p>${description}</p></div><div class="head-actions">${actions}</div></div>`;
}

function demoNotice(text = '此区用于评审交互。任务、对话和审查结果均为演示，刷新后重置；没有后台 AI 进程或知识库写入。') {
  return `<div class="demo-notice">${demoBadge()}　${text}</div>`;
}

function assetRow(a) {
  return `<button class="list-row" data-asset="${esc(a.id)}"><span class="row-icon">${a.kind==='paper'?'P':'↳'}</span><span class="row-body"><span class="row-title">${esc(a.title)}</span><span class="row-meta">${badge(shortTypes[a.kind])}${a.demo?demoBadge():badge('真实快照','green')}<span>${esc(a.year || a.format)}</span></span></span><span class="row-arrow">↗</span></button>`;
}

function home() {
  const docs = assets.filter(a=>a.kind==='theory');
  const running = tasks.filter(t=>t.state==='running').length;
  return `${head('学习、实践，然后连接起来。','把读过的资料变成可解释的知识，把做过的工作留下可回溯的证据。',`<span class="stamp">${esc(D?.as_of || '未加载')} · 本地空间</span>`)}
    <section class="welcome"><div><div class="eyebrow">YOUR KNOWLEDGE, CONNECTED</div><h1>从一个知识点，<br>找到你学过与做过的一切。</h1><p>理论、课程、论文与项目围绕知识点组织，再沿着应用问题，发现值得继续探索的方向。</p><div class="welcome-actions"><button class="button primary" data-action="example-search">体验「束调整 / BA」搜索 ↗</button><button class="button" data-action="import">导入一份资料</button></div></div><div class="orbit" aria-label="资料与实践围绕知识点关联的示意"><span class="orbit-core">知识点</span><span class="orbit-tag">基础理论</span><span class="orbit-tag">课程与论文</span><span class="orbit-tag">开源实现</span><span class="orbit-tag">个人实践</span></div></section>
    <div class="stat-grid"><div class="stat-card"><div class="stat-top">已沉淀论文 ${badge('真实')}</div><span class="stat-value">${D?.papers.length || 0}</span><div class="stat-foot">沿用现有全文与谱系</div></div><div class="stat-card"><div class="stat-top">基础与学习文档 ${badge('真实')}</div><span class="stat-value">${docs.length}</span><div class="stat-foot">可跨资料检索</div></div><div class="stat-card"><div class="stat-top">个人实践证据 ${badge('待接入')}</div><span class="stat-value">0</span><div class="stat-foot">资料收藏不等于已掌握</div></div><div class="stat-card"><div class="stat-top">等待你审查 ${demoBadge()}</div><span class="stat-value">${state.reviewStatus==='pending'?1:0}</span><div class="stat-foot">演示流程 · 非真实任务</div></div></div>
    <div class="section-grid"><section class="panel"><div class="panel-head"><h2>从已有积累继续</h2><button class="text-button" data-page="library">全部资料 →</button></div><p class="panel-note">来自当前知识库，保留原始文档与来源。</p>${docs.filter(a=>/basics-3d|image-matching|world-models/.test(a.path)).slice(0,3).map(assetRow).join('')}</section><section class="panel"><div class="panel-head"><h2>工作台动态</h2>${demoBadge()}</div><button class="list-row" data-action="actions"><span class="row-icon">✓</span><span class="row-body"><span class="row-title">课程分析完成，先选值得做的事</span><span class="row-description">3 项行动建议 · 沉淀概念 / 深读 / 实验计划</span><span class="row-meta">${badge('待选择行动','green')}</span></span><span class="row-arrow">→</span></button><button class="list-row" data-task="demo-2"><span class="row-icon">◇</span><span class="row-body"><span class="row-title">前沿巡检正在核对来源</span><span class="row-description">${running} 个演示运行任务 · 可查看阶段与日志</span></span><span class="row-arrow">→</span></button><button class="list-row" data-page="review"><span class="row-icon">▧</span><span class="row-body"><span class="row-title">候选 v${state.reviewVersion} · ${state.reviewStatus==='pending'?'等待审查':'已记录演示决定'}</span><span class="row-description">看原文、看差异，再选择接收哪些内容</span></span><span class="row-arrow">→</span></button></section></div>
    <section class="panel"><div class="panel-head"><h2>从资料到积累，走完一条路径</h2><small>点击体验</small></div><div class="pipeline"><button data-action="import">01 导入资料</button><span>→</span><button data-task="demo-1">02 AI 分析</button><span>→</span><button data-action="actions">03 选择行动</button><span>→</span><button data-page="review">04 审查结果</button><span>→</span><button data-page="concepts">05 沉淀知识与证据</button></div></section>
    <div class="section-grid"><div class="callout"><h3>下一步，不必再从零开始。</h3><p>把旧项目的贡献、排障与结果关联回来，才能回答“这项知识我在哪用过”。当前未导入个人项目，能力页保留待补证据。</p><button class="text-button" style="margin-top:12px" data-page="projects">查看项目与实践视图 →</button></div><div class="callout"><h3>行业视角 × 知识视角</h3><p>把应用需求与已有证据对齐，区分已经做过、尚待验证，以及需要补课的地方。</p><button class="text-button" style="margin-top:12px" data-page="explore">查看探索与行业视图 →</button></div></div>`;
}

function queryTerms(q) {
  const v=q.trim().toLowerCase();
  if (['ba','束调整','bundle adjustment'].includes(v)) return ['束调整','bundle adjustment'];
  return v ? [v] : [];
}

function visibleAssets() {
  const candidates = [...assets,...(state.demos?sampleAssets:[])].filter(a=>a.scope===state.scope);
  const terms=queryTerms(state.query);
  return candidates.filter(a=>(state.type==='all'||a.kind===state.type) && (!terms.length||terms.some(t=>(a.title+' '+a.text).toLowerCase().includes(t))));
}

function snippet(a) {
  const text=a.text.replace(/[#*`>|]/g,'').replace(/\s+/g,' ');
  const terms=queryTerms(state.query);
  const positions=terms.map(t=>text.toLowerCase().indexOf(t)).filter(i=>i>=0);
  const start=positions.length?Math.max(0,Math.min(...positions)-45):0;
  return (start?'…':'')+text.slice(start,start+190)+(text.length>start+190?'…':'');
}

function library() {
  const results=visibleAssets();
  const allInScope=[...assets,...(state.demos?sampleAssets:[])].filter(a=>a.scope===state.scope);
  const groups=Object.keys(types).filter(k=>results.some(a=>a.kind===k));
  return `${head(state.query?`搜索「${esc(state.query)}」`:'你的知识，放在一起。','按知识点跨资料检索；命中片段、来源位置、资料类型和审查范围都可见。',`<button class="button" data-action="example-search">BA 跨类型示例</button>`,'KNOWLEDGE LIBRARY')}
    <div class="search-controls"><div><label class="check-label">搜索范围 <select id="search-scope"><option value="formal" ${state.scope==='formal'?'selected':''}>正式知识库</option><option value="inbox" ${state.scope==='inbox'?'selected':''}>收件箱 · 未审查</option></select></label></div><label class="check-label"><input id="include-demos" type="checkbox" ${state.demos?'checked':''}>包含演示资料（课程、项目与实验）</label></div>
    ${state.demos?demoNotice('真实条目与演示资料逐项标识。演示项目未接入代码，不能作为个人能力或实验成果。'):''}
    <div class="filters"><button class="chip ${state.type==='all'?'active':''}" data-type="all">全部 <span>${allInScope.length}</span></button>${Object.entries(shortTypes).map(([k,v])=>`<button class="chip ${state.type===k?'active':''}" data-type="${k}">${v}<span>${allInScope.filter(a=>a.kind===k).length}</span></button>`).join('')}</div>
    <div class="search-layout"><div><div class="section-title" style="margin-top:0"><small>${results.length} 条结果${state.scope==='inbox'?' · 未审查，不属于正式知识':''}</small><small>${['ba','束调整','bundle adjustment'].includes(state.query.toLowerCase())?'别名关联：束调整 / Bundle Adjustment / BA':'标题与正文匹配'}</small></div>${groups.map(k=>`<section class="result-group"><h2 class="group-title">${types[k]} ${badge(results.filter(a=>a.kind===k).length+' 条')}</h2><div class="panel">${results.filter(a=>a.kind===k).slice(0,state.query?10:4).map(a=>`<article class="result"><div class="result-head"><button class="result-title" data-asset="${esc(a.id)}">${esc(a.title)}</button>${a.demo?demoBadge():badge('真实快照','green')}</div><p class="result-snippet">${esc(snippet(a))}</p><div class="row-meta">${badge(shortTypes[k])}${badge(a.format)}${a.scope==='inbox'?badge('未审查'):''}<span>${state.query?'命中：正文 / 名称 / 别名':'来自当前索引'}</span></div><div class="source-line" style="margin-top:8px">↳ ${esc(a.locator)}</div></article>`).join('')}</div>${results.filter(a=>a.kind===k).length>(state.query?10:4)?'<small>样例显示本组部分结果；输入知识点缩小范围。</small>':''}</section>`).join('') || `<div class="panel empty"><div class="empty-symbol">⌕</div><h3>这个范围还没有匹配资料</h3><p>可以换个知识点、切换资料类型，或打开演示资料体验课程与项目结果。正式知识和未审查资料分开检索。</p><button class="button" data-action="example-search">查看 BA 跨类型示例</button></div>`}</div><aside class="panel sticky-card"><div class="panel-head"><h2>围绕知识点连接</h2></div><div class="panel-body"><div class="knowledge-name">束调整</div><div class="knowledge-alias">Bundle Adjustment / BA</div><p class="row-description">理论解释、方法应用、参考实现和个人实践是不同证据。把它们放在同一知识点下，仍然保留各自来源。</p><div class="section-title"><h3>我的能力证据</h3></div>${badge('暂无已导入实践证据')}<p class="row-description">暂无证据不等于不会；需要实际项目贡献或实验记录支持。</p><button class="button" style="margin-top:18px" data-page="concepts">打开知识点详情 →</button></div></aside></div>`;
}

function concepts() {
  const baDoc=assets.find(a=>a.path==='learning/basics-3d-geometry.md');
  return `${head('知识点，以及你的实践证据。','从知识分类看前置与关联，从实际产物看能解释、能实现、能排障、能评测。',`<button class="button" data-action="example-search">查找关联资料 ↗</button>`,'CONCEPTS & CAPABILITIES')}
    <div class="section-grid"><section class="panel"><div class="panel-head"><h2>三维几何 · 知识关系</h2>${badge('关联布局示意')}</div><div class="concept-map"><button class="concept-node" data-asset="${esc(baDoc?.id || '')}"><h3>相机模型与投影</h3><small>前置知识 →</small></button><button class="concept-node" data-asset="${esc(baDoc?.id || '')}"><h3>三角化</h3><small>提供三维点初值 →</small></button><button class="concept-node focus" data-action="example-search"><h3>束调整 / BA</h3><small>连接理论、论文与实践</small></button></div><div class="panel-body"><p class="row-description">节点仅示意组织方式，尚未迁移为正式知识点图谱。定义正文继续复用已有基础文档。</p><div class="section-title"><h3>已有理论来源</h3>${badge('真实快照','green')}</div>${baDoc?assetRow(baDoc):''}</div></section><section class="panel"><div class="panel-head"><h2>束调整 · 我的证据</h2></div><div class="panel-body"><div class="knowledge-name">暂无实践记录</div><p class="row-description">当前没有接入个人项目或实测记录。不会根据收藏论文数自动推断掌握程度。</p><dl class="settings-list"><dt>能解释</dt><dd>待自评 / 待补证据</dd><dt>能实现</dt><dd>待关联个人贡献</dd><dt>能排障</dt><dd>待关联问题与修复记录</dd><dt>能评测</dt><dd>待关联协议与真实结果</dd></dl><button class="button" data-page="projects">接入项目与实验 →</button></div></section></div>
    <div class="section-title"><h2>下一步行动</h2>${demoBadge()}</div><div class="three-grid"><div class="skill-card"><span class="eyebrow">UNDERSTAND</span><h3>补齐一个知识点</h3><p>从资料中识别值得沉淀的概念，检查现有正文，避免重复写一份。</p><button class="text-button" data-action="actions">查看 AI 行动建议 →</button></div><div class="skill-card"><span class="eyebrow">APPLY</span><h3>找回一次实际应用</h3><p>选择项目文档范围，记录你的职责、代码版本、问题与产物。</p><button class="text-button" data-action="import-project">查看项目接入 →</button></div><div class="skill-card"><span class="eyebrow">VERIFY</span><h3>验证一个未知问题</h3><p>先确定数据、指标与资源，再选择是否执行；计划不计为成果。</p><button class="text-button" data-action="skill" data-skill="repro-plan">建立复现计划 →</button></div></div>`;
}

function projects() {
  return `${head('让做过的工作，留下可复用的证据。','项目贡献、实验结果与排障过程都能关联到知识点；外部实现与个人实现分别呈现。',`<button class="button primary" data-action="import-project">＋ 接入项目记录</button>`,'PROJECTS & EXPERIMENTS')}
    <section class="panel empty"><div class="empty-symbol">⌁</div><h3>还没有接入你的个人项目</h3><p>选择目录与文档范围后，只读记录代码版本、你的职责和实际产物。原型不会扫描其他工作区，也不会运行项目代码。</p><button class="button" data-action="project-example">查看一条项目记录的结构</button></section>
    <div class="section-grid"><section class="panel"><div class="panel-head"><h2>真实实验记录</h2>${badge((D?.experiments.length || 0)+' 条')}</div><div class="empty"><h3>暂无本地实测结果</h3><p>论文作者的指标、实验计划和本地测量分开保存。现有复现计划可以作为开始。</p><a class="button" href="${oldURL('experiments')}">查看现有复现规划 ↗</a></div></section><section class="panel"><div class="panel-head"><h2>一份实践证据应回答</h2></div><div class="panel-body"><dl class="settings-list"><dt>做了什么</dt><dd>个人职责 / 实现范围</dd><dt>在哪里做</dt><dd>项目 / commit / 文件</dd><dt>如何验证</dt><dd>环境 / 数据 / 配置 / 指标</dd><dt>得到什么</dt><dd>结果 / 失败 / 限制 / 产物</dd><dt>可以复用到哪</dt><dd>关联知识点与适用条件</dd></dl></div></section></div>`;
}

const skills = [
  ['frontier-tracking','前沿巡检','按方向与日期窗发现新进展，输出来源、差分线索与后续建议。'],
  ['deep-analysis','深读一篇论文','核对架构、原理、公式与效果，保留一手来源和不确定项。'],
  ['paper-compare','横向比较','选择方法与比较问题；相同协议的结果才直接对比。'],
  ['open-source-tracking','核查开源变化','复核推理、训练、权重与许可范围，生成待审查更新。'],
  ['concept-note','沉淀知识点','复用已有基础文档，提出值得落盘的定义和前置知识。'],
  ['repro-plan','建立复现计划','根据数据与硬件约束，列出步骤、资源与验收标准。']
];

function explore() {
  return `${head('探索新方向，知道下一步为什么做。','研究能力保留在这里，再增加行业应用与个人学习缺口的观察维度。',`<a class="button" href="${oldURL('lineage')}">现有论文谱系 ↗</a>`,'EXPLORE & INDUSTRY')}
    <div class="section-title" style="margin-top:0"><h2>研究技能入口</h2>${badge('按钮交互演示')}</div><div class="three-grid">${skills.map(([id,title,desc])=>`<article class="skill-card"><div class="skill-name">${id}</div><h3>${title}</h3><p>${desc}</p><button class="button small" data-action="skill" data-skill="${id}">配置任务 →</button></article>`).join('')}</div>
    <div class="section-grid"><section class="panel"><div class="panel-head"><h2>行业应用 × 个人证据</h2>${badge('结构示意')}</div><div class="panel-body"><p class="row-description">先选应用目标，再核对需求、已有证据与缺口。当前未建立行业能力评估，不生成未经核实的趋势结论。</p></div><div class="table-scroll"><table class="task-table"><thead><tr><th>观察维度</th><th>系统应呈现</th><th>当前状态</th></tr></thead><tbody><tr><td>目标场景</td><td>你想解决的问题</td><td>待选择</td></tr><tr><td>所需知识 / 能力</td><td>有来源与日期的要求</td><td>待分析</td></tr><tr><td>个人证据</td><td>项目贡献与实测产物</td><td>待接入</td></tr><tr><td>学习缺口</td><td>缺什么证据、如何补齐</td><td>待审查</td></tr></tbody></table></div></section><section class="panel"><div class="panel-head"><h2>保留现有研究视图</h2></div>${[['lineage','方法谱系','向前追溯与后续发展'],['compare','同方向与跨方向对比','问题、假设、指标与适用条件'],['timeline','发展时间轴','按年份查看研究演进'],['activity','Git 历史','真实文档变更与提交']].map(([p,t,d])=>`<a class="list-row" href="${oldURL(p)}"><span class="row-body"><span class="row-title">${t}</span><span class="row-description">${d} · 打开已有原型</span></span><span class="row-arrow">↗</span></a>`).join('')}</section></div>`;
}

const executionLabels = {queued:'排队中',running:'运行中',done:'执行完成',blocked:'待输入',cancelled:'已取消'};
const reviewLabels = {none:'暂无结果',pending:'待审查',partial:'部分采纳',accepted:'已采纳',rejected:'已拒绝',deferred:'已延后'};

function taskCard(t) {
  return `<button class="task-card" data-task="${t.id}"><div class="task-indicator"><span class="status-dot"></span>${executionLabels[t.state]} ${demoBadge()}</div><h3>${esc(t.title)}</h3><p>${esc(t.stage)}</p><div class="row-meta">${badge(t.template)}${t.review!=='none'?badge(reviewLabels[t.review],'green'):''}</div><div class="task-foot">${esc(t.time)}</div></button>`;
}

function agents() {
  if (state.taskId) return taskDetail();
  const running=tasks.filter(t=>t.state==='running').length;
  return `${head('任务有来处，结果有去处。','分析、巡检与对话共享队列。执行状态与结果审查分别记录。',`<button class="button" data-page="settings">Agent 配置</button><button class="button primary" data-action="skill" data-skill="frontier-tracking">＋ 新建任务</button>`,'AGENT CENTER')}
    ${demoNotice()}<div class="run-summary"><span class="task-indicator"><span class="status-dot"></span>运行 ${running} / ${state.concurrency}</span><span>排队 ${tasks.filter(t=>t.state==='queued').length}</span><span>待输入 ${tasks.filter(t=>t.state==='blocked').length}</span><span>待审查 ${tasks.filter(t=>t.review==='pending').length}</span><span class="spacer"></span><button class="text-button" data-action="pause">${state.paused?'恢复派发':'暂停派发'}</button><button class="text-button" data-action="concurrency">并发设置</button></div>
    <div class="tabs"><button class="${state.agentView==='board'?'active':''}" data-agent-view="board">看板</button><button class="${state.agentView==='list'?'active':''}" data-agent-view="list">任务列表</button></div>
    ${state.paused?'<div class="demo-notice">派发已暂停（演示）；正在运行的任务不受影响。</div>':''}
    ${state.agentView==='board'?`<div class="board">${[['queued','等待执行'],['running','执行中'],['done','结果与审查'],['blocked','需要关注']].map(([status,title])=>`<section class="board-column"><h2 class="column-title">${title}<span>${tasks.filter(t=>t.state===status||(status==='blocked'&&t.state==='cancelled')).length}</span></h2>${tasks.filter(t=>t.state===status||(status==='blocked'&&t.state==='cancelled')).map(taskCard).join('')||'<p class="task-empty">当前没有演示任务</p>'}</section>`).join('')}</div>`:`<div class="panel table-scroll"><table class="task-table"><thead><tr><th>任务</th><th>执行状态</th><th>审查状态</th><th>当前阶段</th></tr></thead><tbody>${tasks.map(t=>`<tr><td><button data-task="${t.id}">${esc(t.title)}</button><div class="row-meta">${demoBadge()} ${esc(t.template)}</div></td><td>${executionLabels[t.state]}</td><td>${reviewLabels[t.review]}</td><td>${esc(t.stage)}</td></tr>`).join('')}</tbody></table></div>`}
    <div class="callout" style="margin-top:21px"><h3>对话也是任务的一部分</h3><p>每轮对话绑定资料与结果版本，占用同一并发额度。网页刷新不应丢失运行记录；本样例只演示界面，不启动真实进程。</p></div>`;
}

function taskDetail() {
  const t=tasks.find(t=>t.id===state.taskId);
  if(!t) { state.taskId=null; return agents(); }
  const running=t.state==='running';
  return `${head(esc(t.title),`${esc(t.template)} · ${esc(t.id)} · 配置与输入快照`, `<button class="button" data-action="back-tasks">← 全部任务</button>`,'TASK DETAIL')}
    ${demoNotice()}<div class="run-summary">${badge(executionLabels[t.state],running?'green':'')}${badge('审查：'+reviewLabels[t.review])}<span>${esc(t.stage)}</span><span class="spacer"></span>${['queued','running'].includes(t.state)?`<button class="text-button" data-action="cancel-task" data-id="${t.id}">取消演示任务</button>`:''}${running?`<button class="button small" data-action="finish-task" data-id="${t.id}">演示完成并提醒</button>`:''}</div>
    <div class="tabs">${[['result','结果与建议'],['chat','继续对话'],['events','阶段与日志'],['config','输入与配置']].map(([key,title])=>`<button class="${state.taskTab===key?'active':''}" data-task-tab="${key}">${title}</button>`).join('')}</div>
    <div class="task-detail-grid"><section class="panel"><div class="panel-head"><h2>${{result:'本轮产物',chat:'任务对话',events:'可确认的运行事件',config:'本轮配置快照'}[state.taskTab]}</h2>${demoBadge()}</div><div class="panel-body">${taskBody(t)}</div></section><aside class="panel"><div class="panel-head"><h2>上下文与去向</h2></div><div class="panel-body"><dl class="settings-list"><dt>输入</dt><dd>${esc(t.input)}</dd><dt>模型</dt><dd>${esc(t.model || '本机配置（尚未连接）')}</dd><dt>会话</dt><dd>任务专属 · 演示占位</dd><dt>结果版本</dt><dd>${t.id==='demo-1'?'v'+state.reviewVersion:'待产出'}</dd><dt>正式入库</dt><dd>未写入；须单独审查</dd></dl><button class="button" data-page="review">进入收件与审查 →</button></div></aside></div>`;
}

function taskBody(t) {
  if(state.taskTab==='chat') return `<div class="chat-context">绑定：${esc(t.input)} · ${t.id==='demo-1'?'候选 v'+state.reviewVersion:'当前任务'} · 不自动附带整个知识库</div><div class="chat-message"><small>AI · 示例回复</small>已整理资料主题和已有知识关联。建议先补齐一个概念，再判断是否值得做实验；每条建议都可单独选择。</div>${state.messages.filter(m=>m.task===t.id).map(m=>`<div class="chat-message user"><small>你 · ${m.queued?'等待本轮结束':'已记录演示消息'}</small>${esc(m.text)}</div>${!m.queued?'<div class="chat-message"><small>AI · 演示回复</small>已演示生成新的候选版本。原审查选择已清空，请重新比较和审查；这里没有调用模型。</div>':''}`).join('')}<form class="chat-form" id="chat-form"><label class="field">继续要求修改<textarea name="message" required maxlength="2000" placeholder="例如：只保留有来源的结论，把定义补到已有基础小节…"></textarea></label><small>${t.state==='running'?'当前运行中，消息先进入待发送队列，不模拟即时插话。':'发送仅演示续聊和新版本，不调用 Codex。'}</small><div class="form-actions"><button class="button primary" type="submit">${t.state==='running'?'加入待发送队列（演示）':'发送并演示新版结果'}</button></div></form>`;
  if(state.taskTab==='events') return `<p class="row-description" style="margin-bottom:15px">展示阶段、时间和已确认计数，不按模型运行时长伪造百分比。</p>${[['00:00','任务进入队列，冻结输入与配置'],['00:01','领取运行槽位，建立本轮记录'],['00:03','读取已选资料快照'],['00:08',t.state==='running'?'核对来源 · 已核 3 条线索（示意）':'结构与引用校验完成（示意）'],['—',t.state==='done'?'结果已生成，等待行动选择 / 审查':'尚未结束，保留最后活动']].map(([time,text])=>`<div class="event-row"><time>${time}</time><span>${text}</span></div>`).join('')}`;
  if(state.taskTab==='config') return `<dl class="settings-list"><dt>CLI</dt><dd>Codex CLI（原型未调用）</dd><dt>模板</dt><dd>${esc(t.template)}</dd><dt>资料范围</dt><dd>${esc(t.input)}</dd><dt>写入范围</dt><dd>候选产物；正式库由审查后写回</dd><dt>联网</dt><dd>按模板配置</dd><dt>同会话并发</dt><dd>1 轮</dd><dt>历史尝试</dt><dd>示例 1 次；真实版本需持久记录</dd></dl>`;
  if(t.state==='done') return `<div class="chat-context">${badge('执行完成','green')}　${badge('结果尚需审查')}　${t.id==='demo-1'?'候选 v'+state.reviewVersion:'候选示例'}</div><h3>分析结论与下一步</h3><p class="row-description">资料主要围绕束调整的目标、输入与适用边界。已有基础文档可复用；以下建议尚未自动执行。</p><div class="source-note">来源：课程第 6 页 / 已有基础文档（演示关联，非真实分析）</div><div class="form-actions" style="justify-content:flex-start"><button class="button primary" data-action="actions">选择值得做的行动</button><button class="button" data-page="review">审查候选内容</button></div>`;
  return `<div class="empty"><div class="empty-symbol">◇</div><h3>${executionLabels[t.state]}</h3><p>${esc(t.stage)}。尚无可审查产物。查看阶段日志，或在对话中补充要求。</p><button class="button" data-task-tab="events">查看阶段与日志</button></div>`;
}

function review() {
  return `${head('先看建议，再决定留下什么。','行动选择决定做哪些事；结果审查决定哪些内容进入正式知识库。',`<button class="button" data-action="import">＋ 导入资料</button>`,'INBOX & REVIEW')}
    ${demoNotice()}<div class="tabs"><button class="${state.reviewTab==='inbox'?'active':''}" data-review-tab="inbox">收件箱</button><button class="${state.reviewTab==='actions'?'active':''}" data-review-tab="actions">① 选择行动</button><button class="${state.reviewTab==='candidate'?'active':''}" data-review-tab="candidate">② 审查结果 ${state.reviewVersion? 'v'+state.reviewVersion:''}</button></div>
    ${state.reviewTab==='inbox'?`<div class="section-grid"><section class="panel"><div class="panel-head"><h2>新资料</h2>${demoBadge()}</div>${sampleAssets.filter(a=>a.scope==='inbox').map(assetRow).join('')}<div class="panel-body"><div class="form-actions" style="justify-content:flex-start"><button class="button primary" data-action="actions">查看分析建议 →</button><button class="button" data-action="inbox-search">在收件箱检索</button></div></div></section><div class="callout"><h3>导入不等于已经采纳</h3><p>原件进入收件箱后即可检索；AI 生成候选分类与建议。你选择后续行动，结果审查后才进入默认正式知识库。</p></div></div>`:state.reviewTab==='actions'?actionsMarkup(false):candidateMarkup()}`;
}

const actions = [
  ['concept','补充束调整概念小节','已有基础正文可复用，适合补来源和适用条件。','候选 Markdown 小节 + 引用','无需运行实验'],
  ['paper','关联并深读相关论文','核实课程所述方法与论文中的假设和边界。','论文分析 + 关联建议','需要联网核对一手来源'],
  ['experiment','建立 BA 参数验证计划','先明确验证问题、输入和指标，再判断是否投入实验。','实验计划，不含实测结果','运行前另选数据与资源']
];

function actionsMarkup(inDialog) {
  return `<form id="actions-form"><section class="panel"><div class="panel-head"><h2>哪些值得继续？</h2>${demoBadge()}</div><p class="panel-note">来自课程资料基础分析 · 建议 v${state.reviewVersion}。勾选仅创建演示任务，不自动写知识库。</p>${actions.map(([id,title,why,output,resource],i)=>`<label class="candidate"><input type="checkbox" name="action" value="${id}" ${i===0?'checked':''}><div><h3>${title}</h3><p>为什么：${why}</p><p>预期产物：${output}</p><div class="row-meta">${badge(resource)}${badge('工作量待估')}</div></div></label>`).join('')}</section><div class="form-actions"><button class="button" type="button" data-review-tab="candidate">先看候选内容</button><button class="button primary" type="submit">为选中行动创建演示任务</button></div>${inDialog?'':'<p class="row-description" style="margin-top:12px">接受行动建议与接受分析结果是两个独立决定。未选行动不会执行，实验计划不代表实验完成。</p>'}</form>`;
}

function candidateMarkup() {
  return `<div class="run-summary">${badge('来源：课程资料（演示）')}${badge('候选 v'+state.reviewVersion,'green')}${badge('审查：'+reviewLabels[state.reviewStatus])}<span class="spacer"></span><button class="text-button" data-action="review-chat">继续对话修改 →</button></div><form id="review-form"><div class="review-layout"><section class="panel"><div class="panel-head"><h2>原件与证据位置</h2>${demoBadge()}</div><div class="panel-body"><small>课程幻灯片 · 第 6 页 · 页面结构示意</small><div class="slide"><div class="eyebrow">GEOMETRY / LECTURE EXAMPLE</div><h3>Bundle Adjustment</h3><div class="slide-formula">min Σ ‖ π(Tᵢ, Xⱼ) − xᵢⱼ ‖²</div><small>联合优化位姿与三维点 · 公式仅用于界面示意</small></div><div class="source-note">本样例没有真实课程原件。正式版在此显示实际页图、原文片段与定位，供人工逐项核对。</div><h3>拟关联已有正文</h3><p class="source-line" style="margin-top:9px">learning/basics-3d-geometry.md</p><p class="row-description">已有概念正文继续复用；这里不创建第二份重复定义。</p></div></section><section class="panel"><div class="panel-head"><h2>候选变更</h2><small>选中项才会被接收</small></div><label class="candidate"><input type="checkbox" name="item" value="classification" checked><div><h3>接受资料类型与知识关联</h3><p>课程笔记 → 三维几何 → 束调整；补原件位置。</p><div class="diff"><span class="added">+ type: course-note\n+ concepts: [bundle-adjustment]\n+ source_locator: 第 6 页（演示）</span></div></div></label><div class="candidate"><input type="checkbox" name="item" value="concept" checked aria-label="接受概念补充"><div><h3>补充已有基础小节</h3><p>可以先编辑候选内容，再选择保存。</p><label class="sr-only" for="candidate-text">候选概念正文</label><textarea class="review-textarea" id="candidate-text" name="text" maxlength="3000">束调整联合优化相机参数与三维点。适用边界、初始化与验证条件应结合来源说明。（演示文案）</textarea><div class="row-meta">${badge('来源：第 6 页')}${badge('需核对引用')}</div></div></div><label class="candidate"><input type="checkbox" name="item" value="plan"><div><h3>保存实验计划建议</h3><p>只保存“建议验证什么”，不会运行实验或形成能力证明。</p><div class="row-meta">${badge('无实测结果')}</div></div></label></section></div><div class="review-toolbar"><small>拟影响：资产记录 / 基础文档 / 关联元数据<br>操作只改变此样例状态，不写文件或创建 commit。</small><div><button class="button" type="button" data-action="defer-review">延后</button><button class="button" type="button" data-action="reject-review">拒绝</button><button class="button primary" type="submit">演示保存选中项</button><button class="button" type="submit" name="commit" value="yes">演示保存并提交</button></div></div></form>`;
}

function settings() {
  return `${head('配置 Agent，边界保持清楚。','首期通过本机 Codex CLI 接入；模板是任务配置，运行实例才对应进程。',`<button class="button" data-page="agents">返回任务看板</button>`,'SETTINGS')}
    ${demoNotice('表单只改变本次样例配置。没有读取凭据、连接 Codex 或更改主机设置。')}<div class="settings-grid"><form class="panel" id="settings-form"><div class="panel-head"><h2>Codex 与任务配置</h2>${badge('尚未连接')}</div><div class="panel-body"><label class="field">CLI 提供方<input value="Codex CLI · 通过主机已有登录" readonly><small>正式版检查版本与连接状态，不在页面读取或保存认证文件。</small></label><div class="two-fields"><label class="field">全局最大并发<input type="number" name="concurrency" min="1" max="6" value="${state.concurrency}" required></label><label class="field">单模板最大并发<input type="number" name="templateConcurrency" min="1" max="6" value="${state.templateConcurrency}" required></label></div><label class="field">默认模型<select name="model">${['跟随本机配置','实施时读取可用模型'].map(v=>`<option ${state.model===v?'selected':''}>${v}</option>`).join('')}</select><small>不在设计样例中猜测可用型号。</small></label><label class="field">任务模板<select name="template"><option>资料分析</option>${skills.map(s=>`<option>${s[0]}</option>`).join('')}</select></label><label class="field">资料范围<input value="仅用户选中的资料快照" readonly></label><label class="check-label"><input type="checkbox" name="network" ${state.network?'checked':''}>模板允许联网核对来源</label><div class="form-actions"><button class="button" type="button" data-action="connection">连接检查说明</button><button class="button primary" type="submit">保存演示配置</button></div></div></form><aside><section class="panel"><div class="panel-head"><h2>运行约定</h2></div><div class="panel-body"><dl class="settings-list"><dt>共享队列</dt><dd>分析、聊天、巡检统一计数</dd><dt>同一会话</dt><dd>每次一轮，绑定准确 session</dd><dt>正式写入</dt><dd>人工审查后由宿主写回</dd><dt>任务取消</dt><dd>确认进程退出后再释放槽位</dd><dt>配置变化</dt><dd>只影响后续任务</dd></dl></div></section><div class="callout" style="margin-top:17px"><h3>本地 CLI 不等于本地模型</h3><p>真实接入时，选定资料会发送至登录配置所用的模型服务。任务启动前应清楚展示资料范围。</p></div><section class="panel" style="margin-top:17px"><div class="panel-head"><h2>存储与备份</h2></div><div class="panel-body"><p class="row-description">正式知识文件、原件、任务 / 对话 / 候选一起备份；搜索索引可重建。此样例尚无备份实现。</p></div></section></aside></div>`;
}

function render() {
  const pages={home,library,concepts,projects,explore,agents,review,settings};
  $('#navigation').innerHTML=Object.entries(names).map(([id,title])=>`<button class="nav-link ${state.page===id?'active':''}" ${state.page===id?'aria-current="page"':''} data-page="${id}"><span class="nav-icon" aria-hidden="true">${icons[id]}</span>${title}${id==='review'?`<span class="nav-badge">${state.reviewStatus==='pending'?1:0}</span>`:''}${id==='agents'?`<span class="nav-badge">${tasks.filter(t=>t.state==='running').length}</span>`:''}</button>`).join('');
  $('#breadcrumb').textContent=names[state.page];
  $('#content').innerHTML=pages[state.page]();
  $('#notification-count').textContent=notifications.filter(n=>!n.read).length;
  $('#snapshot-label').textContent=D?`${D.papers.length} 篇论文 · ${D.as_of} 快照`:'快照未加载';
  $('#search').value=state.query;
  const params=new URLSearchParams({page:state.page});
  if(state.query) params.set('q',state.query);
  if(state.demos) params.set('demo','1');
  if(state.scope!=='formal') params.set('scope',state.scope);
  if(state.type!=='all') params.set('type',state.type);
  if(state.page==='review') params.set('tab',state.reviewTab);
  history.replaceState(null,'','#'+params.toString());
}

function go(page) {
  if(!Object.hasOwn(names,page)) return;
  state.page=page;
  if(page==='agents') state.taskId=null;
  $('#sidebar').classList.remove('open');
  $('#menu-button').setAttribute('aria-expanded','false');
  render();
  window.scrollTo(0,0);
}

function showAsset(id) {
  const a=[...assets,...sampleAssets].find(a=>a.id===id);
  if(!a) return;
  showDialog(a.title, a.demo?'演示资料；不代表知识库已有内容或个人实践。':'来自当前知识库的真实快照，只读展示。', `<div class="row-meta" style="margin-bottom:17px">${badge(shortTypes[a.kind])}${badge(a.format)}${a.demo?demoBadge():badge('真实快照','green')}</div><p class="source-line">${esc(a.locator)}</p><pre class="source-preview" style="margin-top:16px">${esc(a.text.slice(0,6500))}${a.text.length>6500?'\n…（预览节选）':''}</pre><div class="form-actions">${a.path?`<a class="button" target="_blank" rel="noopener" href="${sourceURL(a.path)}">打开原始 Markdown ↗</a>`:''}<button class="button primary" data-action="asset-chat" data-id="${esc(id)}">围绕此资料对话（演示）</button></div>`);
}

function showNotifications() {
  showDialog('提醒与待办', '通知已读与结果是否采纳分开；全部为演示事件。', `<div class="form-actions" style="margin:0 0 15px"><button class="text-button" data-action="read-all">全部标为已读</button></div>${notifications.slice().reverse().map(n=>`<article class="notification-item ${n.read?'read':''}"><span class="status-dot" style="margin-top:8px;color:var(--accent)"></span><div class="row-body"><h3>${esc(n.title)} ${demoBadge()}</h3><p>${esc(n.body)}</p><button class="button small" data-notification="${n.id}">${n.target==='review'?'打开该版本审查':'查看任务与行动'}</button></div>${badge(n.read?'已读':'未读')}</article>`).join('')}`);
}

function showImport(mode='file') {
  state.importMode=mode;
  showDialog('导入一份新资料','原型只记录演示内容；文件选择仅显示名称，不读取、上传或扫描项目。', `<div class="tabs">${[['file','文件 / 图片'],['text','文本 / 文章'],['project','本地项目']].map(([id,title])=>`<button class="${mode===id?'active':''}" data-import-mode="${id}">${title}</button>`).join('')}</div><form id="import-form">${mode==='file'?`<label class="upload-box">资料先进入收件箱，保留原件和来源位置<br><small>正式版支持 PDF、PPTX、图片、Markdown</small><br><input type="file" name="file" aria-label="选择文件（仅显示名称）" accept=".pdf,.pptx,.ppt,.png,.jpg,.jpeg,.md,.txt"><br><small>也可直接用示例继续，不需选择真实文件。</small></label>`:mode==='text'?`<label class="field">资料标题<input name="title" placeholder="例如：课程笔记 · 束调整" maxlength="200"></label><label class="field">文本或文章片段<textarea name="text" rows="5" maxlength="10000" placeholder="仅作本次样例，不会发送给模型"></textarea></label>`:`<label class="field">项目范围（只作界面输入）<input name="path" placeholder="选择的项目目录或文档路径" maxlength="500"><small>此原型不访问这个路径。</small></label><div class="callout"><h3>范围先明确，项目只读接入</h3><p>正式版先显示将读取的文档、源码和排除项，记录 commit / 工作区状态；不复制权重数据、不运行项目代码。</p></div>`}<label class="field">资料语义类型<select name="kind"><option value="course">课程 / 宣讲</option><option value="theory">个人笔记 / 文章</option><option value="personal" ${mode==='project'?'selected':''}>个人项目</option><option value="external">开源项目</option></select></label><label class="check-label"><input type="checkbox" name="analyze" checked>导入后排入基础分析（演示）</label><div class="form-actions"><button class="button" type="button" data-action="close-modal">取消</button><button class="button primary" type="submit">用示例演示导入流程</button></div></form>`);
}

function showSkill(id) {
  const skill=skills.find(s=>s[0]===id)||skills[0];
  showDialog(skill[1]+' · 配置任务','按钮只生成本次原型中的排队记录，不启动 Codex 或实际联网扫描。', `<form id="skill-form"><input type="hidden" name="skill" value="${skill[0]}"><label class="field">任务目标<input name="goal" required maxlength="300" value="${esc(skill[1])}：三维重建方向"></label><label class="field">选定资料 / 方向范围<input name="scope" required maxlength="500" value="当前选中资料与三维重建方向"></label>${skill[0]==='frontier-tracking'?`<div class="two-fields"><label class="field">开始日期<input type="date" name="start" value="2026-07-31" required></label><label class="field">结束日期<input type="date" name="end" value="2026-12-01" required></label></div>`:''}<label class="field">预期产物<input readonly value="候选文稿、证据引用与拟变更清单"></label><div class="callout"><h3>结果先候选，再由你审查</h3><p>前沿扫描的历史与游标也要一起审查；延后线索持久保存后才能关闭窗口。样例不修改任何扫描记录。</p></div><div class="form-actions"><button class="button primary" type="submit">加入演示队列</button></div></form>`);
}

function showFeedback() {
  showDialog('这版方案，需要你一起确认','文档与页面保持待确认。这里可导出评审意见；不会自动修改方案状态。', `<form id="feedback-form">${[['structure','信息架构与首页','是否以知识、实践和学习行动为中心？'],['search','知识库与跨类型搜索','理论、课程、论文、项目和实验能否放在同一检索路径里？'],['agent','Agent 配置与任务看板','任务、对话、并发、进度与提醒是否清楚？'],['review','选择行动与结果审查','先选做什么，再选留下什么，是否符合你的使用方式？']].map(([id,title,desc])=>`<label class="review-check"><input type="checkbox" name="checked" value="${id}"><span>${title}<small>${desc}</small></span></label>`).join('')}<label class="field">你的修改意见<textarea name="notes" rows="4" maxlength="5000" placeholder="哪些需要改、哪些希望保留？可在会话中直接告诉我。"></textarea></label><div class="form-actions"><button type="button" class="button" data-action="close-modal">继续看样例</button><button type="submit" class="button primary">导出评审意见</button></div><p class="row-description">勾选代表你已看过该项；最终确认请在当前会话中明确回复。样例不会推断已批准，也不会开始产品实施。</p></form>`);
}

function openTask(id,tab='result') {
  state.taskId=id; state.taskTab=tab; state.page='agents'; render(); window.scrollTo(0,0);
}

function addTask(title,template,input) {
  const task={id:'demo-'+nextTask++,title,template,input,state:'queued',review:'none',stage:'等待可用运行槽位',time:'刚加入 · 演示',model:state.model};
  tasks.push(task); return task;
}

document.addEventListener('click',e=>{
  const b=e.target.closest('button,a');
  if(!b) return;
  if(b.dataset.page) { e.preventDefault();if($('#modal').open) closeDialog();go(b.dataset.page); }
  if(b.dataset.asset) showAsset(b.dataset.asset);
  if(b.dataset.task) openTask(b.dataset.task);
  if(b.dataset.type) { state.type=b.dataset.type; render(); }
  if(b.dataset.agentView) { state.agentView=b.dataset.agentView; render(); }
  if(b.dataset.taskTab) { state.taskTab=b.dataset.taskTab; render(); }
  if(b.dataset.reviewTab) { if($('#modal').open) closeDialog(); state.reviewTab=b.dataset.reviewTab; go('review'); }
  if(b.dataset.importMode) showImport(b.dataset.importMode);
  if(b.dataset.notification) {
    const n=notifications.find(n=>n.id===Number(b.dataset.notification));
    n.read=true; closeDialog();
    if(n.target==='review' && n.version!==state.reviewVersion) {
      render();showDialog('这条通知对应旧版本',`通知指向候选 v${n.version}，当前为 v${state.reviewVersion}。`, '<p class="row-description">演示不保留旧正文，不把旧审查决定套到新版。可以打开最新候选重新比较。</p><div class="form-actions"><button class="button primary" data-action="review-latest">打开最新候选</button></div>');
    } else if(n.target==='review') {state.reviewTab='candidate';go('review');}
    else if(n.target==='actions') {state.reviewTab='actions';go('review');}
    else openTask(n.task);
  }
  const action=b.dataset.action;
  if(action==='close-modal') closeDialog();
  if(action==='example-search') {state.query='BA';state.demos=true;state.type='all';state.scope='formal';go('library');}
  if(action==='notifications') showNotifications();
  if(action==='read-all') {notifications.forEach(n=>n.read=true);render();showNotifications();}
  if(action==='import') showImport();
  if(action==='import-project') showImport('project');
  if(action==='actions') {state.reviewTab='actions';go('review');}
  if(action==='skill') showSkill(b.dataset.skill);
  if(action==='feedback') showFeedback();
  if(action==='back-tasks') {state.taskId=null;render();}
  if(action==='review-chat') openTask('demo-1','chat');
  if(action==='review-latest') {closeDialog();state.reviewTab='candidate';go('review');}
  if(action==='pause') {state.paused=!state.paused;render();toast(state.paused?'演示：暂停新任务派发，运行任务继续。':'演示：恢复队列派发。');}
  if(action==='concurrency') go('settings');
  if(action==='inbox-search') {state.scope='inbox';state.demos=true;state.query='';state.type='all';go('library');}
  if(action==='cancel-task') {const t=tasks.find(t=>t.id===b.dataset.id);t.state='cancelled';t.stage='演示已取消；真实版须确认进程退出';render();toast('已演示取消；没有真实进程被终止。');}
  if(action==='finish-task') {
    const t=tasks.find(t=>t.id===b.dataset.id);t.state='done';t.review='pending';t.stage='候选结果校验完成，待审查';t.time='刚完成 · 演示';
    notifications.push({id:notifications.length+1,title:t.title+' · 分析完成',body:'演示结果已生成，查看后仍需人工审查。',task:t.id,read:false,target:'task'});
    render();toast('已演示完成；右上角新增一条提醒。');
  }
  if(action==='defer-review'||action==='reject-review') {state.reviewStatus=action==='defer-review'?'deferred':'rejected';tasks[0].review=state.reviewStatus;render();toast('已记录演示审查决定，未改变知识库。');}
  if(action==='connection') showDialog('连接检查 · 待实施','样例没有执行主机命令。',`<p class="row-description">正式版检查 CLI 路径、版本、登录可用性和最小调用结果。仅显示连接状态，不展示凭据或认证文件。</p><div class="form-actions"><button class="button" data-action="close-modal">返回设置</button></div>`);
  if(action==='project-example') showAsset('sample-project');
  if(action==='asset-chat') {
    const a=[...assets,...sampleAssets].find(a=>a.id===b.dataset.id);
    if(!a) return;
    const t=addTask('讨论：'+a.title,'资料对话',a.title+' · '+a.locator);
    closeDialog();openTask(t.id,'chat');toast('已绑定所选资料创建演示对话；未调用模型。');
  }
});

document.addEventListener('change',e=>{
  if(e.target.id==='include-demos') {state.demos=e.target.checked;render();}
  if(e.target.id==='search-scope') {state.scope=e.target.value;render();}
});

$('#search-form').addEventListener('submit',e=>{e.preventDefault();state.query=$('#search').value.trim();state.type='all';go('library');});
$('#search').addEventListener('input',e=>{state.query=e.target.value;state.page='library';render();});
$('#menu-button').addEventListener('click',()=>{const open=$('#sidebar').classList.toggle('open');$('#menu-button').setAttribute('aria-expanded',String(open));});
document.addEventListener('keydown',e=>{
  if(e.key==='/'&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)&&!$('#modal').open) {e.preventDefault();$('#search').focus();}
  if(e.key==='Escape') {
    if($('#modal').open) {e.preventDefault();closeDialog();}
    $('#sidebar').classList.remove('open');$('#menu-button').setAttribute('aria-expanded','false');
  }
});
$('#modal').addEventListener('click',e=>{if(e.target===$('#modal')) {const r=$('#modal').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom) closeDialog();}});

document.addEventListener('submit',e=>{
  const f=e.target;
  if(!['actions-form','settings-form','skill-form','chat-form','review-form','import-form','feedback-form'].includes(f.id)) return;
  e.preventDefault();
  const data=new FormData(f);
  if(f.id==='actions-form') {
    const chosen=data.getAll('action');
    if(!chosen.length) return toast('请先选择至少一项行动。');
    chosen.forEach(id=>{const a=actions.find(a=>a[0]===id);addTask(a[1],id==='concept'?'concept-note':id==='paper'?'deep-analysis':'repro-plan','课程资料分析建议 v'+state.reviewVersion);});
    if($('#modal').open) closeDialog();go('agents');toast(`已创建 ${chosen.length} 个演示任务；未选行动没有执行。`);
  }
  if(f.id==='settings-form') {
    const concurrency=Number(data.get('concurrency')),single=Number(data.get('templateConcurrency'));
    if(single>concurrency) return toast('单模板并发不能高于全局并发。');
    if(concurrency<tasks.filter(t=>t.state==='running').length) toast('演示：降低并发仅影响后续派发。');
    state.concurrency=concurrency;state.templateConcurrency=single;state.model=String(data.get('model'));state.network=data.has('network');render();toast('仅保存本次演示配置；没有改动本机 Codex。');
  }
  if(f.id==='skill-form') {
    if(data.get('start')&&data.get('start')>data.get('end')) return toast('结束日期不能早于开始日期。');
    addTask(String(data.get('goal')),String(data.get('skill')),String(data.get('scope')));closeDialog();go('agents');toast('已加入演示队列；未启动 Codex。');
  }
  if(f.id==='chat-form') {
    const text=String(data.get('message')).trim();
    if(!text) return;
    const t=tasks.find(t=>t.id===state.taskId),queued=t.state==='running';
    state.messages.push({task:t.id,text,queued});
    if(!queued&&t.id==='demo-1') {state.reviewVersion++;state.reviewStatus='pending';t.review='pending';}
    render();toast(queued?'消息已演示排队，等待本轮结束；没有即时插话。':'已演示新结果版本；旧审查选择不沿用。');
  }
  if(f.id==='review-form') {
    const chosen=data.getAll('item');if(!chosen.length) return toast('请先选择至少一项内容，或使用延后 / 拒绝。');
    state.reviewStatus=chosen.length===3?'accepted':'partial';tasks[0].review=state.reviewStatus;
    const text=String(data.get('text'));render();
    showDialog('演示审查决定已记录','仅更新页面状态；没有写文件、创建 commit 或批准整个方案。',`<div class="callout"><h3>${chosen.length===3?'全部采纳':'部分采纳'} · ${chosen.length} 项</h3><p>${e.submitter?.name==='commit'?'正式版此处将先校验差异与 Git 状态，再精确提交所选内容。':'正式版此处将校验引用与源文件 hash，再保存选中内容。'}</p></div>${chosen.includes('concept')?`<pre class="source-preview" style="margin-top:15px">${esc(text)}</pre>`:''}<p class="row-description" style="margin-top:15px">同一文件已有人工改动时允许仅保存，禁止夹带改动自动提交。未选内容保留候选状态供以后处理。</p><div class="form-actions"><button class="button primary" data-action="close-modal">返回审查</button></div>`);
  }
  if(f.id==='import-form') {
    const file=data.get('file');const title=String(data.get('title')||'').trim()||(file&&file.name?file.name:state.importMode==='project'?'个人项目文档范围（演示）':'束调整课程笔记（演示）');
    const a={id:'sample-import-'+nextTask,title,kind:String(data.get('kind')),format:state.importMode==='project'?'Project':'演示输入',path:'',locator:'本次演示收件箱 · 未读取真实文件',text:String(data.get('text')||'束调整 Bundle Adjustment BA：导入流程演示；没有解析实际文件或项目。'),demo:true,scope:'inbox'};
    sampleAssets.push(a);
    if(data.has('analyze')) addTask('分析：'+title,'资料分析',title);
    closeDialog();state.reviewTab='inbox';go('review');toast('已演示进入收件箱；没有读取或上传文件。');
  }
  if(f.id==='feedback-form') {
    const payload={type:'frontierlab-v2-design-review',status:'feedback-only-not-approval',reviewed:data.getAll('checked'),notes:String(data.get('notes')),date:'2026-12-01'};
    const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='frontierlab-v2-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    toast('已导出评审意见；方案仍待你在会话中确认。');
  }
});

const initial=new URLSearchParams(location.hash.slice(1));
if(Object.hasOwn(names,initial.get('page'))) state.page=initial.get('page');
state.query=initial.get('q')||'';state.demos=initial.get('demo')==='1';
if(['formal','inbox'].includes(initial.get('scope'))) state.scope=initial.get('scope');
if(Object.hasOwn(types,initial.get('type'))) state.type=initial.get('type');
if(['inbox','actions','candidate'].includes(initial.get('tab'))) state.reviewTab=initial.get('tab');
render();
if(!D) toast('真实快照尚未加载，请通过 scripts/serve_preview.py 启动后重试。');
