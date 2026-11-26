# OpenCTI 繁體中文實戰手冊

以繁體中文原創教學，陪讀者從威脅情資觀念走向 OpenCTI 建置、分析與維運。網站的重要目標是讓對資安有興趣的讀者繼續探索 [SecTools.tw](https://sectools.tw/)。

## 首發版本

目前完成一頁可獨立閱讀的導讀：情資觀念、OpenCTI 介紹、互動關係圖、核心名詞、分析練習、八階段學習路線、常見問題與官方來源。後續實作章節明確標示為規劃中；沒有宣稱已完成 Docker 實測。

功能包含頁內搜尋、手機目錄、章節定位、閱讀進度、互動物件說明、FAQ、鍵盤操作與列印樣式。核心文章不依賴 JavaScript 才能閱讀，沒有外部字型或套件依賴。

## GitHub Pages 發布

1. 開啟 [儲存庫 Pages 設定](https://github.com/stwater20/opencti-tutorial/settings/pages)。
2. 在 **Build and deployment → Source** 選擇 **Deploy from a branch**。
3. 分支選 **main**，資料夾選 **/ (root)**，按 **Save**。
4. 等候 GitHub 部署完成，以設定頁顯示的網址為準。預期預設網址為 `https://stwater20.github.io/opencti-tutorial/`。

所有資源使用相對路徑，可同時支援 GitHub 專案子路徑與自訂網域。根目錄的 `.nojekyll` 讓靜態檔案直接發布，不需要 npm、建置流程或 Docker。

來源：[GitHub Pages 發布來源設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。

## Cloudflare 與自訂網域

自訂網域由站主設定。本次沒有預設網域，也沒有新增 `CNAME`，避免覆蓋既有設定。

請依 [GitHub 自訂網域文件](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site)完成 Pages 自訂網域與 Cloudflare DNS 設定。網域確定後，後續工作會補上正式 canonical URL、sitemap、robots 與社群分享中繼資料。

注意：GitHub Pages 承載的是教學網站。OpenCTI 平台及其後端相依服務須另外部署。

## SecTools.tw 導流

四個固定入口：頂部導覽、桌面側欄、文章中段與結尾主按鈕。

全部連結使用：

- `utm_source=opencti-tutorial`
- `utm_medium=referral`
- `utm_campaign=opencti-handbook`
- `utm_content=header|sidebar|article|footer`

UTM 是流量歸因標記，不會自行產生分析報表。需由 sectools.tw 的分析系統接收與呈現。本網站目前未加入追蹤程式或 Cookie。

## 本機預覽

```sh
python3 -m http.server 4173 --bind 127.0.0.1
```

開啟 `http://127.0.0.1:4173/`，修改後重新整理即可。

## 後續編寫原則

- 自然流暢的臺灣繁體中文，第一次出現的關鍵術語保留英文對照。
- 從讀者的問題出發，解釋原因、操作、預期結果與排錯方法。
- 保留官方來源，部署範例固定版本，標明驗證日期與環境。
- 明確區分教學假資料、已確認事實、分析假設與未實測內容。
- 優先交付完整可用的章節；不以空白頁或無作用的按鈕充數。
- 延伸閱讀自然導向 SecTools.tw，保留各入口的 UTM 區別。

後續章節：Docker 環境建置、第一次整理情資、Connector 與資料匯入、分析與調查工作流、API 與自動化、安全設定與日常維運、完整案例與疑難排解。

本網站為獨立教學資源，非 OpenCTI 或 Filigran 官方網站。
