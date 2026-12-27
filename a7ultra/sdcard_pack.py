"""Camera-tailored SD card pack builder for Sony A7 Ultra.

Zero external dependencies — Python 3 standard library only.
Generates a ready-to-copy SD card folder hierarchy tailored to a specific Sony
A7 camera body, complete with bilingual on-camera instructions and a
``SHA256SUMS.txt`` manifest verifying every generated file.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

from a7ultra.film_engine import (
    export_a7look,
    export_cube,
    export_recipe_lab_v3,
    export_sonyalpha_film_bin,
)
from a7ultra.film_recipes import FILM_RECIPES, FilmRecipe, get_recipe
from a7ultra.registry import CameraProfile, get_camera


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _render_bilingual_readme(
    profile: CameraProfile,
    selected_recipes: list[FilmRecipe],
    directories: list[str],
) -> str:
    """Build bilingual (EN + 繁體中文) SD card copy & on-camera instructions."""
    lines: list[str] = [
        "========================================================================",
        f"Sony A7 Ultra SD Card Pack — {profile.marketing_name} ({profile.model})",
        f"Sony A7 Ultra SD 卡一鍵部署包 — {profile.marketing_name} ({profile.model})",
        "========================================================================",
        "",
        f"Generation / 世代 : {profile.generation} ({profile.soc})",
        f"Film Backends     : {', '.join(profile.film_backends)}",
        f"Native Film FW    : {profile.film_native_required_fw or 'Any / 不限'}",
        f"Included Folders  : {', '.join(directories)}",
        f"Included Recipes  : {len(selected_recipes)}",
        "",
        "------------------------------------------------------------------------",
        "[English] Copy & On-Camera Usage Steps",
        "------------------------------------------------------------------------",
        "1. Format or prepare a FAT32 / exFAT SD card in your camera first.",
        "2. Copy the folders inside this pack directly to the ROOT of the SD card:",
    ]

    if "LUTS" in directories:
        if "pmca_lut_bin" in profile.film_backends:
            lines.append("   - LUTS/*.bin  -> Used by jegly/sonyalpha-film (Live 3D-LUT Decomposer on PMCA).")
        if "cube_17" in profile.film_backends:
            if profile.model == "ILCE-7M4":
                lines.append("   - LUTS/*.cube -> 17^3 User LUT slots via a7iv-video-extensions (FW 6.02) or monitor/NLE.")
            else:
                lines.append("   - LUTS/*.cube -> 17^3 Universal .cube LUTs for external monitors or NLE post-grading.")
    if "a7look" in directories:
        lines.append("   - a7look/*.a7look -> Native Creative Look tables for A7C II (FW 2.01) via a7c2-camera-tools.")
    if "RECIPES" in directories:
        lines.append("   - RECIPES/*.txt   -> Persistent format: 3 recipes for voxivoid/recipe-lab-sony-pmca.")

    lines.extend([
        "3. Verify file integrity before ejecting using SHA256SUMS.txt.",
        f"4. Safety / Recovery: {profile.recovery_note}",
        "",
        "------------------------------------------------------------------------",
        "[繁體中文] SD 卡複製與機身套用步驟",
        "------------------------------------------------------------------------",
        "1. 請先在相機內格式化 FAT32 / exFAT SD 卡。",
        "2. 將本資料夾內的子目錄直接複製到 SD 卡根目錄：",
    ])

    if "LUTS" in directories:
        if "pmca_lut_bin" in profile.film_backends:
            lines.append("   - LUTS/*.bin      -> 供 PMCA 機身 jegly/sonyalpha-film 即時套用 10-bit Gamma + 3x3 色彩矩陣。")
        if "cube_17" in profile.film_backends:
            if profile.model == "ILCE-7M4":
                lines.append("   - LUTS/*.cube     -> 供 A7 IV (FW 6.02) a7iv-video-extensions 載入 17^3 機身 LUT 或外接監看器。")
            else:
                lines.append("   - LUTS/*.cube     -> 通用 17^3 3D LUT，供外接監看器或剪輯軟體套用。")
    if "a7look" in directories:
        lines.append("   - a7look/*.a7look -> 供 A7C II (FW 2.01) 透過 a7c2-camera-tools 寫入原生創意外觀（Creative Look）。")
    if "RECIPES" in directories:
        lines.append("   - RECIPES/*.txt   -> 供 PMCA Recipe Lab (format: 3) 載入富士 / 理光 GR 膠片配方。")

    lines.extend([
        "3. 退出 SD 卡前，請以 SHA256SUMS.txt 核對所有檔案雜湊值。",
        f"4. 安全與復原提醒：{profile.recovery_note}",
        "",
        "------------------------------------------------------------------------",
        "Included Film Recipes / 內含膠片模擬配方",
        "------------------------------------------------------------------------",
    ])

    for rec in selected_recipes:
        lines.append(f"  - {rec.id:<22} | {rec.brand:<9} | {rec.name} ({rec.zh_name})")

    lines.append("")
    return "\n".join(lines)


def build_sd_pack(
    model: str,
    out_dir: str,
    recipes: list[str] | None = None,
) -> dict[str, Any]:
    """Build a camera-tailored SD card pack with bilingual README and SHA256SUMS.

    Parameters
    ----------
    model:
        Sony A7 model code or alias (e.g. ``"A7IV"``, ``"A7CII"``, ``"A7RII"``).
    out_dir:
        Output directory where the SD card folder structure will be created.
    recipes:
        Optional list of recipe IDs to include. If ``None``, all canonical
        recipes in ``FILM_RECIPES`` are packaged.

    Returns
    -------
    dict[str, Any]
        Pack summary including canonical model, created directories, generated
        relative file paths, README path, and SHA256SUMS path.
    """
    profile = get_camera(model)

    if recipes is None:
        selected_recipes = list(FILM_RECIPES.values())
    else:
        selected_recipes = [get_recipe(r) for r in recipes]

    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    created_dirs: set[str] = set()
    generated_paths: list[Path] = []

    backends = set(profile.film_backends)

    if "cube_17" in backends or "pmca_lut_bin" in backends:
        luts_dir = root / "LUTS"
        luts_dir.mkdir(parents=True, exist_ok=True)
        created_dirs.add("LUTS")

    if "a7look" in backends:
        a7look_dir = root / "a7look"
        a7look_dir.mkdir(parents=True, exist_ok=True)
        created_dirs.add("a7look")

    if "pmca_recipe_lab" in backends:
        recipes_dir = root / "RECIPES"
        recipes_dir.mkdir(parents=True, exist_ok=True)
        created_dirs.add("RECIPES")

    for rec in selected_recipes:
        if "cube_17" in backends:
            p = Path(export_cube(rec, str(root / "LUTS" / f"{rec.id}.cube"), size=17))
            generated_paths.append(p)
        if "pmca_lut_bin" in backends:
            p = Path(export_sonyalpha_film_bin(rec, str(root / "LUTS" / f"{rec.id}.bin")))
            generated_paths.append(p)
        if "a7look" in backends:
            p = Path(export_a7look(rec, str(root / "a7look" / f"{rec.id}.a7look")))
            generated_paths.append(p)
        if "pmca_recipe_lab" in backends:
            p = Path(export_recipe_lab_v3(rec, str(root / "RECIPES" / f"{rec.id}.txt")))
            generated_paths.append(p)

    sorted_dirs = sorted(created_dirs)
    readme_path = root / "README_ON_CAMERA.txt"
    readme_path.write_text(
        _render_bilingual_readme(profile, selected_recipes, sorted_dirs),
        encoding="utf-8",
    )
    generated_paths.append(readme_path)

    # Compute SHA256SUMS.txt over every generated file (sorted by POSIX relpath)
    rel_and_path = sorted(
        (os.path.relpath(p, root).replace(os.sep, "/"), p)
        for p in generated_paths
    )
    checksum_lines = [
        f"{_sha256_file(p)}  {rel}"
        for rel, p in rel_and_path
    ]
    checksums_path = root / "SHA256SUMS.txt"
    checksums_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    return {
        "model": profile.model,
        "marketing_name": profile.marketing_name,
        "out_dir": str(root),
        "film_backends": list(profile.film_backends),
        "recipes": [r.id for r in selected_recipes],
        "directories": sorted_dirs,
        "files": [rel for rel, _ in rel_and_path],
        "file_count": len(rel_and_path),
        "readme_path": str(readme_path),
        "checksums_path": str(checksums_path),
    }
