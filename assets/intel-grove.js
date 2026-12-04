/* Intel Grove: canvas illustration, keyboard/touch play and local-only progress. */
(() => {
  'use strict';
  const M = window.IntelGroveModel, en = document.documentElement.lang === 'en';
  const $ = id => document.getElementById(id);
  const canvas = $('game-canvas'), ctx = canvas.getContext('2d');
  if (!ctx) { $('save-hint').textContent = en ? 'Canvas is unavailable. Open the linked handbook instead.' : '瀏覽器無法啟用 Canvas，可以改讀下方連結的手冊。'; return; }
  const t = (zh, english) => en ? english : zh;
  const chapter = slug => `${en ? '../../en/' : '../'}chapters/${slug}.html`;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const copy = {
    clues: { domain: 'relay.example.invalid', ip: '198.51.100.42', source: t('森林 DNS 觀測報告', 'Grove DNS observation report') },
    quests: [
      [t('收集線索，先別急著下結論', 'Collect clues. Keep an open mind.'), t('找到網域與 IP 線索，前往第一座觀測站。', 'Find the domain and IP, then visit the first beacon.')],
      [t('讓每條關係都有證據', 'Give every relationship a source.'), t('帶上 DNS 觀測報告，前往第二座觀測站。', 'Find the DNS report and reach the second beacon.')],
      [t('決定情資的分享邊界', 'Respect the sharing boundary.'), t('前往第三座觀測站，確認 TLP 標記。', 'Visit the third beacon and check the TLP marking.')],
      [t('驅散風暴，點亮知識圖譜', 'Clear the storm. Light the graph.'), t('向右前進，驅散雜訊核心，再抵達森林出口。', 'Head right, clear the noise core and reach the forest gate.')],
      [t('情資森林，重新連線', 'Intel Grove is connected again.'), t('你完成了一份有來源、有關係、有分享範圍的虛構調查。', 'Your fictional investigation has sources, relationships and sharing boundaries.')]
    ],
    questions: [
      {
        title: t('觀測站一：看見，不等於定罪', 'Beacon 1: observation is not a verdict'),
        text: t('你在虛構日誌裡看見 relay.example.invalid 與 198.51.100.42。目前沒有惡意判定。這個網域應該先建成哪一種 OpenCTI 物件？', 'A fictional log contains relay.example.invalid and 198.51.100.42. No malicious verdict exists. Which OpenCTI object should represent the domain first?'),
        choices: [t('Indicator，因為出現在日誌裡就是惡意', 'An Indicator: anything in a log is malicious'), t('Domain-Name Observable，保留觀察到的值', 'A Domain-Name Observable, preserving the observed value'), t('Malware，把網域當成惡意程式', 'Malware: treat the domain as a malicious program')],
        correct: t('對！Observable 描述可觀察的值；Indicator 承載偵測模式與相關脈絡。蒐集到一個網域，本身不代表它具有惡意。', 'Correct. An Observable describes an observed value. An Indicator carries a detection pattern and its context. Collecting a domain does not establish maliciousness.'),
        wrong: t('再想一下：目前只有觀測值，還沒有惡意判定或偵測模式。先忠實記錄看到了什麼。', 'Try again: you have an observed value, but no malicious verdict or detection pattern. First record what was observed.'),
        link: '04-data-model'
      },
      {
        title: t('觀測站二：連線之前，先看來源', 'Beacon 2: check the source before connecting'),
        text: t('虛構報告明確記載：在 2026-12-04T00:00:00Z，relay.example.invalid 的 DNS A 回應為 198.51.100.42。哪一條有方向的關係符合這項證據？', 'A fictional report explicitly records a DNS A response: at 2026-12-04T00:00:00Z, relay.example.invalid resolved to 198.51.100.42. Which directed relationship does this evidence support?'),
        choices: [t('Domain-Name — resolves-to → IPv4-Addr，並保留來源報告與觀測時間', 'Domain-Name — resolves-to → IPv4-Addr, retaining the report and observation time'), t('IPv4-Addr — uses → Domain-Name，只要同時出現就能連', 'IPv4-Addr — uses → Domain-Name: co-occurrence is enough'), t('Domain-Name — attributed-to → Threat Actor，直接歸因', 'Domain-Name — attributed-to → Threat Actor: jump to attribution')],
        correct: t('正確！這裡有明確的 DNS 觀測，才能建立網域指向 IP 的 resolves-to 關係。物件被放進同一份 Report，並不會自動證明它們之間的關係。', 'Correct. The explicit DNS observation supports the domain-to-IP resolves-to relationship. Including two objects in one Report does not, by itself, prove a relationship between them.'),
        wrong: t('來源只支持一次 DNS 解析，沒有提供攻擊者歸因，也不支持反向的 uses 關係。關係方向和證據範圍都要對上。', 'The source supports a DNS resolution, not actor attribution or a reverse uses relationship. Match both the direction and scope to the evidence.'),
        link: '05-first-investigation'
      },
      {
        title: t('觀測站三：讓情資到對的人手上', 'Beacon 3: share with the right people'),
        text: t('這份虛構報告標示 TLP:AMBER+STRICT。你可以把它分享給誰？遊戲示範的標記不代表本站公開教學受到此限制。', 'The fictional report is marked TLP:AMBER+STRICT. Who may receive it? This simulated marking does not restrict the public handbook itself.'),
        choices: [t('發布到公開情資平台，讓大家都能下載', 'Publish it on a public intelligence portal'), t('轉寄給所有合作廠商，不用再問來源', 'Forward it to every partner without asking the source'), t('僅在接收者自己的組織內，依知悉必要性分享', 'Only within the recipient’s own organization, on a need-to-know basis')],
        correct: t('正確。AMBER+STRICT 限於接收者自己的組織，並遵守知悉必要性。想擴大分享範圍，應先取得來源許可；TLP 不是嚴重程度、可信度或加密機制。', 'Correct. AMBER+STRICT is limited to the recipient’s own organization on a need-to-know basis. Obtain source permission before broadening distribution. TLP is not severity, confidence or encryption.'),
        wrong: t('AMBER+STRICT 的邊界比 AMBER 更窄：限於接收者自己的組織。公開散布或直接轉給外部合作夥伴，都超出這個範圍。', 'AMBER+STRICT is narrower than AMBER: sharing stays within the recipient’s own organization. Public distribution and forwarding to external partners exceed that boundary.'),
        link: '09-security'
      }
    ]
  };
  let saved = null, storageAvailable = true;
  try { saved = M.sanitize(JSON.parse(localStorage.getItem(M.SAVE_KEY))); } catch (_) { storageAvailable = false; }
  let state = M.create(saved ? { version: 1, ...saved } : null);
  let phase = 'intro', last = 0, width = 1200, scale = 1, cam = 0, sound = false, audio = null;
  let particles = [], floats = [], toastUntil = 0, lastHud = '';
  const held = new Set(), pointers = new Map(), dialog = $('game-dialog');
  const keymap = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'jump', KeyW: 'jump', Space: 'jump', KeyJ: 'attack', KeyE: 'interact' };
  const clearInput = () => { held.clear(); pointers.clear(); state.jumpHeld = false; state.interactHeld = false; document.querySelectorAll('.touch-button').forEach(b => b.classList.remove('is-held')); };
  function persist() {
    try { localStorage.setItem(M.SAVE_KEY, JSON.stringify(M.save(state))); storageAvailable = true; }
    catch (_) { storageAvailable = false; }
    $('save-hint').textContent = storageAvailable
      ? t('進度只保存在這個瀏覽器。遊戲 XP 不等於情資 Confidence。', 'Progress stays in this browser. Game XP is not intelligence confidence.')
      : t('瀏覽器無法儲存進度；你仍可以完成這一場冒險。', 'Storage is unavailable; you can still finish this adventure.');
  }
  function toast(message) { $('toast').textContent = message; $('toast').hidden = false; toastUntil = performance.now() + 4400; $('live-status').textContent = message; }
  function note(freq = 620, duration = 0.09) {
    if (!sound || !audio) return;
    try {
      const oscillator = audio.createOscillator(), gain = audio.createGain();
      oscillator.type = 'sine'; oscillator.frequency.setValueAtTime(freq, audio.currentTime);
      gain.gain.setValueAtTime(0.035, audio.currentTime); gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + duration);
      oscillator.connect(gain); gain.connect(audio.destination); oscillator.start(); oscillator.stop(audio.currentTime + duration);
    } catch (_) { /* Sound is optional. */ }
  }
  function button(label, action, primary = false) {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = label;
    if (primary) b.className = 'game-primary'; b.addEventListener('click', action); return b;
  }
  function showDialog(title, text, actions) {
    clearInput(); phase = 'dialog'; $('dialog-title').textContent = title; $('dialog-copy').textContent = text;
    $('dialog-choices').replaceChildren(...actions);
    if (!dialog.open) dialog.showModal();
    requestAnimationFrame(() => $('dialog-choices').querySelector('button,a')?.focus());
  }
  function closeDialog() {
    dialog.close(); clearInput(); phase = $('start-screen').hidden ? 'playing' : 'intro'; last = performance.now();
    if (phase === 'playing') canvas.focus(); else $('start-game').focus();
  }
  function lessonLink(slug, label) {
    const a = document.createElement('a'); a.href = chapter(slug); a.textContent = label; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a;
  }
  function sourceLink(url, label) {
    const a = document.createElement('a'); a.href = url; a.textContent = label; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a;
  }
  function question(step) {
    if (step > state.step) { toast(t('先完成前一座觀測站的任務。', 'Complete the previous beacon first.')); return; }
    const q = copy.questions[step];
    if (step < state.step) { showDialog(q.title, q.correct, [button(t('繼續冒險', 'Continue exploring'), closeDialog, true), lessonLink(q.link, t('閱讀對應教學', 'Read the handbook lesson'))]); return; }
    if (!M.canAnswer(state, step)) { toast(step === 0 ? t('先收集網域與 IP 線索：它們就在左邊的地面路線。', 'Collect the domain and IP clues on the ground path to the left.') : t('還少了來源報告：沿著左邊的地面路線找找。', 'Find the source report on the ground path to the left.')); return; }
    showDialog(q.title, q.text, q.choices.map((label, choice) => button(label, () => {
      const result = M.answer(state, step, choice);
      if (!result.ok) { $('dialog-copy').textContent = `${q.text}\n\n${q.wrong}`; $('live-status').textContent = q.wrong; note(210); return; }
      persist(); syncHUD(); note(820, 0.2);
      showDialog(t('這條線索，連起來了。', 'Another connection restored.'), q.correct, [button(t('點亮觀測站，繼續前進', 'Light the beacon and continue'), closeDialog, true), lessonLink(q.link, t('延伸閱讀：實際 OpenCTI 操作', 'Learn the real OpenCTI workflow'))]);
    })));
  }
  function resetDialog() {
    showDialog(t('重新開始這場冒險？', 'Start a new adventure?'), t('這會清除這個瀏覽器的遊戲進度。手冊的閱讀紀錄與學習成就不受影響。', 'This clears this browser’s game progress. Handbook reading progress and learning achievements are unaffected.'), [
      button(t('保留進度', 'Keep my progress'), closeDialog, true),
      button(t('重新開始', 'Start over'), () => {
        let cleared = true;
        try { localStorage.removeItem(M.SAVE_KEY); } catch (_) { cleared = false; }
        state = M.create(); saved = null; particles = []; floats = []; lastHud = ''; $('explorer-mode').checked = false;
        $('start-screen').hidden = false; $('start-game').textContent = t('進入情資森林', 'Enter Intel Grove');
        closeDialog(); syncHUD(); $('start-game').focus(); $('reset-game').hidden = true;
        if (!cleared) $('save-hint').textContent = t('這一場已重新開始，但瀏覽器拒絕清除舊存檔。請從瀏覽器的網站資料設定移除存檔。', 'This session was reset, but the browser could not remove the old save. Clear it through your browser’s site-data settings.');
      })
    ]);
  }
  function pause() {
    if (phase !== 'playing') return;
    showDialog(t('在森林裡，歇一會兒。', 'A quiet moment in the grove.'), t('方向鍵 / A D 移動，空白鍵 / W 跳躍，J 發出證據脈衝，E 與觀測站互動。經驗值只代表遊戲進度，不代表情資可信度。', 'Arrows / A D move, Space / W jump, J sends an evidence pulse, and E interacts with beacons. XP measures game progress, not intelligence confidence.'), [
      button(t('繼續冒險', 'Resume adventure'), closeDialog, true),
      button(state.explorer ? t('關閉免受傷模式', 'Turn off Explorer mode') : t('開啟免受傷模式', 'Turn on Explorer mode'), () => { state.explorer = !state.explorer; $('explorer-mode').checked = state.explorer; persist(); closeDialog(); toast(state.explorer ? t('免受傷模式已開啟，可以慢慢探索。', 'Explorer mode enabled. Take your time.') : t('已恢復一般冒險模式。', 'Normal adventure mode restored.')); }),
      button(t('重新開始', 'Start over'), resetDialog)
    ]);
  }
  function journal() {
    const entries = [
      t('這是一場在瀏覽器內運作的虛構教學冒險，沒有連線到 OpenCTI，也不會掃描網路。', 'This fictional learning adventure runs in your browser. It does not connect to OpenCTI or scan networks.'),
      ...Object.entries(copy.clues).map(([id, label]) => `${state.collected.includes(id) ? '✓' : '○'} ${label}`),
      t('來源：虛構的森林 DNS 觀測報告。觀測時間：2026-12-04T00:00:00Z。原始標記：TLP:AMBER+STRICT（僅示範）。', 'Source: fictional Grove DNS observation report. Observed: 2026-12-04T00:00:00Z. Original marking: TLP:AMBER+STRICT (simulation only).'),
      ...(state.step >= 2 ? [t('已驗證的關係\nDomain-Name: relay.example.invalid\n  └ resolves-to → IPv4-Addr: 198.51.100.42\n依據：上述虛構 DNS 觀測；不代表惡意判定。', 'Supported relationship\nDomain-Name: relay.example.invalid\n  └ resolves-to → IPv4-Addr: 198.51.100.42\nEvidence: the fictional DNS observation above, not a malicious verdict.')] : []),
      ...copy.questions.slice(0, state.step).map(q => q.correct)
    ];
    showDialog(t('調查手記', 'Field journal'), entries.join('\n\n'), [button(t('返回森林', 'Back to the grove'), closeDialog, true), lessonLink('04-data-model', t('打開 OpenCTI 資料模型教學', 'Open the OpenCTI data model lesson')), sourceLink('https://docs.opencti.io/latest/usage/data-model/', t('資料來源：OpenCTI 官方資料模型', 'Source: official OpenCTI data model')), sourceLink('https://www.first.org/tlp/', t('資料來源：FIRST TLP 2.0', 'Source: FIRST TLP 2.0'))]);
  }
  function victory() {
    persist();
    showDialog(t('你讓情資森林，重新連線了。', 'You reconnected Intel Grove.'), t('你保留了觀測值、依 DNS 證據建立 resolves-to 關係，並遵守 TLP:AMBER+STRICT 的分享範圍。雜訊退去，留下的是一份有來源的虛構調查。下一站，把這套思考帶進真正的 OpenCTI。', 'You preserved observed values, built a resolves-to relationship from DNS evidence, and respected TLP:AMBER+STRICT. The noise is gone; a sourced fictional investigation remains. Now bring that thinking into real OpenCTI.'), [
      lessonLink('05-first-investigation', t('開始真正的 OpenCTI 調查練習', 'Start a real OpenCTI investigation exercise')),
      (() => { const a = document.createElement('a'); a.href = 'https://sectools.tw/?utm_source=opencti-tutorial&utm_medium=referral&utm_campaign=intel-grove&utm_content=ending'; a.textContent = t('到 SecTools.tw 繼續探索資安', 'Explore more security at SecTools.tw'); return a; })(),
      button(t('查看完成的調查手記', 'Read your completed field journal'), journal), button(t('再玩一次', 'Play again'), resetDialog)
    ]);
  }
  function syncHUD() {
    const signature = [state.hp, state.xp, state.level, state.step, state.collected.length, state.won].join(',');
    if (signature !== lastHud) {
      lastHud = signature; const q = copy.quests[state.won ? 4 : state.step];
      $('health-value').textContent = `${state.hp} / ${state.maxHp}`; $('health-bar').style.width = `${100 * state.hp / state.maxHp}%`;
      $('xp-value').textContent = `${state.xp % 120} / 120`; $('xp-bar').style.width = `${state.xp % 120 / 1.2}%`;
      $('level-value').textContent = String(state.level); $('clue-value').textContent = `${state.collected.filter(id => ['domain', 'ip', 'source'].includes(id)).length} / 3`;
      $('quest-title').textContent = q[0]; $('quest-detail').textContent = q[1];
    }
    const b = M.nearBeacon(state);
    $('interact-hint').hidden = !b || phase !== 'playing';
    $('interact-hint').textContent = t('按 E 或「互動」開啟觀測站', 'Press E or Interact to open the beacon');
    const zone = state.player.x < 1150 ? t('晨光林地', 'Dawnwood') : state.player.x < 2300 ? t('回聲溪谷', 'Echo Vale') : t('星圖遺跡', 'Stargraph Ruins');
    $('zone-label').textContent = zone;
  }
  $('start-game').addEventListener('click', () => {
    state.explorer = $('explorer-mode').checked; $('start-screen').hidden = true; phase = 'playing'; clearInput(); last = performance.now(); persist(); canvas.focus();
    if (state.won) victory(); else toast(t('向右出發。發亮的菱形是線索，金色葉片可累積遊戲 XP。', 'Head right. Glowing diamonds hold clues; golden leaves award game XP.'));
  });
  $('explorer-mode').checked = state.explorer;
  if (saved) $('start-game').textContent = t('繼續上次的冒險', 'Continue your adventure');
  $('reset-game').hidden = !saved; $('reset-game').addEventListener('click', resetDialog);
  $('pause-game').addEventListener('click', pause); $('journal-game').addEventListener('click', journal);
  $('dialog-close').addEventListener('click', closeDialog); dialog.addEventListener('cancel', e => { e.preventDefault(); closeDialog(); });
  $('sound-game').addEventListener('click', async () => {
    sound = !sound;
    if (sound) {
      try { audio ||= new (window.AudioContext || window.webkitAudioContext)(); await audio.resume(); }
      catch (_) { sound = false; toast(t('這個瀏覽器目前無法播放音效。', 'Sound is unavailable in this browser.')); }
    }
    $('sound-game').setAttribute('aria-pressed', String(sound)); $('sound-game').textContent = sound ? t('音效：開', 'Sound: on') : t('音效：關', 'Sound: off'); note();
    if (phase === 'playing') canvas.focus();
  });
  window.addEventListener('keydown', e => {
    if (e.code === 'Escape' && phase === 'playing') { e.preventDefault(); pause(); return; }
    if (phase !== 'playing' || e.ctrlKey || e.metaKey || e.altKey || e.target.closest('button,a,input,select,textarea,dialog')) return;
    const action = keymap[e.code]; if (action) { e.preventDefault(); held.add(e.code); }
  });
  window.addEventListener('keyup', e => held.delete(e.code));
  for (const b of document.querySelectorAll('.touch-button')) {
    b.addEventListener('pointerdown', e => { if (phase !== 'playing') return; e.preventDefault(); b.setPointerCapture(e.pointerId); pointers.set(e.pointerId, b.dataset.action); b.classList.add('is-held'); });
    const release = e => { pointers.delete(e.pointerId); b.classList.remove('is-held'); };
    b.addEventListener('pointerup', release); b.addEventListener('pointercancel', release); b.addEventListener('lostpointercapture', release);
    b.addEventListener('click', e => {
      if (e.detail === 0 && phase === 'playing') {
        if (b.dataset.action === 'interact') { const near = M.nearBeacon(state); if (near) question(near.step); }
        else { pointers.set('keyboard-button', b.dataset.action); setTimeout(() => pointers.delete('keyboard-button'), 140); }
      }
    });
  }
  canvas.addEventListener('pointerdown', () => canvas.focus());
  window.addEventListener('blur', () => { clearInput(); pause(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) { clearInput(); pause(); } });
  function resize() {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(r.width * dpr); canvas.height = Math.round(r.height * dpr);
    scale = r.height / 640; width = r.width / scale; ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
  }
  new ResizeObserver(resize).observe(canvas); resize();
  const circle = (x, y, r, color) => { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); };
  const ellipse = (x, y, rx, ry, color) => { ctx.fillStyle = color; ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2); ctx.fill(); };
  function round(x, y, w, h, r, color) { ctx.fillStyle = color; ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill(); }
  function line(points, color, stroke = 2) { ctx.strokeStyle = color; ctx.lineWidth = stroke; ctx.beginPath(); points.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.stroke(); }
  function label(text, x, y, size = 14, color = '#234d62', align = 'center') { ctx.font = `600 ${size}px system-ui, sans-serif`; ctx.fillStyle = color; ctx.textAlign = align; ctx.fillText(text, x, y); }
  const hash = n => { const x = Math.sin(n * 127.1 + 31.7) * 43758.5453; return x - Math.floor(x); };
  function tree(x, base, size, distant = false) {
    ctx.save(); ctx.translate(x, base); ctx.scale(size, size);
    const trunk = distant ? '#81b4bb' : '#397e83';
    ctx.fillStyle = trunk; ctx.beginPath(); ctx.moveTo(-18, 0); ctx.lineTo(-9, -160); ctx.lineTo(6, -172); ctx.lineTo(21, 0); ctx.fill();
    line([[0, -78], [-41, -123]], trunk, 9); line([[4, -107], [40, -160]], trunk, 8);
    const leaves = distant ? ['#94c5c6', '#9dcecb', '#add8d0'] : ['#378d90', '#47a6a0', '#6bbdb0'];
    ellipse(-41, -157, 57, 45, leaves[0]); ellipse(39, -185, 62, 53, leaves[1]); ellipse(-9, -219, 58, 54, leaves[2]);
    if (!distant) { line([[0, -45], [0, -190], [-21, -213]], '#a0d8c5', 2); line([[0, -154], [36, -174]], '#a0d8c5', 2); }
    ctx.restore();
  }
  function background(now) {
    const sky = ctx.createLinearGradient(0, 0, 0, 640); sky.addColorStop(0, '#cceafa'); sky.addColorStop(0.65, '#eaf6ee'); sky.addColorStop(1, '#cde5d2');
    ctx.fillStyle = sky; ctx.fillRect(0, 0, width, 640);
    circle(width * .77 - cam * .015, 135, 62, '#f9fcdf'); circle(width * .77 - cam * .015, 135, 88, '#faffef44');
    for (let i = -1; i < 8; i++) {
      const x = i * 300 - (cam * .1) % 300, y = 98 + hash(i + 10) * 100;
      ellipse(x, y, 75, 16, '#ffffff7a'); ellipse(x + 25, y - 12, 38, 24, '#ffffff7a');
    }
    for (let layer = 0; layer < 3; layer++) {
      ctx.fillStyle = ['#b3d8d9', '#a0cfcd', '#87bcbb'][layer]; ctx.beginPath(); ctx.moveTo(0, 640);
      for (let x = -20; x <= width + 20; x += 20) { const y = 330 + layer * 65 + Math.sin((x + cam * (.12 + layer * .08)) / (220 - layer * 35)) * 45 + Math.sin(x / 94 + layer) * 12; ctx.lineTo(x, y); }
      ctx.lineTo(width, 640); ctx.fill();
    }
    for (let i = -1; i < Math.ceil(width / 230) + 2; i++) {
      const n = i + Math.floor(cam * .35 / 230); tree(i * 230 - (cam * .35 % 230), 540, .75 + hash(n) * .7, true);
    }
    if (!reduced) for (let i = 0; i < 20; i++) {
      const x = ((hash(i) * width + Math.sin(now / 4000 + i) * 25) + width) % width;
      circle(x, 200 + hash(i + 80) * 310 + Math.sin(now / 1800 + i) * 15, 1.6, '#fbffe8bb');
    }
  }
  function platform(p) {
    ctx.fillStyle = '#629797'; ctx.beginPath(); ctx.moveTo(p.x, p.y + 5); ctx.lineTo(p.x + p.w, p.y + 5); ctx.lineTo(p.x + p.w - 17, p.y + 48); ctx.lineTo(p.x + 30, p.y + 54); ctx.closePath(); ctx.fill();
    round(p.x - 4, p.y, p.w + 8, 13, 6, '#b6d8b0'); round(p.x, p.y, p.w, 5, 3, '#e3efc5');
    for (let i = 0; i < 3; i++) line([[p.x + 28 + i * 43, p.y + 25], [p.x + 25 + i * 43, p.y + 46]], '#8eb5ad', 2);
    line([[p.x + p.w - 26, p.y + 14], [p.x + p.w - 30, p.y + 72], [p.x + p.w - 40, p.y + 80]], '#5b9e88', 3);
    ellipse(p.x + p.w - 30, p.y + 58, 10, 4, '#86ba8c');
  }
  function beacon(b, now) {
    const done = state.step > b.step, active = state.step === b.step;
    ellipse(b.x, 561, 52, 11, '#285e7630');
    round(b.x - 36, 539, 72, 20, 7, '#789da0'); round(b.x - 26, 461, 52, 82, 9, '#c5dce0');
    round(b.x - 31, 453, 62, 13, 6, '#eaf7ed');
    const y = 420 + (reduced ? 0 : Math.sin(now / 700 + b.step) * 5);
    circle(b.x, y, 34, done ? '#8ee3c944' : '#f5fbff66');
    ctx.save(); ctx.translate(b.x, y); ctx.rotate(Math.PI / 4); round(-15, -15, 30, 30, 5, done ? '#58c4ae' : active ? '#55b6d2' : '#9cabbc'); ctx.restore();
    line([[b.x, y - 9], [b.x - 6, y + 2], [b.x, y + 9], [b.x + 6, y + 2], [b.x, y - 9]], '#f6fff7', 2);
    label(done ? '✓' : `${b.step + 1}`, b.x, 502, 22, done ? '#207d75' : '#58828f');
    round(b.x - 53, 355, 106, 29, 14, '#ffffffdf'); label(t('觀測站', 'BEACON') + ` ${b.step + 1}`, b.x, 375, 12);
  }
  function player(now) {
    const p = state.player, walk = Math.abs(p.vx) > 0 && phase === 'playing', swing = walk ? Math.sin(now / 90) * 9 : 0;
    ctx.save(); ctx.translate(p.x, p.y); ctx.scale(p.facing, 1);
    if (p.invulnerable > 0 && Math.floor(now / 100) % 2) ctx.globalAlpha = .55;
    ellipse(0, 1, 22, 6, '#234a6a2b');
    ctx.fillStyle = '#257da4'; ctx.beginPath(); ctx.moveTo(-7, -43); ctx.quadraticCurveTo(-33, -26, -27 - swing * .5, -3); ctx.lineTo(9, -11); ctx.lineTo(12, -42); ctx.fill();
    line([[-9, -16], [-11 - swing * .45, -3]], '#244e68', 10); line([[8, -16], [9 + swing * .45, -3]], '#244e68', 10);
    round(-15, -42, 30, 29, 10, '#eff4dd'); round(-13, -39, 26, 11, 5, '#367da5');
    line([[8, -34], [20, -24]], '#e7b899', 8); circle(21, -24, 5, '#f7d2af');
    circle(1, -61, 20, '#364d65'); circle(4, -58, 16, '#f9d4b0');
    ctx.fillStyle = '#364d65'; ctx.beginPath(); ctx.moveTo(-17, -63); ctx.lineTo(-9, -80); ctx.lineTo(13, -81); ctx.lineTo(22, -69); ctx.lineTo(4, -68); ctx.lineTo(-4, -57); ctx.fill();
    round(-20, -82, 42, 10, 5, '#2b8ca8'); ellipse(0, -84, 20, 11, '#459fb8');
    line([[10, -91], [15, -103], [23, -104]], '#e8e9ad', 3);
    circle(12, -59, 2.2, '#243d53'); ellipse(14, -52, 4, 2, '#e7ab91');
    const ly = -27 + (reduced ? 0 : Math.sin(now / 250) * 3);
    circle(33, ly, 19, '#ffec9f38'); round(26, ly - 10, 14, 20, 4, '#e5b760'); round(29, ly - 7, 8, 13, 3, '#fff7b7');
    if (state.attackFlash > 0) {
      ctx.strokeStyle = '#defff7'; ctx.lineWidth = 10; ctx.beginPath(); ctx.arc(36, -30, 65, -.9, .9); ctx.stroke();
      ctx.strokeStyle = '#63cbd2'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(38, -30, 72, -.8, .8); ctx.stroke();
    }
    ctx.restore();
  }
  function enemy(e, now) {
    if (e.dead) return;
    const boss = e.boss, bob = reduced ? 0 : Math.sin(now / 210 + e.id) * (boss ? 5 : 3), r = boss ? 57 : 28;
    ctx.save(); ctx.translate(e.x, e.y + bob); ellipse(0, 2, r, 8, '#493c6226');
    ellipse(0, -r * .67, r, r * .8, e.hit ? '#e4d9ff' : boss ? '#8271b6' : '#9d8cc7');
    ellipse(-r * .18, -r, r * .7, r * .45, e.hit ? '#f8f2ff' : '#b6a2d9');
    circle(-r * .31, -r * .63, boss ? 6 : 3, '#3d3b63'); circle(r * .31, -r * .63, boss ? 6 : 3, '#3d3b63');
    line([[-6, -r * .36], [0, -r * .3], [6, -r * .36]], '#514065', 2);
    if (boss) {
      for (let i = 0; i < 3; i++) { ctx.save(); ctx.translate(-30 + i * 30, -88 + Math.sin(now / 400 + i) * 4); ctx.rotate(.2 * (i - 1)); round(-12, -16, 24, 31, 4, '#d5c6ec'); line([[-7, -6], [7, -6]], '#9684bb', 2); line([[-7, 1], [4, 1]], '#9684bb', 2); ctx.restore(); }
      label(t('雜訊核心', 'NOISE CORE'), 0, -139, 13, '#584d79');
      if (state.step < 3) { ctx.strokeStyle = '#a1cde2aa'; ctx.lineWidth = 4; ctx.beginPath(); ctx.ellipse(0, -42, 76, 79, 0, 0, Math.PI * 2); ctx.stroke(); label(t('先點亮三座觀測站', 'LIGHT ALL 3 BEACONS'), 0, -163, 12, '#477f94'); }
    }
    if (e.hp < e.maxHp || boss) { round(-r, -r * 2 - 10, r * 2, 6, 3, '#d6d5e9'); round(-r, -r * 2 - 10, r * 2 * e.hp / e.maxHp, 6, 3, '#8073b6'); }
    ctx.restore();
  }
  function gate(now) {
    const x = 3790;
    ellipse(x, 560, 83, 14, '#386b7d33'); round(x - 69, 403, 28, 155, 10, '#84a9ad'); round(x + 41, 403, 28, 155, 10, '#84a9ad');
    ctx.strokeStyle = '#bed4d2'; ctx.lineWidth = 26; ctx.beginPath(); ctx.arc(x, 408, 56, Math.PI, Math.PI * 2); ctx.stroke();
    const glow = ctx.createLinearGradient(x, 370, x, 558); glow.addColorStop(0, '#aeede9'); glow.addColorStop(1, '#dcffe68a');
    round(x - 39, 404, 78, 153, 12, state.bossDefeated ? glow : '#8cb2be55');
    for (let i = 0; i < 5; i++) circle(x + Math.sin(i * 2.1) * 24, 428 + i * 23 + (reduced ? 0 : Math.sin(now / 600 + i) * 4), 3, state.bossDefeated ? '#f8ffdc' : '#9dbfc3');
    label(t('知識之門', 'KNOWLEDGE GATE'), x, 315, 15, '#426c7c');
  }
  function knowledgeGraph() {
    const x = 2180, y = 269, linked = state.step >= 2;
    label(t('讓證據，連成脈絡', 'CONNECT WITH EVIDENCE'), x, y - 55, 15, '#386c7d');
    line([[x - 86, y], [x + 86, y]], linked ? '#319997' : '#a4bfc1', 3);
    if (linked) line([[x + 75, y - 6], [x + 85, y], [x + 75, y + 6]], '#319997', 3);
    round(x - 48, y - 12, 96, 25, 10, '#edf8f1'); label(linked ? 'resolves-to' : '?', x, y + 5, 12);
    for (const [offset, type, value] of [[-158, 'Domain-Name', 'relay.example.invalid'], [158, 'IPv4-Addr', '198.51.100.42']]) {
      round(x + offset - 71, y - 26, 142, 53, 13, linked ? '#f1ffefeb' : '#f6fbffb8');
      label(type, x + offset, y - 5, 12, '#26778b'); label(value, x + offset, y + 13, 10, '#365b69');
    }
    label(linked ? t('來源：虛構 DNS 觀測報告', 'SOURCE: FICTIONAL DNS REPORT') : t('等待來源報告與關係驗證', 'AWAITING SOURCE AND VALIDATION'), x, y + 54, 12, '#416e79');
  }
  function draw(now) {
    background(now); cam = M.camera(state, width);
    ctx.save(); ctx.translate(-cam, 0);
    for (const x of [75, 1140, 2280, 3050, 3910]) tree(x, 560, 1.1 + hash(x) * .38);
    // The observatory, home to the analyst, is original procedural artwork.
    round(100, 422, 126, 138, 12, '#dbe7d7'); round(145, 489, 34, 71, 10, '#719994');
    ctx.fillStyle = '#4c9ba2'; ctx.beginPath(); ctx.moveTo(75, 435); ctx.lineTo(160, 366); ctx.lineTo(250, 435); ctx.closePath(); ctx.fill();
    circle(161, 445, 17, '#a2d5df'); line([[148, 445], [174, 445]], '#edf4da', 3); line([[161, 432], [161, 458]], '#edf4da', 3);
    label(t('林地調查所', 'FIELD STATION'), 165, 350, 14);
    const ground = ctx.createLinearGradient(0, 560, 0, 640); ground.addColorStop(0, '#649a94'); ground.addColorStop(1, '#326574'); ctx.fillStyle = ground; ctx.fillRect(0, 560, M.WIDTH, 90);
    round(0, 557, M.WIDTH, 11, 4, '#acd4b3'); round(0, 556, M.WIDTH, 4, 2, '#e0edc5');
    for (let x = Math.floor(cam / 80) * 80; x < cam + width + 80; x += 80) {
      const n = hash(x); ellipse(x + 30, 598 + n * 30, 17, 6, '#7ca79e55');
      line([[x + 18, 556], [x + 12, 543], [x + 21, 551], [x + 26, 539]], '#77ad91', 2);
      if (n > .45) { circle(x + 57, 549, 4, n > .7 ? '#f3d686' : '#e4c3eb'); line([[x + 57, 554], [x + 57, 551]], '#5d927a', 2); }
    }
    M.platforms.forEach(platform); M.beacons.forEach(b => beacon(b, now)); gate(now); knowledgeGraph();
    for (const item of M.items) {
      if (state.collected.includes(item.id)) continue;
      const y = item.y + (reduced ? 0 : Math.sin(now / 330 + item.x) * 4);
      if (item.kind === 'leaf') { ctx.save(); ctx.translate(item.x, y); ctx.rotate(-.4); ellipse(0, 0, 8, 13, '#e8bd67'); line([[0, -7], [0, 8]], '#fff2ba', 2); ctx.restore(); }
      else {
        circle(item.x, y, 26, '#e2fbff66'); ctx.save(); ctx.translate(item.x, y); ctx.rotate(Math.PI / 4); round(-13, -13, 26, 26, 4, '#53b6cb'); ctx.restore();
        label(item.id === 'domain' ? '@' : item.id === 'ip' ? '#' : '≡', item.x, y + 6, 18, '#f8ffff');
        const name = item.id === 'source' ? t('來源報告', 'SOURCE REPORT') : item.id === 'domain' ? 'DOMAIN' : 'IPv4';
        round(item.x - 61, y - 54, 122, 23, 10, '#ffffffd9'); label(name, item.x, y - 38, 11);
      }
    }
    state.enemies.forEach(e => enemy(e, now)); player(now);
    for (const p of particles) { ctx.globalAlpha = Math.max(0, p.life); circle(p.x, p.y, p.r, p.color); }
    ctx.globalAlpha = 1;
    for (const f of floats) { ctx.globalAlpha = Math.min(1, f.life); label(f.text, f.x, f.y, 20, f.color); }
    ctx.globalAlpha = 1; ctx.restore();
  }
  function sparkle(x, y, color) {
    if (reduced) return;
    for (let i = 0; i < 10; i++) particles.push({ x, y, vx: Math.cos(i * .63) * 75, vy: Math.sin(i * .63) * 75 - 30, life: 1, r: 2 + i % 3, color });
  }
  function events(list) {
    let dirty = false;
    for (const e of list) {
      if (e.type === 'collect') { dirty = true; note(e.item.kind === 'clue' ? 780 : 980); sparkle(e.item.x, e.item.y, '#ffe5a0'); if (e.item.kind === 'clue') toast(`${t('收到線索：', 'Clue collected: ')}${copy.clues[e.item.id]}`); }
      if (e.type === 'hit') { floats.push({ x: e.x, y: e.y, life: 1, text: String(e.damage), color: '#8460b7' }); sparkle(e.x, e.y, '#d8c4ef'); note(400, .05); }
      if (e.type === 'attack') note(270, .045);
      if (e.type === 'level') { toast(t(`升到 Lv. ${e.level}！生命已恢復。`, `Level ${e.level}! Health restored.`)); dirty = true; }
      if (e.type === 'defeat') { dirty = true; sparkle(e.x, e.y, '#b2efe0'); }
      if (e.type === 'boss') toast(t('雜訊已散去！繼續向右，穿過知識之門。', 'The noise is gone! Continue right through the knowledge gate.'));
      if (e.type === 'shield') toast(t('先完成三座觀測站，才能解除核心的護盾。', 'Complete all three beacons to remove the core’s shield.'));
      if (e.type === 'respawn') toast(t('回到最近的觀測站休息。線索與任務進度都還在。', 'Restored at your checkpoint. Clues and mission progress are safe.'));
      if (e.type === 'beacon') question(e.step);
      if (e.type === 'win') { dirty = true; victory(); }
    }
    if (dirty) persist();
  }
  function frame(now) {
    const dt = Math.min(.04, Math.max(0, (now - (last || now)) / 1000)); last = now;
    if (phase === 'playing') {
      const input = {}; for (const key of held) input[keymap[key]] = true; for (const action of pointers.values()) input[action] = true;
      events(M.update(state, input, dt));
      for (const p of particles) { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 100 * dt; p.life -= dt * 1.6; }
      for (const f of floats) { f.y -= 36 * dt; f.life -= dt; }
      particles = particles.filter(p => p.life > 0); floats = floats.filter(f => f.life > 0);
    }
    syncHUD(); if (now > toastUntil) $('toast').hidden = true;
    draw(reduced ? 0 : now); requestAnimationFrame(frame);
  }
  $('save-hint').textContent = storageAvailable ? t('進度只保存在這個瀏覽器。遊戲 XP 不等於情資 Confidence。', 'Progress stays in this browser. Game XP is not intelligence confidence.') : t('無法讀取瀏覽器存檔，可以直接開始新冒險。', 'Browser progress could not be read. You can start a new adventure.');
  syncHUD(); requestAnimationFrame(frame);
})();
