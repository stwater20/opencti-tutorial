'use strict';
const illustration = document.querySelector('.hero-art');
const motion = illustration?.querySelector('.map-motion');
if (motion) {
  motion.addEventListener('click', () => illustration.classList.toggle('is-paused'));
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      illustration.classList.toggle('is-away', !entry.isIntersecting);
    }).observe(illustration);
  }
  motion.hidden = false;
  illustration.classList.add('is-ready');
}
const menuButton = document.querySelector('.menu-toggle');
const sidebar = document.querySelector('.sidebar');
// Keep the drawer below the actual header when labels wrap or text is enlarged.
const header = document.querySelector('.header');
function syncHeaderOffset() {
  document.documentElement.style.setProperty('--header-offset', `${Math.ceil(header.getBoundingClientRect().height)}px`);
}
syncHeaderOffset();
if ('ResizeObserver' in window) new ResizeObserver(syncHeaderOffset).observe(header);
else window.addEventListener('resize', syncHeaderOffset);
function closeMenu() { sidebar.classList.remove('open'); menuButton.setAttribute('aria-expanded', 'false'); }
menuButton.addEventListener('click', () => { const open = sidebar.classList.toggle('open'); menuButton.setAttribute('aria-expanded', String(open)); });
sidebar.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
document.addEventListener('click', event => { if (!sidebar.contains(event.target) && !menuButton.contains(event.target)) closeMenu(); });
document.addEventListener('keydown', event => { if (event.key === 'Escape' && sidebar.classList.contains('open')) { closeMenu(); menuButton.focus(); } });
const nodeDetails = {
  report: ['報告：先保留證據的出處。', '記下報告來源、發布日期與原始連結。報告可以收錄多個物件，但共同出現在一份報告裡，不代表每兩個物件之間都存在已證實的關係。'],
  actor: ['入侵活動群集：不要急著替攻擊者取名字。', '這是虛構的活動集合，用來練習整理具有共同特徵的行為。將活動歸因到某個真實組織，需要更多證據；名稱相似或使用相同工具，都不足以單獨證明身分。'],
  malware: ['惡意程式：同一種工具，可能被不同對象使用。', '圖中的「使用」關係是教學情境的假設。真正建立關係前，要找到原始報告的支持內容，並保留適用時間與信心依據；不能只靠工具名稱就推定攻擊者。'],
  domain: ['網域：看見一筆資料，不等於可以直接封鎖。', 'login.example 是保留作為範例的網域，不是真實威脅指標。實務上應先核對觀察時間、來源與使用情境，再決定是否建立指標、查詢內部紀錄或交由分析師確認。']
};
document.querySelectorAll('[data-node]').forEach(button => button.addEventListener('click', () => {
  document.querySelectorAll('[data-node]').forEach(node => { node.classList.toggle('selected', node === button); node.setAttribute('aria-pressed', String(node === button)); });
  const [title, description] = nodeDetails[button.dataset.node];
  document.getElementById('node-title').textContent = title;
  document.getElementById('node-description').textContent = description;
}));
const sections = [...document.querySelectorAll('.article-section')];
const tocLinks = [...document.querySelectorAll('.chapter-toc > a')];
let scrollPending = false;
function updateReading() {
  scrollPending = false;
  const article = document.querySelector('article');
  if (!article) return;
  const active = [...sections].reverse().find(section => !section.hidden && section.getBoundingClientRect().top < 180) || sections[0];
  tocLinks.forEach(link => { const current = active && link.hash === '#' + active.id; link.classList.toggle('active', current); if (current) link.setAttribute('aria-current', 'location'); else link.removeAttribute('aria-current'); });
  const start = article.getBoundingClientRect().top + window.scrollY;
  const end = start + article.offsetHeight - window.innerHeight;
  const progress = Math.round(Math.max(0, Math.min(1, (window.scrollY - start) / Math.max(1, end - start))) * 100);
  const progressText = document.getElementById('progress-text');
  if (progressText) { progressText.textContent = progress + '%'; document.getElementById('progress-bar').style.width = progress + '%'; }
}
window.addEventListener('scroll', () => { if (!scrollPending) { scrollPending = true; requestAnimationFrame(updateReading); } }, { passive: true });
window.addEventListener('resize', updateReading);
updateReading();
const dialog = document.getElementById('search-dialog');
const input = document.getElementById('search-input');
const results = document.getElementById('search-results');
const status = document.getElementById('search-status');
const prefix = document.body.dataset.prefix || '';
let searchIndex = null;
let loading = false;
async function loadSearch() {
  if (searchIndex || loading) return;
  loading = true; status.textContent = '正在載入章節索引…';
  try {
    const response = await fetch(prefix + 'assets/search-index.json');
    if (!response.ok) throw new Error('Index unavailable');
    searchIndex = await response.json(); search();
  } catch {
    status.textContent = '目前無法載入搜尋。請使用章節目錄，或關閉搜尋後重試。';
  } finally { loading = false; }
}
function search() {
  if (!searchIndex) return;
  const query = input.value.trim().toLocaleLowerCase()
    .replace(/\bmitre[\s-]*att(?:a|&|＆)ck\b/g, 'mitre att&ck')
    .replace(/\bstix(?=2\.1\b)/g, 'stix ');
  const terms = query.split(/\s+/).filter(Boolean);
  const matches = searchIndex.filter(item => terms.every(term => (item.title + item.text).toLocaleLowerCase().includes(term)));
  if (terms.length) {
    const titleScore = item => {
      const title = item.title.toLocaleLowerCase();
      return terms.filter(term => title.includes(term)).length + Number(title.startsWith(query));
    };
    matches.sort((a, b) => titleScore(b) - titleScore(a));
  }
  results.replaceChildren();
  status.textContent = query ? (matches.length ? `找到 ${matches.length} 個相關章節` : '沒有找到相關章節。試試「Docker」、「Token」或「備份」。') : '搜尋全手冊，或直接選擇一個章節。';
  for (const item of matches) {
    const li = document.createElement('li'); const a = document.createElement('a'); const detail = document.createElement('small');
    a.href = prefix + item.url; a.append(document.createTextNode(item.title));
    const matchAt = query ? item.text.toLocaleLowerCase().indexOf(terms[0]) : 0;
    const start = Math.max(0, matchAt - 20);
    detail.textContent = (start ? '…' : '') + item.text.slice(start, start + 95) + '…';
    a.append(detail); li.append(a); results.append(li);
  }
}
function openSearch() { closeMenu(); dialog.showModal(); if (searchIndex) search(); else loadSearch(); input.focus(); }
document.querySelector('.search-trigger').addEventListener('click', openSearch);
document.getElementById('close-search').addEventListener('click', () => dialog.close());
input.addEventListener('input', search);
dialog.addEventListener('click', event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } });
document.addEventListener('keydown', event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !document.querySelector('dialog[open]') && !event.target.closest('input,textarea,[contenteditable="true"]')) { event.preventDefault(); openSearch(); } });
document.querySelectorAll('.terminal:not([data-output])').forEach(terminal => {
  const code = terminal.querySelector('pre code');
  if (!code) return;
  const button = document.createElement('button'); button.type = 'button'; button.className = 'copy-code'; button.textContent = '複製'; button.setAttribute('aria-label', '複製此程式碼區塊');
  const label = terminal.querySelector('.terminal-title,.terminal-label');
  if (label) label.append(button); else terminal.prepend(button);
  button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(code.textContent); button.textContent = '已複製'; }
    catch { button.textContent = '請手動選取複製'; }
    setTimeout(() => { button.textContent = '複製'; }, 2200);
  });
});

// Progressive enhancement: without JavaScript each screenshot still opens its original image.
const screenshotLinks = document.querySelectorAll('.screenshot-link');
if (screenshotLinks.length) {
  const viewer = document.createElement('dialog');
  viewer.className = 'image-viewer';
  viewer.setAttribute('aria-labelledby', 'image-viewer-title');
  viewer.setAttribute('aria-describedby', 'image-viewer-help');
  const heading = document.createElement('div'); heading.className = 'image-viewer-header';
  const title = document.createElement('h2'); title.id = 'image-viewer-title';
  const close = document.createElement('button'); close.type = 'button'; close.textContent = '關閉截圖';
  const controls = document.createElement('div'); controls.className = 'image-viewer-controls';
  const zoom = document.createElement('button'); zoom.type = 'button'; zoom.textContent = '原始尺寸';
  zoom.setAttribute('aria-pressed', 'false');
  const original = document.createElement('a'); original.textContent = '開啟原圖';
  original.target = '_blank'; original.rel = 'noopener';
  original.setAttribute('aria-label', '在新分頁開啟原始截圖');
  const help = document.createElement('p'); help.id = 'image-viewer-help';
  help.className = 'image-viewer-help'; help.setAttribute('aria-live', 'polite');
  const viewport = document.createElement('div'); viewport.className = 'image-viewer-viewport';
  viewport.tabIndex = 0; viewport.setAttribute('role', 'region');
  viewport.setAttribute('aria-label', '截圖檢視區，可捲動查看放大後的細節');
  const img = document.createElement('img'); img.decoding = 'async';
  let opener = null;
  function focusGraph() {
    // At native resolution, start on the uses edge instead of the navigation pane.
    if (!opener?.classList.contains('map-view') || !viewer.classList.contains('is-detail')) return;
    viewport.scrollLeft = img.clientWidth * (803 / 1280) - viewport.clientWidth / 2;
    viewport.scrollTop = img.clientHeight * (407 / 720) - viewport.clientHeight / 2;
  }
  function setImageDetail(detail) {
    viewer.classList.toggle('is-detail', detail);
    zoom.setAttribute('aria-pressed', String(detail));
    help.textContent = detail
      ? '目前以原始尺寸顯示。可左右、上下捲動查看細節，或開啟原圖使用瀏覽器縮放。'
      : '目前顯示完整截圖。選擇「原始尺寸」可閱讀介面文字，或在新分頁開啟原圖。';
  }
  img.addEventListener('load', () => {
    viewer.style.setProperty('--image-width', img.naturalWidth + 'px');
    focusGraph();
  });
  img.addEventListener('error', () => {
    help.textContent = '截圖暫時無法載入，請使用「開啟原圖」查看，或關閉後重試。';
  });
  heading.append(title, close); controls.append(zoom, original);
  viewport.append(img); viewer.append(heading, controls, help, viewport); document.body.append(viewer);
  close.addEventListener('click', () => viewer.close());
  zoom.addEventListener('click', () => {
    setImageDetail(!viewer.classList.contains('is-detail'));
    focusGraph();
  });
  viewer.addEventListener('close', () => {
    if (opener && opener.isConnected) opener.focus({ preventScroll: true });
  });
  viewer.addEventListener('click', event => {
    if (event.target !== viewer) return;
    const rect = viewer.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) viewer.close();
  });
  screenshotLinks.forEach(link => {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      if (typeof viewer.showModal !== 'function') return;
      event.preventDefault();
      opener = link;
      const source = link.querySelector('img');
      img.alt = source ? source.alt : 'OpenCTI 實際操作截圖';
      img.src = link.href; original.href = link.href;
      viewer.style.setProperty('--image-width', (source?.naturalWidth || source?.width || 1280) + 'px');
      title.textContent = link.closest('figure')?.querySelector('figcaption strong')?.textContent || img.alt;
      setImageDetail(window.matchMedia('(max-width: 720px)').matches);
      viewer.showModal(); viewport.scrollTop = 0; viewport.scrollLeft = 0; focusGraph(); close.focus();
    });
  });
}

// The official-document map remains complete and readable without JavaScript.
const coverageInput = document.getElementById('coverage-filter');
if (coverageInput) {
  const coverageStatus = document.getElementById('coverage-status');
  const coverageGroups = [...document.querySelectorAll('section.coverage-group')];
  const coverageRows = [...document.querySelectorAll('tr[data-coverage-row]')].map(row => ({
    row, text: row.textContent.toLocaleLowerCase()
  }));
  if (coverageStatus) {
    coverageStatus.setAttribute('role', 'status');
    coverageStatus.setAttribute('aria-live', 'polite');
  }
  function filterCoverage() {
    const terms = coverageInput.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visible = 0;
    coverageRows.forEach(({ row, text }) => {
      const match = terms.every(term => text.includes(term));
      row.hidden = !match;
      if (match) visible += 1;
    });
    coverageGroups.forEach(group => {
      group.hidden = ![...group.querySelectorAll('tr[data-coverage-row]')].some(row => !row.hidden);
    });
    tocLinks.forEach(link => {
      const target = document.getElementById(link.hash.slice(1));
      if (target?.classList.contains('coverage-group')) link.hidden = target.hidden;
    });
    if (coverageStatus) {
      coverageStatus.textContent = visible
        ? `顯示 ${visible} 個官方入口，共 ${coverageRows.length} 個。${terms.length ? '清除搜尋文字即可顯示全部。' : '可用主題、章節或英文關鍵字篩選。'}`
        : '沒有符合的官方入口。試試較短的關鍵字，或清除搜尋文字顯示全部。';
    }
    updateReading();
  }
  coverageInput.addEventListener('input', filterCoverage);
  filterCoverage();
}
