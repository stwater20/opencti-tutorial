'use strict';
(() => {
  const KEY = 'sectools.opencti.learning.v1';
  const PRACTICES = ['docker', 'sources', 'report'];
  const TITLES = { first: '踏出第一步', five: '持續探索', ten: '串起知識', docker: '部署起步', sources: '來源有據', report: '交付成果' };
  const empty = () => ({ version: 1, read: [], practice: [] });
  function normalize(value, ids) {
    if (!value || value.version !== 1 || !Array.isArray(value.read) || !Array.isArray(value.practice)) return empty();
    return { version: 1, read: [...new Set(value.read.filter(id => ids.includes(id)))], practice: [...new Set(value.practice.filter(id => PRACTICES.includes(id)))] };
  }
  function derive(state, ids) {
    const read = state.read.length;
    return { read, next: ids.find(id => !state.read.includes(id)) || null,
      badges: [...(read >= 1 ? ['first'] : []), ...(read >= 5 ? ['five'] : []), ...(read >= 10 ? ['ten'] : []), ...state.practice] };
  }
  function setMembership(state, kind, id, selected, ids) {
    const next = normalize(state, ids);
    if (!(kind === 'read' ? ids : kind === 'practice' ? PRACTICES : []).includes(id)) return next;
    next[kind] = selected ? [...new Set([...next[kind], id])] : next[kind].filter(value => value !== id);
    return next;
  }
  function toggle(state, kind, id, ids) {
    return setMembership(state, kind, id, !normalize(state, ids)[kind]?.includes(id), ids);
  }
  // Pure state rules are also exercised by the dependency-free Node checks.
  if (typeof module !== 'undefined' && module.exports) { module.exports = { KEY, empty, normalize, derive, toggle, setMembership }; return; }
  const data = document.getElementById('learning-data');
  if (!data) return;
  const chapters = JSON.parse(data.textContent);
  const ids = chapters.map(c => c.id);
  const prefix = document.body.dataset.prefix || '';
  let state = empty();
  let canStore = true;
  let warning = '';
  function readStore() {
    if (!canStore) return state;
    let raw;
    try { raw = localStorage.getItem(KEY); }
    catch { canStore = false; warning = '目前無法保存進度，變更只在這個頁面暫時保留；重載或離開後可能遺失。'; return state; }
    if (!raw) { warning = ''; return empty(); }
    try {
      const parsed = JSON.parse(raw);
      if (!parsed || parsed.version !== 1 || !Array.isArray(parsed.read) || !Array.isArray(parsed.practice)) throw new Error('Invalid learning data');
      warning = '';
      return normalize(parsed, ids);
    } catch {
      warning = '原有學習紀錄無法讀取，目前顯示未完成。重新標記或勾選後，會以新的紀錄取代。';
      return empty();
    }
  }
  function persist(reset = false) {
    if (!canStore) return;
    try { if (reset) localStorage.removeItem(KEY); else localStorage.setItem(KEY, JSON.stringify(state)); warning = ''; }
    catch { canStore = false; warning = '目前無法保存進度，變更只在這個頁面暫時保留；重載或離開後可能遺失。'; }
  }
  function render(message = '') {
    const view = derive(state, ids);
    document.querySelectorAll('[data-complete-chapter]').forEach(button => {
      const done = state.read.includes(button.dataset.completeChapter);
      button.disabled = false;
      button.setAttribute('aria-pressed', String(done));
      button.textContent = done ? '已標記已讀 · 再按可撤銷' : '標記本章已讀';
    });
    document.querySelectorAll('[data-practice]').forEach(input => { input.disabled = false; input.checked = state.practice.includes(input.dataset.practice); });
    document.querySelectorAll('[data-badge]').forEach(card => {
      const done = view.badges.includes(card.dataset.badge);
      card.classList.toggle('is-earned', done);
      card.querySelector('[data-badge-status]').textContent = done ? '✓ 已取得' : '尚未取得';
    });
    document.querySelectorAll('[data-learning-count]').forEach(el => { el.textContent = `${view.read}／${ids.length} 章已讀`; });
    const count = document.getElementById('learning-count');
    if (count) {
      count.textContent = view.read;
      document.getElementById('learning-progress').value = view.read;
      document.getElementById('learning-earned').textContent = `已取得 ${view.badges.length}／6 枚徽章`;
      const next = document.getElementById('learning-next');
      const chapter = chapters.find(c => c.id === view.next);
      next.href = chapter ? prefix + 'chapters/' + chapter.id + '.html' : '#roadmap';
      next.textContent = chapter ? chapter.title + ' ↗' : '回顧完整學習目錄 ↗';
      document.getElementById('learning-next-label').textContent = chapter ? '接著閱讀 · 依章節順序' : '所有章節都已標記已讀';
    }
    document.querySelectorAll('[data-storage-notice]').forEach(el => {
      el.textContent = warning || '進度只儲存在目前瀏覽器，不需帳號、不會跨裝置同步；清除網站資料也會移除進度。';
      el.classList.toggle('storage-warning', Boolean(warning));
    });
    document.querySelectorAll('[data-learning-feedback]').forEach(el => { el.textContent = message ? message + (warning ? ' ' + warning : '') : ''; });
  }
  function change(kind, id, selected) {
    state = readStore(); // Merge a deliberate change with the latest state from another tab.
    const before = derive(state, ids).badges;
    state = setMembership(state, kind, id, selected, ids);
    const after = derive(state, ids).badges;
    const gained = after.filter(key => !before.includes(key));
    const removed = before.filter(key => !after.includes(key));
    persist();
    const saved = canStore ? '進度已儲存。' : '進度已暫時更新。';
    render(saved + (gained.length ? ' 取得徽章：' + gained.map(key => TITLES[key]).join('、') + '。' : '') + (removed.length ? ' 已取消徽章：' + removed.map(key => TITLES[key]).join('、') + '。' : ''));
  }
  document.querySelectorAll('[data-complete-chapter]').forEach(button => button.addEventListener('click', () => change('read', button.dataset.completeChapter, button.getAttribute('aria-pressed') !== 'true')));
  document.querySelectorAll('[data-practice]').forEach(input => input.addEventListener('change', () => change('practice', input.dataset.practice, input.checked)));
  const reset = document.getElementById('reset-learning');
  if (reset) {
    const dialog = document.getElementById('reset-learning-dialog');
    const cancel = document.getElementById('cancel-reset-learning');
    reset.disabled = false;
    reset.addEventListener('click', () => { dialog.showModal(); cancel.focus(); });
    cancel.addEventListener('click', () => dialog.close());
    document.getElementById('confirm-reset-learning').addEventListener('click', () => {
      state = empty(); persist(true); render(canStore ? '本手冊的學習進度已重設。' : '本頁進度已重設；無法確認瀏覽器中原有紀錄是否已清除。'); dialog.close();
    });
    dialog.addEventListener('close', () => reset.focus());
  }
  window.addEventListener('storage', event => {
    if (!canStore) return; // Keep this page's unsaved changes instead of claiming a sync.
    if (event.key !== KEY && event.key !== null) return;
    state = readStore(); render('已同步這個瀏覽器其他分頁的學習紀錄。');
  });
  state = readStore(); render();
})();
