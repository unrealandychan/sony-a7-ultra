"""Unit tests for a7ultra core registry, safety guard, and upstream adapters."""

from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
import zipfile

import a7ultra
from a7ultra.adapters import build_workflow_plan, fetch_adapter, list_adapters
from a7ultra.registry import (
    CAMERA_REGISTRY,
    UPSTREAM_ADAPTERS,
    get_camera,
    list_cameras,
    normalize_model,
)
from a7ultra.safety import (
    SafetyReport,
    check_jp_font_warning,
    check_pmca_apk,
    compute_sha256,
    validate_firmware_target,
)


def _make_apk(path: str, entries: dict[str, bytes]) -> str:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return path


class TestRegistry(unittest.TestCase):
    def test_version_exported(self) -> None:
        self.assertEqual(a7ultra.__version__, "1.1.0")

    def test_all_fourteen_cameras_registered(self) -> None:
        expected = {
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
        }
        self.assertEqual(set(CAMERA_REGISTRY.keys()), expected)
        self.assertEqual(len(list_cameras()), 14)

    def test_alias_normalization(self) -> None:
        cases = {
            "a7r2": "ILCE-7RM2",
            "a7rii": "ILCE-7RM2",
            "ILCE-7RM2": "ILCE-7RM2",
            "a7m4": "ILCE-7M4",
            "a7iv": "ILCE-7M4",
            "A7 IV": "ILCE-7M4",
            "a7c2": "ILCE-7CM2",
            "a7cii": "ILCE-7CM2",
            "a7s3": "ILCE-7SM3",
            "a7siii": "ILCE-7SM3",
            "a7m3": "ILCE-7M3",
            "a7iii": "ILCE-7M3",
            "a7r3": "ILCE-7RM3",
            "a7riii": "ILCE-7RM3",
            "a7ii": "ILCE-7M2",
            "a7m2": "ILCE-7M2",
            "a7s2": "ILCE-7SM2",
            "a7sii": "ILCE-7SM2",
            "a7r5": "ILCE-7RM5",
            "a7rv": "ILCE-7RM5",
            "ILCE-7RM5": "ILCE-7RM5",
            "a7r4": "ILCE-7RM4",
            "a7riv": "ILCE-7RM4",
            "ILCE-7RM4": "ILCE-7RM4",
            "a7c": "ILCE-7C",
            "ILCE-7C": "ILCE-7C",
            "fx3": "ILME-FX3",
            "ILME-FX3": "ILME-FX3",
            "fx30": "ILME-FX30",
            "ILME-FX30": "ILME-FX30",
            "a6700": "ILCE-6700",
            "ILCE-6700": "ILCE-6700",
        }
        for alias, expected in cases.items():
            with self.subTest(alias=alias):
                self.assertEqual(normalize_model(alias), expected)
                self.assertEqual(get_camera(alias).model, expected)

    def test_unknown_camera_raises_helpful_key_error(self) -> None:
        with self.assertRaises(KeyError) as ctx:
            get_camera("ILCE-9999")
        msg = str(ctx.exception)
        self.assertIn("ILCE-9999", msg)
        self.assertIn("ILCE-7M4", msg)

    def test_all_camera_adapter_references_exist(self) -> None:
        for cam in list_cameras():
            for adapter_id in cam.adapters:
                self.assertIn(adapter_id, UPSTREAM_ADAPTERS)

    def test_verified_pinned_shas(self) -> None:
        self.assertEqual(
            UPSTREAM_ADAPTERS["a7iv-open-gate-test"].commit_sha,
            "0d7753f2a18b070d534b4029c8f45c7bbf0d8444",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["a7cii-open-gate-test"].commit_sha,
            "aba45c0091b6e0d58bb8120fce607fe62ee84b70",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["a7siii-open-gate-test"].commit_sha,
            "84acf06169670f044bb26759d9977fa47113c9d4",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["openmemories-tweak"].commit_sha,
            "d1acfe8dba7e8cfb1d6faf69549adfbf090dca09",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["recipe-lab-sony-pmca"].commit_sha,
            "5b89933da7f555c3539742109ed7929d1dba45ad",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["sonyalpha-film"].commit_sha,
            "b28f00a657597ef11e4e20ac16ec03646c6afebc",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["sony-cxd90014-swd-recovery"].commit_sha,
            "cd017e6a977f4202c9b8802dd36ddd5b4c6dee3c",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["sony-a7r5-custom-firmware"].commit_sha,
            "a6dec4bce5acfb8f12c6cd87169fda7704564b2a",
        )
        self.assertEqual(
            UPSTREAM_ADAPTERS["pilot-sd-runtime"].commit_sha,
            "827b900199ba74097aa2d82a7f40c52d79c9abd2",
        )


class TestSafetyGuard(unittest.TestCase):
    def test_a7iv_opengate_strict_fw_lock(self) -> None:
        missing = validate_firmware_target("a7iv", None, "opengate")
        self.assertFalse(missing.ok)
        self.assertEqual(missing.risk_level, "blocked")

        mismatch = validate_firmware_target("a7iv", "6.01", "opengate")
        self.assertFalse(mismatch.ok)
        self.assertEqual(mismatch.risk_level, "blocked")
        self.assertTrue(any("6.02" in e for e in mismatch.errors))

        exact = validate_firmware_target("a7iv", "6.02", "opengate")
        self.assertTrue(exact.ok)
        self.assertEqual(exact.risk_level, "medium")

        exact_v = validate_firmware_target("ILCE-7M4", "v6.02", "opengate")
        self.assertTrue(exact_v.ok)

    def test_a7cii_opengate_and_film_native_fw_lock(self) -> None:
        self.assertFalse(validate_firmware_target("a7cii", "2.00", "opengate").ok)
        self.assertTrue(validate_firmware_target("a7cii", "2.01", "opengate").ok)
        self.assertFalse(validate_firmware_target("a7c2", None, "film_native").ok)
        self.assertFalse(validate_firmware_target("a7c2", "1.02", "film_native").ok)
        self.assertTrue(validate_firmware_target("a7c2", "2.01", "film_native").ok)

    def test_a7siii_opengate_fw_lock(self) -> None:
        self.assertFalse(validate_firmware_target("a7siii", "5.00", "opengate").ok)
        self.assertTrue(validate_firmware_target("a7s3", "5.01", "opengate").ok)

    def test_a7iii_opengate_unsupported_but_jailbreak_allowed(self) -> None:
        og = validate_firmware_target("a7iii", "4.04", "opengate")
        self.assertFalse(og.ok)
        self.assertEqual(og.risk_level, "blocked")

        jb = validate_firmware_target("a7m3", "4.01", "jailbreak")
        self.assertTrue(jb.ok)
        self.assertTrue(any("4.04" in w for w in jb.warnings))

    def test_pmca_film_only_on_gen2_bodies(self) -> None:
        self.assertTrue(validate_firmware_target("a7r2", None, "film_pmca").ok)
        self.assertTrue(validate_firmware_target("a7m2", "4.01", "film_pmca").ok)
        self.assertTrue(validate_firmware_target("a7s2", "3.01", "film_pmca").ok)
        self.assertFalse(validate_firmware_target("a7iv", "6.02", "film_pmca").ok)
        self.assertFalse(validate_firmware_target("a7r3", None, "film_pmca").ok)

    def test_invalid_operation_blocked(self) -> None:
        report = validate_firmware_target("a7iv", "6.02", "overclock")
        self.assertFalse(report.ok)
        self.assertEqual(report.risk_level, "blocked")

    def test_jp_font_warning(self) -> None:
        jp_warnings = check_jp_font_warning("a7cii", "JP")
        self.assertEqual(len(jp_warnings), 1)
        self.assertIn("pmca-console fonts --restore", jp_warnings[0])

        self.assertEqual(check_jp_font_warning("a7cii", "US"), [])
        self.assertEqual(check_jp_font_warning("a7cii", None), [])

    def test_check_pmca_apk_xml_icon_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            apk_path = _make_apk(
                os.path.join(tmpdir, "bad_xml_icon.apk"),
                {
                    "AndroidManifest.xml": b"<manifest/>",
                    "res/mipmap-anydpi-v26/ic_launcher.xml": b"<adaptive-icon/>",
                },
            )
            report = check_pmca_apk(apk_path)
            self.assertIsInstance(report, SafetyReport)
            self.assertFalse(report.ok)
            self.assertEqual(report.risk_level, "blocked")
            self.assertTrue(any("ScalarALauncher" in e for e in report.errors))
            with open(apk_path, "rb") as fh:
                expected_hash = hashlib.sha256(fh.read()).hexdigest()
            self.assertEqual(compute_sha256(apk_path), expected_hash)
            self.assertTrue(any(expected_hash in c for c in report.checks))

    def test_check_pmca_apk_png_icon_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            apk_path = _make_apk(
                os.path.join(tmpdir, "good_png_icon.apk"),
                {
                    "AndroidManifest.xml": b"<manifest/>",
                    "res/drawable-hdpi/ic_launcher.png": b"\x89PNG\r\n\x1a\n",
                },
            )
            report = check_pmca_apk(apk_path)
            self.assertTrue(report.ok)
            self.assertEqual(report.risk_level, "low")
            self.assertEqual(report.errors, [])

    def test_check_pmca_apk_missing_manifest_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            apk_path = _make_apk(
                os.path.join(tmpdir, "no_manifest.apk"),
                {"res/drawable-hdpi/ic_launcher.png": b"\x89PNG\r\n\x1a\n"},
            )
            report = check_pmca_apk(apk_path)
            self.assertFalse(report.ok)
            self.assertEqual(report.risk_level, "blocked")


class TestAdapters(unittest.TestCase):
    def test_list_adapters(self) -> None:
        adapters = list_adapters()
        self.assertGreaterEqual(len(adapters), 13)
        ids = {a.id for a in adapters}
        self.assertIn("a7iv-open-gate-test", ids)
        self.assertIn("recipe-lab-sony-pmca", ids)

    def test_workflow_plan_allowed_and_blocked(self) -> None:
        blocked = build_workflow_plan("a7iv", "opengate", current_fw="6.01", dry_run=True)
        self.assertFalse(blocked["allowed"])
        self.assertEqual(blocked["commands"], [])
        self.assertFalse(blocked["safety"].ok)

        allowed = build_workflow_plan("a7iv", "opengate", current_fw="6.02", dry_run=True)
        self.assertTrue(allowed["allowed"])
        self.assertEqual(allowed["model"], "ILCE-7M4")
        self.assertIn("a7iv-open-gate-test", allowed["adapters"])
        self.assertTrue(len(allowed["commands"]) >= 2)
        self.assertIn("10-second battery pull", allowed["recovery_note"])

    def test_workflow_plan_a7cii_native_film_and_a7r2_pmca(self) -> None:
        a7c2_plan = build_workflow_plan("a7cii", "film_native", current_fw="2.01", dry_run=True)
        self.assertTrue(a7c2_plan["allowed"])
        self.assertIn("a7c2-camera-tools", a7c2_plan["adapters"])

        a7r2_jb = build_workflow_plan("a7r2", "jailbreak", dry_run=True)
        self.assertTrue(a7r2_jb["allowed"])
        self.assertIn("openmemories-tweak", a7r2_jb["adapters"])
        self.assertTrue(any("check-apk" in c for c in a7r2_jb["commands"]))

        a7r2_film = build_workflow_plan("a7r2", "film_pmca", dry_run=True)
        self.assertTrue(a7r2_film["allowed"])
        self.assertIn("recipe-lab-sony-pmca", a7r2_film["adapters"])
        self.assertIn("sonyalpha-film", a7r2_film["adapters"])

    def test_fetch_adapter_dry_run(self) -> None:
        result = fetch_adapter("a7iv-open-gate-test", dest_root=".a7ultra_cache", dry_run=True)
        self.assertEqual(result["status"], "dry-run")
        self.assertEqual(result["license"], "GPL-3.0")
        self.assertTrue(
            any("git clone https://github.com/ArcaneLantern/a7iv-open-gate-test.git" in c for c in result["commands"])
        )
        self.assertTrue(
            any("0d7753f2a18b070d534b4029c8f45c7bbf0d8444" in c for c in result["commands"])
        )

    def test_fetch_unknown_adapter_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            fetch_adapter("nonexistent-adapter", dry_run=True)


if __name__ == "__main__":
    unittest.main()
