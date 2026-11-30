#!/usr/bin/env python3
"""Build an auditable reading map from a dated official navigation inventory."""
from pathlib import Path
from html.parser import HTMLParser
from html import escape
from urllib.parse import unquote,urlsplit
import json
ROOT=Path(__file__).resolve().parents[1]
BASE='https://docs.opencti.io/latest/'
class References(HTMLParser):
    def __init__(self):super().__init__();self.section='';self.refs={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='section':self.section=a.get('id','')
        if tag=='a' and a.get('href','').startswith(BASE):
            path=unquote(urlsplit(a['href']).path.removeprefix('/latest/'))
            self.refs.setdefault(path,self.section)
def render():
    chapters=json.loads((ROOT/'content/chapters.json').read_text())
    inventory=json.loads((ROOT/'content/official-nav.json').read_text())
    refs=[]
    for c in chapters:
        if c['slug']=='20-official-map':continue
        p=References();p.feed((ROOT/'content'/f'{c["slug"]}.html').read_text());refs.append((c,p.refs))
    rows=[]
    for page in inventory['pages']:
        matches=[{'slug':c['slug'],'label':c['short'],'anchor':r[unquote(page['path'])]} for c,r in refs if unquote(page['path']) in r]
        if not matches:raise ValueError('Official page lacks an explicit chapter reference: '+page['path'])
        rows.append({**page,'chapters':matches,'verification':'未逐項實測；已驗證流程另列於第 13 章'})
    content='''<section id="coverage-scope"><h2>先說清楚，這份手冊教到哪裡。</h2><p>初版的 14 章是一條從部署到交付的核心學習路線，沒有逐項展開官方文件的每個功能。進階專章已補入前置、操作步驟、驗收與排錯，並把官方目錄逐頁對照，讓你能從功能名稱找到繁體中文說明與原始依據。</p><p>下表以 2026 年 11 月 29 日查閱的 <a href="https://docs.opencti.io/latest/">OpenCTI 官方文件目錄</a>為基準，共整理 159 個文件入口，包含使用功能、部署、管理、參考及開發。它是閱讀對照表，<strong>不是 159 項功能全部測試通過的宣告</strong>，也不是逐字翻譯官方全部內容。</p><div class="note"><strong>三種內容，請分開使用。</strong><p>核心章節提供可重現的實作；進階章節依官方文件整理操作、前提與驗收方法；參數、遷移和開發頁提供轉讀路線。只有<a href="13-verification.html">實測章</a>列出的流程及截圖可視為本機驗證證據。EE、AI、外部 Feed、叢集與特定企業整合沒有全部在本環境執行。</p></div><p>本機固定 OpenCTI 7.261124.0；進階教學依上述查閱日期的 latest 文件。遇到畫面不同，先核對版本、授權與帳號能力，再以相同版本的 release notes、schema 與官方文件確認。官方文件若仍未完成，也會在對應章節明示。</p></section>
<section id="coverage-how"><h2>帶著問題查表，比從頭背完選單有效。</h2><ol><li>先用下方篩選輸入功能名稱，例如「TAXII」、「組織」或「Playbook」。不使用 JavaScript 時，仍可直接閱讀完整分組清單。</li><li>點進本手冊對應段落，確認用途、前提與預期結果；英文功能名保留，方便對照介面。</li><li>要設定實際參數或查版本限制時，再開官方原文。完成一筆小規模測試，記下證據後才擴大範圍。</li></ol><div class="coverage-filter"><label for="coverage-filter">篩選官方功能與中文主題</label><input id="coverage-filter" type="search" placeholder="例如 草稿、TAXII、SSO、Playbook" autocomplete="off"><p id="coverage-status" role="status">159 個文件入口；下列連結可直接定位對應說明。</p></div><p><a href="../assets/coverage.json">下載本次對照清單</a>，核對官方網址、對應章節與查閱日期。</p></section>'''
    groups=[('deployment','部署與設定'),('usage','使用與分析'),('administration','平台管理'),('reference','技術參考'),('development','開發與延伸')]
    for group,title in groups:
        selected=[r for r in rows if r['path'].startswith(group+'/')]
        content+=f'<section id="coverage-{group}" class="coverage-group"><h2>{title}</h2><p>共 {len(selected)} 個文件入口。中文連結直達相關章節段落；官方原文保留完整設定與版本說明。</p><div class="table-scroll"><table class="coverage-table"><thead><tr><th>主題與官方原文</th><th>本手冊閱讀位置</th></tr></thead><tbody>'
        for r in selected:
            links=''.join(f'<a href="{c["slug"]}.html'+('#'+c['anchor'] if c['anchor'] else '')+f'">{escape(c["label"])}</a>' for c in r['chapters'])
            content+=f'<tr data-coverage-row><td><strong>{escape(r["zh"])}</strong><a href="{BASE+escape(r["path"],quote=True)}">{escape(r["title"])}</a></td><td>{links}</td></tr>'
        content+='</tbody></table></div></section>'
    content+='''<section id="coverage-primary-sources"><h2>官方手冊之外，還有三條值得接上的閱讀線。</h2><p>不同來源回答不同問題。把格式、分享規則與攻擊行為分開查，才能知道自己引用的資料究竟能支持哪一種結論。</p><div class="table-scroll"><table><thead><tr><th>你的問題</th><th>第一手來源</th><th>如何帶回練習</th></tr></thead><tbody><tr><td>物件與關係應怎麼表達？</td><td><a href="https://docs.oasis-open.org/cti/stix/v2.1/os/stix-v2.1-os.html">OASIS STIX 2.1 正式規格</a></td><td>核對報告、惡意程式與關係欄位，再比對第 4 章的平台資料模型。</td></tr><tr><td>這份資料可以分享給誰？</td><td><a href="https://www.first.org/tlp/">FIRST TLP 定義</a></td><td>釐清分享範圍，再用第 9、18 章的帳號與標記限制驗收。</td></tr><tr><td>如何取得與使用 ATT&amp;CK 資料？</td><td><a href="https://attack.mitre.org/resources/attack-data-and-tools/">MITRE ATT&amp;CK Data &amp; Tools</a></td><td>記錄資料版本，抽查技術與來源，依第 7 章區分事件證據與技術背景。</td></tr></tbody></table></div><p>閱讀技術資料後，也需要一個能回到實務問題的入口。到 <a href="https://sectools.tw/tools?utm_source=opencti-tutorial&amp;utm_medium=referral&amp;utm_campaign=opencti-handbook&amp;utm_content=official-map">SecTools.tw 繼續探索資安文章與工具</a>，挑一個你正在面對的問題，再把這份手冊當作整理知識與驗證工具的工作筆記。</p></section>'''
    (ROOT/'content/20-official-map.html').write_text(content+'\n')
    (ROOT/'assets/coverage.json').write_text(json.dumps({'checked_on':inventory['checked_on'],'source':BASE,'scope':'Official navigation entries, not exhaustive parameter coverage or proof of execution','total':len(rows),'pages':rows},ensure_ascii=False,indent=2)+'\n')
    return len(rows)
if __name__=='__main__':print(f'Built reading map for {render()} official documentation entries')
