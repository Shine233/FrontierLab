'use strict';

const FrontierOrganize = (() => {
  const clueStates = {saved:'已暂存',queued:'排队中',running:'分析中',pending_review:'分析完成 · 待审查',analyzed:'已审查入库',failed:'分析失败',cancelled:'已取消',rejected:'已拒绝',missing_task:'关联任务不可用'};
  const clone = value => JSON.parse(JSON.stringify(value));
  const clue = id => (state.data.imports||[]).find(item=>item.id===id&&item.kind==='research_clue');
  const taxonomyData = () => state.data.taxonomy||{};
  const draftCatalog = () => taxonomyData().draft||{directions:[],topics:[]};
  const termNames = (ids,group,catalog=draftCatalog()) => (ids||[]).map(id=>(catalog[group]||[]).find(item=>item.id===id)?.name||id).join('、');
  const options = (records,selected=[]) => items(records,item=>`<option value="${esc(item.id)}" ${selected.includes(item.id)?'selected':''}>${esc(item.name||title(item))}</option>`);
  const classificationBadges = asset => {
    const classification=asset.classification||{};
    return items(classification.directions,name=>tag('方向 · '+name))+items(classification.topics,name=>tag('主题 · '+name))||(asset.scope==='formal'?tag('新分类待整理'):'');
  };

  function clueInbox() {
    const archived=Boolean(state.clueArchived), all=(state.data.imports||[]).filter(item=>item.kind==='research_clue');
    const records=all.filter(item=>Boolean(item.research_archived)===archived);
    return '<div id="research-clue-inbox">'+panel('研究收件箱 · 稍后再看',`<p class="muted backlog-note">先存链接和关注点，暂不分析。明确选择分析后才创建 AI 任务，结果审查保存后记为已入库。原始链接和线索保存在本地，可搜索和备份。</p><div class="toolbar organize-toolbar">${btn('进行中 · '+all.filter(item=>!item.research_archived).length,'clues-active',!archived?'active':'')}${btn('已归档 · '+all.filter(item=>item.research_archived).length,'clues-archived',archived?'active':'')}</div>${records.length?items(records,item=>row(title(item),item.metadata?.source_url||'',`<div class="toolbar clue-actions">${btn('阅读线索',`asset:${item.id}`)}${btn('编辑',`clue-edit:${item.id}`)}${item.research_task_id?btn('查看分析任务',`task:${item.research_task_id}`):!archived?btn('分析这条线索',`clue-analyze:${item.id}`):''}${btn(archived?'恢复':'归档',`clue-archive:${item.id}`)}</div>`,`<p class="clue-note">${esc(item.research_note||'暂无关注备注')}</p>${tag(archived?'已归档':clueStates[item.research_state]||'已暂存')}${items(item.research_outputs,path=>`<p class="muted">已保存：${esc(typeof path==='string'?path:path.path)}</p>`)}`)):empty(archived?'暂无归档线索':'暂无线索',archived?'归档会保留线索、任务和来源，可随时恢复。':'看到论文、开源方法或文章时，先暂存，之后再安排分析。')}`,btn('＋ 暂存线索','capture-clue'))+'</div>';
  }

  async function refreshClues() {
    const result=await api('/api/research/clues?include_archived=1');
    const records=Array.isArray(result)?result:result.items||[];
    const previous=(state.data.imports||[]).filter(item=>item.kind==='research_clue');
    state.data.imports=[...(state.data.imports||[]).filter(item=>item.kind!=='research_clue'),...records];
    const node=$('#research-clue-inbox');
    if(node&&!$('#modal').open&&JSON.stringify(previous)!==JSON.stringify(records))node.outerHTML=clueInbox();
  }

  function editClue(item) {
    dialog('编辑研究线索',`<form id="clue-edit-form"><input type="hidden" name="id" value="${esc(item.id)}"><input type="hidden" name="revision" value="${esc(item.research_revision||0)}"><p class="muted">来源：${esc(item.metadata?.source_url||'')}</p><label class="field">名称<input name="title" maxlength="240" required value="${esc(item.title)}"></label><label class="field">关注问题<textarea name="note" rows="5" maxlength="1500">${esc(item.research_note||'')}</textarea></label><p class="muted">编辑保留原始捕获记录，已创建的分析任务仍使用创建时的内容。</p><div class="toolbar">${btn('取消','close')}<button class="button primary" type="submit">保存线索</button></div></form>`);
  }

  function analyzeClue(item) {
    dialog('分析研究线索',`<form id="clue-analyze-form"><input type="hidden" name="id" value="${esc(item.id)}"><input type="hidden" name="revision" value="${esc(item.research_revision||0)}"><h3>${esc(title(item))}</h3><p class="clue-note">${esc(item.metadata?.source_url||'')}</p><label class="field">分析方式<select name="template"><option value="paper-analysis" ${hasSkill('paper-analysis')?'':'disabled'}>论文分析</option><option value="material-learning" ${hasSkill('material-learning')?'':'disabled'}>资料学习与整理</option></select></label><label class="field">补充要求（可选）<textarea name="prompt" rows="4" maxlength="4000" placeholder="例如重点核对动态场景效果、速度与开放范围"></textarea></label><p class="muted">线索、关注备注和补充要求会发送至配置的 Codex 提供方。联网能力沿用模板设置，结果进入人工审查。</p><div class="toolbar">${btn('取消','close')}<button class="button primary" type="submit" ${hasSkill('paper-analysis')||hasSkill('material-learning')?'':'disabled'}>创建分析任务</button></div></form>`);
  }

  function taxonomy() {
    const data=taxonomyData(), catalog=draftCatalog(), approved=data.approved;
    const group=(key,label,description)=>panel(label,`<p class="muted panel-note">${description}</p>${items(catalog[key],item=>row(item.name,(item.aliases||[]).join(' · ')||'暂无别名',btn('编辑',`taxonomy-term:${key}:${item.id}`),key==='topics'?tag(termNames(item.direction_ids,'directions')):''))}`,btn('新增'+label,`taxonomy-add:${key}`));
    return head('分类整理','方向表示研究领域，主题表示具体问题或技术路线；知识点沿用已有理论条目。行业与资料类型分别筛选。',btn('浏览知识库','page:library'))+`<aside class="backlog-banner"><span>${approved?'已有正式词表；下方为可修改草案':'当前为分类草案，尚未启用正式词表'} · 草案版本 ${esc(data.revision||0)}</span>${tag('人工审查后生效')}</aside><div class="section-grid">${group('directions','方向','一个资料可关联多个方向。名称与别名可以调整。')}${group('topics','主题','主题可以跨方向；比较集合后续复用这些分类。')}</div><section class="panel spaced"><div class="panel-head"><h2>归类建议与逐篇审查</h2>${btn('刷新归类建议','taxonomy-refresh')}</div><p class="muted panel-note">建议来自当前资料的已有字段与显式关联，仍需核对。未选资料保持原样；保存草案和生成审查都不会改正式标签。</p><div class="taxonomy-controls"><label class="field">查找资料<input id="taxonomy-query" value="${esc(state.taxonomyQuery||'')}" placeholder="输入名称、方向或主题"></label><label class="check-label"><input type="checkbox" id="taxonomy-include-catalog" ${state.taxonomyIncludeCatalog===false?'':'checked'}>将词表一起提交审查</label><div class="toolbar">${btn('仅审查词表','taxonomy-review-catalog')}${btn('审查选中归类','taxonomy-review','primary')}</div></div><div id="taxonomy-suggestions">${suggestionRows()}</div></section>`;
  }

  function suggestionRows() {
    if(!state.taxonomySuggestions)return '<p class="panel-note">正在读取建议…</p>';
    const query=(state.taxonomyQuery||'').trim().toLocaleLowerCase(), records=state.taxonomySuggestions.filter(item=>!query||JSON.stringify(item).toLocaleLowerCase().includes(query));
    return `<p class="panel-note">${records.length} 条建议 · 已选择 <span id="taxonomy-selected-count">${state.taxonomySelected?.size||0}</span> 条</p><div class="taxonomy-suggestions">${records.length?items(records,item=>{const value=state.taxonomyEdits?.[item.asset_id]||item;return `<article class="taxonomy-suggestion"><label class="check-label"><input type="checkbox" data-taxonomy-asset="${esc(item.asset_id)}" ${state.taxonomySelected?.has(item.asset_id)?'checked':''} ${item.status==='needs_import_review'?'disabled':''}><span><strong>${esc(item.title||item.asset_id)}</strong><small>${esc(item.path||'')} · ${esc(item.status==='needs_import_review'?'需先审查原文入库':'待归类审查')}</small></span></label><p>方向：${esc(termNames(value.direction_ids,'directions')||'待归类')}</p><p>主题：${esc(termNames(value.topic_ids,'topics')||'待归类')}</p>${value.concept_ids?.length?`<p>知识点：${esc(value.concept_ids.map(id=>(state.data.concepts||[]).find(c=>c.id===id)?.title||id).join('、'))}</p>`:''}<p class="muted">${esc(Array.isArray(item.reasons)?item.reasons.join('；'):item.reason||'请核对正文与分类适用范围。')}</p><div class="toolbar">${item.status==='needs_import_review'?btn('先审查原文入库',`import-review:${item.asset_id}`):btn('调整归类',`taxonomy-assignment:${item.asset_id}`)}${btn('阅读资料',`asset:${item.asset_id}`)}</div></article>`;}):empty('暂无匹配建议','调整关键词，或先查看并完善词表。')}</div>`;
  }

  async function loadSuggestions() {
    const result=await api('/api/taxonomy/suggestions');
    state.taxonomySuggestions=Array.isArray(result)?result:result.items||[];
    const available=new Set(state.taxonomySuggestions.filter(item=>item.status!=='needs_import_review').map(item=>item.asset_id));
    state.taxonomySelected=new Set([...(state.taxonomySelected||[])].filter(id=>available.has(id)));
    if(state.page==='taxonomy'&&$('#taxonomy-suggestions'))$('#taxonomy-suggestions').innerHTML=suggestionRows();
  }

  function editTerm(group,id='') {
    const item=(draftCatalog()[group]||[]).find(term=>term.id===id)||{id:'',name:'',aliases:[],direction_ids:[]};
    dialog((id?'编辑':'新增')+(group==='directions'?'方向':'主题'),`<form id="taxonomy-term-form"><input type="hidden" name="group" value="${esc(group)}"><input type="hidden" name="id" value="${esc(id)}"><input type="hidden" name="revision" value="${esc(taxonomyData().revision||0)}"><label class="field">名称<input name="name" required maxlength="120" value="${esc(item.name)}"></label><label class="field">别名（每行一个）<textarea name="aliases" rows="4">${esc((item.aliases||[]).join('\n'))}</textarea></label>${group==='topics'?`<fieldset><legend>关联方向</legend>${items(draftCatalog().directions,d=>`<label class="check-label"><input type="checkbox" name="direction_ids" value="${esc(d.id)}" ${item.direction_ids?.includes(d.id)?'checked':''}>${esc(d.name)}</label>`)}</fieldset>`:''}<p class="muted">保存仅更新分类草案，正式分类在审查后生效。</p><div class="toolbar">${btn('取消','close')}${id?btn('从草案移除',`taxonomy-remove:${group}:${id}`):''}<button class="button primary" type="submit">保存草案</button></div></form>`);
  }

  function editAssignment(id) {
    const item=state.taxonomyEdits?.[id]||state.taxonomySuggestions.find(entry=>entry.asset_id===id);
    if(!item)throw new Error('归类建议已变化，请刷新');
    dialog('调整资料归类',`<form id="taxonomy-assignment-form"><input type="hidden" name="id" value="${esc(id)}"><p>${esc(item.title||id)}</p><fieldset><legend>方向</legend>${items(draftCatalog().directions,d=>`<label class="check-label"><input type="checkbox" name="direction_ids" value="${esc(d.id)}" ${item.direction_ids?.includes(d.id)?'checked':''}>${esc(d.name)}</label>`)}</fieldset><fieldset><legend>主题</legend><div class="input-list">${items(draftCatalog().topics,t=>`<label class="check-label"><input type="checkbox" name="topic_ids" value="${esc(t.id)}" ${item.topic_ids?.includes(t.id)?'checked':''}>${esc(t.name)}</label>`)}</div></fieldset><label class="field">关联已有知识点（可多选）<select multiple name="concept_ids" size="7">${options((state.data.concepts||[]).map(c=>({...c,name:title(c)})),item.concept_ids||[])}</select></label><p class="muted">本次调整会随选中归类一起提交审查。</p><div class="toolbar">${btn('取消','close')}<button class="button primary" type="submit">保留本次调整</button></div></form>`);
  }

  async function reviewTaxonomy(catalogOnly=false) {
    const selected=[...(state.taxonomySelected||[])].map(id=>state.taxonomyEdits?.[id]||state.taxonomySuggestions?.find(item=>item.asset_id===id)).filter(Boolean);
    if(!catalogOnly&&!selected.length)throw new Error('请先选择要审查的资料');
    const result=await api('/api/taxonomy/review',{expected_revision:taxonomyData().revision,include_catalog:catalogOnly||state.taxonomyIncludeCatalog!==false,assignments:catalogOnly?[]:selected.map(({asset_id,direction_ids,topic_ids,concept_ids})=>({asset_id,direction_ids,topic_ids,concept_ids:concept_ids||[]}))});
    await refreshData();await openTask(result.id||result.task_id);notice('分类候选已生成，请预览差异后选择保存');
  }

  document.addEventListener('click',async event=>{
    const target=event.target.closest('[data-action]');if(!target)return;const action=target.dataset.action;
    try{
      if(action==='clues-active'||action==='clues-archived'){state.clueArchived=action==='clues-archived';render();}
      else if(action.startsWith('clue-edit:'))editClue(clue(action.slice(10)));
      else if(action.startsWith('clue-analyze:'))analyzeClue(clue(action.slice(13)));
      else if(action.startsWith('clue-archive:')){const item=clue(action.slice(13));await api('/api/research/update',{id:item.id,expected_revision:item.research_revision||0,archived:!item.research_archived});await refreshData();render();notice(item.research_archived?'线索已恢复':'线索已归档，可随时恢复');}
      else if(action==='taxonomy-refresh'){await refreshData();state.taxonomyEdits={};state.taxonomySelected=new Set();await loadSuggestions();render();}
      else if(action.startsWith('taxonomy-add:'))editTerm(action.slice(13));
      else if(action.startsWith('taxonomy-term:')){const [,group,id]=action.split(':');editTerm(group,id);}
      else if(action.startsWith('taxonomy-remove:')){const [,group,id]=action.split(':'),catalog=clone(draftCatalog());catalog[group]=catalog[group].filter(item=>item.id!==id);await api('/api/taxonomy/draft',{catalog,expected_revision:taxonomyData().revision});closeDialog();await refreshData();state.taxonomySuggestions=null;render();await loadSuggestions();notice('已从草案移除');}
      else if(action.startsWith('taxonomy-assignment:'))editAssignment(action.slice(20));
      else if(action==='taxonomy-review'||action==='taxonomy-review-catalog')await reviewTaxonomy(action==='taxonomy-review-catalog');
    }catch(error){showError(error);}
  });

  document.addEventListener('submit',async event=>{
    const form=event.target,formId=form.getAttribute('id');if(!['clue-edit-form','clue-analyze-form','taxonomy-term-form','taxonomy-assignment-form'].includes(formId))return;
    event.preventDefault();const button=$('[type=submit]',form);button.disabled=true;const data=new FormData(form);
    try{
      if(formId==='clue-edit-form'){await api('/api/research/update',{id:data.get('id'),expected_revision:Number(data.get('revision')),title:data.get('title'),note:data.get('note')});closeDialog();await refreshData();render();notice('线索已更新，未启动分析');}
      else if(formId==='clue-analyze-form'){const result=await api('/api/research/analyze',{id:data.get('id'),expected_revision:Number(data.get('revision')),template:data.get('template'),prompt:data.get('prompt')});closeDialog();await refreshData();await openTask(result.id||result.task_id||result.task?.id);notice('分析任务已关联，可在任务中继续讨论和审查');}
      else if(formId==='taxonomy-term-form'){const catalog=clone(draftCatalog()),group=data.get('group'),id=data.get('id')||group.slice(0,-1)+'-'+crypto.randomUUID().slice(0,8),item={id,name:String(data.get('name')).trim(),aliases:String(data.get('aliases')).split('\n').map(s=>s.trim()).filter(Boolean)};if(group==='topics')item.direction_ids=data.getAll('direction_ids');const index=catalog[group].findIndex(term=>term.id===id);if(index<0)catalog[group].push(item);else catalog[group][index]={...catalog[group][index],...item};await api('/api/taxonomy/draft',{catalog,expected_revision:Number(data.get('revision'))});closeDialog();await refreshData();state.taxonomyEdits={};state.taxonomySelected=new Set();state.taxonomySuggestions=null;render();await loadSuggestions();notice('分类草案已保存，正式标签保持待审查');}
      else{const id=data.get('id'),original=state.taxonomySuggestions.find(item=>item.asset_id===id);state.taxonomyEdits||={};state.taxonomyEdits[id]={...original,direction_ids:data.getAll('direction_ids'),topic_ids:data.getAll('topic_ids'),concept_ids:data.getAll('concept_ids')};state.taxonomySelected||=new Set();state.taxonomySelected.add(id);closeDialog();render();notice('调整已保留，请提交选中归类审查');}
    }catch(error){showError(error);}finally{button.disabled=false;}
  });
  document.addEventListener('change',event=>{if(event.target.dataset.taxonomyAsset){state.taxonomySelected||=new Set();event.target.checked?state.taxonomySelected.add(event.target.dataset.taxonomyAsset):state.taxonomySelected.delete(event.target.dataset.taxonomyAsset);$('#taxonomy-selected-count').textContent=state.taxonomySelected.size;}if(event.target.id==='taxonomy-include-catalog')state.taxonomyIncludeCatalog=event.target.checked;});
  document.addEventListener('input',event=>{if(event.target.id==='taxonomy-query'){state.taxonomyQuery=event.target.value;$('#taxonomy-suggestions').innerHTML=suggestionRows();}});

  return {taxonomy,clueInbox,loadSuggestions,refreshClues,classificationBadges};
})();
