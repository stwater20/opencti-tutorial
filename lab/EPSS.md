# FIRST EPSS 手動擴充實驗

這個實驗接續 CISA KEV 匯入，讓同一筆既有 CVE 補上 FIRST EPSS 機率與百分位。資料由官方 `opencti/connector-first-epss:7.261124.0` 經佇列與 Worker 寫回；驗收程式不直接寫入分數。API 不需要外部金鑰，但 OpenCTI Connector 仍需平台 Token。

## 前置與範圍

- 核心平台與 Worker 已啟動，版本為 `7.261124.0`；先完成 `compose.cisa.yaml` 的 CISA KEV 匯入。
- 範例採既有 `CVE-2021-44228`，僅讀取公開 CVE。另建 `CVE-2099-9999999` 作為明確標示的合成空資料反例，並不是已核發的 CVE。
- Compose 使用隔離 lab 的既有管理員 Token；本實驗沒有宣稱已完成 EPSS 最小權限服務帳號驗收。不要將此帳號策略直接搬到正式環境。
- `CONNECTOR_AUTO=false`、`CONNECTOR_MAX_TLP=TLP:CLEAR`。平台上的 Trigger filters 也必須為空：有篩選時，不能只看 auto=false 就以為沒有自動觸發。驗收會檢查這項條件。
- 固定映像版本不代表固定 EPSS 分數。FIRST 每日更新資料，讀者需以自己的來源日期與回應核對。

## 啟動、驗收、停止

在儲存庫根目錄執行。下列 context 是本機專用 Colima 環境；若使用其他 Docker 引擎，請換成自己已確認的本機 context。

```sh
docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml -f lab/compose.epss.yaml \
  up -d --no-deps connector-first-epss

docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T worker python < lab/epss-check.py
```

程式只選同名、同固定 STIX ID 且 KEV 旗標為 true 的既有 CVE。依序：下載 FIRST 回應、要求一次擴充、追蹤該請求回傳的 Work ID、查回分數；再做第二次手動擴充，確認 ID、原描述、作者、標記與 KEV 不變。Work 必須屬於同一 CVE、完成且無錯誤，正例還必須有來源命中訊息及實際資料處理，不能用 1/1 的空工作充當成功。

最後以合成 CVE 確認來源為空，查回的分數仍為 `null`。這與「分數是 0」不同，也不表示安全。

驗收使用 `EPSS_CVE` 可選另一筆已匯入 KEV、FIRST 有評分的真實 CVE；請刻意選擇，不要為了讓檢查通過而替換來源日期或分數。每次執行會新增三個手動工作，但既有正例與合成反例會沿用 ID。

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T -e EPSS_CVE=CVE-2021-44228 worker python < lab/epss-check.py

docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml -f lab/compose.epss.yaml \
  stop connector-first-epss
```

停止 Connector 保留資料與工作紀錄，也不會自動清除或刷新既有分數。

## 本次實際結果

2026-12-03 的 FIRST 回應為 `epss=0.999990000`、`percentile=1.000000000`、來源日期 `2026-12-03`。初次讀取平台時兩個 EPSS 欄位為空；官方 Connector 寫入後讀回 `0.99999` 與 `1`。這是 0–1 的原始值，畫面可能轉成百分比並四捨五入，不要把顯示的 100% 解讀為保證會遭利用。

正例每次工作為 4/4、零錯誤；相同 CVE internal ID 與 STIX ID、CISA 作者、KEV、描述及 TLP:CLEAR 保留。合成反例來源回傳 `data=[]`，工作 1/1、零錯誤且訊息為 `No information found`，兩個欄位仍為空。這個反例說明，工作完成與「有新增情資」不是同一件事。

- 初次 null → 分數的原始證據：[epss-initial.txt](../verification/epss-initial.txt)。
- 加上更嚴格 Work 所屬物件與來源作者核對後的重跑：[epss.txt](../verification/epss.txt)。
- 映像 digest、架構與官方來源雜湊：[epss-source.json](../verification/epss-source.json)。

## EPSS、KEV 與來源日期

EPSS 估計一項已公開 CVE 在未來 30 天遭實際利用的機率；percentile 是相對排序，並非另一個機率。CISA KEV 表示已知遭利用的收錄條件，CVSS 描述技術嚴重性；三者不能互換，也不能直接當成某家公司遭入侵的機率。還需核對資產、版本、暴露與補償控制。

本版 Connector 只寫入 score 與 percentile，沒有將 FIRST 回應的 `date`、模型版本或帶日期的來源引用寫回漏洞。驗收紀錄因此另外保留下載時間、來源日期、API 回應及雜湊；API 回應的 `version: "1.0"` 是 API 版本，不是 EPSS 模型版本。不要用平台修改時間代替來源評分日期，也不要將原本保留的 CISA 作者誤認為 EPSS 分數作者。

## 排錯

| 現象 | 核對方式 |
| --- | --- |
| 找不到 FIRST EPSS 選項 | 確認 Connector 已註冊、scope 為 vulnerability、物件為 Vulnerability；名稱需符合 CVE 格式。 |
| 工作完成但分數仍空 | 打開該次 Work 訊息；`No information found` 是來源無資料，不能改成 0。檢查 FIRST 的同一 CVE 回應。 |
| 原始值與截圖不同 | 先對齊來源日期，再區分 0–1 原始值、百分比與畫面四捨五入。每日變動不必然是匯入錯誤。 |
| 檢查回報來源在執行期間變更 | 不修改預期值湊答案；保留紀錄，等一次來源日期穩定後重新執行有界驗收。 |
| 看起來一直在自動執行 | 除 auto 外，檢查這個 Connector 的 Trigger filters；先停本 Connector，保留佇列與證據。 |
| 請求錯誤或限流 | 檢查 Work 與來源狀態，不把網路故障當成空資料；此版官方 client 對部分暫時錯誤有重試，但本實驗沒有演練所有 HTTP 錯誤。 |

本次沒有驗證每日排程、跨日更新、全部 CVE、最小權限服務帳號或正式環境容量。不要把兩次同日手動擴充稱為持續更新服務。

官方資料：[FIRST EPSS](https://www.first.org/epss/)、[FIRST API](https://api.first.org/epss/)、[固定版本 Connector](https://github.com/OpenCTI-Platform/connectors/tree/7.261124.0/internal-enrichment/first-epss)、[OpenCTI Enrichment](https://docs.opencti.io/latest/usage/enrichment/)。
