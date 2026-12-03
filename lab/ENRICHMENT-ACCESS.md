# 以專用服務帳號執行 DNS enrichment

這個練習接續 [DNS 手動擴充](ENRICHMENT.md)，將同一個可選 Google DNS Connector 改用新建的服務帳號，驗證權限與實際處理結果。它只適用於本專案隔離的 CE `7.261124.0` lab；核心 Worker 的既有管理員設定維持原狀。不能把這次測試稱為所有 Connector 的最低權限組合。

所有命令都從儲存庫根目錄執行。下方 `colima-opencti-tutorial` 是本機專用 context；使用其他本機 Docker 環境時，先確認環境，再替換 context。請先完成 DNS 基準測試，避免同時有另一個人更改或重啟同名 Connector。

## 1. 建立有邊界的練習帳號

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T -e ENRICHMENT_ACCESS_PHASE=prepare worker python \
  < lab/enrichment-access-check.py
```

腳本會新增具有本輪隨機名稱的角色、群組、服務帳號，以及兩份虛構報告；不修改既有帳號、內建角色、標記或全平台設定。新帳號不加入預設群組，設定一天後到期；Token 使用平台支援的 30 天期限，練習結束仍會主動撤銷，不能只等待到期。

這個群組的信心上限為 50，只允許 TLP:CLEAR，角色正好包含四項能力：

| 能力 | 這次用途 |
| --- | --- |
| `KNOWLEDGE` | 讀取可見的知識物件。 |
| `KNOWLEDGE_KNUPDATE` | 建立或修改獲准處理的知識。 |
| `CONNECTORAPI` | Connector 註冊、心跳等 API。 |
| `APIACCESS_USETOKEN` | 使用 Bearer Token 認證。 |

本輪沒有 BYPASS、管理設定、刪除知識或要求 enrichment 的能力。驗收程式會以新 Token 實際證明：可讀 TLP:CLEAR 報告、無法直接讀 TLP:RED 報告、可修改可見的信心 50 報告、修改角色設定被拒且角色內容不變。接著只暫時移除這個新角色的 Token 使用能力，確認同一 Token 收到 `AUTH_REQUIRED`；恢復該能力後，再確認可以認證。

**先看所有 PASS，再繼續。** 若 prepare 失敗，程式會嘗試停用本輪帳號並撤銷其 Token；若顯示 `CLEANUP REQUIRED`，先依第 4 步完成清理，不要直接重跑來累積可用帳號。

## 2. 把 Token 交給 Connector，保持它不出現在公開紀錄

prepare 將 Token 寫到 worker 的 `/tmp/sectools-enrichment-access.env`，權限為 `0600`，不會列印其值。另一個同樣受限的 JSON 檔只供驗證與清理使用。不要 `cat` 這兩個檔案、上傳到 Issue 或放進截圖。

```sh
mkdir -p .runtime
umask 077
docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  cp worker:/tmp/sectools-enrichment-access.env .runtime/enrichment-access.env
chmod 600 .runtime/enrichment-access.env

docker --context colima-opencti-tutorial compose \
  --env-file lab/.env --env-file .runtime/enrichment-access.env \
  -f lab/compose.yaml -f lab/compose.enrichment.yaml \
  -f lab/compose.enrichment-service.yaml \
  up -d --no-deps connector-google-dns
```

本專案已將 `.runtime/` 排除於 Git。第一份 env 保留原平台設定，第二份只提供這次服務帳號的 Token；第三份 Compose 只覆寫 DNS Connector 的 `OPENCTI_TOKEN`。缺少 Token 時會明確失敗，不會悄悄退回管理員。

這個命令可能重建可選的 DNS Connector，保留它原有的 Connector ID，不重建核心服務或資料 Volume。不要執行會展開完整環境變數的 `docker compose config` 或把容器完整 inspect 輸出貼到公開紀錄；需要檢查配置語法時使用 `config --quiet`。

## 3. 驗證註冊帳號，再讓資料完整走一次

等待 Connector 註冊完成後：

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T -e ENRICHMENT_ACCESS_PHASE=verify worker python \
  < lab/enrichment-access-check.py
```

預期驗證 Connector 的實際執行帳號 ID 等於本輪服務帳號，仍是手動模式與 Domain-Name scope。這一步只確認註冊，不能代替資料處理驗收。

下列第一個命令只取出帳號 ID，不會輸出 JSON 全文或 Token。再用這個 ID 跑公開範例網域 `example.net`，把帳號、來源、Work 與讀回結果連起來：

```sh
enrichment_service_id="$(docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml exec -T worker python -c \
  'import json; print(json.load(open("/tmp/sectools-enrichment-access.json"))["user"]["id"])')"

docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T -e ENRICHMENT_DOMAIN=example.net \
  -e ENRICHMENT_CONNECTOR_USER="$enrichment_service_id" \
  worker python < lab/enrichment-check.py
```

要求 enrichment 的驗收程式仍由管理員發起；**負責接收工作及查詢 Google 的 DNS Connector 使用新服務帳號**。兩個身分的用途不同，不能將結果寫成「這四項能力也包含人工發起 enrichment 的權限」。

2026-12-03 實測 example.net 得到兩筆 A、兩筆 NS、兩筆 TXT，共六條關係。正例與重播各有新的 Work、各完成 12／12，讀回結果與前後三份獨立即時 DNS 查詢的答案集合相符；目標 ID、關係 ID 及全部對外關係 ID 集合在重播前後一致。獨立來源查詢不是擷取 Connector 的原始網路流量，也不代表整段期間持續監看 DNS。

官方 Connector 原始程式把新關係信心寫成 100；這次新建的六條 example.net 關係實際保存為 **50**，對應執行帳號的信心上限。這不是惡意評分，也沒有證明既有信心 100 的關係會被降為 50。另以隨機 `.invalid` 名稱驗證 NXDOMAIN：新 Work 完成 1／1，但沒有新關係，不能把空結果稱為新情資。

證據：

- [帳號能力、註冊及清理](../verification/enrichment-access.txt)。
- [專用帳號的完整 DNS 流程](../verification/enrichment-service.txt)，保留兩輪及各自時間；後一輪加入精確處理數與重播後來源比對。
- [前一輪程式開發失敗](../verification/enrichment-access-initial.txt)：誤查 `MeUser` 沒有的欄位，發生 schema 驗證錯誤；該輪帳號已停用、Token 已撤銷。修正為管理員透過 `User` 核對服務帳號屬性後，重新執行上述完整測試。

## 4. 先停止 Connector，再撤銷本輪 Token

```sh
docker --context colima-opencti-tutorial compose \
  -f lab/compose.yaml -f lab/compose.enrichment.yaml \
  stop connector-google-dns

docker --context colima-opencti-tutorial compose -f lab/compose.yaml \
  exec -T -e ENRICHMENT_ACCESS_PHASE=cleanup worker python \
  < lab/enrichment-access-check.py

rm -f .runtime/enrichment-access.env
unset enrichment_service_id
```

cleanup 僅撤銷本輪建立的 Token、停用自己的服務帳號，並確認其認證被拒。它會保留虛構報告、角色與群組供查核，刪除 worker 中本輪私密檔案；最後一行清理宿主機的副本。若中途失敗而私密 state 仍在，先確認錯誤，再以 cleanup 重試。不要刪除 state 後才想找回該停用的帳號。

未來若要重新做整個練習，先確認 cleanup 完成，再由 prepare 建立新的一輪。若改用一般 DNS Compose 啟動，它會重新採該檔原本的管理員設定；不能因為過去曾成功使用服務帳號，就推論每次啟動都自動沿用它。

## 驗證邊界

這是實際跑通的一組有限能力設定，未逐項移除四個能力來證明理論上的最小集合；也未驗證所有 Connector、跨組織、多重標記、既有高信心資料或長期執行。TLP 測試驗證的是直接 API 閱讀，不包含另一位高權限使用者送入受限物件後的所有 enrichment 行為。不要依此推論所有敏感來源皆不會離開平台。

官方參考：[角色、群組、服務帳號與信心上限](https://docs.opencti.io/latest/administration/users/)、[手動 Enrichment 與 Trigger filters](https://docs.opencti.io/latest/usage/enrichment/)。本實驗及原創教學由 [SecTools.tw](https://sectools.tw/) 維護。
