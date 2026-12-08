"""Check this disposable sketch with local Chrome; no service or dependencies."""

from pathlib import Path
import html
import re
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parent
source = (root / "index.html").read_text()
chrome = shutil.which("google-chrome") or shutil.which("chromium")
assert chrome, "Install-free check requires an existing Chrome/Chromium executable"
for resource in re.findall(r'(?:src|href)="([^"]+)"', source):
    if not resource.startswith(("#", "http", "data:")):
        assert (root / resource).exists(), resource
assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(", source)

checks = r"""
window.addEventListener('load', () => {
 const result=document.createElement('pre');result.id='selfcheck';document.body.append(result);
 try {
  const ok=(condition,message)=>{if(!condition)throw Error(message);};
  const click=action=>document.querySelector('[data-action="'+action+'"]').click();
  const type=(element,value)=>{element.value=value;element.dispatchEvent(new Event('input',{bubbles:true}));};
  ok(document.querySelectorAll('.note-card [data-action="locate-note"]').length===1,'Only anchored notes can navigate');
  click('new-note');type($('#note-text'),'Comment <draft>');
  click('side-ai');click('side-annotations');click('resolve');click('reply');
  type(document.querySelector('.reply-form textarea'),'Reply <draft>');
  click('side-ai');click('side-annotations');click('resolve');
  ok($('#note-text').value==='Comment <draft>','Comment draft survives re-renders');
  ok(document.querySelector('.reply-form textarea').value==='Reply <draft>','Reply draft survives re-renders');
  document.querySelector('.reply-form').requestSubmit();
  ok(notes[0].replies[0]==='Reply <draft>'&&!replyDrafts.has(1),'Reply saves and clears draft');
  ok($('#note-text').value==='Comment <draft>','Reply save preserves comment draft');
  $('#note-form').requestSubmit();
  ok(notes.length===3&&!noteDraft.open&&noteDraft.text==='','Comment saves and clears draft');
  ok(!document.querySelector('[data-note="3"] [data-action="locate-note"]'),'Whole-document comment has no false anchor');
  const range=document.createRange();range.selectNodeContents($('#highlight-target mark'));
  getSelection().removeAllRanges();getSelection().addRange(range);
  $('#highlight-target mark').dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));
  ok(!$('#selection-tools').hidden,'Selected text exposes annotation tools');click('comment-selection');
  type($('#note-text'),'Selected text comment');$('#note-form').requestSubmit();
  ok(notes.length===4&&notes[3].type==='批注','Selection creates an annotation');
  ok(document.querySelector('[data-note="4"]').textContent.includes('定位未实现'),'Unimplemented anchoring is visible');
  ok(!document.querySelector('[data-note="4"] [data-action="locate-note"]'),'Unanchored annotation cannot fake navigation');
  view('split');editor();type($('#note-text'),'Across views');
  ok(!$('#annotations').closest('[hidden]'),'Split comments are visible');
  view('pdf');view('analysis');ok($('#note-text').value==='Across views','Draft survives view changes');
  click('cancel-note');ok(!noteDraft.open&&noteDraft.text==='','Cancel clears draft');
  const theme=$('#theme-select');theme.value='dark';theme.dispatchEvent(new Event('change'));
  ok(document.documentElement.dataset.theme==='dark','Dark theme works');
  theme.value='light';theme.dispatchEvent(new Event('change'));
  ok(document.documentElement.dataset.theme==='light','Light theme works');
  ok(document.documentElement.scrollWidth<=innerWidth+1,'Page does not overflow horizontally');
  result.textContent='PASS: anchors, comment/reply drafts, selection, view changes, themes, overflow';
 } catch(error) {result.textContent='FAIL: '+error.message;}
});
"""

with tempfile.TemporaryDirectory(prefix="frontier-reader-check-") as temporary:
    temp = Path(temporary)
    (temp / "script.js").write_text(re.search(r"<script>\s*('use strict';.*?)</script>", source, re.S)[1])
    subprocess.run(["node", "--check", str(temp / "script.js")], check=True, capture_output=True)
    page = source.replace("<head>", '<head><base href="' + html.escape(root.as_uri() + "/") + '">', 1)
    page = page.replace("</body>", "<script>" + checks + "</script></body>")
    (temp / "check.html").write_text(page)
    for width in (1440, 390):
        run = subprocess.run([
            chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
            "--no-first-run", "--no-default-browser-check", "--hide-scrollbars",
            "--user-data-dir=" + str(temp / ("profile-" + str(width))),
            "--window-size=" + str(width) + ",1100", "--dump-dom", "--timeout=10000",
            (temp / "check.html").as_uri(),
        ], check=True, capture_output=True, text=True, timeout=30)
        result = re.search(r'<pre id="selfcheck">(.*?)</pre>', run.stdout, re.S)
        assert result and result[1].startswith("PASS:"), result[1] if result else run.stderr[-1500:]
        print(str(width) + "px " + html.unescape(result[1]))
