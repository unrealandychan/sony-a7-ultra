# Sony A7 Ultra 繁體中文完整使用指南

> **獨立開源專案聲明**：本專案為社群整合工具包，與 Sony Group Corporation 無任何官方關聯。所有韌體、記憶體修補或 Service Mode 操作皆存在一定風險，使用前請務必詳閱 [防變磚與救磚安全手冊 (SAFETY_AND_RECOVERY.md)](SAFETY_AND_RECOVERY.md)。

**Sony A7 Ultra** 是一套專為 **Sony Alpha 7（A7）全系列主流機身** 打造的跨世代統一工具包，以 `masterflai/pmca-re-reloaded`（MIT）為核心底座，整合三大核心能力：

1. **Open Gate 全片幅 3:2 片門全開**（BIONZ XR 世代：A7 IV / A7C II / A7S III，主打純 RAM 無痛注入，拔電池 10 秒還原）
2. **跨世代越獄 / 系統解鎖 / Service Mode**（解除 29 分 50 秒錄影限制、解鎖 30+ 語言、PAL/NTSC 切換免提示、PMCA App 安裝、快門數讀取、Backup.bin 備份還原）
3. **Fujifilm 富士 & Ricoh GR 理光 16 款經典膠片模擬統一引擎**（單一數學色彩核心，同時編譯輸出 `.cube` 3D LUT、A7C II 原生 `.a7look`、PMCA 永久 NVRAM Recipe Lab v3 `.txt`、以及 `sonyalpha-film` 10-bit 色彩矩陣 `.bin`）

---

## 一、8 大熱門 Sony A7 機型能力總覽

你可以使用 CLI 指令隨時檢視完整矩陣：

```bash
python3 -m a7ultra matrix
python3 -m a7ultra inspect a7iv
python3 -m a7ultra inspect a7r2
```

| 機型 | 型號代碼 | 世代 / 處理器 | Open Gate 片門全開 | 越獄 / 解鎖能力 | 富士 / 理光風格方案 | 指定韌體需求 |
|---|---|---|---|---|---|---|
| **A7 IV** | `ILCE-7M4` | Gen 4 / BIONZ XR | ✅ 4K / 5.7K 3:2（RAM 純記憶體）<br>⚡ 選配持久擴充：3.5K/5.8K/RAW/17³ LUT | Service Mode（語言、PAL/NTSC、快門數、`Backup.bin`） | 17³ / 33³ `.cube` LUT（透過擴充支援原生 17³ LUT） | Open Gate / 擴充：**FW 6.02**<br>Service Mode：任意版本 |
| **A7C II** | `ILCE-7CM2` | Gen 5 / BIONZ XR | ✅ 4K / 5.7K 3:2（RAM 純記憶體） | Service Mode（`palNtscSelectorXR`、語言、日版中文字型還原） | ✅ **原生 `.a7look` 創意外觀**（5×9×9 YCbCr 3D 表）+ `.cube` | Open Gate / `.a7look`：**FW 2.01**<br>Service Mode：任意版本 |
| **A7S III** | `ILCE-7SM3` | Gen 4 / BIONZ XR | ✅ 3840×2560 23.98p（RAM 純記憶體）<br>⚡ 選配快門角度 PoC（5.6°–360°） | Service Mode（語言、PAL/NTSC、快門數、`Backup.bin`） | 17³ / 33³ `.cube` LUT | Open Gate / 快門角度：**FW 5.01**<br>Service Mode：任意版本 |
| **A7 III** | `ILCE-7M3` | Gen 3 / BIONZ X (簽章) | ❌ 硬體 DSP 不支援 | Service Mode（解除 30 分鐘、語言、PAL/NTSC）+ RAM 10-bit / 快門音 | RAM 注入 LUT + 17³ / 33³ `.cube` | RAM 模組：**FW 4.04**<br>Service Mode：任意版本 |
| **A7R III** | `ILCE-7RM3` | Gen 3 / BIONZ X (簽章) | ❌ 硬體 DSP 不支援 | Service Mode（解除 30 分鐘、語言、PAL/NTSC、`Backup.bin`） | 17³ / 33³ `.cube` LUT | Service Mode：任意版本 |
| **A7R II** | `ILCE-7RM2` | Gen 2 / CXD90014 (PMCA) | ❌ 硬體 DSP 不支援 | ✅ 完整 PMCA 越獄（`OpenMemories-Tweak`、無限錄影、全語言、Telnet/ADB、SWD 救磚） | ✅ 永久 NVRAM **Recipe Lab v3** + 即時 10-bit **`sonyalpha-film` `.bin`** | ISP 進階模式：**FW 4.01**<br>NVRAM / PMCA：任意版本 |
| **A7 II** | `ILCE-7M2` | Gen 2 / CXD90014 (PMCA) | ❌ 硬體 DSP 不支援 | ✅ 完整 PMCA 越獄（同 A7R II，支援 SWD 救磚） | ✅ 永久 NVRAM **Recipe Lab v3** + 即時 10-bit **`sonyalpha-film` `.bin`** | ISP 進階模式：**FW 4.01**<br>NVRAM / PMCA：任意版本 |
| **A7S II** | `ILCE-7SM2` | Gen 2 / CXD90014 (PMCA) | ❌ 硬體 DSP 不支援 | ✅ 完整 PMCA 越獄（同 A7R II） | ✅ 永久 NVRAM **Recipe Lab v3** + 即時 10-bit **`sonyalpha-film` `.bin`** | ISP 進階模式：**FW 3.01**<br>NVRAM / PMCA：任意版本 |

---

## 二、快速開始與環境準備

本工具的 Python CLI（`a7ultra`）僅使用 **Python 3 標準函式庫**，無需安裝任何第三方 pip 套件。

```bash
# 1. 檢視所有 8 款機型能力矩陣
python3 -m a7ultra matrix

# 2. 檢視特定機型詳細資料（支援縮寫如 a7iv, a7c2, a7s3, a7r2, a7m3）
python3 -m a7ultra inspect a7cii

# 3. 列出所有已驗證且鎖定 SHA 的上游工具模組
python3 -m a7ultra adapter list
```

> **USB 連線提示**：連接電腦前，請將相機設為 **USB 連線模式：大量儲存（Mass Storage）或 MTP**，並確保電池電量高於 **50%**，使用具備穩定資料傳輸能力的原裝或高品質 USB-C 傳輸線。

---

## 三、Open Gate 片門全開設定教學（A7 IV / A7C II / A7S III）

### 為什麼優先推薦「純 RAM 記憶體注入（RAM-Only）」？

相較於直接刷寫 `BODYDATA.DAT` 持久韌體，**ArcaneLantern 系列的純 RAM 注入方案**僅在記憶體中透過 `libJit.so` 暫時啟用 Open Gate，**不會改寫 eMMC / NOR Flash**。若出現異常或想還原原廠狀態，只要**關閉電源並拔除電池 10 秒**即可 100% 恢復原廠。

### 操作前必做：韌體版本安全閘門檢查

```bash
# A7 IV（必須為 FW 6.02）
python3 -m a7ultra opengate a7iv --fw 6.02 --dry-run

# A7C II（必須為 FW 2.01）
python3 -m a7ultra opengate a7cii --fw 2.01 --dry-run

# A7S III（必須為 FW 5.01）
python3 -m a7ultra opengate a7siii --fw 5.01 --dry-run
```

若版本不符（例如 A7 IV 為 `6.01`），安全閘門會**強制阻擋**並拒絕產生寫入指令，防止錯誤位址寫入導致當機或異常。

### 下載對應上游 Adapter

```bash
# A7 IV RAM-only Open Gate (GPL-3.0)
python3 -m a7ultra adapter fetch a7iv-open-gate-test --dry-run

# A7C II RAM-only Open Gate (GPL-3.0, 支援 Windows / macOS / Linux / Android OTG)
python3 -m a7ultra adapter fetch a7cii-open-gate-test --dry-run

# A7S III RAM-only Open Gate (GPL-3.0)
python3 -m a7ultra adapter fetch a7siii-open-gate-test --dry-run
```

移除 `--dry-run` 即可將已鎖定版本（pinned commit）之上游工具下載至 `.a7ultra_cache/`。

### 各機型注意事項

- **A7 IV（FW 6.02）**：
  - 純 RAM 支援 4K（`3840×2560`）與 5.7K（`5760×3840`）3:2 Open Gate、變形鏡頭反擠壓（De-Squeeze）選單、Big 6 介面。
  - 若需要持久化的 5.8K 50p、4K60 全片幅、USB-C SSD 內錄 RAW（`.SRAW v3`）與原生 17³ 3D LUT，可評估 `xcsilent/a7iv-video-extensions`（Apache-2.0），但**屬於持久刷機，務必先備份完整 eMMC / CP NOR 並準備 RP2040-Zero 救磚線**。
- **A7C II（FW 2.01）**：
  - 支援 Windows / macOS / Linux（Nix）/ Android OTG。
  - 腳本內建 `collect_camera_info` 與嚴格位元組檢查（byte-guard），若區域子版本位元組不符會安全中止，不會盲寫。
- **A7S III（FW 5.01）**：
  - 硬體驗證 `3840×2560 23.98p` Open Gate 與 3:2 螢幕顯示。
  - **注意**：目前 60p 模式會導致相機當機；從拍照切回錄影時若即時預覽異常，短錄 1 秒即可恢復；切勿在熱開機混合狀態下重複注入。

---

## 四、越獄 / PMCA / Service Mode 設定指南

### 1. 執行安全檢查與流程規劃

```bash
# Gen 2 PMCA 機身（如日版 A7R II）
python3 -m a7ultra jailbreak a7r2 --region JP --dry-run

# Gen 3 簽章機身（如 A7 III）
python3 -m a7ultra jailbreak a7m3 --fw 4.04 --dry-run

# Gen 5 BIONZ XR 機身（如日版 A7C II）
python3 -m a7ultra jailbreak a7cii --region JP --dry-run
```

### 2. 日版機身（JP Region）解鎖中文必看警告

日版 Sony 相機出廠時常缺少簡體 / 繁體中文字型檔。若直接透過 Service Mode 解鎖所有語言，當你在選單捲動到「中文」時，**相機將立即重開機甚至陷入異常**。

**正確順序**：
1. 先備份相機設定記憶體（`Backup.bin`）。
2. 使用 `pmca-re-reloaded` 執行中文字型還原（需準備官方多語系韌體檔）：
   ```bash
   pmca-console fonts --restore <official_fw_dir>
   ```
3. 確認字型就緒後，再啟用多語言解鎖（`language`）。

### 3. Gen 2 PMCA 機身（A7R II / A7 II / A7S II）安裝 APK 防變磚必檢

A7R II 等機身的 `ScalarALauncher` 只能將啟動圖示轉型為 `BitmapDrawable`。若 APK 內含有 XML 向量圖示（如 `ic_launcher.xml`）而缺少 PNG 圖示，安裝後會觸發**開機無限重啟（Bootloop）**！

**安裝任何第三方 PMCA APK 前，務必執行本工具內建的預檢**：

```bash
python3 -m a7ultra safety check-apk /path/to/your-app.apk
```

確認回報 `OK` 後，再透過 `pmca-re-reloaded` 安裝 `OpenMemories-Tweak`、Recipe Lab 或 `sonyalpha-film`。

---

## 五、富士（Fujifilm）& 理光（Ricoh GR）16 款膠片模擬工作流

Sony A7 Ultra 內建 **16 款精心調校的經典膠片配方**（10 款富士 + 6 款理光 GR），由單一色彩數學模型驅動，並支援 **4 種格式編譯輸出**，覆蓋從 A7 II 到 A7C II 的全世代機身。

### 1. 檢視全部 16 款配方

```bash
# 列出全部 16 款
python3 -m a7ultra film list

# 僅列出富士配方（10 款）
python3 -m a7ultra film list --brand "Fujifilm"

# 僅列出理光 GR 配方（6 款）
python3 -m a7ultra film list --brand "Ricoh GR"
```

| 品牌 | 配方 ID | 英文名稱 | 繁體中文名稱 |
|---|---|---|---|
| Fujifilm | `fuji-classic-chrome` | Classic Chrome | 經典正片 |
| Fujifilm | `fuji-classic-neg` | Classic Neg | 經典負片 |
| Fujifilm | `fuji-classic-cuban-neg` | Classic Cuban Neg | 古巴經典負片 |
| Fujifilm | `fuji-nostalgic-neg` | Nostalgic Neg | 懷舊負片 |
| Fujifilm | `fuji-reala-ace` | Reala Ace | 真實負片 |
| Fujifilm | `fuji-velvia` | Velvia | 鮮豔正片 |
| Fujifilm | `fuji-provia` | Provia | 標準正片 |
| Fujifilm | `fuji-astia` | Astia | 柔和正片 |
| Fujifilm | `fuji-eterna` | Eterna | 電影底片 |
| Fujifilm | `fuji-acros-r` | Acros +R | 黑白紅濾鏡 |
| Ricoh GR | `ricoh-gr-positive` | GR Positive Film | 理光正片 |
| Ricoh GR | `ricoh-gr-negative` | GR Negative Film | 理光負片 |
| Ricoh GR | `ricoh-gr-hi-bw` | GR Hi-Contrast B&W | 理光高反差黑白 |
| Ricoh GR | `ricoh-gr-bleach-bypass` | GR Bleach Bypass | 理光跳漂 |
| Ricoh GR | `ricoh-gr-retro` | GR Retro | 理光復古 |
| Ricoh GR | `ricoh-gr-cross-process` | GR Cross Process | 理光負片正沖 |

### 2. 編譯與匯出配方

```bash
# 匯出單一配方（支援 cube17 / cube33 / a7look / recipe-lab / pmca-bin / all）
python3 -m a7ultra film export fuji-classic-neg --format all --out ./my_looks

# 一次編譯全部 16 款配方至 presets/（含 SHA-256 manifest.json）
python3 -m a7ultra film compile-all --out presets
```

### 3. 各世代機身匯入方式

#### A. BIONZ XR 原生創意外觀 — A7C II（FW 2.01）使用 `.a7look`
- 輸出位置：`presets/a7look/<recipe_id>.a7look`
- 結構：`a7c2-creative-look/1` JSON 格式，內含 `native-5x9x9-s7-planar`（405×3 = 1215 bytes，範圍 `[-64, 63]`）之 YCbCr 3D 色彩修正表。
- 匯入方式：配合 `YuuLuo/a7c2-camera-tools`（GPL-3.0）或 `QAQLeonard/a7c2-tools`（PolyForm Noncommercial）將 `.a7look` 寫入 A7C II 機身擴充創意外觀槽位，拍照與錄影皆可直出 JPEG/HEIF。

#### B. 全世代通用 3D LUT — A7 IV / A7C II / A7S III / A7 III / A7R III 使用 `.cube`
- 輸出位置：`presets/cube_17/<recipe_id>.cube`（亦可透過 `--format cube33` 產生 33³ 高精度 LUT）。
- 匯入方式：
  - **BIONZ XR 機身**：透過 `pmca-re-reloaded` 記憶卡頁面或直接複製至 SD 卡 `/PRIVATE/SONY/PRO/LUT/`（檔名請維持 ASCII 英數，且總數不超過 64 個），於機身「管理使用者 LUT」匯入，搭配 S-Log3 / PPLUT 或「載入外部 LUT 預覽」。
  - **A7 IV 6.02 擴充使用者**：可直接搭配原生 17³ 3D LUT 功能使用。
  - **後期剪輯軟體**：完全相容 DaVinci Resolve、Lightroom、Final Cut Pro、Premiere Pro。

#### C. PMCA / BIONZ X 永久直出 — A7R II / A7 II / A7S II 使用 Recipe Lab v3（`.txt`）
- 輸出位置：`presets/pmca_recipe_lab/<recipe_id>.txt`
- 原理：符合 `voxivoid/recipe-lab-sony-pmca` `format: 3` 規範，透過 `NativeBackup` 寫入相機 NVRAM 風格 / 白平衡偏移 / DRO / 相片效果參數。
- 優點：**零變磚風險、無韌體版本鎖定、關閉 App 與重開機後依然永久生效**，支援所有拍照模式直出 JPEG。

#### D. PMCA / BIONZ X 即時 10-bit 色彩矩陣 — A7R II / A7 II / A7S II 使用 `sonyalpha-film`（`.bin`）
- 輸出位置：`presets/pmca_lut_bin/<recipe_id>.bin`
- 原理：Big-Endian 4136 位元組二進位快取檔（版本 `1` + 1024 點單調 10-bit Gamma 曲線 + 3×3 Q10 RGB 矩陣），由 `jegly/sonyalpha-film` 透過 Sony 官方 Scalar `setExtendedGammaTable` + `setRGBMatrix` API 即時載入。
- 優點：不鎖定韌體版本、退出 App 自動還原原廠設定、色彩還原度高於純 NVRAM 風格微調。

---

## 六、常見問題與安全提醒

1. **為什麼 A7 III / A7R III / A7R II 無法開啟 Open Gate？**
   Open Gate 需要影像處理管線支援 3:2 全感測器讀出與對應解析度編碼（目前僅 BIONZ XR 世代的 A7 IV / A7C II / A7S III 具備可修補的 3:2 讀出路徑）。本工具對不支援機型一律誠實標示 `False`，絕不提供虛假選項。
2. **使用 Open Gate 後想恢復原廠怎麼辦？**
   若使用推薦的 RAM-only 方案，關機後**拔除電池靜置 10 秒**即可完全清除記憶體修補。
3. **發生任何異常或變磚風險時怎麼辦？**
   請立即停止重複刷寫，參閱 [防變磚與救磚安全手冊 (SAFETY_AND_RECOVERY.md)](SAFETY_AND_RECOVERY.md) 進行排查或依指示進入復原流程。
