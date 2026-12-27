"""Canonical camera registry and pinned upstream adapter catalog for Sony A7 Ultra.

Zero external dependencies — Python 3 standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class UpstreamAdapter:
    """Pinned upstream repository with verified commit/hash and license boundary."""

    id: str
    name: str
    repo: str
    url: str
    commit_sha: str
    license: str
    category: str
    description: str
    persistence: str
    required_fw: str | None = None
    supported_models: tuple[str, ...] = ()
    notes: str = ""


@dataclass(frozen=True)
class CameraProfile:
    """Verified capability, firmware-lock, and recovery profile for a Sony A7 body."""

    model: str
    marketing_name: str
    generation: str
    soc: str
    aliases: tuple[str, ...]
    opengate_supported: bool
    opengate_mode: str
    opengate_required_fw: str | None
    jailbreak_supported: bool
    jailbreak_mode: str
    jailbreak_features: tuple[str, ...]
    jailbreak_required_fw: str | None
    film_backends: tuple[str, ...]
    film_native_required_fw: str | None
    film_summary: str
    pmca_supported: bool
    jp_font_restore_needed: bool
    adapters: tuple[str, ...]
    recovery_note: str
    notes: str = ""


UPSTREAM_ADAPTERS: dict[str, UpstreamAdapter] = {
    "pmca-re-reloaded": UpstreamAdapter(
        id="pmca-re-reloaded",
        name="PMCA-RE Reloaded",
        repo="masterflai/pmca-re-reloaded",
        url="https://github.com/masterflai/pmca-re-reloaded.git",
        commit_sha="local-fork",
        license="MIT",
        category="jailbreak",
        description="Unified Sony service-mode tweaks, Backup.bin management, JP CN font restore, and PMCA USB tooling.",
        persistence="service-mode",
        required_fw=None,
        supported_models=(
            "ILCE-7M4",
            "ILCE-7CM2",
            "ILCE-7SM3",
            "ILCE-7M3",
            "ILCE-7RM3",
            "ILCE-7RM2",
            "ILCE-7M2",
            "ILCE-7SM2",
        ),
        notes="Base repository of sony-a7-ultra.",
    ),
    "a7iv-open-gate-test": UpstreamAdapter(
        id="a7iv-open-gate-test",
        name="A7 IV OpenGate (RAM)",
        repo="ArcaneLantern/a7iv-open-gate-test",
        url="https://github.com/ArcaneLantern/a7iv-open-gate-test.git",
        commit_sha="0d7753f2a18b070d534b4029c8f45c7bbf0d8444",
        license="GPL-3.0",
        category="opengate",
        description="RAM-only 4K/5.7K 3:2 OpenGate video patch for Sony ILCE-7M4 on FW 6.02.",
        persistence="ram-only",
        required_fw="6.02",
        supported_models=("ILCE-7M4",),
        notes="Strictly pinned to FW 6.02. Resets cleanly on 10-second battery pull.",
    ),
    "a7iv-video-extensions": UpstreamAdapter(
        id="a7iv-video-extensions",
        name="A7 IV Video Extensions",
        repo="xcsilent/a7iv-video-extensions",
        url="https://github.com/xcsilent/a7iv-video-extensions.git",
        commit_sha="2dd44faff01ae769f516057d6a8d2d961d2ff92129eac7f5d1c1f00888e14cfc",
        license="Apache-2.0",
        category="extensions",
        description="Persistent video extensions, RAW enhancements, and 17^3 User LUT workflow for ILCE-7M4 FW 6.02.",
        persistence="persistent",
        required_fw="6.02",
        supported_models=("ILCE-7M4",),
        notes="Strictly pinned to FW 6.02.",
    ),
    "a7cii-open-gate-test": UpstreamAdapter(
        id="a7cii-open-gate-test",
        name="A7C II OpenGate (RAM)",
        repo="ArcaneLantern/a7cii-open-gate-test",
        url="https://github.com/ArcaneLantern/a7cii-open-gate-test.git",
        commit_sha="aba45c0091b6e0d58bb8120fce607fe62ee84b70",
        license="GPL-3.0",
        category="opengate",
        description="RAM-only 4K/5.7K 3:2 OpenGate video patch for Sony ILCE-7CM2 on FW 2.01.",
        persistence="ram-only",
        required_fw="2.01",
        supported_models=("ILCE-7CM2",),
        notes="Strictly pinned to FW 2.01. Resets cleanly on 10-second battery pull.",
    ),
    "a7c2-camera-tools": UpstreamAdapter(
        id="a7c2-camera-tools",
        name="A7C II Camera Tools (.a7look)",
        repo="YuuLuo/a7c2-camera-tools",
        url="https://github.com/YuuLuo/a7c2-camera-tools.git",
        commit_sha="f124d87c26110a82db54775bfa64a0843ff21410",
        license="GPL-3.0",
        category="film",
        description="Native .a7look Creative Look injector/extractor for Fujifilm & Ricoh GR styles on ILCE-7CM2 FW 2.01.",
        persistence="nvram",
        required_fw="2.01",
        supported_models=("ILCE-7CM2",),
        notes="Requires ILCE-7CM2 FW 2.01.",
    ),
    "a7c2-tools": UpstreamAdapter(
        id="a7c2-tools",
        name="A7C II Tools (PolyForm-NC)",
        repo="QAQLeonard/a7c2-tools",
        url="https://github.com/QAQLeonard/a7c2-tools.git",
        commit_sha="781c369768e5b7ea005c168700d1eb7e832e2ca9",
        license="PolyForm-NC",
        category="film",
        description="Community .a7look Creative Look tooling for ILCE-7CM2 FW 2.01 (non-commercial license).",
        persistence="nvram",
        required_fw="2.01",
        supported_models=("ILCE-7CM2",),
        notes="PolyForm Noncommercial license — personal/non-commercial use only.",
    ),
    "a7siii-open-gate-test": UpstreamAdapter(
        id="a7siii-open-gate-test",
        name="A7S III OpenGate (RAM)",
        repo="ArcaneLantern/a7siii-open-gate-test",
        url="https://github.com/ArcaneLantern/a7siii-open-gate-test.git",
        commit_sha="84acf06169670f044bb26759d9977fa47113c9d4",
        license="GPL-3.0",
        category="opengate",
        description="RAM-only 3840x2560 23.98p OpenGate video patch for Sony ILCE-7SM3 on FW 5.01.",
        persistence="ram-only",
        required_fw="5.01",
        supported_models=("ILCE-7SM3",),
        notes="Strictly pinned to FW 5.01. Resets cleanly on 10-second battery pull.",
    ),
    "a7s3-shutter-angle-501": UpstreamAdapter(
        id="a7s3-shutter-angle-501",
        name="A7S III Shutter Angle PoC",
        repo="tamamonoku/a7s3-shutter-angle-501",
        url="https://github.com/tamamonoku/a7s3-shutter-angle-501.git",
        commit_sha="081377d10006efafc8c32f1ae5e73a7ef3c097f8",
        license="Unspecified",
        category="extensions",
        description="RAM Shutter Angle proof-of-concept for Sony ILCE-7SM3 on FW 5.01.",
        persistence="ram-only",
        required_fw="5.01",
        supported_models=("ILCE-7SM3",),
        notes="Experimental PoC pinned to FW 5.01.",
    ),
    "a7m3-extension-toolbox": UpstreamAdapter(
        id="a7m3-extension-toolbox",
        name="A7 III Extension Toolbox",
        repo="shushu94088/A7M3-Extension-Toolbox",
        url="https://github.com/shushu94088/A7M3-Extension-Toolbox.git",
        commit_sha="3869f4f7f72382698e2827b43660377cddd3e577",
        license="GPL-3.0",
        category="extensions",
        description="RAM LUT and custom shutter-sound extension toolbox for ILCE-7M3 FW 4.04.",
        persistence="ram-only",
        required_fw="4.04",
        supported_models=("ILCE-7M3",),
        notes="RAM mods require ILCE-7M3 FW 4.04.",
    ),
    "a7iii-encoder-mods": UpstreamAdapter(
        id="a7iii-encoder-mods",
        name="A7 III Encoder Mods",
        repo="amjadnab/a7iii-encoder-mods",
        url="https://github.com/amjadnab/a7iii-encoder-mods.git",
        commit_sha="7a755209879e6e9583dcb6e989e994bdb48761fc",
        license="GPL-3.0",
        category="extensions",
        description="RAM 10-bit and high-bitrate video encoder patches for ILCE-7M3 FW 4.04.",
        persistence="ram-only",
        required_fw="4.04",
        supported_models=("ILCE-7M3",),
        notes="RAM encoder mods require ILCE-7M3 FW 4.04.",
    ),
    "openmemories-tweak": UpstreamAdapter(
        id="openmemories-tweak",
        name="OpenMemories: Tweak",
        repo="ma1co/OpenMemories-Tweak",
        url="https://github.com/ma1co/OpenMemories-Tweak.git",
        commit_sha="d1acfe8dba7e8cfb1d6faf69549adfbf090dca09",
        license="MIT",
        category="jailbreak",
        description="Classic PMCA Android app unlocking recording limit, PAL/NTSC selector, and all languages on Gen 2 bodies.",
        persistence="persistent",
        required_fw=None,
        supported_models=("ILCE-7RM2", "ILCE-7M2", "ILCE-7SM2"),
        notes="Install via PMCA USB; verify APK icon assets before sideloading custom builds.",
    ),
    "recipe-lab-sony-pmca": UpstreamAdapter(
        id="recipe-lab-sony-pmca",
        name="Recipe Lab (Sony PMCA)",
        repo="voxivoid/recipe-lab-sony-pmca",
        url="https://github.com/voxivoid/recipe-lab-sony-pmca.git",
        commit_sha="5b89933da7f555c3539742109ed7929d1dba45ad",
        license="GPL-3.0",
        category="film",
        description="Persistent Fujifilm & Ricoh GR film recipe manager (format: 3) for PMCA bodies.",
        persistence="nvram",
        required_fw=None,
        supported_models=("ILCE-7RM2", "ILCE-7M2", "ILCE-7SM2"),
        notes="Writes Creative Style, WB shift, DRO, and Picture Profile parameters persistently.",
    ),
    "sonyalpha-film": UpstreamAdapter(
        id="sonyalpha-film",
        name="SonyAlpha Film (Live 3D-LUT Decomposer)",
        repo="jegly/sonyalpha-film",
        url="https://github.com/jegly/sonyalpha-film.git",
        commit_sha="b28f00a657597ef11e4e20ac16ec03646c6afebc",
        license="GPL-3.0",
        category="film",
        description="Live 3D-LUT decomposer applying 10-bit gamma curves and Q10 3x3 color matrices on CXD90014 PMCA cameras.",
        persistence="persistent",
        required_fw=None,
        supported_models=("ILCE-7RM2", "ILCE-7M2", "ILCE-7SM2"),
        notes="Consumes 4136-byte Big-Endian .bin LUT profiles.",
    ),
    "sony-cxd90014-swd-recovery": UpstreamAdapter(
        id="sony-cxd90014-swd-recovery",
        name="CXD90014 SWD Hardware Recovery",
        repo="PrintStructor/sony-cxd90014-swd-recovery",
        url="https://github.com/PrintStructor/sony-cxd90014-swd-recovery.git",
        commit_sha="cd017e6a977f4202c9b8802dd36ddd5b4c6dee3c",
        license="MIT",
        category="recovery",
        description="RP2040-Zero SWD/Fastboot unbrick and recovery toolkit for CXD90014 BIONZ X cameras.",
        persistence="hardware-recovery",
        required_fw=None,
        supported_models=("ILCE-7RM2", "ILCE-7M2", "ILCE-7SM2"),
        notes="Emergency hardware recovery for ScalarALauncher bootloops or corrupted NVRAM.",
    ),
}


CAMERA_REGISTRY: dict[str, CameraProfile] = {
    "ILCE-7M4": CameraProfile(
        model="ILCE-7M4",
        marketing_name="Alpha 7 IV (A7 IV)",
        generation="Gen 4",
        soc="BIONZ XR",
        aliases=("a7m4", "a7iv", "a74", "alpha7iv", "alpha7m4", "ilce7m4", "ilce-7m4"),
        opengate_supported=True,
        opengate_mode="RAM-only 4K/5.7K 3:2 OpenGate",
        opengate_required_fw="6.02",
        jailbreak_supported=True,
        jailbreak_mode="Service-Mode (pmca-re-reloaded)",
        jailbreak_features=("language", "palNtscSelectorXR", "fonts-restore", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("cube_17", "cube_33"),
        film_native_required_fw="6.02",
        film_summary="Persistent 17^3 LUT via a7iv-video-extensions (FW 6.02) + 17^3/33^3 .cube LUTs",
        pmca_supported=False,
        jp_font_restore_needed=True,
        adapters=("a7iv-open-gate-test", "a7iv-video-extensions", "pmca-re-reloaded"),
        recovery_note="RAM OpenGate resets cleanly after a 10-second battery pull. Keep a Backup.bin snapshot before service-mode changes.",
        notes="OpenGate and persistent video extensions strictly require FW 6.02.",
    ),
    "ILCE-7CM2": CameraProfile(
        model="ILCE-7CM2",
        marketing_name="Alpha 7C II (A7C II)",
        generation="Gen 5",
        soc="BIONZ XR",
        aliases=("a7c2", "a7cii", "alpha7cii", "alpha7c2", "ilce7cm2", "ilce-7cm2"),
        opengate_supported=True,
        opengate_mode="RAM-only 4K/5.7K 3:2 OpenGate",
        opengate_required_fw="2.01",
        jailbreak_supported=True,
        jailbreak_mode="Service-Mode (pmca-re-reloaded)",
        jailbreak_features=("palNtscSelectorXR", "language", "fonts-restore", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("a7look", "cube_17", "cube_33"),
        film_native_required_fw="2.01",
        film_summary="Native .a7look Creative Look injection (FW 2.01) + 17^3/33^3 .cube LUTs",
        pmca_supported=False,
        jp_font_restore_needed=True,
        adapters=("a7cii-open-gate-test", "a7c2-camera-tools", "a7c2-tools", "pmca-re-reloaded"),
        recovery_note="RAM OpenGate resets cleanly after a 10-second battery pull. Back up stock Creative Look tables before writing .a7look.",
        notes="OpenGate and native .a7look Creative Look injection strictly require FW 2.01.",
    ),
    "ILCE-7SM3": CameraProfile(
        model="ILCE-7SM3",
        marketing_name="Alpha 7S III (A7S III)",
        generation="Gen 4",
        soc="BIONZ XR",
        aliases=("a7s3", "a7siii", "alpha7siii", "alpha7s3", "ilce7sm3", "ilce-7sm3"),
        opengate_supported=True,
        opengate_mode="RAM-only 3840x2560 23.98p OpenGate",
        opengate_required_fw="5.01",
        jailbreak_supported=True,
        jailbreak_mode="Service-Mode (pmca-re-reloaded)",
        jailbreak_features=("language", "palNtscSelectorXR", "fonts-restore", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("cube_17", "cube_33"),
        film_native_required_fw=None,
        film_summary="Fuji/Ricoh 17^3 & 33^3 .cube LUTs (monitor/post) + FW 5.01 Shutter Angle PoC",
        pmca_supported=False,
        jp_font_restore_needed=True,
        adapters=("a7siii-open-gate-test", "a7s3-shutter-angle-501", "pmca-re-reloaded"),
        recovery_note="RAM OpenGate and Shutter Angle PoC reset cleanly after a 10-second battery pull.",
        notes="OpenGate and Shutter Angle PoC strictly require FW 5.01.",
    ),
    "ILCE-7M3": CameraProfile(
        model="ILCE-7M3",
        marketing_name="Alpha 7 III (A7 III)",
        generation="Gen 3",
        soc="BIONZ X (Signed)",
        aliases=("a7m3", "a7iii", "a73", "alpha7iii", "alpha7m3", "ilce7m3", "ilce-7m3"),
        opengate_supported=False,
        opengate_mode="Not supported (hardware/DSP pipeline limitation)",
        opengate_required_fw=None,
        jailbreak_supported=True,
        jailbreak_mode="Service-Mode + RAM Extensions (FW 4.04)",
        jailbreak_features=("recLimit", "language", "palNtscSelector", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("cube_17", "cube_33"),
        film_native_required_fw=None,
        film_summary="Fuji/Ricoh .cube LUTs + RAM LUT/shutter-sound & 10-bit/high-bitrate encoder mods (FW 4.04)",
        pmca_supported=False,
        jp_font_restore_needed=True,
        adapters=("pmca-re-reloaded", "a7m3-extension-toolbox", "a7iii-encoder-mods"),
        recovery_note="RAM mods reset after a 10-second battery pull. Keep original Backup.bin before modifying service-mode flags.",
        notes="OpenGate is not supported due to BIONZ X hardware/DSP readout limits. Service mode works on any FW; RAM mods require FW 4.04.",
    ),
    "ILCE-7RM3": CameraProfile(
        model="ILCE-7RM3",
        marketing_name="Alpha 7R III (A7R III)",
        generation="Gen 3",
        soc="BIONZ X (Signed)",
        aliases=("a7r3", "a7riii", "alpha7riii", "alpha7r3", "ilce7rm3", "ilce-7rm3"),
        opengate_supported=False,
        opengate_mode="Not supported (hardware/DSP pipeline limitation)",
        opengate_required_fw=None,
        jailbreak_supported=True,
        jailbreak_mode="Service-Mode (pmca-re-reloaded)",
        jailbreak_features=("recLimit", "language", "palNtscSelector", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("cube_17", "cube_33"),
        film_native_required_fw=None,
        film_summary="Fuji/Ricoh 17^3 & 33^3 .cube LUTs",
        pmca_supported=False,
        jp_font_restore_needed=True,
        adapters=("pmca-re-reloaded",),
        recovery_note="Keep original Backup.bin before changing recLimit, language, or PAL/NTSC settings.",
        notes="Service-mode jailbreak works on any firmware. OpenGate is not supported.",
    ),
    "ILCE-7RM2": CameraProfile(
        model="ILCE-7RM2",
        marketing_name="Alpha 7R II (A7R II)",
        generation="Gen 2",
        soc="CXD90014 BIONZ X (PMCA)",
        aliases=("a7r2", "a7rii", "alpha7rii", "alpha7r2", "ilce7rm2", "ilce-7rm2"),
        opengate_supported=False,
        opengate_mode="Not supported (Gen 2 CXD90014 hardware limitation)",
        opengate_required_fw=None,
        jailbreak_supported=True,
        jailbreak_mode="Full PMCA + OpenMemories-Tweak",
        jailbreak_features=("recLimit", "language", "palNtscSelector", "pmca-apps", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("pmca_recipe_lab", "pmca_lut_bin", "cube_17"),
        film_native_required_fw=None,
        film_summary="PMCA Recipe Lab (format: 3) + Live 3D-LUT Decomposer (sonyalpha-film .bin) + .cube LUTs",
        pmca_supported=True,
        jp_font_restore_needed=True,
        adapters=(
            "openmemories-tweak",
            "pmca-re-reloaded",
            "recipe-lab-sony-pmca",
            "sonyalpha-film",
            "sony-cxd90014-swd-recovery",
        ),
        recovery_note="Always run `a7ultra safety check-apk` before sideloading APKs to prevent ScalarALauncher XML-icon bootloop. Hardware unbrick via sony-cxd90014-swd-recovery (RP2040-Zero).",
        notes="Recommended FW 4.01 (works on any PMCA-capable FW).",
    ),
    "ILCE-7M2": CameraProfile(
        model="ILCE-7M2",
        marketing_name="Alpha 7 II (A7 II)",
        generation="Gen 2",
        soc="CXD90014 BIONZ X (PMCA)",
        aliases=("a7ii", "a7m2", "a72", "alpha7ii", "alpha7m2", "ilce7m2", "ilce-7m2"),
        opengate_supported=False,
        opengate_mode="Not supported (Gen 2 CXD90014 hardware limitation)",
        opengate_required_fw=None,
        jailbreak_supported=True,
        jailbreak_mode="Full PMCA + OpenMemories-Tweak",
        jailbreak_features=("recLimit", "language", "palNtscSelector", "pmca-apps", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("pmca_recipe_lab", "pmca_lut_bin", "cube_17"),
        film_native_required_fw=None,
        film_summary="PMCA Recipe Lab (format: 3) + Live 3D-LUT Decomposer (sonyalpha-film .bin) + .cube LUTs",
        pmca_supported=True,
        jp_font_restore_needed=True,
        adapters=(
            "openmemories-tweak",
            "pmca-re-reloaded",
            "recipe-lab-sony-pmca",
            "sonyalpha-film",
            "sony-cxd90014-swd-recovery",
        ),
        recovery_note="Always run `a7ultra safety check-apk` before sideloading APKs to prevent ScalarALauncher XML-icon bootloop. Hardware unbrick via sony-cxd90014-swd-recovery (RP2040-Zero).",
        notes="Recommended FW 4.01 (works on any PMCA-capable FW).",
    ),
    "ILCE-7SM2": CameraProfile(
        model="ILCE-7SM2",
        marketing_name="Alpha 7S II (A7S II)",
        generation="Gen 2",
        soc="CXD90014 BIONZ X (PMCA)",
        aliases=("a7s2", "a7sii", "alpha7sii", "alpha7s2", "ilce7sm2", "ilce-7sm2"),
        opengate_supported=False,
        opengate_mode="Not supported (Gen 2 CXD90014 hardware limitation)",
        opengate_required_fw=None,
        jailbreak_supported=True,
        jailbreak_mode="Full PMCA + OpenMemories-Tweak",
        jailbreak_features=("recLimit", "language", "palNtscSelector", "pmca-apps", "Backup.bin"),
        jailbreak_required_fw=None,
        film_backends=("pmca_recipe_lab", "pmca_lut_bin", "cube_17"),
        film_native_required_fw=None,
        film_summary="PMCA Recipe Lab (format: 3) + Live 3D-LUT Decomposer (sonyalpha-film .bin) + .cube LUTs",
        pmca_supported=True,
        jp_font_restore_needed=True,
        adapters=(
            "openmemories-tweak",
            "pmca-re-reloaded",
            "recipe-lab-sony-pmca",
            "sonyalpha-film",
            "sony-cxd90014-swd-recovery",
        ),
        recovery_note="Always run `a7ultra safety check-apk` before sideloading APKs to prevent ScalarALauncher XML-icon bootloop. Hardware unbrick via sony-cxd90014-swd-recovery (RP2040-Zero).",
        notes="Recommended FW 3.01 (works on any PMCA-capable FW).",
    ),
}


def _clean_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.strip().lower())


_ALIAS_INDEX: dict[str, str] = {}
for _canonical, _profile in CAMERA_REGISTRY.items():
    _ALIAS_INDEX[_clean_key(_canonical)] = _canonical
    for _alias in _profile.aliases:
        _ALIAS_INDEX[_clean_key(_alias)] = _canonical


def normalize_model(name: str) -> str:
    """Normalize a camera name or alias (e.g. 'a7r2', 'a7iv') to its canonical Sony code."""
    if not isinstance(name, str) or not name.strip():
        return ""
    cleaned = _clean_key(name)
    if cleaned in _ALIAS_INDEX:
        return _ALIAS_INDEX[cleaned]
    return name.strip().upper()


def get_camera(name: str) -> CameraProfile:
    """Look up a CameraProfile by canonical model code or alias.

    Raises KeyError with a helpful list of supported models if unknown.
    """
    canonical = normalize_model(name)
    if canonical in CAMERA_REGISTRY:
        return CAMERA_REGISTRY[canonical]
    supported = ", ".join(CAMERA_REGISTRY.keys())
    raise KeyError(
        f"Unknown Sony A7 camera model '{name}'. Supported models: {supported}."
    )


def list_cameras() -> list[CameraProfile]:
    """Return all registered Sony A7 camera profiles in canonical order."""
    return list(CAMERA_REGISTRY.values())
