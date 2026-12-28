[English](README.md) | [繁體中文](README.zh-TW.md) | **简体中文**

# ⚡ Sony A7 Ultra v1.1

**跨代索尼微单全能工具包 — RAM-Only 开门录制 (Open Gate) · 越狱 / PMCA / 工程模式 · 富士 & 理光 GR 16 款胶片模拟三后端引擎 · 本地暗房 Web Studio**

<p align="left">
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/License-MIT-2ea44f?style=flat-square" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20stdlib%20zero--deps-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3 stdlib zero-deps">
  <img src="https://img.shields.io/badge/Core-Rust%20pmca--re--reloaded-dea584?style=flat-square&logo=rust&logoColor=white" alt="Rust pmca-re-reloaded core">
  <img src="https://img.shields.io/badge/Models-14%20Sony%20Alpha-111111?style=flat-square" alt="14 Sony Alpha Models">
  <img src="https://img.shields.io/badge/Film%20Engine-16%20Fuji%20%26%20Ricoh%20GR-e05d44?style=flat-square" alt="16 Fuji & Ricoh GR Recipes">
</p>

> ⚠️ **仅供教育与研究用途声明（Educational Use Only）**：本项目**仅供教育学习、学术交流与技术研究用途**，严禁用于任何商业目的。请勿在关键任务或不可承担风险的设备上使用；任何相机参数调整或实验性操作均由使用者自行承担全部风险与责任。
>
> 📖 **繁体中文详细教程**：[docs/A7_ULTRA_GUIDE.zh-TW.md](docs/A7_ULTRA_GUIDE.zh-TW.md)
> 🛡️ **防变砖与救砖手册**：[docs/SAFETY_AND_RECOVERY.md](docs/SAFETY_AND_RECOVERY.md)
> 🌐 **英文旗舰文档**：[README_A7_ULTRA.md](README_A7_ULTRA.md) · **上游核心项目**：[`masterflai/pmca-re-reloaded`](README.md) (MIT)

---

## ✨ v1.1 核心亮点

- **🎬 RAM-Only 开门录制（Open Gate / 片门全开）**：支持 **A7 IV / A7C II / A7S III / A7R V / FX3 / FX30 / A6700**，仅在内存中加载运行、不改写机身闪存固件，关机扣电池即可恢复原厂状态，最大程度降低刷机变砖风险。
- **🔓 越狱 / PMCA / 工程模式（Service Mode）全代整合**：基于 Rust [`pmca-re-reloaded`](README.md) 核心，覆盖从二代机（PMCA 完整安装 App / `OpenMemories-Tweak` / Telnet & ADB）到三至五代机（工程模式解除 30 分钟录制时长限制、全语言解锁、PAL/NTSC 切换、设置内存备份与恢复）。
- **🎞️ 16 款富士 & 理光 GR 胶片模拟三后端编译器**：内置 10 款富士（Fujifilm）+ 6 款理光 GR（Ricoh GR）经典配方，一键编译输出四大格式：
  1. **`.cube` 17³ / 33³ 3D LUT**（全系机身监看 LUT、A7 IV 原生 17³ 扩展、达芬奇 / Lightroom 后期调色）
  2. **`.a7look` 5×9×9 YCbCr**（A7C II 原生创意外观 Creative Look）
  3. **Recipe Lab v3 `.txt`**（A7R II / A7 II / A7S II PMCA NVRAM 持久化写入）
  4. **`sonyalpha-film` `.bin`**（A7R II / A7 II / A7S II 实时 10-bit Gamma + 3×3 Q10 色彩矩阵）
- **🔄 自定义 `.cube` 跨代转换器** (`python3 -m a7ultra lut convert`)：将你手头任意 17³ / 33³ / 65³ `.cube` LUT 自动转换为 A7C II `.a7look`、PMCA `sonyalpha-film` `.bin`（纯 Python 最小二乘法拟合 Gamma 曲线与 3×3 矩阵）或机身专用 17³ `.cube`。
- **🖥️ 本地暗房 Web Studio 预览工具** (`python3 -m a7ultra studio`)：纯 Python 标准库驱动、零外部依赖的本地暗房网页工具，支持 **繁體中文 / 简体中文 / English** 一键切换，内置本地照片上传与 Before/After 滑动对比、16 款胶片实时预览与一键下载、14 款机型能力矩阵筛选及交互式防变砖任务规划器。
- **📷 零依赖 EXIF 快门数与机身诊断** (`python3 -m a7ultra shutter`)：纯 Python 解析索尼 JPEG / ARW 中的 EXIF 与加密 MakerNote（Tag `0x9050`），瞬间读取机械快门数、固件版本、镜头型号，并自动匹配该机型的 Sony A7 Ultra 可用功能。
- **📦 一键 SD 卡打包工具** (`python3 -m a7ultra pack`)：根据目标机型自动生成可直接拷入存储卡的目录结构（`LUTS/`、`a7look/`、`RECIPES/`），附带中英双语机内导入说明及 `SHA256SUMS.txt` 校验文件。
- **🛡️ 硬核防变砖守门员** (`safety`)：严格固件版本锁（FW Lock）、PMCA APK XML 图标防无限重启检测（`safety check-apk`，拦截会导致 `ScalarALauncher` 崩溃的矢量图标）、日版机身缺失中文字体告警，以及 RP2040 SWD / Fastboot 硬件救砖指引。

---

## 📊 支持机型能力矩阵（14 款索尼微单）

| 机型 | 型号代码 | 代际 / 处理器 | 开门录制 (Open Gate) | 越狱 / 解锁 / 工程模式 | 富士 & 理光胶片引擎后端 | 建议固件版本 (FW) |
|---|---|---|---|---|---|---|
| **A7 IV** | `ILCE-7M4` | Gen 4 · BIONZ XR | ✅ 4K / 5.7K 3:2 (RAM-only) + 可选持久扩展/RAW | Service Mode (`language`, `palNtsc`, 快门数, `Backup.bin`) | 17³ / 33³ `.cube` LUT（+ 扩展原生 17³） | `6.02` (OpenGate/Ext) · 任意 (Service) |
| **A7C II** | `ILCE-7CM2` | Gen 5 · BIONZ XR | ✅ 4K / 5.7K 3:2 (RAM-only) | Service Mode (`palNtscSelectorXR`, `language`, 日版中文字体补全) | ✅ **原生 `.a7look`** (5×9×9 YCbCr) + `.cube` | `2.01` (OpenGate/`.a7look`) · 任意 (Service) |
| **A7S III** | `ILCE-7SM3` | Gen 4 · BIONZ XR | ✅ 3840×2560 23.98p (RAM-only) + 快门角度 PoC | Service Mode (`language`, `palNtsc`, 快门数, `Backup.bin`) | 17³ / 33³ `.cube` LUT | `5.01` (OpenGate/快门角度) · 任意 (Service) |
| **A7R V** | `ILCE-7RM5` | Gen 5 · BIONZ XR | ✅ RAM-only OpenGate + 第三方固件 FL2/FL3 & 波形图 V2 | Service Mode (`pmca-re-reloaded`) + 第三方固件 | 17³ / 33³ `.cube` LUT | 按上游 Kit 锁定 · 任意 (Service) |
| **A7 III** | `ILCE-7M3` | Gen 3 · BIONZ X (签名) | ❌ 硬件 DSP 不支持 | Service Mode (`recLimit`, `language`, `palNtsc`) + RAM 10-bit/LUT | RAM LUT + 17³ / 33³ `.cube` | `4.04` (RAM 模块) · 任意 (Service) |
| **A7R III** | `ILCE-7RM3` | Gen 3 · BIONZ X (签名) | ❌ 硬件 DSP 不支持 | Service Mode (`recLimit`, `language`, `palNtsc`, `Backup.bin`) | 17³ / 33³ `.cube` LUT | 任意 (Service) |
| **A7R IV** | `ILCE-7RM4` | Gen 3 · BIONZ X (签名) | ❌ 硬件 DSP 不支持 | Service Mode (`pmca-re-reloaded`) | 17³ / 33³ `.cube` LUT | 任意 (Service) |
| **A7C** | `ILCE-7C` | Gen 3 · BIONZ X (签名) | ❌ 硬件 DSP 不支持 | Service Mode (`recLimit`, `language`, `palNtscSelector`) | 17³ / 33³ `.cube` LUT | 任意 (Service) |
| **A7R II** | `ILCE-7RM2` | Gen 2 · CXD90014 (PMCA) | ❌ 硬件 DSP 不支持 | ✅ 完整 PMCA (`OpenMemories-Tweak`, Telnet/ADB, SWD 救砖) | ✅ 持久化 **Recipe Lab v3** + 实时 **`sonyalpha-film` `.bin`** | `4.01` (ISP/SWD) · 任意 (PMCA/NVRAM) |
| **A7 II** | `ILCE-7M2` | Gen 2 · CXD90014 (PMCA) | ❌ 硬件 DSP 不支持 | ✅ 完整 PMCA (`OpenMemories-Tweak`, Telnet/ADB, SWD 救砖) | ✅ 持久化 **Recipe Lab v3** + 实时 **`sonyalpha-film` `.bin`** | `4.01` (ISP/SWD) · 任意 (PMCA/NVRAM) |
| **A7S II** | `ILCE-7SM2` | Gen 2 · CXD90014 (PMCA) | ❌ 硬件 DSP 不支持 | ✅ 完整 PMCA (`OpenMemories-Tweak`, Telnet/ADB) | ✅ 持久化 **Recipe Lab v3** + 实时 **`sonyalpha-film` `.bin`** | `3.01` (ISP) · 任意 (PMCA/NVRAM) |
| **FX3** | `ILME-FX3` | Gen 4 · BIONZ XR | ✅ RAM-only OpenGate (`fx3-open-gate-test`) | Service Mode (`pmca-re-reloaded`) | 17³ / 33³ `.cube` LUT | 按上游 Kit 锁定 · 任意 (Service) |
| **FX30** | `ILME-FX30` | Gen 5 · BIONZ XR | ✅ RAM-only OpenGate + `Himpq/Pilot` SD 卡运行时模块 | Service Mode + `Pilot` SD 模块 | 17³ / 33³ `.cube` LUT | `6.01` (Pilot) · 任意 (Service) |
| **A6700** | `ILCE-6700` | Gen 5 · BIONZ XR | ✅ RAM-only OpenGate + `Himpq/Pilot` SD 卡运行时模块 | Service Mode + `Pilot` SD 模块 | 17³ / 33³ `.cube` LUT | `2.00` (Pilot 实测) · 任意 (Service) |

---

## 🎞️ 内置 16 款富士 & 理光 GR 胶片模拟配方

| 配方 ID | 品牌 | 胶片风格名称 | 适用题材 |
|---|---|---|---|
| `fuji-classic-chrome` | Fujifilm | 富士经典正片 (Classic Chrome) | 纪实 / 扫街 |
| `fuji-classic-neg` | Fujifilm | 富士经典负片 (Classic Neg / NC) | 胶片感 / 街头人文 |
| `fuji-classic-cuban-neg` | Fujifilm | 古巴负片 (Classic Cuban Neg) | 暖调街拍 / 杂志风 |
| `fuji-nostalgic-neg` | Fujifilm | 怀旧负片 (Nostalgic Neg) | 美式新彩色 / 人像 |
| `fuji-reala-ace` | Fujifilm | 真实负片 (REALA ACE) | 真实还原 / 全能挂机 |
| `fuji-velvia` | Fujifilm | 鲜艳正片 (Velvia) | 风光 / 高饱和反转片 |
| `fuji-provia` | Fujifilm | 标准正片 (PROVIA) | 标准均衡 |
| `fuji-astia` | Fujifilm | 柔和正片 (ASTIA) | 人像 / 柔和肤色 |
| `fuji-eterna` | Fujifilm | 电影风格 (ETERNA) | 电影感 / 视频直出 |
| `fuji-acros-r` | Fujifilm | ACROS 红镜黑白 (ACROS+R) | 艺术黑白 / 高微反差 |
| `ricoh-gr-positive` | Ricoh GR | 理光正片 (Positive Film) | 标志性街拍浓郁色调 |
| `ricoh-gr-negative` | Ricoh GR | 理光负片 (Negative Film) | 日常扫街低对比 |
| `ricoh-gr-hi-bw` | Ricoh GR | 理光高反差黑白 (Hi-Contrast B&W) | 森山大道式硬派黑白 |
| `ricoh-gr-bleach-bypass` | Ricoh GR | 理光跳漂 (Bleach Bypass) | 电影冷峻 / 低饱和金属感 |
| `ricoh-gr-retro` | Ricoh GR | 理光复古 (Retro) | 怀旧褪色感 |
| `ricoh-gr-cross-process` | Ricoh GR | 理光正负逆冲 (Cross Process) | 实验性 / Lo-Fi 偏色 |

---

## 🚀 快速开始 (Quick Start)

**零外部依赖**（仅需 Python 3.10+ 标准库，无需 `pip install`）：

```bash
# 1. 查看 14 款索尼微单完整能力矩阵（支持 --json 供脚本调用）
python3 -m a7ultra matrix
python3 -m a7ultra inspect a7iv
python3 -m a7ultra inspect a6700

# 2. 启动本地暗房 Web Studio（浏览器实时预览 16 款胶片 + 一键下载 + 任务规划）
python3 -m a7ultra studio --port 8765 --open

# 3. 读取照片 EXIF 机械快门数与机身能力诊断（支持 JPEG / ARW）
python3 -m a7ultra shutter /path/to/DSC00001.JPG

# 4. 导出富士 & 理光 GR 胶片模拟到所有机身格式（.cube / .a7look / Recipe Lab / .bin）
python3 -m a7ultra film list
python3 -m a7ultra film export fuji-classic-neg --format all --out ./exported_looks
python3 -m a7ultra film compile-all --out presets

# 5. 将任意自定义 .cube LUT 跨代转换为 A7C II (.a7look)、PMCA (.bin) 或 17³ .cube
python3 -m a7ultra lut convert ./my_custom.cube --to all --out ./converted_luts

# 6. 一键生成指定机型专属的 SD 卡打包目录（含 SHA256SUMS 校验）
python3 -m a7ultra pack a7cii --out ./sd_pack_a7cii
python3 -m a7ultra pack a7r2 --out ./sd_pack_a7r2 --recipes fuji-classic-neg,ricoh-gr-positive

# 7. 防变砖安全门禁：开门录制固件版本锁 / 日版中文字体检测 / PMCA APK 防卡开机循环
python3 -m a7ultra opengate a7iv --fw 6.02 --dry-run
python3 -m a7ultra jailbreak a7cii --region JP --dry-run
python3 -m a7ultra safety check-apk /path/to/app.apk

# 8. 列出并查看锁定 Commit SHA 的上游外部适配器（严格保留开源协议边界）
python3 -m a7ultra adapter list
python3 -m a7ultra adapter fetch a7iv-open-gate-test --dry-run
```

---

## 🏗️ 系统架构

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

## 🛡️ 硬核防变砖安全机制

执行任何进阶刷机或底层操作前，请务必先阅读 [docs/SAFETY_AND_RECOVERY.md](docs/SAFETY_AND_RECOVERY.md)：

1. **严格固件版本锁（Strict FW Lock）**：`opengate` 及高风险扩展模块会强制校验机身固件版本（如 A7 IV 仅放行 `6.02`、A7C II 仅放行 `2.01`、A7S III 仅放行 `5.01`），版本不匹配立即拦截，杜绝因内存偏移错位导致的异常或变砖。
2. **PMCA APK 防无限重启检测（`safety check-apk`）**：向 A7R II / A7 II / A7S II 安装第三方 APK 前，自动扫描 `AndroidManifest` 与资源文件，拦截会引发 `ScalarALauncher` 崩溃死循环的 XML 矢量图标（Adaptive / Vector Icon）。
3. **日版机身中文字体防护（JP CN-Font Guard）**：解锁日版机身中文菜单时自动预警，并提示通过 `pmca-console fonts --restore` 从原厂固件补齐缺失的中文字库，防止切换中文菜单后死机重启。
4. **硬件救砖指引**：内置 RP2040 SWD 调试器救砖（A7R II / A7 II）与 Fastboot 恢复方案参考。

---

## 📜 上游项目致谢与开源协议边界

Sony A7 Ultra 严格隔离 **MIT 核心代码** 与 **GPL-3.0 / Apache-2.0 / PolyForm Noncommercial** 上游项目：协议不兼容的第三方工具**绝不直接并入 MIT 核心仓库**，而是作为可选的外部适配器（External Adapter）按需拉取，并清晰标注原始协议与锁定 Commit SHA。

| 上游项目 | 用途 | 支持机型 / 固件 | 锁定 Commit SHA | 开源协议 | 集成边界 |
|---|---|---|---|---|---|
| [`masterflai/pmca-re-reloaded`](https://github.com/masterflai/pmca-re-reloaded) | Rust PMCA / 工程模式核心、备份、隐藏设置、中文字体恢复 | 全系 Alpha (Gen 1–5) | `c4d6ff2354130fb9b19a90a30bc5c74a58963d34` | **MIT** | Base Fork (核心) |
| [`ma1co/OpenMemories-Tweak`](https://github.com/ma1co/OpenMemories-Tweak) | 机内 PMCA 解锁界面、Telnet / ADB | A7R II, A7 II, A7S II (PMCA) | `d1acfe8dba7e8cfb1d6faf69549adfbf090dca09` | **MIT** | 外部适配器 |
| [`PrintStructor/sony-cxd90014-swd-recovery`](https://github.com/PrintStructor/sony-cxd90014-swd-recovery) | RP2040 SWD 救砖与 APK 检测逻辑 | A7R II 4.01, A7 II 4.01 | `cd017e6a977f4202c9b8802dd36ddd5b4c6dee3c` | **MIT** | 外部适配器 / 参考 |
| [`ArcaneLantern/a7iv-open-gate-test`](https://github.com/ArcaneLantern/a7iv-open-gate-test) | RAM-only 4K/5.7K 3:2 开门录制 | A7 IV (`6.02`) | `0d7753f2a18b070d534b4029c8f45c7bbf0d8444` | **GPL-3.0** | 独立进程适配器 |
| [`ArcaneLantern/a7cii-open-gate-test`](https://github.com/ArcaneLantern/a7cii-open-gate-test) | RAM-only 4K/5.7K 3:2 开门录制 | A7C II (`2.01`) | `aba45c0091b6e0d58bb8120fce607fe62ee84b70` | **GPL-3.0** | 独立进程适配器 |
| [`ArcaneLantern/a7siii-open-gate-test`](https://github.com/ArcaneLantern/a7siii-open-gate-test) | RAM-only 3840×2560 开门录制 | A7S III (`5.01`) | `84acf06169670f044bb26759d9977fa47113c9d4` | **GPL-3.0** | 独立进程适配器 |
| [`ArcaneLantern/a7rv-open-gate-test`](https://github.com/ArcaneLantern/a7rv-open-gate-test) | RAM-only 开门录制 | A7R V | 上游追踪 | **GPL-3.0** | 独立进程适配器 |
| [`ArcaneLantern/fx3-open-gate-test`](https://github.com/ArcaneLantern/fx3-open-gate-test) | RAM-only 开门录制 | FX3 | 上游追踪 | **GPL-3.0** | 独立进程适配器 |
| [`ArcaneLantern/fx30-open-gate-test`](https://github.com/ArcaneLantern/fx30-open-gate-test) | RAM-only 开门录制 | FX30 | 上游追踪 | **GPL-3.0** | 独立进程适配器 |
| [`ArcaneLantern/a6700-open-gate-test`](https://github.com/ArcaneLantern/a6700-open-gate-test) | RAM-only 开门录制 | A6700 | 上游追踪 | **GPL-3.0** | 独立进程适配器 |
| [`Hearts-Ace/sony-a7r5-custom-firmware`](https://github.com/Hearts-Ace/sony-a7r5-custom-firmware) | A7R V 第三方固件 FL2/FL3 与波形图 V2 | A7R V | `a6dec4bce5acfb8f12c6cd87169fda7704564b2a` | **GPL-3.0** | 独立进程适配器 |
| [`Himpq/Pilot`](https://github.com/Himpq/Pilot) | SD 卡运行时扩展模块 | FX30 (`6.01`), A6700 (`2.00`) | `827b900199ba74097aa2d82a7f40c52d79c9abd2` | **GPL-3.0** | 独立进程适配器 |
| [`xcsilent/a7iv-video-extensions`](https://github.com/xcsilent/a7iv-video-extensions) | 持久型 5.8K/4K60/RAW/17³ LUT + Android OTG | A7 IV (`6.02`) | `2dd44faff01ae769f516057d6a8d2d961d2ff92129eac7f5d1c1f00888e14cfc` | **Apache-2.0** | 独立进程适配器 |
| [`shushu94088/A7M3-Extension-Toolbox`](https://github.com/shushu94088/A7M3-Extension-Toolbox) | RAM-only LUT 与快门音注入 | A7 III (`4.04`) | `3869f4f7f72382698e2827b43660377cddd3e577` | **GPL-3.0** | 独立进程适配器 |
| [`amjadnab/a7iii-encoder-mods`](https://github.com/amjadnab/a7iii-encoder-mods) | RAM-only 10-bit / 高码率视频模块 | A7 III (`4.04`) | `7a755209879e6e9583dcb6e989e994bdb48761fc` | **GPL-3.0** | 独立进程适配器 |
| [`tamamonoku/a7s3-shutter-angle-501`](https://github.com/tamamonoku/a7s3-shutter-angle-501) | RAM-only 快门角度 (5.6°–360°) PoC | A7S III (`5.01`) | `081377d10006efafc8c32f1ae5e73a7ef3c097f8` | **Other** | 独立进程适配器 |
| [`voxivoid/recipe-lab-sony-pmca`](https://github.com/voxivoid/recipe-lab-sony-pmca) | 持久化 PMCA NVRAM 配方与 `rlisp` ISP | A7R II / A7 II / A7S II | `5b89933da7f555c3539742109ed7929d1dba45ad` | **GPL-3.0** | 格式规范 / 外部适配器 |
| [`jegly/sonyalpha-film`](https://github.com/jegly/sonyalpha-film) | 实时 10-bit Gamma + 3×3 RGB 矩阵 `.bin` | A7R II / A7 II / A7S II | `b28f00a657597ef11e4e20ac16ec03646c6afebc` | **GPL-3.0** | 格式规范 / 外部适配器 |
| [`YuuLuo/a7c2-camera-tools`](https://github.com/YuuLuo/a7c2-camera-tools) | 可复现的 A7C II 2.01 创意外观工具 | A7C II (`2.01`) | `f124d87c26110a82db54775bfa64a0843ff21410` | **GPL-3.0** | 独立进程适配器 |
| [`QAQLeonard/a7c2-tools`](https://github.com/QAQLeonard/a7c2-tools) | `.a7look` 创意外观工具（非商用） | A7C II (`2.01`) | `781c369768e5b7ea005c168700d1eb7e832e2ca9` | **PolyForm-NC-1.0.0** | 可选外部参考 |

---

## 🧪 运行单元测试

```bash
python3 -m unittest discover -s tests -v
```

---

## 🤝 参与贡献与免责声明

- **参与贡献**：欢迎提交 Issue 或 Pull Request 补充新机型实测数据、新增胶片模拟配方、优化色彩科学或完善防变砖规则。提交 PR 前请先运行 `python3 -m unittest discover -s tests -v`，并参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。
- **免责声明**：本项目为独立开源社区项目，与 Sony Group Corporation 无任何关联、赞助或官方背书。“Sony”、“Alpha / α”、“PlayMemories”、“Fujifilm”、“Ricoh GR”等均为其各自权利人的注册商标，仅用于说明兼容机型与色彩风格灵感。任何对相机设置内存、固件或运行时内存的操作均存在潜在风险并可能影响官方保修，请**务必事先备份 `Backup.bin` 与 CAMSET**，并自行承担使用风险。本软件依据 [LICENSE.txt](LICENSE.txt) 按“原样”提供，不附带任何明示或默示担保。
