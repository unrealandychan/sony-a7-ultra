# Sony A7 Ultra — Safety, Anti-Brick & Recovery Manual
# Sony A7 Ultra — 防變磚安全檢查與救磚復原手冊

> **CRITICAL DISCLAIMER / 重要免責聲明**
> Modifying camera memory, NVRAM settings, PMCA apps, or persistent firmware carries inherent risk—including temporary bootloops or permanent hardware bricks. **Always verify your exact camera model and firmware version, back up `Backup.bin` (and full eMMC/NOR before any persistent flash), and prefer RAM-only workflows whenever available.**
> 修改相機記憶體、NVRAM 設定、PMCA 應用程式或持久韌體皆存在風險（包含暫時性無限重啟或永久變磚）。**操作前務必確認精確機型與韌體版本、完整備份 `Backup.bin`（若進行持久刷機則必須先備份完整 eMMC / NOR），並一律優先採用純 RAM（RAM-Only）方案。**

---

## 1. Risk Tiers Across Operations / 各類操作風險分級

| Risk Tier / 風險等級 | Operations / 操作類型 | Persistence / 持久性 | Recovery / 復原難度 |
|---|---|---|---|
| **LOW (Green)** | Read-only inspection, shutter count, `.cube` LUT copy to SD, `sonyalpha-film` live Scalar API | None / Volatile | Instant (reboot or exit app) |
| **LOW–MEDIUM** | **RAM-only Open Gate** (`ArcaneLantern` A7IV 6.02 / A7CII 2.01 / A7SIII 5.01), A7III 4.04 RAM mods | Volatile (RAM only) | **10-second battery pull** |
| **MEDIUM** | Service-Mode NVRAM tweaks (`recLimit`, `language`, `palNtscSelector`), PMCA APK install, Recipe Lab NVRAM | Persistent (NVRAM / Android data) | `pmca-console tweaks undo`, `Backup.bin` restore, or SWD recovery |
| **HIGH (Red)** | Persistent custom `BODYDATA.DAT` firmware flash (`xcsilent/a7iv-video-extensions`, `Erlla`, `a7c2-tools`) | Persistent (eMMC + CP NOR) | **Hardware recovery required** (RP2040-Zero Fastboot / UART + prior full backup) |

---

## 2. Firmware Version Lock / 嚴格韌體版本鎖定

Memory-patch offsets and firmware hooks are **strictly tied to exact firmware builds**. Applying a patch built for one firmware version onto another can jump into invalid code, corrupt NVRAM, or brick the body.

| Model | Required Firmware | Locked Operations |
|---|---|---|
| **A7 IV (`ILCE-7M4`)** | **`6.02`** | RAM-only Open Gate, Persistent Video Extensions / RAW / 17³ LUT |
| **A7C II (`ILCE-7CM2`)** | **`2.01`** | RAM-only Open Gate, Native `.a7look` Creative Looks |
| **A7S III (`ILCE-7SM3`)** | **`5.01`** | RAM-only Open Gate, Shutter Angle PoC |
| **A7 III (`ILCE-7M3`)** | **`4.04`** | RAM-only 10-bit / High-Bitrate / LUT / Shutter Sound mods |
| **A7R II (`ILCE-7RM2`)** | **`4.01`** | Recipe Lab `rlisp` `/dev/mem` ISP Picture Profiles & SWD recovery offsets |
| **A7 II (`ILCE-7M2`)** | **`4.01`** | Recipe Lab `rlisp` `/dev/mem` ISP Picture Profiles & SWD recovery offsets |
| **A7S II (`ILCE-7SM2`)** | **`3.01`** | Recipe Lab `rlisp` `/dev/mem` ISP Picture Profiles |

**How `a7ultra` enforces this:**
Always run with `--fw <version> --dry-run` first:
```bash
python3 -m a7ultra opengate a7iv --fw 6.02 --dry-run
```
If `--fw` is omitted or does not match the verified target (e.g. `6.01` on A7 IV), `a7ultra.safety.validate_firmware_target()` **hard-blocks** the workflow.

---

## 3. 10-Second Battery Pull (RAM-Only Reset) / 純 RAM 模式拔電池 10 秒復原

All recommended BIONZ XR Open Gate workflows (`ArcaneLantern/a7iv-open-gate-test`, `a7cii-open-gate-test`, `a7siii-open-gate-test`) and A7 III 4.04 RAM mods run **exclusively in volatile RAM**.

**When to perform a 10-second battery pull:**
- You want to return the camera to 100% stock state.
- The camera freezes, shows a live-view glitch (e.g., A7S III stills→movie transition or accidental 60p selection), or refuses a warm re-patch (`s3read_v9` mixed warm-power-switch guard).

**Exact steps / 標準步驟:**
1. Turn the camera power switch **OFF**.
2. Disconnect USB-C cable.
3. Remove the battery completely and wait **at least 10 seconds** so residual RAM/capacitor state drains fully.
4. Re-insert the battery and power on normally.

> **Legacy persisted-byte caveat (pre-v2.5/v2.6 A7IV, pre-v1.2 A7CII, pre-v1.1 A7SIII):** Older kits wrote a single persisted byte for scaler units or 3DNR. Use the current PC kits (which fixed this) or run `clear_5.7k_setting` / `clear_temporal_nr_setting` from the upstream kit if you ever ran an older build.

---

## 4. PMCA `ScalarALauncher` XML-Icon Bootloop Prevention / 防 PMCA 圖示變磚檢查

### The Bug / 變磚成因
On Gen 1–2 PMCA bodies (**A7R II, A7 II, A7S II**), Sony's `ScalarALauncher` casts every installed app's launcher icon directly to `BitmapDrawable`. If a third-party APK uses an Android adaptive/vector **XML icon** (e.g., `res/drawable*/ic_launcher.xml` or `res/mipmap*/icon.xml`) without a PNG bitmap fallback, the camera enters a **bootloop** on startup.

### Mandatory Preflight Check / 安裝前必執行預檢
Run the built-in APK validator before installing **any** PMCA `.apk`:

```bash
python3 -m a7ultra safety check-apk /path/to/app.apk
```

This checks:
1. Valid ZIP archive containing `AndroidManifest.xml`.
2. Scans `res/drawable*/*.xml` and `res/mipmap*/*.xml` for launcher icon XML definitions lacking PNG bitmaps.
3. Computes and displays the APK's **SHA-256** digest for verification.

If `check-apk` reports an error, **DO NOT install the APK** on your camera.

---

## 5. JP-Region Chinese Menu Font Restore / 日版機身中文字型防重啟還原

### The Bug / 異常成因
Japanese-market (`JP`) Sony bodies ship without Chinese glyph font assets in firmware storage. If you unlock all 30+ languages via Service Mode and scroll to Chinese in the camera menu, the camera **immediately crashes and reboots**.

### Safe Procedure / 安全解鎖步驟
1. Check warnings via CLI:
   ```bash
   python3 -m a7ultra jailbreak a7r2 --region JP --dry-run
   python3 -m a7ultra jailbreak a7cii --region JP --dry-run
   ```
2. Back up settings memory (`Backup.bin`) first.
3. Restore Chinese fonts using `pmca-re-reloaded` with an official multi-language Sony firmware package:
   ```bash
   pmca-console fonts --restore <official_fw_dir>
   ```
4. Only after font restoration succeeds, enable the `language` tweak.

---

## 6. Service-Mode Rollback & `Backup.bin` Recovery / Service Mode 設定還原

`pmca-re-reloaded` records pre-write rollback snapshots automatically before modifying settings memory:
- **Undo last tweak:** `pmca-console tweaks undo`
- **Full settings restore:** Keep your untouched `Backup.bin` archived safely off the camera before touching any tweak.
- **Never** run updater `mode6` (formats partitions) and **never** resize LZPT blocks in `nflasha15` on CXD90014 bodies.

---

## 7. Hardware Recovery References (RP2040-Zero SWD & Fastboot) / 硬體救磚參考

If a camera is already stuck in a persistent bootloop or bricked state, **stop retrying random USB flashes** and use the verified hardware recovery path for your generation:

### A. Gen 2 PMCA Bodies (A7R II / A7 II — CXD90014) — Non-Destructive SWD Recovery
- **Upstream Reference:** `PrintStructor/sony-cxd90014-swd-recovery` (MIT, pinned SHA `cd017e6a977f4202c9b8802dd36ddd5b4c6dee3c`)
- **Hardware Needed:** Raspberry Pi Pico / **RP2040-Zero** flashed as CMSIS-DAP probe + OpenOCD.
- **Verified Test Points:**
  - **A7R II (`ILCE-7RM2`, FW 4.01, board `SY-1058`)**: `CL1100` = `SWCLK`, `CL1101` = `SWDIO`
  - **A7 II (`ILCE-7M2`, FW 4.01, board `SY-1049`)**: `R4911` / `R4912`
- **Recovery Mechanism:** Attach OpenOCD via SWD, force `Loader3` register `r0` to boot into Sony's built-in updater, then connect via `updatershell` to uninstall the offending APK or run `tools/a7ii/fix_bk.sh` (for corrupt `packages.xml` in `/android/data/backup/bk?.bak`).

### B. Gen 4 BIONZ XR (A7 IV `ILCE-7M4`) — RP2040-Zero UART BootROM / Fastboot Recovery
- **Upstream References:**
  - `DavidBuchanan314/ILCE-7M4-RE` (UART BootROM exploit + bare-metal Fastboot eMMC dump/flash)
  - `Erlla/sony-a7m4-custom-firmware` (`methods/00-sd-recovery/` & `fastboot/` RP2040-Zero Multi-port bridge)
  - `xcsilent/a7iv-video-extensions` (immutable `p1_orig_*.bin` & `dat4.orig` backup + chunked readback rollback)
- **Prerequisite:** Before flashing **any** persistent `BODYDATA.DAT` on A7 IV, you **MUST** first dump and safely store your camera's complete eMMC (`boot0` + `boot1` + user area) and CP NOR flash (`p1_orig`), and verify your Multi-port cable + RP2040-Zero Fastboot bridge works.

### C. Gen 5 BIONZ XR (A7C II `ILCE-7CM2`)
- Persistent custom firmware (`a7c2-tools`) carries **unrecoverable brick risk** if interrupted or mismatched. Always verify exact **FW 2.01**, keep battery > 80%, and prefer RAM-only Open Gate (`ArcaneLantern/a7cii-open-gate-test`) when you only need Open Gate.
