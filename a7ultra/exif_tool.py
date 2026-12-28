"""Pure-Python Sony EXIF & MakerNote inspector (JPEG + TIFF/ARW).

Zero external dependencies — Python 3 standard library only.
Extracts camera make, model (auto-matched against ``a7ultra.registry``),
firmware/software string, lens model, and mechanical shutter count from
Sony MakerNote Tag ``0x9050`` using Sony's cubic substitution cipher.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import struct
from typing import Any

from a7ultra.registry import CAMERA_REGISTRY, normalize_model

# Sony Tag 0x9050 cubic decryption table:
#   dec[b] = (b^3) mod 249 for 0 <= b <= 248, identity for 249..255.
# Because 249 = 3 * 83 and phi(249) = 164 with gcd(3, 164) = 1,
# this is a bijection on 0..248.
SONY_TAG9050_DEC_TABLE: bytes = bytes(
    (b * b * b) % 249 if b < 249 else b for b in range(256)
)

_ENC_LUT = bytearray(256)
for _plain, _cipher_or_dec in enumerate(SONY_TAG9050_DEC_TABLE):
    # dec[raw] = plain => enc[plain] = raw
    _ENC_LUT[_cipher_or_dec] = _plain
SONY_TAG9050_ENC_TABLE: bytes = bytes(_ENC_LUT)

# Known 32-bit little-endian shutter-count offsets inside decrypted Tag 0x9050
KNOWN_TAG9050_OFFSETS: tuple[int, ...] = (0x32, 0x3A, 0x46)

# TIFF field type -> byte size per component
_TIFF_TYPE_SIZES: dict[int, int] = {
    1: 1,   # BYTE
    2: 1,   # ASCII
    3: 2,   # SHORT
    4: 4,   # LONG
    5: 8,   # RATIONAL
    6: 1,   # SBYTE
    7: 1,   # UNDEFINED
    8: 2,   # SSHORT
    9: 4,   # SLONG
    10: 8,  # SRATIONAL
    11: 4,  # FLOAT
    12: 8,  # DOUBLE
}

_SONY_MN_PREFIXES: tuple[bytes, ...] = (
    b"SONY DSC \x00\x00\x00",
    b"SONY CAM \x00\x00\x00",
)

_FW_RE = re.compile(r"(?:v(?:er\.?)?\s*|firmware\s*)?(\d+\.\d+(?:\.\d+)?)", re.IGNORECASE)


@dataclass(frozen=True)
class ExifReport:
    """Structured Sony EXIF & MakerNote inspection result."""

    path: str
    file_format: str
    make: str | None = None
    model: str | None = None
    canonical_model: str | None = None
    recognized_a7_body: bool = False
    software: str | None = None
    firmware_version: str | None = None
    lens_model: str | None = None
    shutter_count: int | None = None
    shutter_count_offset: int | None = None
    tag9050_present: bool = False
    warnings: tuple[str, ...] = ()


def decrypt_sony_tag9050(data: bytes) -> bytes:
    """Decrypt Sony MakerNote Tag ``0x9050`` bytes using Sony's cubic cipher."""
    return data.translate(SONY_TAG9050_DEC_TABLE)


def encrypt_sony_tag9050(data: bytes) -> bytes:
    """Encrypt plaintext bytes into Sony MakerNote Tag ``0x9050`` format."""
    return data.translate(SONY_TAG9050_ENC_TABLE)


def _extract_firmware_version(software: str | None) -> str | None:
    if not software:
        return None
    m = _FW_RE.search(software)
    return m.group(1) if m else None


def _extract_tiff_from_jpeg(data: bytes) -> bytes | None:
    """Locate the EXIF APP1 segment inside a JPEG byte stream and return its TIFF payload."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        return None
    pos = 2
    n = len(data)
    while pos + 2 <= n:
        # Skip fill bytes (0xFF)
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = data[pos]
        pos += 1

        # EOI or SOS terminates metadata header search
        if marker in (0xD9, 0xDA):
            break
        # Standalone markers without length field (RST0-RST7, TEM, SOI)
        if marker == 0x01 or (0xD0 <= marker <= 0xD8):
            continue

        if pos + 2 > n:
            break
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > n:
            break
        seg_data = data[pos + 2 : pos + seg_len]
        if marker == 0xE1 and seg_data.startswith(b"Exif\x00\x00"):
            return seg_data[6:]
        pos += seg_len
    return None


def _parse_ifd(
    tiff: bytes,
    ifd_offset: int,
    endian: str,
    base_offset: int = 0,
) -> dict[int, tuple[int, int, bytes]]:
    """Parse a single TIFF IFD into ``{tag: (field_type, count, raw_value_bytes)}``."""
    entries: dict[int, tuple[int, int, bytes]] = {}
    if ifd_offset < 0 or ifd_offset + 2 > len(tiff):
        return entries

    num_entries = struct.unpack(f"{endian}H", tiff[ifd_offset : ifd_offset + 2])[0]
    if num_entries > 1024:
        return entries

    cursor = ifd_offset + 2
    for _ in range(num_entries):
        if cursor + 12 > len(tiff):
            break
        tag, field_type, count = struct.unpack(f"{endian}HHI", tiff[cursor : cursor + 8])
        value_or_offset_bytes = tiff[cursor + 8 : cursor + 12]
        cursor += 12

        unit_size = _TIFF_TYPE_SIZES.get(field_type)
        if unit_size is None:
            continue
        total_bytes = unit_size * count
        if total_bytes <= 4:
            raw = value_or_offset_bytes[:total_bytes]
        else:
            offset = struct.unpack(f"{endian}I", value_or_offset_bytes)[0]
            abs_off = base_offset + offset
            if abs_off + total_bytes <= len(tiff):
                raw = tiff[abs_off : abs_off + total_bytes]
            elif offset + total_bytes <= len(tiff):
                raw = tiff[offset : offset + total_bytes]
            else:
                continue
        entries[tag] = (field_type, count, raw)
    return entries


def _decode_ascii(entry: tuple[int, int, bytes] | None) -> str | None:
    if entry is None:
        return None
    _, _, raw = entry
    text = raw.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
    return text or None


def _decode_uint32(entry: tuple[int, int, bytes] | None, endian: str) -> int | None:
    if entry is None:
        return None
    field_type, count, raw = entry
    if count < 1:
        return None
    if field_type == 4 and len(raw) >= 4:
        return struct.unpack(f"{endian}I", raw[:4])[0]
    if field_type == 3 and len(raw) >= 2:
        return struct.unpack(f"{endian}H", raw[:2])[0]
    return None


def _extract_shutter_count(decrypted: bytes) -> tuple[int | None, int | None]:
    """Read 32-bit little-endian shutter count from decrypted Tag ``0x9050`` bytes.

    Checks known Sony Tag9050 offsets ``0x32``, ``0x3a``, and ``0x46`` in order.
    Prefers the first in-bounds offset with a plausible non-zero count
    (``1 <= count < 10_000_000``), falling back to ``0x32`` (even if 0) when
    all in-bounds offsets are zero.
    """
    candidates: list[tuple[int, int]] = []
    for off in KNOWN_TAG9050_OFFSETS:
        if off + 4 <= len(decrypted):
            val = struct.unpack("<I", decrypted[off : off + 4])[0]
            candidates.append((off, val))

    if not candidates:
        return (None, None)

    for off, val in candidates:
        if 0 < val < 10_000_000:
            return (val, off)

    # All candidate offsets are 0 (e.g. brand new body) or out-of-range: use 0x32 fallback
    for off, val in candidates:
        if off == 0x32 and val < 10_000_000:
            return (val, off)

    off0, val0 = candidates[0]
    return (val0, off0)


def _parse_sony_makernote(
    tiff: bytes,
    mn_offset: int,
    mn_bytes: bytes,
    endian: str,
) -> tuple[bytes | None, str | None]:
    """Extract raw Tag 0x9050 bytes and optional lens string from Sony MakerNote."""
    header_skip = 0
    for prefix in _SONY_MN_PREFIXES:
        if mn_bytes.startswith(prefix):
            header_skip = len(prefix)
            break

    # Sony MakerNote IFD offsets are normally relative to the TIFF header (base_offset=0),
    # though some tools write them relative to the MakerNote start. Try TIFF-relative first.
    mn_ifd = _parse_ifd(tiff, mn_offset + header_skip, endian, base_offset=0)
    if not mn_ifd:
        mn_ifd = _parse_ifd(mn_bytes, header_skip, endian, base_offset=0)

    tag9050_raw: bytes | None = None
    if 0x9050 in mn_ifd:
        tag9050_raw = mn_ifd[0x9050][2]

    lens_fallback: str | None = None
    if 0xB02A in mn_ifd and mn_ifd[0xB02A][0] == 2:
        lens_fallback = _decode_ascii(mn_ifd[0xB02A])

    return (tag9050_raw, lens_fallback)


def inspect_photo(path: str) -> ExifReport:
    """Inspect a Sony JPEG or TIFF/ARW photo for EXIF metadata & shutter count.

    Parameters
    ----------
    path:
        Filesystem path to a ``.jpg``/``.jpeg`` or ``.arw``/``.tif``/``.tiff`` file.

    Returns
    -------
    ExifReport
        Extracted camera metadata, normalized registry match, and decrypted
        mechanical shutter count when Sony MakerNote Tag ``0x9050`` is present.
    """
    file_path = Path(path)
    data = file_path.read_bytes()
    warnings: list[str] = []

    file_format = "UNKNOWN"
    tiff: bytes | None = None

    if data.startswith(b"\xff\xd8"):
        file_format = "JPEG"
        tiff = _extract_tiff_from_jpeg(data)
        if tiff is None:
            warnings.append("No EXIF APP1 segment found in JPEG.")
            return ExifReport(
                path=str(file_path),
                file_format=file_format,
                warnings=tuple(warnings),
            )
    elif data[:4] in (b"II\x2a\x00", b"MM\x00\x2a"):
        file_format = "TIFF/ARW"
        tiff = data
    else:
        warnings.append("Unrecognized image header (expected JPEG or TIFF/ARW).")
        return ExifReport(
            path=str(file_path),
            file_format=file_format,
            warnings=tuple(warnings),
        )

    if len(tiff) < 8 or tiff[:4] not in (b"II\x2a\x00", b"MM\x00\x2a"):
        warnings.append("Malformed TIFF header inside EXIF payload.")
        return ExifReport(
            path=str(file_path),
            file_format=file_format,
            warnings=tuple(warnings),
        )

    endian = "<" if tiff[:2] == b"II" else ">"
    ifd0_offset = struct.unpack(f"{endian}I", tiff[4:8])[0]
    ifd0 = _parse_ifd(tiff, ifd0_offset, endian)

    make = _decode_ascii(ifd0.get(0x010F))
    model = _decode_ascii(ifd0.get(0x0110))
    software = _decode_ascii(ifd0.get(0x0131))
    firmware_version = _extract_firmware_version(software)

    canonical_model: str | None = None
    recognized = False
    if model:
        norm = normalize_model(model)
        if norm in CAMERA_REGISTRY:
            canonical_model = norm
            recognized = True

    lens_model: str | None = None
    shutter_count: int | None = None
    shutter_offset: int | None = None
    tag9050_present = False

    exif_ifd_offset = _decode_uint32(ifd0.get(0x8769), endian)
    if exif_ifd_offset is not None:
        exif_ifd = _parse_ifd(tiff, exif_ifd_offset, endian)
        lens_model = _decode_ascii(exif_ifd.get(0xA434))

        mn_entry = exif_ifd.get(0x927C)
        if mn_entry is not None:
            # Locate MakerNote offset inside tiff for TIFF-relative IFD pointers
            mn_bytes = mn_entry[2]
            mn_offset = tiff.find(mn_bytes)
            if mn_offset < 0:
                mn_offset = 0
            tag9050_raw, lens_fallback = _parse_sony_makernote(
                tiff, mn_offset, mn_bytes, endian
            )
            if lens_model is None and lens_fallback is not None:
                lens_model = lens_fallback

            if tag9050_raw is not None:
                tag9050_present = True
                decrypted = decrypt_sony_tag9050(tag9050_raw)
                shutter_count, shutter_offset = _extract_shutter_count(decrypted)
                if shutter_count is None:
                    warnings.append(
                        f"Sony Tag 0x9050 present ({len(tag9050_raw)} bytes) but too short for shutter count."
                    )
            else:
                warnings.append("Sony MakerNote Tag 0x9050 not found; shutter count unavailable.")
        else:
            warnings.append("MakerNote (0x927C) not present; shutter count unavailable.")
    else:
        warnings.append("ExifIFD (0x8769) not present.")

    return ExifReport(
        path=str(file_path),
        file_format=file_format,
        make=make,
        model=model,
        canonical_model=canonical_model,
        recognized_a7_body=recognized,
        software=software,
        firmware_version=firmware_version,
        lens_model=lens_model,
        shutter_count=shutter_count,
        shutter_count_offset=shutter_offset,
        tag9050_present=tag9050_present,
        warnings=tuple(warnings),
    )


def format_exif_report(report: ExifReport) -> str:
    """Format an ``ExifReport`` into a concise human-readable summary."""
    lines = [
        f"File           : {report.path} ({report.file_format})",
        f"Make           : {report.make or 'Unknown'}",
        f"Model          : {report.model or 'Unknown'}"
        + (f" -> {report.canonical_model} [A7 Ultra Supported]" if report.recognized_a7_body else ""),
        f"Software / FW  : {report.software or 'Unknown'}"
        + (f" (FW {report.firmware_version})" if report.firmware_version else ""),
        f"Lens           : {report.lens_model or 'Unknown'}",
        f"Shutter Count  : {report.shutter_count if report.shutter_count is not None else 'Unavailable'}"
        + (f" (Tag9050 @ 0x{report.shutter_count_offset:02x})" if report.shutter_count_offset is not None else ""),
    ]
    for w in report.warnings:
        lines.append(f"  [note] {w}")
    return "\n".join(lines)
