# Sony A7 Ultra

**Unified Cross-Generation Toolkit for Sony Alpha 7 Cameras — Open Gate · Jailbreak/PMCA · Fujifilm & Ricoh GR Film Engine**
**Sony A7 全系列跨世代統一工具包 — Open Gate 片門全開 · 越獄/PMCA/Service Mode · 富士 & 理光 GR 16 款膠片模擬引擎**

> 📖 **繁體中文完整指南**: [docs/A7_ULTRA_GUIDE.zh-TW.md](docs/A7_ULTRA_GUIDE.zh-TW.md)
> 🛡️ **Anti-Brick & Recovery Manual / 防變磚與救磚手冊**: [docs/SAFETY_AND_RECOVERY.md](docs/SAFETY_AND_RECOVERY.md)
> 🔧 **Upstream Core Base**: Forked from [`masterflai/pmca-re-reloaded`](README.md) (MIT)

---

## Supported Sony A7 Capability Matrix / 支援機型能力矩陣

| Model | Code | Gen / SoC | Open Gate | Jailbreak / Unlock | Fuji & Ricoh Film Engine | Required FW |
|---|---|---|---|---|---|---|
| **A7 IV** | `ILCE-7M4` | Gen 4 · BIONZ XR | ✅ 4K / 5.7K 3:2 (RAM-only) + Optional Persistent Ext/RAW | Service Mode (`language`, `palNtsc`, shutter count, `Backup.bin`) | 17³ / 33³ `.cube` LUTs (+ native 17³ LUT via ext) | `6.02` (OpenGate/Ext) · Any (Service) |
| **A7C II** | `ILCE-7CM2` | Gen 5 · BIONZ XR | ✅ 4K / 5.7K 3:2 (RAM-only) | Service Mode (`palNtscSelectorXR`, `language`, JP CN font restore) | ✅ **Native `.a7look`** (5×9×9 YCbCr) + `.cube` | `2.01` (OpenGate/`.a7look`) · Any (Service) |
| **A7S III** | `ILCE-7SM3` | Gen 4 · BIONZ XR | ✅ 3840×2560 23.98p (RAM-only) + Shutter Angle PoC | Service Mode (`language`, `palNtsc`, shutter count, `Backup.bin`) | 17³ / 33³ `.cube` LUTs | `5.01` (OpenGate/Angle) · Any (Service) |
| **A7 III** | `ILCE-7M3` | Gen 3 · BIONZ X (Signed) | ❌ Not supported by hardware DSP | Service Mode (`recLimit`, `language`, `palNtsc`) + RAM 10-bit/LUT | RAM LUT + 17³ / 33³ `.cube` | `4.04` (RAM mods) · Any (Service) |
| **A7R III** | `ILCE-7RM3` | Gen 3 · BIONZ X (Signed) | ❌ Not supported by hardware DSP | Service Mode (`recLimit`, `language`, `palNtsc`, `Backup.bin`) | 17³ / 33³ `.cube` LUTs | Any (Service) |
| **A7R II** | `ILCE-7RM2` | Gen 2 · CXD90014 (PMCA) | ❌ Not supported by hardware DSP | ✅ Full PMCA (`OpenMemories-Tweak`, Telnet/ADB, SWD recovery) | ✅ Persistent **Recipe Lab v3** + Live **`sonyalpha-film` `.bin`** | `4.01` (ISP/SWD) · Any (PMCA/NVRAM) |
| **A7 II** | `ILCE-7M2` | Gen 2 · CXD90014 (PMCA) | ❌ Not supported by hardware DSP | ✅ Full PMCA (`OpenMemories-Tweak`, Telnet/ADB, SWD recovery) | ✅ Persistent **Recipe Lab v3** + Live **`sonyalpha-film` `.bin`** | `4.01` (ISP/SWD) · Any (PMCA/NVRAM) |
| **A7S II** | `ILCE-7SM2` | Gen 2 · CXD90014 (PMCA) | ❌ Not supported by hardware DSP | ✅ Full PMCA (`OpenMemories-Tweak`, Telnet/ADB) | ✅ Persistent **Recipe Lab v3** + Live **`sonyalpha-film` `.bin`** | `3.01` (ISP) · Any (PMCA/NVRAM) |

---

## Quick Start / 快速開始

Zero external Python dependencies (Python 3 stdlib only):

```bash
# View full 8-model capability matrix (or --json for scripting)
python3 -m a7ultra matrix
python3 -m a7ultra matrix --json

# Inspect a specific camera (supports aliases: a7iv, a7c2, a7s3, a7m3, a7r3, a7r2, a7ii, a7s2)
python3 -m a7ultra inspect a7iv
python3 -m a7ultra inspect a7r2

# Safety-gated Open Gate workflow plan (strict FW lock)
python3 -m a7ultra opengate a7iv --fw 6.02 --dry-run
python3 -m a7ultra opengate a7cii --fw 2.01 --dry-run
python3 -m a7ultra opengate a7siii --fw 5.01 --dry-run

# Safety-gated Jailbreak / PMCA / Service Mode workflow plan (includes JP CN-font check)
python3 -m a7ultra jailbreak a7r2 --region JP --dry-run
python3 -m a7ultra jailbreak a7cii --region JP --dry-run

# List & compile all 16 Fujifilm & Ricoh GR film recipes
python3 -m a7ultra film list
python3 -m a7ultra film list --brand "Fujifilm"
python3 -m a7ultra film list --brand "Ricoh GR"
python3 -m a7ultra film export fuji-classic-chrome --format all --out ./exported_looks
python3 -m a7ultra film compile-all --out presets

# PMCA APK preflight anti-bootloop check (ScalarALauncher XML icon detector)
python3 -m a7ultra safety check-apk /path/to/app.apk

# List & fetch pinned upstream adapters (preserves license boundaries)
python3 -m a7ultra adapter list
python3 -m a7ultra adapter fetch a7iv-open-gate-test --dry-run
```

---

## Architecture / 系統架構

```mermaid
flowchart TD
    CLI["a7ultra CLI (Python 3 stdlib · MIT)"]
    REG["Camera & Adapter Registry (8 A7 Models · Pinned SHAs)"]
    SAFE["Anti-Brick Safety Engine (FW Lock · APK XML Check · JP Font Guard)"]
    ADAPT["Upstream Adapter Orchestrator (Out-of-Process Fetch & Plan)"]
    FILM["Unified Film Engine (16 Canonical Fuji & Ricoh GR Recipes)"]

    CLI --> REG
    CLI --> SAFE
    CLI --> ADAPT
    CLI --> FILM

    ADAPT --> PMCA["Core: pmca-re-reloaded (MIT · Rust)"]
    ADAPT --> OG["RAM OpenGate: ArcaneLantern Kits (GPL-3.0)"]
    ADAPT --> EXT["A7IV Ext/RAW: xcsilent (Apache-2.0)"]
    ADAPT --> REC["Recovery: SWD / Fastboot Refs (MIT)"]

    FILM --> CUBE[".cube 17³/33³ 3D LUT (All Bodies / NLE)"]
    FILM --> A7LOOK[".a7look 5×9×9 YCbCr (A7C II 2.01)"]
    FILM --> RLAB["Recipe Lab v3 .txt (PMCA NVRAM)"]
    FILM --> SBIN["sonyalpha-film .bin (PMCA 10-bit Gamma + 3×3 Q10)"]
```

---

## Upstream Attribution & License Boundary Table / 上游專案致謝與授權邊界

Sony A7 Ultra keeps its **MIT core** cleanly separated from **GPL-3.0**, **Apache-2.0**, and **PolyForm Noncommercial** upstream tools. Third-party repositories with incompatible licenses are **never vendored into the MIT core**—they are referenced as opt-in external adapters fetched on demand with full license notices.

| Upstream Repository | Purpose | Supported Models / FW | Pinned Commit SHA | License | Integration Boundary |
|---|---|---|---|---|---|
| [`masterflai/pmca-re-reloaded`](https://github.com/masterflai/pmca-re-reloaded) | Rust PMCA/Service-Mode core, backup, tweaks, CN font restore | All A7 (Gen 1–5) | `c4d6ff2354130fb9b19a90a30bc5c74a58963d34` | **MIT** | Base Fork (Core) |
| [`ma1co/OpenMemories-Tweak`](https://github.com/ma1co/OpenMemories-Tweak) | On-camera PMCA unlock UI, Telnet/ADB | A7R II, A7 II, A7S II (PMCA) | `d1acfe8dba7e8cfb1d6faf69549adfbf090dca09` | **MIT** | External Adapter |
| [`PrintStructor/sony-cxd90014-swd-recovery`](https://github.com/PrintStructor/sony-cxd90014-swd-recovery) | RP2040 SWD unbrick & APK check logic | A7R II 4.01, A7 II 4.01 | `cd017e6a977f4202c9b8802dd36ddd5b4c6dee3c` | **MIT** | External Adapter / Reference |
| [`ArcaneLantern/a7iv-open-gate-test`](https://github.com/ArcaneLantern/a7iv-open-gate-test) | RAM-only 4K/5.7K 3:2 Open Gate | A7 IV (`6.02`) | `0d7753f2a18b070d534b4029c8f45c7bbf0d8444` | **GPL-3.0** | Out-of-process Adapter |
| [`ArcaneLantern/a7cii-open-gate-test`](https://github.com/ArcaneLantern/a7cii-open-gate-test) | RAM-only 4K/5.7K 3:2 Open Gate | A7C II (`2.01`) | `aba45c0091b6e0d58bb8120fce607fe62ee84b70` | **GPL-3.0** | Out-of-process Adapter |
| [`ArcaneLantern/a7siii-open-gate-test`](https://github.com/ArcaneLantern/a7siii-open-gate-test) | RAM-only 3840×2560 Open Gate | A7S III (`5.01`) | `84acf06169670f044bb26759d9977fa47113c9d4` | **GPL-3.0** | Out-of-process Adapter |
| [`xcsilent/a7iv-video-extensions`](https://github.com/xcsilent/a7iv-video-extensions) | Persistent 5.8K/4K60/RAW/17³ LUT + Android OTG | A7 IV (`6.02`) | `2dd44faff01ae769f516057d6a8d2d961d2ff92129eac7f5d1c1f00888e14cfc` | **Apache-2.0** | Out-of-process Adapter |
| [`shushu94088/A7M3-Extension-Toolbox`](https://github.com/shushu94088/A7M3-Extension-Toolbox) | RAM-only LUT & shutter sound injector | A7 III (`4.04`) | `3869f4f7f72382698e2827b43660377cddd3e577` | **GPL-3.0** | Out-of-process Adapter |
| [`amjadnab/a7iii-encoder-mods`](https://github.com/amjadnab/a7iii-encoder-mods) | RAM-only 10-bit / high-bitrate video mods | A7 III (`4.04`) | `7a755209879e6e9583dcb6e989e994bdb48761fc` | **GPL-3.0** | Out-of-process Adapter |
| [`tamamonoku/a7s3-shutter-angle-501`](https://github.com/tamamonoku/a7s3-shutter-angle-501) | RAM-only Shutter Angle (5.6°–360°) PoC | A7S III (`5.01`) | `081377d10006efafc8c32f1ae5e73a7ef3c097f8` | **Other** | Out-of-process Adapter |
| [`voxivoid/recipe-lab-sony-pmca`](https://github.com/voxivoid/recipe-lab-sony-pmca) | Persistent PMCA NVRAM recipes & `rlisp` ISP | A7R II / A7 II / A7S II | `5b89933da7f555c3539742109ed7929d1dba45ad` | **GPL-3.0** | Format Spec / External Adapter |
| [`jegly/sonyalpha-film`](https://github.com/jegly/sonyalpha-film) | Live 10-bit Gamma + 3×3 RGB matrix `.bin` | A7R II / A7 II / A7S II | `b28f00a657597ef11e4e20ac16ec03646c6afebc` | **GPL-3.0** | Format Spec / External Adapter |
| [`YuuLuo/a7c2-camera-tools`](https://github.com/YuuLuo/a7c2-camera-tools) | Reproducible A7C II 2.01 Creative Looks | A7C II (`2.01`) | `f124d87c26110a82db54775bfa64a0843ff21410` | **GPL-3.0** | Out-of-process Adapter |
| [`QAQLeonard/a7c2-tools`](https://github.com/QAQLeonard/a7c2-tools) | `.a7look` Creative Look tooling (non-commercial) | A7C II (`2.01`) | `781c369768e5b7ea005c168700d1eb7e832e2ca9` | **PolyForm-NC-1.0.0** | Optional External Reference Only |

---

## Running Tests / 執行測試

```bash
python3 -m unittest discover -s tests -v
```
