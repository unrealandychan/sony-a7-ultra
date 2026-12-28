"""Comprehensive unit tests for exif_tool, lut_converter, and sdcard_pack."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from a7ultra.exif_tool import (
    ExifReport,
    decrypt_sony_tag9050,
    encrypt_sony_tag9050,
    format_exif_report,
    inspect_photo,
)
from a7ultra.film_engine import export_cube
from a7ultra.film_recipes import get_recipe
from a7ultra.lut_converter import (
    CubeLUT,
    convert_cube_to_a7look,
    convert_cube_to_pmca_bin,
    convert_lut_file,
    parse_cube,
    resample_cube,
)
from a7ultra.sdcard_pack import build_sd_pack


def _build_synthetic_tiff(
    *,
    endian: str = "<",
    make: str = "SONY",
    model: str = "ILCE-7M4",
    software: str = "ILCE-7M4 v6.02",
    lens_model: str = "FE 35mm F1.4 GM",
    shutter_count: int | None = 12345,
    shutter_offset: int = 0x32,
    include_makernote: bool = True,
    mn_prefix: bytes = b"SONY DSC \x00\x00\x00",
) -> bytes:
    """Build a valid TIFF payload with IFD0, ExifIFD, and optional Sony MakerNote Tag 0x9050."""
    header_magic = b"II\x2a\x00" if endian == "<" else b"MM\x00\x2a"
    # We'll lay out blocks sequentially and patch offsets cleanly.
    # Layout:
    #   [0..8)   TIFF header (magic + IFD0 offset = 8)
    #   IFD0: Make(0x010F), Model(0x0110), Software(0x0131), ExifIFD(0x8769)
    #   IFD0 string data
    #   ExifIFD: LensModel(0xA434), optional MakerNote(0x927C)
    #   ExifIFD data (lens string, MakerNote blob)

    buf = bytearray()
    buf.extend(header_magic)
    buf.extend(struct.pack(f"{endian}I", 8))  # IFD0 starts at offset 8

    make_b = make.encode("ascii") + b"\x00"
    model_b = model.encode("ascii") + b"\x00"
    sw_b = software.encode("ascii") + b"\x00"
    lens_b = lens_model.encode("ascii") + b"\x00"

    # Reserve IFD0: 2 (count) + 4*12 (entries) + 4 (next IFD=0) = 54 bytes
    ifd0_start = len(buf)
    ifd0_size = 2 + 4 * 12 + 4
    buf.extend(b"\x00" * ifd0_size)

    def _append_data(raw: bytes) -> int:
        off = len(buf)
        buf.extend(raw)
        if len(buf) % 2:
            buf.append(0)
        return off

    make_off = _append_data(make_b)
    model_off = _append_data(model_b)
    sw_off = _append_data(sw_b)

    # Reserve ExifIFD
    exif_ifd_start = len(buf)
    exif_entries_count = 2 if include_makernote else 1
    exif_ifd_size = 2 + exif_entries_count * 12 + 4
    buf.extend(b"\x00" * exif_ifd_size)

    lens_off = _append_data(lens_b)

    # Build MakerNote (with TIFF-relative offsets)
    mn_off = 0
    mn_len = 0
    if include_makernote:
        mn_off = len(buf)
        buf.extend(mn_prefix)
        mn_ifd_start = len(buf)
        if shutter_count is not None:
            # 1 entry: Tag 0x9050
            buf.extend(b"\x00" * (2 + 12 + 4))
            plain_9050 = bytearray(max(0x60, shutter_offset + 8))
            struct.pack_into("<I", plain_9050, shutter_offset, shutter_count)
            enc_9050 = encrypt_sony_tag9050(bytes(plain_9050))
            tag9050_off = _append_data(enc_9050)
            # Fill MakerNote IFD
            mn_ifd = bytearray()
            mn_ifd.extend(struct.pack(f"{endian}H", 1))
            mn_ifd.extend(struct.pack(f"{endian}HHII", 0x9050, 7, len(enc_9050), tag9050_off))
            mn_ifd.extend(struct.pack(f"{endian}I", 0))
            buf[mn_ifd_start : mn_ifd_start + len(mn_ifd)] = mn_ifd
        else:
            # MakerNote present with a dummy tag (no 0x9050)
            mn_ifd = bytearray()
            mn_ifd.extend(struct.pack(f"{endian}H", 1))
            mn_ifd.extend(struct.pack(f"{endian}HHII", 0xB020, 4, 1, 1))
            mn_ifd.extend(struct.pack(f"{endian}I", 0))
            buf.extend(mn_ifd)
        mn_len = len(buf) - mn_off

    # Fill IFD0
    def _pack_entry(tag: int, ftype: int, count: int, value_or_offset: int, raw: bytes | None = None) -> bytes:
        if raw is not None and len(raw) <= 4:
            padded = raw.ljust(4, b"\x00")
            return struct.pack(f"{endian}HHI", tag, ftype, count) + padded
        return struct.pack(f"{endian}HHII", tag, ftype, count, value_or_offset)

    ifd0_bytes = bytearray()
    ifd0_bytes.extend(struct.pack(f"{endian}H", 4))
    ifd0_bytes.extend(_pack_entry(0x010F, 2, len(make_b), make_off, make_b))
    ifd0_bytes.extend(_pack_entry(0x0110, 2, len(model_b), model_off, model_b))
    ifd0_bytes.extend(_pack_entry(0x0131, 2, len(sw_b), sw_off, sw_b))
    ifd0_bytes.extend(_pack_entry(0x8769, 4, 1, exif_ifd_start))
    ifd0_bytes.extend(struct.pack(f"{endian}I", 0))
    buf[ifd0_start : ifd0_start + len(ifd0_bytes)] = ifd0_bytes

    # Fill ExifIFD
    exif_bytes = bytearray()
    exif_bytes.extend(struct.pack(f"{endian}H", exif_entries_count))
    if include_makernote:
        exif_bytes.extend(_pack_entry(0x927C, 7, mn_len, mn_off))
    exif_bytes.extend(_pack_entry(0xA434, 2, len(lens_b), lens_off, lens_b))
    exif_bytes.extend(struct.pack(f"{endian}I", 0))
    buf[exif_ifd_start : exif_ifd_start + len(exif_bytes)] = exif_bytes

    return bytes(buf)


def _wrap_tiff_in_jpeg(tiff: bytes) -> bytes:
    """Wrap a TIFF EXIF payload inside a minimal valid JPEG (SOI + APP0 + APP1 + EOI)."""
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    app1_body = b"Exif\x00\x00" + tiff
    app1 = b"\xff\xe1" + struct.pack(">H", len(app1_body) + 2) + app1_body
    return b"\xff\xd8" + app0 + app1 + b"\xff\xd9"


class TestExifTool(unittest.TestCase):
    """Tests for pure-Python Sony EXIF & MakerNote Tag 0x9050 inspector."""

    def test_tag9050_cubic_cipher_roundtrip_all_bytes(self) -> None:
        all_bytes = bytes(range(256))
        encrypted = encrypt_sony_tag9050(all_bytes)
        decrypted = decrypt_sony_tag9050(encrypted)
        self.assertEqual(decrypted, all_bytes)
        # Verify exact formula for 0..248 and identity for 249..255
        for b in range(249):
            self.assertEqual(decrypt_sony_tag9050(bytes([b]))[0], (b * b * b) % 249)
        for b in range(249, 256):
            self.assertEqual(decrypt_sony_tag9050(bytes([b]))[0], b)

    def test_inspect_synthetic_sony_jpeg_end_to_end(self) -> None:
        tiff = _build_synthetic_tiff(
            endian="<",
            make="SONY",
            model="ILCE-7M4",
            software="ILCE-7M4 v6.02",
            lens_model="FE 35mm F1.4 GM",
            shutter_count=24680,
            shutter_offset=0x32,
        )
        jpg = _wrap_tiff_in_jpeg(tiff)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "DSC00001.JPG"
            p.write_bytes(jpg)
            report = inspect_photo(str(p))

        self.assertIsInstance(report, ExifReport)
        self.assertEqual(report.file_format, "JPEG")
        self.assertEqual(report.make, "SONY")
        self.assertEqual(report.model, "ILCE-7M4")
        self.assertEqual(report.canonical_model, "ILCE-7M4")
        self.assertTrue(report.recognized_a7_body)
        self.assertEqual(report.software, "ILCE-7M4 v6.02")
        self.assertEqual(report.firmware_version, "6.02")
        self.assertEqual(report.lens_model, "FE 35mm F1.4 GM")
        self.assertTrue(report.tag9050_present)
        self.assertEqual(report.shutter_count, 24680)
        self.assertEqual(report.shutter_count_offset, 0x32)
        summary = format_exif_report(report)
        self.assertIn("24680", summary)
        self.assertIn("ILCE-7M4", summary)

    def test_inspect_tag9050_alternate_offsets_and_arw(self) -> None:
        for endian, offset, count, model in (
            ("<", 0x3A, 41920, "ILCE-7RM2"),
            (">", 0x46, 8765, "ILCE-7CM2"),
        ):
            tiff = _build_synthetic_tiff(
                endian=endian,
                model=model,
                software=f"{model} v2.01",
                shutter_count=count,
                shutter_offset=offset,
                mn_prefix=b"",  # raw IFD without SONY DSC prefix
            )
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "DSC00002.ARW"
                p.write_bytes(tiff)
                report = inspect_photo(str(p))

            self.assertEqual(report.file_format, "TIFF/ARW")
            self.assertEqual(report.canonical_model, model)
            self.assertTrue(report.recognized_a7_body)
            self.assertEqual(report.shutter_count, count)
            self.assertEqual(report.shutter_count_offset, offset)

    def test_inspect_missing_tag9050_handled_cleanly(self) -> None:
        tiff = _build_synthetic_tiff(
            model="ILCE-7SM3",
            shutter_count=None,
            include_makernote=True,
        )
        jpg = _wrap_tiff_in_jpeg(tiff)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "no_tag9050.jpg"
            p.write_bytes(jpg)
            report = inspect_photo(str(p))

        self.assertEqual(report.canonical_model, "ILCE-7SM3")
        self.assertFalse(report.tag9050_present)
        self.assertIsNone(report.shutter_count)
        self.assertTrue(any("0x9050" in w for w in report.warnings))


class TestLutConverter(unittest.TestCase):
    """Tests for .cube parsing, trilinear interpolation, and cross-format conversion."""

    def _make_identity_cube(self, size: int = 17) -> CubeLUT:
        denom = float(size - 1)
        table = [
            (r / denom, g / denom, b / denom)
            for b in range(size)
            for g in range(size)
            for r in range(size)
        ]
        return CubeLUT(
            title=f"Identity {size}",
            size=size,
            domain_min=(0.0, 0.0, 0.0),
            domain_max=(1.0, 1.0, 1.0),
            table=table,
        )

    def test_parse_cube_and_trilinear_interpolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cube_path = Path(tmp) / "test_domain.cube"
            lines = [
                "# Synthetic 3^3 cube with custom domain",
                'TITLE "Custom Domain Test"',
                "LUT_3D_SIZE 3",
                "DOMAIN_MIN 0.1 0.1 0.1",
                "DOMAIN_MAX 0.9 0.9 0.9",
            ]
            for b in (0.0, 0.5, 1.0):
                for g in (0.0, 0.5, 1.0):
                    for r in (0.0, 0.5, 1.0):
                        # Linear transform: out = (r*0.8 + 0.1, g*0.5, b)
                        lines.append(f"{r * 0.8 + 0.1:.6f} {g * 0.5:.6f} {b:.6f}")
            cube_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            lut = parse_cube(str(cube_path))
            self.assertEqual(lut.title, "Custom Domain Test")
            self.assertEqual(lut.size, 3)
            self.assertEqual(lut.domain_min, (0.1, 0.1, 0.1))
            self.assertEqual(lut.domain_max, (0.9, 0.9, 0.9))

            # Midpoint of domain (0.5, 0.5, 0.5) -> normalized (0.5, 0.5, 0.5)
            ro, go, bo = lut.sample(0.5, 0.5, 0.5)
            self.assertAlmostEqual(ro, 0.5, places=5)
            self.assertAlmostEqual(go, 0.25, places=5)
            self.assertAlmostEqual(bo, 0.5, places=5)

            # Arbitrary off-grid point (0.3, 0.7, 0.5) -> normalized (0.25, 0.75, 0.5)
            ro2, go2, bo2 = lut.sample(0.3, 0.7, 0.5)
            self.assertAlmostEqual(ro2, 0.25 * 0.8 + 0.1, places=5)
            self.assertAlmostEqual(go2, 0.75 * 0.5, places=5)
            self.assertAlmostEqual(bo2, 0.5, places=5)

    def test_convert_cube_to_a7look_valid_1215b_and_range(self) -> None:
        recipe = get_recipe("fuji-classic-chrome")
        with tempfile.TemporaryDirectory() as tmp:
            cube_path = export_cube(recipe, str(Path(tmp) / "cc.cube"), size=17)
            lut = parse_cube(cube_path)
            a7look_path = convert_cube_to_a7look(
                lut, str(Path(tmp) / "cc.a7look"), name="Classic Chrome LUT"
            )
            payload = json.loads(Path(a7look_path).read_text(encoding="utf-8"))

        self.assertEqual(payload["schema"], "a7c2-creative-look/1")
        self.assertEqual(payload["name"], "Classic Chrome LUT")
        self.assertEqual(payload["table_format"], "native-5x9x9-s7-planar")
        self.assertEqual(payload["table_dims"], [5, 9, 9])

        raw = base64.b64decode(payload["table_base64"])
        self.assertEqual(len(raw), 1215)
        deltas = struct.unpack("1215b", raw)
        self.assertTrue(all(-64 <= d <= 63 for d in deltas))
        # Non-identity recipe should produce non-zero deltas
        self.assertTrue(any(d != 0 for d in deltas))

    def test_convert_cube_to_pmca_bin_identity_and_recipe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # 1. Identity LUT should yield near-identity gamma & Q10 identity matrix
            id_lut = self._make_identity_cube(17)
            id_bin = Path(convert_cube_to_pmca_bin(id_lut, str(Path(tmp) / "id.bin")))
            id_raw = id_bin.read_bytes()
            self.assertEqual(len(id_raw), 4136)

            unpacked = struct.unpack(">i1024i9i", id_raw)
            version = unpacked[0]
            gamma = unpacked[1:1025]
            mat = unpacked[1025:]
            self.assertEqual(version, 1)
            self.assertTrue(all(0 <= v <= 1023 for v in gamma))
            self.assertTrue(all(gamma[i] <= gamma[i + 1] for i in range(1023)))
            # Diagonal Q10 entries ~ 1024, off-diagonals ~ 0
            self.assertAlmostEqual(mat[0], 1024, delta=4)
            self.assertAlmostEqual(mat[4], 1024, delta=4)
            self.assertAlmostEqual(mat[8], 1024, delta=4)
            self.assertAlmostEqual(mat[1], 0, delta=4)
            self.assertAlmostEqual(mat[2], 0, delta=4)

            # 2. Film recipe LUT should also produce valid 4136B monotonic .bin
            recipe = get_recipe("ricoh-gr-positive")
            cube_path = export_cube(recipe, str(Path(tmp) / "pos.cube"), size=17)
            lut = parse_cube(cube_path)
            rec_bin = Path(convert_cube_to_pmca_bin(lut, str(Path(tmp) / "pos.bin")))
            rec_raw = rec_bin.read_bytes()
            self.assertEqual(len(rec_raw), 4136)
            rec_u = struct.unpack(">i1024i9i", rec_raw)
            self.assertEqual(rec_u[0], 1)
            rec_gamma = rec_u[1:1025]
            self.assertTrue(all(0 <= v <= 1023 for v in rec_gamma))
            self.assertTrue(all(rec_gamma[i] <= rec_gamma[i + 1] for i in range(1023)))

    def test_resample_cube_33_to_17(self) -> None:
        recipe = get_recipe("fuji-classic-neg")
        with tempfile.TemporaryDirectory() as tmp:
            cube33_path = export_cube(recipe, str(Path(tmp) / "neg33.cube"), size=33)
            lut33 = parse_cube(cube33_path)
            self.assertEqual(lut33.size, 33)
            self.assertEqual(len(lut33.table), 33 ** 3)

            cube17_path = resample_cube(lut33, str(Path(tmp) / "neg17.cube"), target_size=17)
            lut17 = parse_cube(cube17_path)
            self.assertEqual(lut17.size, 17)
            self.assertEqual(len(lut17.table), 17 ** 3)

            # Resampled LUT should match 33^3 LUT closely at sampled points
            for rgb in ((0.0, 0.0, 0.0), (0.5, 0.5, 0.5), (0.75, 0.25, 0.5), (1.0, 1.0, 1.0)):
                p33 = lut33.sample(*rgb)
                p17 = lut17.sample(*rgb)
                for ch in range(3):
                    self.assertAlmostEqual(p33[ch], p17[ch], delta=0.01)

    def test_convert_lut_file_all_and_invalid_format(self) -> None:
        recipe = get_recipe("fuji-velvia")
        with tempfile.TemporaryDirectory() as tmp:
            cube33 = export_cube(recipe, str(Path(tmp) / "velvia33.cube"), size=33)
            out_dir = str(Path(tmp) / "converted")
            results = convert_lut_file(cube33, "all", out_dir)
            self.assertEqual(set(results.keys()), {"a7look", "pmca-bin", "cube17"})
            for path_str in results.values():
                self.assertTrue(Path(path_str).is_file())

            with self.assertRaises(ValueError):
                convert_lut_file(cube33, "unknown-format", out_dir)


class TestSdCardPack(unittest.TestCase):
    """Tests for camera-tailored SD card pack builder."""

    def _verify_sha256sums(self, pack_dir: Path) -> dict[str, str]:
        sums_file = pack_dir / "SHA256SUMS.txt"
        self.assertTrue(sums_file.is_file())
        parsed: dict[str, str] = {}
        for line in sums_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, rel = line.split("  ", 1)
            target = pack_dir / rel
            self.assertTrue(target.is_file(), f"Missing file listed in SHA256SUMS.txt: {rel}")
            actual = hashlib.sha256(target.read_bytes()).hexdigest()
            self.assertEqual(digest, actual, f"SHA-256 mismatch for {rel}")
            parsed[rel] = digest
        return parsed

    def test_build_sd_pack_a7iv(self) -> None:
        subset = ["fuji-classic-chrome", "ricoh-gr-positive"]
        with tempfile.TemporaryDirectory() as tmp:
            res = build_sd_pack("A7IV", tmp, recipes=subset)
            pack_dir = Path(tmp)
            self.assertEqual(res["model"], "ILCE-7M4")
            self.assertEqual(res["directories"], ["LUTS"])
            self.assertEqual(res["recipes"], subset)

            sums = self._verify_sha256sums(pack_dir)
            self.assertIn("LUTS/fuji-classic-chrome.cube", sums)
            self.assertIn("LUTS/ricoh-gr-positive.cube", sums)
            self.assertIn("README_ON_CAMERA.txt", sums)
            self.assertFalse((pack_dir / "a7look").exists())
            self.assertFalse((pack_dir / "RECIPES").exists())

            readme = (pack_dir / "README_ON_CAMERA.txt").read_text(encoding="utf-8")
            self.assertIn("[English]", readme)
            self.assertIn("[繁體中文]", readme)
            self.assertIn("ILCE-7M4", readme)

    def test_build_sd_pack_a7cii(self) -> None:
        subset = ["fuji-classic-neg", "fuji-acros-r"]
        with tempfile.TemporaryDirectory() as tmp:
            res = build_sd_pack("A7CII", tmp, recipes=subset)
            pack_dir = Path(tmp)
            self.assertEqual(res["model"], "ILCE-7CM2")
            self.assertEqual(res["directories"], ["LUTS", "a7look"])

            sums = self._verify_sha256sums(pack_dir)
            self.assertIn("LUTS/fuji-classic-neg.cube", sums)
            self.assertIn("a7look/fuji-classic-neg.a7look", sums)
            self.assertIn("a7look/fuji-acros-r.a7look", sums)
            self.assertIn("README_ON_CAMERA.txt", sums)
            self.assertFalse((pack_dir / "RECIPES").exists())

    def test_build_sd_pack_a7rii(self) -> None:
        subset = ["fuji-provia", "ricoh-gr-hi-bw"]
        with tempfile.TemporaryDirectory() as tmp:
            res = build_sd_pack("A7RII", tmp, recipes=subset)
            pack_dir = Path(tmp)
            self.assertEqual(res["model"], "ILCE-7RM2")
            self.assertEqual(res["directories"], ["LUTS", "RECIPES"])

            sums = self._verify_sha256sums(pack_dir)
            self.assertIn("LUTS/fuji-provia.cube", sums)
            self.assertIn("LUTS/fuji-provia.bin", sums)
            self.assertIn("RECIPES/fuji-provia.txt", sums)
            self.assertIn("LUTS/ricoh-gr-hi-bw.bin", sums)
            self.assertIn("RECIPES/ricoh-gr-hi-bw.txt", sums)
            self.assertIn("README_ON_CAMERA.txt", sums)
            # Verify .bin size is 4136 bytes
            self.assertEqual((pack_dir / "LUTS/fuji-provia.bin").stat().st_size, 4136)

    def test_build_sd_pack_invalid_model_and_recipe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyError):
                build_sd_pack("CANON-R5", tmp)
            with self.assertRaises(KeyError):
                build_sd_pack("A7IV", tmp, recipes=["nonexistent-recipe"])


if __name__ == "__main__":
    unittest.main()
