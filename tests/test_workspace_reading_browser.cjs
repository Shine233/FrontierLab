const test = require('node:test'), assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const {spawn, spawnSync} = require('node:child_process'), {once} = require('node:events');
const root = path.resolve(__dirname, '..');
const chrome = [process.env.CHROME_BIN, '/usr/bin/google-chrome', '/usr/bin/chromium'].find(file => file && fs.existsSync(file));
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

function pdfFixture(text = 'Selectable PDF needle') {
  const stream = `BT /F1 24 Tf 72 700 Td (${text}) Tj ET`;
  const objects = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R 6 0 R] /Count 2 >>', '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', `<< /Length ${Buffer.byteLength(stream)} >>\nstream\n${stream}\nendstream`, '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>'];
  let data = '%PDF-1.4\n', offsets = [0];
  for (const [index, object] of objects.entries()) { offsets.push(Buffer.byteLength(data)); data += `${index + 1} 0 obj\n${object}\nendobj\n`; }
  const start = Buffer.byteLength(data);
  data += `xref\n0 ${offsets.length}\n0000000000 65535 f \n` + offsets.slice(1).map(offset => `${String(offset).padStart(10, '0')} 00000 n \n`).join('');
  return Buffer.from(data + `trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`);
}

test('reading workspace browser regressions', {skip: !chrome || typeof WebSocket === 'undefined', timeout: 120000}, async t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'frontier-reader-browser-')), library = path.join(dir, 'library'), profile = path.join(dir, 'chrome');
  fs.mkdirSync(path.join(library, 'learning'), {recursive:true});
  fs.writeFileSync(path.join(library, 'learning', 'reader.md'), '---\npdf_url: https://arxiv.org/pdf/2410.12345v2.pdf\n---\n# Reader Fixture\n\n## Section\n\nSelected evidence phrase.\n\nUNSELECTED_SENTINEL_SECRET\n\nInline $x^2$ and display:\n\n$$\\sum_{i=1}^n i$$\n\n```mermaid\ngraph LR\nA[Start] --> B[End]\n```\n');
  fs.writeFileSync(path.join(library, 'learning', 'other.md'), '# Other Fixture\n\nOther document.\n');
  spawnSync('git', ['init', '-q', library]);
  const server = spawn('python3', [path.join(root, 'scripts/serve_workspace.py'), '--port', '0', '--library', library], {cwd:root, stdio:['ignore','pipe','pipe']});
  let output = '', stderr = '', browser, socket;
  server.stdout.on('data', value => output += value); server.stderr.on('data', value => stderr += value);
  const errors = [], external = [];
  try {
    for (let count = 0; count < 200 && !output.includes('http://'); count++) { if (server.exitCode !== null) throw Error(stderr); await pause(30); }
    const url = output.match(/http:\/\/127\.0\.0\.1:\d+/)?.[0]; assert.ok(url, stderr);
    browser = spawn(chrome, ['--headless=new','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--no-first-run','--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], {stdio:'ignore'});
    const portFile = path.join(profile, 'DevToolsActivePort'); for (let count = 0; count < 150 && !fs.existsSync(portFile); count++) await pause(30);
    const port = fs.readFileSync(portFile, 'utf8').split('\n')[0], target = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, {method:'PUT'})).json();
    socket = new WebSocket(target.webSocketDebuggerUrl); await once(socket, 'open');
    let serial = 0; const pending = new Map();
    socket.addEventListener('message', event => { const message = JSON.parse(event.data); if (message.id) { const task = pending.get(message.id); pending.delete(message.id); message.error ? task.reject(Error(JSON.stringify(message.error))) : task.resolve(message.result); } if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails); if (message.method === 'Network.requestWillBeSent') { const address = message.params.request.url; if (/^https?:/.test(address) && !address.startsWith(url + '/')) external.push(address); } });
    const call = (method, params = {}) => new Promise((resolve, reject) => { const id = ++serial; pending.set(id, {resolve, reject}); socket.send(JSON.stringify({id, method, params})); });
    const run = async expression => { const result = await call('Runtime.evaluate', {expression, returnByValue:true, awaitPromise:true}); assert.equal(result.exceptionDetails, undefined, JSON.stringify(result.exceptionDetails)); return result.result.value; };
    const until = async expression => { for (let count = 0; count < 400; count++) { if (await run(expression)) return; await pause(30); } throw Error('Timed out: ' + expression + '\n' + await run('document.body.innerText.slice(-3000)')); };
    const click = selector => run(`document.querySelector(${JSON.stringify(selector)}).click()`);
    const change = (selector, value) => run(`{const element=document.querySelector(${JSON.stringify(selector)});element.value=${JSON.stringify(value)};element.dispatchEvent(new Event('change',{bubbles:true}));}`);
    const selectText = (selector, text) => run(`{const root=document.querySelector(${JSON.stringify(selector)}),walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let node;while(node=walker.nextNode())if(node.textContent.includes(${JSON.stringify(text)}))break;if(!node)throw Error('Selection text missing');const start=node.textContent.indexOf(${JSON.stringify(text)});const range=document.createRange();range.setStart(node,start);range.setEnd(node,start+${text.length});getSelection().removeAllRanges();getSelection().addRange(range);node.parentElement.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));}`);
    const documentData = async () => (await fetch(url+'/api/reading/document?id='+encodeURIComponent('learning/reader.md'))).json();
    await call('Page.enable'); await call('Runtime.enable'); await call('Network.enable'); await call('Emulation.setDeviceMetricsOverride', {width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    await call('Page.navigate', {url}); await until("document.querySelectorAll('.stat-card').length===4");
    await run("api('/api/settings',{paused:true})");
    await t.test('standalone reader refreshes and returns to explore', async () => {
      await run("route('explore');FrontierReader.open('learning/reader.md#section')"); await until("document.querySelector('#reader-article #section')");
      assert.equal(await run("document.querySelector('.reader-source-links a').href"), 'https://arxiv.org/pdf/2410.12345v2.pdf');
      assert.match(await run("document.querySelector('.reader-source-links summary').textContent"), /不同步 Git/);
      assert.match(await run('location.pathname'), /^\/read\//); await call('Page.reload'); await pause(300); await until("document.readyState==='complete' && document.querySelector('#reader-article #section')");
      await click('[data-reader=back]'); await until("!document.querySelector('#reader-workspace')"); assert.match(await run('location.hash'), /page=explore/);
      await run("FrontierReader.open('learning/reader.md')"); await until("document.querySelector('#reader-article #section')");
    });
    await t.test('named point sizes persist and retain earlier pixel settings', async () => {
      await click('[data-reader=settings]');
      assert.equal(await run("document.querySelector('#reader-size').tagName"), 'SELECT');
      assert.match(await run("document.querySelector('#reader-size').textContent"), /小四 · 12 磅/);
      await change('#reader-size', String(20));
      assert.equal(await run("parseFloat(getComputedStyle(document.querySelector('#reader-article')).fontSize)"),20);
      await call('Page.reload'); await pause(300);
      await until("document.querySelector('#reader-size')?.value==='20'");
      await run("{const key='frontierlab-reader-settings',settings=JSON.parse(localStorage.getItem(key));settings.size=18;localStorage.setItem(key,JSON.stringify(settings));}");
      await call('Page.reload'); await pause(300);
      await until("document.querySelector('#reader-size')?.selectedOptions[0]?.textContent==='13.5 磅（原设置）'");
      assert.equal(await run("parseFloat(getComputedStyle(document.querySelector('#reader-article')).fontSize)"),18);
    });
    await t.test('renders real math and diagram', async () => {
      await until("document.querySelector('#reader-article .katex') && document.querySelector('#reader-article iframe[data-rendered=true]')");
      assert.ok(await run("document.querySelectorAll('#reader-article .katex').length >= 2"));
    });
    await t.test('selection annotation persists through reply edit resolve delete and restore', async () => {
      await selectText('#reader-article p', 'Selected evidence phrase'); await until("!document.querySelector('#reader-selection-tools').hidden"); await click('[data-reader=selection-comment]');
      await run("{const field=document.querySelector('#reader-note-form textarea');field.value='Initial note';field.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#reader-note-form').requestSubmit()}");
      await until("document.querySelector('.reader-note-body')?.textContent==='Initial note'"); await call('Page.reload'); await pause(300); await until("document.querySelector('.reader-note-body')?.textContent==='Initial note'");
      const id = (await documentData()).annotations[0].id;
      await click(`[data-reader="reply:${id}"]`); await run("{const field=document.querySelector('.reader-reply-form textarea');field.value='Reply text';field.dispatchEvent(new Event('input',{bubbles:true}));field.form.requestSubmit()}"); await until("document.querySelector('.reader-reply')?.textContent.includes('Reply text')");
      await click(`[data-reader="edit:${id}"]`); await run("{const field=document.querySelector('#reader-note-form textarea');field.value='Edited note';field.dispatchEvent(new Event('input',{bubbles:true}));field.form.requestSubmit()}"); await until("document.querySelector('.reader-note-body')?.textContent==='Edited note'");
      await click(`[data-reader="resolve:${id}"]`); await until("document.querySelector('.reader-note-meta').textContent.includes('已解决')");
      await click(`[data-reader="delete:${id}"]`); await until("!document.querySelector('.reader-note-card')"); await change('#reader-note-filter', 'deleted'); await click(`[data-reader="delete:${id}"]`); await until("!document.querySelector('.reader-note-card')"); await change('#reader-note-filter', '');
      assert.equal((await documentData()).annotations[0].deleted, false);
    });
    await t.test('note edits made while a save is pending remain in the draft', async () => {
      await run("window.originalFetch=window.fetch;window.fetch=async (...args)=>{const response=await window.originalFetch(...args);if(String(args[0]).endsWith('/api/reading/annotation'))await new Promise(resolve=>window.releaseNote=resolve);return response}");
      await click('[data-reader=comment]');
      await run("{const field=document.querySelector('#reader-note-form textarea');field.value='Submitted note';field.dispatchEvent(new Event('input',{bubbles:true}));field.form.requestSubmit()}");
      await until('typeof window.releaseNote === "function"');
      await run("{const field=document.querySelector('#reader-note-form textarea');field.value='Continued note draft';field.dispatchEvent(new Event('input',{bubbles:true}));window.releaseNote()}");
      await until("document.querySelector('#reader-save').textContent.includes('新修改仍在草稿中')");
      assert.equal(await run("document.querySelector('#reader-note-form textarea').value"), 'Continued note draft');
      assert.ok((await documentData()).annotations.some(note=>note.body==='Submitted note'));
      await click('[data-reader=cancel-draft]'); await run('window.fetch=window.originalFetch');
    });
    await t.test('note draft survives navigation while its first save is pending', async () => {
      const key = 'frontierlab-reading-draft:learning/reader.md';
      await run("window.originalFetch=window.fetch;window.fetch=async (...args)=>{const response=await window.originalFetch(...args);if(String(args[0]).endsWith('/api/reading/annotation'))await new Promise(resolve=>window.releaseNavigatedNote=resolve);return response}");
      await click('[data-reader=comment]');
      await run("{const field=document.querySelector('#reader-note-form textarea');field.value='Submitted before navigation';field.dispatchEvent(new Event('input',{bubbles:true}));field.form.requestSubmit()}");
      await until('typeof window.releaseNavigatedNote === "function"');
      const submitted = await run(`JSON.parse(localStorage.getItem(${JSON.stringify(key)}))`);
      await run("{const field=document.querySelector('#reader-note-form textarea');field.value='Continued across navigation';field.dispatchEvent(new Event('input',{bubbles:true}));}FrontierReader.open('learning/other.md')");
      await until("document.querySelector('#reader-article')?.textContent.includes('Other Fixture')");
      await run('window.releaseNavigatedNote()');
      await until(`JSON.parse(localStorage.getItem(${JSON.stringify(key)}))?.id`);
      const stored = await run(`JSON.parse(localStorage.getItem(${JSON.stringify(key)}))`);
      const saved = (await documentData()).annotations.find(note => note.body === 'Submitted before navigation');
      assert.equal(stored.body, 'Continued across navigation');
      assert.equal(stored.id, saved.id); assert.equal(stored.expected_revision, saved.revision);
      assert.notEqual(stored.operation_id, submitted.operation_id);
      assert.ok(await run("document.querySelector('#reader-article')?.textContent.includes('Other Fixture')"));
      await run("window.fetch=window.originalFetch;FrontierReader.open('learning/reader.md')");
      await until("document.querySelector('#reader-note-form textarea')?.value==='Continued across navigation'");
      await run("document.querySelector('#reader-note-form').requestSubmit()");
      await until(`!localStorage.getItem(${JSON.stringify(key)})`);
      const updated = (await documentData()).annotations.find(note => note.id === saved.id);
      assert.equal(updated.body, 'Continued across navigation'); assert.equal(updated.revision, saved.revision + 1);
    });
    await t.test('reply edits made while a save is pending remain in the draft', async () => {
      const id = (await documentData()).annotations.find(note=>note.body==='Edited note').id;
      await run("window.originalFetch=window.fetch;window.fetch=async (...args)=>{const response=await window.originalFetch(...args);if(String(args[0]).endsWith('/api/reading/reply'))await new Promise(resolve=>window.releaseReply=resolve);return response}");
      await click(`[data-reader="reply:${id}"]`);
      await run("{const field=document.querySelector('.reader-reply-form textarea');field.value='Submitted reply';field.dispatchEvent(new Event('input',{bubbles:true}));field.form.requestSubmit()}");
      await until('typeof window.releaseReply === "function"');
      await run("{const field=document.querySelector('.reader-reply-form textarea');field.value='Continued reply draft';field.dispatchEvent(new Event('input',{bubbles:true}));window.releaseReply()}");
      await until("document.querySelector('.reader-reply')?.textContent.includes('Reply text') && document.querySelector('.reader-reply-form textarea')?.value==='Continued reply draft' && [...document.querySelectorAll('.reader-reply')].some(item=>item.textContent.includes('Submitted reply'))");
      assert.equal(await run("document.querySelector('.reader-reply-form textarea').value"), 'Continued reply draft'); await run('window.fetch=window.originalFetch');
    });
    await t.test('AI task freezes only explicitly selected input', async () => {
      await selectText('#reader-article p', 'Selected evidence phrase'); await click('[data-reader=ask]'); await until("document.querySelector('.reader-mini-dialog[open]')");
      await run("document.querySelector('.reader-mini-dialog form').requestSubmit()"); await until("!document.querySelector('.reader-mini-dialog[open]')");
      const tasks = await (await fetch(url+'/api/tasks')).json(); const taskList = Array.isArray(tasks) ? tasks : tasks.tasks; assert.ok(taskList.length);
      const task = await (await fetch(url+'/api/task?id='+encodeURIComponent(taskList[0].id))).json(); const frozen = JSON.stringify(task.inputs);
      assert.match(frozen, /Selected evidence phrase/); assert.doesNotMatch(frozen, /UNSELECTED_SENTINEL_SECRET/); assert.equal(task.status, 'queued');
    });
    await t.test('uploads real PDF and exercises reader controls and selections', async () => {
      await click('[data-reader="mode:source"]'); await until("document.querySelector('#reader-upload')");
      const bytes = pdfFixture().toString('base64'); await run(`{const bytes=Uint8Array.from(atob(${JSON.stringify(bytes)}),c=>c.charCodeAt(0));const input=document.querySelector('#reader-upload');const files=new DataTransfer();files.items.add(new File([bytes],'fixture.pdf',{type:'application/pdf'}));input.files=files.files;input.dispatchEvent(new Event('change',{bubbles:true}));}`);
      await until("document.querySelector('.textLayer span')?.textContent.includes('Selectable PDF needle')");
      await selectText('.textLayer span', 'Selectable PDF needle'); await until("!document.querySelector('#reader-selection-tools').hidden"); await click('[data-reader=highlight]'); await until("[...document.querySelectorAll('.reader-note-card')].some(card=>card.textContent.includes('Selectable PDF needle'))");
      await run("{const input=document.querySelector('[aria-label=\"搜索文内\"]');input.value='needle';input.dispatchEvent(new Event('input',{bubbles:true}));}"); await until("document.querySelector('.frontier-pdf-find-status').textContent.includes('1/2')");
      await change('[aria-label="缩放"]', '1.5'); await until("document.querySelector('.page')?.getBoundingClientRect().width > 900");
      await click('[aria-label="顺时针旋转"]'); await until("document.querySelector('.page')?.getBoundingClientRect().width > document.querySelector('.page')?.getBoundingClientRect().height");
      await click('[aria-label="区域选择"]');
      await run("{const page=document.querySelector('.page'),rect=page.getBoundingClientRect(),scroll=document.querySelector('.frontier-pdf-scroll');page.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,pointerId:1,clientX:rect.left+30,clientY:rect.top+30}));scroll.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1,clientX:rect.left+90,clientY:rect.top+70}));}"); await until("!document.querySelector('#reader-selection-tools').hidden");
      await click('[data-reader=bookmark]'); await until("document.querySelector('#toast').textContent.includes('书签已保存')"); assert.ok((await documentData()).bookmarks.some(bookmark => bookmark.anchor.type === 'pdf'));
    });
    await t.test('delayed PDF read attaches to the original asset after navigation', async () => {
      const bytes = pdfFixture('Different PDF version').toString('base64');
      await run(`{const bytes=Uint8Array.from(atob(${JSON.stringify(bytes)}),c=>c.charCodeAt(0));const file=new File([bytes],'delayed.pdf',{type:'application/pdf'}),original=file.arrayBuffer.bind(file);file.arrayBuffer=()=>new Promise(resolve=>window.releaseFile=()=>original().then(resolve));const input=document.querySelector('#reader-upload'),files=new DataTransfer();files.items.add(file);input.files=files.files;input.dispatchEvent(new Event('change',{bubbles:true}));}`);
      await until('typeof window.releaseFile === "function"'); await run("FrontierReader.open('learning/other.md')"); await until("document.querySelector('#reader-article')?.textContent.includes('Other Fixture')"); await run('window.releaseFile()');
      await until("document.querySelector('#reader-article')?.textContent.includes('Other Fixture')");
      let source; for (let count=0; count<200; count++) { source=await documentData(); if (source.attachments.some(item=>item.name==='delayed.pdf')) break; await pause(30); }
      assert.ok(source.attachments.some(item=>item.name==='delayed.pdf')); const other=await (await fetch(url+'/api/reading/document?id='+encodeURIComponent('learning/other.md'))).json(); assert.equal(other.attachments.length,0);
      await run("FrontierReader.open('learning/reader.md',{view:'source'})"); await until("document.querySelector('#reader-attachment')?.options.length===2");
    });
    await t.test('same-asset attachment and page links navigate to the requested PDF page', async () => {
      const attachments=(await documentData()).attachments, first=attachments.find(item=>item.name==='fixture.pdf'), second=attachments.find(item=>item.name==='delayed.pdf');
      await run(`history.pushState({},'', '/read/'+encodeURIComponent('learning/reader.md')+'?view=source&attachment='+encodeURIComponent(${JSON.stringify(first.id)})+'&page=1');FrontierReader.fromURL()`);
      await until(`document.querySelector('#reader-attachment')?.value===${JSON.stringify(first.id)} && document.querySelector('[aria-label="文件页码"]')?.value==='1'`);
      await run(`history.pushState({},'', '/read/'+encodeURIComponent('learning/reader.md')+'?view=source&attachment='+encodeURIComponent(${JSON.stringify(second.id)})+'&page=2');FrontierReader.fromURL()`);
      await until(`document.querySelector('#reader-attachment')?.value===${JSON.stringify(second.id)} && document.querySelector('[aria-label="文件页码"]')?.value==='2'`);
    });
    await t.test('PDF page position persists across refresh', async () => {
      const attachment=(await documentData()).attachments.find(item=>item.name==='delayed.pdf');
      await change('[aria-label="文件页码"]','1'); await until("document.querySelector('[aria-label=\"文件页码\"]')?.value==='1'");
      await change('[aria-label="文件页码"]','2');
      let saved; for(let count=0;count<200;count++){saved=(await documentData()).positions.find(position=>position.type==='pdf'&&position.attachment_id===attachment.id);if(saved?.page_index===1)break;await pause(30);}
      assert.equal(saved?.page_index,1);
      await run("{const address=new URL(location.href);address.searchParams.delete('page');history.replaceState(history.state,'',address)}");
      await call('Page.reload'); await pause(300); await until("document.querySelector('[aria-label=\"文件页码\"]')?.value==='2'");
      assert.equal(await run("document.querySelector('#reader-attachment').value"),attachment.id);
    });
    await t.test('split layout and themes do not overflow document', async () => {
      await click('[data-reader="mode:split"]');
      for (const width of [390,768,1440,1920]) for (const theme of ['light','dark']) { await call('Emulation.setDeviceMetricsOverride', {width,height:1000,deviceScaleFactor:1,mobile:width<700}); await run(`document.documentElement.dataset.theme=${JSON.stringify(theme)}`); assert.equal(await run('document.documentElement.scrollWidth<=innerWidth+1'), true, `${width} ${theme}`); }
    });
    await t.test('desk filters reading state and annotation search', async () => {
      await change('#reader-state', 'reading'); await pause(800); await click('[data-reader=back]'); await run("route('reading')"); await until("document.querySelector('#reader-desk-query')");
      await change('#reader-desk-state', 'reading'); assert.match(await run("document.querySelector('#reader-desk-items').textContent"), /Reader Fixture/);
      await run("{const input=document.querySelector('#reader-desk-query');input.value='Edited note';input.dispatchEvent(new Event('input',{bubbles:true}));}"); assert.match(await run("document.querySelector('#reader-desk-items').textContent"), /Reader Fixture/);
    });
    await t.test('changed source requires explicit confirmation before relocating an annotation', async () => {
      const before=await documentData(), note=before.annotations.find(item=>item.body==='Edited note');
      fs.appendFileSync(path.join(library,'learning','reader.md'),'\nAdditional source content.\n');
      await run("api('/api/reindex',{})"); await run("FrontierReader.open('learning/reader.md')"); await until("document.querySelector('#reader-article')?.textContent.includes('Additional source content.')");
      const changed=await documentData(); assert.notEqual(changed.source_hash,before.source_hash); assert.equal(changed.annotations.find(item=>item.id===note.id).anchor.source_hash,note.anchor.source_hash);
      await until(`document.querySelector(${JSON.stringify(`[data-reader="relocate:${note.id}"]`)})`);
      assert.match(await run(`document.querySelector(${JSON.stringify(`[data-note="${note.id}"]`)}).textContent`),/待重新定位/);
      await click(`[data-reader="relocate:${note.id}"]`); await until(`!document.querySelector(${JSON.stringify(`[data-reader="relocate:${note.id}"]`)})`);
      const relocated=await documentData(); assert.equal(relocated.annotations.find(item=>item.id===note.id).anchor.source_hash,relocated.source_hash);
    });
    if (process.env.FRONTIERLAB_SCREENSHOTS) { const out = path.resolve(root, process.env.FRONTIERLAB_SCREENSHOTS); fs.mkdirSync(out,{recursive:true}); const shot = await call('Page.captureScreenshot',{format:'png'}); fs.writeFileSync(path.join(out,'reading-browser.png'),Buffer.from(shot.data,'base64')); }
    await t.test('has no unhandled exceptions, external requests or server tracebacks', () => { assert.deepEqual(errors, []); assert.deepEqual(external, []); assert.doesNotMatch(stderr, /Traceback/); });
  } finally {
    socket?.close(); browser?.kill('SIGTERM'); server.kill('SIGTERM'); await pause(100); if (browser?.exitCode === null) browser.kill('SIGKILL'); if (server.exitCode === null) server.kill('SIGKILL'); fs.rmSync(dir,{recursive:true,force:true});
  }
});
