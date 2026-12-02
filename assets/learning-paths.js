'use strict';
(() => {
  const KEY = 'sectools.opencti.learning.v1';
  function parseProgress(raw) {
    if (!raw) return { read: [], status: 'ok' };
    try {
      const value = JSON.parse(raw);
      if (!value || value.version !== 1 || !Array.isArray(value.read) || !Array.isArray(value.practice)) throw new Error('Invalid progress');
      return { read: [...new Set(value.read.filter(id => typeof id === 'string'))], status: 'ok' };
    } catch { return { read: [], status: 'invalid' }; }
  }
  function readStoredProgress(storage) {
    try { return parseProgress(storage.getItem(KEY)); }
    catch { return { read: [], status: 'unavailable' }; }
  }
  function routeProgress(chapters, read) {
    const completed = new Set(read);
    const done = chapters.filter(chapter => completed.has(chapter.id)).length;
    return { done, total: chapters.length, next: chapters.find(chapter => !completed.has(chapter.id)) || null };
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = { KEY, parseProgress, readStoredProgress, routeProgress }; return; }
  const source = document.getElementById('learning-routes-data');
  if (!source) return;
  const config = JSON.parse(source.textContent);
  const en = config.lang === 'en';
  const copy = en ? {
    count: (done, total) => `${done} / ${total} chapters marked as read`,
    next: title => `Read next: ${title}`, review: 'All marked as read · revisit the first chapter',
    mark: 'Read', unavailable: 'Reading records are unavailable. Your route links remain usable; no progress has been changed.',
    invalid: 'The saved reading record could not be read. Routes currently show no completed chapters; no record has been overwritten.',
    temporary: 'This page is showing temporary progress. It may be lost when you reload or leave.',
    unknown: 'Reading progress is unavailable', start: 'Start this route',
  } : {
    count: (done, total) => `已讀 ${done}／${total} 章`,
    next: title => `接著閱讀：${title}`, review: '本路線皆已讀 · 從第一章回顧',
    mark: '已讀', unavailable: '目前無法讀取閱讀紀錄，仍可使用路線連結；本站沒有變更你的進度。',
    invalid: '原有閱讀紀錄無法讀取，路線暫時顯示沒有已讀章節；本站沒有覆寫紀錄。',
    temporary: '目前顯示的是本頁暫存進度，重載或離開後可能遺失。',
    unknown: '目前無法顯示閱讀進度', start: '開始這條路線',
  };
  let state;
  const readStore = () => {
    try { return readStoredProgress(window.localStorage); }
    catch { return { read: [], status: 'unavailable' }; }
  };
  function render() {
    config.routes.forEach(route => {
      const card = document.querySelector(`[data-learning-route="${route.id}"]`);
      if (!card) return;
      const result = routeProgress(route.chapters, state.read);
      const available = state.status !== 'unavailable';
      card.querySelector('[data-route-count]').textContent = available ? copy.count(result.done, result.total) : copy.unknown;
      const progress = card.querySelector('[data-route-progress]');
      progress.hidden = !available; progress.value = result.done;
      card.classList.toggle('route-is-read', available && result.done === result.total);
      const next = card.querySelector('[data-route-next]');
      next.href = (result.next || route.chapters[0]).href;
      next.textContent = !available ? copy.start : result.next ? copy.next(result.next.title) : copy.review;
      card.querySelectorAll('[data-route-chapter]').forEach(row => {
        const done = available && state.read.includes(row.dataset.routeChapter);
        row.classList.toggle('route-step-is-read', done);
        const marker = row.querySelector('.route-read-mark');
        marker.hidden = !done; marker.textContent = copy.mark;
      });
    });
    document.getElementById('routes-status').textContent = copy[state.status] || '';
  }
  window.addEventListener('sectools:learning-change', event => {
    if (!event.detail || !Array.isArray(event.detail.read)) return;
    state = { read: event.detail.read.filter(id => typeof id === 'string'), status: event.detail.temporary ? 'temporary' : 'ok' };
    render();
  });
  window.addEventListener('storage', event => {
    if (event.key !== KEY && event.key !== null) return;
    if (state.status === 'temporary') return;
    state = readStore(); render();
  });
  window.addEventListener('pageshow', event => { if (event.persisted && state.status !== 'temporary') { state = readStore(); render(); } });
  state = readStore(); render();
})();
