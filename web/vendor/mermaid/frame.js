(function () {
  'use strict';
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', htmlLabels: false, secure: ['securityLevel', 'startOnLoad', 'htmlLabels', 'secure'], maxTextSize: 50000 });
  window.addEventListener('message', async event => {
    if (event.source !== parent || event.origin !== location.origin || event.data?.type !== 'frontier-mermaid-render' || typeof event.data.source !== 'string') return;
    try {
      const result = await mermaid.render('diagram-svg', event.data.source);
      document.getElementById('diagram').innerHTML = result.svg;
      parent.postMessage({ type: 'frontier-mermaid-result', ok: true }, event.origin);
    } catch (error) {
      document.getElementById('diagram').textContent = '图表渲染失败：' + error.message;
      parent.postMessage({ type: 'frontier-mermaid-result', ok: false, error: error.message }, event.origin);
    }
  }, { once: true });
})();
