# 重現 OpenCTI 實驗 · Reproduce the OpenCTI lab

[繁體中文](#繁體中文) · [English](#english) · [驗收紀錄 / Run evidence](../../verification/reproduce.txt)

手冊 **v1.14.0** · OpenCTI **7.261124.0** · [http://127.0.0.1:18081](http://127.0.0.1:18081)

## 繁體中文

在自己的電腦重建八個服務，寫入虛構案例，再驗證 STIX 匯入與匯出。全程使用本機新產生的帳密，無須作者的資料庫、Volume、Token 或外部 API Key。GitHub Pages 只提供教材，OpenCTI 在本機執行。

### 從固定版本開始

準備 macOS、Linux 或 WSL2、Git、Python 3.9 以上及已啟動的本機 Docker。請使用 Docker Compose 2.24.4 以上，才能用 [`!override` 取代原連接埠](https://docs.docker.com/reference/compose-file/merge/#replace-value)。[原始實驗環境](../../verification/environment.json)使用 arm64、6 個虛擬 CPU、約 16 GB 記憶體，可用來估算資源。首次下載映像需要網路，PyCTI 由 Worker 提供。

```sh
git clone --branch v1.14.0 --depth 1 https://github.com/stwater20/opencti-tutorial.git
cd opencti-tutorial
python3 lab/reproduce/run.py check
python3 lab/reproduce/run.py verify
```

先確認 `check` 成功再執行 `verify`。以下指令都在儲存庫根目錄執行。若使用專用 Docker context，先設定 `OPENCTI_DOCKER_CONTEXT` 或 `DOCKER_CONTEXT`，從啟動到停止都使用同一個本機 Unix socket。

| 指令 | 作用與資料變更 |
| --- | --- |
| `python3 lab/reproduce/run.py check` | 離線比對 [lock.json](lock.json) 所列輸入的 SHA-256。無須 Docker，無法據此判斷服務是否可用。 |
| `python3 lab/reproduce/run.py up` | 啟動八個核心服務，檢查平台與登入。只想開啟介面時用這個指令。 |
| `python3 lab/reproduce/run.py verify` | 預設動作。包含 `up`，再建立教學物件、匯入檔案並下載匯出結果。每輪都會保留新工作和匯入報告。 |
| `python3 lab/reproduce/run.py ics` | 選用。包含 `up`，另啟動第九個服務下載真實的 MITRE ICS 固定快照並讀回查核。虛構案例另跑 `verify`。 |
| `python3 lab/reproduce/run.py stop` | 停止這個專案，保留具名 Volume 與本機設定。下次用 `up` 繼續。 |

### 如何驗收

以整個指令的結束碼與各階段結果為準。可對照[公開紀錄](../../verification/reproduce.txt)，跨機器比對版本、關係方向和內容。內部 UUID、工作 ID、時間、檔名與匯出位元組數可能不同。

1. [verify.py](../verify.py) 在 OpenCTI `7.261124.0` 建立「SecTools Lab — 釣魚事件建模練習」。確認 `Demo Intrusion Set → uses → Demo Malware`，同一個資料庫再次建立同名同日期報告時沿用原 ID。
2. [connector-check.py](../connector-check.py) 每次替[虛構 STIX 2.1 範例](../sample-bundle.json)加上新的報告識別碼與名稱後綴。匯入工作須成功完成，並可查回本輪報告和 `connector-check.example`。
3. [export-check.py](../export-check.py) 對第一步的報告觸發新匯出工作，從物件儲存下載 STIX Bundle，確認內容含報告及 `uses` 關係。

**選用 ICS** 需要連上 GitHub。[來源驗證程式](../mitre-expanded-check.py)核對[官方 ATT&CK® ICS 19.1 快照](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/6c3719993d0401de199203ecc3f369544d9e091c/ics-attack/ics-attack-19.1.json)的 SHA-256、工作計數 **987/987**、**109** 個未撤回攻擊模式及 `Stuxnet → uses → T0836`。工作計數與原始 STIX 物件數的差異見[來源說明](../EXPANDED-SOURCES.md)。七天排程間隔內可能只讀回既有工作。沒有新的工作 ID，就只回報讀回結果。

### 保護設定與排錯

- 專案 `sectools-opencti-replay-v1` 使用 `18081`，與[一般教學實驗](../README.md)的 `18080` 分開。同一個 Docker 引擎上的不同 clone 會共用此專案，請逐次執行。Worker 和 Connector 沿用這個實驗的管理員 Token，僅供單機練習，勿開放公網或匯入機密資料。
- 首次啟動在儲存庫外產生 `~/.local/share/sectools-opencti-replay-v1/.env`，權限 `0600`。若要登入，請本人用本機編輯器私下查看 `OPENCTI_ADMIN_EMAIL` 與 `OPENCTI_ADMIN_PASSWORD`。請加密備份原檔。若 Volume 還在但密鑰遺失，先停止重試並找回原檔。新密鑰無法解開舊資料。
- 若雜湊不符，先核對版本與本機修改。若啟動失敗，依序檢查 Docker context、資源、映像下載和 `18081` 占用情形。保留現有資料，修正原因再重跑。請勿改用 `latest`、刪除 Volume 或重設 Connector 狀態來取得通過結果。

### 交給 AI 執行

> 請從專案根目錄執行 `python3 lab/reproduce/run.py check`，成功後執行 `python3 lab/reproduce/run.py verify`。只在我要求時另跑 `ics`。逐項回報版本、結束碼、關係方向、新匯入與匯出工作的驗收結果，以及尚未執行的項目。遇到失敗，回報卡住的階段和遮蔽敏感資訊後的原因。不要讀取或要求我提供密鑰，不要輸出完整 Compose 設定、環境變數或原始日誌，不要刪除資料。若我要求停止，使用 `python3 lab/reproduce/run.py stop`。

## English

Rebuild eight services locally, create a fictional case, and verify STIX import and export. The runner generates fresh local credentials. You need no access to the author's database, volumes, tokens or external API keys. GitHub Pages hosts the handbook. OpenCTI runs on your machine.

### Start from the pinned release

Use macOS, Linux or WSL2 with Git, Python 3.9+ and a running local Docker engine. Use Compose 2.24.4+ for [`!override` port replacement](https://docs.docker.com/reference/compose-file/merge/#replace-value). The [original lab](../../verification/environment.json) used arm64, 6 virtual CPUs and about 16 GB of memory. Allow network access for the first image downloads. The worker supplies PyCTI.

```sh
git clone --branch v1.14.0 --depth 1 https://github.com/stwater20/opencti-tutorial.git
cd opencti-tutorial
python3 lab/reproduce/run.py check
python3 lab/reproduce/run.py verify
```

Run `verify` after `check` succeeds. Run all commands from the repository root. To select a dedicated Docker context, set `OPENCTI_DOCKER_CONTEXT` or `DOCKER_CONTEXT` and keep the same local Unix socket through shutdown.

| Command | What it does |
| --- | --- |
| `python3 lab/reproduce/run.py check` | Check the SHA-256 hashes of the inputs listed in [lock.json](lock.json) offline. This requires no Docker and makes no claims about running services. |
| `python3 lab/reproduce/run.py up` | Start the eight core services and check the platform and login. Use this to explore the UI. |
| `python3 lab/reproduce/run.py verify` | Default action. Run `up`, create the training case, import a file and download an export. Each run leaves new jobs and an imported report. |
| `python3 lab/reproduce/run.py ics` | Optional. Run `up` and start a ninth service to import a pinned public MITRE ICS snapshot and check the stored data. Run `verify` separately for the fictional case. |
| `python3 lab/reproduce/run.py stop` | Stop this project and retain named volumes and local configuration. Resume with `up`. |

### Check the results

Check the final exit code and each stage against the [published run](../../verification/reproduce.txt). Compare versions, relationship direction and content across installations. Internal UUIDs, work IDs, timestamps, filenames and export sizes can vary.

1. [verify.py](../verify.py) creates “SecTools Lab — 釣魚事件建模練習” on OpenCTI `7.261124.0`. Look for `Demo Intrusion Set → uses → Demo Malware`. Creating the report again with the same name and publication date in that database should return the same ID.
2. [connector-check.py](../connector-check.py) gives the report in the [fictional STIX 2.1 fixture](../sample-bundle.json) a fresh ID and name suffix. A new import job must complete successfully. The report from this run and `connector-check.example` must be queryable.
3. [export-check.py](../export-check.py) requests a new export of the report from step 1, downloads the STIX bundle from object storage and checks for a report and a `uses` relationship.

**Optional ICS** requires access to GitHub. The [source checker](../mitre-expanded-check.py) verifies the SHA-256 of the [official ATT&CK® ICS 19.1 snapshot](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/6c3719993d0401de199203ecc3f369544d9e091c/ics-attack/ics-attack-19.1.json), **987/987** processed work items, **109** non-revoked attack patterns and `Stuxnet → uses → T0836`. The connector processes a subset of the source object types. Within the seven-day interval, the connector may skip a new import. Report a readback of existing data unless you can establish a new work ID.

### Protect the local lab and troubleshoot

- Project `sectools-opencti-replay-v1` uses port `18081`. The [standard lab](../README.md) uses `18080`. Clones on the same Docker engine share the replay project. Run one at a time. The worker and connectors share this lab’s admin token. Keep the instance private and use only training or public data.
- On first startup, the runner creates `~/.local/share/sectools-opencti-replay-v1/.env` outside the repository with mode `0600`. To sign in, open it privately in a local editor for `OPENCTI_ADMIN_EMAIL` and `OPENCTI_ADMIN_PASSWORD`. Keep an encrypted backup. If the file is lost while the volumes remain, pause and recover the original. A new key cannot decrypt the old data.
- For a hash mismatch, check the release and local changes. For startup errors, check the Docker context, available resources, image downloads and port `18081`. Preserve the data, resolve the cause and retry. Never switch to `latest`, delete volumes or reset connector state to force a pass.

### Instructions to give an AI assistant

> From the repository root, run `python3 lab/reproduce/run.py check` and, if successful, `python3 lab/reproduce/run.py verify`. Run `ics` only if I request it. Report the version, exit codes, relationship direction, new import and export results, and skipped checks. On failure, identify the stage and give a sanitized explanation. Do not read or ask for credentials, print resolved Compose configuration, environment variables or raw logs, or delete data. If I request shutdown, use `python3 lab/reproduce/run.py stop`.

## 公開修改與來源 · Publishing changes and sources

修改時請另開分支。[基礎 Compose](../compose.yaml) 搭配[鎖定檔](compose.lock.yaml)，以 [Docker 映像摘要](https://docs.docker.com/dhi/explore/security-concepts/digests/) 固定八個核心映像與選用 MITRE 映像。若要更新版本，請核對上游來源，更新相關摘要與輸入雜湊，重跑受影響的驗收，另記錄版本、平台架構與去識別化結果。公開分享程式碼和結果摘要即可，勿打包本機工作目錄或 Volume。上游資料保留原授權標記。

Create a branch for changes. The [base Compose file](../compose.yaml) and [overlay](compose.lock.yaml) pin eight core images and the optional MITRE image by [Docker digest](https://docs.docker.com/dhi/explore/security-concepts/digests/). For a new release, verify sources, update affected digests and input hashes, rerun the affected checks and record the release, architecture and sanitized results separately. Share code and summaries only. Keep local working directories and volumes private, and preserve upstream markings.

[OpenCTI Docker deployment examples](https://github.com/OpenCTI-Platform/docker) · [OASIS STIX 2.1 examples](https://oasis-open.github.io/cti-documentation/stix/examples) · [MITRE ATT&CK STIX data](https://github.com/mitre-attack/attack-stix-data) · [T0836 Modify Parameter](https://attack.mitre.org/techniques/T0836/) · [ATT&CK terms](https://attack.mitre.org/resources/terms-of-use/)
