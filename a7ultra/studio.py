"""Sony A7 Ultra Web Studio — Zero-dependency local darkroom web app.

Uses Python 3 standard library ONLY (``http.server``, ``json``, ``urllib.parse``).
Binds to ``127.0.0.1`` by default, validates all parameters against the canonical
registries, and performs strictly read-only workflow planning & preset exports.
"""

from __future__ import annotations

from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
from typing import Any
from urllib.parse import parse_qs, urlparse
import webbrowser

from a7ultra import __version__
from a7ultra.adapters import build_workflow_plan
from a7ultra.film_engine import (
    export_a7look,
    export_cube,
    export_recipe_lab_v3,
    export_sonyalpha_film_bin,
)
from a7ultra.film_recipes import FILM_RECIPES, get_recipe, list_recipes
from a7ultra.registry import (
    CAMERA_REGISTRY,
    UPSTREAM_ADAPTERS,
    get_camera,
    list_cameras,
    normalize_model,
)
from a7ultra.safety import VALID_OPERATIONS, check_jp_font_warning

VALID_EXPORT_FORMATS = ("cube17", "cube33", "a7look", "recipe-lab", "pmca-bin")
VALID_REGIONS = ("JP", "US", "HK", "CN")


def _export_recipe_bytes(recipe_id: str, fmt: str) -> tuple[bytes, str, str]:
    """Compile a validated recipe in-memory via a temp directory.

    Returns ``(data_bytes, content_type, download_filename)``.
    """
    recipe = get_recipe(recipe_id)
    with tempfile.TemporaryDirectory(prefix="a7ultra_studio_") as tmpdir:
        tmp = Path(tmpdir)
        if fmt == "cube17":
            filename = f"{recipe.id}_17.cube"
            out = export_cube(recipe, str(tmp / filename), size=17)
            return Path(out).read_bytes(), "text/plain; charset=utf-8", filename
        if fmt == "cube33":
            filename = f"{recipe.id}_33.cube"
            out = export_cube(recipe, str(tmp / filename), size=33)
            return Path(out).read_bytes(), "text/plain; charset=utf-8", filename
        if fmt == "a7look":
            filename = f"{recipe.id}.a7look"
            out = export_a7look(recipe, str(tmp / filename))
            return Path(out).read_bytes(), "application/json; charset=utf-8", filename
        if fmt == "recipe-lab":
            filename = f"{recipe.id}.txt"
            out = export_recipe_lab_v3(recipe, str(tmp / filename))
            return Path(out).read_bytes(), "text/plain; charset=utf-8", filename
        if fmt == "pmca-bin":
            filename = f"{recipe.id}.bin"
            out = export_sonyalpha_film_bin(recipe, str(tmp / filename))
            return Path(out).read_bytes(), "application/octet-stream", filename
    raise ValueError(f"Unsupported export format: {fmt}")


def _serialize_matrix() -> dict[str, Any]:
    cameras_out: list[dict[str, Any]] = []
    for cam in list_cameras():
        item = asdict(cam)
        details: list[dict[str, Any]] = []
        for aid in cam.adapters:
            adapter = UPSTREAM_ADAPTERS.get(aid)
            if adapter is not None:
                details.append(asdict(adapter))
        item["adapter_details"] = details
        cameras_out.append(item)
    return {
        "version": __version__,
        "count": len(cameras_out),
        "cameras": cameras_out,
    }


def _serialize_recipes(brand: str | None = None) -> dict[str, Any]:
    recipes = list_recipes(brand=brand)
    return {
        "count": len(recipes),
        "recipes": [asdict(r) for r in recipes],
    }


def _build_plan_payload(
    model: str,
    operation: str,
    fw: str | None,
    region: str | None,
) -> dict[str, Any]:
    plan = build_workflow_plan(
        model=model,
        operation=operation,
        current_fw=fw,
        dry_run=True,
    )
    safety_dict = plan["safety"].to_dict()
    if region:
        jp_warnings = check_jp_font_warning(model, region)
        for w in jp_warnings:
            if w not in safety_dict["warnings"]:
                safety_dict["warnings"].append(w)

    adapter_details = [
        asdict(UPSTREAM_ADAPTERS[aid])
        for aid in plan["adapters"]
        if aid in UPSTREAM_ADAPTERS
    ]

    return {
        "model": plan["model"],
        "marketing_name": plan.get("marketing_name", plan["model"]),
        "operation": plan["operation"],
        "current_fw": plan["current_fw"],
        "region": region,
        "dry_run": True,
        "allowed": bool(plan["allowed"]),
        "safety": safety_dict,
        "commands": list(plan["commands"]),
        "adapters": list(plan["adapters"]),
        "adapter_details": adapter_details,
        "recovery_note": plan["recovery_note"],
    }


STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sony α7 Ultra Studio</title>
<style>
:root {
  --bg: #0b0c0e;
  --bg-elev: #13151a;
  --card: #1a1d24;
  --card-hover: #222631;
  --border: #2a2f3b;
  --text: #f3f4f6;
  --muted: #9ca3af;
  --accent: #ff6b2b;
  --accent-soft: rgba(255, 107, 43, 0.14);
  --ok: #10b981;
  --ok-soft: rgba(16, 185, 129, 0.14);
  --warn: #f59e0b;
  --warn-soft: rgba(245, 158, 11, 0.14);
  --err: #ef4444;
  --err-soft: rgba(239, 68, 68, 0.14);
  --blue: #38bdf8;
  --blue-soft: rgba(56, 189, 248, 0.14);
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang TC", "Microsoft JhengHei", "Noto Sans CJK TC", sans-serif;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
}
header {
  position: sticky;
  top: 0;
  z-index: 30;
  background: rgba(11, 12, 14, 0.9);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border);
}
.header-inner {
  max-width: 1360px;
  margin: 0 auto;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.brand-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 12px var(--accent);
}
.brand-sub {
  font-size: 11px;
  font-family: var(--mono);
  color: var(--accent);
  background: var(--accent-soft);
  padding: 2px 7px;
  border-radius: 999px;
  border: 1px solid rgba(255, 107, 43, 0.35);
}
.nav-tabs {
  display: flex;
  gap: 6px;
  background: var(--bg-elev);
  padding: 4px;
  border-radius: 10px;
  border: 1px solid var(--border);
}
.tab-btn {
  appearance: none;
  border: none;
  background: transparent;
  color: var(--muted);
  padding: 8px 14px;
  border-radius: 7px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}
.tab-btn:hover { color: var(--text); }
.tab-btn.active {
  background: var(--accent);
  color: #fff;
  box-shadow: 0 2px 10px rgba(255, 107, 43, 0.3);
}
.lang-switch {
  display: flex;
  gap: 4px;
  background: var(--bg-elev);
  padding: 3px;
  border-radius: 8px;
  border: 1px solid var(--border);
}
.lang-btn {
  appearance: none;
  border: none;
  background: transparent;
  color: var(--muted);
  padding: 5px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.lang-btn.active {
  background: var(--card-hover);
  color: var(--text);
}
main {
  max-width: 1360px;
  margin: 0 auto;
  padding: 22px 20px 48px;
}
.tab-panel { display: none; }
.tab-panel.active { display: block; }

.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 18px;
}
.section-title {
  margin: 0 0 6px;
  font-size: 18px;
  font-weight: 700;
}
.section-sub {
  margin: 0 0 16px;
  font-size: 13px;
  color: var(--muted);
}

/* Film Studio Layout */
.film-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(320px, 0.95fr);
  gap: 18px;
  align-items: start;
}
@media (max-width: 980px) {
  .film-layout { grid-template-columns: 1fr; }
}
.stage-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.btn {
  appearance: none;
  border: 1px solid var(--border);
  background: var(--bg-elev);
  color: var(--text);
  padding: 8px 13px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: all 0.15s ease;
}
.btn:hover {
  border-color: var(--accent);
  background: var(--card-hover);
}
.btn-primary {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.btn-primary:hover {
  background: #ff7e47;
  border-color: #ff7e47;
}
.btn-sm { padding: 6px 10px; font-size: 12px; }

.canvas-wrap {
  position: relative;
  width: 100%;
  aspect-ratio: 3 / 2;
  background: #07080a;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--border);
  user-select: none;
  touch-action: none;
}
.canvas-wrap canvas {
  width: 100%;
  height: 100%;
  display: block;
}
.split-line {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 2px;
  background: #fff;
  box-shadow: 0 0 8px rgba(0,0,0,0.85);
  pointer-events: none;
}
.split-handle {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: rgba(11, 12, 14, 0.85);
  border: 2px solid #fff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  pointer-events: none;
  box-shadow: 0 2px 12px rgba(0,0,0,0.7);
}
.canvas-badge {
  position: absolute;
  top: 10px;
  padding: 4px 9px;
  border-radius: 6px;
  font-size: 11px;
  font-family: var(--mono);
  font-weight: 700;
  background: rgba(11, 12, 14, 0.78);
  border: 1px solid rgba(255,255,255,0.16);
  pointer-events: none;
}
.badge-left { left: 10px; color: #d1d5db; }
.badge-right { right: 10px; color: var(--accent); }

.slider-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}
.slider-row input[type="range"] {
  flex: 1;
  accent-color: var(--accent);
}
.slider-val {
  font-family: var(--mono);
  font-size: 12px;
  color: var(--muted);
  min-width: 44px;
  text-align: right;
}

.export-bar {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}
.export-title {
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
  margin: 0 0 10px;
}
.export-btns {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.recipe-meta-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 14px;
}
.metric-box {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 8px 10px;
}
.metric-k { font-size: 11px; color: var(--muted); }
.metric-v { font-size: 13px; font-family: var(--mono); font-weight: 700; margin-top: 2px; }

.filter-pills {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
.pill {
  appearance: none;
  border: 1px solid var(--border);
  background: var(--bg-elev);
  color: var(--muted);
  padding: 6px 11px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.pill.active {
  background: var(--accent-soft);
  color: var(--accent);
  border-color: rgba(255, 107, 43, 0.5);
}

.recipe-list {
  display: grid;
  grid-template-columns: 1fr;
  gap: 8px;
  max-height: 590px;
  overflow-y: auto;
  padding-right: 4px;
}
.recipe-item {
  text-align: left;
  width: 100%;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 11px 12px;
  cursor: pointer;
  color: var(--text);
  transition: all 0.14s ease;
}
.recipe-item:hover { border-color: #4b5563; background: var(--card-hover); }
.recipe-item.active {
  border-color: var(--accent);
  background: rgba(255, 107, 43, 0.09);
}
.recipe-item-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.recipe-name { font-size: 14px; font-weight: 700; }
.tag {
  font-size: 11px;
  font-family: var(--mono);
  padding: 2px 7px;
  border-radius: 999px;
  border: 1px solid var(--border);
  color: var(--muted);
}
.tag-fuji { color: #34d399; border-color: rgba(52, 211, 153, 0.35); background: rgba(52, 211, 153, 0.1); }
.tag-ricoh { color: #fbbf24; border-color: rgba(251, 191, 36, 0.35); background: rgba(251, 191, 36, 0.1); }
.tag-ok { color: var(--ok); border-color: rgba(16, 185, 129, 0.35); background: var(--ok-soft); }
.tag-err { color: var(--err); border-color: rgba(239, 68, 68, 0.35); background: var(--err-soft); }
.tag-warn { color: var(--warn); border-color: rgba(245, 158, 11, 0.35); background: var(--warn-soft); }
.tag-blue { color: var(--blue); border-color: rgba(56, 189, 248, 0.35); background: var(--blue-soft); }
.recipe-desc {
  margin-top: 5px;
  font-size: 12px;
  color: var(--muted);
  line-height: 1.45;
}

/* Matrix Table */
.matrix-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.search-input {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  color: var(--text);
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 13px;
  min-width: 220px;
}
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
th, td {
  text-align: left;
  padding: 11px 12px;
  border-bottom: 1px solid var(--border);
}
th {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
}
tbody tr { cursor: pointer; transition: background 0.12s ease; }
tbody tr:hover { background: var(--card-hover); }
tbody tr.selected { background: rgba(255, 107, 43, 0.12); }

.camera-detail {
  margin-top: 16px;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
}
.detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 12px;
  margin-top: 12px;
}
.detail-box {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px;
}
.detail-box h4 {
  margin: 0 0 6px;
  font-size: 12px;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.detail-box p, .detail-box li {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
}
.detail-box ul { margin: 4px 0 0; padding-left: 18px; }

/* Planner */
.planner-form {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
  align-items: end;
  margin-bottom: 18px;
}
.field label {
  display: block;
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 6px;
  font-weight: 600;
}
.field select, .field input {
  width: 100%;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  color: var(--text);
  border-radius: 8px;
  padding: 9px 11px;
  font-size: 13px;
}
.status-banner {
  border-radius: 12px;
  padding: 14px 16px;
  border: 1px solid var(--border);
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.status-banner.pass { background: var(--ok-soft); border-color: rgba(16, 185, 129, 0.45); }
.status-banner.blocked { background: var(--err-soft); border-color: rgba(239, 68, 68, 0.45); }
.msg-list { list-style: none; padding: 0; margin: 0 0 12px; display: grid; gap: 6px; }
.msg-list li {
  padding: 9px 12px;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.45;
  border: 1px solid var(--border);
}
.msg-check { background: var(--ok-soft); border-color: rgba(16, 185, 129, 0.35) !important; }
.msg-warn { background: var(--warn-soft); border-color: rgba(245, 158, 11, 0.35) !important; }
.msg-err { background: var(--err-soft); border-color: rgba(239, 68, 68, 0.35) !important; }
.cmd-block {
  background: #07080a;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px;
  font-family: var(--mono);
  font-size: 12.5px;
  line-height: 1.6;
  overflow-x: auto;
  white-space: pre-wrap;
  color: #e5e7eb;
}
.mono { font-family: var(--mono); }
.muted { color: var(--muted); }
</style>
</head>
<body>
<header>
  <div class="header-inner">
    <div class="brand">
      <span class="brand-dot"></span>
      <span>SONY α7 ULTRA</span>
      <span class="brand-sub">STUDIO v__VERSION__</span>
    </div>
    <nav class="nav-tabs" role="tablist">
      <button class="tab-btn active" data-tab="film" data-i18n="tab_film">膠片模擬器</button>
      <button class="tab-btn" data-tab="matrix" data-i18n="tab_matrix">機型能力矩陣</button>
      <button class="tab-btn" data-tab="planner" data-i18n="tab_planner">安全規劃器</button>
    </nav>
    <div class="lang-switch" aria-label="Language">
      <button class="lang-btn active" data-lang="zh-TW">繁體中文</button>
      <button class="lang-btn" data-lang="zh-CN">简体中文</button>
      <button class="lang-btn" data-lang="en">English</button>
    </div>
  </div>
</header>

<main>
  <!-- TAB 1: FILM SIMULATOR -->
  <section id="tab-film" class="tab-panel active">
    <div class="film-layout">
      <div class="card">
        <div class="stage-toolbar">
          <div>
            <h2 class="section-title" id="active-recipe-title">Classic Chrome</h2>
            <p class="section-sub" id="active-recipe-desc" style="margin-bottom:0;"></p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <label class="btn btn-sm" style="cursor:pointer;">
              <span data-i18n="upload_photo">上傳照片</span>
              <input id="photo-input" type="file" accept="image/*" style="display:none;">
            </label>
            <button id="reset-chart-btn" class="btn btn-sm" data-i18n="reset_chart">內建測試圖</button>
          </div>
        </div>

        <div class="canvas-wrap" id="canvas-stage">
          <canvas id="film-canvas" width="900" height="600"></canvas>
          <div class="split-line" id="split-line"></div>
          <div class="split-handle" id="split-handle">⇄</div>
          <div class="canvas-badge badge-left" data-i18n="original">原圖 ORIGINAL</div>
          <div class="canvas-badge badge-right" id="badge-after">CLASSIC CHROME</div>
        </div>

        <div class="slider-row">
          <span class="muted" style="font-size:12px;" data-i18n="split_label">前後對比滑桿</span>
          <input id="split-range" type="range" min="0" max="100" value="50">
          <span class="slider-val" id="split-val">50%</span>
        </div>

        <div class="recipe-meta-grid" id="recipe-metrics"></div>

        <div class="export-bar">
          <p class="export-title" data-i18n="export_heading">一鍵匯出相機直出檔（跨世代格式）</p>
          <div class="export-btns">
            <a id="dl-cube17" class="btn btn-primary btn-sm" download>.cube (17³ · A7 IV / NLE)</a>
            <a id="dl-cube33" class="btn btn-sm" download>.cube (33³ · Pro LUT)</a>
            <a id="dl-a7look" class="btn btn-sm" download>.a7look (A7C II)</a>
            <a id="dl-recipelab" class="btn btn-sm" download>Recipe Lab .txt (A7R II)</a>
            <a id="dl-pmcabin" class="btn btn-sm" download>sonyalpha-film .bin (PMCA)</a>
          </div>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title" data-i18n="recipe_catalog">16 款富士 & 理光 GR 風格</h3>
        <p class="section-sub" data-i18n="recipe_hint">100% 本地瀏覽器即時演算，不會上傳您的相片。</p>
        <div class="filter-pills" id="brand-filters">
          <button class="pill active" data-brand="ALL" data-i18n="filter_all">全部 (16)</button>
          <button class="pill" data-brand="Fujifilm">Fujifilm (10)</button>
          <button class="pill" data-brand="Ricoh GR">Ricoh GR (6)</button>
        </div>
        <div class="recipe-list" id="recipe-list"></div>
      </div>
    </div>
  </section>

  <!-- TAB 2: MATRIX -->
  <section id="tab-matrix" class="tab-panel">
    <div class="card">
      <h2 class="section-title" data-i18n="matrix_title">Sony Alpha 7 跨世代能力矩陣</h2>
      <p class="section-sub" data-i18n="matrix_sub">點選任意機身查看精確韌體鎖定版本、上游適配器與防變磚恢復說明。</p>
      <div class="matrix-controls">
        <div class="filter-pills" id="matrix-filters" style="margin-bottom:0;">
          <button class="pill active" data-mfilter="all" data-i18n="mf_all">全部機型</button>
          <button class="pill" data-mfilter="opengate" data-i18n="mf_og">支援 OpenGate</button>
          <button class="pill" data-mfilter="jailbreak" data-i18n="mf_jb">支援解鎖/越獄</button>
          <button class="pill" data-mfilter="a7look" data-i18n="mf_a7look">原生 .a7look</button>
          <button class="pill" data-mfilter="pmca" data-i18n="mf_pmca">PMCA 套件 (Gen 2)</button>
        </div>
        <input id="matrix-search" class="search-input" type="search" placeholder="Search model / SoC...">
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th data-i18n="col_model">機型</th>
              <th data-i18n="col_soc">世代 / 處理器</th>
              <th data-i18n="col_og">OpenGate</th>
              <th data-i18n="col_jb">解鎖模式</th>
              <th data-i18n="col_film">膠片支援</th>
              <th data-i18n="col_fw">指定韌體</th>
            </tr>
          </thead>
          <tbody id="matrix-tbody"></tbody>
        </table>
      </div>
      <div id="camera-detail" class="camera-detail" style="display:none;"></div>
    </div>
  </section>

  <!-- TAB 3: SAFETY PLANNER -->
  <section id="tab-planner" class="tab-panel">
    <div class="card">
      <h2 class="section-title" data-i18n="planner_title">工作流與防變磚安全規劃器</h2>
      <p class="section-sub" data-i18n="planner_sub">純唯讀安全檢查：驗證韌體鎖定、日版中文字型風險，並產生精確 CLI 指令（絕不自動執行）。</p>
      <form id="planner-form" class="planner-form">
        <div class="field">
          <label for="plan-model" data-i18n="lbl_camera">相機機型</label>
          <select id="plan-model"></select>
        </div>
        <div class="field">
          <label for="plan-op" data-i18n="lbl_op">操作項目</label>
          <select id="plan-op">
            <option value="opengate">OpenGate (3:2 Video)</option>
            <option value="jailbreak">Jailbreak / Service-Mode / PMCA</option>
            <option value="film_native">Film Native (.a7look / User LUT)</option>
            <option value="film_pmca">Film PMCA (Recipe Lab / .bin)</option>
          </select>
        </div>
        <div class="field">
          <label for="plan-fw" data-i18n="lbl_fw">目前韌體版本 (如 6.02)</label>
          <input id="plan-fw" type="text" placeholder="e.g. 6.02 / 2.01 / 5.01">
        </div>
        <div class="field">
          <label for="plan-region" data-i18n="lbl_region">機身地區 (可選)</label>
          <select id="plan-region">
            <option value="">-- Any --</option>
            <option value="JP">JP (日本境內版)</option>
            <option value="HK">HK / TW</option>
            <option value="US">US / Global</option>
            <option value="CN">CN</option>
          </select>
        </div>
        <div class="field">
          <button type="submit" class="btn btn-primary" style="width:100%;justify-content:center;" data-i18n="run_plan">執行安全檢查</button>
        </div>
      </form>
      <div id="plan-result"></div>
    </div>
  </section>
</main>

<script>
const I18N = {
  "zh-TW": {
    tab_film: "膠片模擬器",
    tab_matrix: "機型能力矩陣",
    tab_planner: "安全規劃器",
    upload_photo: "上傳照片",
    reset_chart: "內建測試圖",
    original: "原圖 ORIGINAL",
    split_label: "前後對比滑桿",
    export_heading: "一鍵匯出相機直出檔（跨世代格式）",
    recipe_catalog: "16 款富士 & 理光 GR 風格",
    recipe_hint: "100% 本地瀏覽器即時演算，不會上傳您的相片。",
    filter_all: "全部 (16)",
    matrix_title: "Sony Alpha 7 跨世代能力矩陣",
    matrix_sub: "點選任意機身查看精確韌體鎖定版本、上游適配器與防變磚恢復說明。",
    mf_all: "全部機型",
    mf_og: "支援 OpenGate",
    mf_jb: "支援解鎖/越獄",
    mf_a7look: "原生 .a7look",
    mf_pmca: "PMCA 套件 (Gen 2)",
    col_model: "機型",
    col_soc: "世代 / 處理器",
    col_og: "OpenGate",
    col_jb: "解鎖模式",
    col_film: "膠片支援",
    col_fw: "指定韌體",
    planner_title: "工作流與防變磚安全規劃器",
    planner_sub: "純唯讀安全檢查：驗證韌體鎖定、日版中文字型風險，並產生精確 CLI 指令（絕不自動執行）。",
    lbl_camera: "相機機型",
    lbl_op: "操作項目",
    lbl_fw: "目前韌體版本 (如 6.02)",
    lbl_region: "機身地區 (可選)",
    run_plan: "執行安全檢查",
    pass_label: "通過安全閘門 · 允許執行",
    blocked_label: "已阻擋 · 防變磚安全保護",
    commands_title: "已驗證工作流指令",
    recovery_title: "恢復與備份指引",
    adapters_title: "鎖定上游適配器",
    open_in_planner: "在安全規劃器中開啟 →",
    copy_cmds: "複製指令",
    copied: "已複製！",
    supported: "支援",
    unsupported: "不支援",
    any_fw: "不限韌體",
  },
  "zh-CN": {
    tab_film: "胶片模拟器",
    tab_matrix: "机型能力矩阵",
    tab_planner: "安全规划器",
    upload_photo: "上传照片",
    reset_chart: "内置测试图",
    original: "原图 ORIGINAL",
    split_label: "前后对比滑杆",
    export_heading: "一键导出相机直出档（跨世代格式）",
    recipe_catalog: "16 款富士 & 理光 GR 风格",
    recipe_hint: "100% 本地浏览器实时演算，不会上传您的照片。",
    filter_all: "全部 (16)",
    matrix_title: "Sony Alpha 7 跨世代能力矩阵",
    matrix_sub: "点击任意机身查看精确固件锁定版本、上游适配器与防变砖恢复说明。",
    mf_all: "全部机型",
    mf_og: "支持 OpenGate",
    mf_jb: "支持解锁/越狱",
    mf_a7look: "原生 .a7look",
    mf_pmca: "PMCA 套件 (Gen 2)",
    col_model: "机型",
    col_soc: "世代 / 处理器",
    col_og: "OpenGate",
    col_jb: "解锁模式",
    col_film: "胶片支持",
    col_fw: "指定固件",
    planner_title: "工作流与防变砖安全规划器",
    planner_sub: "纯只读安全检查：验证固件锁定、日版中文字体风险，并生成精确 CLI 指令（绝不自动执行）。",
    lbl_camera: "相机机型",
    lbl_op: "操作项目",
    lbl_fw: "当前固件版本 (如 6.02)",
    lbl_region: "机身地区 (可选)",
    run_plan: "执行安全检查",
    pass_label: "通过安全闸门 · 允许执行",
    blocked_label: "已阻挡 · 防变砖安全保护",
    commands_title: "已验证工作流指令",
    recovery_title: "恢复与备份指引",
    adapters_title: "锁定上游适配器",
    open_in_planner: "在安全规划器中打开 →",
    copy_cmds: "复制指令",
    copied: "已复制！",
    supported: "支持",
    unsupported: "不支持",
    any_fw: "不限固件",
  },
  "en": {
    tab_film: "Film Simulator",
    tab_matrix: "Capability Matrix",
    tab_planner: "Safety Planner",
    upload_photo: "Upload Photo",
    reset_chart: "Studio Test Chart",
    original: "ORIGINAL",
    split_label: "Before / After Split",
    export_heading: "One-Click Cross-Generation Export",
    recipe_catalog: "16 Fujifilm & Ricoh GR Recipes",
    recipe_hint: "100% client-side processing — your photos never leave your browser.",
    filter_all: "All (16)",
    matrix_title: "Sony Alpha 7 Capability Matrix",
    matrix_sub: "Click any camera body to inspect exact firmware locks, pinned adapters, and recovery guides.",
    mf_all: "All Models",
    mf_og: "OpenGate",
    mf_jb: "Jailbreak",
    mf_a7look: "Native .a7look",
    mf_pmca: "PMCA (Gen 2)",
    col_model: "Camera",
    col_soc: "Gen / SoC",
    col_og: "OpenGate",
    col_jb: "Jailbreak Mode",
    col_film: "Film Backends",
    col_fw: "Required FW",
    planner_title: "Workflow & Anti-Brick Safety Planner",
    planner_sub: "Read-only preflight guard: validates firmware locks, JP font risks, and generates verified CLI commands.",
    lbl_camera: "Camera Model",
    lbl_op: "Operation",
    lbl_fw: "Current Firmware (e.g. 6.02)",
    lbl_region: "Body Region (optional)",
    run_plan: "Run Safety Check",
    pass_label: "SAFETY GATE PASSED · ALLOWED",
    blocked_label: "BLOCKED BY ANTI-BRICK GUARD",
    commands_title: "Verified Workflow Commands",
    recovery_title: "Recovery & Backup Note",
    adapters_title: "Pinned Upstream Adapters",
    open_in_planner: "Open in Safety Planner →",
    copy_cmds: "Copy Commands",
    copied: "Copied!",
    supported: "YES",
    unsupported: "NO",
    any_fw: "Any FW",
  }
};

let currentLang = "zh-TW";
let recipes = [];
let activeRecipe = null;
let brandFilter = "ALL";
let cameras = [];
let matrixFilter = "all";
let selectedCameraCode = null;
let splitPos = 0.5;

// Offscreen source image canvas (900x600)
const srcCanvas = document.createElement("canvas");
srcCanvas.width = 900;
srcCanvas.height = 600;
const srcCtx = srcCanvas.getContext("2d", { willReadFrequently: true });
let origImageData = null;
let simImageData = null;

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
}

function applyI18n() {
  document.documentElement.lang = currentLang;
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.getAttribute("data-i18n");
    if (k) el.textContent = t(k);
  });
  renderRecipeList();
  if (activeRecipe) updateActiveRecipeUI();
  renderMatrixTable();
  if (selectedCameraCode) showCameraDetail(selectedCameraCode);
}

// Exact port of a7ultra/film_engine.py color science
const KR = 0.2126, KG = 0.7152, KB = 0.0722;
function clamp(x, lo, hi) { return x < lo ? lo : (x > hi ? hi : x); }

function smoothSCurve(x, contrast) {
  x = clamp(x, 0, 1);
  if (Math.abs(contrast - 1.0) < 1e-6) return x;
  if (contrast > 1.0) {
    const k = (contrast - 1.0) * 6.0 + 1e-6;
    const lo = 1.0 / (1.0 + Math.exp(0.5 * k));
    const hi = 1.0 / (1.0 + Math.exp(-0.5 * k));
    const val = 1.0 / (1.0 + Math.exp(-k * (x - 0.5)));
    return clamp((val - lo) / (hi - lo), 0, 1);
  }
  const alpha = clamp(1.0 - contrast, 0, 0.85);
  return clamp(0.5 + (x - 0.5) * (1.0 - 0.55 * alpha), 0, 1);
}

function buildToneLUT(recipe) {
  const lut = new Float32Array(256);
  const roll = clamp(recipe.highlight_rolloff, 0, 0.5);
  const lift = clamp(recipe.shadow_lift, 0, 0.25);
  for (let i = 0; i < 256; i++) {
    let v = smoothSCurve(i / 255.0, recipe.contrast);
    if (roll > 0) v = v - roll * (v * v * v) * 0.45;
    if (lift > 0) v = lift + v * (1.0 - lift);
    lut[i] = clamp(v, 0, 1);
  }
  return lut;
}

function simulateRecipeImage(recipe) {
  if (!origImageData) return;
  const src = origImageData.data;
  const out = new ImageData(origImageData.width, origImageData.height);
  const dst = out.data;
  const lut = buildToneLUT(recipe);
  const m = recipe.matrix_3x3;
  const m00 = m[0][0], m01 = m[0][1], m02 = m[0][2];
  const m10 = m[1][0], m11 = m[1][1], m12 = m[1][2];
  const m20 = m[2][0], m21 = m[2][1], m22 = m[2][2];
  const mono = recipe.is_monochrome;
  const wr = 1.0 + 0.35 * recipe.warmth + 0.15 * recipe.tint;
  const wg = 1.0 + 0.05 * recipe.warmth - 0.25 * recipe.tint;
  const wb = 1.0 - 0.35 * recipe.warmth + 0.15 * recipe.tint;
  const sat = recipe.saturation;
  const st0 = recipe.shadow_tint[0], st1 = recipe.shadow_tint[1], st2 = recipe.shadow_tint[2];
  const ht0 = recipe.highlight_tint[0], ht1 = recipe.highlight_tint[1], ht2 = recipe.highlight_tint[2];

  for (let i = 0; i < src.length; i += 4) {
    const r0 = lut[src[i]];
    const g0 = lut[src[i + 1]];
    const b0 = lut[src[i + 2]];

    const rm = clamp(m00 * r0 + m01 * g0 + m02 * b0, 0, 1);
    const gm = clamp(m10 * r0 + m11 * g0 + m12 * b0, 0, 1);
    const bm = clamp(m20 * r0 + m21 * g0 + m22 * b0, 0, 1);

    if (mono) {
      const l = Math.round(clamp(KR * rm + KG * gm + KB * bm, 0, 1) * 255);
      dst[i] = l; dst[i + 1] = l; dst[i + 2] = l; dst[i + 3] = 255;
      continue;
    }

    const rw = rm * wr;
    const gw = gm * wg;
    const bw = bm * wb;
    const luma = KR * rw + KG * gw + KB * bw;
    const rs = luma + (rw - luma) * sat;
    const gs = luma + (gw - luma) * sat;
    const bs = luma + (bw - luma) * sat;
    const lc = clamp(luma, 0, 1);
    const sw = (1.0 - lc) * (1.0 - lc);
    const hw = lc * lc;

    dst[i]     = Math.round(clamp(rs + sw * st0 + hw * ht0, 0, 1) * 255);
    dst[i + 1] = Math.round(clamp(gs + sw * st1 + hw * ht1, 0, 1) * 255);
    dst[i + 2] = Math.round(clamp(bs + sw * st2 + hw * ht2, 0, 1) * 255);
    dst[i + 3] = 255;
  }
  simImageData = out;
  drawSplitCanvas();
}

function drawSplitCanvas() {
  const canvas = document.getElementById("film-canvas");
  const ctx = canvas.getContext("2d");
  if (!origImageData || !simImageData) return;
  const w = canvas.width, h = canvas.height;
  const splitX = Math.round(w * splitPos);

  const tmpOrig = document.createElement("canvas");
  tmpOrig.width = w; tmpOrig.height = h;
  tmpOrig.getContext("2d").putImageData(origImageData, 0, 0);

  const tmpSim = document.createElement("canvas");
  tmpSim.width = w; tmpSim.height = h;
  tmpSim.getContext("2d").putImageData(simImageData, 0, 0);

  ctx.clearRect(0, 0, w, h);
  ctx.drawImage(tmpSim, 0, 0);
  if (splitX > 0) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, splitX, h);
    ctx.clip();
    ctx.drawImage(tmpOrig, 0, 0);
    ctx.restore();
  }

  const pct = (splitPos * 100).toFixed(0);
  document.getElementById("split-line").style.left = pct + "%";
  document.getElementById("split-handle").style.left = pct + "%";
  document.getElementById("split-range").value = pct;
  document.getElementById("split-val").textContent = pct + "%";
}

function drawStudioTestChart() {
  const w = srcCanvas.width, h = srcCanvas.height;
  const ctx = srcCtx;

  // 1. Golden-hour sky-to-ocean backdrop
  const sky = ctx.createLinearGradient(0, 0, 0, h * 0.62);
  sky.addColorStop(0, "#102a5c");
  sky.addColorStop(0.45, "#2b6cb0");
  sky.addColorStop(0.78, "#ed8936");
  sky.addColorStop(1, "#fbd38d");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, w, h * 0.62);

  // Sun glow
  const sun = ctx.createRadialGradient(w * 0.72, h * 0.42, 10, w * 0.72, h * 0.42, 190);
  sun.addColorStop(0, "#fffdf5");
  sun.addColorStop(0.25, "rgba(255, 224, 150, 0.85)");
  sun.addColorStop(1, "rgba(255, 160, 80, 0)");
  ctx.fillStyle = sun;
  ctx.fillRect(0, 0, w, h * 0.62);

  // Distant mountain silhouettes & foliage
  ctx.fillStyle = "#1e3a4c";
  ctx.beginPath();
  ctx.moveTo(0, h * 0.56);
  ctx.lineTo(w * 0.22, h * 0.38);
  ctx.lineTo(w * 0.44, h * 0.52);
  ctx.lineTo(w * 0.68, h * 0.41);
  ctx.lineTo(w, h * 0.54);
  ctx.lineTo(w, h * 0.64);
  ctx.lineTo(0, h * 0.64);
  ctx.closePath();
  ctx.fill();

  // Foreground darkroom studio desk + warm street terracotta block
  const ground = ctx.createLinearGradient(0, h * 0.60, 0, h);
  ground.addColorStop(0, "#1b262c");
  ground.addColorStop(1, "#0d1014");
  ctx.fillStyle = ground;
  ctx.fillRect(0, h * 0.60, w, h * 0.40);

  // Lush foliage & street red/terracotta accents
  const accents = [
    { x: 95, y: 260, r: 62, c1: "#ff9e7d", c2: "#b83227" }, // Portrait / terracotta sphere
    { x: 240, y: 270, r: 54, c1: "#a7f3d0", c2: "#047857" }, // Foliage green sphere
    { x: 375, y: 270, r: 54, c1: "#93c5fd", c2: "#1d4ed8" }, // Cobalt sky sphere
  ];
  for (const a of accents) {
    const g = ctx.createRadialGradient(a.x - a.r * 0.3, a.y - a.r * 0.3, a.r * 0.1, a.x, a.y, a.r);
    g.addColorStop(0, "#ffffff");
    g.addColorStop(0.22, a.c1);
    g.addColorStop(1, a.c2);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
    ctx.fill();
  }

  // ColorChecker-inspired 12-patch + 6-step grayscale chart
  const patches = [
    "#735244", "#c29682", "#627a9d", "#576c43", "#8580b1", "#67bdaa",
    "#d67e2c", "#505ba6", "#c15a63", "#5e3c6c", "#9dbc40", "#e0a32e"
  ];
  const startX = 46, startY = 390, pw = 62, ph = 52, gap = 10;
  ctx.fillStyle = "rgba(10, 12, 16, 0.85)";
  ctx.fillRect(startX - 14, startY - 14, 6 * (pw + gap) + 18, 3 * (ph + gap) + 18);

  for (let i = 0; i < 12; i++) {
    const col = i % 6, row = Math.floor(i / 6);
    ctx.fillStyle = patches[i];
    ctx.fillRect(startX + col * (pw + gap), startY + row * (ph + gap), pw, ph);
  }
  const grays = ["#f5f5f5", "#c8c8c8", "#969696", "#646464", "#383838", "#141414"];
  for (let i = 0; i < 6; i++) {
    ctx.fillStyle = grays[i];
    ctx.fillRect(startX + i * (pw + gap), startY + 2 * (ph + gap), pw, ph);
  }

  // Portrait skin-tone & shadow-highlight ramp on the right
  const rampX = 520, rampY = 390, rampW = 330, rampH = 162;
  ctx.fillStyle = "rgba(10,12,16,0.82)";
  ctx.fillRect(rampX - 12, rampY - 14, rampW + 24, rampH + 28);

  const skinTones = ["#f6d7c3", "#e6b89c", "#c9926e", "#9e6948", "#6d442d", "#3d2417"];
  const sw = rampW / skinTones.length;
  skinTones.forEach((c, idx) => {
    ctx.fillStyle = c;
    ctx.fillRect(rampX + idx * sw, rampY, sw - 4, 72);
  });

  const lumaGrad = ctx.createLinearGradient(rampX, 0, rampX + rampW, 0);
  lumaGrad.addColorStop(0, "#050505");
  lumaGrad.addColorStop(0.5, "#808080");
  lumaGrad.addColorStop(1, "#ffffff");
  ctx.fillStyle = lumaGrad;
  ctx.fillRect(rampX, rampY + 86, rampW, 74);

  origImageData = srcCtx.getImageData(0, 0, w, h);
  if (activeRecipe) simulateRecipeImage(activeRecipe);
}

function loadUploadedImage(file) {
  const reader = new FileReader();
  reader.onload = ev => {
    const img = new Image();
    img.onload = () => {
      const w = srcCanvas.width, h = srcCanvas.height;
      srcCtx.fillStyle = "#07080a";
      srcCtx.fillRect(0, 0, w, h);
      const scale = Math.min(w / img.width, h / img.height);
      const dw = img.width * scale, dh = img.height * scale;
      srcCtx.drawImage(img, (w - dw) / 2, (h - dh) / 2, dw, dh);
      origImageData = srcCtx.getImageData(0, 0, w, h);
      if (activeRecipe) simulateRecipeImage(activeRecipe);
    };
    img.src = ev.target.result;
  };
  reader.readAsDataURL(file);
}

function recipeLabel(r) {
  return currentLang === "en" ? r.name : r.zh_name;
}
function recipeDesc(r) {
  return currentLang === "en" ? r.description : r.zh_description;
}

function updateActiveRecipeUI() {
  if (!activeRecipe) return;
  const r = activeRecipe;
  document.getElementById("active-recipe-title").textContent = `${recipeLabel(r)} · ${r.brand}`;
  document.getElementById("active-recipe-desc").textContent = recipeDesc(r);
  document.getElementById("badge-after").textContent = r.name.toUpperCase();

  const metrics = [
    ["Contrast", r.contrast.toFixed(2)],
    ["Saturation", r.is_monochrome ? "B&W" : r.saturation.toFixed(2)],
    ["Warmth / Tint", `${r.warmth >= 0 ? "+" : ""}${r.warmth.toFixed(2)} / ${r.tint >= 0 ? "+" : ""}${r.tint.toFixed(2)}`],
    ["Shadow Lift", r.shadow_lift.toFixed(3)],
    ["Highlight Rolloff", r.highlight_rolloff.toFixed(2)],
    ["PMCA Style", `${r.creative_style} (${r.wb_kelvin}K)`],
  ];
  document.getElementById("recipe-metrics").innerHTML = metrics.map(
    ([k, v]) => `<div class="metric-box"><div class="metric-k">${k}</div><div class="metric-v">${v}</div></div>`
  ).join("");

  const enc = encodeURIComponent(r.id);
  document.getElementById("dl-cube17").href = `/api/export?id=${enc}&format=cube17`;
  document.getElementById("dl-cube33").href = `/api/export?id=${enc}&format=cube33`;
  document.getElementById("dl-a7look").href = `/api/export?id=${enc}&format=a7look`;
  document.getElementById("dl-recipelab").href = `/api/export?id=${enc}&format=recipe-lab`;
  document.getElementById("dl-pmcabin").href = `/api/export?id=${enc}&format=pmca-bin`;
}

function renderRecipeList() {
  const container = document.getElementById("recipe-list");
  const filtered = brandFilter === "ALL" ? recipes : recipes.filter(r => r.brand === brandFilter);
  container.innerHTML = filtered.map(r => {
    const active = activeRecipe && activeRecipe.id === r.id ? "active" : "";
    const tagCls = r.brand === "Fujifilm" ? "tag-fuji" : "tag-ricoh";
    return `<button class="recipe-item ${active}" data-rid="${r.id}">
      <div class="recipe-item-top">
        <span class="recipe-name">${recipeLabel(r)}</span>
        <span class="tag ${tagCls}">${r.brand}</span>
      </div>
      <div class="recipe-desc">${recipeDesc(r)}</div>
    </button>`;
  }).join("");
  container.querySelectorAll(".recipe-item").forEach(btn => {
    btn.addEventListener("click", () => {
      const found = recipes.find(x => x.id === btn.dataset.rid);
      if (found) {
        activeRecipe = found;
        updateActiveRecipeUI();
        simulateRecipeImage(found);
        renderRecipeList();
      }
    });
  });
}

function renderMatrixTable() {
  const q = (document.getElementById("matrix-search").value || "").trim().toLowerCase();
  const tbody = document.getElementById("matrix-tbody");
  const filtered = cameras.filter(c => {
    if (matrixFilter === "opengate" && !c.opengate_supported) return false;
    if (matrixFilter === "jailbreak" && !c.jailbreak_supported) return false;
    if (matrixFilter === "a7look" && !(c.film_backends || []).includes("a7look")) return false;
    if (matrixFilter === "pmca" && !c.pmca_supported) return false;
    if (q) {
      const hay = `${c.model} ${c.marketing_name} ${c.soc} ${c.generation} ${c.film_summary}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  tbody.innerHTML = filtered.map(c => {
    const sel = selectedCameraCode === c.model ? "selected" : "";
    const ogBadge = c.opengate_supported
      ? `<span class="tag tag-ok">${t("supported")} · FW ${c.opengate_required_fw}</span>`
      : `<span class="tag">${t("unsupported")}</span>`;
    const fwParts = [];
    if (c.opengate_required_fw) fwParts.push(`OG ${c.opengate_required_fw}`);
    if (c.film_native_required_fw && c.film_native_required_fw !== c.opengate_required_fw) fwParts.push(`Film ${c.film_native_required_fw}`);
    const fwText = fwParts.length ? fwParts.join(" / ") : t("any_fw");
    return `<tr class="${sel}" data-model="${c.model}">
      <td><strong>${c.marketing_name}</strong><div class="mono muted" style="font-size:11px;">${c.model}</div></td>
      <td>${c.generation}<div class="muted" style="font-size:11px;">${c.soc}</div></td>
      <td>${ogBadge}</td>
      <td>${c.jailbreak_mode}</td>
      <td class="mono" style="font-size:12px;">${(c.film_backends || []).join(", ")}</td>
      <td class="mono">${fwText}</td>
    </tr>`;
  }).join("");

  tbody.querySelectorAll("tr").forEach(tr => {
    tr.addEventListener("click", () => {
      selectedCameraCode = tr.dataset.model;
      renderMatrixTable();
      showCameraDetail(selectedCameraCode);
    });
  });
}

function showCameraDetail(modelCode) {
  const c = cameras.find(x => x.model === modelCode);
  const box = document.getElementById("camera-detail");
  if (!c) { box.style.display = "none"; return; }
  box.style.display = "block";
  const adaptersHtml = (c.adapter_details || []).map(a =>
    `<li><span class="mono">${a.id}</span> (${a.repo}) <span class="tag">${a.license}</span>${a.required_fw ? ` <span class="tag tag-warn">FW ${a.required_fw}</span>` : ""}</li>`
  ).join("");
  box.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;">
      <div>
        <h3 style="margin:0;font-size:16px;">${c.marketing_name} <span class="mono muted">(${c.model})</span></h3>
        <div class="muted" style="font-size:12px;margin-top:3px;">${c.generation} · ${c.soc} · ${c.notes || ""}</div>
      </div>
      <button class="btn btn-primary btn-sm" id="jump-planner-btn">${t("open_in_planner")}</button>
    </div>
    <div class="detail-grid">
      <div class="detail-box">
        <h4>OpenGate & Jailbreak</h4>
        <p><strong>OpenGate:</strong> ${c.opengate_mode}${c.opengate_required_fw ? ` (FW ${c.opengate_required_fw})` : ""}</p>
        <p style="margin-top:6px;"><strong>Jailbreak:</strong> ${c.jailbreak_mode}</p>
        <p style="margin-top:6px;" class="mono muted">${(c.jailbreak_features || []).join(" · ")}</p>
      </div>
      <div class="detail-box">
        <h4>Film Backends</h4>
        <p>${c.film_summary}</p>
        <p style="margin-top:6px;" class="mono muted">${(c.film_backends || []).join(", ")}</p>
      </div>
      <div class="detail-box">
        <h4>${t("recovery_title")}</h4>
        <p>${c.recovery_note}</p>
      </div>
      <div class="detail-box">
        <h4>${t("adapters_title")}</h4>
        <ul>${adaptersHtml}</ul>
      </div>
    </div>`;

  document.getElementById("jump-planner-btn").addEventListener("click", () => {
    document.getElementById("plan-model").value = c.model;
    document.getElementById("plan-fw").value = c.opengate_required_fw || c.film_native_required_fw || "";
    switchTab("planner");
    runPlanner();
  });
}

async function runPlanner() {
  const model = document.getElementById("plan-model").value;
  const op = document.getElementById("plan-op").value;
  const fw = document.getElementById("plan-fw").value.trim();
  const region = document.getElementById("plan-region").value;
  const params = new URLSearchParams({ model, op });
  if (fw) params.set("fw", fw);
  if (region) params.set("region", region);

  const res = await fetch(`/api/plan?${params.toString()}`);
  const data = await res.json();
  const out = document.getElementById("plan-result");

  if (!res.ok) {
    out.innerHTML = `<div class="status-banner blocked"><strong>Error (${res.status}): ${data.error || "Invalid request"}</strong></div>`;
    return;
  }

  const s = data.safety;
  const bannerCls = data.allowed ? "pass" : "blocked";
  const bannerTxt = data.allowed ? t("pass_label") : t("blocked_label");
  const riskTag = `<span class="tag ${data.allowed ? "tag-ok" : "tag-err"}">RISK: ${(s.risk_level || "").toUpperCase()}</span>`;

  const msgs = [
    ...(s.checks || []).map(x => `<li class="msg-check">✓ ${x}</li>`),
    ...(s.warnings || []).map(x => `<li class="msg-warn">⚠ ${x}</li>`),
    ...(s.errors || []).map(x => `<li class="msg-err">✕ ${x}</li>`),
  ].join("");

  const cmdText = (data.commands || []).join("\n");
  const cmdsSection = data.allowed && cmdText
    ? `<div style="display:flex;align-items:center;justify-content:space-between;margin:12px 0 6px;">
         <strong style="font-size:13px;">${t("commands_title")}</strong>
         <button type="button" class="btn btn-sm" id="copy-cmds-btn">${t("copy_cmds")}</button>
       </div>
       <pre class="cmd-block" id="cmd-block"></pre>`
    : "";

  const adapterBadges = (data.adapter_details || []).map(
    a => `<span class="tag tag-blue">${a.id} (${a.license})</span>`
  ).join(" ");

  out.innerHTML = `
    <div class="status-banner ${bannerCls}">
      <div>
        <strong>${bannerTxt}</strong>
        <div class="muted" style="font-size:12px;margin-top:3px;">${data.marketing_name} (${data.model}) · op=${data.operation} · fw=${data.current_fw || "unspecified"}</div>
      </div>
      ${riskTag}
    </div>
    <ul class="msg-list">${msgs}</ul>
    ${cmdsSection}
    ${adapterBadges ? `<div style="margin-top:12px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;"><span class="muted" style="font-size:12px;">${t("adapters_title")}:</span> ${adapterBadges}</div>` : ""}
    <div class="detail-box" style="margin-top:14px;">
      <h4>${t("recovery_title")}</h4>
      <p>${data.recovery_note}</p>
    </div>`;

  if (data.allowed && cmdText) {
    document.getElementById("cmd-block").textContent = cmdText;
    document.getElementById("copy-cmds-btn").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(cmdText);
        document.getElementById("copy-cmds-btn").textContent = t("copied");
      } catch (_) {}
    });
  }
}

function switchTab(name) {
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.id === `tab-${name}`));
}

async function init() {
  // Tabs
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // Language switch
  document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      currentLang = btn.dataset.lang;
      document.querySelectorAll(".lang-btn").forEach(b => b.classList.toggle("active", b === btn));
      applyI18n();
    });
  });

  // Brand filter
  document.querySelectorAll("#brand-filters .pill").forEach(btn => {
    btn.addEventListener("click", () => {
      brandFilter = btn.dataset.brand;
      document.querySelectorAll("#brand-filters .pill").forEach(b => b.classList.toggle("active", b === btn));
      renderRecipeList();
    });
  });

  // Matrix filter & search
  document.querySelectorAll("#matrix-filters .pill").forEach(btn => {
    btn.addEventListener("click", () => {
      matrixFilter = btn.dataset.mfilter;
      document.querySelectorAll("#matrix-filters .pill").forEach(b => b.classList.toggle("active", b === btn));
      renderMatrixTable();
    });
  });
  document.getElementById("matrix-search").addEventListener("input", renderMatrixTable);

  // Split slider interactions (range + drag on canvas)
  const stage = document.getElementById("canvas-stage");
  let dragging = false;
  const updateFromClientX = (clientX) => {
    const rect = stage.getBoundingClientRect();
    splitPos = clamp((clientX - rect.left) / rect.width, 0, 1);
    drawSplitCanvas();
  };
  stage.addEventListener("pointerdown", e => { dragging = true; stage.setPointerCapture(e.pointerId); updateFromClientX(e.clientX); });
  stage.addEventListener("pointermove", e => { if (dragging) updateFromClientX(e.clientX); });
  stage.addEventListener("pointerup", () => { dragging = false; });
  document.getElementById("split-range").addEventListener("input", e => {
    splitPos = clamp(Number(e.target.value) / 100, 0, 1);
    drawSplitCanvas();
  });

  // Upload & reset
  document.getElementById("photo-input").addEventListener("change", e => {
    if (e.target.files && e.target.files[0]) loadUploadedImage(e.target.files[0]);
  });
  document.getElementById("reset-chart-btn").addEventListener("click", drawStudioTestChart);

  // Planner form
  document.getElementById("planner-form").addEventListener("submit", e => {
    e.preventDefault();
    runPlanner();
  });

  // Fetch data from API
  const [recRes, matRes] = await Promise.all([fetch("/api/recipes"), fetch("/api/matrix")]);
  const recJson = await recRes.json();
  const matJson = await matRes.json();

  recipes = recJson.recipes || [];
  cameras = matJson.cameras || [];

  const sel = document.getElementById("plan-model");
  sel.innerHTML = cameras.map(c => `<option value="${c.model}">${c.marketing_name} (${c.model})</option>`).join("");

  drawStudioTestChart();
  if (recipes.length > 0) {
    activeRecipe = recipes[0];
    updateActiveRecipeUI();
    simulateRecipeImage(activeRecipe);
  }
  applyI18n();
  runPlanner();
}

init();
</script>
</body>
</html>
""".replace("__VERSION__", __version__)


class StudioRequestHandler(BaseHTTPRequestHandler):
    """Read-only HTTP request handler for Sony A7 Ultra Web Studio."""

    server_version = f"SonyA7UltraStudio/{__version__}"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Suppress noisy stderr logs during unit tests unless explicitly enabled.
        if getattr(self.server, "verbose_logging", False):
            super().log_message(format, *args)

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: Any) -> None:
        raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self._send_bytes(
            status,
            raw,
            "application/json; charset=utf-8",
            {"Cache-Control": "no-store"},
        )

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message, "status": status})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query, keep_blank_values=False)

        if path in ("/", "/index.html"):
            self._send_bytes(
                HTTPStatus.OK,
                STUDIO_HTML.encode("utf-8"),
                "text/html; charset=utf-8",
                {"Cache-Control": "no-store"},
            )
            return

        if path == "/api/matrix":
            self._send_json(HTTPStatus.OK, _serialize_matrix())
            return

        if path == "/api/recipes":
            brand = qs.get("brand", [None])[0]
            if brand is not None:
                valid_brands = {r.brand.lower() for r in FILM_RECIPES.values()}
                if brand.strip().lower() not in valid_brands:
                    self._send_error_json(
                        HTTPStatus.BAD_REQUEST,
                        f"Unknown brand '{brand}'. Expected 'Fujifilm' or 'Ricoh GR'.",
                    )
                    return
            self._send_json(HTTPStatus.OK, _serialize_recipes(brand=brand))
            return

        if path == "/api/export":
            self._handle_export(qs)
            return

        if path == "/api/plan":
            self._handle_plan(qs)
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, f"Unknown endpoint: {path}")

    def _handle_export(self, qs: dict[str, list[str]]) -> None:
        recipe_id = (qs.get("id", [""])[0]).strip()
        fmt = (qs.get("format", [""])[0]).strip().lower()

        if not recipe_id:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST,
                "Missing required query parameter 'id'.",
            )
            return
        if not fmt or fmt not in VALID_EXPORT_FORMATS:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST,
                f"Invalid or missing 'format' parameter. Expected one of: {', '.join(VALID_EXPORT_FORMATS)}.",
            )
            return

        if recipe_id.lower() not in FILM_RECIPES:
            self._send_error_json(
                HTTPStatus.NOT_FOUND,
                f"Unknown film recipe id '{recipe_id}'.",
            )
            return

        data, content_type, filename = _export_recipe_bytes(recipe_id, fmt)
        self._send_bytes(
            HTTPStatus.OK,
            data,
            content_type,
            {
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )

    def _handle_plan(self, qs: dict[str, list[str]]) -> None:
        model_raw = (qs.get("model", [""])[0]).strip()
        op = (qs.get("op", qs.get("operation", [""]))[0]).strip().lower()
        fw = (qs.get("fw", [None])[0])
        if fw is not None:
            fw = fw.strip() or None
        region = (qs.get("region", [None])[0])
        if region is not None:
            region = region.strip().upper() or None

        if not model_raw:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST,
                "Missing required query parameter 'model'.",
            )
            return
        if not op or op not in VALID_OPERATIONS:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST,
                f"Invalid or missing 'op' parameter. Expected one of: {', '.join(VALID_OPERATIONS)}.",
            )
            return
        if region is not None and region not in VALID_REGIONS:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST,
                f"Invalid 'region' parameter '{region}'. Expected one of: {', '.join(VALID_REGIONS)}.",
            )
            return

        canonical = normalize_model(model_raw)
        if canonical not in CAMERA_REGISTRY:
            self._send_error_json(
                HTTPStatus.NOT_FOUND,
                f"Unknown Sony A7 camera model '{model_raw}'.",
            )
            return

        # Confirm camera exists cleanly via registry lookup
        get_camera(canonical)
        payload = _build_plan_payload(
            model=canonical,
            operation=op,
            fw=fw,
            region=region,
        )
        self._send_json(HTTPStatus.OK, payload)

    def do_POST(self) -> None:  # noqa: N802
        self._send_error_json(
            HTTPStatus.METHOD_NOT_ALLOWED,
            "Studio API is strictly read-only; only GET requests are permitted.",
        )


def create_studio_server(
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create a configured ``ThreadingHTTPServer`` for Sony A7 Ultra Web Studio.

    Defaults to ``127.0.0.1`` for local-only security. Passing ``port=0`` binds
    to an OS-assigned ephemeral port suitable for automated tests.
    """
    server = ThreadingHTTPServer((host, port), StudioRequestHandler)
    server.daemon_threads = True
    return server


def run_studio(
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = False,
) -> None:
    """Start the Sony A7 Ultra Web Studio server until interrupted (Ctrl+C)."""
    server = create_studio_server(host=host, port=port)
    server.verbose_logging = True  # type: ignore[attr-defined]
    bound_host, bound_port = server.server_address[:2]
    url = f"http://{bound_host}:{bound_port}/"
    print(f"Sony A7 Ultra Web Studio v{__version__} running at {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Sony A7 Ultra Web Studio...")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_studio()
