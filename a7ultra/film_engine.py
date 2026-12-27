"""Mathematical color-transform & 3-backend preset compiler for Sony A7 Ultra.

Zero external dependencies (Python 3 stdlib only). Compiles any ``FilmRecipe``
into four target deliverables across all Sony A7 generations:
  1. Iridas ``.cube`` 3D LUT (17^3 or 33^3, R-fastest) — Universal / A7 IV / A7S III / NLE
  2. A7C II ``.a7look`` JSON (native 5x9x9 s7 planar BT.709 YCbCr delta LUT, 1215 bytes)
  3. ``voxivoid/recipe-lab-sony-pmca`` ``format: 3`` NVRAM recipe ``.txt`` (A7R II / A7 II / A7S II)
  4. ``jegly/sonyalpha-film`` Big-Endian ``.bin`` (version + 1024x10-bit gamma + 3x3 Q10 matrix, 4136 bytes)
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import struct
from pathlib import Path
from typing import Any

from a7ultra.film_recipes import FILM_RECIPES, FilmRecipe

# BT.709 luma coefficients
_KR = 0.2126
_KG = 0.7152
_KB = 0.0722


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def _smooth_s_curve(x: float, contrast: float) -> float:
    """Smooth, strictly monotonic S-curve centered around 0.5 with exact 0 and 1 endpoints."""
    x = _clamp(x, 0.0, 1.0)
    if abs(contrast - 1.0) < 1e-6:
        return x
    if contrast > 1.0:
        # Normalized logistic sigmoid S-curve: strictly monotonic on [0, 1]
        k = (contrast - 1.0) * 6.0 + 1e-6
        lo = 1.0 / (1.0 + math.exp(0.5 * k))
        hi = 1.0 / (1.0 + math.exp(-0.5 * k))
        val = 1.0 / (1.0 + math.exp(-k * (x - 0.5)))
        return _clamp((val - lo) / (hi - lo), 0.0, 1.0)
    # Softened contrast (< 1.0): smooth blend toward flat midtone via inverse-S / power blend
    # Keep strictly monotonic by blending identity with a gentle cubic compression
    alpha = _clamp(1.0 - contrast, 0.0, 0.85)
    compressed = 0.5 + (x - 0.5) * (1.0 - 0.55 * alpha)
    return _clamp(compressed, 0.0, 1.0)


def evaluate_tone(recipe: FilmRecipe, x: float) -> float:
    """Evaluate the 1D luminance tone curve (S-curve + shadow lift + highlight rolloff)."""
    t = _smooth_s_curve(_clamp(x, 0.0, 1.0), recipe.contrast)

    # Highlight rolloff: soft-shoulder compression for upper highlights
    if recipe.highlight_rolloff > 0.0:
        # Smooth cubic shoulder: t - rolloff * t^3 / 2, scaled to preserve monotonicity
        # Derivative is 1 - 1.5 * rolloff * t^2 >= 0 for rolloff <= 0.66
        roll = _clamp(recipe.highlight_rolloff, 0.0, 0.5)
        t = t - roll * (t * t * t) * 0.45

    # Shadow lift: raise blacks smoothly while tapering toward highlights
    if recipe.shadow_lift > 0.0:
        lift = _clamp(recipe.shadow_lift, 0.0, 0.25)
        t = lift + t * (1.0 - lift)

    return _clamp(t, 0.0, 1.0)


def evaluate_rgb(recipe: FilmRecipe, r: float, g: float, b: float) -> tuple[float, float, float]:
    """Evaluate the full color-science pipeline for a single sRGB triplet in [0.0, 1.0].

    Pipeline:
      1. Input clamp to [0.0, 1.0]
      2. Per-channel tone curve (S-curve + highlight rolloff + shadow lift)
      3. 3x3 RGB color matrix
      4. Monochrome collapse OR warmth/tint + saturation + shadow/highlight split-toning
      5. Output clamp to [0.0, 1.0]
    """
    r0 = evaluate_tone(recipe, r)
    g0 = evaluate_tone(recipe, g)
    b0 = evaluate_tone(recipe, b)

    m = recipe.matrix_3x3
    rm = m[0][0] * r0 + m[0][1] * g0 + m[0][2] * b0
    gm = m[1][0] * r0 + m[1][1] * g0 + m[1][2] * b0
    bm = m[2][0] * r0 + m[2][1] * g0 + m[2][2] * b0

    rm = _clamp(rm, 0.0, 1.0)
    gm = _clamp(gm, 0.0, 1.0)
    bm = _clamp(bm, 0.0, 1.0)

    if recipe.is_monochrome:
        luma = _clamp(_KR * rm + _KG * gm + _KB * bm, 0.0, 1.0)
        return (luma, luma, luma)

    # Warmth (amber-blue axis) & tint (magenta-green axis)
    warmth = recipe.warmth
    tint = recipe.tint
    rw = rm * (1.0 + 0.35 * warmth + 0.15 * tint)
    gw = gm * (1.0 + 0.05 * warmth - 0.25 * tint)
    bw = bm * (1.0 - 0.35 * warmth + 0.15 * tint)

    # Saturation around BT.709 luminance
    luma = _KR * rw + _KG * gw + _KB * bw
    sat = recipe.saturation
    rs = luma + (rw - luma) * sat
    gs = luma + (gw - luma) * sat
    bs = luma + (bw - luma) * sat

    # Smooth split-toning (shadows weighted by (1 - luma)^2, highlights by luma^2)
    luma_c = _clamp(luma, 0.0, 1.0)
    sw = (1.0 - luma_c) * (1.0 - luma_c)
    hw = luma_c * luma_c
    st = recipe.shadow_tint
    ht = recipe.highlight_tint

    ro = _clamp(rs + sw * st[0] + hw * ht[0], 0.0, 1.0)
    go = _clamp(gs + sw * st[1] + hw * ht[1], 0.0, 1.0)
    bo = _clamp(bs + sw * st[2] + hw * ht[2], 0.0, 1.0)
    return (ro, go, bo)


def _rgb_to_ycbcr709(r: float, g: float, b: float) -> tuple[float, float, float]:
    """Convert sRGB [0, 1] to BT.709 Y in [0, 1] and Cb, Cr in [-0.5, 0.5]."""
    y = _KR * r + _KG * g + _KB * b
    cb = (b - y) / (2.0 * (1.0 - _KB))
    cr = (r - y) / (2.0 * (1.0 - _KR))
    return (y, cb, cr)


def _ycbcr709_to_rgb(y: float, cb: float, cr: float) -> tuple[float, float, float]:
    """Convert BT.709 Y in [0, 1], Cb/Cr in [-0.5, 0.5] to RGB."""
    r = y + 2.0 * (1.0 - _KR) * cr
    g = (
        y
        - (2.0 * _KB * (1.0 - _KB) / _KG) * cb
        - (2.0 * _KR * (1.0 - _KR) / _KG) * cr
    )
    b = y + 2.0 * (1.0 - _KB) * cb
    return (r, g, b)


def _ensure_parent(output_path: str) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def export_cube(recipe: FilmRecipe, output_path: str, size: int = 17) -> str:
    """Write a valid Iridas ``.cube`` 3D LUT in R-fastest order with ``size**3`` rows."""
    if size < 2:
        raise ValueError(f"LUT size must be >= 2, got {size}")
    path = _ensure_parent(output_path)
    denom = float(size - 1)
    lines: list[str] = [
        f"# Sony A7 Ultra Film Engine - {recipe.brand} {recipe.name}",
        f'TITLE "{recipe.name}"',
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    for b_idx in range(size):
        b_in = b_idx / denom
        for g_idx in range(size):
            g_in = g_idx / denom
            for r_idx in range(size):
                r_in = r_idx / denom
                ro, go, bo = evaluate_rgb(recipe, r_in, g_in, b_in)
                lines.append(f"{ro:.6f} {go:.6f} {bo:.6f}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


def export_a7look(recipe: FilmRecipe, output_path: str) -> str:
    """Write a valid Sony A7C II ``.a7look`` JSON file (5x9x9 s7 planar BT.709 YCbCr LUT).

    Payload is base64 of exactly 405 * 3 = 1215 signed 8-bit integers clamped to [-64, 63]:
    405 Y deltas, followed by 405 Cb deltas, followed by 405 Cr deltas.
    """
    path = _ensure_parent(output_path)

    y_steps = [i / 4.0 for i in range(5)]
    c_steps = [-0.5 + i / 8.0 for i in range(9)]

    y_deltas: list[int] = []
    cb_deltas: list[int] = []
    cr_deltas: list[int] = []

    for y_in in y_steps:
        for cb_in in c_steps:
            for cr_in in c_steps:
                r_raw, g_raw, b_raw = _ycbcr709_to_rgb(y_in, cb_in, cr_in)
                r_c = _clamp(r_raw, 0.0, 1.0)
                g_c = _clamp(g_raw, 0.0, 1.0)
                b_c = _clamp(b_raw, 0.0, 1.0)

                y0, cb0, cr0 = _rgb_to_ycbcr709(r_c, g_c, b_c)
                r1, g1, b1 = evaluate_rgb(recipe, r_c, g_c, b_c)
                y1, cb1, cr1 = _rgb_to_ycbcr709(r1, g1, b1)

                dy = max(-64, min(63, int(round((y1 - y0) * 127.0))))
                dcb = max(-64, min(63, int(round((cb1 - cb0) * 127.0))))
                dcr = max(-64, min(63, int(round((cr1 - cr0) * 127.0))))

                y_deltas.append(dy)
                cb_deltas.append(dcb)
                cr_deltas.append(dcr)

    planar = y_deltas + cb_deltas + cr_deltas
    raw_bytes = struct.pack(f"{len(planar)}b", *planar)
    table_b64 = base64.b64encode(raw_bytes).decode("ascii")

    payload: dict[str, Any] = {
        "schema": "a7c2-creative-look/1",
        "id": recipe.id,
        "name": recipe.name,
        "zh_name": recipe.zh_name,
        "brand": recipe.brand,
        "target": {
            "model": "ILCE-7CM2",
            "firmware": "2.01",
        },
        "base_look": "ST",
        "table_format": "native-5x9x9-s7-planar",
        "table_dims": [5, 9, 9],
        "table_base64": table_b64,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return str(path)


def export_recipe_lab_v3(recipe: FilmRecipe, output_path: str) -> str:
    """Write a ``voxivoid/recipe-lab-sony-pmca`` ``format: 3`` key-value ``.txt`` file."""
    path = _ensure_parent(output_path)
    lines = [
        "format: 3",
        f"id: {recipe.id}",
        f"name: {recipe.name}",
        f"brand: {recipe.brand}",
        f"creative_style: {recipe.creative_style}",
        f"style_contrast: {recipe.style_contrast}",
        f"style_saturation: {recipe.style_saturation}",
        f"style_sharpness: {recipe.style_sharpness}",
        f"wb_mode: {recipe.wb_mode}",
        f"wb_kelvin: {recipe.wb_kelvin}",
        f"wb_ab: {recipe.wb_ab}",
        f"wb_gm: {recipe.wb_gm}",
        f"ev: {recipe.ev:+.1f}",
        f"dro: {recipe.dro}",
        f"picture_effect: {recipe.picture_effect}",
        f"gamma: {recipe.gamma}",
        f"color_mode: {recipe.color_mode}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


def export_sonyalpha_film_bin(recipe: FilmRecipe, output_path: str) -> str:
    """Write a ``jegly/sonyalpha-film`` Big-Endian ``.bin`` file (exactly 4136 bytes).

    Binary layout (Big-Endian signed int32):
      - 1 * int32: version (1)
      - 1024 * int32: 10-bit luminance gamma curve (0..1023, monotonically non-decreasing)
      - 9 * int32: Q10 (round(val * 1024)) 3x3 RGB color matrix (row-major)
    """
    path = _ensure_parent(output_path)

    version = 1
    gamma_curve: list[int] = []
    prev = 0
    for i in range(1024):
        y = evaluate_tone(recipe, i / 1023.0)
        val = max(0, min(1023, int(round(y * 1023.0))))
        if val < prev:
            val = prev
        gamma_curve.append(val)
        prev = val

    matrix_q10: list[int] = [
        int(round(val * 1024.0))
        for row in recipe.matrix_3x3
        for val in row
    ]

    data = struct.pack(">i1024i9i", version, *gamma_curve, *matrix_q10)
    path.write_bytes(data)
    return str(path)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compile_all_presets(output_dir: str = "presets") -> dict[str, Any]:
    """Compile all 16 canonical film recipes across all 4 backends and write ``manifest.json``."""
    root = Path(output_dir)
    cube_dir = root / "cube_17"
    a7look_dir = root / "a7look"
    recipe_lab_dir = root / "pmca_recipe_lab"
    lut_bin_dir = root / "pmca_lut_bin"

    for d in (cube_dir, a7look_dir, recipe_lab_dir, lut_bin_dir):
        d.mkdir(parents=True, exist_ok=True)

    entries: list[dict[str, Any]] = []
    for recipe in FILM_RECIPES.values():
        cube_path = Path(export_cube(recipe, str(cube_dir / f"{recipe.id}.cube"), size=17))
        a7look_path = Path(export_a7look(recipe, str(a7look_dir / f"{recipe.id}.a7look")))
        lab_path = Path(export_recipe_lab_v3(recipe, str(recipe_lab_dir / f"{recipe.id}.txt")))
        bin_path = Path(export_sonyalpha_film_bin(recipe, str(lut_bin_dir / f"{recipe.id}.bin")))

        artifacts = {}
        for fmt_key, artifact_path in (
            ("cube_17", cube_path),
            ("a7look", a7look_path),
            ("pmca_recipe_lab", lab_path),
            ("pmca_lut_bin", bin_path),
        ):
            rel = os.path.relpath(artifact_path, root).replace(os.sep, "/")
            artifacts[fmt_key] = {
                "path": rel,
                "size_bytes": artifact_path.stat().st_size,
                "sha256": _sha256_file(artifact_path),
            }

        entries.append(
            {
                "id": recipe.id,
                "name": recipe.name,
                "zh_name": recipe.zh_name,
                "brand": recipe.brand,
                "category": recipe.category,
                "is_monochrome": recipe.is_monochrome,
                "artifacts": artifacts,
            }
        )

    manifest: dict[str, Any] = {
        "schema": "sony-a7-ultra-presets-manifest/1",
        "recipe_count": len(entries),
        "recipes": entries,
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest
