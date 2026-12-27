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
        ):
            self.assertIn(model_code, out)

        code_j, out_j, err_j = _run_cli_inproc(["matrix", "--json"])
        self.assertEqual(code_j, 0, msg=err_j)
        data = json.loads(out_j)
        self.assertEqual(len(data), 8)
        codes = {item["model"] for item in data}
        self.assertIn("ILCE-7M4", codes)
        self.assertIn("ILCE-7RM2", codes)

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

    def test_subprocess_module_invocations(self) -> None:
        cases = [
            ["matrix"],
            ["inspect", "a7r2"],
            ["inspect", "a7iv"],
            ["opengate", "a7iv", "--fw", "6.02", "--dry-run"],
            ["jailbreak", "a7r2", "--region", "JP", "--dry-run"],
            ["film", "list"],
            ["adapter", "list"],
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
