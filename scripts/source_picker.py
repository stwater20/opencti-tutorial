"""A statically readable connector guide with optional side-by-side comparison."""
from html import escape


def source_picker(lang='zh-Hant'):
    def t(zh, en):
        return escape(en if lang == 'en' else zh)

    sources = [
        ('kev', 'CISA KEV', 'connector-cisa',
         t('哪些漏洞已有利用紀錄？', 'Known exploitation?'),
         t('查哪些漏洞已有遭利用的證據。要判斷自己的系統是否受影響，還得核對產品與版本。',
           'Find vulnerabilities with confirmed exploitation. Check the product and version you use to establish local impact.'),
         t('先讓平台和 Worker 正常運作，確認 Connector 能下載官方目錄。',
           'Start the platform and Worker. Confirm the connector can reach the official catalog.'),
         t('用匯入時的目錄核對 CVE 清單，抽查漏洞的 CISA KEV 欄位是否為 Yes。',
           'Check CVE IDs against the catalog you imported. Open a few records and look for “Yes” in the CISA KEV field.'),
         t('重啟後沒新資料，先比對目錄的 dateReleased 和 Connector 的 last_update。',
           'No update after a restart? Compare dateReleased with last_update in the connector state.'),
         '#osint-cisa-connect', 'https://github.com/cisagov/kev-data'),
        ('epss', 'FIRST EPSS', 'connector-first-epss',
         t('未來 30 天遭利用的機率？', '30-day probability?'),
         t('估計未來 30 天內，這個漏洞遭實際利用的機率。個別主機的風險要另外評估。',
           'Estimate how likely a CVE is to see exploitation in the next 30 days. Assess the risk to each host separately.'),
         t('先匯入 KEV，打開 CVE-2021-44228，對這筆漏洞手動執行情資擴充。',
           'For this exercise, import KEV, open CVE-2021-44228 and run manual enrichment.'),
         t('用同一天的 FIRST 回應核對 EPSS 分數與百分位，另外保存來源日期。',
           'Check the score and percentile against the same day’s FIRST response. Save its date separately.'),
         t('Work 顯示 No information found 時，回查來源有沒有這筆 CVE。空值要保留，不能填成 0。',
           'If Work says “No information found”, check FIRST for the CVE. Keep an empty result distinct from a score of zero.'),
         '22-enrichment.html#enrichment-epss', 'https://www.first.org/epss/faq'),
        ('enterprise', 'ATT&CK Enterprise', 'connector-mitre',
         t('企業環境的行為怎麼分類？', 'Enterprise behavior?'),
         t('把企業環境裡觀察到的行為對照技術編號，再回到引用文獻核對脈絡。',
           'Map enterprise behavior to a technique ID, then follow its citations for context.'),
         t('在 MITRE Connector 選擇手冊固定的 Enterprise 19.1 資料，記下版本。',
           'Use the handbook’s pinned Enterprise 19.1 dataset in the MITRE connector. Record the version.'),
         t('找到 FIN10 → uses → T1059.001，核對關係方向和 MITRE 引用的文獻。',
           'Find FIN10 → uses → T1059.001. Check the direction and compare the references with MITRE’s.'),
         t('只看到技術名稱時，先查背景工作是否處理完畢，再查關係本身的來源。',
           'Seeing only a technique name? Check Work completion and examine the source on the relationship itself.'),
         '#osint-mitre-connect', 'https://attack.mitre.org/matrices/enterprise/'),
        ('mobile', 'ATT&CK Mobile', 'connector-mitre-mobile',
         t('行動裝置有哪些防護措施？', 'Mobile mitigations?'),
         t('查行動裝置技術對應的緩解措施，為行動安全教育找出可引用的依據。',
           'Connect mobile techniques to documented mitigations for a security awareness review.'),
         t('選擇 Mobile 19.1 快照，使用獨立的 Connector ID，和 Enterprise 匯入分開。',
           'Select the Mobile 19.1 snapshot and use a connector ID separate from the Enterprise import.'),
         t('核對關係方向。圖上應為 M1011 User Guidance → mitigates → T1660 Phishing。',
           'Check the direction of the link from M1011 User Guidance → mitigates → T1660 Phishing.'),
         t('同名技術出現多筆時，先核對 Mobile 領域與外部編號，再比對關係方向。',
           'If several entries share a name, check the Mobile domain, external ID and relationship direction.'),
         '26-mobile-attack.html#mobile-connect', 'https://attack.mitre.org/matrices/mobile/'),
        ('ics', 'ATT&CK ICS', 'connector-mitre-ics',
         t('工控參數異動怎麼查？', 'ICS parameter changes?'),
         t('從工控行為找到已知案例，回到現場仍需核對設備紀錄與變更單。',
           'Find documented industrial control behavior, then compare it with device logs and change records.'),
         t('選擇 ICS 19.1 快照，為這次工控匯入保留獨立的 Connector ID。',
           'Choose the ICS 19.1 snapshot and reserve a separate connector ID for this import.'),
         t('找到 Stuxnet → uses → T0836，核對原始引文及技術名稱 Modify Parameter。',
           'Find Stuxnet → uses → T0836. Check the original citation and the technique name Modify Parameter.'),
         t('筆數不同時，分開算來源物件、工作處理量與技術筆數，確認是否排除了撤回項目。',
           'Count source objects, processed work items and techniques separately. Check the treatment of revoked entries.'),
         '#mitre-expanded', 'https://attack.mitre.org/matrices/ics/'),
        ('capec', 'MITRE CAPEC', 'connector-mitre-capec',
         t('設計審查可參考哪些模式？', 'Design review patterns?'),
         t('用通用攻擊模式整理設計審查的問題，再核對引用的其他框架編號。',
           'Use common attack patterns to frame design review questions and check cross-framework references.'),
         t('選擇 CAPEC 3.9 的 STIX 2.1 檔案，確認能取得這份固定快照。',
           'Select the CAPEC 3.9 STIX 2.1 file and confirm access to the pinned snapshot.'),
         t('在 CAPEC-112 的 External references 核對 T1110。這項引用本身不能證明兩者已建立關係。',
           'Look for T1110 in the external references of CAPEC-112. A citation alone does not establish a graph edge.'),
         t('若 Work 只顯示完成 1/1，請查看下載紀錄有沒有 HTTP 404，再確認來源路徑。',
           'If Work completes at just 1/1, inspect the download log for HTTP 404 and verify the source path.'),
         '#mitre-expanded', 'https://capec.mitre.org/'),
        ('dns', 'Google DNS', 'connector-google-dns',
         t('公開網域解析到哪裡？', 'Public DNS records?'),
         t('查公開網域的 DNS 紀錄，並把解析結果和查詢時間一起保存。',
           'Look up public DNS records and keep the query time alongside the answers.'),
         t('在 Domain-Name 物件上用 example.com 練習。查詢會送到 Google，請勿填入內部網域。',
           'Practice on the Domain-Name observable example.com. Queries go to Google. Keep internal domains private.'),
         t('對照當次 DNS 回應和關係方向。共用 IP 不足以證明兩個網域屬於同一人。',
           'Compare the answers with relationship directions. A shared IP alone cannot establish common ownership.'),
         t('找不到擴充入口時，先核對物件類型、Connector 的 scope 與帳號權限。',
           'Missing the enrichment action? Check the observable type, connector scope and account permissions.'),
         '22-enrichment.html#enrichment-dns', 'https://developers.google.com/speed/public-dns/docs/doh/json'),
    ]
    questions, alternatives, cards = [], [], []
    for key, name, service, question, purpose, prepare, verify, diagnose, guide, reference in sources:
        name = escape(name)
        questions.append(f'<option value="{key}">{question}</option>')
        alternatives.append(f'<option value="{key}">{name}</option>')
        method = t('手動擴充', 'Manual enrichment') if key in ('dns', 'epss') else t('批次匯入', 'Bulk import')
        rows = ''.join(f'<div><dt>{label}</dt><dd>{copy}</dd></div>' for label, copy in [
            (t('先準備', 'Prepare'), prepare),
            (t('驗收方式', 'Verify'), verify),
            (t('遇到問題', 'Troubleshoot'), diagnose),
        ])
        cards.append(f'''<div class="source-option" data-source="{key}" role="group" aria-labelledby="source-{key}">
          <div class="source-head"><span>{method}</span><h3 id="source-{key}">{name}</h3><code>{service}</code></div>
          <p>{purpose}</p>
          <dl>{rows}</dl>
          <div class="source-actions"><a href="{guide}" aria-label="{name} · {t('查看串接步驟','Connection guide')}">{t('查看串接步驟','Connection guide')} <span aria-hidden="true">→</span></a>
          <a href="{reference}" aria-label="{name} · {t('官方資料','Official source')}">{t('官方資料','Official source')}</a></div>
        </div>''')
    return f'''<section id="source-picker">
      <h2>{t('OpenCTI 該串接哪個開源情資來源？','Which open source intelligence feed should you connect to OpenCTI?')}</h2>
      <p>{t('同一個漏洞，想查過去有沒有遭到利用，可以先看 CISA KEV。想知道接下來 30 天遭利用的機率，再看 FIRST EPSS。換個問題，看看哪個來源更適合你。','For the same vulnerability, CISA KEV documents known exploitation and FIRST EPSS estimates the likelihood of exploitation over the next 30 days. Choose a question to explore the other sources.')}</p>
      <div class="source-picker">
        <div class="source-choices" hidden>
          <label>{t('你想查什麼？','What do you need to know?')}<select data-question autocomplete="off">{''.join(questions)}<option value="all">{t('列出全部來源','Show all sources')}</option></select></label>
          <label>{t('對照另一個來源','Compare with')}<select data-compare autocomplete="off"><option value="">{t('只看建議來源','Suggested source only')}</option>{''.join(alternatives)}</select></label>
        </div>
        <span class="source-status" role="status"></span>
        <div class="source-results">{''.join(cards)}</div>
      </div>
      <p class="caption">{t('批次匯入會帶入一批資料，手動擴充則從既有物件發出查詢。這七項練習都要先備好 OpenCTI、Worker 和對應的 Connector。選擇器只在本頁切換說明，不會對外查詢或啟動容器。','Bulk imports bring in a dataset. Manual enrichment starts from an existing object. Each exercise requires OpenCTI, a Worker and the matching connector. The picker only changes this guide. It sends no queries and starts no containers.')}</p>
    </section>'''
