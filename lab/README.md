# SecTools OpenCTI 教學實驗

想重現手冊已有資料的環境，請先看[固定版本重建指南 · Reproduce the lab](reproduce/README.md)。該專案使用 18081 與獨立資料卷，下方 18080 指令適用於一般教學環境。

固定 OpenCTI `7.261124.0`，搭配八個 Docker Compose 服務。這是單機教學實驗，不是正式環境部署模板。功能驗證使用虛構資料；可選的 CISA 與 MITRE Connector 另匯入真實官方公開情資。主機入口 `http://localhost:18080`；容器內平台入口 `http://opencti:8080`。

新增的 ICS ATT&CK／CAPEC 固定來源、同批次去重、HTTP 404 假成功與恢復演練，請見 [EXPANDED-SOURCES.md](EXPANDED-SOURCES.md)。這些是可選的隔離 Connector，不會由一鍵啟動自動開啟。

## 啟動

最短入口：先啟動本機 Docker，在儲存庫根目錄執行 `bash lab/start.sh`。需要 Docker Compose v2（支援 `up --wait --wait-timeout`）及 Python 3。若使用本教學的專用 Colima profile，先啟動它，再執行 `OPENCTI_DOCKER_CONTEXT=colima-opencti-tutorial bash lab/start.sh`；不會改變全域 Docker context。

腳本首次建立 `.env`，已有設定則完整保留，再驗證 Compose、啟動服務與檢查 HTTP／密碼登入／session。停止核心服務用 `bash lab/stop.sh`，指定 context 時帶相同設定；不刪除具名 Volume。額外的來源 Connector 須按各節命令另行停止。預設健康等待 600 秒，`OPENCTI_WAIT_SECONDS` 可設 1–3600 秒，映像下載時間另計。

隔離反例測試：`python3 scripts/check-quickstart.py`。真實既有環境重跑紀錄在 [verification/quickstart.txt](../verification/quickstart.txt)。下列逐步方式保留供理解各階段；不要先初始化後又期待初始化腳本覆蓋原設定。

在儲存庫根目錄：

```sh
python3 lab/init-env.py
cd lab
docker compose config --quiet
docker compose pull
docker compose up -d --wait --wait-timeout 600
```

若 `.env` 已存在，初始化程式會保留原檔並停止；不要為了重跑測試更換既有加密金鑰。只在本機編輯器查看管理員帳號密碼，不公開 `.env`。正式部署應另設服務帳號；這個隔離實驗用管理員 Token 串接 Worker 和兩個 Connector，不能直接照搬到正式環境。

## 功能驗證

以下都在 `lab` 目錄執行；Python 用戶端取自固定版本 Worker，不需要在主機安裝 pycti。

```sh
python3 http-check.py
docker compose exec -T worker python < verify.py
docker compose cp sample-bundle.json worker:/tmp/sectools-sample.json
docker compose exec -T worker python < connector-check.py
docker compose exec -T worker python < export-check.py
```

- `http-check.py`：首頁、密碼登入與登入後 Cookie session；不輸出憑證。
- `verify.py`：建立教學報告、三個物件、一條 uses 關係，查回並驗證重跑與 API STIX 匯出。
- `connector-check.py`：每次建立獨立報告名稱，確認新匯入工作完成且資料可查回，不以舊資料誤判成功。會新增少量教學資料，不自動刪除。
- `export-check.py`：觸發新的匯出 Connector 工作，取得完成後的實際檔案 ID，下載並檢查報告與 uses 關係。

本實驗的 `CONNECTOR_VALIDATE_BEFORE_IMPORT=false`，僅用於已知的虛構 fixture。設為 true 會送入驗證／草稿流程，工作 complete 不代表正式知識庫已入庫。實際外部資料應依資料治理需求保留審核流程。

## 容器重建後的持久化

會短暫中斷本實驗，但保留具名 Volume：

```sh
docker compose down
docker compose up -d --wait --wait-timeout 600
docker compose exec -T worker python < persistence-check.py
```

持久化檢查是只讀，缺資料就失敗，不會重建資料來讓測試通過。不要加入刪除 Volume 的選項。

## Elasticsearch 元件 Snapshot / Restore

只驗證獨立教學索引，不是整套 OpenCTI 災難復原。會保留快照與還原索引，不刪除平台資料。

```sh
docker compose exec -T -u 0 elasticsearch chown 1000:0 /snapshots
python3 snapshot-drill.py
```

第一行只調整本實驗掛載的 Snapshot 目錄擁有者。第二行建立一筆教學標記、建立快照、還原到全新索引，核對成功分片、文件內容與筆數。快照仍在同主機 Volume，不能視為異地備份。

正式備份還須涵蓋 OpenCTI 索引、S3 附件、服務狀態、設定與密鑰，完成一致性及整套還原演練；本測試沒有聲稱驗證這些範圍。

## Mapper 與草稿隔離驗證

在儲存庫根目錄執行（本節命令與前面 lab 目錄命令不同）：

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml exec -T worker python < lab/mapper-check.py
```

腳本以本機固定版本 API 測試 CSV／JSON 轉換，以及 CSV → 草稿 → 核准 → 主知識區讀回。每次建立唯一後綴的兩個 Mapper、CSV 檔案、草稿與兩筆 `.example` 網域，全部保留供檢查，不自動刪除。JSON 僅驗證轉換，未測 Feed 輪詢。實際輸出在 `verification/mapper.txt`，不等同整條瀏覽器匯入流程通過。

第 16 章的本機 Feed 素材伺服器位於 [fixtures/serve.py](fixtures/serve.py)，使用方式與驗證範圍見 [fixtures/README.md](fixtures/README.md)。

## CE 管理與權限驗證

在 `lab` 目錄執行：

```sh
docker compose exec -T worker python < admin-check.py
```

每輪建立唯一命名的標籤、詞彙、報告、Task、角色、群組、使用者及兩種工作區，驗證讀取允許、修改拒絕、TLP 範圍、View 成員限制，以及只對本輪新空報告的 Trash 還原。使用既有 Report 狀態，不改全站工作流程；Task 沒有可用狀態時明確 SKIP。隨機密碼只留在記憶體，測試帳號最後設為 Inactive，暫時的工作區編輯能力也會收回。教學資料保留，不永久清除，也不自動刪除前次練習。

輸出見 `verification/admin.txt`。保留 FAIL／PARTIAL 開發紀錄與後續修正，最後完整成功輪次另有 RESULT。停止登入的檢查會先等待 10 秒，並要求明確收到 account inactive 訊息，不能用任意登入錯誤冒充成功。加嚴後另以新帳號完成相同帳密的 Active／Inactive 定點測試，結果追加在原紀錄，沒有冒稱整套再次重跑。

## 通知、背景任務與分析功能驗證

同樣在 `lab` 目錄執行：

```sh
docker compose exec -T worker python < analysis-check.py
```

這支整合腳本會建立唯一教學報告、站內通知規則、三筆網域、批次標籤及指標樣本，並對只涵蓋本輪標籤的衰退／排除規則做初始選擇測試。通知與背景任務各有有限等待上限；每輪先記下 RUN，再核對本輪物件，避免拿舊結果當新成功。

收尾會清空本輪 Trigger 的 notifiers、停用本輪指標規則，保留虛構素材。沒有 SMTP／Webhook 傳遞、30 天實際衰退或最終撤銷的完成聲明。`verification/analysis.txt` 保存結果；若中途失敗，先查 cleanup 再決定是否重跑。

Data sanity 只呼叫 dry-run query，沒有執行修復；整支腳本仍有上述其他資料寫入。只想唯讀估算時，使用第 19 章的獨立 GraphQL 查詢，不執行整支分析驗證。

## HTTP Feed 與分享

另外啟動只在 Compose 網路內可見的來源服務。從儲存庫根目錄執行：

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml -f lab/compose.feeds.yaml up -d --no-deps --wait feed-fixture
docker --context colima-opencti-tutorial compose -f lab/compose.yaml exec -T worker python < lab/feed-check.py
```

先執行 `verify.py` 建立 SecTools Lab 作者。`feed-check.py` 使用獨立 RUN 建立 CSV／JSON／RSS Feed、Mapper、受限分享與 TAXII Push／Pull，只寫入虛構資料；結束時停止自己的攝取入口，保留資料與分享設定供核對。Stream 只查 discovery 與 Test，不啟動自我同步。

JSON offset 初值 `0` 在本次版本儲存後變成 `false`，腳本會保留錯誤並改用 next-URL 分頁。這項成功不代表持久化 offset 游標通過；完整失敗、復原與分享紀錄見 `verification/feed.txt`，第 16、17 章另有逐步說明。

停止來源服務時使用同一組 Compose 檔案：

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml -f lab/compose.feeds.yaml stop feed-fixture
```

## 表單、推論與工作區的延伸驗證

在 `lab` 目錄執行；每支腳本建立獨立 RUN，保留虛構資料供查核：

```sh
docker compose exec -T worker python < intake-check.py
docker compose exec -T worker python < inference-check.py
docker compose exec -T worker python < workspace-check.py
```

- `intake-check.py`：表單必填拒絕、草稿隔離、核准後欄位與 STIX ID；合併只使用本輪兩個新物件，核對別名、關係及報告引用轉移。最後停用本輪表單。
- `inference-check.py`：對本輪關係單次套用規則，驗證推論來源；唯一值的排除清單做正反例，最後停用並等待快取同步。全站規則啟用狀態維持原值。
- `workspace-check.py`：手動 Coverage／Result 與技術關聯、虛構評分修改；停用且非預設 Custom View 配置匯出入。Task 流程只讀盤點，不變更全站定義。

原始紀錄分別在 `verification/intake.txt`、`verification/inference.txt`、`verification/workspace.txt`。核准前後以 STIX ID 和欄位核對，不能要求 internal ID 相同；手動分數僅測資料儲存，沒有實際端點測試。執行前先讀第 15–17 章的限制與清理方式，勿對正式資料嘗試合併。

## 真實公開情資來源

從儲存庫根目錄，沿用既有平台與 `.env`，依序啟動及驗收：

```sh
docker --context colima-opencti-tutorial compose -f lab/compose.yaml -f lab/compose.cisa.yaml up -d --no-deps connector-cisa
docker --context colima-opencti-tutorial compose -f lab/compose.yaml exec -T worker python < lab/cisa-check.py
docker --context colima-opencti-tutorial compose -f lab/compose.yaml exec -T worker python < lab/cisa-provenance.py
docker --context colima-opencti-tutorial compose -f lab/compose.yaml -f lab/compose.mitre.yaml up -d --no-deps connector-mitre
docker --context colima-opencti-tutorial compose -f lab/compose.yaml exec -T worker python < lab/mitre-check.py
```

CISA 使用官方公開鏡像與每日排程，MITRE 使用固定 Enterprise ATT&CK 19.1 快照且單次執行。兩者匯入真實資料，與先前虛構案例不同。來源驗證報告由教學驗收者建立，不冒稱 CISA 原始報告。實際欄位限制、狀態重跑、工作台指令與停止方式見第 21 章；正式部署另配專用服務帳號。

## 本輪社群版補充

在 `lab` 目錄，`form-access-check.py` 驗證表單專用能力、直接寫入拒絕及強制草稿；`dashboard-check.py` 驗證設定匯出入及只含自己新虛構資料的公開檢視，最後停用；`events-check.py` 驗證同一 STIX ID 的觀察計數與 Sighting 方向。三者會保留教學物件；不可把 API 驗證稱為 SIEM 偵測或全部 UI 點擊已通過。

## 收尾

```sh
docker compose stop
# 若使用本手冊的 Colima 專用環境：
colima stop --profile opencti-tutorial
```

資料、映像與設定保留。下次先啟動 Colima，再 `docker compose up -d --wait --wait-timeout 600`。

完整文章：[OpenCTI 繁體中文實戰手冊](https://octi-zh.sectools.tw/)。由 [SecTools.tw](https://sectools.tw/) 維護。

## ICS ATT&CK、CAPEC 與來源復原

v1.10.0 的兩個獨立官方 Connector、完整模式讀回、同批次重播、HTTP 404 假成功與復原步驟，以及 Stuxnet 報告，見 [EXPANDED-SOURCES.md](EXPANDED-SOURCES.md)。它們與原有 Enterprise／CISA 入口分開，預設單次執行並保留來源授權標記；固定快照不會自動取得每日最新情資。

## DNS 與 EPSS 手動情資擴充（v1.11.0）

第 22 章提供不需外部 API Key 的兩種 enrichment，所有請求限定公開範例資料：

- [Google DNS](ENRICHMENT.md)：官方 Connector、六組解析紀錄與關係、同答案重播及 NXDOMAIN 反例；此版不查 AAAA。
- [FIRST EPSS](EPSS.md)：替既有 CISA KEV 漏洞補入 score／percentile，核對日期、原物件與空來源。
- [DNS 專用服務帳號](ENRICHMENT-ACCESS.md)：建立、切換、能力正反例、實際資料處理及撤銷清理。

驗收腳本會新增工作與明確標示的教學資料；不是唯讀腳本。來源日期、Token、請求者、Connector 與 Worker 的身分各自有意義，不要把本次有限範圍推論為全平台最低權限或長期營運保證。

## Mobile ATT&CK 19.1

使用一般教學環境，在儲存庫根目錄執行。先用 `docker context show` 確認目前指向自己的隔離環境。若尚未啟動，執行 `bash lab/start.sh`，並確認平台、Worker、MITRE Connector 的映像版本皆為 `7.261124.0`。這組指令使用 `lab/.env`，不會套用 `lab/reproduce` 的設定。只在本機使用實驗室權杖，不要分享完整的 Compose 展開結果。

```sh
docker compose -f lab/compose.yaml -f lab/compose.mitre-mobile.yaml config --quiet
docker compose -f lab/compose.yaml -f lab/compose.mitre-mobile.yaml config --images
docker compose -f lab/compose.yaml -f lab/compose.mitre-mobile.yaml up -d --no-deps connector-mitre-mobile
docker compose -f lab/compose.yaml -f lab/compose.mitre-mobile.yaml ps -a connector-mitre-mobile
docker compose -f lab/compose.yaml exec -T worker python < lab/mobile-check.py
```

[官方 MITRE Connector](compose.mitre-mobile.yaml) 會把固定的 Mobile 19.1 公開資料寫入平台。執行後容器會自行結束，實驗室會保留資料。[驗收程式](mobile-check.py) 只讀取 OpenCTI 與公開檔案。它會等候 Work，重新下載同一份 STIX Bundle 比對 SHA-256，逐筆核對 137 筆未撤銷技術（含 13 筆已棄用技術），並驗證 M1011 → mitigates → T1660。Worker 和 Connector 都要能連到 `raw.githubusercontent.com`。

[首次實測](../verification/mobile.txt)中，Connector 已退出時 Worker 才處理 484／2,050 筆。[短時間內重啟](../verification/mobile-recheck.txt)後仍是同一筆 Work。驗收以平台保留的最新工作為準。對特定批次驗收時，可在 `exec -T` 後加上 `-e MOBILE_WORK_STARTED=完整時間戳記`，以你要驗收的那一筆 Work 的 UTC 開始時間取代範例值。詳見[第 26 章](https://octi-zh.sectools.tw/chapters/26-mobile-attack.html#mobile-proof)。
