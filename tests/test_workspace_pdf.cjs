const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawn, spawnSync } = require('node:child_process');
const http = require('node:http');
const os = require('node:os');
const { once } = require('node:events');

const root = path.resolve(__dirname, '..');

test('PDF reader stays scoped to the approved local surface', () => {
  const source = fs.readFileSync(path.join(root, 'web/pdf-reader.js'), 'utf8');
  assert.match(source, /export async function mountPDF/);
  assert.match(source, /isEvalSupported: false/);
  assert.match(source, /externalLinkEnabled = false/);
  assert.match(source, /convertToPdfPoint/);
  assert.match(source, /convertToViewportRectangle/);
  assert.doesNotMatch(source, /innerHTML\s*=/);
  assert.equal(spawnSync(process.execPath, ['--check', path.join(root, 'web/pdf-reader.js')]).status, 0);
  const version = fs.readFileSync(path.join(root, 'web/vendor/pdfjs/VERSION.txt'), 'utf8');
  assert.match(version, /pdfjs-dist 4\.10\.38/);
  assert.match(version, /SHA-256 .*1011b38553532d7078c59f26b15a471f8dae00f101b60e2add9b8511737a1ce0/);
});

test('real PDF rendering, search, selection, rotation and bookmarks under CSP', { timeout: 30000, skip: !fs.existsSync('/usr/bin/google-chrome') || spawnSync('which', ['gs']).status !== 0 }, async () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'frontier-pdf-'));
  const pdf = path.join(temp, 'fixture.pdf');
  const ps = path.join(temp, 'fixture.ps');
  fs.writeFileSync(ps, '%!PS-Adobe-3.0\n/Helvetica findfont 20 scalefont setfont\n72 720 moveto (FrontierLab searchable selection) show\nshowpage\n/Helvetica findfont 20 scalefont setfont\n72 720 moveto (Second page) show\nshowpage\n');
  assert.equal(spawnSync('gs', ['-q', '-dBATCH', '-dNOPAUSE', '-sDEVICE=pdfwrite', `-sOutputFile=${pdf}`, ps]).status, 0);
  const html = '<!doctype html><link rel="stylesheet" href="/web/pdf-reader.css"><style>#host{height:700px}</style><div id="host"></div><script type="module" src="/test.mjs"></script>';
  const script = `import {mountPDF} from '/web/pdf-reader.js'; window.events=[]; window.navigated=[]; window.ready=mountPDF(document.querySelector('#host'),{url:'/fixture.pdf',attachment:{id:'a',sha256:'hash'},onSelection:x=>events.push(x),onNavigate:x=>navigated.push(x),onError:e=>events.push(String(e))}).then(x=>window.reader=x);`;
  const server = http.createServer((req, res) => {
    res.setHeader('Content-Security-Policy', "default-src 'self'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'");
    const pathname = new URL(req.url, 'http://localhost').pathname;
    if (pathname === '/') { res.setHeader('Content-Type', 'text/html'); res.end(html); return; }
    if (pathname === '/test.mjs') { res.setHeader('Content-Type', 'text/javascript'); res.end(script); return; }
    const file = pathname === '/fixture.pdf' ? pdf : path.join(root, pathname);
    if (!file.startsWith(path.join(root, 'web') + path.sep) && file !== pdf) { res.writeHead(404).end(); return; }
    const extension = path.extname(file); res.setHeader('Content-Type', ({ '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.pdf': 'application/pdf', '.svg': 'image/svg+xml', '.gif': 'image/gif' })[extension] || 'application/octet-stream');
    fs.readFile(file, (error, data) => error ? res.writeHead(404).end() : res.end(data));
  });
  server.listen(0, '127.0.0.1'); await once(server, 'listening');
  const profile = path.join(temp, 'chrome');
  const browser = spawn('/usr/bin/google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
  let socket;
  const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
  try {
    const devtools = path.join(profile, 'DevToolsActivePort');
    for (let count = 0; count < 100 && !fs.existsSync(devtools); count++) await pause(50);
    const port = fs.readFileSync(devtools, 'utf8').split('\n')[0];
    const target = await (await fetch(`http://127.0.0.1:${port}/json/new?http://127.0.0.1:${server.address().port}/`, { method: 'PUT' })).json();
    socket = new WebSocket(target.webSocketDebuggerUrl); await once(socket, 'open');
    let serial = 0; const pending = new Map();
    socket.addEventListener('message', event => { const message = JSON.parse(event.data); if (!message.id) return; const item = pending.get(message.id); pending.delete(message.id); message.error ? item.reject(new Error(JSON.stringify(message.error))) : item.resolve(message.result); });
    const call = (method, params = {}) => new Promise((resolve, reject) => { const id = ++serial; pending.set(id, { resolve, reject }); socket.send(JSON.stringify({ id, method, params })); });
    const run = async expression => { const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); assert.equal(result.exceptionDetails, undefined, JSON.stringify(result.exceptionDetails)); return result.result.value; };
    const until = async expression => { for (let count = 0; count < 150; count++) { if (await run(expression)) return; await pause(50); } throw new Error(`Timed out: ${expression}`); };
    await call('Runtime.enable');
    await until('window.reader && document.querySelector(".textLayer span")');
    assert.equal(await run('document.querySelectorAll(".page").length'), 2);
    assert.ok(await run('document.querySelector("canvas").width > 100'));
    assert.ok(await run('document.querySelector(".textLayer").textContent.includes("searchable")'));
    await run('const search=document.querySelector("input[type=search]"); search.value="searchable"; search.dispatchEvent(new Event("input",{bubbles:true}));');
    await until('document.querySelector(".textLayer .highlight")');
    await run('const span=document.querySelector(".textLayer span"); const range=document.createRange(); range.selectNodeContents(span); const selection=getSelection(); selection.removeAllRanges(); selection.addRange(range); span.dispatchEvent(new MouseEvent("mouseup",{bubbles:true}));');
    const selected = await run('events[0]'); assert.equal(selected.anchor.type, 'pdf'); assert.equal(selected.anchor.page_index, 0); assert.ok(selected.anchor.quads.length); assert.match(selected.quote, /searchable/);
    await run('window.saved=events[0].anchor; reader.setAnnotations([{id:"note",anchor:saved}]);');
    await until('document.querySelector(".frontier-pdf-highlight")');
    assert.equal(await run('document.querySelector(".frontier-pdf-highlight").click(); navigated[0].id'), 'note');
    const before = await run('document.querySelector(".frontier-pdf-highlight").getBoundingClientRect().toJSON()');
    await run('document.querySelector("[aria-label=顺时针旋转]").click()');
    await until('reader.getPosition().rotation===90 && document.querySelector(".frontier-pdf-highlight")?.getBoundingClientRect().height > document.querySelector(".frontier-pdf-highlight")?.getBoundingClientRect().width');
    const after = await run('document.querySelector(".frontier-pdf-highlight").getBoundingClientRect().toJSON()');
    assert.ok(after.height > after.width && before.width > before.height);
    await run('document.querySelector("[aria-label=区域选择]").click(); const page=document.querySelector(".page"); const rect=page.getBoundingClientRect(); page.dispatchEvent(new PointerEvent("pointerdown",{bubbles:true,button:0,pointerId:1,clientX:rect.left+40,clientY:rect.top+40})); page.dispatchEvent(new PointerEvent("pointerup",{bubbles:true,button:0,pointerId:1,clientX:rect.left+120,clientY:rect.top+100}));');
    assert.equal(await run('events[1].quote'), '');
    assert.equal(await run('events[1].anchor.quads[0].length'), 4);
    assert.equal(await run('reader.goTo({...reader.getPosition(),page_index:1})'), true);
    await until('reader.getPosition().page_index===1');
    assert.equal(await run('reader.goTo({...saved,source_hash:"different"})'), false);
    await run('reader.destroy()'); assert.equal(await run('!!document.querySelector(".frontier-pdf")'), false);
  } finally {
    socket?.close(); browser.kill(); server.close(); fs.rmSync(temp, { recursive: true, force: true });
  }
});
