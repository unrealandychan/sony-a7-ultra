"""Unit tests for the Sony A7 Ultra Fujifilm & Ricoh GR Film Engine."""

from __future__ import annotations

import base64
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from a7ultra.film_engine import (
    compile_all_presets,
    evaluate_rgb,
    evaluate_tone,
    export_a7look,
    export_cube,
    export_recipe_lab_v3,
    export_sonyalpha_film_bin,
)
from a7ultra.film_recipes import FILM_RECIPES, FilmRecipe, get_recipe, list_recipes

EXPECTED_FUJI_IDS = {
    "fuji-classic-chrome",
    "fuji-classic-neg",
    "fuji-classic-cuban-neg",
    "fuji-nostalgic-neg",
    "fuji-reala-ace",
    "fuji-velvia",
    "fuji-provia",
    "fuji-astia",
    "fuji-eterna",
    "fuji-acros-r",
}

EXPECTED_RICOH_IDS = {
    "ricoh-gr-positive",
    "ricoh-gr-negative",
    "ricoh-gr-hi-bw",
    "ricoh-gr-bleach-bypass",
    "ricoh-gr-retro",
    "ricoh-gr-cross-process",
}

EXPECTED_ALL_IDS = EXPECTED_FUJI_IDS | EXPECTED_RICOH_IDS


class TestFilmRecipes(unittest.TestCase):
    def test_canonical_recipe_counts_and_ids(self) -> None:
        self.assertEqual(len(FILM_RECIPES), 16)
        self.assertEqual(set(FILM_RECIPES.keys()), EXPECTED_ALL_IDS)

        fuji = list_recipes("Fujifilm")
        ricoh = list_recipes("Ricoh GR")
        all_recipes = list_recipes()

        self.assertEqual(len(all_recipes), 16)
        self.assertEqual(len(fuji), 10)
        self.assertEqual(len(ricoh), 6)
        self.assertEqual({r.id for r in fuji}, EXPECTED_FUJI_IDS)
        self.assertEqual({r.id for r in ricoh}, EXPECTED_RICOH_IDS)

    def test_get_recipe_and_missing(self) -> None:
        r = get_recipe("fuji-classic-chrome")
        self.assertIsInstance(r, FilmRecipe)
        self.assertEqual(r.brand, "Fujifilm")
        self.assertEqual(get_recipe("FUJI-CLASSIC-CHROME"), r)

        with self.assertRaises(KeyError):
            get_recipe("nonexistent-film-recipe")

    def test_recipe_fields_and_visual_distinctness(self) -> None:
        probe_colors = [
            (0.15, 0.15, 0.15),
            (0.50, 0.50, 0.50),
            (0.85, 0.85, 0.85),
            (0.80, 0.25, 0.20),
            (0.20, 0.65, 0.30),
            (0.15, 0.35, 0.85),
        ]
        signatures: dict[tuple[tuple[float, float, float], ...], str] = {}
        for recipe in list_recipes():
            self.assertTrue(recipe.name)
            self.assertTrue(recipe.zh_name)
            self.assertIn(recipe.brand, ("Fujifilm", "Ricoh GR"))
            self.assertTrue(recipe.description)
            self.assertTrue(recipe.zh_description)
            self.assertEqual(len(recipe.matrix_3x3), 3)
            for row in recipe.matrix_3x3:
                self.assertEqual(len(row), 3)
            self.assertEqual(len(recipe.shadow_tint), 3)
            self.assertEqual(len(recipe.highlight_tint), 3)

            sig = tuple(
                tuple(round(c, 4) for c in evaluate_rgb(recipe, r, g, b))
                for r, g, b in probe_colors
            )
            self.assertNotIn(
                sig,
                signatures,
                f"Recipe {recipe.id} duplicates color output of {signatures.get(sig)}",
            )
            signatures[sig] = recipe.id


class TestColorMath(unittest.TestCase):
    def test_evaluate_rgb_bounds_and_monochrome(self) -> None:
        test_inputs = [
            (-0.2, 0.5, 1.4),
            (0.0, 0.0, 0.0),
            (1.0, 1.0, 1.0),
            (0.9, 0.1, 0.2),
            (0.1, 0.8, 0.2),
            (0.1, 0.2, 0.9),
            (0.5, 0.5, 0.5),
        ]
        for recipe in list_recipes():
            for r, g, b in test_inputs:
                ro, go, bo = evaluate_rgb(recipe, r, g, b)
                for ch in (ro, go, bo):
                    self.assertGreaterEqual(ch, 0.0, f"{recipe.id} below 0")
                    self.assertLessEqual(ch, 1.0, f"{recipe.id} above 1")
                if recipe.is_monochrome:
                    self.assertAlmostEqual(ro, go, places=6)
                    self.assertAlmostEqual(go, bo, places=6)

    def test_neutral_gray_stability_for_faithful_recipes(self) -> None:
        for recipe_id in ("fuji-provia", "fuji-reala-ace"):
            recipe = get_recipe(recipe_id)
            ro, go, bo = evaluate_rgb(recipe, 0.5, 0.5, 0.5)
            spread = max(ro, go, bo) - min(ro, go, bo)
            self.assertLess(spread, 0.04, f"{recipe_id} mid-gray drifted too far: {(ro, go, bo)}")

    def test_acros_red_filter_favors_red_over_blue(self) -> None:
        acros = get_recipe("fuji-acros-r")
        red_luma = evaluate_rgb(acros, 0.8, 0.1, 0.1)[0]
        blue_luma = evaluate_rgb(acros, 0.1, 0.1, 0.8)[0]
        self.assertGreater(red_luma, blue_luma + 0.15)

    def test_tone_curve_monotonicity(self) -> None:
        for recipe in list_recipes():
            prev = -1.0
            for i in range(256):
                val = evaluate_tone(recipe, i / 255.0)
                self.assertGreaterEqual(val, prev - 1e-9, f"Non-monotonic tone in {recipe.id}")
                prev = val


class TestExporters(unittest.TestCase):
    def test_export_cube_all_recipes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for recipe in list_recipes():
                out = Path(tmp) / f"{recipe.id}.cube"
                returned = export_cube(recipe, str(out), size=17)
                self.assertEqual(Path(returned), out)

                lines = out.read_text(encoding="utf-8").splitlines()
                headers = [ln for ln in lines if ln.startswith(("#", "TITLE", "LUT_3D_SIZE", "DOMAIN_"))]
                data_rows = [ln for ln in lines if ln and not ln.startswith(("#", "TITLE", "LUT_3D_SIZE", "DOMAIN_"))]

                self.assertIn("LUT_3D_SIZE 17", headers)
                self.assertIn("DOMAIN_MIN 0.0 0.0 0.0", headers)
                self.assertIn("DOMAIN_MAX 1.0 1.0 1.0", headers)
                self.assertEqual(len(data_rows), 17**3)

                # Verify bounds and monochrome property across sampled rows
                for idx in (0, 1, 16, 17, 289, 2456, 4912):
                    parts = [float(x) for x in data_rows[idx].split()]
                    self.assertEqual(len(parts), 3)
                    for ch in parts:
                        self.assertGreaterEqual(ch, 0.0)
                        self.assertLessEqual(ch, 1.0)
                    if recipe.is_monochrome:
                        self.assertAlmostEqual(parts[0], parts[1], places=5)
                        self.assertAlmostEqual(parts[1], parts[2], places=5)

                # Verify R-fastest ordering: row 1 corresponds to (r=1/16, g=0, b=0)
                row1 = tuple(float(x) for x in data_rows[1].split())
                expected1 = evaluate_rgb(recipe, 1.0 / 16.0, 0.0, 0.0)
                for a, b in zip(row1, expected1):
                    self.assertAlmostEqual(a, b, places=5)

    def test_export_a7look_all_recipes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for recipe in list_recipes():
                out = Path(tmp) / f"{recipe.id}.a7look"
                export_a7look(recipe, str(out))
                doc = json.loads(out.read_text(encoding="utf-8"))

                self.assertEqual(doc["schema"], "a7c2-creative-look/1")
                self.assertEqual(doc["target"], {"model": "ILCE-7CM2", "firmware": "2.01"})
                self.assertEqual(doc["base_look"], "ST")
                self.assertEqual(doc["table_format"], "native-5x9x9-s7-planar")
                self.assertEqual(doc["id"], recipe.id)

                raw = base64.b64decode(doc["table_base64"])
                self.assertEqual(len(raw), 405 * 3)
                deltas = struct.unpack("1215b", raw)
                self.assertGreaterEqual(min(deltas), -64)
                self.assertLessEqual(max(deltas), 63)
                self.assertTrue(any(d != 0 for d in deltas), f"All-zero a7look table for {recipe.id}")

    def test_export_recipe_lab_v3_all_recipes(self) -> None:
        required_keys = {
            "format",
            "id",
            "name",
            "brand",
            "creative_style",
            "style_contrast",
            "style_saturation",
            "style_sharpness",
            "wb_mode",
            "wb_kelvin",
            "wb_ab",
            "wb_gm",
            "ev",
            "dro",
            "picture_effect",
            "gamma",
            "color_mode",
        }
        with tempfile.TemporaryDirectory() as tmp:
            for recipe in list_recipes():
                out = Path(tmp) / f"{recipe.id}.txt"
                export_recipe_lab_v3(recipe, str(out))
                kv: dict[str, str] = {}
                for line in out.read_text(encoding="utf-8").splitlines():
                    self.assertIn(": ", line)
                    k, v = line.split(": ", 1)
                    kv[k] = v

                self.assertEqual(kv["format"], "3")
                self.assertEqual(kv["id"], recipe.id)
                self.assertTrue(required_keys.issubset(kv.keys()))

    def test_export_sonyalpha_film_bin_all_recipes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for recipe in list_recipes():
                out = Path(tmp) / f"{recipe.id}.bin"
                export_sonyalpha_film_bin(recipe, str(out))
                raw = out.read_bytes()
                self.assertEqual(len(raw), 4136)

                unpacked = struct.unpack(">i1024i9i", raw)
                version = unpacked[0]
                gamma = unpacked[1:1025]
                matrix_q10 = unpacked[1025:]

                self.assertEqual(version, 1)
                self.assertEqual(len(gamma), 1024)
                self.assertGreaterEqual(min(gamma), 0)
                self.assertLessEqual(max(gamma), 1023)
                for i in range(1023):
                    self.assertLessEqual(gamma[i], gamma[i + 1], f"Gamma not monotonic at {i} for {recipe.id}")

                expected_q10 = [int(round(v * 1024.0)) for row in recipe.matrix_3x3 for v in row]
                self.assertEqual(list(matrix_q10), expected_q10)


class TestCompileAllPresets(unittest.TestCase):
    def test_compile_all_presets_tempdir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manifest = compile_all_presets(tmp)
            self.assertEqual(manifest["recipe_count"], 16)
            self.assertEqual(len(manifest["recipes"]), 16)
            manifest_file = Path(tmp) / "manifest.json"
            self.assertTrue(manifest_file.is_file())

            for entry in manifest["recipes"]:
                for fmt_key in ("cube_17", "a7look", "pmca_recipe_lab", "pmca_lut_bin"):
                    art = entry["artifacts"][fmt_key]
                    fpath = Path(tmp) / art["path"]
                    self.assertTrue(fpath.is_file(), f"Missing {fpath}")
                    self.assertEqual(fpath.stat().st_size, art["size_bytes"])
                    digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
                    self.assertEqual(digest, art["sha256"])

    def test_precompiled_presets_directory_integrity(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        presets_dir = repo_root / "presets"
        manifest_file = presets_dir / "manifest.json"
        self.assertTrue(manifest_file.is_file(), "presets/manifest.json must be pre-compiled")

        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        self.assertEqual(manifest["recipe_count"], 16)
        self.assertEqual({r["id"] for r in manifest["recipes"]}, EXPECTED_ALL_IDS)

        for entry in manifest["recipes"]:
            for fmt_key in ("cube_17", "a7look", "pmca_recipe_lab", "pmca_lut_bin"):
                art = entry["artifacts"][fmt_key]
                fpath = presets_dir / art["path"]
                self.assertTrue(fpath.is_file(), f"Missing pre-compiled {fpath}")
                self.assertEqual(fpath.stat().st_size, art["size_bytes"])
                self.assertEqual(hashlib.sha256(fpath.read_bytes()).hexdigest(), art["sha256"])


if __name__ == "__main__":
    unittest.main()
