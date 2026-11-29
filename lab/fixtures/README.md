# 第 16 章本機資料來源

`serve.py` 是從 `content/16-ingestion-workbench.html` 的完整 Python 程式區塊直接抽出，只有補上檔尾換行。它只使用 Python 標準函式庫。

## 重現素材伺服器驗證

在專案根目錄執行：

```sh
python3 lab/fixtures/check.py
```

檢查程式會先比對網頁與 `serve.py` 是否相同，再把相同程式複製到臨時目錄，將 HTTPServer 的監聽建構呼叫限定在 `127.0.0.1`、由作業系統分配的可用埠。所有請求只走 loopback，並停用環境代理設定。成功或失敗都會關閉它自己建立的子程序，離開時清除臨時檔案。原始 `serve.py` 的處理邏輯與預設啟動方式不受修改。

檢查項目包括 CSV 欄位與兩列資料、JSON 識別和值、RSS 格式與日期、文章回應、offset 各頁及錯誤輸入、未知路徑與路徑穿越拒絕，以及 CSV 修改後不重啟即可讀取。這個檢查不使用 Docker，也不修改既有平台資料。

## 配合第 16 章使用

請依第 16 章把 fixture 服務加入自己的隔離 Compose 設定後啟動。本次交付沒有修改 `lab/compose.yaml`、下載映像或建立網路。

`serve.py` 的預設監聽是 `0.0.0.0:8090`，用於章節中的容器網路；宿主機埠必須照教案限制為 `127.0.0.1:8090:8090`。不要把預設程式直接當成對外 HTTP 服務部署。若只想在宿主機驗證，使用上面的 `check.py`，不直接執行 `serve.py`。

程式啟動時會在自身目錄產生或覆寫 `sample.csv`、`sample.json`、`sample.xml`。修改過的練習輸入請先另存；RSS 發布日期也會在重新啟動時更新。`check.py` 只在臨時目錄產生樣本，不會留下或覆寫這裡的 sample 檔。

| 路徑 | 資料 |
| --- | --- |
| `/sample.csv` | domain、source_note，兩列教學資料 |
| `/sample.json` | items 陣列，兩筆帶來源 ID 的網域 |
| `/sample.xml` | 一篇 RSS 2.0 教學文章 |
| `/article.html` | 教學文章 HTML |
| `/api?offset=0` | login.example |
| `/api?offset=1` | mail.example |
| `/api?offset=2` | 空 items 陣列 |

RSS 的文章 URL 使用 `http://fixture:8090/article.html`，供相同 Docker 網路讀取。宿主瀏覽器應使用教案的 localhost 位址；本機檢查不會嘗試解析 `fixture`。

## 驗證界線

實際結果保存於 `verification/fixture.txt`。通過本機 HTTP 檢查不代表 OpenCTI Feed Verify、mapper、Worker、排程、草稿／正式知識寫入或 offset 狀態推進成功；這些仍需在平台另外驗收。
