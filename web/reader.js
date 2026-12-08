'use strict';

window.FrontierReader = (() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const uid = () => crypto.randomUUID();
  const button = (label, action, extra = '') => `<button type="button" class="button ${extra}" data-reader="${esc(action)}">${esc(label)}</button>`;
  const states = {queued:'待读',reading:'阅读中',read:'已读',paused:'暂存'};
  let config, doc, assetId = '', mode = 'analysis', controller, activeAttachment, root, article;
  let selection, activeNote = '', draft, noteFilter = '', noteQuery = '', returnURL = '/', returnScroll = 0;
  let generation = 0, pdfGeneration = 0, positionTimer, downloadTimer, scrollTimer, uploading = false;
  let ranges = [], replies = {}, pendingSaves = 0, readingState = 'queued';
  const fontSizes = [['小五',9],['五号',10.5],['小四',12],['四号',14],['小三',15],['三号',16],['小二',18],['二号',22]];
  const defaults = {size:14*4/3,width:840,lineHeight:1.85,toc:true,notes:false,ratio:55};
  let settings = {...defaults};
  try { settings = {...defaults,...JSON.parse(localStorage.getItem('frontierlab-reader-settings') || '{}')}; } catch {}
  const api = (path, data) => config.api('/api/reading/' + path, data);
  const notify = (text, error = false) => config.notify(text, error);
  const draftKey = () => 'frontierlab-reading-draft:' + assetId;
  const repliesKey = () => 'frontierlab-reading-replies:' + assetId;
  function saveDraft() { try { if(draft)localStorage.setItem(draftKey(), JSON.stringify(draft));else localStorage.removeItem(draftKey()); } catch { notify('草稿只能保留到本次页面关闭，请及时保存。', true); } }
  function saveReplies() { try { if(Object.keys(replies).length)localStorage.setItem(repliesKey(),JSON.stringify(replies));else localStorage.removeItem(repliesKey()); } catch { notify('回复草稿无法持久保存，请及时提交。',true); } }
  function rememberSettings() { try { localStorage.setItem('frontierlab-reader-settings', JSON.stringify(settings)); } catch {} applySettings(); }
  function applySettings() {
    if(!root)return;
    root.style.setProperty('--reading-size', settings.size + 'px');
    root.style.setProperty('--reading-width', settings.width + 'px');
    root.style.setProperty('--reading-line-height', settings.lineHeight);
    root.style.setProperty('--reading-ratio', settings.ratio + '%');
    root.classList.toggle('hide-toc', !settings.toc);root.classList.toggle('hide-notes', !settings.notes);
  }
  function saveStatus(text, error = false) { const el=$('#reader-save');if(el){el.textContent=text;el.classList.toggle('save-error',error);} }
  function currentPosition(type = 'markdown') { return (doc.positions || []).find(p => p.type === type && (type !== 'pdf' || p.attachment_id === activeAttachment?.id)) || (doc.position?.type === type ? doc.position : {}); }
  async function persistPosition(extra = {}) {
    if(!doc || !article)return;
    if(mode==='source'&&controller){try{await api('position',{...controller.getPosition(),asset_id:assetId,reading_state:readingState,...extra});saveStatus('PDF 位置已保存');}catch(error){saveStatus(error.message,true);}return;}
    const headings=$$('h1[id],h2[id],h3[id],h4[id]',article), top=article.getBoundingClientRect().top;
    const heading=[...headings].reverse().find(h=>h.getBoundingClientRect().top<=top+100);
    const pane=$('#reader-analysis-pane'),max=Math.max(1,pane.scrollHeight-pane.clientHeight);
    const value={asset_id:assetId,type:'markdown',source_hash:doc.source_hash,heading:heading?.id||'',scroll_top:pane.scrollTop,progress:Math.min(1,pane.scrollTop/max),reading_state:readingState,...extra};
    try { await api('position', value);saveStatus('阅读位置已保存'); } catch(error) { saveStatus(error.message,true); }
  }
  function schedulePosition(extra) { clearTimeout(positionTimer);positionTimer=setTimeout(()=>persistPosition(extra),650); }
  function updateURL(next, anchor = '') {
    const params=new URLSearchParams({view:next});if(activeAttachment)params.set('attachment',activeAttachment.id);
    history.replaceState(history.state,'','/read/'+encodeURIComponent(assetId)+'?'+params+(anchor?'#'+encodeURIComponent(anchor):''));
  }
  async function open(id, options = {}) {
    if(!config)return;
    const split=id.indexOf('#'),identifier=split<0?id:id.slice(0,split),heading=split<0?'':id.slice(split+1);
    if(!location.pathname.startsWith('/read/')) { returnURL=location.pathname+location.search+location.hash;returnScroll=scrollY;try{sessionStorage.setItem('frontierlab-reader-return',JSON.stringify({url:returnURL,scroll:returnScroll}));}catch{} }
    if(options.history!==false)history.pushState({reader:true},'', '/read/'+encodeURIComponent(identifier)+'?view='+(options.view||'analysis')+(heading?'#'+encodeURIComponent(heading):''));
    await load(identifier,options.view||'analysis',heading);
  }
  async function fromURL() {
    const id=decodeURIComponent(location.pathname.slice('/read/'.length));
    const params=new URLSearchParams(location.search);
    if(doc && assetId===id){
      const requested=doc.attachments.find(a=>a.id===params.get('attachment'));
      if(requested&&requested.id!==activeAttachment?.id){activeAttachment=requested;controller?.destroy();controller=null;renderSources();}
      await setMode(params.get('view')||'analysis',false);await locateURL(params);if(location.hash)locateHeading(decodeURIComponent(location.hash.slice(1)));return;
    }
    try{const saved=JSON.parse(sessionStorage.getItem('frontierlab-reader-return')||'null');if(saved){returnURL=saved.url;returnScroll=saved.scroll;}}catch{}
    await load(id,params.get('view')||'analysis',decodeURIComponent(location.hash.slice(1)));
  }
  async function load(id,next,heading) {
    leave();const token=++generation;assetId=id;
    document.body.classList.add('reader-open');$('#content').innerHTML='<p class="reader-loading" role="status">正在读取正文、原稿与个人批注…</p>';
    try {
      const result=await api('document?id='+encodeURIComponent(id));if(token!==generation)return;doc=result;
      const attachment=new URLSearchParams(location.search).get('attachment');activeAttachment=doc.attachments.find(a=>a.id===attachment)||doc.attachments.find(a=>a.available!==false)||doc.attachments[0];
      readingState=doc.position?.reading_state||'queued';if(readingState==='queued')readingState='reading';
      try{draft=JSON.parse(localStorage.getItem(draftKey())||'null');}catch{draft=null;}
      try{replies=JSON.parse(localStorage.getItem(repliesKey())||'{}');}catch{replies={};}
      render();await setMode(next,false);if(token!==generation)return;
      if(heading)locateHeading(heading);else {const pos=currentPosition();requestAnimationFrame(()=>{const pane=$('#reader-analysis-pane');if(pane)pane.scrollTop=pos.scroll_top||0;});}
      if(draft){settings.notes=true;applySettings();renderNotes();notify('已恢复此文档的未提交草稿。');}
      await locateURL(new URLSearchParams(location.search));
      if(mode==='analysis'||!controller)schedulePosition();
    }catch(error){if(token===generation){$('#content').innerHTML='<section class="reader-error"><h1>暂时无法打开资料</h1><p>'+esc(error.message)+'</p>'+button('返回知识库','back')+'</section>';notify(error.message,true);}}
  }
  async function locateURL(params) {
    const note=doc?.annotations.find(n=>n.id===params.get('note'));
    if(note){await locateNote(note);return;}
    const page=Number(params.get('page'));
    if(params.has('page')&&Number.isInteger(page)&&page>0&&activeAttachment){
      if(mode==='analysis')await setMode('source',false);
      controller?.goTo({type:'pdf',attachment_id:activeAttachment.id,source_hash:activeAttachment.sha256,page_index:page-1});
    }
  }
  function leave() {
    generation++;pdfGeneration++;controller?.destroy();controller=null;
    clearTimeout(positionTimer);clearTimeout(scrollTimer);clearTimeout(downloadTimer);
    if(draft)saveDraft();if(doc)saveReplies();document.body.classList.remove('reader-open','reader-focus');
    if(window.CSS?.highlights)for(const name of ['reader-yellow','reader-green','reader-blue'])CSS.highlights.delete(name);
    doc=null;root=null;article=null;ranges=[];selection=null;draft=null;activeNote='';replies={};
  }
  function back() {
    const url=returnURL.startsWith('/')&&!returnURL.startsWith('//')?returnURL:'/#page=library',scroll=returnScroll;
    if(doc)persistPosition();leave();history.pushState(null,'',url);config.onLeave();requestAnimationFrame(()=>window.scrollTo(0,scroll));
  }
  function render() {
    const asset=doc.asset,title=asset.title||asset.short_name||assetId;
    const original=asset.scope==='inbox'||asset.metadata?.import_id;
    $('#content').innerHTML=`<section id="reader-workspace" class="reading-workspace" aria-label="文档阅读工作台">
      <header class="reader-header"><div class="reader-breadcrumb">${button('← 返回知识库','back')}<span title="${esc(title)}">${esc(title)}</span></div><div class="reader-actions">${button('⌕ 文内搜索','search')}${button('Aa 阅读设置','settings')}${button('目录','toc')}${button('批注','notes')}${button('专注 F','focus')}${button('全屏','fullscreen')}${button('打印分析','print')}</div></header>
      <div class="reader-modebar"><div role="tablist" aria-label="阅读模式">${[['analysis','分析笔记'],['source','PDF 原文'],['split','对照阅读']].map(([k,v])=>`<button type="button" role="tab" data-reader="mode:${k}" id="reader-mode-${k}">${v}</button>`).join('')}</div><div class="reader-source-status" id="reader-source-status"></div><select id="reader-state" aria-label="阅读状态">${Object.entries(states).map(([k,v])=>`<option value="${k}"${readingState===k?' selected':''}>${v}</option>`).join('')}</select>${button('＋ 书签','bookmark')}${button('评论','comment')}${button('切换对照文档','swap','reader-swap')}</div>
      <div class="reader-search" id="reader-search" hidden><label>搜索正文 <input id="reader-find" type="search" placeholder="输入要查找的文字"></label>${button('下一处','find-next')}<span id="reader-find-count" role="status"></span>${button('关闭','search')}</div>
      <div class="reader-settings" id="reader-settings" hidden><label>字号 <select id="reader-size">${fontSizes.map(([label,pt])=>`<option value="${pt*4/3}"${Math.abs(pt*4/3-settings.size)<.01?' selected':''}>${label} · ${pt} 磅</option>`).join('')}${fontSizes.some(([,pt])=>Math.abs(pt*4/3-settings.size)<.01)?'':`<option value="${settings.size}" selected>${Math.round(settings.size*75)/100} 磅（原设置）</option>`}</select></label><label>版心 <select id="reader-width">${[720,840,960].map(n=>`<option value="${n}"${n===settings.width?' selected':''}>${n}px</option>`).join('')}</select></label><label>行距 <select id="reader-line-height">${[1.6,1.85,2.1].map(n=>`<option value="${n}"${n===settings.lineHeight?' selected':''}>${n}</option>`).join('')}</select></label>${button('完成','settings')}</div>
      <div class="reader-grid"><nav class="reader-toc" id="reader-toc" aria-label="文档目录"></nav><div class="reader-documents"><div class="reader-source-pane" id="reader-source-pane" hidden><div id="reader-source-manager"></div><div id="reader-pdf"></div></div><div id="reader-divider" class="reader-divider" role="separator" aria-label="调整原稿与分析宽度" aria-orientation="vertical" tabindex="0"></div><section id="reader-analysis-pane" class="reader-analysis-pane" aria-label="分析笔记"><article class="reader-article markdown-body" id="reader-article"></article></section></div><aside class="reader-notes" id="reader-notes" aria-label="个人批注与评论"></aside></div>
      <footer class="reader-footer"><span>原稿 · 分析笔记 · 个人批注独立保存</span><a href="/api/file?id=${encodeURIComponent(assetId)}" target="_blank" rel="noopener">${original?'查看导入原件':'下载分析源码'}</a><a href="/api/reading/export?id=${encodeURIComponent(assetId)}&format=markdown">导出批注 Markdown</a><a href="/api/reading/export?id=${encodeURIComponent(assetId)}&format=json">JSON</a><span id="reader-save" role="status">本地保存，无需模型在线</span></footer>
      <div class="reader-selection-tools" id="reader-selection-tools" hidden>${button('高亮','highlight')}${button('批注','selection-comment')}${button('复制引文','copy-quote')}${button('解释选区','ask')}</div>
    </section>`;
    root=$('#reader-workspace');article=$('#reader-article');article.innerHTML=FrontierRenderer.render(asset.markdown||'',asset.path||'',config.assets());
    const token=generation;
    FrontierRenderer.enhance(article).then(()=>{if(doc&&token===generation){renderTOC();paintAnnotations();}}).catch(error=>{if(token===generation)notify(error.message,true);});
    renderTOC();renderSources();renderNotes();applySettings();setupDivider();
    $('#reader-analysis-pane').addEventListener('scroll',()=>{schedulePosition();clearTimeout(scrollTimer);scrollTimer=setTimeout(highlightTOC,100);},{passive:true});
    article.addEventListener('mouseup',captureSelection);article.addEventListener('keyup',event=>{if(event.key==='Shift')captureSelection();});
    article.addEventListener('click',event=>{const image=event.target.closest('img');if(image){showImage(image);return;}for(const item of ranges){if([...item.range.getClientRects()].some(r=>event.clientX>=r.left&&event.clientX<=r.right&&event.clientY>=r.top&&event.clientY<=r.bottom)){showNote(item.note.id);break;}}});
    paintAnnotations();
  }
  function renderTOC() {
    if(!doc||!article)return;
    const headings=FrontierRenderer.headings(article);
    $('#reader-toc').innerHTML='<div class="reader-sidebar-title"><strong>本文目录</strong>'+button('关闭','toc')+'</div>'+headings.map(h=>`<a href="#${encodeURIComponent(h.id)}" data-reader="heading:${esc(h.id)}" style="--heading-depth:${Math.min(3,h.level-1)}">${esc(h.text)}</a>`).join('')+'<div class="reader-bookmarks"><strong>书签</strong>'+(doc.bookmarks||[]).map(b=>`<div>${button(b.title||b.label||b.anchor?.heading||'阅读位置','goto-bookmark:'+b.id)}${button('×','delete-bookmark:'+b.id)}</div>`).join('')+'</div>';
  }
  function highlightTOC() { if(!article)return;const y=$('#reader-analysis-pane').getBoundingClientRect().top+100;const h=[...$$('h1[id],h2[id],h3[id],h4[id]',article)].reverse().find(x=>x.getBoundingClientRect().top<=y);for(const a of $$('[data-reader^="heading:"]',root))a.classList.toggle('active',a.dataset.reader.slice(8)===h?.id); }
  function locateHeading(id) { const h=document.getElementById(id);if(h&&article?.contains(h)){h.scrollIntoView({block:'start',behavior:'smooth'});updateURL(mode,id);} }
  async function setMode(next,writeURL=true) {
    if(!root)return;mode=['analysis','source','split'].includes(next)?next:'analysis';root.dataset.mode=mode;
    root.classList.remove('source-mobile');$('#reader-source-pane').hidden=mode==='analysis';$('#reader-analysis-pane').hidden=mode==='source';
    for(const key of ['analysis','source','split']){$('#reader-mode-'+key).classList.toggle('active',key===mode);$('#reader-mode-'+key).setAttribute('aria-selected',String(key===mode));}
    if(writeURL)updateURL(mode);if(mode!=='analysis'&&!controller)await mountSource();
  }
  function renderSources() {
    if(!doc)return;const attachments=doc.attachments||[],local=attachments.filter(a=>a.available!==false),candidates=doc.source_candidates||[];
    const sourceURL=doc.asset.metadata?.paper_url||doc.asset.paper_url;
    const links=candidates.filter(c=>/^https?:\/\//i.test(c.url)).map(c=>`<a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.label||'PDF')} · ${esc(c.version||c.url)}</a>`).join('<br>');
    const official=typeof sourceURL==='string'&&/^https?:\/\//i.test(sourceURL)?`<a class="button" href="${esc(sourceURL)}" target="_blank" rel="noopener noreferrer">官方来源 ↗</a>`:'';
    $('#reader-source-status').textContent=local.length?`${local.length} 份原稿已保存本地`:(attachments.length?'原稿文件缺失':candidates.length?'仅在线链接 · 尚未保存原稿':'未关联 PDF 原稿');
    $('#reader-source-manager').innerHTML=`<div class="reader-source-controls">${attachments.length?`<label>原稿版本<select id="reader-attachment">${attachments.map(a=>`<option value="${esc(a.id)}"${a.id===activeAttachment?.id?' selected':''}>${esc(a.version||a.name||a.sha256.slice(0,10))}${a.available===false?' · 文件缺失':''}</option>`).join('')}</select></label>`:''}${official}${button('上传 PDF','upload')}${button('关联在线 PDF','source-link')}${mode==='split'?button('原稿 / 分析','swap'):''}</div>${!activeAttachment||activeAttachment.available===false?`<div class="reader-source-empty"><div class="reader-pdf-symbol">PDF</div><h2>${attachments.length?'本地原稿文件缺失':'这篇原稿还没有保存到本地'}</h2><p>现有分析笔记可以继续阅读。获取或上传原稿后，这里支持原文搜索、缩放和批注。</p>${candidates.length?`<label>可用来源<select id="reader-source-url">${candidates.map(c=>`<option value="${esc(c.url)}" data-version="${esc(c.version||'')}">${esc(c.label||c.version||c.url)}</option>`).join('')}</select></label>${button('获取这篇原稿','download','primary')}`:''}${button('上传并关联','upload')}<p class="muted">只下载当前一篇到本地，不同步到 Git；来源、版本和校验值会保留。</p></div>`:''}${links?`<details class="reader-source-links"><summary>原稿下载链接 · PDF 仅保存在本地，不同步 Git</summary>${links}</details>`:''}<p id="reader-download-status" role="status"></p><input type="file" id="reader-upload" accept="application/pdf,.pdf" hidden>`;
    $('#reader-upload').addEventListener('change',uploadPDF);
  }
  async function mountSource() {
    const current=++pdfGeneration;controller?.destroy();controller=null;
    const node=$('#reader-pdf');if(!node)return;node.replaceChildren();if(!activeAttachment||activeAttachment.available===false)return;
    node.innerHTML='<p role="status">正在打开本地 PDF…</p>';
    try {
      const {mountPDF}=await import('/pdf-reader.js');if(current!==pdfGeneration||!root)return;
      node.replaceChildren();const id=assetId,mounted=await mountPDF(node,{url:'/api/reading/file?id='+encodeURIComponent(activeAttachment.id),attachment:activeAttachment,position:currentPosition('pdf'),annotations:doc.annotations.filter(n=>!n.deleted&&n.attachment_id===activeAttachment.id),
        onSelection:value=>{if(current!==pdfGeneration)return;selection=value;showSelectionTools(value.rect);},
        onPosition:pos=>{if(current!==pdfGeneration||mode==='analysis')return;const url=new URL(location.href);url.searchParams.set('page',pos.page_index+1);history.replaceState(history.state,'',url);clearTimeout(positionTimer);positionTimer=setTimeout(()=>api('position',{...pos,asset_id:id,reading_state:readingState}).then(()=>saveStatus('PDF 位置已保存')).catch(e=>saveStatus(e.message,true)),650);},
        onNavigate:note=>{if(note?.id)showNote(note.id);},onError:error=>notify(error.message||String(error),true)});
      if(current!==pdfGeneration)mounted.destroy();else controller=mounted;
    }catch(error){if(current===pdfGeneration){node.innerHTML='<p class="reader-error">'+esc(error.message)+' · 可下载原稿后使用其他阅读器。</p>';notify(error.message,true);}}
  }
  function textNodes() { const list=[],walk=document.createTreeWalker(article,NodeFilter.SHOW_TEXT,{acceptNode:node=>node.parentElement.closest('script,style,button,.katex-mathml')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT});while(walk.nextNode())list.push(walk.currentNode);return list; }
  function articleText() { return textNodes().map(n=>n.textContent).join(''); }
  function offsets(range) { let offset=0,start=-1,end=-1;for(const node of textNodes()){if(node===range.startContainer)start=offset+range.startOffset;if(node===range.endContainer)end=offset+range.endOffset;offset+=node.length;}return {start,end}; }
  function makeRange(start,end) { const range=document.createRange();let offset=0,started=false;for(const n of textNodes()){if(!started&&start<=offset+n.length){range.setStart(n,Math.max(0,start-offset));started=true;}if(started&&end<=offset+n.length){range.setEnd(n,Math.max(0,end-offset));return range;}offset+=n.length;}return null; }
  function captureSelection() {
    const sel=getSelection();if(!sel?.rangeCount||sel.isCollapsed)return;const range=sel.getRangeAt(0);if(!article.contains(range.commonAncestorContainer))return;
    const quote=sel.toString().trim();if(!quote)return;const {start,end}=offsets(range);if(start<0||end<0){notify('此选区包含复杂公式，请使用章节评论或复制公式源码。');return;}
    const text=articleText(),node=range.startContainer.parentElement;
    const headings=$$('h1[id],h2[id],h3[id],h4[id]',article),heading=[...headings].reverse().find(h=>h===node||Boolean(h.compareDocumentPosition(node)&Node.DOCUMENT_POSITION_FOLLOWING));
    selection={anchor:{type:'markdown',source_hash:doc.source_hash,heading:heading?.id||'',exact:text.slice(start,end),prefix:text.slice(Math.max(0,start-60),start),suffix:text.slice(end,end+60),start,end},quote};
    showSelectionTools(range.getBoundingClientRect());
  }
  function showSelectionTools(rect) { const bar=$('#reader-selection-tools');if(!bar)return;bar.hidden=false;bar.style.left=Math.max(8,Math.min(innerWidth-290,rect?.left??rect?.x??innerWidth/2))+'px';bar.style.top=Math.max(8,Math.min(innerHeight-70,(rect?.top??rect?.y??250)-48))+'px'; }
  function anchorRange(note, candidate = false) {
    const anchor=note.anchor||{};if(anchor.type!=='markdown')return null;const text=articleText(),quote=anchor.exact||note.quote;if(!quote)return null;
    if(anchor.source_hash!==doc.source_hash&&!candidate)return null;
    if(anchor.source_hash===doc.source_hash&&Number.isInteger(anchor.start)&&text.slice(anchor.start,anchor.end)===quote)return makeRange(anchor.start,anchor.end);
    let starts=[],index=text.indexOf(quote);while(index>=0){const prefix=text.slice(Math.max(0,index-(anchor.prefix||'').length),index),suffix=text.slice(index+quote.length,index+quote.length+(anchor.suffix||'').length);if((!anchor.prefix||prefix===anchor.prefix)&&(!anchor.suffix||suffix===anchor.suffix))starts.push(index);index=text.indexOf(quote,index+1);}
    return starts.length===1?makeRange(starts[0],starts[0]+quote.length):null;
  }
  function paintAnnotations() {
    if(!article||!doc)return;ranges=[];const groups={yellow:[],green:[],blue:[]};
    for(const note of doc.annotations.filter(n=>!n.deleted)){const range=anchorRange(note);if(range){ranges.push({note,range});(groups[note.color]||groups.yellow).push(range);}}
    if(window.Highlight&&CSS.highlights)for(const [color,list] of Object.entries(groups))CSS.highlights.set('reader-'+color,new Highlight(...list));
    controller?.setAnnotations(doc.annotations.filter(n=>!n.deleted&&n.attachment_id===activeAttachment?.id));
  }
  function needsRelocation(note) { const anchor=note.anchor||{};if(anchor.type==='document')return false;if(anchor.type==='pdf')return !doc.attachments.some(a=>a.id===note.attachment_id&&a.sha256===anchor.source_hash);return !anchorRange(note); }
  function renderNotes() {
    if(!doc||!root)return;
    const notes=doc.annotations.filter(n=>noteFilter==='deleted'?n.deleted:!n.deleted).filter(n=>noteFilter!=='unresolved'||!n.resolved).filter(n=>noteFilter!=='relocate'||needsRelocation(n)).filter(n=>!noteQuery||[n.quote,n.body,...(n.tags||[]),...(n.replies||[]).map(r=>r.body)].join(' ').toLowerCase().includes(noteQuery.toLowerCase()));
    $('#reader-notes').innerHTML=`<div class="reader-sidebar-title"><strong>思考留在原文旁</strong>${button('关闭','notes')}</div><div class="reader-note-controls"><input id="reader-note-query" type="search" aria-label="搜索批注" placeholder="搜索评论、引文、标签" value="${esc(noteQuery)}"><select id="reader-note-filter" aria-label="批注筛选">${[['','全部'],['unresolved','未解决'],['relocate','待定位'],['deleted','已删除']].map(([v,t])=>`<option value="${v}"${noteFilter===v?' selected':''}>${t}</option>`).join('')}</select></div>${notes.length?notes.map(noteCard).join(''):'<p class="reader-empty">暂无符合条件的批注。选中文字，或写一条整篇评论。</p>'}${button('＋ 写一条文档评论','comment')}<div id="reader-editor"></div>`;
    renderEditor();
  }
  function noteCard(n) {
    const anchor=n.anchor||{},position=anchor.type==='pdf'?`PDF 第 ${Number(anchor.page_index)+1} 页`:anchor.type==='markdown'?(anchor.heading||'分析段落'):'整篇文档';
    return `<section class="reader-note-card${activeNote===n.id?' active':''}" data-note="${esc(n.id)}"><div class="reader-note-meta"><span>我 · ${esc(n.kind||'理解')}</span><time>${esc((n.updated_at||n.created_at||'').slice(0,16).replace('T',' '))}</time><span>${n.resolved?'已解决':'待处理'}</span></div>${n.quote?`<blockquote>${esc(n.quote)}</blockquote>`:''}<p class="reader-note-body">${esc(n.body)}</p><small>${esc(position)}${needsRelocation(n)?' · 待重新定位':''}</small>${n.tags?.length?`<p class="reader-note-tags">${n.tags.map(t=>'<span>'+esc(t)+'</span>').join('')}</p>`:''}<div class="reader-note-footer">${anchor.type!=='document'?button('回到原文','locate:'+n.id):''}${anchor.type==='markdown'&&needsRelocation(n)&&anchorRange(n,true)?button('确认重新定位','relocate:'+n.id):''}${!n.deleted?button('回复','reply:'+n.id)+button('编辑','edit:'+n.id)+button(n.resolved?'重新打开':'解决','resolve:'+n.id):''}${button(n.deleted?'恢复':'删除','delete:'+n.id)}${n.quote||n.body?button('问 AI','ask-note:'+n.id):''}</div>${(n.replies||[]).map(r=>`<div class="reader-reply"><small>${r.role==='assistant'?'AI':'我'} · ${esc((r.created_at||'').slice(0,16))}</small><p>${esc(r.body)}</p>${r.task_id?`<button type="button" class="text-link" data-reader="task:${esc(r.task_id)}">查看关联任务</button>`:''}</div>`).join('')}${Object.hasOwn(replies,n.id)?`<form class="reader-reply-form" data-note="${esc(n.id)}"><label>回复<textarea name="body" required maxlength="1000">${esc(replies[n.id])}</textarea></label><button class="button" type="submit">保存回复</button></form>`:''}</section>`;
  }
  function renderEditor() {
    const node=$('#reader-editor');if(!node)return;
    node.innerHTML=draft?`<form id="reader-note-form"><h3>${draft.id?'编辑批注':'我的批注'}</h3>${draft.quote?`<blockquote>${esc(draft.quote)}</blockquote>`:'<p class="muted">整篇文档评论</p>'}<label>类型<select name="kind">${['理解','疑问','纠错','实验想法'].map(v=>`<option${draft.kind===v?' selected':''}>${v}</option>`).join('')}</select></label><label>高亮颜色<select name="color">${[['yellow','黄色'],['green','绿色'],['blue','蓝色']].map(([v,t])=>`<option value="${v}"${draft.color===v?' selected':''}>${t}</option>`).join('')}</select></label><label>评论<textarea name="body" rows="5" maxlength="3000" placeholder="写下理解、疑问或需要核实的地方…">${esc(draft.body||'')}</textarea></label><label>标签（逗号分隔）<input name="tags" value="${esc((draft.tags||[]).join(', '))}" maxlength="300"></label><p id="reader-note-error" role="alert"></p><div class="reader-editor-actions">${button('取消','cancel-draft')}<button class="button primary" type="submit">保存批注</button></div><small>草稿保存在此浏览器；保存后进入本地运行库，不改分析正文。</small></form>`:'';
  }
  function editNote(value) {
    if(draft&&JSON.stringify(draft.anchor)!==JSON.stringify(value.anchor)&&draft.body){settings.notes=true;applySettings();renderNotes();notify('请先保存或取消当前草稿，再开始另一条批注。');return false;}
    draft={operation_id:uid(),body:'',color:'yellow',kind:'理解',tags:[],...value};saveDraft();settings.notes=true;rememberSettings();renderNotes();$('#reader-editor textarea')?.focus();
    return true;
  }
  function showNote(id) { activeNote=id;settings.notes=true;applySettings();renderNotes();$('.reader-note-card[data-note="'+CSS.escape(id)+'"]')?.scrollIntoView({block:'nearest'}); }
  async function refreshDocument() {
    const id=assetId,result=await api('document?id='+encodeURIComponent(id));if(!doc||id!==assetId)return;doc=result;activeAttachment=doc.attachments.find(a=>a.id===activeAttachment?.id)||doc.attachments.find(a=>a.available!==false)||doc.attachments[0];renderNotes();renderTOC();paintAnnotations();
  }
  async function locateNote(note) {
    const anchor=note.anchor;if(anchor.type==='pdf'){
      const previous=activeAttachment?.id;activeAttachment=doc.attachments.find(a=>a.id===note.attachment_id);if(!activeAttachment||activeAttachment.sha256!==anchor.source_hash){notify('此批注属于其他原稿版本，请重新关联该版本。',true);return;}if(previous!==activeAttachment.id){controller?.destroy();controller=null;}renderSources();await setMode('source');if(!controller)await mountSource();controller?.goTo(anchor);
    }else if(anchor.type==='markdown'){
      await setMode('analysis');if(!anchor.exact&&!note.quote&&!note.id){if(anchor.heading)locateHeading(anchor.heading);else $('#reader-analysis-pane').scrollTop=0;if(note.id)showNote(note.id);return;}const range=anchorRange(note);if(!range){showNote(note.id);const candidate=anchorRange(note,true);if(candidate){candidate.startContainer.parentElement.scrollIntoView({block:'center'});notify('原文版本已变化。找到候选位置，请核对后确认重新定位。');}else notify('原文已变化，引用无法唯一匹配；批注仍保留。',true);return;}range.startContainer.parentElement.scrollIntoView({block:'center',behavior:'smooth'});
    }showNote(note.id);
  }
  async function uploadPDF(event) {
    const file=event.target.files[0];if(!file||uploading)return;if(file.size>20*1024*1024){notify('PDF 单文件上限 20MB。',true);return;}
    const id=assetId,token=generation;uploading=true;saveStatus('正在校验并保存 PDF…');try {
      const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let offset=0;offset<bytes.length;offset+=32768)binary+=String.fromCharCode(...bytes.subarray(offset,offset+32768));
      const result=await api('upload',{asset_id:id,name:file.name,data:btoa(binary),version:file.name.slice(0,128),operation_id:uid()});if(token!==generation)return;await refreshDocument();if(token!==generation)return;activeAttachment=doc.attachments.find(a=>a.id===result.id)||activeAttachment;renderSources();await mountSource();if(token!==generation)return;updateURL(mode);notify('PDF 已保存，原稿和批注将一同纳入备份。');
    }catch(error){notify(error.message,true);saveStatus(error.message,true);}finally{uploading=false;}
  }
  async function downloadPDF(url,version='') {
    const id=assetId,token=generation;const result=await api('download',{asset_id:id,url,version});
    async function progress(){if(!doc||token!==generation)return;try{const status=await api('download?id='+encodeURIComponent(result.id));if(token!==generation)return;const label=$('#reader-download-status');if(label)label.textContent=status.error||({queued:'排队获取原稿…',downloading:'正在获取并校验原稿…',running:'正在获取并校验原稿…',succeeded:'原稿已保存',completed:'原稿已保存',complete:'原稿已保存',failed:'获取失败'}[status.status]||status.status);
      if(['succeeded','completed','complete'].includes(status.status)){await refreshDocument();if(token!==generation)return;activeAttachment=doc.attachments.find(a=>a.id===status.attachment?.id)||doc.attachments.at(-1);renderSources();await mountSource();if(token!==generation)return;notify('这篇原稿已保存，可离线阅读。');}
      else if(status.status==='failed')notify(status.error||'获取失败，可重试或上传 PDF。',true);else downloadTimer=setTimeout(progress,900);
    }catch(error){notify(error.message,true);}}
    await progress();
  }
  function sourceLinkDialog() {const dialog=document.createElement('dialog');dialog.className='reader-mini-dialog';dialog.innerHTML='<form><h2>关联 PDF 来源</h2><p>保留来源与版本；只下载这一份原稿。</p><label>PDF 链接<input name="url" type="url" required placeholder="https://arxiv.org/pdf/…"></label><label>版本说明<input name="version" maxlength="200" placeholder="例如 arXiv v3 / 作者幻灯片"></label><div>'+button('取消','dismiss')+'<button class="button primary" type="submit">获取并关联</button></div><p role="alert"></p></form>';document.body.append(dialog);dialog.addEventListener('close',()=>dialog.remove());dialog.addEventListener('click',e=>{if(e.target.closest('[data-reader=dismiss]'))dialog.close();});dialog.addEventListener('submit',async e=>{e.preventDefault();try{const data=new FormData(e.target);await downloadPDF(data.get('url'),data.get('version'));dialog.close();}catch(error){$('p[role=alert]',dialog).textContent=error.message;}});dialog.showModal();$('input',dialog).focus();}
  function showImage(image) {const dialog=document.createElement('dialog');dialog.className='reader-image-dialog';const close=document.createElement('button');close.textContent='关闭图片';close.className='button';close.addEventListener('click',()=>dialog.close());const copy=image.cloneNode();copy.removeAttribute('loading');dialog.append(close,copy);document.body.append(dialog);dialog.addEventListener('close',()=>dialog.remove());dialog.showModal();close.focus();}
  function askDialog(value) {
    const dialog=document.createElement('dialog');dialog.className='reader-mini-dialog';dialog.innerHTML=`<form><h2>解释或核实选中内容</h2><p>以下内容会发送给配置的 Codex 提供方。不会附带整篇正文或其他批注。</p><h3>引文</h3><blockquote>${esc(value.quote||'未选择原文')}</blockquote><label>明确发送的上下文 / 评论<textarea name="context" rows="4" maxlength="8000">${esc(value.body||'')}</textarea></label><label>你的问题<textarea name="prompt" required rows="3" maxlength="8000">解释这段内容，区分已有证据与推断；证据不足时说明缺口。</textarea></label><details><summary>来源与定位</summary><pre>${esc(JSON.stringify({asset_id:assetId,title:doc.asset.title,anchor:value.anchor},null,2))}</pre></details><p id="reader-ai-error" role="alert"></p><div>${button('取消','dismiss')}<button class="button primary" type="submit">发送并创建任务</button></div></form>`;
    const id=assetId;
    document.body.append(dialog);dialog.addEventListener('close',()=>dialog.remove());dialog.addEventListener('click',e=>{if(e.target.closest('[data-reader=dismiss]'))dialog.close();});dialog.addEventListener('submit',async event=>{
      event.preventDefault();const submit=$('button[type=submit]',dialog);submit.disabled=true;
      try {
        const data=new FormData(event.target),task=await api('ai',{asset_id:id,quote:value.quote||'',context:data.get('context'),prompt:data.get('prompt'),anchor:value.anchor});
        if(value.id)try{await api('reply',{asset_id:id,annotation_id:value.id,expected_revision:value.revision,body:'已创建 AI 核实任务，结果请查看关联任务并审查。',task_id:task.id,operation_id:uid()});}catch(error){notify('AI 任务已创建；线程关联未保存：'+error.message,true);}
        dialog.close();if(id===assetId)await refreshDocument();notify('AI 任务已创建，可在 Agent 中心查看进度和结果。');
      }catch(error){$('#reader-ai-error',dialog).textContent=error.message;}finally{submit.disabled=false;}
    });dialog.showModal();$('textarea[name=prompt]',dialog).focus();
  }
  function setupDivider() {
    const divider=$('#reader-divider');divider.addEventListener('pointerdown',event=>{divider.setPointerCapture(event.pointerId);});divider.addEventListener('pointermove',event=>{if(!divider.hasPointerCapture(event.pointerId))return;const rect=$('.reader-documents').getBoundingClientRect();settings.ratio=Math.min(70,Math.max(30,(event.clientX-rect.left)/rect.width*100));applySettings();});divider.addEventListener('pointerup',event=>{divider.releasePointerCapture(event.pointerId);rememberSettings();});divider.addEventListener('keydown',event=>{if(['ArrowLeft','ArrowRight'].includes(event.key)){event.preventDefault();settings.ratio=Math.min(70,Math.max(30,settings.ratio+(event.key==='ArrowLeft'?-2:2)));rememberSettings();}});
  }
  function findText() {const query=$('#reader-find').value;if(!query)return;const text=articleText().toLowerCase(),needle=query.toLowerCase();let offset=Number($('#reader-find').dataset.offset||0),start=text.indexOf(needle,offset);if(start<0)start=text.indexOf(needle);if(start<0){$('#reader-find-count').textContent='没有找到';return;}const range=makeRange(start,start+query.length);if(range){range.startContainer.parentElement.scrollIntoView({block:'center'});getSelection().removeAllRanges();getSelection().addRange(range);}$('#reader-find').dataset.offset=start+query.length;$('#reader-find-count').textContent='找到，继续可跳下一处';}
  async function bookmark() {const pos=mode==='source'?controller?.getPosition():{type:'markdown',source_hash:doc.source_hash,heading:[...$$('h1[id],h2[id],h3[id]',article)].reverse().find(h=>h.getBoundingClientRect().top<$('#reader-analysis-pane').getBoundingClientRect().top+150)?.id||''};if(!pos){notify('请先打开原稿。');return;}await api('bookmark',{asset_id:assetId,attachment_id:pos.attachment_id||null,anchor:pos,title:pos.type==='pdf'?'PDF 第 '+(Number(pos.page_index)+1)+' 页':pos.heading||'正文位置',operation_id:uid()});await refreshDocument();notify('书签已保存。');}
  async function handle(action,event) {
    if(action==='back'){back();return;}if(!root)return;
    if(action.startsWith('mode:'))await setMode(action.slice(5));
    else if(action==='toc'&&innerWidth<=1250){root.classList.toggle('mobile-toc-open');}
    else if(action==='toc'||action==='notes'){settings[action]=!settings[action];rememberSettings();}
    else if(action==='focus')document.body.classList.toggle('reader-focus');
    else if(action==='fullscreen'){if(document.fullscreenElement)await document.exitFullscreen();else await root.requestFullscreen();}
    else if(action==='settings')$('#reader-settings').hidden=!$('#reader-settings').hidden;
    else if(action==='search'){$('#reader-search').hidden=!$('#reader-search').hidden;if(!$('#reader-search').hidden)$('#reader-find').focus();}
    else if(action==='find-next')findText();
    else if(action==='print'){await setMode('analysis');await FrontierRenderer.enhance(article);window.print();}
    else if(action.startsWith('heading:'))locateHeading(action.slice(8));
    else if(action==='comment')editNote({anchor:{type:'document',source_hash:doc.source_hash},quote:''});
    else if(action==='selection-comment'||action==='highlight'){if(!selection)return;const created=editNote({...selection,attachment_id:selection.anchor.type==='pdf'?activeAttachment?.id:null});$('#reader-selection-tools').hidden=true;if(action==='highlight'&&created)await submitNote();}
    else if(action==='cancel-draft'){draft=null;saveDraft();renderEditor();}
    else if(action==='copy-quote'&&selection){await navigator.clipboard.writeText(selection.quote+'\n— '+doc.asset.title+' · '+location.href);notify('引文与来源已复制。');}
    else if(action==='ask'&&selection)askDialog(selection);
    else if(action==='upload')$('#reader-upload').click();
    else if(action==='source-link')sourceLinkDialog();
    else if(action==='download'){const option=$('#reader-source-url').selectedOptions[0];await downloadPDF(option.value,option.dataset.version);}
    else if(action==='swap')root.classList.toggle('source-mobile');
    else if(action==='bookmark')await bookmark();
    else if(action.startsWith('delete-bookmark:')){await api('bookmark',{id:action.slice(16),asset_id:assetId,action:'delete',operation_id:uid()});await refreshDocument();}
    else if(action.startsWith('goto-bookmark:')){const b=doc.bookmarks.find(b=>b.id===action.slice(14));if(b)await locateNote({id:'',anchor:b.anchor,attachment_id:b.attachment_id||b.anchor.attachment_id});}
    else if(action.startsWith('task:')){back();await config.onTask(action.slice(5));}
    else {const split=action.indexOf(':'),kind=action.slice(0,split),id=action.slice(split+1),note=doc.annotations.find(n=>n.id===id);if(!note)return;
      if(kind==='locate')await locateNote(note);
      if(kind==='relocate'){
        const range=anchorRange(note,true);if(!range)throw new Error('无法唯一匹配引用，请重新选择原文并创建批注。');
        const {start,end}=offsets(range),text=articleText();
        await api('annotation/update',{asset_id:assetId,id,expected_revision:note.revision,operation_id:uid(),anchor:{...note.anchor,source_hash:doc.source_hash,start,end,prefix:text.slice(Math.max(0,start-60),start),suffix:text.slice(end,end+60)}});
        await refreshDocument();notify('已确认此批注在当前版本的位置。');
      }
      if(kind==='edit')editNote({...note,operation_id:uid(),expected_revision:note.revision});
      if(kind==='reply'){replies[id]??='';saveReplies();showNote(id);$('.reader-reply-form[data-note="'+CSS.escape(id)+'"] textarea')?.focus();}
      if(kind==='ask-note')askDialog(note);
      if(kind==='resolve'||kind==='delete'){await api('annotation/update',{asset_id:assetId,id,expected_revision:note.revision,operation_id:uid(),...(kind==='resolve'?{resolved:!note.resolved}:{deleted:!note.deleted})});await refreshDocument();notify(kind==='delete'?(note.deleted?'批注已恢复。':'批注已删除，可在已删除列表恢复。'):'批注状态已保存。');}
    }
  }
  async function submitNote() {
    if(!draft||pendingSaves)return;
    if(!draft.body?.trim()&&!draft.quote?.trim()&&!draft.anchor?.quads?.length){notify('请填写评论，或选择原文/区域后保存。',true);return;}
    const snapshot=JSON.stringify(draft),savedDraft=JSON.parse(snapshot),id=assetId,key=draftKey();pendingSaves++;saveStatus('正在保存批注…');
    try {const payload={...savedDraft,asset_id:id};if(payload.id)payload.expected_revision=savedDraft.expected_revision??savedDraft.revision;const saved=await api(payload.id?'annotation/update':'annotation',payload);if(id===assetId){if(JSON.stringify(draft)===snapshot){draft=null;saveDraft();}else if(draft?.operation_id===savedDraft.operation_id){Object.assign(draft,{id:saved.id,revision:saved.revision,expected_revision:saved.revision,operation_id:uid()});saveDraft();}await refreshDocument();saveStatus(draft?'已保存提交内容，新修改仍在草稿中':'批注已保存到本地');}else{const stored=localStorage.getItem(key);if(stored===snapshot)localStorage.removeItem(key);else{const newer=JSON.parse(stored||'null');if(newer?.operation_id===savedDraft.operation_id)localStorage.setItem(key,JSON.stringify({...newer,id:saved.id,revision:saved.revision,expected_revision:saved.revision,operation_id:uid()}));}}}
    catch(error){saveStatus(error.message,true);if($('#reader-note-error'))$('#reader-note-error').textContent=error.message;notify(error.message,true);throw error;}finally{pendingSaves--;}
  }
  async function desk(node) {
    try {
      const result=await api('desk'),items=result.items||[],notes=result.annotations||[];
      if(!node.isConnected)return;
      const local=items.filter(x=>x.source_status==='local'),recent=items.filter(x=>x.position).sort((a,b)=>(b.updated_at||b.position.updated_at||'').localeCompare(a.updated_at||a.position.updated_at||'')).slice(0,4);
      node.innerHTML=`<div class="page-head"><div><h1>阅读书桌</h1><p>继续上次的思考；阅读、分析和原稿状态分别记录。</p></div><a class="button" href="#page=library">知识库与搜索</a></div><div class="stat-grid">${[['资料',items.length],['本地原稿',local.length],['阅读中',items.filter(x=>x.reading_state==='reading').length],['未解决批注',notes.filter(n=>!n.resolved&&!n.deleted).length]].map(([k,v])=>`<div class="stat-card"><span>${k}</span><strong class="stat-value">${v}</strong></div>`).join('')}</div><h2 class="reader-desk-heading">继续阅读</h2><div class="reader-continue">${recent.length?recent.map(x=>`<a class="panel reader-continue-card" href="/read/${encodeURIComponent(x.asset.id)}?view=${x.position.type==='pdf'?'source':'analysis'}${x.position.attachment_id?'&attachment='+encodeURIComponent(x.position.attachment_id):''}"><h3>${esc(x.asset.title)}</h3><p>${esc(x.position.type==='pdf'?'PDF 第 '+(Number(x.position.page_index)+1)+' 页':x.position.heading||'分析笔记')}</p><small>${x.unresolved_count||0} 条未解决批注 · 继续阅读 ↗</small></a>`).join(''):'<p class="muted">打开一份资料后，这里会保存上次的阅读位置。</p>'}</div><div class="reader-desk-controls"><label>搜索资料 / 批注<input id="reader-desk-query" type="search" placeholder="知识点、引文、评论…"></label><label>阅读状态<select id="reader-desk-state"><option value="">全部</option>${Object.entries(states).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}<option value="missing">缺原稿</option></select></label></div><div id="reader-desk-items"></div><h2 class="reader-desk-heading">批注收件</h2><div id="reader-desk-notes"></div>`;
      function filter(){const q=$('#reader-desk-query').value.toLowerCase(),state=$('#reader-desk-state').value;
        const selected=items.filter(x=>!state||(state==='missing'?x.source_status!=='local':x.reading_state===state)).filter(x=>!q||JSON.stringify(x.asset).toLowerCase().includes(q)||notes.some(n=>n.asset_id===x.asset.id&&JSON.stringify(n).toLowerCase().includes(q)));
        $('#reader-desk-items').innerHTML=`<div class="table-scroll"><table class="reader-queue"><thead><tr><th>资料</th><th>阅读</th><th>原稿</th><th>批注</th><th>操作</th></tr></thead><tbody>${selected.map(x=>`<tr><td><strong>${esc(x.asset.title)}</strong><small>${esc(x.asset.kind||'资料')} · 分析状态 ${esc(x.asset.status||x.asset.metadata?.status||'未标记')}</small></td><td>${esc(states[x.reading_state]||'待读')}</td><td>${x.source_status==='local'?'已保存 '+(x.available_attachment_count||x.attachment_count)+' 份':x.source_status==='missing'?'原稿缺失':'仅在线链接'}</td><td>${x.annotation_count||0}</td><td><a class="button" href="/read/${encodeURIComponent(x.asset.id)}?view=analysis">读分析</a> <a class="button" href="/read/${encodeURIComponent(x.asset.id)}?view=source">${x.source_status==='local'?'读原稿':'获取原稿'}</a> <a class="button" href="/read/${encodeURIComponent(x.asset.id)}?view=split">对照</a></td></tr>`).join('')}</tbody></table></div>`;
        const visible=notes.filter(n=>!n.deleted&&(!n.resolved||q)).filter(n=>!q||JSON.stringify(n).toLowerCase().includes(q)).slice(0,40);$('#reader-desk-notes').innerHTML=visible.length?visible.map(n=>`<section class="panel reader-inbox-note"><h3>${esc(items.find(x=>x.asset.id===n.asset_id)?.asset.title||n.asset_id)}</h3><blockquote>${esc(n.quote||'整篇评论')}</blockquote><p>${esc(n.body)}</p><a href="/read/${encodeURIComponent(n.asset_id)}?view=${n.anchor?.type==='pdf'?'source':'analysis'}${n.attachment_id?'&attachment='+encodeURIComponent(n.attachment_id):''}&note=${encodeURIComponent(n.id)}">查看批注 ↗</a></section>`).join(''):'<p class="muted">没有未解决批注。</p>';
      }$('#reader-desk-query').addEventListener('input',filter);$('#reader-desk-state').addEventListener('change',filter);filter();
    }catch(error){node.textContent=error.message;notify(error.message,true);}
  }
  document.addEventListener('click',event=>{const target=event.target.closest('[data-reader]');if(!target)return;event.preventDefault();handle(target.dataset.reader,event).catch(error=>notify(error.message,true));});
  document.addEventListener('input',event=>{
    if(event.target.closest('#reader-note-form')&&draft){const data=new FormData($('#reader-note-form'));draft.body=data.get('body');draft.kind=data.get('kind');draft.color=data.get('color');draft.tags=String(data.get('tags')||'').split(/[,，]/).map(t=>t.trim()).filter(Boolean);saveDraft();}
    const reply=event.target.closest('.reader-reply-form');if(reply){replies[reply.dataset.note]=event.target.value;saveReplies();}

  });
  document.addEventListener('change',event=>{const id=event.target.id;if(id==='reader-size'){settings.size=Number(event.target.value);rememberSettings();}if(id==='reader-width'){settings.width=Number(event.target.value);rememberSettings();}if(id==='reader-line-height'){settings.lineHeight=Number(event.target.value);rememberSettings();}if(id==='reader-state'){readingState=event.target.value;schedulePosition();}if(id==='reader-note-filter'){noteFilter=event.target.value;renderNotes();}if(id==='reader-note-query'){noteQuery=event.target.value;renderNotes();}if(id==='reader-attachment'){activeAttachment=doc.attachments.find(a=>a.id===event.target.value);renderSources();mountSource().catch(e=>notify(e.message,true));updateURL(mode);}});
  document.addEventListener('submit',async event=>{
    const form=event.target;
    if(form.id==='reader-note-form'){event.preventDefault();try{await submitNote();}catch{}}
    if(form.classList.contains('reader-reply-form')){
      event.preventDefault();const id=form.dataset.note,note=doc.annotations.find(n=>n.id===id),body=replies[id],asset=assetId,key=repliesKey(),submit=$('button[type=submit]',form);submit.disabled=true;
      try{
        await api('reply',{asset_id:asset,annotation_id:id,expected_revision:note.revision,body,operation_id:uid()});
        if(asset===assetId){if(replies[id]===body)delete replies[id];saveReplies();await refreshDocument();notify('回复已保存。');}
        else{const stored=JSON.parse(localStorage.getItem(key)||'{}');if(stored[id]===body){delete stored[id];localStorage.setItem(key,JSON.stringify(stored));}}
      }catch(error){notify(error.message,true);}finally{submit.disabled=false;}
    }
  });
  document.addEventListener('keydown',event=>{if(!root||event.target.closest('input,textarea,select'))return;if(event.key.toLowerCase()==='f'&&!event.ctrlKey&&!event.metaKey&&!event.altKey){event.preventDefault();document.body.classList.toggle('reader-focus');}if(event.key==='Escape'){$('#reader-selection-tools').hidden=true;$('#reader-settings').hidden=true;settings.notes=false;settings.toc=innerWidth>900;applySettings();document.body.classList.remove('reader-focus');}});
  window.addEventListener('beforeunload',event=>{if(pendingSaves){event.preventDefault();event.returnValue='批注正在保存';}});
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&doc)persistPosition();});
  return {configure:value=>{config=value;},open,fromURL,leave,desk};
})();
