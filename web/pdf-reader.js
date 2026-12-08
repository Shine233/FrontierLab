import * as pdfjs from './vendor/pdfjs/build/pdf.mjs';

const resources = new URL('./vendor/pdfjs/', import.meta.url);
pdfjs.GlobalWorkerOptions.workerSrc = new URL('build/pdf.worker.mjs', resources).href;
globalThis.pdfjsLib = pdfjs;
const { EventBus, PDFFindController, PDFLinkService, PDFViewer, ScrollMode, SpreadMode } = await import('./vendor/pdfjs/web/pdf_viewer.mjs');

export async function mountPDF(container, { url, attachment, position, annotations = [], onSelection, onPosition, onNavigate, onError } = {}) {
  const abort = new AbortController();
  const signal = abort.signal;
  let destroyed = false, notes = annotations, pdf, positionTimer, drag;
  const identity = { attachment_id: attachment?.id || attachment?.attachment_id, source_hash: attachment?.source_hash || attachment?.sha256 };
  const root = document.createElement('div');
  root.className = 'frontier-pdf';
  const toolbar = document.createElement('div');
  toolbar.className = 'frontier-pdf-toolbar';
  const body = document.createElement('div');
  body.className = 'frontier-pdf-body';
  const side = document.createElement('aside');
  side.className = 'frontier-pdf-sidebar';
  side.hidden = true;
  const stage = document.createElement('div');
  stage.className = 'frontier-pdf-stage';
  const scroll = document.createElement('div');
  scroll.className = 'frontier-pdf-scroll';
  const pages = document.createElement('div');
  pages.className = 'pdfViewer';
  scroll.append(pages); stage.append(scroll); body.append(side, stage); root.append(toolbar, body); container.append(root);
  const control = (tag, label, parent = toolbar) => {
    const element = document.createElement(tag);
    element.setAttribute('aria-label', label);
    element.title = label;
    parent.append(element);
    return element;
  };
  const button = (label, text, action, parent) => {
    const element = control('button', label, parent);
    element.type = 'button'; element.textContent = text;
    element.addEventListener('click', action, { signal });
    return element;
  };
  const select = (label, entries) => {
    const element = control('select', label);
    for (const [value, text] of entries) element.add(new Option(text, value));
    return element;
  };
  const eventBus = new EventBus();
  const linkService = new PDFLinkService({ eventBus, externalLinkTarget: 0 });
  linkService.externalLinkEnabled = false;
  const findController = new PDFFindController({ eventBus, linkService });
  const viewer = new PDFViewer({ container: scroll, viewer: pages, eventBus, linkService, findController, abortSignal: signal, annotationMode: pdfjs.AnnotationMode.ENABLE, imageResourcesPath: new URL('web/images/', resources).href });
  linkService.setViewer(viewer);
  const loading = pdfjs.getDocument({ url, isEvalSupported: false, enableXfa: false, cMapUrl: new URL('cmaps/', resources).href, cMapPacked: true, standardFontDataUrl: new URL('standard_fonts/', resources).href });
  const fail = error => { if (!destroyed) onError?.(error); };
  try { pdf = await loading.promise; } catch (error) { abort.abort(); root.remove(); fail(error); throw error; }
  if (destroyed) { await pdf.destroy(); throw new Error('PDF reader destroyed'); }
  const pagesReady = new Promise(resolve => eventBus.on('pagesinit', resolve, { once: true }));
  linkService.setDocument(pdf); viewer.setDocument(pdf);
  let labels = await pdf.getPageLabels().catch(() => null);
  if (labels) viewer.setPageLabels(labels);
  button('上一页', '‹', () => viewer.previousPage());
  const pageInput = control('input', '文件页码'); pageInput.type = 'number'; pageInput.min = '1'; pageInput.max = String(pdf.numPages); pageInput.value = '1';
  const pageLabel = document.createElement('span'); toolbar.append(pageLabel);
  const syncPage = () => { const index = viewer.currentPageNumber - 1; pageInput.value = String(index + 1); pageLabel.textContent = `/ ${pdf.numPages}${labels?.[index] ? ` · 印刷页 ${labels[index]}` : ''}`; };
  pageInput.addEventListener('change', () => { viewer.currentPageNumber = Math.max(1, Math.min(pdf.numPages, Number(pageInput.value) || 1)); syncPage(); }, { signal });
  button('下一页', '›', () => viewer.nextPage());
  button('缩小', '−', () => { viewer.currentScale /= 1.2; });
  const zoom = select('缩放', [['page-width', '适宽'], ['page-fit', '整页'], ['auto', '自动'], ['1', '100%'], ['1.5', '150%'], ['2', '200%']]);
  zoom.addEventListener('change', () => { viewer.currentScaleValue = zoom.value; }, { signal });
  button('放大', '+', () => { viewer.currentScale *= 1.2; });
  button('顺时针旋转', '⟳', () => { viewer.pagesRotation = (viewer.pagesRotation + 90) % 360; });
  const mode = select('页面布局', [['continuous', '连续'], ['single', '单页'], ['spread', '双页']]);
  mode.addEventListener('change', () => { viewer.spreadMode = mode.value === 'spread' ? SpreadMode.ODD : SpreadMode.NONE; viewer.scrollMode = mode.value === 'continuous' ? ScrollMode.VERTICAL : ScrollMode.PAGE; }, { signal });
  const search = control('input', '搜索文内'); search.type = 'search'; search.placeholder = '搜索文内';
  const find = type => eventBus.dispatch('find', { source: root, type, query: search.value, highlightAll: true, caseSensitive: false, entireWord: false, findPrevious: false, matchDiacritics: false });
  search.addEventListener('input', () => find(''), { signal });
  search.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); find('again'); } }, { signal });
  button('下一个匹配', '↓', () => find('again'));
  const status = document.createElement('span'); status.className = 'frontier-pdf-find-status'; toolbar.append(status);
  eventBus.on('updatefindmatchescount', ({ matchesCount }) => { status.textContent = matchesCount?.total ? `${matchesCount.current}/${matchesCount.total}` : ''; });
  eventBus.on('updatefindcontrolstate', ({ state }) => { if (state === 1) status.textContent = '无结果'; });
  const region = button('区域选择', '区域', () => { const active = root.classList.toggle('select-region'); region.setAttribute('aria-pressed', String(active)); });
  region.setAttribute('aria-pressed', 'false');
  const brightness = control('input', '纸张亮度'); brightness.type = 'range'; brightness.min = '50'; brightness.max = '120'; brightness.value = '100';
  brightness.addEventListener('input', () => { pages.style.filter = `brightness(${Number(brightness.value)}%)`; }, { signal });
  const download = control('a', '下载原件'); download.textContent = '下载'; download.href = url; download.download = attachment?.name || 'document.pdf';
  const sidebar = async kind => {
    if (!side.hidden && side.dataset.kind === kind) { side.hidden = true; return; }
    side.hidden = false; side.dataset.kind = kind; side.replaceChildren();
    if (kind === 'outline') {
      const outline = await pdf.getOutline();
      if (destroyed || side.dataset.kind !== kind) return;
      const appendItems = (items, parent) => { for (const item of items || []) { const row = document.createElement('div'); const entry = button('跳转目录', item.title, () => { if (item.dest) linkService.goToDestination(item.dest).catch(fail); }, row); entry.disabled = !item.dest; parent.append(row); if (item.items?.length) { const children = document.createElement('div'); children.className = 'frontier-pdf-outline-children'; row.append(children); appendItems(item.items, children); } } };
      if (outline?.length) appendItems(outline, side); else side.textContent = '无目录';
    } else {
      for (let index = 0; index < pdf.numPages; index++) {
        if (destroyed || side.hidden || side.dataset.kind !== kind) break;
        const page = await pdf.getPage(index + 1); if (destroyed || side.hidden || side.dataset.kind !== kind) break;
        const thumbnail = button(`第 ${index + 1} 页`, '', () => { viewer.currentPageNumber = index + 1; }, side);
        thumbnail.className = 'frontier-pdf-thumbnail';
        const canvas = document.createElement('canvas'); const viewport = page.getViewport({ scale: 0.2 }); canvas.width = Math.ceil(viewport.width); canvas.height = Math.ceil(viewport.height); thumbnail.append(canvas, document.createTextNode(labels?.[index] || String(index + 1)));
        await page.render({ canvasContext: canvas.getContext('2d'), viewport }).promise.catch(fail);
      }
    }
  };
  button('目录', '目录', () => sidebar('outline').catch(fail));
  button('缩略图', '缩略图', () => sidebar('thumbs').catch(fail));
  const getPosition = () => ({ type: 'pdf', ...identity, page_index: viewer.currentPageNumber - 1, scale: viewer.currentScaleValue, rotation: viewer.pagesRotation, scroll_top: scroll.scrollTop, scroll_left: scroll.scrollLeft });
  const positionChanged = () => { clearTimeout(positionTimer); positionTimer = setTimeout(() => { if (!destroyed) onPosition?.(getPosition()); }, 120); };
  const validAnchor = anchor => anchor?.type === 'pdf' && anchor.attachment_id === identity.attachment_id && anchor.source_hash === identity.source_hash && Number.isInteger(anchor.page_index) && anchor.page_index >= 0 && anchor.page_index < pdf.numPages && (anchor.quads === undefined || Array.isArray(anchor.quads));
  const overlay = pageIndex => {
    const view = viewer.getPageView(pageIndex); if (!view?.div || !view.viewport) return;
    view.div.querySelector('.frontier-pdf-overlays')?.remove();
    const layer = document.createElement('div'); layer.className = 'frontier-pdf-overlays';
    for (const note of notes || []) {
      const anchor = note.anchor;
      if (!validAnchor(anchor) || anchor.page_index !== pageIndex || note.deleted) continue;
      for (const quad of anchor.quads || []) {
        if (!Array.isArray(quad) || quad.length !== 4 || !quad.every(Number.isFinite)) continue;
        const rect = view.viewport.convertToViewportRectangle(quad);
        const highlight = document.createElement('button'); highlight.type = 'button'; highlight.className = 'frontier-pdf-highlight'; highlight.setAttribute('aria-label', '打开批注');
        highlight.style.left = `${Math.min(rect[0], rect[2])}px`; highlight.style.top = `${Math.min(rect[1], rect[3])}px`; highlight.style.width = `${Math.abs(rect[2] - rect[0])}px`; highlight.style.height = `${Math.abs(rect[3] - rect[1])}px`;
        highlight.addEventListener('click', () => onNavigate?.(note), { signal }); layer.append(highlight);
      }
    }
    view.div.append(layer);
  };
  const refresh = () => { for (let index = 0; index < pdf.numPages; index++) overlay(index); };
  eventBus.on('pagerendered', ({ pageNumber }) => overlay(pageNumber - 1));
  eventBus.on('textlayerrendered', ({ pageNumber }) => overlay(pageNumber - 1));
  eventBus.on('scalechanging', () => { requestAnimationFrame(refresh); positionChanged(); });
  eventBus.on('rotationchanging', () => { requestAnimationFrame(refresh); positionChanged(); });
  eventBus.on('pagechanging', () => { syncPage(); positionChanged(); });
  scroll.addEventListener('scroll', positionChanged, { passive: true, signal });
  const makeSelection = (index, rectangles, quote) => {
    const view = viewer.getPageView(index), bounds = view.div.getBoundingClientRect();
    const clipped = rectangles.map(rect => ({ left: Math.max(rect.left, bounds.left), top: Math.max(rect.top, bounds.top), right: Math.min(rect.right, bounds.right), bottom: Math.min(rect.bottom, bounds.bottom) })).filter(rect => rect.right - rect.left > 1 && rect.bottom - rect.top > 1);
    if (!clipped.length) return;
    const quads = clipped.map(rect => view.viewport.convertToPdfPoint(rect.left - bounds.left, rect.top - bounds.top).concat(view.viewport.convertToPdfPoint(rect.right - bounds.left, rect.bottom - bounds.top)));
    const first = clipped[0]; onSelection?.({ anchor: { type: 'pdf', ...identity, page_index: index, quads }, quote, rect: { left: first.left, top: first.top, right: first.right, bottom: first.bottom, width: first.right - first.left, height: first.bottom - first.top } });
  };
  scroll.addEventListener('mouseup', () => {
    if (root.classList.contains('select-region')) return;
    const selection = window.getSelection(); if (!selection || selection.isCollapsed || !selection.rangeCount) return;
    const range = selection.getRangeAt(0), page = (range.startContainer.nodeType === Node.ELEMENT_NODE ? range.startContainer : range.startContainer.parentElement)?.closest('.page');
    if (!page || !pages.contains(page) || !page.contains(range.endContainer)) return;
    makeSelection(Number(page.dataset.pageNumber) - 1, [...range.getClientRects()], selection.toString());
  }, { signal });
  scroll.addEventListener('pointerdown', event => {
    if (!root.classList.contains('select-region') || event.button !== 0) return;
    const page = event.target.closest('.page'); if (!page) return;
    event.preventDefault(); drag = { page, x: event.clientX, y: event.clientY }; scroll.setPointerCapture(event.pointerId);
  }, { signal });
  scroll.addEventListener('pointerup', event => {
    if (!drag) return;
    const rect = { left: Math.min(drag.x, event.clientX), right: Math.max(drag.x, event.clientX), top: Math.min(drag.y, event.clientY), bottom: Math.max(drag.y, event.clientY) };
    makeSelection(Number(drag.page.dataset.pageNumber) - 1, [rect], ''); drag = null;
  }, { signal });
  scroll.addEventListener('pointercancel', () => { drag = null; }, { signal });
  const goTo = anchor => {
    if (!validAnchor(anchor)) return false;
    const quad = anchor.quads?.[0];
    if (quad && Array.isArray(quad) && quad.length === 4 && quad.every(Number.isFinite)) viewer.scrollPageIntoView({ pageNumber: anchor.page_index + 1, destArray: [null, { name: 'XYZ' }, Math.min(quad[0], quad[2]), Math.max(quad[1], quad[3]), null], allowNegativeOffset: true });
    else viewer.currentPageNumber = anchor.page_index + 1;
    return true;
  };
  await pagesReady;
  if (position?.attachment_id === identity.attachment_id && position?.source_hash === identity.source_hash) {
    if (Number.isInteger(position.rotation) && position.rotation % 90 === 0) viewer.pagesRotation = ((position.rotation % 360) + 360) % 360;
    viewer.currentScaleValue = position.scale || 'page-width';
    viewer.currentPageNumber = Math.max(1, Math.min(pdf.numPages, (position.page_index || 0) + 1));
    if (Number.isFinite(position.scroll_top)) scroll.scrollTop = position.scroll_top;
    if (Number.isFinite(position.scroll_left)) scroll.scrollLeft = position.scroll_left;
  } else viewer.currentScaleValue = 'page-width';
  syncPage();
  return { destroy() { if (destroyed) return; destroyed = true; clearTimeout(positionTimer); abort.abort(); viewer.setDocument(null); linkService.setDocument(null); loading.destroy().catch(() => {}); root.remove(); }, setAnnotations(value) { notes = Array.isArray(value) ? value : []; refresh(); }, goTo, getPosition };
}
