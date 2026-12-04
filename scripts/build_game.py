"""Build the standalone, bilingual Intel Grove game shell.

The game deliberately does not load the handbook's keyboard shortcuts or
achievement tracker. Its browser-local progress is a separate feature.
"""
from html import escape
import json


COPY = {
    "zh-Hant": {
        "title": "情資森林 Intel Grove｜OpenCTI 橫向冒險小遊戲",
        "description": "穿上藍色斗篷，走進情資森林。收集線索、辨識 Observable、建立有來源的關係，並選擇正確的 TLP 分享範圍；在原創橫向冒險中認識 OpenCTI。",
        "name": "情資森林",
        "home": "回手冊",
        "switch": "EN",
        "switch_label": "Play in English",
        "skip": "跳至遊戲",
        "sound": "音效：關",
        "journal": "筆記",
        "pause": "暫停",
        "hud_label": "冒險狀態",
        "health": "生命",
        "experience": "冒險經驗",
        "level": "等級",
        "clues": "線索",
        "zone": "晨光林徑",
        "quest_label": "目前任務",
        "quest": "找回散落的線索",
        "quest_detail": "向右探索，帶著觀察紀錄前往第一座觀測站。",
        "kicker": "AN OPENCTI LEARNING ADVENTURE",
        "hero": "把散落的線索，<br>連成有根據的情資。",
        "intro": "穿上斗篷，帶上證據燈。越過林間平台、驅散雜訊，在三座觀測站前完成你的第一份情資調查。",
        "start": "開始冒險",
        "save": "進度只保存在這個瀏覽器。",
        "explorer": "輕鬆探索（不會受傷）",
        "reset": "重設冒險",
        "control_move": "移動",
        "control_jump": "跳躍",
        "control_attack": "脈衝",
        "control_interact": "互動",
        "control_pause": "暫停",
        "touch_note": "觸控裝置可使用畫面下方按鈕。",
        "fiction": "虛構案例・原創角色與場景。冒險 XP 不等於情資信心分數；遊戲不會連線到 OpenCTI 平台。",
        "canvas": "情資森林遊戲場景。使用方向鍵或 A、D 移動，空白鍵跳躍，J 發出脈衝，E 與觀測站互動。",
        "fallback": "你的瀏覽器無法顯示遊戲畫布。仍可閱讀 OpenCTI 資料模型教學。",
        "read": "閱讀 OpenCTI 資料模型",
        "noscript": "遊戲需要 JavaScript 才能執行。你仍可直接閱讀完整手冊。",
        "close": "繼續冒險",
        "left": "向左移動",
        "right": "向右移動",
        "jump": "跳躍",
        "attack": "脈衝",
        "interact": "互動",
        "maintained": "由",
        "maintained_tail": "維護",
        "official": "OpenCTI 官方",
        "privacy": "隱私權",
        "terms": "使用與授權",
        "credit": "網站策劃",
        "independent": "獨立學習遊戲，非 OpenCTI 或 Filigran 官方產品。",
        "github": "GitHub 給星",
        "footer_label": "維護、政策與官方資源",
    },
    "en": {
        "title": "Intel Grove | An OpenCTI Side-scrolling Adventure",
        "description": "Explore an original forest adventure while learning OpenCTI. Collect observations, build evidence-backed relationships, and choose the right TLP sharing boundary at three forest beacons.",
        "name": "Intel Grove",
        "home": "Handbook",
        "switch": "繁中",
        "switch_label": "以繁體中文遊玩",
        "skip": "Skip to the game",
        "sound": "Sound: off",
        "journal": "Journal",
        "pause": "Pause",
        "hud_label": "Adventure status",
        "health": "Health",
        "experience": "Adventure XP",
        "level": "Level",
        "clues": "Clues",
        "zone": "Daybreak Trail",
        "quest_label": "CURRENT QUEST",
        "quest": "Recover the scattered clues",
        "quest_detail": "Explore to the right and bring your observations to the first beacon.",
        "kicker": "AN OPENCTI LEARNING ADVENTURE",
        "hero": "Turn scattered clues<br>into supported intelligence.",
        "intro": "Take your cape and evidence lantern into the forest. Cross leafy platforms, clear the noise, and complete your first investigation at three beacons.",
        "start": "Begin adventure",
        "save": "Progress stays in this browser.",
        "explorer": "Explorer mode (no damage)",
        "reset": "Reset adventure",
        "control_move": "Move",
        "control_jump": "Jump",
        "control_attack": "Pulse",
        "control_interact": "Interact",
        "control_pause": "Pause",
        "touch_note": "On touchscreens, use the controls at the bottom of the scene.",
        "fiction": "Fictional case, original characters and scenery. Adventure XP is not intelligence confidence. The game does not connect to an OpenCTI platform.",
        "canvas": "Intel Grove game scene. Move with the arrow keys or A and D, jump with Space, pulse with J, and interact with beacons using E.",
        "fallback": "Your browser cannot display the game canvas. You can still read the OpenCTI data model tutorial.",
        "read": "Read about the OpenCTI data model",
        "noscript": "The game requires JavaScript. You can still read the complete handbook.",
        "close": "Continue adventure",
        "left": "Move left",
        "right": "Move right",
        "jump": "Jump",
        "attack": "Pulse",
        "interact": "Interact",
        "maintained": "Maintained by",
        "maintained_tail": "",
        "official": "Official OpenCTI",
        "privacy": "Privacy",
        "terms": "Terms & licenses",
        "credit": "Website planning",
        "independent": "An independent learning game, not an official OpenCTI or Filigran product.",
        "github": "Star on GitHub",
        "footer_label": "Maintenance, policies and official resources",
    },
}


def build_game(root, base, version, date):
    """Write both game routes, preserving the handbook's existing deployment."""
    for lang, c in COPY.items():
        en = lang == "en"
        prefix = "../../" if en else "../"
        home = "../index.html"
        route = "/en/play/" if en else "/play/"
        alternate = "../../play/" if en else "../en/play/"
        cta = "https://sectools.tw/?utm_source=opencti-tutorial&amp;utm_medium=referral&amp;utm_campaign=intel-grove"
        schema = {
            "@context": "https://schema.org",
            "@type": "VideoGame",
            "name": c["name"],
            "description": c["description"],
            "url": base + route,
            "inLanguage": lang,
            "genre": ["Platform game", "Educational game"],
            "gamePlatform": "Web browser",
            "playMode": "SinglePlayer",
            "isAccessibleForFree": True,
            "image": base + "/assets/intel-grove-cover.png",
            "dateModified": date,
            "version": version,
            "publisher": {
                "@type": "Organization", "name": "SecTools.tw", "url": "https://sectools.tw/"
            },
        }
        html = f'''<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{escape(c['title'])}｜SecTools.tw</title>
  <meta name="description" content="{escape(c['description'], quote=True)}">
  <meta name="theme-color" content="#d9f0fc">
  <link rel="canonical" href="{base}{route}">
  <link rel="alternate" hreflang="zh-Hant" href="{base}/play/">
  <link rel="alternate" hreflang="en" href="{base}/en/play/">
  <link rel="alternate" hreflang="x-default" href="{base}/play/">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="{'en_US' if en else 'zh_TW'}">
  <meta property="og:title" content="{escape(c['title'], quote=True)}">
  <meta property="og:description" content="{escape(c['description'], quote=True)}">
  <meta property="og:url" content="{base}{route}">
  <meta property="og:site_name" content="SecTools.tw">
  <meta property="og:image" content="{base}/assets/intel-grove-cover.png">
  <meta property="og:image:width" content="1280">
  <meta property="og:image:height" content="640">
  <meta property="og:image:alt" content="{'Original Intel Grove game artwork: forest, analyst, evidence beacons and a DNS relationship' if en else '情資森林原創遊戲插畫：森林調查員、觀測站與 DNS 關係圖'}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{base}/assets/intel-grove-cover.png">
  <link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{prefix}assets/intel-grove.css?v={version}">
  <script src="{prefix}assets/game-model.js?v={version}" defer></script>
  <script src="{prefix}assets/intel-grove.js?v={version}" defer></script>
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body>
<div class="game-page">
  <a class="skip-link" href="#game-root">{c['skip']}</a>
  <header class="game-header">
    <a class="game-brand" href="{home}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M8 24 16 8l8 16M8 24h16"/><circle cx="16" cy="8" r="4"/><circle cx="8" cy="24" r="4"/><circle cx="24" cy="24" r="4"/></svg><span>{c['name']}<small>OPENCTI ADVENTURE</small></span></a>
    <nav class="top-links" aria-label="{'Game navigation' if en else '遊戲導覽'}">
      <a class="handbook-link" href="{home}">{c['home']}</a>
      <a class="language-link" href="{alternate}" lang="{'zh-Hant' if en else 'en'}" hreflang="{'zh-Hant' if en else 'en'}" aria-label="{c['switch_label']}">{c['switch']}</a>
      <a class="sectools-link" href="{cta}">SecTools.tw</a>
      <a class="github-link" href="https://github.com/stwater20/opencti-tutorial" target="_blank" rel="noopener noreferrer" aria-label="{c['github']}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9Z"/></svg><span>GitHub</span></a>
    </nav>
  </header>
  <main class="game-root" id="game-root" tabindex="-1">
    <canvas id="game-canvas" tabindex="0" role="img" aria-label="{c['canvas']}">{c['fallback']} <a href="{home.replace('index.html', 'chapters/04-data-model.html')}">{c['read']}</a></canvas>
    <div class="scene-vignette" aria-hidden="true"></div>
    <div class="game-hud" id="game-hud" aria-label="{c['hud_label']}">
      <section class="player-card glass-card">
        <div class="level-medallion"><span>LV</span><strong id="level-value">1</strong><span class="sr-only">{c['level']}</span></div>
        <div class="player-bars">
          <div class="bar-label"><span>{c['health']}</span><span id="health-value">100 / 100</span></div>
          <div class="meter health-meter" aria-hidden="true"><span id="health-bar" style="width:100%"></span></div>
          <div class="bar-label xp-label"><span>{c['experience']}</span><span id="xp-value">0</span></div>
          <div class="meter xp-meter" aria-hidden="true"><span id="xp-bar" style="width:0%"></span></div>
        </div>
        <div class="clue-counter"><span aria-hidden="true">◇</span><strong id="clue-value">0 / 3</strong><small>{c['clues']}</small></div>
      </section>
      <section class="quest-card glass-card" aria-label="{c['quest_label']}">
        <span class="quest-kicker">{c['quest_label']}</span>
        <strong id="quest-title">{c['quest']}</strong>
        <p id="quest-detail">{c['quest_detail']}</p>
      </section>
    </div>
    <div class="game-tools">
      <button type="button" id="journal-game">{c['journal']}</button>
      <button type="button" id="sound-game" aria-pressed="false">{c['sound']}</button>
      <button type="button" id="pause-game">{c['pause']}</button>
    </div>
    <span class="zone-label" id="zone-label">{c['zone']}</span>
    <div class="interact-hint" id="interact-hint" hidden></div>
    <div class="game-toast" id="toast" hidden></div>
    <section class="start-screen" id="start-screen" aria-labelledby="game-title">
      <div class="intro-panel">
        <p class="intro-kicker">{c['kicker']}</p>
        <h1 id="game-title">{c['name']}<span>INTEL GROVE</span></h1>
        <h2>{c['hero']}</h2>
        <p class="intro-copy">{c['intro']}</p>
        <div class="start-actions"><button class="primary-button" type="button" id="start-game">{c['start']}<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m7 4 9 6-9 6Z"/></svg></button><button class="reset-button" id="reset-game" type="button">{c['reset']}</button></div>
        <p class="save-hint" id="save-hint">{c['save']}</p>
        <label class="explorer-option"><input type="checkbox" id="explorer-mode">{c['explorer']}</label>
        <dl class="keyboard-guide"><div><dt><kbd>A</kbd><kbd>D</kbd></dt><dd>{c['control_move']}</dd></div><div><dt><kbd>Space</kbd></dt><dd>{c['control_jump']}</dd></div><div><dt><kbd>J</kbd></dt><dd>{c['control_attack']}</dd></div><div><dt><kbd>E</kbd></dt><dd>{c['control_interact']}</dd></div><div><dt><kbd>Esc</kbd></dt><dd>{c['control_pause']}</dd></div></dl>
        <p class="touch-note">{c['touch_note']}</p>
        <p class="fiction-note">{c['fiction']}</p>
      </div>
    </section>
    <div class="touch-controls" aria-label="{'Touch controls' if en else '觸控操作'}">
      <div class="move-controls"><button class="touch-button move-button" data-action="left" type="button" aria-label="{c['left']}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14 5-7 7 7 7"/></svg></button><button class="touch-button move-button" data-action="right" type="button" aria-label="{c['right']}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m10 5 7 7-7 7"/></svg></button></div>
      <div class="action-controls"><button class="touch-button interact-button" data-action="interact" type="button">{c['interact']}</button><button class="touch-button attack-button" data-action="attack" type="button">{c['attack']}</button><button class="touch-button jump-button" data-action="jump" type="button">{c['jump']}</button></div>
    </div>
    <p class="sr-only" role="status" aria-live="polite" aria-atomic="true" id="live-status"></p>
    <noscript><div class="no-script">{c['noscript']} <a href="{home}">{c['home']}</a></div></noscript>
  </main>
  <footer class="game-footer">
    <div class="footer-meta"><span>{c['maintained']} <a href="{cta}">SecTools.tw</a> {c['maintained_tail']}</span><span>{version}</span><span class="planning-credit">{c['credit']} <a href="https://sectools.tw/about/sean">陳勝舢 博士 (Dr. Sheng-Shan Chen)</a></span></div>
    <nav aria-label="{c['footer_label']}"><a href="https://filigran.io/products/opencti">{c['official']}</a><a href="../privacy.html">{c['privacy']}</a><a href="../terms.html">{c['terms']}</a><span class="independent-note">{c['independent']}</span></nav>
  </footer>
</div>
<dialog id="game-dialog" aria-labelledby="dialog-title" aria-describedby="dialog-copy">
  <div class="dialog-emblem" aria-hidden="true">✦</div>
  <h2 id="dialog-title"></h2>
  <div id="dialog-copy"></div>
  <div id="dialog-choices"></div>
  <button type="button" class="dialog-close" id="dialog-close">{c['close']}</button>
</dialog>
</body>
</html>
'''
        target = root / ("en/play" if en else "play")
        target.mkdir(parents=True, exist_ok=True)
        (target / "index.html").write_text(html)
