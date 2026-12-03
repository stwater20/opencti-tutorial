# 手動 DNS Enrichment 實驗

先完成 `bash lab/start.sh`。本實驗使用與平台同版的官方 `opencti/connector-google-dns:7.261124.0`，不需要 Google API Key；查詢時會把網域名稱送至 Google Public DNS。只使用獲准公開查詢的網域，不送內部主機名、客戶資料或非公開事件線索。

## 啟動與驗收

在儲存庫根目錄執行。以下使用本機專用 context；其他本機 Docker 環境可移除 `--context colima-opencti-tutorial`。

```sh
docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml -f lab/compose.enrichment.yaml \
  up -d --no-deps connector-google-dns

docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml exec -T worker python < lab/enrichment-check.py
```

腳本會建立或沿用公開的 `example.com` Observable，確認 Connector 已註冊、只有 Domain-Name scope、`auto=false` 且沒有 Trigger filters。它只手動要求指定物件的擴充，並以回傳的新 Work ID 驗收；不以歷史成功工作代替本輪結果。另以 IPv4-Addr 類型檢查這個 Connector 不會出現在不適用的選單。

腳本的 DNS 比對是另外發出的即時 HTTPS 查詢，不是擷取 Connector 的原始流量。每種紀錄保存時間、DNS Status、答案、TTL 與原始回應雜湊；比對轉換後的值、關係方向、標記與唯一 internal ID。最終腳本在首次要求前、重跑前、重跑後各查一次，比較三次觀察的答案集合；這不是持續監測整段期間。來源答案改變時，應保留紀錄並重新查明，不能改預期數量湊成通過。

同答案重跑會送出另一個新 Work，再比對原本六組目標與關係 ID，以及該網域全部向外關係的 ID 集合。每輪 Work 計數也必須符合這個小型樣本的「每筆答案一個目標加一條關係」，避免只靠歷史物件掩蓋本輪部分寫入。此檢查證明本次對應記錄沒有多建一筆；不是任何來源更新、過期刪除或所有情資的全庫去重保證。

最後建立隨機的 `sectools-dns-….invalid`，確認五種即時查詢皆為 NXDOMAIN，再要求一次手動擴充。實測結果是 Work complete、1／1、零錯誤，但沒有新增 DNS 關係。這只表示本次沒有取得答案，不能推論網域安全、惡意，或 Connector 能正確區分所有 DNS 故障。

## 實際結果與資料語意

2026-12-03 的 `example.com`：兩筆 NS、兩筆 A、兩筆 TXT，共六個目標物件與六條關係；兩輪 Work 皆 12／12。CNAME 沒有答案；MX 回傳 `0 .`（Null MX），Connector 轉換後不建立郵件伺服器物件。此次沒有實測非空 CNAME／MX 映射或 AAAA；這版 Connector 本身不查 AAAA。

- NS、CNAME、MX 皆寫成 `resolves-to`，描述分別為 `name-server`、`cname`、`mx`；A 也是 `resolves-to`，描述為空。NS／MX 的目標不是主機 A 紀錄，不應混算成主機解析位址。
- TXT 變成 Text Observable，以 `related-to` 連回網域，關係描述為 `TXT`。
- 官方程式使用舊的 `TLP_WHITE` 識別碼；本機讀回顯示 `TLP:CLEAR`。
- 關係 confidence 在來源程式寫死為 100。它不是信譽分數，不代表 100% 惡意，也不是來源品質的獨立評分。
- 本次關係的 `createdBy` 是空值、External references 是空清單。Connector 沒有把本次查詢時間與 TTL 寫成可直接追溯的 DNS 證據；要將結果交付他人，應另留本次查核紀錄，而不是假定欄位已完整保存。

`verification/enrichment.txt` 保留成功紀錄，`enrichment-summary.json` 是其 SUMMARY 的結構化副本；`enrichment-environment.json` 記錄映像 digest 與固定來源檔案雜湊。`enrichment-initial.txt` 保留初次驗收程式誤將 `event_source_id`（STIX ID）當成內部 UUID 的失敗；正式腳本改查 `eventSource.id`，並重新執行完整實驗。

後續專用服務帳號實驗使用 `example.net`，原始紀錄為 `verification/enrichment-service.txt`。檔內保留兩次完整執行；最後一次於 UTC 15:34:33–15:34:43 完成上述加強驗收，副本為 `enrichment-service-summary.json`。同樣六組記錄、兩輪各 12／12，但六條關係的 confidence 皆為 50，反映該帳號的信心水準上限；沒有沿用前面管理員寫入的 100。這是指定能力組合的實測，不能稱為所有 Connector 的最小權限證明。

## 排錯與停止

| 現象 | 核對方式 |
| --- | --- |
| 手動擴充選單沒有 Connector | 查看容器日誌、註冊狀態、Domain-Name scope、使用者能力與物件可見性；IPv4 物件不在本練習 scope。 |
| 新 Work 一直 wait／progress | 查指定 Work ID、Connector 與 Worker 日誌、Google DNS HTTPS 可達性；驗收腳本 360 秒後退出，不能用舊工作掩蓋。 |
| complete 但只有 1／1 | 可能只有完成訊號。另查 DNS Status、Answer 與新關係；不要把 1 當作一筆新情資。 |
| 本次讀到的位址與文章不同 | DNS 是即時資料，先比較自己的查詢時間與答案；不能硬填文章中的舊 IP。 |
| TXT 或 NS 被誤認為 A 位址 | 同時核對目標型別與關係 description，不能只用 resolves-to 判定所有語意。 |

固定版 `google_client/client.py` 沒有檢查 HTTP 狀態與 DNS Status，也沒有設定 HTTP timeout；這些是上游實作限制。本腳本另外檢查 HTTP 200、Status 0／3 和逾時，但不能替 Connector 修復所有網路故障。沒有演練 SERVFAIL、限流、HTTP 500、長時間斷線或持續多日排程。

```sh
docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml -f lab/compose.enrichment.yaml \
  stop connector-google-dns
```

停止只停止本次 Connector，保留已匯入的資料。不要使用 `down -v`，也不要為了排錯重新產生 `.env`。

## 官方來源

- [同版本 Connector 原始碼](https://github.com/OpenCTI-Platform/connectors/tree/7.261124.0/internal-enrichment/google-dns)
- [OpenCTI Enrichment 操作說明](https://docs.opencti.io/latest/usage/enrichment/)
- [Google DNS JSON API](https://developers.google.com/speed/public-dns/docs/doh/json)
- [IANA 範例網域](https://www.iana.org/help/example-domains)

此實驗以實測固定版本為準；官方 latest 文件可能描述較新的行為。原創教學由 [SecTools.tw](https://sectools.tw/) 維護，平台與上游服務各自保有其權利。
