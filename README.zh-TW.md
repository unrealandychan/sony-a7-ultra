[English](README.md) | **繁體中文** | [简体中文](README.zh-CN.md)

# ⚡ Sony A7 Ultra v1.1

**跨世代 Sony Alpha 微單全能工具包 — RAM-Only Open Gate 片門全開 · 越獄 / PMCA / Service Mode · 富士 & 理光 GR 16 款膠片模擬三後端引擎 · 本地暗房 Web Studio**

<p align="left">
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/License-MIT-2ea44f?style=flat-square" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20stdlib%20zero--deps-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3 stdlib zero-deps">
  <img src="https://img.shields.io/badge/Core-Rust%20pmca--re--reloaded-dea584?style=flat-square&logo=rust&logoColor=white" alt="Rust pmca-re-reloaded core">
  <img src="https://img.shields.io/badge/Models-14%20Sony%20Alpha-111111?style=flat-square" alt="14 Sony Alpha Models">
  <img src="https://img.shields.io/badge/Film%20Engine-16%20Fuji%20%26%20Ricoh%20GR-e05d44?style=flat-square" alt="16 Fuji & Ricoh GR Recipes">
</p>

> ⚠️ **僅供教育與研究用途聲明（Educational Use Only）**：本專案**僅供教育學習、學術交流與技術研究用途**，嚴禁任何商業用途。請勿用於關鍵任務或不可承擔風險的設備；任何相機設定調整或實驗操作均由使用者自行承擔風險與法律責任。
>
> 📖 **完整操作手冊**：[docs/A7_ULTRA_GUIDE.zh-TW.md](docs/A7_ULTRA_GUIDE.zh-TW.md)
> 🛡️ **防變磚與救磚手冊**：[docs/SAFETY_AND_RECOVERY.md](docs/SAFETY_AND_RECOVERY.md)
> 🌐 **英文旗艦文件**：[README_A7_ULTRA.md](README_A7_ULTRA.md) · **上游核心專案**：[`masterflai/pmca-re-reloaded`](README.md) (MIT)

---

## ✨ v1.1 核心亮點

- **🎬 RAM-Only Open Gate 片門全開**：支援 **A7 IV / A7C II / A7S III / A7R V / FX3 / FX30 / A6700**，僅載入記憶體運行、不改寫機身韌體，關機拔電池即恢復原廠狀態，大幅降低刷機風險。
- **🔓 越獄 / PMCA / Service Mode 全世代整合**：基於 Rust [`pmca-re-reloaded`](README.md) 核心，支援 Gen 2（PMCA 完整 App 安裝 / `OpenMemories-Tweak` / Telnet & ADB）至 Gen 3–5（Service Mode 解除錄影時長限制、多國語言、PAL/NTSC、設定記憶體備份與還原）。
- **🎞️ 16 款富士 & 理光 GR 膠片風格三後端編譯器**：內建 10 款 Fujifilm + 6 款 Ricoh GR 經典配方，一鍵編譯至四大格式：
  1. **`.cube` 17³ / 33³ 3D LUT**（全系列機身監看 LUT、A7 IV 原生 17³ 擴充、DaVinci / Lightroom 後製）
  2. **`.a7look` 5×9×9 YCbCr**（A7C II 原生創意外觀 Creative Look）
  3. **Recipe Lab v3 `.txt`**（A7R II / A7 II / A7S II PMCA NVRAM 永久寫入）
  4. **`sonyalpha-film` `.bin`**（A7R II / A7 II / A7S II 即時 10-bit Gamma + 3×3 Q10 矩陣）
- **🔄 自訂 `.cube` 跨代轉換器** (`python3 -m a7ultra lut convert`)：把你手邊任意 17³ / 33³ / 65³ `.cube` LUT 自動轉換為 A7C II `.a7look`、PMCA `sonyalpha-film` `.bin`（純 Python 最小平方法分解 Gamma + 3×3 矩陣）或 17³ 機身專用 `.cube`。
- **🖥️ 本地暗房 Web Studio 預覽工具** (`python3 -m a7ultra studio`)：純 Python 標準庫驅動、零外部依賴的本地暗房網頁工作室，支援 **繁體中文 / 简体中文 / English** 即時切換，內建圖片上傳與 Before/After 分割對比滑桿、16 款膠片即時預覽下載、14 款機型能力矩陣篩選與互動式防變磚任務規劃器。
- **📷 零依賴 EXIF 快門數與機身診斷** (`python3 -m a7ultra shutter`)：純 Python 解析 Sony JPEG / ARW 內建 EXIF 與加密 MakerNote（Tag `0x9050`），一秒讀取機械快門次數、韌體版本、鏡頭型號，並自動比對對應機型的 Sony A7 Ultra 可用能力。
- **📦 一鍵 SD 卡打包工具** (`python3 -m a7ultra pack`)：依照指定機型自動建立可直接複製到記憶卡的資料夾結構（`LUTS/`、`a7look/`、`RECIPES/`），附帶中英雙語機身載入說明與 `SHA256SUMS.txt` 校驗檔。
- **🛡️ 硬核防變磚守門員** (`safety`)：嚴格韌體版本鎖（FW Lock）、PMCA APK XML 圖示開機迴圈檢查（`safety check-apk`，防 ScalarALauncher 崩潰）、日版機身中文字體缺失防護警告，以及 RP2040 SWD / Fastboot 硬體救磚指引。

---

## 📊 支援機型能力矩陣（14 款 Sony Alpha 機型）

| 機型 | 型號代碼 | 世代 / 處理器 | Open Gate 片門全開 | 越獄 / 解鎖 / Service Mode | 富士 & 理光膠片引擎後端 | 建議韌體版本 (FW) |
|---|---|---|---|---|---|---|
| **A7 IV** | `ILCE-7M4` | Gen 4 · BIONZ XR | ✅ 4K / 5.7K 3:2 (RAM-only) + 選配持久擴充/RAW | Service Mode (`language`, `palNtsc`, 快門數, `Backup.bin`) | 17³ / 33³ `.cube` LUT（+ 擴充原生 17³） | `6.02` (OpenGate/Ext) · 任意 (Service) |
| **A7C II** | `ILCE-7CM2` | Gen 5 · BIONZ XR | ✅ 4K / 5.7K 3:2 (RAM-only) | Service Mode (`palNtscSelectorXR`, `language`, 日版中文字體還原) | ✅ **原生 `.a7look`** (5×9×9 YCbCr) + `.cube` | `2.01` (OpenGate/`.a7look`) · 任意 (Service) |
| **A7S III** | `ILCE-7SM3` | Gen 4 · BIONZ XR | ✅ 3840×2560 23.98p (RAM-only) + 快門角度 PoC | Service Mode (`language`, `palNtsc`, 快門數, `Backup.bin`) | 17³ / 33³ `.cube` LUT | `5.01` (OpenGate/快門角度) · 任意 (Service) |
| **A7R V** | `ILCE-7RM5` | Gen 5 · BIONZ XR | ✅ RAM-only OpenGate + Custom FW FL2/FL3 & Waveform V2 | Service Mode (`pmca-re-reloaded`) + Custom FW | 17³ / 33³ `.cube` LUT | 依上游 Kit 鎖定 · 任意 (Service) |
| **A7 III** | `ILCE-7M3` | Gen 3 · BIONZ X (簽章) | ❌ 硬體 DSP 不支援 | Service Mode (`recLimit`, `language`, `palNtsc`) + RAM 10-bit/LUT | RAM LUT + 17³ / 33³ `.cube` | `4.04` (RAM 模組) · 任意 (Service) |
| **A7R III** | `ILCE-7RM3` | Gen 3 · BIONZ X (簽章) | ❌ 硬體 DSP 不支援 | Service Mode (`recLimit`, `language`, `palNtsc`, `Backup.bin`) | 17³ / 33³ `.cube` LUT | 任意 (Service) |
| **A7R IV** | `ILCE-7RM4` | Gen 3 · BIONZ X (簽章) | ❌ 硬體 DSP 不支援 | Service Mode (`pmca-re-reloaded`) | 17³ / 33³ `.cube` LUT | 任意 (Service) |
| **A7C** | `ILCE-7C` | Gen 3 · BIONZ X (簽章) | ❌ 硬體 DSP 不支援 | Service Mode (`recLimit`, `language`, `palNtscSelector`) | 17³ / 33³ `.cube` LUT | 任意 (Service) |
| **A7R II** | `ILCE-7RM2` | Gen 2 · CXD90014 (PMCA) | ❌ 硬體 DSP 不支援 | ✅ 完整 PMCA (`OpenMemories-Tweak`, Telnet/ADB, SWD 救磚) | ✅ 永久 **Recipe Lab v3** + 即時 **`sonyalpha-film` `.bin`** | `4.01` (ISP/SWD) · 任意 (PMCA/NVRAM) |
| **A7 II** | `ILCE-7M2` | Gen 2 · CXD90014 (PMCA) | ❌ 硬體 DSP 不支援 | ✅ 完整 PMCA (`OpenMemories-Tweak`, Telnet/ADB, SWD 救磚) | ✅ 永久 **Recipe Lab v3** + 即時 **`sonyalpha-film` `.bin`** | `4.01` (ISP/SWD) · 任意 (PMCA/NVRAM) |
| **A7S II** | `ILCE-7SM2` | Gen 2 · CXD90014 (PMCA) | ❌ 硬體 DSP 不支援 | ✅ 完整 PMCA (`OpenMemories-Tweak`, Telnet/ADB) | ✅ 永久 **Recipe Lab v3** + 即時 **`sonyalpha-film` `.bin`** | `3.01` (ISP) · 任意 (PMCA/NVRAM) |
| **FX3** | `ILME-FX3` | Gen 4 · BIONZ XR | ✅ RAM-only OpenGate (`fx3-open-gate-test`) | Service Mode (`pmca-re-reloaded`) | 17³ / 33³ `.cube` LUT | 依上游 Kit 鎖定 · 任意 (Service) |
| **FX30** | `ILME-FX30` | Gen 5 · BIONZ XR | ✅ RAM-only OpenGate + `Himpq/Pilot` SD 執行期模組 | Service Mode + `Pilot` SD 模組 | 17³ / 33³ `.cube` LUT | `6.01` (Pilot) · 任意 (Service) |
| **A6700** | `ILCE-6700` | Gen 5 · BIONZ XR | ✅ RAM-only OpenGate + `Himpq/Pilot` SD 執行期模組 | Service Mode + `Pilot` SD 模組 | 17³ / 33³ `.cube` LUT | `2.00` (Pilot 實測) · 任意 (Service) |

---

## 🎞️ 內建 16 款富士 & 理光 GR 膠片風格配方

| 配方 ID | 品牌 | 風格名稱 | 適用題材 |
|---|---|---|---|
| `fuji-classic-chrome` | Fujifilm | 經典正片 (Classic Chrome) | 紀實 / 街拍 |
| `fuji-classic-neg` | Fujifilm | 經典負片 (Classic Neg) | 底片感 / 街頭人文 |
| `fuji-classic-cuban-neg` | Fujifilm | 古巴負片 (Classic Cuban Neg) | 暖調街拍 / 雜誌感 |
| `fuji-nostalgic-neg` | Fujifilm | 懷舊負片 (Nostalgic Neg) | 美國新彩色 / 人像 |
| `fuji-reala-ace` | Fujifilm | 真實負片 (REALA ACE) | 真實還原 / 全能日常 |
| `fuji-velvia` | Fujifilm | 鮮豔正片 (Velvia) | 風景 / 高飽和幻燈片 |
| `fuji-provia` | Fujifilm | 標準正片 (PROVIA) | 標準均衡 |
| `fuji-astia` | Fujifilm | 柔和正片 (ASTIA) | 人像 / 柔和膚色 |
| `fuji-eterna` | Fujifilm | 電影風格 (ETERNA) | 電影感 / 錄影 |
| `fuji-acros-r` | Fujifilm | ACROS 紅鏡黑白 (ACROS+R) | 藝術黑白 / 高微反差 |
| `ricoh-gr-positive` | Ricoh GR | 理光 GR 正片 (Positive Film) | 標誌性街拍濃郁色調 |
| `ricoh-gr-negative` | Ricoh GR | 理光 GR 負片 (Negative Film) | 日常街頭低對比 |
| `ricoh-gr-hi-bw` | Ricoh GR | 理光 GR 高反差黑白 (Hi-Contrast B&W) | 森山大道式硬派黑白 |
| `ricoh-gr-bleach-bypass` | Ricoh GR | 理光 GR 跳漂 (Bleach Bypass) | 電影冷峻 / 低飽和金屬感 |
| `ricoh-gr-retro` | Ricoh GR | 理光 GR 復古 (Retro) | 懷舊褪色感 |
| `ricoh-gr-cross-process` | Ricoh GR | 理光 GR 正負逆沖 (Cross Process) | 實驗性 / Lo-Fi 偏色 |

---

## 🚀 快速開始 (Quick Start)

**零外部依賴**（僅需 Python 3.10+ 標準庫，無需 `pip install`）：

```bash
# 1. 查看 14 款 Sony Alpha 完整能力矩陣（支援 --json 供腳本串接）
python3 -m a7ultra matrix
python3 -m a7ultra inspect a7iv
python3 -m a7ultra inspect a6700

# 2. 啟動本地暗房 Web Studio（瀏覽器即時預覽 16 款膠片 + 一鍵下載 + 任務規劃）
python3 -m a7ultra studio --port 8765 --open

# 3. 讀取相片 EXIF 機械快門數與機身能力診斷（支援 JPEG / ARW）
python3 -m a7ultra shutter /path/to/DSC00001.JPG

# 4. 匯出富士 & 理光 GR 膠片風格至所有機身格式（.cube / .a7look / Recipe Lab / .bin）
python3 -m a7ultra film list
python3 -m a7ultra film export fuji-classic-chrome --format all --out ./exported_looks
python3 -m a7ultra film compile-all --out presets

# 5. 將任意自訂 .cube LUT 跨代轉換為 A7C II (.a7look)、PMCA (.bin) 或 17³ .cube
python3 -m a7ultra lut convert ./my_custom.cube --to all --out ./converted_luts

# 6. 一鍵建立指定機型專屬的 SD 卡打包資料夾（含 SHA256SUMS 校驗）
python3 -m a7ultra pack a7cii --out ./sd_pack_a7cii
python3 -m a7ultra pack a7r2 --out ./sd_pack_a7r2 --recipes fuji-classic-neg,ricoh-gr-positive

# 7. 防變磚安全檢查：Open Gate 韌體版本鎖 / 越獄日版中文字體檢查 / PMCA APK 防開機迴圈檢查
python3 -m a7ultra opengate a7iv --fw 6.02 --dry-run
python3 -m a7ultra jailbreak a7cii --region JP --dry-run
python3 -m a7ultra safety check-apk /path/to/app.apk

# 8. 列出並檢視鎖定 Commit SHA 的上游外部配接器（完整保留授權邊界）
python3 -m a7ultra adapter list
python3 -m a7ultra adapter fetch a7iv-open-gate-test --dry-run
```

---

## 🏗️ 系統架構

```mermaid
flowchart TD
    CLI["a7ultra CLI & Web Studio (Python 3 stdlib · MIT)"]
    REG["Camera & Adapter Registry (14 Sony Alpha Models · Pinned SHAs)"]
    SAFE["Anti-Brick Safety Engine (FW Lock · APK XML Check · JP Font Guard)"]
    ADAPT["Upstream Adapter Orchestrator (Out-of-Process Fetch & Plan)"]
    FILM["Unified Film Engine (16 Fuji & Ricoh GR Recipes + Custom .cube Converter)"]
    TOOLS["Diagnostics & Packaging (Zero-Dep EXIF Shutter · SD Card Packager)"]

    CLI --> REG
    CLI --> SAFE
    CLI --> ADAPT
    CLI --> FILM
    CLI --> TOOLS

    ADAPT --> PMCA["Core: pmca-re-reloaded (MIT · Rust)"]
    ADAPT --> OG["RAM OpenGate: ArcaneLantern Kits (GPL-3.0)"]
    ADAPT --> EXT["A7IV Ext / A7R V CFW / Pilot SD (Apache-2.0 / GPL-3.0)"]
    ADAPT --> REC["Recovery: SWD / Fastboot Refs (MIT)"]

    FILM --> CUBE[".cube 17³/33³ 3D LUT (All Bodies / NLE)"]
    FILM --> A7LOOK[".a7look 5×9×9 YCbCr (A7C II 2.01)"]
    FILM --> RLAB["Recipe Lab v3 .txt (PMCA NVRAM)"]
    FILM --> SBIN["sonyalpha-film .bin (PMCA 10-bit Gamma + 3×3 Q10)"]
```

---

## 🛡️ 硬核防變磚安全機制

在執行任何進階操作前，請務必閱讀 [docs/SAFETY_AND_RECOVERY.md](docs/SAFETY_AND_RECOVERY.md)：

1. **嚴格韌體版本鎖（Strict FW Lock）**：`opengate` 與高風險擴充模組會強制比對機身韌體版本（例如 A7 IV 僅允許 `6.02`、A7C II 僅允許 `2.01`、A7S III 僅允許 `5.01`），版本不符立即阻擋，避免記憶體位址偏移造成異常。
2. **PMCA APK 防開機迴圈檢查（`safety check-apk`）**：安裝第三方 APK 至 A7R II / A7 II / A7S II 前，自動掃描 AndroidManifest 與資源檔，攔截會導致 `ScalarALauncher` 崩潰陷入無限重開機的 XML 向量圖示（Adaptive / Vector Icon）。
3. **日版機身中文字體防護（JP CN-Font Guard）**：解鎖日版機身多國語言時自動警告並提醒透過 `pmca-console fonts --restore` 從官方韌體補齊缺失的中文字型，避免切換中文選單時當機重啟。
4. **硬體救磚指引**：內建 RP2040 SWD 除錯器救磚（A7R II / A7 II）與 Fastboot 還原參考路徑。

---

## 📜 上游專案致謝與開源授權邊界

Sony A7 Ultra 嚴格維護 **MIT 核心** 與 **GPL-3.0 / Apache-2.0 / PolyForm Noncommercial** 上游專案之間的授權邊界：授權不相容的第三方工具**絕不直接併入 MIT 核心原始碼**，而是以可選的外部配接器（External Adapter）方式按需取得並明確標示原始授權與鎖定 Commit SHA。

| 上游專案 | 用途 | 支援機型 / 韌體 | 鎖定 Commit SHA | 授權條款 | 整合邊界 |
|---|---|---|---|---|---|
| [`masterflai/pmca-re-reloaded`](https://github.com/masterflai/pmca-re-reloaded) | Rust PMCA / Service-Mode 核心、備份、隱藏設定、中文字體還原 | 全系列 Alpha (Gen 1–5) | `c4d6ff2354130fb9b19a90a30bc5c74a58963d34` | **MIT** | Base Fork (核心) |
| [`ma1co/OpenMemories-Tweak`](https://github.com/ma1co/OpenMemories-Tweak) | 機身端 PMCA 解鎖介面、Telnet / ADB | A7R II, A7 II, A7S II (PMCA) | `d1acfe8dba7e8cfb1d6faf69549adfbf090dca09` | **MIT** | 外部配接器 |
| [`PrintStructor/sony-cxd90014-swd-recovery`](https://github.com/PrintStructor/sony-cxd90014-swd-recovery) | RP2040 SWD 救磚與 APK 檢查邏輯 | A7R II 4.01, A7 II 4.01 | `cd017e6a977f4202c9b8802dd36ddd5b4c6dee3c` | **MIT** | 外部配接器 / 參考 |
| [`ArcaneLantern/a7iv-open-gate-test`](https://github.com/ArcaneLantern/a7iv-open-gate-test) | RAM-only 4K/5.7K 3:2 Open Gate | A7 IV (`6.02`) | `0d7753f2a18b070d534b4029c8f45c7bbf0d8444` | **GPL-3.0** | 獨立程序配接器 |
| [`ArcaneLantern/a7cii-open-gate-test`](https://github.com/ArcaneLantern/a7cii-open-gate-test) | RAM-only 4K/5.7K 3:2 Open Gate | A7C II (`2.01`) | `aba45c0091b6e0d58bb8120fce607fe62ee84b70` | **GPL-3.0** | 獨立程序配接器 |
| [`ArcaneLantern/a7siii-open-gate-test`](https://github.com/ArcaneLantern/a7siii-open-gate-test) | RAM-only 3840×2560 Open Gate | A7S III (`5.01`) | `84acf06169670f044bb26759d9977fa47113c9d4` | **GPL-3.0** | 獨立程序配接器 |
| [`ArcaneLantern/a7rv-open-gate-test`](https://github.com/ArcaneLantern/a7rv-open-gate-test) | RAM-only Open Gate | A7R V | 上游追蹤 | **GPL-3.0** | 獨立程序配接器 |
| [`ArcaneLantern/fx3-open-gate-test`](https://github.com/ArcaneLantern/fx3-open-gate-test) | RAM-only Open Gate | FX3 | 上游追蹤 | **GPL-3.0** | 獨立程序配接器 |
| [`ArcaneLantern/fx30-open-gate-test`](https://github.com/ArcaneLantern/fx30-open-gate-test) | RAM-only Open Gate | FX30 | 上游追蹤 | **GPL-3.0** | 獨立程序配接器 |
| [`ArcaneLantern/a6700-open-gate-test`](https://github.com/ArcaneLantern/a6700-open-gate-test) | RAM-only Open Gate | A6700 | 上游追蹤 | **GPL-3.0** | 獨立程序配接器 |
| [`Hearts-Ace/sony-a7r5-custom-firmware`](https://github.com/Hearts-Ace/sony-a7r5-custom-firmware) | A7R V Custom FW FL2/FL3 與 Waveform V2 | A7R V | `a6dec4bce5acfb8f12c6cd87169fda7704564b2a` | **GPL-3.0** | 獨立程序配接器 |
| [`Himpq/Pilot`](https://github.com/Himpq/Pilot) | SD 卡執行期擴充模組 | FX30 (`6.01`), A6700 (`2.00`) | `827b900199ba74097aa2d82a7f40c52d79c9abd2` | **GPL-3.0** | 獨立程序配接器 |
| [`xcsilent/a7iv-video-extensions`](https://github.com/xcsilent/a7iv-video-extensions) | 持久型 5.8K/4K60/RAW/17³ LUT + Android OTG | A7 IV (`6.02`) | `2dd44faff01ae769f516057d6a8d2d961d2ff92129eac7f5d1c1f00888e14cfc` | **Apache-2.0** | 獨立程序配接器 |
| [`shushu94088/A7M3-Extension-Toolbox`](https://github.com/shushu94088/A7M3-Extension-Toolbox) | RAM-only LUT 與快門音注入 | A7 III (`4.04`) | `3869f4f7f72382698e2827b43660377cddd3e577` | **GPL-3.0** | 獨立程序配接器 |
| [`amjadnab/a7iii-encoder-mods`](https://github.com/amjadnab/a7iii-encoder-mods) | RAM-only 10-bit / 高位元率錄影模組 | A7 III (`4.04`) | `7a755209879e6e9583dcb6e989e994bdb48761fc` | **GPL-3.0** | 獨立程序配接器 |
| [`tamamonoku/a7s3-shutter-angle-501`](https://github.com/tamamonoku/a7s3-shutter-angle-501) | RAM-only 快門角度 (5.6°–360°) PoC | A7S III (`5.01`) | `081377d10006efafc8c32f1ae5e73a7ef3c097f8` | **Other** | 獨立程序配接器 |
| [`voxivoid/recipe-lab-sony-pmca`](https://github.com/voxivoid/recipe-lab-sony-pmca) | 永久型 PMCA NVRAM 配方與 `rlisp` ISP | A7R II / A7 II / A7S II | `5b89933da7f555c3539742109ed7929d1dba45ad` | **GPL-3.0** | 格式規範 / 外部配接器 |
| [`jegly/sonyalpha-film`](https://github.com/jegly/sonyalpha-film) | 即時 10-bit Gamma + 3×3 RGB 矩陣 `.bin` | A7R II / A7 II / A7S II | `b28f00a657597ef11e4e20ac16ec03646c6afebc` | **GPL-3.0** | 格式規範 / 外部配接器 |
| [`YuuLuo/a7c2-camera-tools`](https://github.com/YuuLuo/a7c2-camera-tools) | 可重現的 A7C II 2.01 創意外觀工具 | A7C II (`2.01`) | `f124d87c26110a82db54775bfa64a0843ff21410` | **GPL-3.0** | 獨立程序配接器 |
| [`QAQLeonard/a7c2-tools`](https://github.com/QAQLeonard/a7c2-tools) | `.a7look` 創意外觀工具（非商業） | A7C II (`2.01`) | `781c369768e5b7ea005c168700d1eb7e832e2ca9` | **PolyForm-NC-1.0.0** | 選用外部參考 |

---

## 🧪 執行單元測試

```bash
python3 -m unittest discover -s tests -v
```

---

## 🤝 參與貢獻與免責聲明

- **貢獻方式**：歡迎透過 Issue 或 Pull Request 回報新機型實測結果、新增膠片配方、改進色彩科學或補充防變磚檢查規則。提交 PR 前請先執行 `python3 -m unittest discover -s tests -v`，並參考 [CONTRIBUTING.md](CONTRIBUTING.md)。
- **免責聲明**：本專案為獨立開源社群計畫，與 Sony Group Corporation 無任何關聯、贊助或背書。「Sony」、「Alpha / α」、「PlayMemories」、「Fujifilm」、「Ricoh GR」等名稱均為其各自擁有者之註冊商標，僅用於說明相容機型與色彩風格靈感。任何對相機設定記憶體、韌體或執行期記憶體之操作皆具潛在風險並可能影響原廠保固，請**務必先備份 `Backup.bin` 與 CAMSET**，並自行承擔使用風險。本軟體依 [LICENSE.txt](LICENSE.txt) 按「現狀」提供，不附帶任何明示或默示保證。
