# Search Console 維護流程

本文件供網站維護者使用，不是 Google 收錄或排名保證。

## 先確認資源權限

開啟 [Google Search Console](https://search.google.com/search-console/)，選取包含
`https://octi-zh.sectools.tw/` 的已驗證資源。既有 `sectools.tw` Domain property
可以涵蓋此子網域；用頁面篩選將手冊與主站的資料分開。若無既有資源，可新增
`octi-zh.sectools.tw` 的 Domain property，依 Google 畫面提供的 TXT 記錄在 DNS
驗證；也可使用 `https://octi-zh.sectools.tw/` URL-prefix property，依可用方法驗證。
不要自行猜測驗證碼，也不要把 Google 帳號密碼或權杖放進儲存庫。

依據：[新增資源](https://support.google.com/webmasters/answer/34592)、
[擁有權驗證](https://support.google.com/webmasters/answer/9008080)。

## 提交與驗收 sitemap

1. 確認 [正式 sitemap](https://octi-zh.sectools.tw/sitemap.xml) 可公開讀取。
2. 在正確資源的 Sitemaps 報表填入該完整網址並提交；需適當的擁有者權限。
3. 記錄提交日期、讀取狀態、最近讀取時間與已發現網址數。提交成功不等於每頁已收錄。
4. 以 URL Inspection 分別查中文首頁、英文首頁及各一篇教學，核對索引狀態、
   Google 選用 canonical 與使用者宣告 canonical。必要時使用即時測試；即時可讀也不保證收錄。
5. 先處理 HTTP 錯誤、noindex、robots 或 canonical 問題，再決定是否要求重新建立索引。

本站在 HTML 提供互相指向的 zh-Hant/en hreflang，根目錄 robots.txt 也列出 sitemap。
沒有 Search Console 權限時，這些公開訊號仍可被爬蟲發現。

依據：[Sitemaps 報表](https://support.google.com/webmasters/answer/7451001)、
[多語系頁面](https://developers.google.com/search/docs/specialty/international/localized-versions)。

## 檢查分享預覽與圖片

1. 建置後執行 `python3 scripts/check-discovery.py`，檢查 canonical、分享圖的尺寸與替代文字、中英文頁面和 sitemap 中的圖片網址。
2. 新增章節時，在 `scripts/discovery.py` 挑選相符的截圖和兩個延伸練習。圖片來源以 `assets/screenshots/manifest.json` 為準。手冊的 sitemap 會從每頁實際展示的截圖產生圖片項目。
3. 用[複合式搜尋結果測試](https://search.google.com/test/rich-results)檢查發布後的章節。檢視日期時，分開核對頁面修改日、實測日期及上游情資日期，避免讀者把歷史快照誤當即時資料。

參考 Google 的[文章結構化資料](https://developers.google.com/search/docs/appearance/structured-data/article)、[網站名稱](https://developers.google.com/search/docs/appearance/site-names)和[圖片 Sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/image-sitemaps)說明。

## 用搜尋資料決定下一次更新

每次人工檢查選固定期間（例如最近 28 天），先依手冊子網域篩選，再分中文路徑與
`/en/` 比較曝光、點擊、CTR 與查詢字詞。新站沒有資料時記錄「尚無足夠資料」，
不要把無曝光直接判定為遭懲罰。對有曝光但需求未被回答的查詢，先補內容與清楚標題；
不要只堆關鍵字，也不要把不同語系或不同日期範圍混在一起下結論。

本流程不會自動提交資料、定期執行或新增追蹤程式；實際登入、資源驗證及提交狀態
須另以當次操作結果確認。
