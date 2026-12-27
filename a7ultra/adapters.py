"""Upstream adapter orchestrator and workflow planner for Sony A7 Ultra.

Zero external dependencies — Python 3 standard library only.
"""

from __future__ import annotations

import os
import re
import subprocess
from typing import Any

from a7ultra.registry import (
    UPSTREAM_ADAPTERS,
    CameraProfile,
    UpstreamAdapter,
    get_camera,
    normalize_model,
)
from a7ultra.safety import validate_firmware_target

_GIT_SHA1_RE = re.compile(r"^[0-9a-fA-F]{40}$")


def list_adapters() -> list[UpstreamAdapter]:
    """Return all pinned upstream adapters."""
    return list(UPSTREAM_ADAPTERS.values())


def _select_adapters_for_operation(camera: CameraProfile, operation: str) -> list[str]:
    op = operation.strip().lower()
    if op == "opengate":
        return [
            aid
            for aid in camera.adapters
            if UPSTREAM_ADAPTERS[aid].category == "opengate"
        ]
    if op == "jailbreak":
        return [
            aid
            for aid in camera.adapters
            if UPSTREAM_ADAPTERS[aid].category in ("jailbreak", "extensions")
        ]
    if op == "film_native":
        native = [
            aid
            for aid in camera.adapters
            if UPSTREAM_ADAPTERS[aid].category in ("film", "extensions")
            and aid not in ("recipe-lab-sony-pmca", "sonyalpha-film")
        ]
        return native
    if op == "film_pmca":
        return [
            aid
            for aid in camera.adapters
            if aid in ("recipe-lab-sony-pmca", "sonyalpha-film", "pmca-re-reloaded")
        ]
    return []


def _build_commands(
    camera: CameraProfile,
    operation: str,
    adapter_ids: list[str],
) -> list[str]:
    op = operation.strip().lower()
    cmds: list[str] = []

    if op == "opengate":
        for aid in adapter_ids:
            cmds.append(f"python3 -m a7ultra adapter fetch {aid}")
        cmds.append(
            f"# Confirm camera {camera.model} is on exact FW {camera.opengate_required_fw} "
            "with battery >= 50% and USB set to Mass Storage / MTP per upstream README"
        )
        cmds.append(
            f"# Run RAM-only OpenGate payload from .a7ultra_cache/{adapter_ids[0] if adapter_ids else 'adapter'}"
        )
        cmds.append("# Recovery: pull battery for 10 seconds to clear RAM patch cleanly")
        return cmds

    if op == "jailbreak":
        cmds.append("pmca-console backup --out Backup.bin")
        if camera.pmca_supported:
            cmds.append("python3 -m a7ultra adapter fetch openmemories-tweak")
            cmds.append(
                "python3 -m a7ultra safety check-apk .a7ultra_cache/openmemories-tweak/OpenMemories-Tweak.apk"
            )
            cmds.append(
                "pmca-console install -f .a7ultra_cache/openmemories-tweak/OpenMemories-Tweak.apk"
            )
        else:
            cmds.append(
                "# If JP-region body and switching to Chinese: pmca-console fonts --restore"
            )
            cmds.append("pmca-console servicemode --unlock")
            if "palNtscSelectorXR" in camera.jailbreak_features:
                cmds.append("pmca-console tweak --enable palNtscSelectorXR --enable language")
            else:
                cmds.append("pmca-console tweak --enable recLimit --enable palNtscSelector --enable language")
        return cmds

    if op == "film_native":
        if camera.model == "ILCE-7CM2":
            cmds.append("python3 -m a7ultra adapter fetch a7c2-camera-tools")
            cmds.append(
                "python3 -m a7ultra film export fuji-classic-chrome --format a7look --out presets/a7look"
            )
            cmds.append(
                "# Inject presets/a7look/*.a7look into ILCE-7CM2 (FW 2.01) via a7c2-camera-tools"
            )
        elif camera.model == "ILCE-7M4":
            cmds.append("python3 -m a7ultra adapter fetch a7iv-video-extensions")
            cmds.append(
                "python3 -m a7ultra film export fuji-classic-chrome --format cube17 --out presets/cube_17"
            )
            cmds.append(
                "# Load 17^3 .cube LUT onto ILCE-7M4 (FW 6.02) via a7iv-video-extensions"
            )
        else:
            cmds.append(
                "python3 -m a7ultra film export fuji-classic-chrome --format cube33 --out presets/cube_33"
            )
            cmds.append(
                f"# Load exported .cube LUT into external monitor or NLE for {camera.model}"
            )
        return cmds

    # film_pmca
    cmds.append("python3 -m a7ultra adapter fetch recipe-lab-sony-pmca")
    cmds.append("python3 -m a7ultra adapter fetch sonyalpha-film")
    cmds.append(
        "python3 -m a7ultra film export fuji-classic-chrome --format recipe-lab --out presets/pmca_recipe_lab"
    )
    cmds.append(
        "python3 -m a7ultra film export fuji-classic-chrome --format pmca-bin --out presets/pmca_lut_bin"
    )
    cmds.append(
        "# Copy presets/pmca_recipe_lab/*.txt to SD card for Recipe Lab, or presets/pmca_lut_bin/*.bin for sonyalpha-film"
    )
    return cmds


def build_workflow_plan(
    model: str,
    operation: str,
    current_fw: str | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Validate safety gates and return a structured workflow plan."""
    safety = validate_firmware_target(model, current_fw, operation)
    canonical = normalize_model(model)

    try:
        camera = get_camera(model)
    except KeyError:
        return {
            "model": canonical or model,
            "operation": operation,
            "current_fw": current_fw,
            "dry_run": dry_run,
            "allowed": False,
            "safety": safety,
            "commands": [],
            "adapters": [],
            "recovery_note": "Unknown camera model; no operations allowed.",
        }

    adapter_ids = _select_adapters_for_operation(camera, operation)
    commands = _build_commands(camera, operation, adapter_ids) if safety.ok else []

    return {
        "model": camera.model,
        "marketing_name": camera.marketing_name,
        "operation": operation,
        "current_fw": current_fw,
        "dry_run": dry_run,
        "allowed": safety.ok,
        "safety": safety,
        "commands": commands,
        "adapters": adapter_ids,
        "recovery_note": camera.recovery_note,
    }


def fetch_adapter(
    adapter_id: str,
    dest_root: str = ".a7ultra_cache",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Clone or update a pinned upstream adapter repository.

    When `dry_run=True`, returns the exact git commands and license attribution
    without executing any network or filesystem operations.
    """
    if adapter_id not in UPSTREAM_ADAPTERS:
        available = ", ".join(UPSTREAM_ADAPTERS.keys())
        raise KeyError(
            f"Unknown upstream adapter '{adapter_id}'. Available adapters: {available}."
        )

    adapter = UPSTREAM_ADAPTERS[adapter_id]
    dest_path = os.path.join(dest_root, adapter.id)

    if adapter.id == "pmca-re-reloaded":
        return {
            "adapter_id": adapter.id,
            "name": adapter.name,
            "repo": adapter.repo,
            "url": adapter.url,
            "commit_sha": adapter.commit_sha,
            "license": adapter.license,
            "dest_path": ".",
            "dry_run": dry_run,
            "commands": ["# Already included as the base repository (pmca-re-reloaded, MIT)."],
            "status": "local",
        }

    is_sha1 = bool(_GIT_SHA1_RE.match(adapter.commit_sha))
    repo_exists = os.path.isdir(os.path.join(dest_path, ".git"))

    if repo_exists:
        git_cmds: list[list[str]] = [
            ["git", "-C", dest_path, "fetch", "--all", "--tags"],
        ]
    else:
        git_cmds = [
            ["git", "clone", adapter.url, dest_path],
        ]

    if is_sha1:
        git_cmds.append(["git", "-C", dest_path, "checkout", adapter.commit_sha])

    cmd_strings = [" ".join(cmd) for cmd in git_cmds]
    if not is_sha1:
        cmd_strings.append(
            f"# Verify upstream artifact/release digest: {adapter.commit_sha}"
        )

    if dry_run:
        return {
            "adapter_id": adapter.id,
            "name": adapter.name,
            "repo": adapter.repo,
            "url": adapter.url,
            "commit_sha": adapter.commit_sha,
            "license": adapter.license,
            "dest_path": dest_path,
            "dry_run": True,
            "commands": cmd_strings,
            "status": "dry-run",
        }

    os.makedirs(dest_root, exist_ok=True)
    for cmd in git_cmds:
        subprocess.run(cmd, check=True, capture_output=True, text=True)

    return {
        "adapter_id": adapter.id,
        "name": adapter.name,
        "repo": adapter.repo,
        "url": adapter.url,
        "commit_sha": adapter.commit_sha,
        "license": adapter.license,
        "dest_path": dest_path,
        "dry_run": False,
        "commands": cmd_strings,
        "status": "fetched",
    }
