"""Build accessible, bilingual exercises from the retained Docker lab results."""
from html import escape
from source_picker import source_picker


def interactive_content(body, slug, lang):
    if slug == '21-open-source-intelligence':
        marker = '<section id="osint-source-map"'
        return body.replace(marker, source_picker(lang) + '\n' + marker, 1)
    if slug != '26-mobile-attack':
        return body
    en = lang == 'en'

    def t(zh, english):
        return escape(english if en else zh)

    def screenshot(key, title, alt, explanation):
        src = f'../assets/screenshots/mobile-{key}.jpg'
        zoom = t('放大檢視', 'Enlarge')
        return f'''<figure class="screenshot-figure"><a class="screenshot-link" href="{src}" target="_blank"
          rel="noopener" aria-label="{zoom} · {title}"><img src="{src}" alt="{alt}" width="1280" height="720"
          loading="lazy" decoding="async"><span class="screenshot-zoom">{zoom}</span></a>
          <figcaption><strong>{title}</strong>{explanation}
          <small>{t('本機實測', 'Local Docker lab')} · OpenCTI 7.261124.0 · 2026-12-29</small></figcaption></figure>'''

    technique = screenshot('technique', t('在同名技術中認出 Mobile', 'Recognize the Mobile entry'),
        t('Phishing 的 Overview，左側 External ID 是 T1660，Platforms 列出 Android 與 IOS。', 'Phishing overview with T1660 under External ID and Android and IOS under Platforms.'),
        t('左側是技術的適用平台。右側的 Author 是 MITRE，Creators 則記錄在本機寫入這筆資料的帳號。', 'The left panel lists supported platforms. On the right, Author identifies MITRE and Creators shows the account that wrote the record locally.'))
    relation = screenshot('relation', t('箭頭從 User Guidance 指向 Phishing', 'Follow the arrow from User Guidance to Phishing'),
        t('OpenCTI Knowledge 顯示 M1011 User Guidance 經由 Mitigates 指向 Phishing，關係作者為 MITRE。', 'OpenCTI Knowledge shows M1011 User Guidance mitigating Phishing, with MITRE listed as the relationship author.'),
        t('左下方的 Description 是這條關係的說明。右側分別列出來源建立時間與本機建立時間，引用時請分清楚。', 'Description explains this particular relationship. The original creation date and the platform creation date on the right refer to separate events.'))
    proof = f'''<section id="mobile-proof">
    <h2>{t('Connector 已經結束，為什麼 Worker 還在跑？','Why is the Worker still running after the connector exits?')}</h2>
    <p>{t('2026 年 12 月 29 日，我們在本機 Docker 啟動官方 MITRE Connector。下方兩次讀取指向同一筆 Work。第一次只完成 484 筆，第二次才讀到完整的 2,050 筆。這是兩次觀察的結果，無法用來推算匯入要花多久。','We ran the official MITRE connector in Docker on December 29, 2026. Two checks of the same Work show 484 operations processed at the first observation and all 2,050 at the second. These timestamps tell us when we checked, not how long the import took.')}</p>
    <div class="terminal" data-output data-kind="verified"><div class="terminal-title">{t('本機實測輸出 · UTC','Recorded Docker output · UTC')}</div><pre><code>{{{{evidence:mobile.txt}}}}</code></pre></div>
    <p>{t('程序結束只代表 Connector 做完了自己的工作。Worker 還要把佇列裡的資料寫入平台。確認 Work 完成後，檢查程式又逐筆核對了 137 個未撤銷的技術，包含 13 個已棄用的項目。','The connector finished sending data. The Worker still had to write queued items to the platform. After the Work completed, the script checked all 137 non-revoked techniques individually, including 13 deprecated entries.')}</p>
    <p><a href="../verification/mobile.txt">{t('查看首次驗收紀錄','Read the first check')}</a> · <a href="../verification/mobile-recheck.txt">{t('查看重啟後的紀錄','Compare the restart')}</a></p>
    <details><summary>{t('如何確認讀到的是同一輪匯入？','How do I verify a specific run?')}</summary>
    <p>{t('在七天間隔內重啟一次後，最新 Work 的開始時間仍是 03:02:02.321 UTC。我們只確認原有資料還在。若已記下目標 Work 的完整時間，可把下方時間換成自己的值再執行。當最新 Work 的時間不同，程式會停止，方便你先查清楚執行紀錄。','We restarted the connector inside the seven-day interval. The latest Work still began at 03:02:02.321 UTC. This verifies the retained data only. Replace the example timestamp with the exact start timestamp you recorded for your Work. The check stops if the latest Work has a different timestamp.')}</p>
    <div class="terminal"><div class="terminal-title">{t('選用 · 先替換範例時間','Optional · replace the timestamp first')}</div><pre><code>docker compose -f lab/compose.yaml exec -T -e MOBILE_WORK_STARTED=2026-12-29T03:02:02.321Z worker python &lt; lab/mobile-check.py</code></pre></div>
    </details></section>'''
    for key, html in [('proof', proof), ('technique', technique), ('relation', relation), ('practice', practice(t))]:
        token = '{{mobile-' + key + '}}'
        if body.count(token) != 1:
            raise ValueError('Missing or duplicate ' + token)
        body = body.replace(token, html)
    return body


def practice(t):
    # Render answers as native disclosures first. The browser adds a guided mode.
    cases = [
        ('03:02:29 UTC', '484 / 2,050', 'progress', 484, 2050,
         t('Connector 已正常結束，錯誤數為零。現在可以交付了嗎？', 'The connector exited normally with zero errors. Can you sign off?'),
         [t('可以，退出碼是 0', 'Yes, the exit code is 0'),
          t('先等 Worker 處理完，再查這筆 Work', 'Wait for the Worker and check this Work again'),
          t('立刻重啟 Connector', 'Restart the connector immediately')], 1,
         t('這時還有 1,566 筆待處理。先看處理筆數是否繼續增加，若一直沒有變化，再查 Worker 與佇列。', 'There are 1,566 operations left. Check whether the counter advances. If it stalls, inspect the Worker and queue.')),
        ('03:07:56 UTC', '2,050 / 2,050', 'complete', 2050, 2050,
         t('Work 已完成，錯誤數為零。哪一步能確認匯入的是預期資料？', 'The Work completed with no errors. Which check verifies that the expected data arrived?'),
         [t('把 2,050 當作技術總數', 'Record 2,050 as the number of techniques'),
          t('只看最新 Work 的綠色狀態', 'Rely on the green Work status'),
          t('比對固定來源、技術 ID 和防禦關係', 'Compare the pinned source, technique IDs and mitigation link')], 2,
         t('處理筆數包含不同類型的資料。用同一份來源逐筆查回技術，再抽查關係的兩端，才能知道讀到的是哪一批。', 'Work counts cover several object types. Read back the source techniques by ID and inspect both ends of a relationship to establish what arrived.')),
        ('STIX 2.1', '13 / 137', t('已棄用', 'deprecated'), 13, 137,
         t('未撤銷的 137 筆技術中，有 13 筆已棄用。現行清單應列幾筆？', 'Of 137 non-revoked techniques, 13 are deprecated. How many belong in an active-only list?'),
         [t('124 筆，保留其餘項目供歷史查證', '124, keeping the others for historical reference'),
          t('137 筆，所有未撤銷項目都屬現行技術', '137, counting all non-revoked entries as active'),
          t('136 筆，扣除缺少作者的物件', '136, omitting the one without an author')], 0,
         t('撤銷與棄用是兩個不同欄位。做現行清單時要同時檢查 revoked 和 x_mitre_deprecated。缺少作者與技術狀態無關。','Check both revoked and x_mitre_deprecated. A missing creator has no bearing on whether a technique is active.')),
        ('MITRE ATT&CK®', 'M1011 → T1660', 'mitigates', None, None,
         t('同事傳來一封可疑簡訊。這條關係可以支持哪個結論？', 'A colleague reports a suspicious text. What conclusion does this relationship support?'),
         [t('這封簡訊已經證實有害', 'The message has been confirmed malicious'),
          t('可以把辨識與通報練習納入手機安全訓練', 'Include recognition and reporting in mobile security training'),
          t('公司已完成所有員工的訓練', 'All employees have completed training')], 1,
         t('M1011 提供防禦建議。判斷單一訊息還需要事件證據，確認訓練成效則要看演練結果。','M1011 supports a mitigation recommendation. Evaluating a message requires incident evidence, and evaluating training requires exercise results.')),
    ]
    panels = []
    for i, (tag, value, status, count, total, question, choices, correct, why) in enumerate(cases):
        bar = f'<progress value="{count}" max="{total}" aria-label="{status}">{value}</progress>' if total else ''
        options = ''.join(f'<button type="button" data-answer="{j}"><b aria-hidden="true">{chr(65+j)}</b>{label}</button>'
                          for j, label in enumerate(choices))
        panels.append(f'''<div class="ml-case" data-correct="{correct}">
          <div class="ml-data"><div><span>{tag}</span><strong>{value}</strong></div><span class="ml-state">{status}</span>{bar}</div>
          <h3 tabindex="-1">{i+1}. {question}</h3>
          <div class="ml-options" hidden>{options}</div>
          <details><summary>{t('查看判斷與理由','Reveal the decision and reasoning')}</summary>
            <strong>{choices[correct]}</strong><p>{why}</p></details>
        </div>''')
    return f'''<section id="mobile-practice">
      <h2>{t('互動練習｜四個判斷，驗收一次 Mobile 匯入','Interactive lab | Four decisions for a Mobile import')}</h2>
      <p>{t('假設你要把這批資料交給下一班。跟著實測紀錄走一遍，看看每一步能下什麼結論。練習在瀏覽器內執行，不會連到你的 OpenCTI。','You are handing this import to the next shift. Follow the recorded results and decide what you can conclude at each stage. This exercise runs in your browser without contacting OpenCTI.')}</p>
      <div class="ml-board" data-yes="{t('判斷正確','Correct')}" data-no="{t('再試一次，先看看提示','Try again using this hint')}">
        <div class="ml-nav" hidden><span>{t('已完成','Completed')} <b data-score>0 / 4</b></span>
        <div>{''.join(f'<button type="button" aria-label="{t("前往第","Question ")}{i+1}{t(" 題","")}">{i+1:02}</button>' for i in range(4))}</div></div>
        {''.join(panels)}
        <div class="ml-feedback" role="status" aria-live="polite" aria-atomic="true"></div>
        <button class="ml-next" type="button" hidden>{t('下一題','Next question')} →</button>
        <div class="ml-finish" hidden><h3>{t('可以交班了','Ready for handoff')}</h3>
          <p>{t('你已經核對過執行狀態、來源範圍和關係方向。換一個情資來源，試著先寫下你會查哪些欄位。','You checked the Work, the source scope and the direction of the relationship. Pick another feed and list the fields you would check first.')}</p>
          <a href="21-open-source-intelligence.html#source-picker">{t('比較七種情資來源','Compare seven sources')} →</a>
          <button type="button">{t('重新練習','Start over')}</button>
        </div>
      </div>
    </section>'''
