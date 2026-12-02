"""Three goal-based routes; progress is browser-local and never part of the build."""
from html import escape
import json

PATHS = [
    ('deploy', ['01-architecture', '02-docker', '03-first-login', '09-security', '10-operations']),
    ('integrate', ['04-data-model', '06-connectors', '21-open-source-intelligence', '16-ingestion-workbench', '10-operations']),
    ('investigate', ['04-data-model', '05-first-investigation', '14-exploration', '07-analysis-workflow', '12-capstone']),
]

COPY = {
    'zh-Hant': {
        'kicker': '先選一個你想完成的目標',
        'heading': '三條路線，從你現在的問題開始。',
        'lead': '不必照目錄從頭讀到尾。依照這次想完成的工作，沿著一條路線前進；章末標記已讀後，這裡會接續你的進度。重疊章節只需標記一次。',
        'privacy': '路線只追蹤閱讀紀錄，不代表已完成部署或通過能力認證。中英文共用目前瀏覽器的進度，不需帳號。',
        'open': '查看閱讀順序', 'start': '開始這條路線', 'status': '啟用 JavaScript 後可顯示你的閱讀進度。',
        'progress': '路線閱讀進度', 'step': '建議順序',
        'routes': {
            'deploy': ('第一次部署', '適合還沒有環境的你', '從相依服務與 Docker 啟動，到登入驗收、基本權限與備份，建立一套能繼續練習的環境。', '走到這裡：知道如何啟動、驗收及妥善保留實驗環境。'),
            'integrate': ('串接情資', '適合想讓平台有資料可用的你', '先理解資料模型與 Connector，再接入公開來源、核對匯入結果，最後規劃更新與日常觀察。', '走到這裡：能說清楚資料從哪裡來、如何入庫，以及如何查核。'),
            'investigate': ('分析調查', '適合已經有平台與資料的你', '從物件與關係建立第一份報告，練習搜尋、核對 ATT&CK 與整理結論，再交付可追溯的分析。', '走到這裡：能區分證據與假設，整理有來源和下一步的報告。'),
        },
    },
    'en': {
        'kicker': 'Choose a goal that matters to you',
        'heading': 'Three routes. Start with your current question.',
        'lead': 'You do not need to read every chapter in order. Pick the work you want to complete and follow a route. Mark chapters as read to keep your place; a chapter shared by several routes only needs one mark.',
        'privacy': 'Routes track reading, not a verified deployment or certification. Both languages share progress in this browser. No account is required.',
        'open': 'View reading order', 'start': 'Start this route', 'status': 'Enable JavaScript to display your reading progress.',
        'progress': 'Route reading progress', 'step': 'Suggested order',
        'routes': {
            'deploy': ('Your first deployment', 'For readers without a running environment', 'Start with dependencies and Docker, then verify sign-in, set basic permissions and plan backups for a lab you can keep using.', 'By the end: understand how to start, check and preserve your lab.'),
            'integrate': ('Connect intelligence', 'For readers ready to bring in useful data', 'Understand the data model and connectors, connect public sources, verify imports, then plan updates and routine checks.', 'By the end: explain where your data came from, how it arrived and how you checked it.'),
            'investigate': ('Analyze and investigate', 'For readers with a platform and data', 'Build your first report from objects and relationships, practice search and ATT&CK checks, then deliver a traceable assessment.', 'By the end: distinguish evidence from assumptions and produce a sourced report with next steps.'),
        },
    },
}


def learning_paths(chapters, lang='zh-Hant'):
    """Render on the language edition's homepage; chapter links stay edition-relative."""
    copy = COPY[lang]
    chapter_map = {c['slug']: c for c in chapters}
    cards, data = [], []
    for key, slugs in PATHS:
        title, audience, description, outcome = copy['routes'][key]
        for slug in slugs:
            if slug not in chapter_map:
                raise ValueError(f'Learning route {key} references missing chapter {slug}')
        entries = [{'id': slug, 'title': chapter_map[slug]['short'], 'href': f'chapters/{slug}.html'} for slug in slugs]
        data.append({'id': key, 'chapters': entries})
        steps = ''.join(f'<li data-route-chapter="{escape(c["id"])}"><a href="{c["href"]}">{escape(c["title"])}</a><span class="route-read-mark" hidden></span></li>' for c in entries)
        cards.append(f'''<article class="learning-route" data-learning-route="{key}" aria-labelledby="route-{key}-title"><p class="route-audience">{escape(audience)}</p><h3 id="route-{key}-title">{escape(title)}</h3><p class="route-description">{escape(description)}</p><p class="route-outcome">{escape(outcome)}</p><div class="route-progress"><p data-route-count>{escape(copy['status'])}</p><progress data-route-progress max="{len(entries)}" value="0" aria-label="{escape(title)} — {escape(copy['progress'])}" hidden></progress></div><a class="route-next" data-route-next href="{entries[0]['href']}">{escape(copy['start'])}</a><details><summary>{escape(copy['open'])}<span class="route-chapter-total">{len(entries)}</span></summary><ol aria-label="{escape(copy['step'])}">{steps}</ol></details></article>''')
    payload = json.dumps({'lang': lang, 'routes': data}, ensure_ascii=False).replace('<', '\\u003c')
    return f'''<section class="learning-routes" id="learning-routes" aria-labelledby="learning-routes-title"><div class="section-kicker">{escape(copy['kicker'])}</div><h2 id="learning-routes-title">{escape(copy['heading'])}</h2><p class="routes-lead">{escape(copy['lead'])}</p><div class="learning-routes-grid">{''.join(cards)}</div><p class="routes-privacy">{escape(copy['privacy'])}</p><p class="routes-status" id="routes-status" role="status" aria-live="polite"></p><script type="application/json" id="learning-routes-data">{payload}</script></section>'''
