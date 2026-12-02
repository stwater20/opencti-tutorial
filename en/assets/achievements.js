// Generated English edition. Edit assets/achievements.js and scripts/i18n-js.json.
'use strict';
(() => {
  const KEY = 'sectools.opencti.learning.v1';
  const BACKUP_FORMAT = 'sectools-opencti-learning';
  const MAX_BACKUP_BYTES = 65536;
  const PRACTICES = ['docker', 'sources', 'report'];
  const TITLES = { first: 'First step', five: 'Keep exploring', ten: 'Connect the knowledge', docker: 'Up and running', sources: 'Check your sources', report: 'Deliver the result' };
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
    if (typeof text !== 'string' || text.length > MAX_BACKUP_BYTES) throw new Error('The backup is too large. Choose a file no larger than 64 KiB.');
    let value;
    try { value = JSON.parse(text.replace(/^\uFEFF/, '')); }
    catch { throw new Error('Could not read JSON. Choose a progress backup exported from this handbook.'); }
    if (!value || value.format !== BACKUP_FORMAT || value.version !== 1) throw new Error('Unsupported backup format or version. Current progress is unchanged.');
    const progress = value.progress;
    if (!progress || !Array.isArray(progress.read) || !Array.isArray(progress.practice)
      || progress.read.length > 1000 || progress.practice.length > 1000
      || [...progress.read, ...progress.practice].some(id => typeof id !== 'string' || id.length > 150)) {
      throw new Error('The backup is incomplete or malformed. Current progress is unchanged.');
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
    catch { canStore = false; warning = 'Progress cannot be saved right now. Changes remain only on this page and may be lost when you reload or leave.'; return state; }
    if (!raw) { warning = ''; return empty(); }
    try {
      const parsed = JSON.parse(raw);
      if (!parsed || parsed.version !== 1 || !Array.isArray(parsed.read) || !Array.isArray(parsed.practice)) throw new Error('Invalid learning data');
      warning = '';
      return normalize(parsed, ids);
    } catch {
      warning = 'Existing learning records could not be read, so progress is shown as incomplete. Marking a chapter or practice item will replace them with a new record.';
      return empty();
    }
  }
  function persist(reset = false) {
    if (!canStore) return;
    try { if (reset) localStorage.removeItem(KEY); else localStorage.setItem(KEY, JSON.stringify(state)); warning = ''; }
    catch { canStore = false; warning = 'Progress cannot be saved right now. Changes remain only on this page and may be lost when you reload or leave.'; }
  }
  function render(message = '') {
    const view = derive(state, ids);
    document.querySelectorAll('[data-complete-chapter]').forEach(button => {
      const done = state.read.includes(button.dataset.completeChapter);
      button.disabled = false;
      button.setAttribute('aria-pressed', String(done));
      button.textContent = done ? 'Marked as read · click to undo' : 'Mark chapter as read';
    });
    document.querySelectorAll('[data-practice]').forEach(input => { input.disabled = false; input.checked = state.practice.includes(input.dataset.practice); });
    document.querySelectorAll('[data-badge]').forEach(card => {
      const done = view.badges.includes(card.dataset.badge);
      card.classList.toggle('is-earned', done);
      card.querySelector('[data-badge-status]').textContent = done ? '✓ Earned' : 'Not yet earned';
    });
    document.querySelectorAll('[data-learning-count]').forEach(el => { el.textContent = `${view.read} / ${ids.length} chapters read`; });
    document.querySelectorAll('[data-read-slug]').forEach(link => {
      const done = state.read.includes(link.dataset.readSlug);
      link.classList.toggle('chapter-is-read', done);
      const marker = link.querySelector('[data-read-marker]');
      if (marker) { marker.hidden = !done; marker.textContent = '✓ Read'; }
    });
    let visibleRows = 0;
    document.querySelectorAll('[data-progress-row]').forEach(row => {
      const done = state.read.includes(row.dataset.progressRow);
      row.querySelector('[data-progress-state]').textContent = done ? '✓ Read' : 'Unread';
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
      filterStatus.textContent = `Showing ${visibleRows} / ${ids.length} chapters; ${{all: 'All chapters', read: 'Read chapters', unread: 'Unread chapters'}[progressFilter]}.`;
      const emptyNotice = document.getElementById('progress-empty');
      emptyNotice.hidden = visibleRows !== 0;
      emptyNotice.textContent = progressFilter === 'read' ? 'No chapters are marked as read yet. Start anywhere and record your progress at the end.' : 'All chapters are marked as read. You can revisit them anytime.';
    }
    const count = document.getElementById('learning-count');
    if (count) {
      count.textContent = view.read;
      document.getElementById('learning-progress').value = view.read;
      document.getElementById('learning-earned').textContent = `${view.badges.length} / 6 badges earned`;
      const next = document.getElementById('learning-next');
      const chapter = chapters.find(c => c.id === view.next);
      next.href = chapter ? prefix + 'chapters/' + chapter.id + '.html' : '#roadmap';
      next.textContent = chapter ? chapter.title : 'Revisit all chapters';
      document.getElementById('learning-next-label').textContent = chapter ? 'Read next · in chapter order' : 'All chapters are marked as read';
    }
    document.querySelectorAll('[data-storage-notice]').forEach(el => {
      el.textContent = warning || 'Progress is saved only in this browser. No account or automatic device sync. Clearing site data also removes progress.';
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
    const saved = canStore ? 'Progress saved.' : 'Progress updated temporarily.';
    render(saved + (gained.length ? ' Earned: ' + gained.map(key => TITLES[key]).join(', ') + '.' : '') + (removed.length ? ' Removed: ' + removed.map(key => TITLES[key]).join(', ') + '.' : ''));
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
        feedback.textContent = 'A backup of the displayed progress is ready. Check that your browser downloaded it. The file does not sync to other devices automatically.';
      } catch { feedback.textContent = 'Could not create a backup. Try again later; progress is unchanged.'; }
      finally { if (url) setTimeout(() => URL.revokeObjectURL(url), 1000); }
    });
    fileInput.addEventListener('change', async () => {
      const file = fileInput.files?.[0];
      if (!file) return;
      fileInput.disabled = true; feedback.textContent = 'Checking the backup…'; pending = null;
      try {
        if (file.size > MAX_BACKUP_BYTES) throw new Error('The backup is too large. Choose a file no larger than 64 KiB.');
        const parsed = parseBackup(await file.text(), ids);
        state = readStore(); render();
        const merged = mergeProgress(state, parsed.state, ids);
        const addedRead = merged.read.length - state.read.length, addedPractice = merged.practice.length - state.practice.length;
        const ignored = parsed.ignored ? ` Skipping ${parsed.ignored} items this version does not recognize.` : '';
        if (!addedRead && !addedPractice) { feedback.textContent = 'This backup contains no new progress to add.' + ignored; return; }
        pending = parsed.state;
        document.getElementById('import-learning-summary').textContent = `Read chapters to add: ${addedRead}. Practice items to add: ${addedPractice}. Your existing progress will be kept when you confirm.${ignored}`;
        feedback.textContent = 'Backup format checked. Nothing has been imported yet.';
        importDialog.showModal(); cancel.focus();
      } catch (error) { feedback.textContent = (error instanceof Error ? error.message : 'Could not read the backup.') + ' Current progress is unchanged.'; }
      finally { fileInput.value = ''; fileInput.disabled = false; }
    });
    cancel.addEventListener('click', () => { feedback.textContent = 'Import cancelled. Current progress is unchanged.'; importDialog.close(); });
    importDialog.addEventListener('cancel', () => { feedback.textContent = 'Import cancelled. Current progress is unchanged.'; });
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
        render(`Merged. Read chapters added: ${addedRead}. Practice items added: ${addedPractice}.`);
        feedback.textContent = `Merged and saved. Read chapters added: ${addedRead}. Practice items added: ${addedPractice}. Existing records were retained.`;
      } catch {
        canStore = false;
        warning = 'Progress cannot be saved right now. Changes remain only on this page and may be lost when you reload or leave.';
        render(); feedback.textContent = 'Could not save, so the backup was not merged. Existing records are retained. Keep the backup file, allow browser storage, reload and try again.';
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
      state = empty(); persist(true); render(canStore ? 'Learning progress for this handbook has been reset.' : 'Progress on this page has been reset. We could not confirm that previous browser records were removed.'); dialog.close();
    });
    dialog.addEventListener('close', () => reset.focus());
  }
  window.addEventListener('storage', event => {
    if (!canStore) return; // Keep this page's unsaved changes instead of claiming a sync.
    if (event.key !== KEY && event.key !== null) return;
    state = readStore(); render('Learning records synchronized with other tabs in this browser.');
  });
  window.addEventListener('pageshow', event => {
    if (event.persisted && canStore) { state = readStore(); render(); }
  });
  state = readStore(); render();
})();
