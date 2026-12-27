"""End-to-end unittest suite for the Sony A7 Ultra CLI."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from a7ultra.cli import main

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_cli_inproc(argv: list[str]) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        code = main(argv)
    return code, stdout_buf.getvalue(), stderr_buf.getvalue()


def _run_cli_subproc(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "a7ultra", *argv],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


class TestCLICommands(unittest.TestCase):
    def test_matrix_table_and_json(self) -> None:
        code, out, err = _run_cli_inproc(["matrix"])
        self.assertEqual(code, 0, msg=err)
        for model_code in (
            "ILCE-7M4",
            "ILCE-7CM2",
            "ILCE-7SM3",
            "ILCE-7M3",
            "ILCE-7RM3",
            "ILCE-7RM2",
            "ILCE-7M2",
            "ILCE-7SM2",
            "ILCE-7RM5",
            "ILCE-7RM4",
            "ILCE-7C",
            "ILME-FX3",
            "ILME-FX30",
            "ILCE-6700",
        ):
            self.assertIn(model_code, out)

        code_j, out_j, err_j = _run_cli_inproc(["matrix", "--json"])
        self.assertEqual(code_j, 0, msg=err_j)
        data = json.loads(out_j)
        self.assertEqual(len(data), 14)
        codes = {item["model"] for item in data}
        self.assertIn("ILCE-7M4", codes)
        self.assertIn("ILCE-7RM2", codes)
        self.assertIn("ILCE-7RM5", codes)
        self.assertIn("ILME-FX30", codes)
        self.assertIn("ILCE-6700", codes)

    def test_inspect_a7r2_and_a7iv(self) -> None:
        code_r2, out_r2, err_r2 = _run_cli_inproc(["inspect", "a7r2"])
        self.assertEqual(code_r2, 0, msg=err_r2)
        self.assertIn("ILCE-7RM2", out_r2)
        self.assertIn("PMCA", out_r2)
        self.assertIn("Recovery Guide", out_r2)

        code_iv, out_iv, err_iv = _run_cli_inproc(["inspect", "a7iv"])
        self.assertEqual(code_iv, 0, msg=err_iv)
        self.assertIn("ILCE-7M4", out_iv)
        self.assertIn("6.02", out_iv)
        self.assertIn("a7iv-open-gate-test", out_iv)

    def test_inspect_v11_alpha_siblings(self) -> None:
        cases = [
            ("a7r5", "ILCE-7RM5", "sony-a7r5-custom-firmware"),
            ("a7r4", "ILCE-7RM4", "pmca-re-reloaded"),
            ("a7c", "ILCE-7C", "recLimit"),
            ("fx3", "ILME-FX3", "fx3-open-gate-test"),
            ("fx30", "ILME-FX30", "pilot-sd-runtime"),
            ("a6700", "ILCE-6700", "a6700-open-gate-test"),
        ]
        for alias, expected_code, expected_token in cases:
            with self.subTest(alias=alias):
                code, out, err = _run_cli_inproc(["inspect", alias])
                self.assertEqual(code, 0, msg=err)
                self.assertIn(expected_code, out)
                self.assertIn(expected_token, out)

    def test_opengate_a7iv_pass_and_fw_mismatch_blocked(self) -> None:
        code_ok, out_ok, err_ok = _run_cli_inproc(["opengate", "a7iv", "--fw", "6.02", "--dry-run"])
        self.assertEqual(code_ok, 0, msg=err_ok)
        self.assertIn("PASS", out_ok)
        self.assertIn("a7iv-open-gate-test", out_ok)

        code_bad, out_bad, _ = _run_cli_inproc(["opengate", "a7iv", "--fw", "6.01", "--dry-run"])
        self.assertNotEqual(code_bad, 0)
        self.assertIn("BLOCKED", out_bad)

    def test_jailbreak_a7r2_jp_font_warning(self) -> None:
        code, out, err = _run_cli_inproc(["jailbreak", "a7r2", "--region", "JP", "--dry-run"])
        self.assertEqual(code, 0, msg=err)
        self.assertIn("ILCE-7RM2", out)
        self.assertIn("fonts --restore", out)

    def test_film_list_and_export(self) -> None:
        code, out, err = _run_cli_inproc(["film", "list"])
        self.assertEqual(code, 0, msg=err)
        self.assertIn("16 total", out)
        self.assertIn("fuji-classic-chrome", out)
        self.assertIn("ricoh-gr-positive", out)

        code_r, out_r, err_r = _run_cli_inproc(["film", "list", "--brand", "Ricoh GR"])
        self.assertEqual(code_r, 0, msg=err_r)
        self.assertIn("6 total", out_r)
        self.assertIn("ricoh-gr-hi-bw", out_r)

        with tempfile.TemporaryDirectory() as tmpdir:
            code_e, out_e, err_e = _run_cli_inproc(
                ["film", "export", "fuji-classic-chrome", "--format", "all", "--out", tmpdir]
            )
            self.assertEqual(code_e, 0, msg=err_e)
            self.assertIn("cube17", out_e)
            self.assertIn("a7look", out_e)
            self.assertTrue((Path(tmpdir) / "fuji-classic-chrome_17.cube").is_file())
            self.assertTrue((Path(tmpdir) / "fuji-classic-chrome_33.cube").is_file())
            self.assertTrue((Path(tmpdir) / "fuji-classic-chrome.a7look").is_file())
            self.assertTrue((Path(tmpdir) / "fuji-classic-chrome.txt").is_file())
            self.assertTrue((Path(tmpdir) / "fuji-classic-chrome.bin").is_file())

    def test_safety_check_apk_xml_vs_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_apk = Path(tmpdir) / "bad_xml_icon.apk"
            with zipfile.ZipFile(bad_apk, "w") as zf:
                zf.writestr("AndroidManifest.xml", b"manifest")
                zf.writestr("res/mipmap-anydpi-v26/ic_launcher.xml", b"<adaptive-icon/>")

            code_bad, out_bad, _ = _run_cli_inproc(["safety", "check-apk", str(bad_apk)])
            self.assertNotEqual(code_bad, 0)
            self.assertIn("BLOCKED", out_bad)

            good_apk = Path(tmpdir) / "good_png_icon.apk"
            with zipfile.ZipFile(good_apk, "w") as zf:
                zf.writestr("AndroidManifest.xml", b"manifest")
                zf.writestr("res/drawable-hdpi/ic_launcher.png", b"\x89PNG\r\n\x1a\n")

            code_ok, out_ok, err_ok = _run_cli_inproc(["safety", "check-apk", str(good_apk)])
            self.assertEqual(code_ok, 0, msg=err_ok)
            self.assertIn("PASS", out_ok)

    def test_adapter_list_and_fetch_dry_run(self) -> None:
        code, out, err = _run_cli_inproc(["adapter", "list"])
        self.assertEqual(code, 0, msg=err)
        self.assertIn("pmca-re-reloaded", out)
        self.assertIn("a7iv-open-gate-test", out)
        self.assertIn("GPL-3.0", out)

        code_f, out_f, err_f = _run_cli_inproc(
            ["adapter", "fetch", "a7iv-open-gate-test", "--dry-run"]
        )
        self.assertEqual(code_f, 0, msg=err_f)
        self.assertIn("dry-run", out_f)
        self.assertIn("GPL-3.0", out_f)
        self.assertIn("git clone", out_f)

    def test_v11_shutter_lut_convert_and_pack_commands(self) -> None:
        import struct
        from a7ultra.exif_tool import encrypt_sony_tag9050

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)

            # 1. shutter <photo_path> — build minimal synthetic Sony TIFF/ARW with Tag 0x9050
            buf = bytearray(b"II\x2a\x00" + struct.pack("<I", 8))
            ifd0_off = len(buf)
            buf.extend(b"\x00" * (2 + 4 * 12 + 4))

            def _put(raw: bytes) -> int:
                off = len(buf)
                buf.extend(raw)
                if len(buf) % 2:
                    buf.append(0)
                return off

            make_b = b"SONY\x00"
            model_b = b"ILCE-7M4\x00"
            sw_b = b"ILCE-7M4 v6.02\x00"
            lens_b = b"FE 35mm F1.4 GM\x00"
            make_off = _put(make_b)
            model_off = _put(model_b)
            sw_off = _put(sw_b)

            exif_off = len(buf)
            buf.extend(b"\x00" * (2 + 2 * 12 + 4))
            lens_off = _put(lens_b)

            mn_off = len(buf)
            prefix = b"SONY DSC \x00\x00\x00"
            tag9050_plain = bytearray(0x60)
            struct.pack_into("<I", tag9050_plain, 0x32, 12345)
            tag9050_enc = encrypt_sony_tag9050(bytes(tag9050_plain))
            tag9050_data_off = mn_off + len(prefix) + 2 + 12 + 4
            mn_blob = (
                prefix
                + struct.pack("<H", 1)
                + struct.pack("<HHII", 0x9050, 7, len(tag9050_enc), tag9050_data_off)
                + struct.pack("<I", 0)
                + tag9050_enc
            )
            buf.extend(mn_blob)

            struct.pack_into("<H", buf, ifd0_off, 4)
            for idx, entry in enumerate(
                [
                    (0x010F, 2, len(make_b), make_off),
                    (0x0110, 2, len(model_b), model_off),
                    (0x0131, 2, len(sw_b), sw_off),
                    (0x8769, 4, 1, exif_off),
                ]
            ):
                struct.pack_into("<HHII", buf, ifd0_off + 2 + idx * 12, *entry)
            struct.pack_into("<H", buf, exif_off, 2)
            for idx, entry in enumerate(
                [
                    (0x927C, 7, len(mn_blob), mn_off),
                    (0xA434, 2, len(lens_b), lens_off),
                ]
            ):
                struct.pack_into("<HHII", buf, exif_off + 2 + idx * 12, *entry)

            photo_path = tmp / "sample_a7iv.arw"
            photo_path.write_bytes(bytes(buf))

            code_s, out_s, err_s = _run_cli_inproc(["shutter", str(photo_path)])
            self.assertEqual(code_s, 0, msg=err_s)
            self.assertIn("ILCE-7M4", out_s)
            self.assertIn("12,345", out_s)
            self.assertIn("FE 35mm F1.4 GM", out_s)
            self.assertIn("Alpha 7 IV", out_s)

            # 2. lut convert <cube_path> --to all --out <dir>
            export_dir = tmp / "exported"
            lut_out_dir = tmp / "converted"
            code_e, _, err_e = _run_cli_inproc(
                ["film", "export", "fuji-classic-chrome", "--format", "cube17", "--out", str(export_dir)]
            )
            self.assertEqual(code_e, 0, msg=err_e)
            cube_file = export_dir / "fuji-classic-chrome_17.cube"
            code_l, out_l, err_l = _run_cli_inproc(
                ["lut", "convert", str(cube_file), "--to", "all", "--out", str(lut_out_dir)]
            )
            self.assertEqual(code_l, 0, msg=err_l)
            self.assertIn("a7look", out_l)
            self.assertIn("pmca-bin", out_l)
            self.assertIn("cube17", out_l)
            self.assertTrue(any(lut_out_dir.glob("*.a7look")))
            self.assertTrue(any(lut_out_dir.glob("*.bin")))
            self.assertTrue(any(lut_out_dir.glob("*.cube")))

            # 3. pack <model> --out <dir> --recipes ...
            pack_dir = tmp / "sd_pack_fx30"
            code_p, out_p, err_p = _run_cli_inproc(
                [
                    "pack",
                    "fx30",
                    "--out",
                    str(pack_dir),
                    "--recipes",
                    "fuji-classic-chrome,ricoh-gr-positive",
                ]
            )
            self.assertEqual(code_p, 0, msg=err_p)
            self.assertIn("ILME-FX30", out_p)
            self.assertIn("SHA256SUMS.txt", out_p)
            self.assertTrue((pack_dir / "SHA256SUMS.txt").is_file())
            self.assertTrue((pack_dir / "README_ON_CAMERA.txt").is_file())

    def test_subprocess_module_invocations(self) -> None:
        cases = [
            ["matrix"],
            ["inspect", "a7r2"],
            ["inspect", "a7iv"],
            ["inspect", "a7r5"],
            ["inspect", "fx30"],
            ["inspect", "a6700"],
            ["opengate", "a7iv", "--fw", "6.02", "--dry-run"],
            ["jailbreak", "a7r2", "--region", "JP", "--dry-run"],
            ["film", "list"],
            ["adapter", "list"],
            ["shutter", "--help"],
            ["lut", "--help"],
            ["lut", "convert", "--help"],
            ["pack", "--help"],
            ["studio", "--help"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                res = _run_cli_subproc(argv)
                self.assertEqual(
                    res.returncode,
                    0,
                    msg=f"Command {argv} failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
                )
                self.assertTrue(res.stdout.strip())


if __name__ == "__main__":
    unittest.main()
