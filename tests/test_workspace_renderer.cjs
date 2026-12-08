const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const http = require('node:http');
const { spawn } = require('node:child_process');

const root = path.resolve(__dirname, '..');
function renderer() {
  const context = vm.createContext({ console, URL });
  context.window = context;
  for (const file of ['web/vendor/markdown-it/markdown-it.min.js', 'web/vendor/markdown-it/footnote.min.js', 'web/vendor/markdown-it/task-lists.min.js', 'web/vendor/katex/katex.min.js', 'web/renderer.js']) {
    vm.runInContext(fs.readFileSync(path.join(root, file), 'utf8'), context, { filename: file });
  }
  return context.FrontierRenderer;
}

test('markdown, mathematics, anchors and unsafe content', () => {
  const render = renderer().render;
  const input = '# Title <a id="old"></a>\n\n- parent\n  - child\n- [x] done\n\n| A | B |\n| - | - |\n| 1 | 2 |\n\nFoot[^1].\n\n[^1]: note\n\n$x_1$ and \\(y^2\\)\n\n$$\\begin{aligned}a&=b\\end{aligned}$$\n\n\\[\\begin{matrix}a&b\\end{matrix}\\]\n\n`$code$`\n\n<script>alert(1)</script>\n\n[bad](javascript:alert(1))\n\n![img](../assets/a.png)\n\n[doc](../learning/a.md#old)';
  const html = render(input, 'papers/p.md', [{path:'learning/a.md', id:'a'}]);
  for (const pattern of [/id="old"/, /<ul>/, /type="checkbox"/, /<table>/, /footnote/, /katex/, /<math/, /\$code\$/, /&lt;script&gt;/, /\/api\/media\?path=assets%2Fa.png/, /data-action="asset:a#old"/]) assert.match(html, pattern);
  assert.doesNotMatch(html, /<script>|href="javascript:/);
});

test('invalid math preserves source and following content; real notes render', () => {
  const render = renderer().render;
  const html = render('$$\\badcommand{x}$$\n\nAfter', '', []);
  assert.match(html, /badcommand/);
  assert.match(html, /After/);
  assert.match(html, /math-error/);
  const real = render(fs.readFileSync(path.join(root, 'learning/basics-3d-geometry.md'), 'utf8'), 'learning/basics-3d-geometry.md', []);
  assert.match(real, /id="camera-model"/);
  assert.match(real, /class="katex/);
  assert.match(real, /\/api\/media/);
});

test('standalone legacy anchors and wide table controls remain addressable', () => {
  const render = renderer().render;
  const html = render('<a name="legacy-anchor"></a>\n\n# Heading <a id="heading-anchor"></a>\n\n| one | two |\n| --- | --- |\n| a | b |', '', []);
  assert.match(html, /<a id="legacy-anchor"><\/a>/);
  assert.match(html, /<h1 id="heading-anchor"[^>]*>Heading<\/h1>/);
  assert.match(html, /class="table-expand"/);
  assert.doesNotMatch(render('```html\n<a id="example"></a>\n```'), /<a id="example"><\/a>/);
});

test('Chrome renders offline assets, waits for Mermaid, and copies TeX', { skip: !process.env.CHROME_BIN && !fs.existsSync('/usr/bin/google-chrome'), timeout: 30000 }, async () => {
  const chrome = process.env.CHROME_BIN || '/usr/bin/google-chrome';
  const markdown = '# T <a id="legacy"></a>\n\n<a name="old"></a>\n\nBefore $x_1$ after\n\n$$x_2$$\n\n|a|b|\n|-|-|\n|1|2|\n\n```mermaid\nflowchart TD\n A-->B\n```\n\n<script>alert(1)</script>';
  const page = '<!doctype html><link rel="stylesheet" href="/vendor/katex/katex.min.css"><link rel="stylesheet" href="/renderer.css"><div id="root"></div><script src="/vendor/markdown-it/markdown-it.min.js"></script><script src="/vendor/katex/katex.min.js"></script><script src="/renderer.js"></script>';
  const csp = "default-src 'self'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";
  const frameCsp = "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; object-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'";
  const server = http.createServer((request, response) => {
    response.setHeader('X-Content-Type-Options', 'nosniff');
    const pathname = decodeURIComponent(new URL(request.url, 'http://127.0.0.1').pathname);
    response.setHeader('Cross-Origin-Resource-Policy', ['/vendor/mermaid/frame.js', '/vendor/mermaid/mermaid.min.js'].includes(pathname) ? 'cross-origin' : 'same-origin');
    let file = pathname === '/test.html' ? null : path.join(root, 'web', pathname.replace(/^\//, ''));
    if (pathname === '/test.html') { response.writeHead(200, {'content-type': 'text/html', 'content-security-policy': csp}); response.end(page); return; }
    if (!file || !file.startsWith(root) || !fs.existsSync(file)) { response.writeHead(404); response.end(); return; }
    const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.woff2':'font/woff2','.woff':'font/woff','.ttf':'font/ttf'};
    response.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream', 'content-security-policy': pathname === '/vendor/mermaid/frame.html' ? frameCsp : csp}); fs.createReadStream(file).pipe(response);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const profile = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'frontier-renderer-chrome-'));
  const browser = spawn(chrome, ['--headless=new','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--no-first-run','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'], {stdio:'ignore'});
  let socket;
  try {
    let portFile = path.join(profile, 'DevToolsActivePort');
    for (let i = 0; i < 100 && !fs.existsSync(portFile); i++) await new Promise(resolve => setTimeout(resolve, 30));
    const port = fs.readFileSync(portFile, 'utf8').split('\n')[0];
    const target = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, {method:'PUT'})).json();
    socket = new WebSocket(target.webSocketDebuggerUrl); await new Promise(resolve => socket.addEventListener('open', resolve, {once:true}));
    let serial = 0; const pending = new Map(); const requests = [];
    socket.addEventListener('message', event => { const message = JSON.parse(event.data); if (message.id) { const item = pending.get(message.id); pending.delete(message.id); message.error ? item.reject(new Error(JSON.stringify(message.error))) : item.resolve(message.result); } if (message.method === 'Network.requestWillBeSent') requests.push(message.params.request.url); });
    const call = (method, params = {}) => new Promise((resolve, reject) => { const id = ++serial; pending.set(id, {resolve, reject}); socket.send(JSON.stringify({id, method, params})); });
    const run = async expression => { const result = await call('Runtime.evaluate', {expression, returnByValue:true, awaitPromise:true}); assert.equal(result.exceptionDetails, undefined, JSON.stringify(result.exceptionDetails)); return result.result.value; };
    await call('Network.enable'); await call('Runtime.enable'); await call('Page.enable'); await call('Browser.grantPermissions', {origin, permissions:['clipboardReadWrite']});
    await call('Page.navigate', {url: `${origin}/test.html`});
    for (let i = 0; i < 200 && !(await run('typeof FrontierRenderer !== "undefined"')); i++) await new Promise(resolve => setTimeout(resolve, 30));
    await run(`(async()=>{root.innerHTML=FrontierRenderer.render(${JSON.stringify(markdown)},'learning/a.md',[]);await FrontierRenderer.enhance(root)})()`);
    assert.equal(await run('document.querySelector(".frontier-mermaid iframe")?.dataset.rendered'), 'true');
    assert.equal(await run('document.querySelector(".frontier-mermaid iframe").getAttribute("sandbox")'), 'allow-scripts');
    assert.equal(await run('document.querySelector("#root #legacy")?.id'), 'legacy');
    assert.equal(await run('document.querySelector("#root a#old")?.id'), 'old');
    assert.equal(await run('document.querySelector(".frontier-math .katex") !== null'), true);
    assert.equal(await run('(()=>{const math=document.querySelector(".frontier-math:not(.frontier-math-block)");const paragraph=math.closest("p");return !!paragraph && paragraph.textContent.includes("Before ") && paragraph.textContent.includes(" after") && !math.querySelector("details") && math.dataset.tex === "x_1" && math.title === "x_1"})()'), true);
    assert.equal(await run('document.querySelector(".frontier-math-block details.math-source code")?.textContent'), 'x_2');
    assert.equal(await run('document.querySelector("script")?.textContent.includes("alert")'), false);
    assert.equal(await run('document.querySelector(".table-expand").click();document.querySelector(".table-scroll").classList.contains("table-expanded")'), true);
    await call('Page.bringToFront');
    await run('window.focus();document.querySelector(".math-copy").click()');
    assert.equal(await run('navigator.clipboard.readText()'), 'x_1');
    await run(`(async()=>{root.innerHTML=FrontierRenderer.render(${JSON.stringify('```mermaid\nflowchart TD\n A["<img src=https://evil.invalid/x onerror=alert(1)>"]-->B\n```')}); window.first=FrontierRenderer.enhance(root);window.second=FrontierRenderer.enhance(root); await Promise.all([window.first,window.second]);})()`);
    assert.equal(await run('document.querySelector(".frontier-mermaid iframe").dataset.rendered'), 'true');
    await run(`(async()=>{root.innerHTML=FrontierRenderer.render(${JSON.stringify('```mermaid\nthis is not a diagram\n```')}); await FrontierRenderer.enhance(root);})()`);
    assert.equal(await run('document.querySelector(".frontier-mermaid iframe").dataset.rendered'), 'false');
    assert.match(await run('document.querySelector(".mermaid-error").textContent'), /图表渲染失败/);
    assert.equal(requests.some(url => !url.startsWith(origin + '/')), false, requests.join('\n'));
  } finally {
    socket?.close(); browser.kill('SIGTERM'); await new Promise(resolve => browser.once('exit', resolve)); await new Promise(resolve => server.close(resolve)); fs.rmSync(profile, {recursive:true, force:true});
  }
});
