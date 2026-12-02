'use strict';
(() => {
  const KEY = 'sectools.opencti.learning.v1';
  const BACKUP_FORMAT = 'sectools-opencti-learning';
  const MAX_BACKUP_BYTES = 65536;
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
  function parseBackup(text, ids) {
    if (typeof text !== 'string' || text.length > MAX_BACKUP_BYTES) throw new Error('備份檔太大，請選擇不超過 64 KiB 的檔案。');
    let value;
    try { value = JSON.parse(text.replace(/^\uFEFF/, '')); }
    catch { throw new Error('無法讀取 JSON，請選擇從本手冊匯出的進度備份。'); }
    if (!value || value.format !== BACKUP_FORMAT || value.version !== 1) throw new Error('備份格式或版本不支援，現有進度沒有變更。');
    const progress = value.progress;
    if (!progress || !Array.isArray(progress.read) || !Array.isArray(progress.practice)
      || progress.read.length > 1000 || progress.practice.length > 1000
      || [...progress.read, ...progress.practice].some(id => typeof id !== 'string' || id.length > 150)) {
      throw new Error('備份內容不完整或格式不正確，現有進度沒有變更。');
    }
    const state = normalize({ version: 1, read: progress.read, practice: progress.practice }, ids);
    const ignored = new Set(progress.read.filter(id => !ids.includes(id))).size
      + new Set(progress.practice.filter(id => !PRACTICES.includes(id))).size;
    return { state, ignored };
  }
  function mergeProgress(current, incoming, ids) {
    const a = normalize(current, ids), b = normalize(incoming, ids);
    return { version: 1, read: ids.filter(id => a.read.includes(id) || b.read.includes(id)),
      practice: PRACTICES.filter(id => a.practice.includes(id) || b.practice.includes(id)) };
  }
  function backupJSON(state, ids, now = new Date()) {
    const clean = normalize(state, ids);
    return JSON.stringify({ format: BACKUP_FORMAT, version: 1, exportedAt: now.toISOString(),
      progress: { read: clean.read, practice: clean.practice } }, null, 2);
  }
  // Pure state rules are also exercised by the dependency-free Node checks.
  if (typeof module !== 'undefined' && module.exports) { module.exports = { KEY, empty, normalize, derive, toggle, setMembership, parseBackup, mergeProgress, backupJSON, MAX_BACKUP_BYTES }; return; }
  const data = document.getElementById('learning-data');
  if (!data) return;
  const chapters = JSON.parse(data.textContent);
  const ids = chapters.map(c => c.id);
  const prefix = document.body.dataset.prefix || '';
  let state = empty();
  let canStore = true;
  let warning = '';
  let progressFilter = 'all';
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
    document.querySelectorAll('[data-read-slug]').forEach(link => {
      const done = state.read.includes(link.dataset.readSlug);
      link.classList.toggle('chapter-is-read', done);
      const marker = link.querySelector('[data-read-marker]');
      if (marker) { marker.hidden = !done; marker.textContent = '✓ 已讀'; }
    });
    let visibleRows = 0;
    document.querySelectorAll('[data-progress-row]').forEach(row => {
      const done = state.read.includes(row.dataset.progressRow);
      row.querySelector('[data-progress-state]').textContent = done ? '✓ 已讀' : '未讀';
      row.classList.toggle('chapter-is-read', done);
      row.hidden = (progressFilter === 'read' && !done) || (progressFilter === 'unread' && done);
      if (!row.hidden) visibleRows += 1;
    });
    document.querySelectorAll('[data-progress-filter]').forEach(button => {
      button.disabled = false;
      button.setAttribute('aria-pressed', String(button.dataset.progressFilter === progressFilter));
      button.querySelector('[data-filter-count]').textContent = button.dataset.progressFilter === 'all' ? ids.length : button.dataset.progressFilter === 'read' ? view.read : ids.length - view.read;
    });
    const filterStatus = document.getElementById('progress-filter-status');
    if (filterStatus) {
      filterStatus.textContent = `顯示 ${visibleRows}／${ids.length} 章；${{all: '全部章節', read: '已讀章節', unread: '未讀章節'}[progressFilter]}。`;
      const emptyNotice = document.getElementById('progress-empty');
      emptyNotice.hidden = visibleRows !== 0;
      emptyNotice.textContent = progressFilter === 'read' ? '目前還沒有已讀章節。從任一篇開始，在章末留下紀錄。' : '所有章節都已標記已讀，隨時可以回顧。';
    }
    const count = document.getElementById('learning-count');
    if (count) {
      count.textContent = view.read;
      document.getElementById('learning-progress').value = view.read;
      document.getElementById('learning-earned').textContent = `已取得 ${view.badges.length}／6 枚徽章`;
      const next = document.getElementById('learning-next');
      const chapter = chapters.find(c => c.id === view.next);
      next.href = chapter ? prefix + 'chapters/' + chapter.id + '.html' : '#roadmap';
      next.textContent = chapter ? chapter.title : '回顧完整學習目錄';
      document.getElementById('learning-next-label').textContent = chapter ? '接著閱讀 · 依章節順序' : '所有章節都已標記已讀';
    }
    document.querySelectorAll('[data-storage-notice]').forEach(el => {
      el.textContent = warning || '進度只儲存在目前瀏覽器，不需帳號、不會跨裝置同步；清除網站資料也會移除進度。';
      el.classList.toggle('storage-warning', Boolean(warning));
    });
    document.querySelectorAll('[data-learning-feedback]').forEach(el => { el.textContent = message ? message + (warning ? ' ' + warning : '') : ''; });
    if (typeof window.dispatchEvent === 'function' && typeof CustomEvent === 'function') {
      window.dispatchEvent(new CustomEvent('sectools:learning-change', {detail: {read: state.read.slice(), temporary: !canStore}}));
    }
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
  document.querySelectorAll('[data-progress-filter]').forEach(button => button.addEventListener('click', () => {
    progressFilter = button.dataset.progressFilter; render();
  }));
  const exportButton = document.getElementById('export-learning');
  if (exportButton) {
    const fileInput = document.getElementById('import-learning-file');
    const feedback = document.getElementById('backup-feedback');
    const importDialog = document.getElementById('import-learning-dialog');
    const cancel = document.getElementById('cancel-import-learning');
    const confirm = document.getElementById('confirm-import-learning');
    let pending = null;
    exportButton.disabled = false; fileInput.disabled = false;
    exportButton.addEventListener('click', () => {
      state = readStore(); render();
      let url;
      try {
        url = URL.createObjectURL(new Blob([backupJSON(state, ids)], { type: 'application/json' }));
        const link = document.createElement('a');
        link.href = url; link.download = 'opencti-learning-progress.json';
        document.body.append(link); link.click(); link.remove();
        feedback.textContent = '已建立目前顯示進度的備份，請確認瀏覽器已下載檔案。檔案不會自動同步到其他裝置。';
      } catch { feedback.textContent = '目前無法建立備份檔，請稍後重試；進度沒有變更。'; }
      finally { if (url) setTimeout(() => URL.revokeObjectURL(url), 1000); }
    });
    fileInput.addEventListener('change', async () => {
      const file = fileInput.files?.[0];
      if (!file) return;
      fileInput.disabled = true; feedback.textContent = '正在檢查備份檔…'; pending = null;
      try {
        if (file.size > MAX_BACKUP_BYTES) throw new Error('備份檔太大，請選擇不超過 64 KiB 的檔案。');
        const parsed = parseBackup(await file.text(), ids);
        state = readStore(); render();
        const merged = mergeProgress(state, parsed.state, ids);
        const addedRead = merged.read.length - state.read.length, addedPractice = merged.practice.length - state.practice.length;
        const ignored = parsed.ignored ? ` 略過 ${parsed.ignored} 個目前版本不認得的項目。` : '';
        if (!addedRead && !addedPractice) { feedback.textContent = '這份備份沒有可新增的進度。' + ignored; return; }
        pending = parsed.state;
        document.getElementById('import-learning-summary').textContent = `預計新增 ${addedRead} 章已讀、${addedPractice} 項實作自評。確認時會保留當時已有的進度，只合併備份中的完成項目。${ignored}`;
        feedback.textContent = '備份已通過格式檢查，尚未匯入。';
        importDialog.showModal(); cancel.focus();
      } catch (error) { feedback.textContent = (error instanceof Error ? error.message : '無法讀取備份檔。') + ' 現有進度沒有變更。'; }
      finally { fileInput.value = ''; fileInput.disabled = false; }
    });
    cancel.addEventListener('click', () => { feedback.textContent = '已取消匯入，現有進度沒有變更。'; importDialog.close(); });
    importDialog.addEventListener('cancel', () => { feedback.textContent = '已取消匯入，現有進度沒有變更。'; });
    importDialog.addEventListener('close', () => { pending = null; fileInput.focus(); });
    confirm.addEventListener('click', () => {
      if (!pending) return;
      state = readStore();
      const merged = mergeProgress(state, pending, ids);
      const addedRead = merged.read.length - state.read.length, addedPractice = merged.practice.length - state.practice.length;
      try {
        if (!canStore) throw new Error('Storage unavailable');
        localStorage.setItem(KEY, JSON.stringify(merged));
        state = merged; warning = '';
        render(`已合併 ${addedRead} 章已讀、${addedPractice} 項實作自評。`);
        feedback.textContent = `已合併並儲存 ${addedRead} 章已讀、${addedPractice} 項實作自評；原有紀錄已保留。`;
      } catch {
        canStore = false;
        warning = '目前無法保存進度，變更只在這個頁面暫時保留；重載或離開後可能遺失。';
        render(); feedback.textContent = '無法儲存，因此未合併備份。原有紀錄保留；請保留備份檔，待瀏覽器允許儲存後重載再試。';
      }
      importDialog.close();
    });
  }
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
  window.addEventListener('pageshow', event => {
    if (event.persisted && canStore) { state = readStore(); render(); }
  });
  state = readStore(); render();
})();
