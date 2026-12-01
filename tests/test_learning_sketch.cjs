const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const http = require('node:http');
const {spawn} = require('node:child_process');
const {once} = require('node:events');

const root = path.resolve(__dirname, '..');
const sketch = '/.planning/sketches/002-personal-learning/';
const chrome = [process.env.CHROME_BIN, '/usr/bin/google-chrome', '/usr/bin/chromium'].find(p => p && fs.existsSync(p));
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

test('learning sketch keeps approval pending and demonstrates the learning/review loop', {
  skip: !chrome || typeof WebSocket === 'undefined' ? 'Requires installed Chrome and Node 22+; no dependency is installed.' : false,
  timeout: 45000
}, async () => {
  assert.ok(fs.existsSync(path.join(root, '.planning/sketches/001-knowledge-workspace/data.js')), 'Run scripts/export_knowledge_preview.py first.');
  const allowed = new Set([
    sketch + 'index.html', sketch + 'style.css', sketch + 'app.js',
    '/.planning/sketches/001-knowledge-workspace/data.js',
    '/.planning/sketches/001-knowledge-workspace/theme.js',
    '/.planning/sketches/themes/default.css'
  ]);
  const requests = [];
  const server = http.createServer((req, res) => {
    requests.push({method:req.method, url:req.url});
    const url = new URL(req.url, 'http://localhost');
    if (!allowed.has(url.pathname)) {res.writeHead(404);res.end();return;}
    const types = {'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript; charset=utf-8'};
    res.setHeader('Content-Type', types[path.extname(url.pathname)]);
    res.end(fs.readFileSync(path.join(root, url.pathname)));
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const url = `http://127.0.0.1:${server.address().port}${sketch}index.html`;
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'frontierlab-sketch-'));
  const browser = spawn(chrome, ['--headless=new','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'], {stdio:'ignore'});
  let socket;
  try {
    const portFile = path.join(profile, 'DevToolsActivePort');
    for (let i=0; i<100 && !fs.existsSync(portFile); i++) await pause(50);
    assert.ok(fs.existsSync(portFile), 'Chrome did not start its debugging endpoint.');
    const port = fs.readFileSync(portFile, 'utf8').split('\n')[0];
    const target = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, {method:'PUT'})).json();
    socket = new WebSocket(target.webSocketDebuggerUrl);
    await once(socket, 'open');
    let serial = 0;
    const pending = new Map(), exceptions = [], browserRequests=[];
    socket.addEventListener('message', e => {
      const m = JSON.parse(e.data);
      if (m.id) {
        const waiter = pending.get(m.id);pending.delete(m.id);
        if (m.error) waiter?.reject(new Error(JSON.stringify(m.error))); else waiter?.resolve(m.result);
      }
      if (m.method==='Runtime.exceptionThrown') exceptions.push(m.params.exceptionDetails);
      if (m.method==='Network.requestWillBeSent') browserRequests.push(m.params.request);
    });
    const call = (method,params={}) => new Promise((resolve,reject) => {const id=++serial;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params}));});
    const run = async expression => {
      const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
      assert.equal(r.exceptionDetails, undefined, JSON.stringify(r.exceptionDetails));
      return r.result.value;
    };
    await call('Runtime.enable');await call('Network.enable');await call('Page.enable');
    await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1080,deviceScaleFactor:1,mobile:false});
    await call('Page.navigate',{url});
    for(let i=0;i<100;i++) {if(await run("document.readyState==='complete' && typeof state!=='undefined' && document.querySelectorAll('.stat-card').length===4")) break;await pause(30);}
    const click = selector => run(`document.querySelector(${JSON.stringify(selector)}).click()`);
    const contains = text => run(`document.querySelector('#content').textContent.includes(${JSON.stringify(text)})`);
    const screenshot = async name => {
      if(!process.env.FRONTIERLAB_SCREENSHOTS) return;
      const dir=path.resolve(root,process.env.FRONTIERLAB_SCREENSHOTS);fs.mkdirSync(dir,{recursive:true});
      await run("document.querySelector('#toast').hidden=true");
      await pause(60);
      const image=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
      fs.writeFileSync(path.join(dir,name+'.png'),Buffer.from(image.data,'base64'));
    };
    assert.equal(await run('assets.length > 112'),true);
    assert.equal(await run("document.querySelector('.review-strip').textContent.includes('待你确认')"),true);
    await screenshot('desktop-light');
    await click('[data-action="example-search"]');
    for(const group of ['基础理论与学习笔记','课程与宣讲','相关论文','开源项目','个人项目','实验与排障']) assert.equal(await contains(group),true,group);
    await click('[data-type="personal"]');assert.equal(await contains('个人项目'),true);
    assert.equal(await run("document.querySelectorAll('.result').length"),1);
    await run("document.querySelector('#include-demos').checked=false;document.querySelector('#include-demos').dispatchEvent(new Event('change',{bubbles:true}))");
    assert.equal(await run("document.querySelectorAll('.result').length"),0);
    await run("state.type='all';go('agents')");await screenshot('agents-light');
    await click('[data-task="demo-2"]');await click('[data-task-tab="chat"]');
    await run("document.querySelector('[name=message]').value='保留一手来源';document.querySelector('#chat-form').requestSubmit()");
    assert.equal(await contains('等待本轮结束'),true);
    await click('[data-action="finish-task"]');assert.equal(await run('notifications.length'),3);
    await click('[data-action="notifications"]');await click('[data-action="read-all"]');
    assert.equal(await run('notifications.every(n=>n.read)'),true);
    assert.equal(await run("tasks.find(t=>t.id==='demo-2').review"),'pending');
    await click('[data-action="close-modal"]');
    await run("state.reviewTab='actions';go('review')");
    await run("document.querySelector('#actions-form').requestSubmit()");
    assert.equal(await run("tasks.some(t=>t.template==='concept-note')"),true);
    await run("state.reviewTab='candidate';go('review')");
    await run("document.querySelector('#theme-select').value='dark';document.querySelector('#theme-select').dispatchEvent(new Event('change',{bubbles:true}))");
    assert.equal(await run('document.documentElement.dataset.theme'),'dark');
    await screenshot('review-dark');
    await run("document.querySelector('[name=item][value=concept]').checked=false;document.querySelector('#review-form').requestSubmit()");
    assert.equal(await run('state.reviewStatus'),'partial');
    await click('[data-action="close-modal"]');
    await run("openTask('demo-1','chat');document.querySelector('[name=message]').value='补充适用条件';document.querySelector('#chat-form').requestSubmit()");
    assert.equal(await run('state.reviewVersion'),3);assert.equal(await run('state.reviewStatus'),'pending');
    await run("go('settings');document.querySelector('[name=concurrency]').value=3;document.querySelector('#settings-form').requestSubmit()");
    assert.equal(await run('state.concurrency'),3);
    await run("showImport('text');document.querySelector('[name=title]').value='<img src=x onerror=alert(1)>';document.querySelector('[name=text]').value='束调整资料';document.querySelector('#import-form').requestSubmit()");
    assert.equal(await contains('<img src=x onerror=alert(1)>'),true);
    assert.equal(await run("document.querySelectorAll('#content img').length"),0);
    for(const width of [375,390,768,1440]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile:width<700});
      for(const page of ['home','library','concepts','projects','explore','agents','review','settings']) {
        await run(`go(${JSON.stringify(page)})`);
        assert.equal(await run('document.documentElement.scrollWidth <= innerWidth+1'),true,`${page} overflows at ${width}px`);
      }
    }
    await call('Emulation.setDeviceMetricsOverride',{width:390,height:1000,deviceScaleFactor:1,mobile:true});
    await run("go('home')");await screenshot('mobile-dark');
    await click('[data-action="feedback"]');
    assert.equal(await run("document.querySelector('#modal').textContent.includes('不会自动修改方案状态')"),true);
    await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    assert.equal(await run("document.querySelector('#modal').open"),false);
    await run("document.querySelector('#theme-select').value='system';document.querySelector('#theme-select').dispatchEvent(new Event('change',{bubbles:true}))");
    await call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:'light'}]});await pause(50);
    assert.equal(await run('document.documentElement.dataset.theme'),'light');
    await call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:'dark'}]});await pause(50);
    assert.equal(await run('document.documentElement.dataset.theme'),'dark');
    assert.deepEqual(exceptions,[],'Browser runtime errors');
    assert.ok(browserRequests.every(r=>r.method==='GET' && r.url.startsWith(`http://127.0.0.1:${server.address().port}/`)), 'Unexpected network request');
    assert.ok(requests.every(r=>r.method==='GET'),'The sketch must never submit a backend write.');
    assert.equal(await run("document.querySelector('.review-strip').textContent.includes('待你确认')"),true);
  } finally {
    socket?.close();
    browser.kill('SIGTERM');
    await Promise.race([once(browser,'exit'),pause(3000)]);
    if(browser.exitCode===null) browser.kill('SIGKILL');
    server.close();
    fs.rmSync(profile,{recursive:true,force:true});
  }
});
