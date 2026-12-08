(function () {
  'use strict';
  const escape = window.markdownit().utils.escapeHtml;
  const anchorPattern = /<a\s+(?:id|name)=["']([\w:.-]+)["']\s*><\/a>/gi;
  const pendingDiagrams = new WeakMap();
  const slug = text => text.replace(/<[^>]*>|[`*_~]/g, '').trim().toLowerCase().replace(/[^\p{L}\p{N}_\-\s]/gu, '').replace(/\s+/g, '-') || 'section';

  function mathHTML(source, display, line) {
    let result;
    try {
      result = window.katex.renderToString(source, { displayMode: display, throwOnError: true, trust: false, maxExpand: 500, maxSize: 20, macros: {} });
    } catch (_) {
      result = `<span class="math-error">公式无法解析：<code>${escape(source)}</code></span>`;
    }
    const tag = display ? 'div' : 'span';
    const sourceDetails = display ? `<details class="math-source"><summary>源码</summary><code>${escape(source)}</code></details>` : '';
    return `<${tag} class="frontier-math${display ? ' frontier-math-block' : ''}" data-source-line="${line}" data-tex="${escape(source)}"${display ? '' : ` title="${escape(source)}"`}>${result}<button type="button" class="math-copy" title="复制 LaTeX" aria-label="复制 LaTeX">复制</button>${sourceDetails}</${tag}>`;
  }

  function parser(path, assets) {
    const md = window.markdownit({ html: false, linkify: false });
    md.use(window.markdownitFootnote).use(window.markdownitTaskLists);
    md.block.ruler.before('paragraph', 'frontier_anchor', (state, start, end, silent) => {
      const line = state.src.slice(state.bMarks[start] + state.tShift[start], state.eMarks[start]).trim();
      const match = /^<a\s+(?:id|name)=["']([\w:.-]+)["']\s*><\/a>$/i.exec(line);
      if (!match) return false;
      if (!silent) { const token = state.push('frontier_anchor', '', 0); token.content = match[1]; }
      state.line = start + 1;
      return true;
    }, { alt: ['paragraph', 'reference', 'blockquote', 'list'] });
    md.renderer.rules.frontier_anchor = (tokens, index) => `<a id="${escape(tokens[index].content)}"></a>\n`;
    const seen = Object.create(null);
    md.core.ruler.push('frontier_headings', state => {
      for (let index = 0; index < state.tokens.length; index++) {
        const token = state.tokens[index];
        if (token.type !== 'heading_open') continue;
        const inline = state.tokens[index + 1];
        const match = [...inline.content.matchAll(anchorPattern)][0];
        const label = inline.content.replace(anchorPattern, '').trim();
        const base = match ? match[1] : slug(label);
        const count = seen[base] || 0;
        seen[base] = count + 1;
        token.attrSet('id', base + (count ? '-' + count : ''));
        token.attrSet('data-source-line', String((token.map?.[0] || 0) + 1));
        if (match) { inline.content = label; inline.children = []; state.md.inline.parse(label, state.md, state.env, inline.children); }
      }
    });
    md.inline.ruler.before('escape', 'frontier_math', (state, silent) => {
      const start = state.pos, text = state.src;
      const open = text.startsWith('\\(', start) ? '\\(' : text[start] === '$' && text[start + 1] !== '$' ? '$' : '';
      if (!open) return false;
      const close = open === '$' ? '$' : '\\)';
      let end = start + open.length;
      while ((end = text.indexOf(close, end)) !== -1) {
        let slashes = 0; for (let pos = end - 1; pos >= 0 && text[pos] === '\\'; pos--) slashes++;
        if (!(slashes % 2) && end > start + open.length && (close !== '$' || text[end + 1] !== '$')) break;
        end += close.length;
      }
      if (end < 0) return false;
      if (!silent) { const token = state.push('frontier_math_inline', '', 0); token.content = text.slice(start + open.length, end); }
      state.pos = end + close.length;
      return true;
    });
    md.block.ruler.before('fence', 'frontier_math_block', (state, start, endLine, silent) => {
      const startPos = state.bMarks[start] + state.tShift[start], line = state.src.slice(startPos, state.eMarks[start]);
      const opener = line.startsWith('$$') ? '$$' : line.startsWith('\\[') ? '\\[' : '';
      if (!opener) return false;
      const closer = opener === '$$' ? '$$' : '\\]';
      let finish = start, endPos = line.indexOf(closer, opener.length);
      while (endPos < 0 && ++finish < endLine) endPos = state.src.slice(state.bMarks[finish], state.eMarks[finish]).indexOf(closer);
      if (finish >= endLine || endPos < 0) return false;
      const closePos = (finish === start ? startPos : state.bMarks[finish]) + endPos;
      if (state.src.slice(closePos + closer.length, state.eMarks[finish]).trim()) return false;
      if (!silent) { const token = state.push('frontier_math_block', '', 0); token.content = state.src.slice(startPos + opener.length, closePos).trim(); token.map = [start, finish + 1]; }
      state.line = finish + 1;
      return true;
    }, { alt: ['paragraph', 'reference', 'blockquote', 'list'] });
    md.renderer.rules.frontier_math_inline = (tokens, index) => mathHTML(tokens[index].content, false, '');
    md.renderer.rules.frontier_math_block = (tokens, index) => mathHTML(tokens[index].content, true, tokens[index].map[0] + 1);
    const defaultFence = md.renderer.rules.fence;
    md.renderer.rules.fence = (tokens, index, options, env, self) => tokens[index].info.trim().toLowerCase() === 'mermaid'
      ? `<div class="frontier-mermaid" data-source-line="${tokens[index].map[0] + 1}"><pre><code>${escape(tokens[index].content)}</code></pre></div>`
      : defaultFence(tokens, index, options, env, self);
    md.renderer.rules.table_open = () => '<div class="table-scroll"><button type="button" class="table-expand" aria-expanded="false">展开表格</button><table>\n';
    md.renderer.rules.table_close = () => '</table></div>\n';
    function resolve(url) {
      try {
        if (/^[a-z][a-z\d+.-]*:/i.test(url) || url.startsWith('//') || url.includes('\\')) return null;
        const base = new URL('/' + path.replace(/^\/+/, ''), 'https://local.invalid');
        const target = new URL(url, base);
        return { path: decodeURIComponent(target.pathname.slice(1)), hash: decodeURIComponent(target.hash) };
      } catch (_) { return null; }
    }
    md.renderer.rules.image = (tokens, index) => {
      const token = tokens[index], target = resolve(token.attrGet('src') || '');
      const alt = escape(token.content);
      if (!target || !target.path.startsWith('assets/') || !/\.(png|jpe?g|gif|webp|svg)$/i.test(target.path)) return alt;
      return `<img src="/api/media?path=${encodeURIComponent(target.path)}" alt="${alt}" loading="lazy">`;
    };
    md.renderer.rules.link_open = (tokens, index) => {
      const href = tokens[index].attrGet('href') || '';
      if (/^https?:\/\//i.test(href)) return `<a href="${escape(href)}" target="_blank" rel="noopener noreferrer">`;
      if (href.startsWith('#')) return `<a href="${escape(href)}">`;
      const target = resolve(href), asset = target && (assets || []).find(item => item.path === target.path && item.id);
      if (asset) return `<a href="/read/${encodeURIComponent(asset.id)}${escape(target.hash)}" data-action="asset:${escape(asset.id + target.hash)}">`;
      return '<a>';
    };
    return md;
  }

  function render(markdown, path = '', assets = []) { return parser(path, assets).render(String(markdown || '')); }
  function headings(element) { return Array.from(element.querySelectorAll('h1[id],h2[id],h3[id],h4[id],h5[id],h6[id]'), node => { const copy = node.cloneNode(true); copy.querySelectorAll('button,details').forEach(child => child.remove()); return { id: node.id, text: copy.textContent.trim(), level: Number(node.tagName.slice(1)) }; }); }
  async function enhance(element) {
    if (!element.dataset.frontierEnhanced) {
      element.dataset.frontierEnhanced = 'true';
      element.addEventListener('click', event => {
        const button = event.target.closest('.math-copy');
        if (button) {
          const promise = navigator.clipboard?.writeText(button.parentElement.dataset.tex);
          if (promise) promise.then(() => { button.textContent = '已复制'; setTimeout(() => { button.textContent = '复制'; }, 1200); });
        }
        const expand = event.target.closest('.table-expand');
        if (expand) {
          const wrapper = expand.closest('.table-scroll');
          const expanded = wrapper.classList.toggle('table-expanded');
          expand.setAttribute('aria-expanded', String(expanded));
          expand.textContent = expanded ? '收起表格' : '展开表格';
        }
      });
    }
    const jobs = [];
    for (const diagram of element.querySelectorAll('.frontier-mermaid')) {
      if (pendingDiagrams.has(diagram)) { jobs.push(pendingDiagrams.get(diagram)); continue; }
      if (diagram.dataset.enhanced) continue;
      diagram.dataset.enhanced = 'true';
      const source = diagram.querySelector('code').textContent;
      const frame = document.createElement('iframe');
      frame.title = 'Mermaid 图表';
      frame.setAttribute('sandbox', 'allow-scripts');
      const job = new Promise(resolve => {
        const finish = (ok, message) => { frame.dataset.rendered = ok ? 'true' : 'false'; if (!ok) { const error = document.createElement('p'); error.className = 'mermaid-error'; error.textContent = `图表渲染失败：${message || '未知错误'}`; diagram.append(error); } resolve(); };
        const timer = setTimeout(() => { window.removeEventListener('message', onMessage); finish(false, '渲染超时'); }, 10000);
        const onMessage = event => {
          if (event.source !== frame.contentWindow || event.origin !== 'null' || !event.data || event.data.type !== 'frontier-mermaid-result') return;
          clearTimeout(timer); window.removeEventListener('message', onMessage); finish(event.data.ok, event.data.error);
        };
        window.addEventListener('message', onMessage);
        frame.addEventListener('load', () => frame.contentWindow.postMessage({type: 'frontier-mermaid-render', source}, '*'), { once: true });
      });
      pendingDiagrams.set(diagram, job);
      jobs.push(job);
      frame.src = '/vendor/mermaid/frame.html';
      diagram.append(frame);
    }
    await Promise.all(jobs);
  }
  window.FrontierRenderer = { render, enhance, headings };
})();
