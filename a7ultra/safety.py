"""Anti-brick safety guard for Sony A7 Ultra.

Enforces strict firmware version locks, PMCA APK ScalarALauncher bootloop
detection, JP-region CN font warnings, and SHA-256 verification using Python 3
stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
import posixpath
import zipfile

from a7ultra.registry import get_camera

VALID_OPERATIONS = ("opengate", "jailbreak", "film_native", "film_pmca")


@dataclass
class SafetyReport:
    """Structured result of a preflight safety check."""

    ok: bool
    risk_level: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checks: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "risk_level": self.risk_level,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "checks": list(self.checks),
        }


def _normalize_fw(fw: str | None) -> str | None:
    if fw is None:
        return None
    cleaned = fw.strip()
    if cleaned.lower().startswith("v"):
        cleaned = cleaned[1:].strip()
    return cleaned or None


def compute_sha256(path: str) -> str:
    """Compute the SHA-256 hex digest of a file."""
    hasher = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def check_jp_font_warning(model: str, region: str | None) -> list[str]:
    """Return warnings if a Japanese-region body is about to switch to Chinese."""
    if not region or not region.strip():
        return []
    reg = region.strip().upper()
    if reg not in {"JP", "JPN", "JAPAN"}:
        return []

    try:
        camera = get_camera(model)
        label = f"{camera.model} ({camera.marketing_name})"
        needs_restore = camera.jp_font_restore_needed
    except KeyError:
        label = model
        needs_restore = True

    if not needs_restore:
        return []

    return [
        (
            f"JP-region body detected ({label}): Japanese Sony firmware omits CJK font "
            "tables. Run `pmca-console fonts --restore` BEFORE switching the menu "
            "language to Chinese, or menus will render blank/corrupted."
        )
    ]


def validate_firmware_target(
    model: str,
    current_fw: str | None,
    operation: str,
) -> SafetyReport:
    """Validate whether `operation` is safe to run on `model` at `current_fw`.

    Operations:
      - "opengate": strictly enforces exact firmware match and hardware support.
      - "jailbreak": validates service-mode / PMCA support and any FW constraints.
      - "film_native": enforces FW lock for native NVRAM/.a7look/extension film
        injection; allows standard .cube workflows on non-FW-pinned bodies.
      - "film_pmca": requires a Gen 2 CXD90014 PMCA-capable camera.
    """
    op = operation.strip().lower() if isinstance(operation, str) else ""
    if op not in VALID_OPERATIONS:
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=[
                f"Unsupported operation '{operation}'. Expected one of: "
                + ", ".join(VALID_OPERATIONS)
                + "."
            ],
        )

    try:
        camera = get_camera(model)
    except KeyError as exc:
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=[str(exc)],
        )

    fw = _normalize_fw(current_fw)
    checks: list[str] = [
        f"Resolved target camera: {camera.model} ({camera.marketing_name}, {camera.soc})."
    ]
    warnings: list[str] = []
    errors: list[str] = []

    if op == "opengate":
        if not camera.opengate_supported:
            errors.append(
                f"OpenGate is NOT supported on {camera.model}: {camera.opengate_mode}."
            )
            return SafetyReport(
                ok=False,
                risk_level="blocked",
                errors=errors,
                warnings=warnings,
                checks=checks,
            )

        required_fw = camera.opengate_required_fw
        if required_fw is not None:
            if fw is None:
                errors.append(
                    f"Firmware version is REQUIRED for OpenGate on {camera.model}. "
                    f"Exact verified target is FW {required_fw}; supply --fw {required_fw} "
                    "after confirming in camera Setup -> Version."
                )
            elif fw != required_fw:
                errors.append(
                    f"STRICT FIRMWARE MISMATCH on {camera.model}: detected FW {fw}, "
                    f"but OpenGate requires exact FW {required_fw}. Refusing to proceed "
                    "because mismatched memory offsets can crash or brick the camera."
                )
            else:
                checks.append(
                    f"Exact firmware match verified for OpenGate: FW {fw} == {required_fw}."
                )

        if errors:
            return SafetyReport(
                ok=False,
                risk_level="blocked",
                errors=errors,
                warnings=warnings,
                checks=checks,
            )

        warnings.append(
            "OpenGate patch is RAM-only. If the body freezes or becomes unstable, "
            "pull the battery for 10 seconds to restore stock behavior."
        )
        return SafetyReport(
            ok=True,
            risk_level="medium",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    if op == "jailbreak":
        if not camera.jailbreak_supported:
            errors.append(f"Jailbreak is not supported on {camera.model}.")
            return SafetyReport(
                ok=False,
                risk_level="blocked",
                errors=errors,
                warnings=warnings,
                checks=checks,
            )

        required_fw = camera.jailbreak_required_fw
        if required_fw is not None:
            if fw is None or fw != required_fw:
                errors.append(
                    f"Jailbreak on {camera.model} requires exact FW {required_fw} "
                    f"(got {fw or 'none'})."
                )
                return SafetyReport(
                    ok=False,
                    risk_level="blocked",
                    errors=errors,
                    warnings=warnings,
                    checks=checks,
                )
            checks.append(f"Exact firmware match verified: FW {fw}.")
        else:
            checks.append(
                f"{camera.jailbreak_mode} supports any firmware on {camera.model}"
                + (f" (reported FW {fw})." if fw else ".")
            )

        if camera.model == "ILCE-7M3" and fw is not None and fw != "4.04":
            warnings.append(
                f"Service-mode jailbreak works on ILCE-7M3 FW {fw}, but RAM extension "
                "mods (A7M3-Extension-Toolbox / a7iii-encoder-mods) strictly require FW 4.04."
            )

        if camera.pmca_supported:
            warnings.append(
                "PMCA body detected: run `check_pmca_apk` on every APK before sideloading "
                "to prevent ScalarALauncher XML-icon bootloops."
            )

        warnings.append(
            "Back up Backup.bin (and NVRAM settings) before applying persistent service-mode flags."
        )
        return SafetyReport(
            ok=True,
            risk_level="medium",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    if op == "film_native":
        required_fw = camera.film_native_required_fw
        if required_fw is not None:
            if fw is None:
                errors.append(
                    f"Firmware version is REQUIRED for native film injection on {camera.model}. "
                    f"Exact verified target is FW {required_fw}."
                )
            elif fw != required_fw:
                errors.append(
                    f"STRICT FIRMWARE MISMATCH on {camera.model}: detected FW {fw}, "
                    f"but native film injection requires exact FW {required_fw}."
                )
            else:
                checks.append(
                    f"Exact firmware match verified for native film injection: FW {fw} == {required_fw}."
                )

            if errors:
                return SafetyReport(
                    ok=False,
                    risk_level="blocked",
                    errors=errors,
                    warnings=warnings,
                    checks=checks,
                )

            warnings.append(
                "Back up stock Creative Look / User LUT slots before writing native film profiles."
            )
            return SafetyReport(
                ok=True,
                risk_level="medium",
                errors=errors,
                warnings=warnings,
                checks=checks,
            )

        checks.append(
            f"{camera.model} uses firmware-independent .cube LUT export ({camera.film_summary})."
        )
        return SafetyReport(
            ok=True,
            risk_level="low",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    # op == "film_pmca"
    if not camera.pmca_supported:
        errors.append(
            f"{camera.model} ({camera.soc}) does not support PMCA apps. "
            "Use `film_native` (.a7look / User LUT) or standard .cube LUT export instead."
        )
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    checks.append(
        f"{camera.model} supports PMCA film workflows (Recipe Lab format: 3 and sonyalpha-film .bin)."
    )
    warnings.append(
        "Inspect any PMCA APK with `check_pmca_apk` before installing to avoid ScalarALauncher bootloops."
    )
    return SafetyReport(
        ok=True,
        risk_level="medium",
        errors=errors,
        warnings=warnings,
        checks=checks,
    )


def _is_launcher_icon_name(filename: str) -> bool:
    stem = posixpath.splitext(posixpath.basename(filename).lower())[0]
    return (
        stem == "icon"
        or stem.startswith("icon_")
        or "ic_launcher" in stem
    )


def _is_res_drawable_or_mipmap(entry_path: str) -> bool:
    norm = entry_path.replace("\\", "/").lower()
    parts = norm.split("/")
    if len(parts) < 3 or parts[0] != "res":
        return False
    res_dir = parts[1]
    return res_dir.startswith("drawable") or res_dir.startswith("mipmap")


def check_pmca_apk(apk_path: str) -> SafetyReport:
    """Inspect a PMCA .apk archive for ScalarALauncher XML-icon bootloop risk.

    CXD90014 cameras (A7R II / A7 II / A7S II) run an old Android launcher
    (`ScalarALauncher`) that crashes in a bootloop if an installed app declares
    an XML/vector/adaptive launcher icon without a PNG bitmap fallback.
    """
    errors: list[str] = []
    warnings: list[str] = []
    checks: list[str] = []

    if not os.path.isfile(apk_path):
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=[f"APK file not found: {apk_path}"],
        )

    sha256 = compute_sha256(apk_path)
    checks.append(f"SHA-256: {sha256}")

    if not zipfile.is_zipfile(apk_path):
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=[f"File is not a valid APK/ZIP archive: {apk_path}"],
            checks=checks,
        )

    try:
        with zipfile.ZipFile(apk_path, "r") as zf:
            names = zf.namelist()
    except zipfile.BadZipFile as exc:
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=[f"Corrupted APK/ZIP archive: {exc}"],
            checks=checks,
        )

    if "AndroidManifest.xml" not in names:
        errors.append("Missing AndroidManifest.xml — archive is not a valid Android APK.")
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )
    checks.append("Verified AndroidManifest.xml is present.")

    xml_launcher_icons: list[str] = []
    png_launcher_icons: list[str] = []

    for entry in names:
        if not _is_res_drawable_or_mipmap(entry):
            continue
        lower = entry.lower()
        if not _is_launcher_icon_name(lower):
            continue
        if lower.endswith(".xml"):
            xml_launcher_icons.append(entry)
        elif lower.endswith(".png"):
            png_launcher_icons.append(entry)

    if xml_launcher_icons and not png_launcher_icons:
        errors.append(
            "ScalarALauncher BOOTLOOP RISK: found XML launcher icon(s) "
            f"({', '.join(xml_launcher_icons)}) with NO PNG bitmap icons in "
            "res/drawable* or res/mipmap*. Installing this APK on A7RII/A7II/A7SII "
            "can trigger a ScalarALauncher bootloop! Replace with PNG launcher icons."
        )
        return SafetyReport(
            ok=False,
            risk_level="blocked",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    if xml_launcher_icons and png_launcher_icons:
        checks.append(
            f"Found PNG launcher icon(s): {', '.join(png_launcher_icons)}."
        )
        warnings.append(
            "APK contains both XML launcher icon(s) "
            f"({', '.join(xml_launcher_icons)}) and PNG fallback(s). Verify "
            "AndroidManifest.xml resolves to a PNG icon on Android 2.3/4.x "
            "to avoid ScalarALauncher crashes."
        )
        return SafetyReport(
            ok=True,
            risk_level="medium",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    if png_launcher_icons:
        checks.append(
            f"Safe PNG launcher icon(s) verified ({len(png_launcher_icons)} found); "
            "no XML launcher icons detected."
        )
        return SafetyReport(
            ok=True,
            risk_level="low",
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    warnings.append(
        "No standard ic_launcher/icon PNG found under res/drawable* or res/mipmap*. "
        "Verify the manifest android:icon points to a valid PNG bitmap before sideloading."
    )
    return SafetyReport(
        ok=True,
        risk_level="medium",
        errors=errors,
        warnings=warnings,
        checks=checks,
    )
