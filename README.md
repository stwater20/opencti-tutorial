# OpenCTI 實戰手冊 · Hands-on Handbook

由 [SecTools.tw](https://sectools.tw/?utm_source=opencti-tutorial&utm_medium=referral&utm_campaign=opencti-handbook&utm_content=readme) 維護的繁體中文原創教學網站，提供完整英文版。

**正式網站：[octi-zh.sectools.tw](https://octi-zh.sectools.tw/)**

**English edition: [OpenCTI Hands-on Handbook](https://octi-zh.sectools.tw/en/)** · Original code: [MIT](LICENSE) · Original prose: [CC BY 4.0](CONTENT-LICENSE.md) · [Scope and third-party exclusions](LICENSING.md)

**重現實測結果 · [Version-locked lab](lab/reproduce/README.md)**

從空白資料卷建立第 5 章的虛構案例，驗證 STIX 匯入及匯出。固定八個核心服務與一個選用 MITRE 映像的摘要。使用本機新產生的密鑰，與一般教學環境分開。詳見[手冊第 2 章](https://octi-zh.sectools.tw/chapters/02-docker.html#docker-reproduce)與[實測證據](verification/reproduce.txt)。

```sh
git clone --branch v1.17.0 --depth 1 https://github.com/stwater20/opencti-tutorial.git opencti-replay
cd opencti-replay
python3 lab/reproduce/run.py verify
```

若要重現第 24 章真實公開情資，再執行 `python3 lab/reproduce/run.py ics`。完畢用 `python3 lab/reproduce/run.py stop` 停止，保留設定與資料。

**一鍵啟動本機實驗：** 安裝並啟動 Docker、Compose v2 與 Python 3 後，在本專案根目錄執行 `bash lab/start.sh`。腳本會保留既有密鑰、啟動核心服務並驗證登入；`bash lab/stop.sh` 停止核心服務而不刪除資料。[完整一鍵部署教學](https://octi-zh.sectools.tw/chapters/02-docker.html#docker-quickstart)說明資源需求、專用 context 與排錯。這不是公網多人服務的部署模板。

以完整可閱讀的章節，串起情資觀念、Docker 部署、資料模型、分析、Connector、GraphQL、安全、維運及驗證。網站採淺藍玻璃視覺，正文保留清楚對比，實驗紀錄使用可搜尋的 terminal 文字。

## 內容與版本

目前 27 篇教學、功能導讀與實測紀錄，包含可下載的 Compose、STIX fixture 與 Python 驗證程式。手冊版本以根目錄 `VERSION` 為準；每頁顯示手冊版本、OpenCTI 版本及日期，更新紀錄位於[版本與實測頁](https://octi-zh.sectools.tw/chapters/13-verification.html#release-history)。Git tags 保留各階段版本。

本機實測 OpenCTI：`7.261124.0`。已驗證：

- Docker 服務啟動與健康狀態。
- HTTP 首頁、管理員密碼認證與 Cookie session。
- GraphQL／PyCTI 寫入、查回、關係方向與報告重跑識別。
- 新 STIX 匯入工作經 Connector／Worker 寫入資料。
- 匯出 Connector 完成新工作，從 S3 下載並驗證 STIX。
- 移除重建容器後，以只讀方式確認資料持久化。
- 獨立 Elasticsearch 教學索引的 Snapshot／Restore 與內容比對。
- 全域搜尋、單網域 Investigation、報告 List Widget、RFI 與兩項任務的建立和重新載入。
- CSV／JSON Mapper API 轉換，以及 CSV 草稿隔離、核准完成與主區查回；UI 另確認設定保存與草稿完成畫面。

- 表單草稿隔離與核准、合併引用轉移、單次推論、排除清單的正反驗證。
- 手動 Coverage 資料模型、停用 Custom View 配置匯出入與私人儲存篩選重載；未宣稱真實防禦成效。

- CISA KEV 1,808 筆來源 CVE 集合與旗標、三筆欄位及關係抽查、同版目錄重啟。
- MITRE Enterprise ATT&CK 19.1 的 709 個未撤回技術識別碼及名稱（含 12 個 deprecated），以及 PowerShell 來源關係。
- 私人雙來源 Number／List 工作台；Dashboard 配置匯出入、匿名公開條件與停用。
- 表單能力隔離、強制草稿，以及 Observed Data／Sighting 的同識別碼與時間窗計數。

目前三十八張實際 UI 截圖存於 `assets/screenshots/`，manifest 記錄版本、擷取日期與 SHA-256；手機可切換原始尺寸。官方功能對照表將 2026-11-29 官方目錄的 159 個文件入口連到本站段落，這是閱讀對照，並非所有功能、參數或企業版功能皆已實測。

原始紀錄在 `verification/`，執行方式見 [lab/README.md](lab/README.md)。本實驗採 `localhost:18080`；不要把它和教學網站網址混淆。正式反向代理、SSO、高可用、跨版本升級、完整權限矩陣及整套災難復原並未宣稱實測。

## 真實公開情資

v1.17.0 新增[七種情資來源比較](https://octi-zh.sectools.tw/chapters/21-open-source-intelligence.html#source-picker)，可依問題選擇 CISA KEV、FIRST EPSS、MITRE ATT&CK 的三個領域、CAPEC 或 Google DNS，並排比較接入條件、驗收與排錯。選擇只留在目前分頁。

跟著 [ATT&CK Mobile 實作](https://octi-zh.sectools.tw/chapters/26-mobile-attack.html)或[英文版](https://octi-zh.sectools.tw/en/chapters/26-mobile-attack.html)在一般教學環境匯入 19.1。另有[四道互動題](https://octi-zh.sectools.tw/chapters/26-mobile-attack.html#mobile-practice)，使用實測紀錄，無須連線到自己的 OpenCTI。[Docker 操作與驗收範圍](lab/README.md#mobile-attack-191)包含[首次讀回](verification/mobile.txt)和[重啟後讀回](verification/mobile-recheck.txt)。本章的選用 Compose 與第 2 章的隔離重現工具各自運作。

v1.16.0 新增[漏洞研判與交接實作](https://octi-zh.sectools.tw/chapters/25-vulnerability-triage.html)和[英文版](https://octi-zh.sectools.tw/en/chapters/25-vulnerability-triage.html)。練習中的客服入口、報表服務及處置建議都是教學情境。選擇與交接單僅在瀏覽器內處理，沒有送往 OpenCTI 或其他服務。

完成 KEV 匯入及 [FIRST EPSS 手動擴充](lab/EPSS.md)後，可在儲存庫根目錄執行下列唯讀檢查。先確認目前 Docker context 指向自己的教學環境。

```sh
docker compose -f lab/compose.yaml exec -T worker python < lab/triage-readback.py
```

[實測輸出](verification/triage-readback.txt)記錄 2026-12-29 讀回的儲存值。FIRST 來源日期為 2026-12-03，若重新向 FIRST 查詢，分數可能不同。若未建立合成對照組，程式會標示略過。此步驟不發出擴充請求。

新增 [公開情資串接章](https://octi-zh.sectools.tw/chapters/21-open-source-intelligence.html)，用官方 Connector 匯入 CISA KEV 與固定版 Enterprise ATT&CK。Compose 分別在 `lab/compose.cisa.yaml`、`lab/compose.mitre.yaml`；檢查來源版本、工作完成與實體關係讀回，另提供私人工作台。這部分使用真實公開資料，與虛構功能測試分開。沒有宣稱所有 IOC 服務、需 API Key 來源或跨平台 MISP 都已串接。

v1.10.0 再加入官方 ICS ATT&CK 19.1 與 CAPEC 3.9，Compose 在 `lab/compose.mitre-expanded.yaml`。完整核對 109／559 個未撤回攻擊模式及同批次重播識別碼，演練 CAPEC 404 後復原，並建立使用既有 Stuxnet → T0836 關係的來源分析報告。驗收程式 `lab/mitre-expanded-check.py` 與原始紀錄 `verification/mitre-expanded.txt` 保留失敗反例與範圍限制；固定快照不代表已測長期排程或未來來源更新。

v1.13.0 加入 [STIX 2.1](https://octi-zh.sectools.tw/chapters/23-stix.html)、[MITRE ATT&CK®](https://octi-zh.sectools.tw/chapters/24-mitre-attack.html) 兩篇實作與[首頁互動關係圖](https://octi-zh.sectools.tw/#stix-attack)。[Docker 複驗紀錄](verification/stix-attack.txt)分開標示全新 STIX 工作與既有 ICS 資料的讀回驗證。

## 首頁與導覽

v1.16.0 的站內搜尋會列出相符段落及上下文。按 `/` 開啟搜尋，可用上下鍵選擇，再按 Enter 前往目標。新章節沿用既有的章節識別碼規則，讀者保留過去的閱讀進度。頁尾小額贊助連結依語言前往 [SecTools.tw](https://sectools.tw/support) 或[英文贊助頁](https://sectools.tw/en/support)。

v1.15.1 的[繁中首頁](https://octi-zh.sectools.tw/)與[英文首頁](https://octi-zh.sectools.tw/en/)共用 [OpenCTI 實測截圖](assets/screenshots/opencti-graph.jpg)。[SVG](content/hero-network.svg) 和 [CSS](assets/hero.css) 沿著已確認的 `uses` 關係標示方向。點開圖片可檢視原始截圖，再到[報告總覽](https://octi-zh.sectools.tw/#real-screenshots)核對網域沒有連線的原因。動畫可以手動暫停，捲出畫面時也會暫停。若讀者設定減少動態效果或停用 JavaScript，則顯示靜態截圖。

v1.12.2 將 GitHub 連結與 Buy Me a Coffee 集中在雙語頁尾，手機導覽精簡成一列，放大字體時可自動換行。

v1.12.1 修正手機導覽列、窄螢幕英文遊戲標題與語言切換擠壓，以及放大文字後的章節目錄位置。已透過原生 Chrome 響應式預覽檢查，範圍見 [verification/mobile-nav.txt](verification/mobile-nav.txt)。

v1.12.0 新增獨立的 [情資森林 Intel Grove](https://octi-zh.sectools.tw/play/) 與[英文版](https://octi-zh.sectools.tw/en/play/)。原創 Canvas 橫向冒險包含跳躍、脈衝攻擊、升級、三座 OpenCTI 觀測站及雜訊核心；學習 Observable、依 DNS 證據建立關係及 TLP 分享範圍。提供鍵盤、觸控、免受傷模式、可閱讀的調查手記與本機存檔。遊戲不連線至 OpenCTI，不把遊戲 XP 當成情資 Confidence，也不改動手冊成就。

遊戲進度使用獨立 key `sectools.opencti.intel-grove.v1`；中英文讀取相同存檔，多分頁不即時同步。`node scripts/check-intel-grove.cjs` 驗證物理、任務條件、存檔及完整通關；`node scripts/check-intel-grove-ui.cjs` 使用模擬 DOM 驗證輸入、焦點、對話框與儲存故障。原創畫布已渲染檢視，封面 `assets/intel-grove-cover.png` 是遊戲插畫，**不是瀏覽器截圖**。本次電腦鎖定、瀏覽器工具不可用，未完成真實桌機／手機及音效驗收。完整範圍見 [verification/intel-grove.txt](verification/intel-grove.txt)。遊戲只需既有靜態網站託管，不需要 Docker 或新增 npm 依賴。

v1.11.0 新增 [Google DNS／FIRST EPSS 情資擴充](https://octi-zh.sectools.tw/chapters/22-enrichment.html)：兩個不需外部 API Key 的官方 Connector，完成手動工作、來源查核、重播及空結果反例。DNS 另驗證四項能力的專用帳號、TLP 可見範圍、信心上限與撤銷；EPSS 沿用既有 CISA 漏洞，保留評分日期與原欄位。新增一張原始 UI 截圖，清楚標示來源日期沒有被 Connector 寫回等限制。執行與清理見 [DNS](lab/ENRICHMENT.md)、[EPSS](lab/EPSS.md) 及 [服務帳號](lab/ENRICHMENT-ACCESS.md)。

## 學習成就

v1.10.0 首頁新增「第一次部署、串接情資、分析調查」三條目標路線。每條五章，依既有已讀紀錄推薦下一章；重疊章節共用進度，中英文與跨分頁同步。閱讀順序使用原生可收合區塊，沒有 JavaScript 仍可開啟章節。路線不會把閱讀紀錄當成實作完成或能力認證。檢查：`node scripts/check-learning-paths.cjs`。

首頁「我的成就」提供 1／5／10 章閱讀里程碑及三項實作自評徽章。每章末可手動標記已讀或撤銷；Docker 部署、公開情資來源及綜合實作章另有自評勾選。徽章不代表平台驗證或能力認證。

學習紀錄只使用目前來源的 `localStorage`（`sectools.opencti.learning.v1`），不需帳號、不會上傳或跨裝置同步。清除網站資料會清除進度；「重設學習進度」只刪除此 key。儲存受限時以頁面暫存並顯示提醒。純狀態檢查：`node scripts/check-achievements.cjs`。

`node scripts/check-achievements-browser.cjs` 以 Node VM 和模擬 DOM／儲存環境驗證跨分頁操作意圖、重載、故障及重設隔離。v1.7.0 發布時程式測試與靜態設計審查已通過，但當時瀏覽器工具不可用，未完成真實桌機／手機畫面、鍵盤與原生對話框驗收；後續驗收紀錄見下方，不能將 VM 檢查視為實際瀏覽器測試。

v1.8.0 加入首頁章節進度清單（全部／未讀／已讀）、側欄及目錄已讀標記、JSON 備份下載與確認後合併。匯入上限 64 KiB，格式與版本不符時不寫入；未知項目列出略過數量。確認時重新讀取現有紀錄，合併只新增完成項目，不用備份的未讀狀態撤銷目前進度。檔案只在瀏覽器處理，不會上傳。備份格式檢查：`node scripts/check-learning-backup.cjs`。

2026-12-02 已補做真實瀏覽器驗收：桌機 1280×720、手機 390×844；完成已讀重載、跨分頁同步、下載後重新選檔、取消／合併／重複匯入、篩選及重設。過程與範圍見 [verification/learning-ui.txt](verification/learning-ui.txt)。儲存故障、錯誤格式等反例另由 Node VM 測試覆蓋，不宣稱已測所有瀏覽器或裝置。

## 編輯與建置

v1.8.0 在全站右上角加入GitHub 連結，另開本手冊儲存庫，由讀者自行加星。手機使用雙列導覽，保留搜尋、SecTools.tw 與目錄；新增驗收 320px 窄螢幕。CSS 與 JavaScript 加上手冊版本參數，避免改版後沿用舊資源快取。

網站是純靜態 HTML/CSS/JavaScript，建置只需 Python 標準庫，無 npm 套件或外部字型依賴。

v1.9.0 起提供完整英文版於 [`/en/`](https://octi-zh.sectools.tw/en/)。中文來源位於 `content/`，英文全文位於 `content/en/`；兩者保留相同章節 slug、區段 ID 與實測證據。更新教學時需同步兩種語言，英文頁面不是摘要或即時第三方翻譯。英文保留可執行指令、原始終端機輸出及固定實驗資料名稱；非執行圖解與工作單另作英文翻譯。

`scripts/build_en.py` 產生英文頁面與搜尋索引；`scripts/english_ui.py` 翻譯共用介面，`scripts/i18n-js.json` 在建置時產生英文互動程式。請修改來源後重建，不直接修改 `en/` 的產出。兩種語言使用相同瀏覽器進度 key 與備份格式，切換語言不重設成就；沒有語言追蹤 Cookie 或自動轉址。

雙語檢查：`python3 scripts/check-bilingual.py`，涵蓋完整章節結構、31 組語言對照、canonical／hreflang、62 個 sitemap 頁面與英文控制文字。`python3 scripts/check.py` 會檢查兩種語言的連結、錨點、版本及截圖雜湊。策劃署名僅放在頁尾，不作為 OpenCTI 官方作者或背書。

`node scripts/check-language-progress.cjs` 驗證兩種語言共用進度及備份互通。英文官方對照下載位於 `en/assets/coverage.json`，由相同 159 項來源與 `scripts/english-coverage.json` 產生。2026-12-02 的實際桌面／手機、語言切換、搜尋、截圖、備份與政策頁驗收見 [verification/bilingual-ui.txt](verification/bilingual-ui.txt)；翻譯不算新的 Docker 實測。

```sh
python3 scripts/build.py
python3 scripts/check.py
node --check assets/app.js
node scripts/check-section-search.cjs
node scripts/check-triage.cjs
node scripts/check-source-picker.cjs
node scripts/check-mobile-lab.cjs
python3 scripts/check-mobile-readback.py
python3 scripts/check-discovery.py
python3 scripts/check-reproduce.py
# 先暫存要發布的公開檔案，然後檢查整份 Git 暫存區
python3 scripts/check-release-secrets.py || exit 1
# 僅預覽已檢查的 Git 暫存內容，避免提供工作目錄中的 .env
preview_dir="$(mktemp -d)" || exit 1
git checkout-index --all --prefix="$preview_dir/" || exit 1
python3 -m http.server 4173 --bind 127.0.0.1 --directory "$preview_dir"
```

開啟 `http://127.0.0.1:4173/`，修改後重新建置、暫存、檢查並匯出到新的預覽目錄。發布檢查會掃描 Git 暫存內容中的本機實驗密鑰與常見敏感檔案，不涵蓋舊提交、圖片畫面或經過轉換的密鑰。不要將工作目錄、私有設定檔或資料卷打包上傳。

- `content/chapters.json`：章節順序、標題、SEO 說明。
- `content/*.html`：文章來源。不要直接改 `chapters/` 的生成頁。
- `assets/glass.css`：淺色玻璃主題，疊加於基礎樣式。
- `assets/app.js`：全站搜尋、手機目錄、進度、圖譜與複製。
- `scripts/build.py`：產生首頁、章節、搜尋索引、canonical、JSON-LD、sitemap 與 robots。
- `content/official-nav.json` 與 `scripts/coverage.py`：固定查閱日期的官方目錄及對應章節生成器，缺少引用會讓建置失敗。
- `scripts/check.py`：檢查連結、錨點、ID、metadata、版本、頁尾與機密值外洩。
- `verification/`：公開的去識別化測試紀錄，不能放憑證。

每次發布需更新 `VERSION` 與更新紀錄，執行建置、檢查，完成適當的桌面與手機驗證，再提交推送。GitHub Pages 使用 `main / (root)`；保留根目錄 `CNAME`，Cloudflare 自訂網域為 `octi-zh.sectools.tw`。

## 導流與 SEO

搜尋收錄與成效維護見 [SEARCH-CONSOLE.md](SEARCH-CONSOLE.md)，包含正確資源選擇、sitemap 提交、雙語網址檢查及查詢字詞觀察。實際提交需要網站擁有者的 Search Console 存取權；本指南不是已提交或已收錄的證明。

頂部導覽、側欄、文章延伸閱讀、結尾主按鈕與維護宣言均導向 SecTools.tw，各入口以 `utm_content` 區分。共用參數為：

```text
utm_source=opencti-tutorial
utm_medium=referral
utm_campaign=opencti-handbook
```

UTM 只提供歸因標記；由 sectools.tw 的分析系統接收。本站沒有新增追蹤程式或 Cookie。首頁主題為「OpenCTI 繁體中文教學｜Docker 部署、STIX 2.1 與 MITRE ATT&CK®」。各章從截圖清單挑選對應主題的分享預覽，圖片 Sitemap 僅列該頁實際展示的教學截圖。依 [Google 標題指南](https://developers.google.com/search/docs/appearance/title-link)與[摘要指南](https://developers.google.com/search/docs/appearance/snippet)保持獨特、精簡且符合正文，不承諾收錄時間或排名。SEO 包含繁中語系、各頁獨立 title/description、canonical、Open Graph、TechArticle／Breadcrumb JSON-LD、sitemap 與原生可索引文章內容。

## 編寫與維護原則

以自然流暢的臺灣繁體中文回答讀者的具體問題，重要英文術語保留對照。每個實作說明操作、預期結果與排錯，區分教學示意、本機實測和正式環境指引；不要把一個元件通過驗證寫成整套系統完成災難復原。

每頁提供維護宣言與官方入口：[OpenCTI 官方網站](https://filigran.io/products/opencti)、[官方文件](https://docs.opencti.io/)、[官方 GitHub](https://github.com/OpenCTI-Platform/opencti)。

本網站是獨立教學資源，非 OpenCTI 或 Filigran 官方網站。相關商標屬各自權利人。

## 授權與網站政策

原創網站程式與可執行範例採 [MIT License](LICENSE)；原創文章、英文翻譯、圖說與原創解說圖採 [CC BY 4.0](CONTENT-LICENSE.md)，允許依條款商用，須適當署名、連結來源與授權，並標示改作。兩者適用範圍見 [LICENSING.md](LICENSING.md)。OpenCTI 軟體、第三方介面元素與商標、來源情資、引用內容及重現證據不由本站重新授權。

[隱私權政策](https://octi-zh.sectools.tw/privacy.html)與[使用／授權聲明](https://octi-zh.sectools.tw/terms.html)亦有英文版本。網站程式不會上傳學習進度或備份、不內建廣告追蹤；GitHub Pages／Cloudflare 仍可能處理連線日誌或使用安全防護 Cookies，不能把本機儲存誤解為所有供應商完全不蒐集資料。
