"""Iridas ``.cube`` 3D LUT parser & cross-format converter for Sony A7 Ultra.

Zero external dependencies — Python 3 standard library only.
Supports parsing any 3D Iridas ``.cube`` LUT (17^3, 33^3, 65^3, etc.) with
trilinear interpolation, and converting it into:
  1. Sony A7C II ``.a7look`` JSON (5x9x9 s7 planar BT.709 YCbCr, 1215 bytes)
  2. ``jegly/sonyalpha-film`` 4136-byte Big-Endian ``.bin`` (ALS gamma + Q10 3x3 matrix)
  3. Resampled 17^3 ``.cube`` for Sony A7 IV native 17^3 LUT slots
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import struct
from typing import Any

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


def _rgb_to_ycbcr709(r: float, g: float, b: float) -> tuple[float, float, float]:
    y = _KR * r + _KG * g + _KB * b
    cb = (b - y) / (2.0 * (1.0 - _KB))
    cr = (r - y) / (2.0 * (1.0 - _KR))
    return (y, cb, cr)


def _ycbcr709_to_rgb(y: float, cb: float, cr: float) -> tuple[float, float, float]:
    r = y + 2.0 * (1.0 - _KR) * cr
    g = (
        y
        - (2.0 * _KB * (1.0 - _KB) / _KG) * cb
        - (2.0 * _KR * (1.0 - _KR) / _KG) * cr
    )
    b = y + 2.0 * (1.0 - _KB) * cb
    return (r, g, b)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "custom-lut"


@dataclass
class CubeLUT:
    """In-memory Iridas 3D ``.cube`` LUT (R-fastest indexing)."""

    title: str
    size: int
    domain_min: tuple[float, float, float]
    domain_max: tuple[float, float, float]
    table: list[tuple[float, float, float]]

    def __post_init__(self) -> None:
        expected = self.size ** 3
        if self.size < 2:
            raise ValueError(f"LUT_3D_SIZE must be >= 2, got {self.size}")
        if len(self.table) != expected:
            raise ValueError(
                f"Expected {expected} LUT entries for size {self.size}^3, got {len(self.table)}"
            )

    def _at(self, r_idx: int, g_idx: int, b_idx: int) -> tuple[float, float, float]:
        s = self.size
        return self.table[(b_idx * s + g_idx) * s + r_idx]

    def sample(self, r: float, g: float, b: float) -> tuple[float, float, float]:
        """Evaluate the 3D LUT at ``(r, g, b)`` using trilinear interpolation."""
        dmin = self.domain_min
        dmax = self.domain_max

        rn = (r - dmin[0]) / (dmax[0] - dmin[0]) if dmax[0] != dmin[0] else 0.0
        gn = (g - dmin[1]) / (dmax[1] - dmin[1]) if dmax[1] != dmin[1] else 0.0
        bn = (b - dmin[2]) / (dmax[2] - dmin[2]) if dmax[2] != dmin[2] else 0.0

        rn = _clamp(rn, 0.0, 1.0)
        gn = _clamp(gn, 0.0, 1.0)
        bn = _clamp(bn, 0.0, 1.0)

        scale = float(self.size - 1)
        rf = rn * scale
        gf = gn * scale
        bf = bn * scale

        r0 = int(math.floor(rf))
        g0 = int(math.floor(gf))
        b0 = int(math.floor(bf))
        r1 = min(r0 + 1, self.size - 1)
        g1 = min(g0 + 1, self.size - 1)
        b1 = min(b0 + 1, self.size - 1)

        dr = rf - r0
        dg = gf - g0
        db = bf - b0

        c000 = self._at(r0, g0, b0)
        c100 = self._at(r1, g0, b0)
        c010 = self._at(r0, g1, b0)
        c110 = self._at(r1, g1, b0)
        c001 = self._at(r0, g0, b1)
        c101 = self._at(r1, g0, b1)
        c011 = self._at(r0, g1, b1)
        c111 = self._at(r1, g1, b1)

        out = [0.0, 0.0, 0.0]
        for ch in range(3):
            c00 = c000[ch] * (1.0 - dr) + c100[ch] * dr
            c10 = c010[ch] * (1.0 - dr) + c110[ch] * dr
            c01 = c001[ch] * (1.0 - dr) + c101[ch] * dr
            c11 = c011[ch] * (1.0 - dr) + c111[ch] * dr
            c0 = c00 * (1.0 - dg) + c10 * dg
            c1 = c01 * (1.0 - dg) + c11 * dg
            out[ch] = c0 * (1.0 - db) + c1 * db
        return (out[0], out[1], out[2])


def parse_cube(path: str) -> CubeLUT:
    """Parse an Iridas ``.cube`` 3D LUT file (supports 17^3, 33^3, 65^3, etc.)."""
    file_path = Path(path)
    title = file_path.stem
    size: int | None = None
    domain_min: tuple[float, float, float] = (0.0, 0.0, 0.0)
    domain_max: tuple[float, float, float] = (1.0, 1.0, 1.0)
    table: list[tuple[float, float, float]] = []

    with file_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            # Strip inline comments if present
            if "#" in line:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue

            upper = line.upper()
            if upper.startswith("TITLE"):
                rest = line[5:].strip()
                if len(rest) >= 2 and rest[0] == '"' and rest[-1] == '"':
                    rest = rest[1:-1]
                if rest:
                    title = rest
                continue
            if upper.startswith("LUT_3D_SIZE"):
                parts = line.split()
                if len(parts) < 2:
                    raise ValueError(f"Line {line_no}: malformed LUT_3D_SIZE directive")
                size = int(parts[1])
                continue
            if upper.startswith("LUT_1D_SIZE"):
                raise ValueError(f"Line {line_no}: 1D .cube LUTs are not supported; expected 3D LUT")
            if upper.startswith("DOMAIN_MIN"):
                parts = line.split()
                if len(parts) != 4:
                    raise ValueError(f"Line {line_no}: malformed DOMAIN_MIN")
                domain_min = (float(parts[1]), float(parts[2]), float(parts[3]))
                continue
            if upper.startswith("DOMAIN_MAX"):
                parts = line.split()
                if len(parts) != 4:
                    raise ValueError(f"Line {line_no}: malformed DOMAIN_MAX")
                domain_max = (float(parts[1]), float(parts[2]), float(parts[3]))
                continue
            if upper.startswith(("LUT_3D_INPUT_RANGE", "LUT_1D_INPUT_RANGE")):
                continue

            parts = line.split()
            if len(parts) == 3:
                table.append((float(parts[0]), float(parts[1]), float(parts[2])))
            else:
                raise ValueError(f"Line {line_no}: unexpected .cube token '{line}'")

    if size is None:
        raise ValueError(f"Missing LUT_3D_SIZE header in '{path}'")

    return CubeLUT(
        title=title,
        size=size,
        domain_min=domain_min,
        domain_max=domain_max,
        table=table,
    )


def convert_cube_to_a7look(lut: CubeLUT, output_path: str, name: str) -> str:
    """Compile any ``CubeLUT`` into an A7C II ``a7c2-creative-look/1`` ``.a7look`` JSON.

    Produces a 5x9x9 s7 planar BT.709 YCbCr delta LUT (1215 signed int8 bytes in
    ``[-64, 63]``, base64-encoded).
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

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
                r1, g1, b1 = lut.sample(r_c, g_c, b_c)
                r1 = _clamp(r1, 0.0, 1.0)
                g1 = _clamp(g1, 0.0, 1.0)
                b1 = _clamp(b1, 0.0, 1.0)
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
        "id": _slugify(name),
        "name": name,
        "zh_name": name,
        "brand": "Custom",
        "target": {
            "model": "ILCE-7CM2",
            "firmware": "2.01",
        },
        "base_look": "ST",
        "table_format": "native-5x9x9-s7-planar",
        "table_dims": [5, 9, 9],
        "table_base64": table_b64,
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return str(out)


def _isotonic_non_decreasing(values: list[float]) -> list[float]:
    """Pool-Adjacent-Violators (PAV) isotonic regression for non-decreasing curves."""
    # Each block is [weighted_sum, count]
    blocks: list[list[float]] = []
    for v in values:
        blocks.append([v, 1.0])
        while len(blocks) >= 2:
            avg_prev = blocks[-2][0] / blocks[-2][1]
            avg_curr = blocks[-1][0] / blocks[-1][1]
            if avg_prev > avg_curr:
                blocks[-2][0] += blocks[-1][0]
                blocks[-2][1] += blocks[-1][1]
                blocks.pop()
            else:
                break
    result: list[float] = []
    for total, count in blocks:
        avg = total / count
        result.extend([avg] * int(count))
    return result


def _solve_3x3(a: list[list[float]], b: list[float]) -> list[float]:
    """Solve 3x3 linear system A x = b via Gaussian elimination with partial pivoting."""
    mat = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda r: abs(mat[r][col]))
        if abs(mat[pivot][col]) < 1e-12:
            # Fallback to identity row if singular
            return [1.0 if i == col else 0.0 for i in range(3)]
        if pivot != col:
            mat[col], mat[pivot] = mat[pivot], mat[col]
        piv_val = mat[col][col]
        for j in range(col, 4):
            mat[col][j] /= piv_val
        for r in range(3):
            if r == col:
                continue
            factor = mat[r][col]
            for j in range(col, 4):
                mat[r][j] -= factor * mat[col][j]
    return [mat[0][3], mat[1][3], mat[2][3]]


def _eval_curve_linear(curve: list[float], x: float) -> float:
    x = _clamp(x, 0.0, 1.0)
    n = len(curve) - 1
    pos = x * n
    i0 = int(math.floor(pos))
    i1 = min(i0 + 1, n)
    frac = pos - i0
    return curve[i0] * (1.0 - frac) + curve[i1] * frac


def convert_cube_to_pmca_bin(lut: CubeLUT, output_path: str) -> str:
    """Decompose a 3D ``CubeLUT`` into a ``jegly/sonyalpha-film`` 4136-byte ``.bin``.

    Uses pure-Python Alternating Least Squares (ALS) to fit:
      ``output_rgb ≈ M @ [gamma(r), gamma(g), gamma(b)]^T``
    where ``gamma`` is a monotonically non-decreasing 1024-pt 10-bit luminance
    curve (0..1023) and ``M`` is a Q10 (``round(v * 1024)``) 3x3 RGB matrix.

    Binary layout (Big-Endian signed int32, 4136 bytes total):
      - 1 * int32: version (1)
      - 1024 * int32: 10-bit monotonic gamma curve
      - 9 * int32: row-major Q10 3x3 color matrix
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Step 0: initialize 65-point monotonic luminance curve from neutral diagonal
    curve_n = 65
    neutral_samples: list[tuple[float, float, float]] = []
    curve: list[float] = []
    for k in range(curve_n):
        t = k / float(curve_n - 1)
        ro, go, bo = lut.sample(t, t, t)
        neutral_samples.append((_clamp(ro), _clamp(go), _clamp(bo)))
        luma = _KR * ro + _KG * go + _KB * bo
        curve.append(_clamp(luma, 0.0, 1.0))
    curve = [_clamp(v, 0.0, 1.0) for v in _isotonic_non_decreasing(curve)]

    # Build 9x9x9 = 729 training samples across the cube
    grid_n = 9
    samples: list[tuple[float, float, float, float, float, float]] = []
    for bi in range(grid_n):
        b = bi / float(grid_n - 1)
        for gi in range(grid_n):
            g = gi / float(grid_n - 1)
            for ri in range(grid_n):
                r = ri / float(grid_n - 1)
                ro, go, bo = lut.sample(r, g, b)
                samples.append((r, g, b, _clamp(ro), _clamp(go), _clamp(bo)))

    matrix: list[list[float]] = [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]

    # Alternating Least Squares refinement (4 iterations)
    ridge = 1e-6
    for _ in range(4):
        # Step A: fit 3x3 matrix M given current curve g(x)
        xtx = [[0.0, 0.0, 0.0] for _ in range(3)]
        xty = [[0.0, 0.0, 0.0] for _ in range(3)]  # xty[out_ch][in_ch]
        for r, g_in, b, ro, go, bo in samples:
            xr = _eval_curve_linear(curve, r)
            xg = _eval_curve_linear(curve, g_in)
            xb = _eval_curve_linear(curve, b)
            xv = (xr, xg, xb)
            yv = (ro, go, bo)
            for i in range(3):
                xi = xv[i]
                for j in range(3):
                    xtx[i][j] += xi * xv[j]
                for ch in range(3):
                    xty[ch][i] += xi * yv[ch]

        for i in range(3):
            xtx[i][i] += ridge

        for ch in range(3):
            matrix[ch] = _solve_3x3(xtx, xty[ch])

        # Step B: refine 1D curve g(t) along neutral diagonal given M
        # For neutral input (t, t, t): M @ [u, u, u]^T = u * row_sums
        row_sums = [sum(matrix[ch]) for ch in range(3)]
        denom = sum(s * s for s in row_sums)
        if denom > 1e-9:
            raw_curve: list[float] = []
            for ro, go, bo in neutral_samples:
                numer = row_sums[0] * ro + row_sums[1] * go + row_sums[2] * bo
                raw_curve.append(_clamp(numer / denom, 0.0, 1.0))
            curve = [_clamp(v, 0.0, 1.0) for v in _isotonic_non_decreasing(raw_curve)]

    # Resample monotonic curve to 1024 10-bit points
    gamma_curve: list[int] = []
    prev = 0
    for i in range(1024):
        y = _eval_curve_linear(curve, i / 1023.0)
        val = max(0, min(1023, int(round(y * 1023.0))))
        if val < prev:
            val = prev
        gamma_curve.append(val)
        prev = val

    matrix_q10: list[int] = [
        int(round(val * 1024.0))
        for row in matrix
        for val in row
    ]

    version = 1
    data = struct.pack(">i1024i9i", version, *gamma_curve, *matrix_q10)
    out.write_bytes(data)
    return str(out)


def resample_cube(lut: CubeLUT, output_path: str, target_size: int = 17) -> str:
    """Trilinearly resample any ``CubeLUT`` (e.g. 33^3/65^3) to ``target_size``^3 ``.cube``."""
    if target_size < 2:
        raise ValueError(f"target_size must be >= 2, got {target_size}")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    denom = float(target_size - 1)
    dmin = lut.domain_min
    dmax = lut.domain_max
    lines: list[str] = [
        f"# Resampled by Sony A7 Ultra ({lut.size}^3 -> {target_size}^3)",
        f'TITLE "{lut.title}"',
        f"LUT_3D_SIZE {target_size}",
        f"DOMAIN_MIN {dmin[0]:.6f} {dmin[1]:.6f} {dmin[2]:.6f}",
        f"DOMAIN_MAX {dmax[0]:.6f} {dmax[1]:.6f} {dmax[2]:.6f}",
    ]

    for b_idx in range(target_size):
        b_in = dmin[2] + (b_idx / denom) * (dmax[2] - dmin[2])
        for g_idx in range(target_size):
            g_in = dmin[1] + (g_idx / denom) * (dmax[1] - dmin[1])
            for r_idx in range(target_size):
                r_in = dmin[0] + (r_idx / denom) * (dmax[0] - dmin[0])
                ro, go, bo = lut.sample(r_in, g_in, b_in)
                lines.append(f"{ro:.6f} {go:.6f} {bo:.6f}")

    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(out)


def convert_lut_file(cube_path: str, target_format: str, out_dir: str) -> dict[str, str]:
    """High-level converter from a ``.cube`` file into one or all Sony A7 targets.

    Parameters
    ----------
    cube_path:
        Path to an input Iridas ``.cube`` 3D LUT file.
    target_format:
        One of ``"a7look"``, ``"pmca-bin"``, ``"cube17"``, or ``"all"``.
    out_dir:
        Destination directory for converted artifacts.

    Returns
    -------
    dict[str, str]
        Mapping of format key (``"a7look"``, ``"pmca-bin"``, ``"cube17"``) to
        the written output file path.
    """
    fmt = target_format.strip().lower()
    valid = {"a7look", "pmca-bin", "cube17", "all"}
    if fmt not in valid:
        raise ValueError(
            f"Unsupported target_format '{target_format}'. Expected one of: {', '.join(sorted(valid))}."
        )

    lut = parse_cube(cube_path)
    stem = _slugify(Path(cube_path).stem)
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, str] = {}
    if fmt in ("a7look", "all"):
        outputs["a7look"] = convert_cube_to_a7look(
            lut, str(dest / f"{stem}.a7look"), name=lut.title
        )
    if fmt in ("pmca-bin", "all"):
        outputs["pmca-bin"] = convert_cube_to_pmca_bin(
            lut, str(dest / f"{stem}.bin")
        )
    if fmt in ("cube17", "all"):
        outputs["cube17"] = resample_cube(
            lut, str(dest / f"{stem}_17.cube"), target_size=17
        )
    return outputs
