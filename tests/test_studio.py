"""Unit tests for the Sony A7 Ultra local Web Studio (a7ultra/studio.py)."""

from __future__ import annotations

import base64
import json
import struct
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from a7ultra.registry import CAMERA_REGISTRY
from a7ultra.studio import create_studio_server


class TestSonyA7UltraStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_studio_server("127.0.0.1", 0)
        cls.host, cls.port = cls.server.server_address[:2]
        cls.base_url = f"http://{cls.host}:{cls.port}"
        cls.thread = threading.Thread(
            target=cls.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5.0)

    def _get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        url = f"{self.base_url}{path}"
        try:
            with urlopen(url, timeout=5.0) as resp:
                headers = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, headers, resp.read()
        except HTTPError as err:
            try:
                headers = {k.lower(): v for k, v in err.headers.items()}
                return err.code, headers, err.read()
            finally:
                err.close()

    def test_root_serves_studio_html(self) -> None:
        status, headers, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("content-type", ""))
        self.assertEqual(headers.get("x-content-type-options"), "nosniff")
        html = body.decode("utf-8")
        self.assertIn("SONY α7 ULTRA", html)
        self.assertIn("繁體中文", html)
        self.assertIn("简体中文", html)
        self.assertIn("English", html)
        self.assertIn("film-canvas", html)
        self.assertIn("/api/matrix", html)
        self.assertIn("/api/plan", html)

    def test_api_matrix_returns_all_cameras(self) -> None:
        status, headers, body = self._get("/api/matrix")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("content-type", ""))
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data["count"], len(CAMERA_REGISTRY))
        self.assertGreaterEqual(data["count"], 8)
        models = {c["model"] for c in data["cameras"]}
        self.assertIn("ILCE-7M4", models)
        self.assertIn("ILCE-7CM2", models)
        self.assertIn("ILCE-7RM2", models)
        for cam in data["cameras"]:
            self.assertIn("adapter_details", cam)
            self.assertGreaterEqual(len(cam["adapter_details"]), 1)

    def test_api_recipes_returns_16_and_filters_by_brand(self) -> None:
        status, _, body = self._get("/api/recipes")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data["count"], 16)
        self.assertEqual(len(data["recipes"]), 16)

        st_fuji, _, b_fuji = self._get("/api/recipes?brand=Fujifilm")
        self.assertEqual(st_fuji, 200)
        self.assertEqual(json.loads(b_fuji.decode("utf-8"))["count"], 10)

        st_ricoh, _, b_ricoh = self._get("/api/recipes?brand=Ricoh%20GR")
        self.assertEqual(st_ricoh, 200)
        self.assertEqual(json.loads(b_ricoh.decode("utf-8"))["count"], 6)

        st_bad, _, _ = self._get("/api/recipes?brand=Kodak")
        self.assertEqual(st_bad, 400)

    def test_api_export_cube17(self) -> None:
        status, headers, body = self._get(
            "/api/export?id=fuji-classic-chrome&format=cube17"
        )
        self.assertEqual(status, 200)
        self.assertIn("fuji-classic-chrome_17.cube", headers.get("content-disposition", ""))
        text = body.decode("utf-8")
        self.assertIn("LUT_3D_SIZE 17", text)
        data_rows = [
            line for line in text.splitlines()
            if line and not line.startswith("#") and not line[0].isalpha()
        ]
        self.assertEqual(len(data_rows), 17 ** 3)

    def test_api_export_a7look(self) -> None:
        status, headers, body = self._get(
            "/api/export?id=fuji-classic-chrome&format=a7look"
        )
        self.assertEqual(status, 200)
        self.assertIn("fuji-classic-chrome.a7look", headers.get("content-disposition", ""))
        payload = json.loads(body.decode("utf-8"))
        self.assertEqual(payload["schema"], "a7c2-creative-look/1")
        self.assertEqual(payload["id"], "fuji-classic-chrome")
        raw = base64.b64decode(payload["table_base64"])
        self.assertEqual(len(raw), 1215)

    def test_api_export_pmca_bin(self) -> None:
        status, headers, body = self._get(
            "/api/export?id=fuji-classic-chrome&format=pmca-bin"
        )
        self.assertEqual(status, 200)
        self.assertIn("fuji-classic-chrome.bin", headers.get("content-disposition", ""))
        self.assertEqual(len(body), 4136)
        (version,) = struct.unpack(">i", body[:4])
        self.assertEqual(version, 1)

    def test_api_export_recipe_lab(self) -> None:
        status, headers, body = self._get(
            "/api/export?id=fuji-classic-chrome&format=recipe-lab"
        )
        self.assertEqual(status, 200)
        self.assertIn("fuji-classic-chrome.txt", headers.get("content-disposition", ""))
        text = body.decode("utf-8")
        self.assertIn("format: 3", text)
        self.assertIn("id: fuji-classic-chrome", text)

    def test_api_plan_opengate_allowed_vs_blocked(self) -> None:
        st_ok, _, b_ok = self._get("/api/plan?model=a7iv&op=opengate&fw=6.02")
        self.assertEqual(st_ok, 200)
        ok_data = json.loads(b_ok.decode("utf-8"))
        self.assertTrue(ok_data["allowed"])
        self.assertEqual(ok_data["model"], "ILCE-7M4")
        self.assertTrue(ok_data["safety"]["ok"])
        self.assertGreater(len(ok_data["commands"]), 0)

        st_blk, _, b_blk = self._get("/api/plan?model=a7iv&op=opengate&fw=6.01")
        self.assertEqual(st_blk, 200)
        blk_data = json.loads(b_blk.decode("utf-8"))
        self.assertFalse(blk_data["allowed"])
        self.assertEqual(blk_data["safety"]["risk_level"], "blocked")
        self.assertEqual(blk_data["commands"], [])
        self.assertGreater(len(blk_data["safety"]["errors"]), 0)

    def test_api_plan_jp_region_warning(self) -> None:
        status, _, body = self._get("/api/plan?model=a7iv&op=jailbreak&region=JP")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["allowed"])
        warnings_text = " ".join(data["safety"]["warnings"])
        self.assertIn("fonts --restore", warnings_text)

    def test_invalid_ids_and_params_return_400_or_404(self) -> None:
        st_404_recipe, _, _ = self._get("/api/export?id=nonexistent-film&format=cube17")
        self.assertEqual(st_404_recipe, 404)

        st_400_fmt, _, _ = self._get("/api/export?id=fuji-classic-chrome&format=badfmt")
        self.assertEqual(st_400_fmt, 400)

        st_400_missing, _, _ = self._get("/api/export")
        self.assertEqual(st_400_missing, 400)

        st_404_model, _, _ = self._get("/api/plan?model=canon-r5&op=opengate&fw=1.00")
        self.assertEqual(st_404_model, 404)

        st_400_op, _, _ = self._get("/api/plan?model=a7iv&op=format-sd")
        self.assertEqual(st_400_op, 400)

        st_404_route, _, _ = self._get("/api/does-not-exist")
        self.assertEqual(st_404_route, 404)

    def test_post_rejected_read_only(self) -> None:
        req = Request(f"{self.base_url}/api/plan", data=b"{}", method="POST")
        with self.assertRaises(HTTPError) as ctx:
            urlopen(req, timeout=5.0)
        try:
            self.assertEqual(ctx.exception.code, 405)
        finally:
            ctx.exception.close()


if __name__ == "__main__":
    unittest.main()
