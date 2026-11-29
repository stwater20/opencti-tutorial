# SecTools OpenCTI 教學實驗

固定 OpenCTI `7.261124.0`，搭配八個 Docker Compose 服務。這是單機虛構資料實驗，不是正式環境部署模板。主機入口 `http://localhost:18080`；容器內平台入口 `http://opencti:8080`。

## 啟動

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

## 收尾

```sh
docker compose stop
# 若使用本手冊的 Colima 專用環境：
colima stop --profile opencti-tutorial
```

資料、映像與設定保留。下次先啟動 Colima，再 `docker compose up -d --wait --wait-timeout 600`。

完整文章：[OpenCTI 繁體中文實戰手冊](https://octi-zh.sectools.tw/)。由 [SecTools.tw](https://sectools.tw/) 維護。
