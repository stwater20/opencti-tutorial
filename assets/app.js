'use strict';
const menuButton = document.querySelector('.menu-toggle');
const sidebar = document.querySelector('.sidebar');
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
  const active = [...sections].reverse().find(section => section.getBoundingClientRect().top < 180) || sections[0];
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
  const query = input.value.trim().toLocaleLowerCase();
  const terms = query.split(/\s+/).filter(Boolean);
  const matches = searchIndex.filter(item => terms.every(term => (item.title + item.text).toLocaleLowerCase().includes(term)));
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
document.addEventListener('keydown', event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !dialog.open && !event.target.closest('input,textarea,[contenteditable="true"]')) { event.preventDefault(); openSearch(); } });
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

// Real screenshots remain ordinary image links when JavaScript is unavailable.
const screenshotLinks = document.querySelectorAll('.screenshot-link');
if (screenshotLinks.length) {
  const viewer = document.createElement('dialog');
  viewer.className = 'image-viewer';
  viewer.setAttribute('aria-labelledby', 'image-viewer-title');
  const heading = document.createElement('div'); heading.className = 'image-viewer-header';
  const title = document.createElement('h2'); title.id = 'image-viewer-title';
  const close = document.createElement('button'); close.type = 'button'; close.textContent = '關閉截圖';
  const img = document.createElement('img');
  heading.append(title, close); viewer.append(heading, img); document.body.append(viewer);
  close.addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target !== viewer) return;
    const rect = viewer.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) viewer.close();
  });
  screenshotLinks.forEach(link => link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const source = link.querySelector('img'); img.src = link.href; img.alt = source.alt;
    title.textContent = link.closest('figure').querySelector('figcaption strong').textContent;
    viewer.showModal(); close.focus();
  }));
}
