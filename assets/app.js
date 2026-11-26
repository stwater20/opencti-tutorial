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
const links = [...sidebar.querySelectorAll('nav a')];
let scrollPending = false;
function updateReading() {
  const active = [...sections].reverse().find(section => section.getBoundingClientRect().top < 170) || sections[0];
  links.forEach(link => { const current = link.hash === '#' + active.id; link.classList.toggle('active', current); if (current) link.setAttribute('aria-current', 'location'); else link.removeAttribute('aria-current'); });
  const article = document.querySelector('article');
  const start = article.getBoundingClientRect().top + window.scrollY;
  const end = start + article.offsetHeight - window.innerHeight;
  const progress = Math.round(Math.max(0, Math.min(1, (window.scrollY - start) / Math.max(1, end - start))) * 100);
  document.getElementById('progress-text').textContent = progress + '%';
  document.getElementById('progress-bar').style.width = progress + '%';
  scrollPending = false;
}
window.addEventListener('scroll', () => { if (!scrollPending) { scrollPending = true; requestAnimationFrame(updateReading); } }, { passive: true });
window.addEventListener('resize', updateReading);
updateReading();
const dialog = document.getElementById('search-dialog');
const input = document.getElementById('search-input');
const results = document.getElementById('search-results');
const searchIndex = sections.map(section => ({ id: section.id, title: section.querySelector('h2').textContent, text: section.textContent.replace(/\s+/g, ' ').trim() }));
function search() {
  const query = input.value.trim().toLocaleLowerCase();
  const matches = searchIndex.filter(item => !query || item.text.toLocaleLowerCase().includes(query));
  results.replaceChildren();
  document.getElementById('search-status').textContent = query ? (matches.length ? `找到 ${matches.length} 個相關章節` : '沒有找到相關章節。試試「資料」、「報告」或「部署」。') : '選擇章節，或輸入關鍵字搜尋。';
  for (const item of matches) {
    const li = document.createElement('li'); const a = document.createElement('a'); const detail = document.createElement('small');
    a.href = '#' + item.id; a.append(document.createTextNode(item.title));
    const matchAt = query ? item.text.toLocaleLowerCase().indexOf(query) : 0;
    const start = Math.max(0, matchAt - 20);
    detail.textContent = (start ? '…' : '') + item.text.slice(start, start + 85) + '…';
    a.append(detail); a.addEventListener('click', () => { dialog.close(); requestAnimationFrame(() => { const target = document.getElementById(item.id); target.setAttribute('tabindex', '-1'); target.focus({ preventScroll: true }); }); });
    li.append(a); results.append(li);
  }
}
function openSearch() { closeMenu(); dialog.showModal(); search(); input.focus(); }
document.querySelector('.search-trigger').addEventListener('click', openSearch);
document.getElementById('close-search').addEventListener('click', () => dialog.close());
input.addEventListener('input', search);
dialog.addEventListener('click', event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } });
document.addEventListener('keydown', event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !dialog.open && !event.target.closest('input,textarea,[contenteditable="true"]')) { event.preventDefault(); openSearch(); } });
