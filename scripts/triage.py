"""Bilingual entry point and local exercise for the stored KEV / EPSS example."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SLUG = '25-vulnerability-triage'


def feature(lang='zh-Hant'):
    en = lang == 'en'
    path = f'chapters/{SLUG}.html'
    heading = 'One CVE, two services. Which comes first?' if en else '同一個漏洞，哪個服務先修？'
    return f'''<section class="case-feature" aria-labelledby="triage-teaser">
    <div class="case-inner">
      <div class="case-intro">
        <div class="section-kicker">{'Hands-on exercise' if en else '漏洞情資實作'} · CISA KEV × FIRST EPSS</div>
        <h2 id="triage-teaser"><a href="{path}">{heading}</a></h2>
        <p>{'Compare a support portal with an internal reporting service. Use the evidence to write a handoff for the next shift.' if en else '今晚只有一個維護時段。對照客服入口和內部報表的部署紀錄，寫一份下一班接手就能用的交接單。'}</p>
        <a class="case-open" href="{path}#triage-workbench">{'Try the exercise' if en else '開始研判練習'} <span aria-hidden="true">→</span></a>
      </div>
      <div class="case-map" aria-hidden="true">
        <div class="case-cve"><b>Log4Shell</b><span>CVE-2021-44228</span></div>
        <svg viewBox="0 0 74 84" preserveAspectRatio="none" fill="none">
          <path d="M0 42H19Q37 42 37 24V19Q37 2 53 2H74M19 42Q37 42 37 60V65Q37 82 53 82H74" stroke="#61a9c6" stroke-width="1.5"/>
        </svg>
        <div class="case-assets">
          <span><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></svg>{'Support portal' if en else '客服入口'}</span>
          <span><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M8 15v-3m4 3V8m4 7v-5"/></svg>{'Internal reporting' if en else '內部報表'}</span>
        </div>
      </div>
      <nav class="case-more" aria-label="{'More intelligence exercises' if en else '更多情資實作'}">
        <a href="chapters/21-open-source-intelligence.html#source-picker">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5"/></svg>
          <span><strong>{'Choose an intelligence source' if en else '挑選開源情資來源'}</strong>
          <small>{'Compare 7 public sources and their limits' if en else '比較 7 個來源的用途與限制'}</small></span>
          <span aria-hidden="true">→</span>
        </a>
        <a href="chapters/26-mobile-attack.html#mobile-practice">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="2" width="14" height="20" rx="3"/><path d="m9 11 2 2 4-4M11 18h2"/></svg>
          <span><strong>{'Verify an ATT&amp;CK® Mobile import' if en else '驗收 ATT&amp;CK® Mobile 匯入結果'}</strong>
          <small>{'Read the Docker results and answer 4 questions' if en else '用 4 道題讀懂 Docker 實測紀錄'}</small></span>
          <span aria-hidden="true">→</span>
        </a>
      </nav>
    </div></section>'''


def workbench(lang):
    en = lang == 'en'

    def t(zh, english):
        return english if en else zh

    def control(key, title, options):
        buttons = ''.join(
            f'<label><input type="radio" name="{key}" value="{value}"{" checked" if i == 0 else ""}><span>{label}</span></label>'
            for i, (value, label) in enumerate(options))
        return f'<fieldset data-field="{key}"><legend>{title}</legend><div>{buttons}</div></fieldset>'

    component = control('component', t('變更前的元件版本', 'Component before the change'), [
        ('affected', t('確認受影響', 'Affected')), ('unknown', t('版本待查', 'Unknown')), ('clear', t('不受影響', 'Unaffected'))])
    reach = control('reach', t('資料能從哪裡傳入？', 'What data can reach it?'), [
        ('external', t('含外部資料', 'External input')), ('internal', t('僅限內部', 'Internal only')), ('unknown', t('路徑待查', 'Unverified'))])
    patch = control('patch', t('修補進度', 'Remediation status'), [
        ('pending', t('尚未部署', 'Pending')), ('reported', t('回報已更新', 'Update reported')), ('verified', t('全數複驗通過', 'All verified'))])
    # The historical FIRST date comes from the connector exercise, never from the read-back time.
    source = next(line[7:] for line in (ROOT / 'verification/epss.txt').read_text().splitlines() if line.startswith('SOURCE '))
    row = json.loads(source)['response']['data'][0]
    catalog = json.loads((ROOT / 'verification/cisa-source.json').read_text())['catalog_version']
    output = (ROOT / 'verification/triage-readback.txt').read_text().splitlines()
    stored = json.loads(next(line for line in output if line.startswith('{')))
    if (row['cve'] != 'CVE-2021-44228' or stored['cve'] != row['cve'] or stored['kev'] is not True
            or stored['epss'] != float(row['epss']) or stored['percentile'] != float(row['percentile'])):
        raise ValueError('The lab read-back and the archived example disagree.')
    stamp = f"CISA KEV Yes ({t('目錄版本','catalog')} {catalog}) · FIRST EPSS {stored['epss']} ({row['date']})"
    return f'''<section id="triage-workbench">
    <h2>{t('用 KEV 與 EPSS 寫一份交接單', 'Build a handoff with KEV and EPSS')}</h2>
    <p>{t('先比較兩個虛構服務的起始資料，再試著更動一項條件。下方的判斷會跟著改變，原始情資保持不變。每次切換範例都會載入該服務的起始資料。','Compare the two fictional services, then change one condition. The action changes while the source evidence stays the same. Switching examples restores the starting conditions for that service.')}</p>
    <div class="triage" data-triage hidden>
      <div class="triage-source"><strong>CVE-2021-44228</strong><span>{stamp}</span></div>
      <div class="triage-inputs">
        <div class="triage-presets" role="group" aria-label="{t('載入範例','Load example')}">
          <button type="button" data-case="portal" aria-pressed="true">{t('客服入口', 'Support portal')}</button>
          <button type="button" data-case="report" aria-pressed="false">{t('內部報表','Internal reporting')}</button>
        </div>
        {component}{reach}{patch}
      </div>
      <div class="triage-note" aria-live="polite" aria-atomic="true">
        <span class="triage-label">{t('交接建議','Handoff')}</span>
        <strong data-verdict></strong>
        <p data-reason></p>
        <p data-check></p>
      </div>
      <div class="triage-tools">
        <button type="button" data-export="copy">{t('複製交接單','Copy handoff')}</button>
        <button type="button" data-export="file">{t('下載文字檔','Download text')}</button>
        <button type="button" data-reset>{t('還原範例','Reset example')}</button>
      </div>
      <div class="triage-status" role="status"></div>
      <textarea readonly hidden aria-label="{t('交接單全文','Full handoff')}" rows="8"></textarea>
    </div>
    <noscript><p>{t('啟用 JavaScript 可切換情境，或直接使用下方「虛構服務」表格與交接範例。','Enable JavaScript to change conditions or use the service comparison and handoff example below.')}</p></noscript>
    <p>{t('這份練習只在瀏覽器內運算。若元件確定不受影響，就不必填寫這筆漏洞的修補進度。申請結案前，仍要留下版本、範圍、查核時間與負責人。','The exercise runs in this browser. An unaffected component needs no patch status for this CVE. Record versions, scope, verification time and owner before requesting closure.')}</p>
    <details class="triage-proof"><summary>{t('用 Docker 複驗這筆資料','Verify the stored record in Docker')}</summary>
      <p>{t('在教學環境完成 CISA KEV 匯入及 FIRST EPSS 手動擴充後，下載','After the KEV import and manual EPSS enrichment, download the ')}<a href="../lab/triage-readback.py" download>{t('唯讀檢查程式','read-only check')}</a>{t('。把它放在 lab 目錄，從該目錄執行。',' into the lab directory and run this command there.')}</p>
      <div class="terminal"><div class="terminal-title">Docker Compose · Worker</div><pre><code>docker compose -f compose.yaml exec -T worker python &lt; triage-readback.py</code></pre></div>
      <div class="terminal" data-output data-kind="verified"><div class="terminal-title">{t('實際讀回的資料','Recorded read-back')}</div><pre><code>{{{{evidence:triage-readback.txt}}}}</code></pre></div>
      <p>{t('2026-12-29 是讀回日期。程式只查 OpenCTI 裡已存的欄位，沒有向 FIRST 重新取分。合成對照組的兩個空值代表沒有評分。若顯示 skipped，先確認是否已建立對照資料及帳號能否讀取。','December 29, 2026 is the read-back date. This query reads stored fields without refreshing FIRST data. Two null fields mean the synthetic control has no score. If skipped, check whether the fixture exists and the account can read it.')}</p>
    </details></section>'''
