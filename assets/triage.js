'use strict';
(() => {
  // These are exercise prompts, never risk scores or an automatic closure rule.
  function decide({component, reach, patch}) {
    if (component === 'clear') return 'scope';
    if (patch === 'verified') return 'review';
    if (component === 'unknown') return 'inventory';
    if (patch === 'reported') return 'verify';
    return reach === 'external' ? 'urgent' : 'plan';
  }
  const zh = {
    urgent: ['優先評估緩解與修補', '已知受影響的版本仍在使用，且有外部資料傳入。請值班主管優先安排處理，並請資安團隊回查曝險期間的紀錄。'],
    plan: ['安排修補並核對資料流', '已確認使用受影響的元件。請維運依期限安排修補並驗收所有副本，同步由資安團隊檢視事件紀錄。'],
    scope: ['記錄排除依據', '附上供應商公告、元件全名和對應部署版本的清單。註明排除範圍，版本或相依套件改變時重新核對。'],
    inventory: ['先查執行中的版本', '請維運逐一核對執行中的副本、映像與軟體物料清單。缺少版本證據時保留工單。'],
    verify: ['更新後仍需複驗', '請維運比對變更單與每個執行個體的實際版本，再請應用團隊確認服務功能。若仍有舊版，立即重評。'],
    review: ['整理複驗證據，送交審核', '附上所有副本的版本、驗收時間與功能測試結果。過去的曝險與可疑事件仍需分開追蹤。'],
    external: '已知有外部輸入。若影響尚未排除，請同步評估暫時的防護措施。',
    internal: '目前僅確認內部來源，仍須留意轉送與批次匯入的資料。',
    unknown: '請服務負責人追查匯入與轉送路徑。若有外部輸入，立即重評優先順序。',
    evidence: '目前只有更新回報，還需要部署紀錄。', draft: '教學情境 · 虛構服務',
    history: '變更前的版本仍待查，請補查歷史清單，釐清過去的曝險範圍。',
    finish: '負責人 ____　複查時間 ____　證據位置 ____', na: '本次不適用',
    copied: '交接單已複製。', manual: '請選取下方文字，手動複製。', download: '已產生交接單文字檔。'
  };
  const en = {
    urgent: ['Prioritize mitigation and patching', 'An affected version is running and receives external input. Ask the duty lead to prioritize the change and security staff to review the exposure window.'],
    plan: ['Schedule the patch and trace inputs', 'An affected component is present. Schedule the change within policy deadlines, verify each replica and review incident records.'],
    scope: ['Document the exclusion', 'Attach the vendor advisory, exact component and deployed inventory. State what the exclusion covers and revisit it after dependency changes.'],
    inventory: ['Check the running versions first', 'Ask operations to compare each running replica with the image and its software bill of materials. Keep the ticket open while versions are uncertain.'],
    verify: ['Verify the reported update', 'Compare the change record with every running instance. Test service functionality. Reassess immediately if an old version remains.'],
    review: ['Submit verification evidence for review', 'Attach versions for all replicas, verification time and functional tests. Track earlier exposure and suspicious events separately.'],
    external: 'External input reaches this service. Assess interim controls in parallel if impact is still possible.',
    internal: 'Only internal sources are confirmed. Include forwarded data and batch imports in the review.',
    unknown: 'Ask the owner to trace imports and forwarded data. Reassess priority immediately if external input is found.',
    evidence: 'The reported update still needs deployment evidence.', draft: 'Training example · fictional service',
    history: 'The pre-change version is unknown. Check historical inventories for possible past exposure.',
    finish: 'Owner ____   Review time ____   Evidence ____', na: 'Not applicable',
    copied: 'Handoff copied.', manual: 'Select the text below to copy it manually.', download: 'Handoff text file generated.'
  };
  function assess(state, text) {
    const key = decide(state);
    const [title, reason] = text[key];
    const follow = [];
    if (key === 'inventory' && state.patch === 'reported') follow.push(text.evidence);
    if (key === 'review' && state.component === 'unknown') follow.push(text.history);
    if (!['scope', 'review', 'urgent'].includes(key) || (key === 'review' && state.reach === 'unknown')) {
      follow.push(text[state.reach]);
    }
    return { key, title, reason, check: follow.join(' ') };
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {assess, en, zh};
    return;
  }
  const root = document.querySelector('[data-triage]');
  if (!root) return;
  const text = document.documentElement.lang === 'en' ? en : zh;
  const find = selector => root.querySelector(selector);
  const cases = {
    portal: ['affected','external','pending'],
    report: ['unknown','unknown','reported']
  };
  const fields = ['component','reach','patch'];
  const read = key => find('input[name="' + key + '"]:checked');
  const status = find('.triage-status');
  const fallback = find('textarea');
  let active, handoff;

  function display() {
    const values = Object.fromEntries(fields.map(key => [key, read(key).value]));
    const skipped = values.component === 'clear';
    find('[data-field="patch"]').hidden = skipped;
    const result = assess(values, text);
    find('[data-verdict]').textContent = result.title;
    find('[data-reason]').textContent = result.reason;
    const check = find('[data-check]');
    check.textContent = result.check;
    check.hidden = !result.check;
    root.dataset.decision = result.key;
    const lines = fields.map(key => {
      const label = find('[data-field="' + key + '"] legend').textContent;
      const value = skipped && key === 'patch' ? text.na : read(key).nextElementSibling.textContent;
      return label + ' — ' + value;
    });
    const source = find('.triage-source span').textContent;
    handoff = [text.draft + ' · ' + active.textContent, 'CVE-2021-44228 · ' + source, ...lines,
      '', result.title, result.reason, result.check, text.finish].join('\n');
    fallback.hidden = true;
    status.textContent = '';
  }
  const buttons = root.querySelectorAll('[data-case]');
  function load(button) {
    active = button;
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    cases[button.dataset.case].forEach((v, i) => {
      find('input[name="' + fields[i] + '"][value="' + v + '"]').checked = true;
    });
    display();
  }
  buttons.forEach(button => button.addEventListener('click', () => load(button)));
  root.addEventListener('change', display);
  find('[data-reset]').addEventListener('click', () => load(active));
  find('[data-export="copy"]').addEventListener('click', async () => {
    const current = handoff;
    try {
      await navigator.clipboard.writeText(current);
      if (current === handoff) status.textContent = text.copied;
    } catch {
      if (current !== handoff) return;
      status.textContent = text.manual;
      fallback.hidden = false;
      fallback.value = current;
      fallback.focus();
      fallback.select();
    }
  });
  find('[data-export="file"]').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob(['\uFEFF', handoff], {type:'text/plain;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'CVE-2021-44228-' + active.dataset.case + '.txt';
    root.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    status.textContent = text.download;
  });
  load(buttons[0]);
  root.hidden = false;
})();
