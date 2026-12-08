const collections = [{"path":"comparisons/3d-reconstruction/scene-representation-paradigms.md","title":"场景表示范式对比：经典几何 / 神经渲染 / 显式高斯","direction":["3d-reconstruction","novel-view-synthesis","dense-vision"],"methods":["COLMAP","NeRF","3DGS","4D-LRM","NoDrift3R","Instant NuRec","ATSplat","GenSplatCodec"],"topic":"场景表示","primary":"3d-reconstruction"},{"path":"comparisons/3d-reconstruction/streaming-3d-reconstruction.md","title":"Streaming 3D Reconstruction Methods","direction":["3d-reconstruction","robotics-autonomous-driving"],"methods":["LingBot-Map","Stream3R","Wint3R","TTT3R","CUT3R","InfiniteVGGT","SLAM3R","Spann3R","StreamVGGT","MAGiSt3R","MUSt3R","MASt3R-SLAM","IGGT4D","R3","VidMap","Functional-SLAM","Anchor3R"],"topic":"流式建图","primary":"3d-reconstruction"},{"path":"comparisons/3d-reconstruction/visual-geometry-foundation-models.md","title":"Any-view Visual Geometry Foundation Models","direction":["3d-reconstruction","dense-vision","robotics-autonomous-driving"],"methods":["Depth-Anything-3","VGGT-Omega","VGGT","Pi3","MapAnything","LingBot-Map","Depth-Anything-2","DUSt3R","MASt3R","CUT3R","MoGe","MoGe-3","FoundationGeo","D4RT","R3","AMB3R","Glob3R","Dens3R","HD-VGGT","Trust3R","OmniX","VidMap","VIDAR","LRFM","MoGe-2"],"topic":"视觉几何基础模型","primary":"3d-reconstruction"},{"path":"comparisons/image-matching/image-matching-methods.md","title":"图像匹配方法横向对比：RoMa / RoMa v2 / LightGlue / GIM / LoMa","direction":["image-matching","visual-localization","3d-reconstruction","evaluation-benchmarks"],"methods":["RoMa","RoMa-v2","LightGlue","GIM","LoMa","REDI-Match","GeoStereo","AnyMatch"],"topic":"特征匹配","primary":"image-matching"},{"path":"comparisons/image-matching/multiview-efficiency-zeroshot-axes.md","title":"图像匹配的三条正交轴线：MV-RoMa（多视图一致性）/ VMatcher（效率）/ DINOv3-Match（零样本）","direction":["image-matching","vision-foundation-models","3d-reconstruction"],"methods":["MV-RoMa","VMatcher","DINOv3-Match","RoMa","ELoFTR","LightGlue","MASt3R"],"topic":"特征匹配","primary":"image-matching"},{"path":"comparisons/vision-foundation-models/dino-family.md","title":"DINO Family: DINO v1 vs DINOv2 vs DINOv3（附旁支 Franca）","direction":["vision-foundation-models","self-supervised-learning","dense-vision"],"methods":["DINO","DINOv2","DINOv3","Franca"],"topic":"视觉预训练","primary":"vision-foundation-models"},{"path":"comparisons/vision-foundation-models/visual-pretraining-paradigms.md","title":"视觉预训练范式对比：自蒸馏 / 联合嵌入预测 / 掩码重建 / 生成式 / 多教师聚合","direction":["vision-foundation-models","self-supervised-learning","dense-vision"],"methods":["DINOv3","Franca","V-JEPA 2","GenCeption","C-RADIOv4","VideoMAE V2","SigLIP 2","OpenVision","Meta-CLIP-2","LazyStrike","LingBot-Vision"],"topic":"视觉预训练","primary":"vision-foundation-models"},{"path":"comparisons/visual-localization/feed-forward-visual-relocalization.md","title":"Feed-forward Visual Relocalization","direction":["visual-localization","robotics-autonomous-driving","evaluation-benchmarks"],"methods":["Reloc-VGGT","Reloc3r","MARePo","FastForward","MultiLoc","ACE","Map-Free","ExReNet","MASt3R","ACE-G","GRLoc","L3","RIC-Loc"],"topic":"前馈重定位","primary":"visual-localization"},{"path":"comparisons/world-models/driving-world-model-objectives.md","title":"驾驶世界模型的三种目标：生成器（Epona）/ 评分器（World4Drive）/ 可控编辑器（GeoDrive）","direction":["world-models","robotics-autonomous-driving","generation-diffusion"],"methods":["Epona","World4Drive","GeoDrive","Vista","DrivingWorld","LAW","X-World","JointWM","Cosmos-Drive-Dreams","OmniNWM","DriveWAM","OmniDreams","OWMDrive","WCog-VLA","M4World","GeoWorldAD"],"topic":"驾驶世界模型","primary":"world-models"},{"path":"comparisons/world-models/robot-world-action-models.md","title":"Robot World Action Models / video-diffusion robot policies 横向对比","direction":["world-models","robotics-autonomous-driving","generation-diffusion","evaluation-benchmarks"],"methods":["DreamZero","GR00T N1.x","pi_0","pi_0.5","V-JEPA 2","Genie"],"topic":"机器人世界动作","primary":"world-models"},{"path":"comparisons/world-models/xpeng-x-series-world-models.md","title":"XPeng X 系列自动驾驶世界模型横向对比：X-World / X-Cache / X-Foresight / X-Mind","direction":["world-models","robotics-autonomous-driving","generation-diffusion","efficient-training-inference"],"methods":["X-World","X-Cache","X-Foresight","X-Mind","Xiaomi Auto World Model"],"topic":"驾驶世界模型","primary":"world-models"}];
const defaultPath = 'comparisons/3d-reconstruction/visual-geometry-foundation-models.md';
const $ = selector => document.querySelector(selector);
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const splitLabels = value => [...new Set(value.split(/[,，\n]/).map(s => s.trim()).filter(Boolean))];
const directionNames = {'3d-reconstruction':'三维重建','image-matching':'图像匹配','visual-localization':'视觉定位','vision-foundation-models':'视觉基础模型','world-models':'世界模型','dense-vision':'稠密视觉','robotics-autonomous-driving':'机器人与自动驾驶','evaluation-benchmarks':'评测基准','self-supervised-learning':'自监督学习','generation-diffusion':'生成与扩散','efficient-training-inference':'高效训练与推理','novel-view-synthesis':'新视角合成'};
const catalog = [
  {id:'pi3', name:'Pi3', source:'2026-pi3', kind:'paper', hint:'视觉几何 · 无固定参考帧', summary:'原始 Pi3 采用无固定参考帧的几何表示，偏向尺度不变重建。'},
  {id:'map', name:'MapAnything', source:'2025-mapanything', kind:'paper', hint:'视觉几何 · 几何先验', summary:'支持相机、位姿、深度等先验，面向真实尺度几何重建。'},
  {id:'ling', name:'LingBot-Map', source:'2026-lingbot-map', kind:'paper', hint:'视觉几何 · 流式处理', summary:'面向因果流式视频处理，输出位姿、深度与点云。'},
  {id:'dino', name:'DINOv3', source:'2025-dinov3', kind:'paper', hint:'已有论文 · 视觉预训练'},
  {id:'roma', name:'RoMa v2', source:'2025-romav2', kind:'paper', hint:'已有论文 · 图像匹配'},
  {id:'lightglue', name:'LightGlue', source:'2023-lightglue', kind:'paper', hint:'已有论文 · 局部特征匹配'},
  {id:'epona', name:'Epona', source:'2025-epona', kind:'paper', hint:'已有论文 · 驾驶世界模型'},
  {id:'world4drive', name:'World4Drive', source:'2025-world4drive', kind:'paper', hint:'已有论文 · 驾驶世界模型'},
  {id:'personal-demo', name:'个人流式建图实验（虚构占位）', kind:'project', hint:'仅演示个人项目列 · 无代码、无实测'}
];
const dimensionLabels = ['输入','输出','原理与条件','训练与许可','指标与协议'];
const initialValues = [
  ['单图、视频或无序 RGB 视图','RGB 与相机、位姿、深度等先验','RGB 视频流'],
  ['相机位姿、点图、置信度与点云','真实尺度位姿、深度与点图','流式位姿、深度与点云'],
  ['无固定参考帧；原始模型偏尺度不变','以多种几何先验支持真实尺度重建','因果流式处理；面向长视频'],
  ['训练分支已公开；完整训练含内部数据，权重许可需核验','训练、数据与许可：待核实','专题记录训练代码未开源；权重许可需核验'],
  ['未整理数值与协议','未整理数值与协议','未整理数值与协议']
];
let counter = 0, selected, activeTab = 'matrix', noticeTimer;
let dimensionDraft = [], objectDraft = new Set();
const returnFocus = new Map();
const makeDimensions = () => dimensionLabels.map((label, i) => ({id:'dimension-'+i, label}));
collections.forEach(item => {
  item.id = item.path;
  item.directions = item.direction.map(d => directionNames[d] || d);
  item.topics = [item.topic];
  item.question = item.path === defaultPath ? '连续行车视频的几何方法，应如何按输入条件与处理方式选择？' : '待填写具体研究问题';
  item.scenario = item.path === defaultPath ? '行车视频 · 几何重建' : '';
  item.constraints = '尚未指定硬件与评估协议';
  item.objects = item.path === defaultPath ? ['pi3','map','ling'] : [];
  item.dimensions = makeDimensions();
  item.cells = {};
  item.candidates = null;
  item.plans = [];
  item.saved = false;
});
selected = collections.find(item => item.path === defaultPath);
initialValues.forEach((values, i) => values.forEach((value, j) => {
  selected.cells['dimension-'+i+':'+selected.objects[j]] = {value, status:'仓库记录 · 待核实', source:catalog[j].source};
}));
const objectFor = id => catalog.find(object => object.id === id);
const readerLink = id => `http://127.0.0.1:8766/read/${encodeURIComponent(id)}?view=analysis`;
const cellFor = (dimension, object) => selected.cells[dimension+':'+object];
const sourceLink = (id, label) => id ? `<a class="source-link" href="${readerLink(id)}" target="_blank" rel="noopener">${escapeHTML(label)} ↗</a>` : '';
function notify(message) {
  $('#notice').textContent = message; $('#notice').hidden = false;
  clearTimeout(noticeTimer); noticeTimer = setTimeout(() => { $('#notice').hidden = true; }, 4500);
}
function showDialog(id) {
  returnFocus.set(id, document.activeElement); $('#'+id).showModal();
}
for (const id of ['editor','evidence','review']) $('#'+id).addEventListener('close', () => {
  if ($('#'+id).open) return;
  const node = returnFocus.get(id); (node?.isConnected ? node : $('#view')).focus();
});
function editor(title, content) {
  $('#editor-title').textContent = title; $('#editor-body').innerHTML = content; showDialog('editor');
}
const formActions = label => `<p id="form-error" class="form-error" role="alert"></p><div class="form-actions"><button class="button" type="button" data-close="editor">取消</button><button class="button primary" type="submit">${label}</button></div>`;
const field = (name, label, value = '', required = false, multiline = false) => `<label class="field">${label}${multiline ? `<textarea name="${name}" rows="3" maxlength="1500" ${required?'required':''}>${escapeHTML(value)}</textarea>` : `<input name="${name}" maxlength="240" value="${escapeHTML(value)}" ${required?'required':''}>`}</label>`;
function changed(message, resetCandidates = false) {
  selected.saved = false;
  if (resetCandidates) selected.candidates = null;
  renderBrowser(); if (message) notify(message);
}
function renderBrowser() {
  $('#collection-count').textContent = collections.length+' 个集合';
  const previousDirection = $('#direction-filter').value, previousTopic = $('#topic-filter').value;
  const directions = [...new Set(collections.flatMap(item => item.directions))].sort();
  $('#direction-filter').innerHTML = '<option value="">全部方向</option>' + directions.map(d => `<option>${escapeHTML(d)}</option>`).join('');
  $('#direction-filter').value = directions.includes(previousDirection) ? previousDirection : '';
  const scoped = collections.filter(item => !$('#direction-filter').value || item.directions.includes($('#direction-filter').value));
  const topics = [...new Set(scoped.flatMap(item => item.topics))].sort();
  $('#topic-filter').innerHTML = '<option value="">全部主题</option>'+topics.map(t => `<option>${escapeHTML(t)}</option>`).join('');
  $('#topic-filter').value = topics.includes(previousTopic) ? previousTopic : '';
  const q = $('#collection-search').value.trim().toLowerCase();
  const visible = scoped.filter(item => (!$('#topic-filter').value || item.topics.includes($('#topic-filter').value)) && [item.title,item.question,...item.topics].join(' ').toLowerCase().includes(q));
  $('#collection-list').innerHTML = visible.length ? visible.map(item => `<button class="collection-option" data-collection="${escapeHTML(item.id)}" aria-pressed="${item === selected}"><strong>${escapeHTML(item.title)}</strong><span>${escapeHTML(item.directions[0] || '待归类')} · ${escapeHTML(item.topics.join(' / ') || '主题待定')} · ${item.objects.length} 个已选对象</span></button>`).join('') : '<p class="empty">没有匹配的集合。可清除筛选，或新建集合；当前打开的工作台保留。</p>';
  renderCollection();
}
function renderCollection() {
  $('#collection-label').textContent = '归类示意 / '+(selected.topics.join(' / ') || '待归类');
  $('#collection-title').textContent = selected.title;
  $('#collection-question').textContent = selected.question;
  $('#collection-meta').textContent = selected.path || '新建演示集合 · 仅在本页保留';
  $('#collection-source').hidden = !selected.path;
  if (selected.path) $('#collection-source').href = readerLink(selected.path);
  $('#primary-direction').textContent = selected.directions.join(' / ') || '待归类';
  $('#associated-directions').textContent = selected.topics.join(' / ') || '待归类';
  $('#collection-constraints').textContent = [selected.scenario,selected.constraints].filter(Boolean).join('；') || '待填写';
  $('#collection-methods').textContent = selected.methods.join(' / ') || '新建集合没有原文方法引用';
  $('#workspace-meta').textContent = `${selected.objects.length} 个已选方法 · ${selected.dimensions.length} 个比较维度 · ${selected.path ? '已有资料静态快照' : '页面演示草稿'}`;
  $('#save-state').textContent = selected.saved ? '已模拟保存 · 可切换集合再返回 · 刷新后恢复样例，不写文件或数据库' : '页面草稿 · 所有修改仅在本页生效；具体归类仍为示意';
  $('#save-state').classList.toggle('saved', selected.saved);
  renderTab(activeTab);
}
function matrix() {
  if (!selected.objects.length) return '<div class="empty"><h3>先选择要比较的方法</h3><p>已有原文可以继续阅读。选择方法后显示可编辑的矩阵，未知内容保留待补充。</p><button class="button primary" data-action="objects">选择论文或项目</button></div>';
  return `<div class="view-intro"><span>逐格查看证据或编辑；未报告与数值 0 分开。</span><span class="badge">定性对照 · 非排名</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="方法比较矩阵，可横向滚动"><table style="min-width:${180 + selected.objects.length*230}px"><thead><tr><th scope="col">比较维度</th>${selected.objects.map(id => {const o=objectFor(id); return `<th scope="col"><strong>${escapeHTML(o.name)}</strong><small>${o.kind==='project'?'虚构项目占位 · 无实测':'论文 · 仓库笔记'}</small></th>`;}).join('')}</tr></thead><tbody>${selected.dimensions.map(d => `<tr><th scope="row" class="row-label">${escapeHTML(d.label)}</th>${selected.objects.map(id => {const cell=cellFor(d.id,id);return `<td><span class="cell-state">${escapeHTML(cell?.status || '待补充')}</span><div class="cell-text ${cell?'':'muted'}">${escapeHTML(cell?.value || '未知，尚未整理')}</div><div class="cell-actions"><button class="evidence-link" data-cell="${escapeHTML(d.id+':'+id)}">${cell?'编辑':'补充'}</button>${cell?.source?`<button class="evidence-link" data-evidence="${escapeHTML(d.id+':'+id)}">查看证据 ↗</button>`:''}</div></td>`;}).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function differences() {
  const observed = selected.dimensions.filter(d => selected.objects.some(id => cellFor(d.id,id)));
  return `<div class="view-intro">按同一维度核对差异。描述来自当前矩阵，不推断性能胜负。</div>${observed.length ? observed.map(d => `<section class="list-section"><h3>${escapeHTML(d.label)}</h3><div>${selected.objects.map(id => `<p><strong>${escapeHTML(objectFor(id).name)}</strong>：${escapeHTML(cellFor(d.id,id)?.value || '待补充')}</p>`).join('')}</div></section>`).join('') : '<div class="empty"><h3>还没有可整理的差异</h3><p>先补充矩阵或体验候选审查。</p></div>'}`;
}
function experiments() {
  return `<div class="view-intro">计划、作者报告和本地实测分别记录。</div><div class="empty"><h3>暂无本地实测</h3><p>样例不包含性能数值；选择虚构项目也不会产生实测结果。</p></div>${selected.plans.map(plan => `<section class="list-section"><h3>演示计划 · 未执行</h3><p>${escapeHTML(plan)}</p></section>`).join('')}<section class="list-section"><h3>下一步实验</h3><div><p>可通过候选审查，体验将建议加入计划。真实任务和实验均未创建。</p><button class="button" data-action="review">查看演示建议</button></div></section>`;
}
function conclusions() {
  return `<div class="view-intro">结论需要适用条件与证据，不生成统一评分。</div><section class="list-section"><h3>当前研究问题</h3><p>${escapeHTML(selected.question)}</p></section><section class="list-section"><h3>场景与约束</h3><p>${escapeHTML([selected.scenario,selected.constraints].filter(Boolean).join('；') || '待填写')}</p></section><div class="empty"><h3>尚无已验证结论</h3><p>矩阵记录或采纳演示候选，不等于完成实验或确认方法优劣。</p>${sourceLink(selected.path,'阅读原对比文档')}</div>`;
}
const views = {matrix,differences,experiments,conclusions};
function renderTab(name) {
  activeTab = name;
  document.querySelectorAll('[data-tab]').forEach(button => { const on=button.dataset.tab===name; button.setAttribute('aria-selected',String(on)); button.tabIndex=on?0:-1; });
  $('#view').setAttribute('aria-labelledby','tab-'+name); $('#view').innerHTML = views[name]();
}
function editQuestion(isNew = false) {
  const item = isNew ? {} : selected;
  editor(isNew?'新建比较集合':'编辑问题与约束', `<p class="scope-note">先说明想解决的问题，再选比较对象。创建与修改均仅在本页演示。</p><form id="question-form" data-new="${isNew}">${field('title','集合名称',item.title,true)}${field('question','具体研究问题',item.question,true,true)}<div class="two-fields">${field('scenario','应用场景',item.scenario)}${field('constraints','约束条件',isNew?'':item.constraints)}</div>${isNew?'<p class="scope-note">分类先留空，可在“编辑分类”中按方向和主题试填。</p>':''}${formActions(isNew?'创建演示集合':'应用到本页')}</form>`);
}
function editClassification() {
  editor('编辑本集合的分类草案', `<p class="scope-note">方向、主题与集合的组织原则已认可；这里只体验具体归类。可重命名、增加或清空，不要求兼容旧分类；不会修改其他集合或原文。</p><form id="classification-form">${field('directions','方向（逗号分隔，可留空）',selected.directions.join('，'))}${field('topics','主题（逗号分隔，可留空）',selected.topics.join('，'))}<div class="classification-preview"><span>示意关系</span><p>方向对应研究领域，主题对应具体问题或路线；一个集合可关联多个方向与主题。具体名称与资料归属仍可调整。</p></div>${formActions('应用分类草案')}</form>`);
}
function editObjects() {
  objectDraft = new Set(selected.objects);
  editor('选择方法', `<p class="scope-note">方法可来自论文或项目。这里有 8 篇已有论文与 1 个虚构项目占位；选择只改变本页矩阵，不导入或创建项目。</p><div class="two-fields"><label class="field">查找方法<input id="object-search" type="search" placeholder="名称或关键词"></label><label class="field">资料类型<select id="object-kind"><option value="">全部</option><option value="paper">论文</option><option value="project">个人项目 · 虚构占位</option></select></label></div><form id="objects-form"><div id="object-options" class="object-options"></div><p id="object-count" class="scope-note"></p>${formActions('应用所选方法')}</form>`);
  renderObjectOptions();
}
function renderObjectOptions() {
  const q=$('#object-search').value.trim().toLowerCase(), kind=$('#object-kind').value;
  const visible=catalog.filter(o => (!kind||o.kind===kind) && (o.name+' '+o.hint).toLowerCase().includes(q));
  $('#object-options').innerHTML = visible.length ? visible.map(o => `<label class="object-option"><input type="checkbox" name="object" value="${o.id}" ${objectDraft.has(o.id)?'checked':''}><span><strong>${escapeHTML(o.name)}</strong><small>${escapeHTML(o.hint)}</small></span></label>`).join('') : '<p class="empty">没有匹配的方法；已选项仍保留。</p>';
  $('#object-count').textContent = `已选 ${objectDraft.size} 项；搜索或切换类型不会取消其他已选项。`;
}
function editDimensions() {
  dimensionDraft=selected.dimensions.map(d => ({...d}));
  editor('编辑比较维度', `<p class="scope-note">可改名、排序、删除或添加。自定义维度没有默认结论，单元格保留待补充。</p><form id="dimensions-form"><div id="dimension-options"></div><button type="button" class="button" data-action="add-dimension">＋ 添加维度</button>${formActions('应用比较维度')}</form>`);
  renderDimensions();
}
function renderDimensions() {
  $('#dimension-options').innerHTML=dimensionDraft.map((d,i)=>`<div class="dimension-row"><label class="field"><span class="sr-only">第 ${i+1} 项维度名称</span><input name="dimension" data-dimension="${d.id}" value="${escapeHTML(d.label)}" maxlength="80" required></label><button type="button" class="button" data-move="${i}:-1" aria-label="上移第 ${i+1} 项" ${i===0?'disabled':''}>↑</button><button type="button" class="button" data-move="${i}:1" aria-label="下移第 ${i+1} 项" ${i===dimensionDraft.length-1?'disabled':''}>↓</button><button type="button" class="button" data-remove-dimension="${d.id}" aria-label="删除第 ${i+1} 项">删除</button></div>`).join('');
}
function editCell(key) {
  const [dimension,id]=key.split(':'), d=selected.dimensions.find(d=>d.id===dimension), o=objectFor(id), cell=selected.cells[key];
  editor(`${o.name} / ${d.label}`, `<form id="cell-form" data-key="${key}">${field('value','观察与适用条件',cell?.value,true,true)}<p class="scope-note">手动填写只标为“手动草稿 · 未核实”；不会被当成本地实测。</p>${sourceLink(cell?.source,'查看已有资料')}${formActions('应用单元格草稿')}</form>`);
}
function openEvidence(key) {
  const [dimension,id]=key.split(':'), o=objectFor(id), cell=selected.cells[key];
  $('#evidence-title').textContent=o.name+' · '+selected.dimensions.find(d=>d.id===dimension).label;
  $('#evidence-body').innerHTML=`<section class="evidence-section"><h3>当前记录</h3><p>${escapeHTML(cell?.value || '待补充')}</p><span class="badge">${escapeHTML(cell?.status || '未知')}</span></section><section class="evidence-section"><h3>关联资料与边界</h3><p>以下是相关笔记入口；手动草稿或已采纳演示内容仍需逐句核对，不能视作来源已支持。本样例未核查原始论文、最新版本或实测结果。</p>${sourceLink(cell?.source,'打开论文分析')}${sourceLink(selected.path,'打开原对比文档')}</section><p class="source-caution">原文在现有阅读页打开。来源页码和版本尚未整理，不构造精确引用。</p>`;
  showDialog('evidence');
}
function reviewCandidates() {
  if (!selected.objects.length) { notify('先选择至少一个比较对象，再体验候选审查。'); return; }
  if (!selected.candidates) {
    const dimension=selected.dimensions.find(d=>d.label==='原理与条件') || selected.dimensions[0];
    selected.candidates=selected.objects.slice(0,2).map((id,i)=>{
      const o=objectFor(id);
      return {id:'candidate-'+i,kind:'cell',object:id,dimension:dimension.id,title:o.name+' / '+dimension.label,text:o.summary || '待核实该方法的输入、输出与适用条件；现有演示素材不足以给出结论。',source:o.source,status:'pending'};
    });
    selected.candidates.push({id:'candidate-plan',kind:'plan',title:'补充同条件实验计划',text:'先确认共同任务、数据与划分、输入条件、硬件和指标，再制定所选方法的对照实验；不预设优胜者。',status:'pending'});
  }
  renderReview(); showDialog('review');
}
const statusNames={pending:'待审查',accepted:'已采纳 · 本页演示',rejected:'已拒绝',deferred:'已暂缓'};
function renderReview() {
  const items=selected.candidates, done=items.filter(c=>c.status!=='pending').length;
  $('#review-body').innerHTML=`<div class="review-progress" role="status">${escapeHTML(selected.title)} · 已处理 ${done}/${items.length} 项</div>${items.map(c=>`<article class="candidate" data-status="${c.status}"><div class="candidate-heading"><h3 tabindex="-1" data-candidate-title="${c.id}">${escapeHTML(c.title)}</h3><span class="badge">${statusNames[c.status]}</span></div><p class="scope-note">${c.kind==='plan'?'实验建议 · 采纳只加入演示计划，不执行':c.source?'矩阵候选 · 相关笔记仍需人工核对':'素材不足 · 占位建议，没有可引用结论'}</p>${c.kind==='cell'?`<div class="current-cell"><span>当前矩阵记录</span><p>${escapeHTML(cellFor(c.dimension,c.object)?.value || '待补充')}</p></div>`:''}${sourceLink(c.source,'打开来源笔记')}<label class="field">${c.status==='pending'?'可修改的候选内容':'已处理的候选内容'}<textarea data-candidate-text="${c.id}" rows="3" maxlength="1500" ${c.status!=='pending'?'readonly':''}>${escapeHTML(c.text)}</textarea></label><div class="candidate-actions">${c.status==='pending'?`<button class="button primary" data-decision="${c.id}:accepted">采纳${c.kind==='plan'?'为演示计划':''}</button><button class="button" data-decision="${c.id}:rejected">拒绝</button><button class="button" data-decision="${c.id}:deferred">暂缓</button>`:'<span class="muted">决定已在本页记录；刷新样例可重新体验。</span>'}</div></article>`).join('')}<div class="form-actions"><button class="button" data-close="review">返回工作台</button></div>`;
}
function clearFilters() { $('#direction-filter').value=''; $('#topic-filter').value=''; $('#collection-search').value=''; }

document.addEventListener('click',event=>{
  const button=event.target.closest('button'); if(!button)return;
  if(button.dataset.close) { $('#'+button.dataset.close).close(); return; }
  if(button.dataset.tab) { renderTab(button.dataset.tab); return; }
  if(button.dataset.collection) { selected=collections.find(item=>item.id===button.dataset.collection); renderBrowser(); document.querySelectorAll('[data-collection]').forEach(node=>{if(node.dataset.collection===selected.id)node.focus();}); return; }
  if(button.dataset.cell) { editCell(button.dataset.cell); return; }
  if(button.dataset.evidence) { openEvidence(button.dataset.evidence); return; }
  if(button.dataset.removeDimension) { const i=dimensionDraft.findIndex(d=>d.id===button.dataset.removeDimension); dimensionDraft.splice(i,1); renderDimensions(); (document.querySelectorAll('#dimension-options input')[Math.min(i,dimensionDraft.length-1)] || $('[data-action="add-dimension"]')).focus(); return; }
  if(button.dataset.move) { const [i,delta]=button.dataset.move.split(':').map(Number); [dimensionDraft[i],dimensionDraft[i+delta]]=[dimensionDraft[i+delta],dimensionDraft[i]]; renderDimensions(); document.querySelectorAll('#dimension-options input')[i+delta].focus(); return; }
  if(button.dataset.decision) {
    const [id,status]=button.dataset.decision.split(':'), candidate=selected.candidates.find(c=>c.id===id);
    if(candidate.status!=='pending')return;
    if(status==='accepted' && !candidate.text.trim()) { notify('候选内容不能为空。'); return; }
    candidate.status=status;
    if(status==='accepted') {
      if(candidate.kind==='plan')selected.plans.push(candidate.text.trim());
      else selected.cells[candidate.dimension+':'+candidate.object]={value:candidate.text.trim(),source:candidate.source,status:'已采纳演示 · 待核实'};
      changed('已应用到本页演示，正式知识库未修改。');
    }
    renderReview(); $(`[data-candidate-title="${id}"]`).focus(); return;
  }
  const actions={new:()=>editQuestion(true),question:()=>editQuestion(),classification:editClassification,objects:editObjects,dimensions:editDimensions,review:reviewCandidates,save:()=>{selected.saved=true;renderCollection();notify('已模拟保存；仅当前页面保留，刷新后恢复。');},'add-dimension':()=>{dimensionDraft.push({id:'custom-'+(++counter),label:''});renderDimensions();[...document.querySelectorAll('#dimension-options input')].at(-1)?.focus();}};
  actions[button.dataset.action]?.();
});
document.addEventListener('input',event=>{
  const input=event.target;
  if(input.id==='collection-search')renderBrowser();
  if(input.id==='object-search')renderObjectOptions();
  if(input.dataset.dimension)dimensionDraft.find(d=>d.id===input.dataset.dimension).label=input.value;
  if(input.dataset.candidateText)selected.candidates.find(c=>c.id===input.dataset.candidateText).text=input.value;
});
document.addEventListener('change',event=>{
  const input=event.target;
  if(['direction-filter','topic-filter'].includes(input.id))renderBrowser();
  if(input.id==='object-kind')renderObjectOptions();
  if(input.name==='object') { if(input.checked)objectDraft.add(input.value);else objectDraft.delete(input.value);$('#object-count').textContent=`已选 ${objectDraft.size} 项；搜索或切换类型不会取消其他已选项。`; }
});
document.addEventListener('submit',event=>{
  const form=event.target; if(!form.closest('#editor'))return;
  event.preventDefault();
  const data=new FormData(form), error=message=>{$('#form-error').textContent=message;};
  if(form.id==='question-form') {
    const title=data.get('title').trim(),question=data.get('question').trim();
    if(!title||!question)return error('请填写集合名称和具体研究问题。');
    if(form.dataset.new==='true') {
      selected={id:'demo-'+(++counter),path:'',title,question,scenario:data.get('scenario').trim(),constraints:data.get('constraints').trim(),directions:[],topics:[],methods:[],objects:[],dimensions:makeDimensions(),cells:{},candidates:null,plans:[],saved:false};
      collections.unshift(selected); clearFilters();
    } else Object.assign(selected,{title,question,scenario:data.get('scenario').trim(),constraints:data.get('constraints').trim()});
  } else if(form.id==='classification-form') {
    selected.directions=splitLabels(data.get('directions')); selected.topics=splitLabels(data.get('topics')); clearFilters();
  } else if(form.id==='objects-form') {
    if(!objectDraft.size)return error('至少选择一个方法；取消可保留原来的选择。');
    selected.objects=[...objectDraft]; selected.candidates=null;
  } else if(form.id==='dimensions-form') {
    if(!dimensionDraft.length)return error('至少保留一个比较维度。');
    const labels=dimensionDraft.map(d=>d.label.trim());
    if(labels.some(label=>!label)||new Set(labels).size!==labels.length)return error('维度名称不能为空或重复。');
    selected.dimensions=dimensionDraft.map(d=>({...d,label:d.label.trim()})); selected.candidates=null;
  } else if(form.id==='cell-form') {
    const value=data.get('value').trim(); if(!value)return error('请填写观察内容。');
    selected.cells[form.dataset.key]={...selected.cells[form.dataset.key],value,status:'手动草稿 · 未核实'};
  }
  $('#editor').close(); changed('已更新本页草稿；不会保存到知识库。');
});
$('.tabs').addEventListener('keydown',event=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
  event.preventDefault();const buttons=[...document.querySelectorAll('[data-tab]')],i=buttons.indexOf(document.activeElement);
  const next=event.key==='Home'?0:event.key==='End'?buttons.length-1:(i+(event.key==='ArrowRight'?1:-1)+buttons.length)%buttons.length;
  renderTab(buttons[next].dataset.tab);buttons[next].focus();
});
$('#close-evidence').addEventListener('click',()=>$('#evidence').close());
$('#reset-sketch').addEventListener('click',()=>location.reload());
renderBrowser();
