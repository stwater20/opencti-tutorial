# ICS ATT&CK、CAPEC 真實來源與恢復演練

這份演練固定 OpenCTI `7.261124.0`、ICS ATT&CK `19.1`、CAPEC `3.9 / STIX 2.1`，不是最新版本宣告。兩路資料皆由官方 `opencti/connector-mitre` 下載、送入佇列並由 Worker 匯入；檢查器不補建缺少的情資來讓測試通過。這兩個 Connector 使用獨立 ID，不重設既有 Enterprise ATT&CK 或 CISA 的狀態。

先執行一鍵啟動，確認平台與 Worker 正常。在儲存庫根目錄設定本次 shell 的縮寫；這不改全域 Docker context：

```sh
dc() { docker --context colima-opencti-tutorial compose -f lab/compose.yaml "$@"; }
```

一般 Docker 使用者可將縮寫改成 `docker compose -f lab/compose.yaml "$@"`，不用安裝 Colima。保持 `.env` 原樣；本機實驗沿用既有帳密與 Token，不要把 `.env`、完整展開設定或容器環境變數貼到公開紀錄。

## 1. 匯入與完整讀回

```sh
dc -f lab/compose.mitre-expanded.yaml up -d --no-deps connector-mitre-ics connector-mitre-capec
dc -f lab/compose.mitre-expanded.yaml wait connector-mitre-ics connector-mitre-capec
dc exec -T worker python < lab/mitre-expanded-check.py
```

`wait` 只等 Connector 結束送件；之後的檢查器另等 Worker 工作完成。首次檢查會把來源 STIX ID → 平台 UUID 的基準記錄寫到 Worker `/tmp/sectools-expanded-source-baseline.json`。重新建立 Worker 會遺失這份比較基準；請重新做 baseline，不能直接聲稱前後 UUID 一致。

本次結果：

| 固定來源 | 原始 STIX 物件 | 排除 revoked／CAPEC Deprecated 及其關係後 | 本版匯入工作 expected=processed | 全數逐項核對的 Attack Pattern |
| --- | ---: | ---: | ---: | ---: |
| ICS ATT&CK 19.1 | 2,174 | 2,152 | 987 | 109 |
| CAPEC 3.9 | 2,666 | 2,610 | 2,610 | 559 |

ICS 自訂物件不全受本版 OpenCTI／pycti 支援，所以 2,152 與 987 不相同。檢查器核對全部 109／559 個攻擊模式的來源 STIX ID、唯一平台 UUID、正規化後名稱、權威來源 external ID 與 URL，並核對樣本的 MITRE 作者與原始 statement 標記；沒有聲稱所有自訂 STIX 物件都完成映射。CAPEC-552 原始名稱尾端有空白，平台會去除首尾空白。

CAPEC-112 `Brute Force` 的 `x_mitre_id` 在此實測為 `null`，應查看 External references 中的 `CAPEC-112` 與 `ATTACK / T1110`。跨框架引用不是自動產生的關係，也不能把 ICS `Brute Force I/O / T0806` 當成相同技術。

## 2. 重啟不等於重播

Connector 的間隔是七天，但本實驗設成單次執行後退出。重啟仍會讀取已保存的 `last_run`；間隔未到就不產生新工作。

```sh
dc exec -T -e SOURCE_LAB_ACTION=checkpoint worker python < lab/mitre-expanded-check.py
dc -f lab/compose.mitre-expanded.yaml restart connector-mitre-ics connector-mitre-capec
dc -f lab/compose.mitre-expanded.yaml wait connector-mitre-ics connector-mitre-capec
dc exec -T -e SOURCE_LAB_ACTION=unchanged worker python < lab/mitre-expanded-check.py
```

`checkpoint` 只把最新 work ID 記在 Worker 的暫存檔，不更動 Connector state；`unchanged` 會與這份記錄比較。每次重啟前重新 checkpoint，避免以舊工作判斷排程跳過。

要驗證同一固定批次重播，先重設**本輪兩個隔離 Connector** 的 state，再重啟。這個 reset 不刪情資、不刪索引，也不觸碰其他 Connector；仍不適合任意對正式來源使用。

```sh
dc exec -T -e SOURCE_LAB_ACTION=reset worker python < lab/mitre-expanded-check.py
dc -f lab/compose.mitre-expanded.yaml restart connector-mitre-ics connector-mitre-capec
dc -f lab/compose.mitre-expanded.yaml wait connector-mitre-ics connector-mitre-capec
dc exec -T -e SOURCE_LAB_ACTION=rerun worker python < lab/mitre-expanded-check.py
```

驗收要求新 work ID、正確的固定 expected 筆數、Worker 完整處理、無錯誤、全部來源物件仍可讀回，而且 109／559 個來源的 internal UUID 集合與首次 baseline 完全相同。這證明固定資料重播的識別與去重；沒有等待七天，也沒有假稱已測未來上游版本變更。

## 3. HTTP 404：complete、exit 0 與相等計數仍可能是假成功

以下 overlay 只把新 CAPEC 來源改成刻意不存在的官方路徑。請先完成 baseline；不要將這份故障 overlay 用於正式服務。

```sh
dc exec -T -e SOURCE_LAB_ACTION=reset -e SOURCE_LAB_LABEL=capec worker python < lab/mitre-expanded-check.py
dc -f lab/compose.mitre-expanded.yaml -f lab/compose.mitre-failure.yaml up -d --no-deps connector-mitre-capec
dc -f lab/compose.mitre-expanded.yaml -f lab/compose.mitre-failure.yaml wait connector-mitre-capec
dc -f lab/compose.mitre-expanded.yaml -f lab/compose.mitre-failure.yaml logs --tail=12 connector-mitre-capec
dc exec -T -e SOURCE_LAB_ACTION=failure -e SOURCE_LAB_LABEL=capec worker python < lab/mitre-expanded-check.py
```

此固定版本的實際行為：下載記錄明確出現 `HTTP Error 404`，Connector 卻回報 successfully run、退出碼 0，並更新 `last_run`。Work 為 `complete`、errors 為空、tracking 是 **1/1**。這是工作預設記帳，不能解讀成成功下載了一筆 CAPEC 情資。既有 559 個模式仍留在知識庫，更容易讓只看舊物件的檢查誤判。

因此成功判定必須同時看來源抓取記錄、新 work、固定來源應有的匯入量、hash 與物件內容。`failure` 模式會確認本次失敗，並證明一般成功驗證拒絕 1/1 這個假陽性。不要僅靠非零、expected=processed 或 Connector 顯示綠燈。

## 4. 恢復與停用

移除故障 overlay，恢復原本的固定 URL。因失敗仍推進 `last_run`，本輪實驗須重設新 CAPEC Connector 狀態後再執行；只修正 URL 就重啟，可能仍受七天間隔阻擋。

```sh
dc exec -T -e SOURCE_LAB_ACTION=reset -e SOURCE_LAB_LABEL=capec worker python < lab/mitre-expanded-check.py
dc -f lab/compose.mitre-expanded.yaml up -d --no-deps connector-mitre-capec
dc -f lab/compose.mitre-expanded.yaml wait connector-mitre-capec
dc exec -T -e SOURCE_LAB_ACTION=recovery -e SOURCE_LAB_LABEL=capec worker python < lab/mitre-expanded-check.py
dc -f lab/compose.mitre-expanded.yaml stop connector-mitre-ics connector-mitre-capec
```

恢復驗收要求新工作 2,610／2,610、全部 559 筆模式與 baseline UUID 一致；關閉 Connector 不會清除已匯入的資料。此實驗沒有開啟持續排程，收尾會保持這兩個 Connector 停止，平台則保留讓讀者檢視。

## 5. 真實來源分析報告

```sh
dc exec -T -e SOURCE_LAB_ACTION=case worker python < lab/mitre-expanded-check.py
```

這是唯一會新增分析報告的模式。它先核對來源，再建立 `SecTools Lab — Stuxnet 與工控參數變更：公開來源分析練習`，引用已存在的 Stuxnet、Modify Parameter（T0836）與 MITRE 的 uses 關係。報告明確區分來源證據、本地尚未取得的遙測及待評估處置，並註明這不是任何組織的受害事件。沒有建立 CAPEC／CISA 到 ICS 的虛構因果關係。

## 來源與授權

- ICS：[固定官方資料](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/6c3719993d0401de199203ecc3f369544d9e091c/ics-attack/ics-attack-19.1.json)，SHA-256 `a91f659d6d03095e84089630b098edb2ed9d5cd5b1ea41369b27846cd32f2a43`。
- CAPEC：[固定官方資料](https://raw.githubusercontent.com/mitre/cti/e79c7c53d13c08cc21ba3ad77d4f8f49bf64ff07/capec/2.1/stix-capec.json)，SHA-256 `ee6244f48259c1963d0507535e1843d67ba08fe58b4dfe351c1b74f9e376fa69`。
- [ATT&CK 使用條款](https://attack.mitre.org/resources/terms-of-use/)、[CAPEC 使用條款](https://capec.mitre.org/about/termsofuse.html)、[官方 MITRE Connector](https://github.com/OpenCTI-Platform/connectors/tree/master/external-import/mitre)。保留上游 copyright／license，`MITRE_REMOVE_STATEMENT_MARKING=false`；網站程式碼與原創文章的授權不會重新授權上游資料。

執行紀錄見 `verification/mitre-expanded.txt`。它保留開發中的檢查失敗與後續修正，最終結論請同時參考最後的成功輪次；不要把早期失敗紀錄隱藏成從未遇過問題。

獨立審查也找出一項檢查器設計陷阱：ATT&CK 的 Path Interception（T1034）與 CAPEC 的 Redirect Access to Libraries 都可引用 CAPEC-159，所以不能以「外部引用只能出現一次」判斷重複情資。最終去重驗證使用來源 STIX ID 的唯一物件映射與完整 UUID 集合；外部引用只核對欄位是否保留。
