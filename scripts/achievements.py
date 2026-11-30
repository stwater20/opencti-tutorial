"""Static, accessible learning controls; browser state is never part of the build."""
import json
from html import escape

BADGES = [
    ('first', '踏出第一步', '閱讀里程碑', '手動標記 1 章已讀。'),
    ('five', '持續探索', '閱讀里程碑', '手動標記 5 章已讀。'),
    ('ten', '串起知識', '閱讀里程碑', '手動標記 10 章已讀。'),
    ('docker', '部署起步', '實作自評', '自行確認部署與登入已完成。'),
    ('sources', '來源有據', '實作自評', '自行確認來源與匯入結果。'),
    ('report', '交付成果', '實作自評', '自行確認報告已整理完成。'),
]
PRACTICES = [
    ('docker', '我已啟動 Docker 環境，並確認能登入 OpenCTI。', '02-docker'),
    ('sources', '我已核對來源版本、匯入狀態與抽樣物件。', '21-open-source-intelligence'),
    ('report', '我已整理包含來源、分析與下一步的報告。', '12-capstone'),
]

def learning_data(chapters):
    data = [{'id': c['slug'], 'title': c['short']} for c in chapters]
    return '<script type="application/json" id="learning-data">'+json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')+'</script>'

def practice_control(key, text):
    return f'<label class="practice-check"><input type="checkbox" data-practice="{key}" disabled><span>{escape(text)}</span></label>'

def chapter_completion(slug):
    practice = ''.join(practice_control(key, text) for key, text, chapter in PRACTICES if chapter == slug)
    if practice:
        practice = '<div class="chapter-practice"><h3>做過之後，再留下紀錄。</h3><p>以下為實作自評，本站不會連線檢查 OpenCTI，也不提供能力認證。</p>'+practice+'</div>'
    return f'''<section class="chapter-completion" id="chapter-completion" aria-labelledby="completion-title"><span class="section-kicker">每一步，都值得記下來</span><h2 id="completion-title">讀完這一章了嗎？</h2><p>由你決定何時標記；捲動或開啟文章不會自動完成。之後也能撤銷。</p><div class="learning-actions"><button type="button" class="button primary" data-complete-chapter="{slug}" aria-pressed="false" disabled>標記本章已讀</button><a href="../index.html#achievements">查看我的成就</a></div>{practice}<p class="learning-storage" data-storage-notice>進度只儲存在目前瀏覽器，不需帳號、不會跨裝置同步；清除網站資料也會移除進度。</p><p class="learning-feedback" data-learning-feedback role="status" aria-live="polite"></p><noscript><p>啟用 JavaScript 後即可記錄進度，教學內容仍可正常閱讀。</p></noscript></section>'''

def achievements_home(chapters):
    cards = ''.join(f'''<li class="achievement-card" data-badge="{key}"><span class="achievement-emblem" aria-hidden="true">{i:02d}</span><div class="achievement-copy"><span class="achievement-kind">{kind}</span><h3>{title}</h3><p>{description}</p><span class="achievement-state" data-badge-status>尚未取得</span></div></li>''' for i, (key, title, kind, description) in enumerate(BADGES, 1))
    practices = ''.join('<div class="practice-row">'+practice_control(key, text)+f'<a href="chapters/{chapter}.html">查看教學</a></div>' for key, text, chapter in PRACTICES)
    return f'''<section class="learning-hub" id="achievements" aria-labelledby="achievements-title"><div class="section-kicker">YOUR LEARNING JOURNEY</div><h2 id="achievements-title">把學到的，<br>留下一點紀錄。</h2><p class="learning-lead">不必一次讀完，也不必跟誰比較。每讀懂一章、完成一次練習，就為自己的學習留下一筆紀錄；累積到里程碑，便能取得對應徽章。</p><div class="learning-summary"><div><span class="learning-eyebrow">我的閱讀進度</span><p class="learning-total"><strong id="learning-count">0</strong><span>／{len(chapters)} 章已讀</span></p><label class="sr-only" for="learning-progress">已標記已讀的章節數</label><progress id="learning-progress" max="{len(chapters)}" value="0">0／{len(chapters)}</progress><p id="learning-earned">已取得 0／6 枚徽章</p></div><div class="learning-next"><span class="learning-eyebrow" id="learning-next-label">接著閱讀 · 依章節順序</span><a id="learning-next" href="chapters/{chapters[0]['slug']}.html">{escape(chapters[0]['short'])} <span aria-hidden="true">↗</span></a><p>在每篇章末手動標記已讀，即可更新紀錄。</p></div></div><ul class="achievement-grid" aria-label="六個學習徽章">{cards}</ul><div class="practice-panel"><h3>親手做過，才勾選。</h3><p>實作項目由你自行確認，本站不會連線檢查 OpenCTI，也不提供能力認證。取消勾選時，對應徽章也會取消。</p>{practices}</div><div class="learning-privacy"><p class="learning-storage" data-storage-notice>進度只儲存在目前瀏覽器，不需帳號、不會跨裝置同步；清除網站資料也會移除進度。</p><button type="button" class="learning-reset" id="reset-learning" disabled>重設學習進度</button></div><p class="learning-feedback" data-learning-feedback role="status" aria-live="polite"></p><noscript><p>啟用 JavaScript 後即可記錄進度，教學內容仍可正常閱讀。</p></noscript><dialog id="reset-learning-dialog" aria-labelledby="reset-learning-title" aria-describedby="reset-learning-description"><h2 id="reset-learning-title">重設這個瀏覽器的學習進度？</h2><p id="reset-learning-description">會清除本手冊的已讀章節、實作自評與徽章，無法復原。其他網站資料不受影響。</p><div class="learning-actions"><button type="button" class="button secondary" id="cancel-reset-learning" autofocus>保留進度</button><button type="button" class="button primary" id="confirm-reset-learning">確認重設</button></div></dialog></section>'''
