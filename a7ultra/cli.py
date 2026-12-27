"""Unified command-line interface for Sony A7 Ultra.

Zero external dependencies — Python 3 standard library only.
Invoke via ``python3 -m a7ultra <command> ...`` or ``a7ultra.cli.main([...])``.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import Sequence

from a7ultra import __version__
from a7ultra.adapters import build_workflow_plan, fetch_adapter, list_adapters
from a7ultra.film_engine import (
    compile_all_presets,
    export_a7look,
    export_cube,
    export_recipe_lab_v3,
    export_sonyalpha_film_bin,
)
from a7ultra.film_recipes import get_recipe, list_recipes
from a7ultra.registry import (
    UPSTREAM_ADAPTERS,
    CameraProfile,
    get_camera,
    list_cameras,
)
from a7ultra.safety import (
    SafetyReport,
    check_jp_font_warning,
    check_pmca_apk,
)


def _format_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render an aligned plain-text table."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if len(cell) > widths[i]:
                widths[i] = len(cell)

    def _fmt_row(cols: Sequence[str]) -> str:
        return " | ".join(col.ljust(widths[i]) for i, col in enumerate(cols))

    sep = "-+-".join("-" * w for w in widths)
    lines = [_fmt_row(headers), sep]
    lines.extend(_fmt_row(row) for row in rows)
    return "\n".join(lines)


def _required_fw_summary(cam: CameraProfile) -> str:
    parts: list[str] = []
    if cam.opengate_required_fw:
        parts.append(f"OG:{cam.opengate_required_fw}")
    if cam.film_native_required_fw and cam.film_native_required_fw != cam.opengate_required_fw:
        parts.append(f"Film:{cam.film_native_required_fw}")
    if cam.jailbreak_required_fw:
        parts.append(f"JB:{cam.jailbreak_required_fw}")
    if not parts:
        return "Any (Service)"
    return ", ".join(parts) + " / Any (Service)"


def _print_safety_report(report: SafetyReport, extra_warnings: Sequence[str] = ()) -> None:
    status = "PASS" if report.ok else "BLOCKED"
    print(f"Safety Gate : {status} (risk: {report.risk_level})")
    for chk in report.checks:
        print(f"  [check]   {chk}")
    for warn in list(report.warnings) + list(extra_warnings):
        print(f"  [warning] {warn}")
    for err in report.errors:
        print(f"  [error]   {err}")


def _cmd_matrix(args: argparse.Namespace) -> int:
    cameras = list_cameras()
    if args.json:
        payload = [asdict(cam) for cam in cameras]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    headers = (
        "Model",
        "Code",
        "Gen / SoC",
        "OpenGate",
        "Jailbreak",
        "Fuji/Ricoh Film Backend",
        "Required FW",
    )
    rows: list[tuple[str, ...]] = []
    for cam in cameras:
        og_label = f"YES ({cam.opengate_mode})" if cam.opengate_supported else "NO"
        jb_label = f"YES ({cam.jailbreak_mode})" if cam.jailbreak_supported else "NO"
        film_label = ", ".join(cam.film_backends) if cam.film_backends else cam.film_summary
        rows.append(
            (
                cam.marketing_name,
                cam.model,
                f"{cam.generation} / {cam.soc}",
                og_label,
                jb_label,
                film_label,
                _required_fw_summary(cam),
            )
        )

    print(f"Sony A7 Ultra v{__version__} — Supported A7 Capability Matrix ({len(cameras)} models)")
    print()
    print(_format_table(headers, rows))
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    try:
        cam = get_camera(args.model)
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"=== {cam.marketing_name} ({cam.model}) ===")
    print(f"Generation / SoC : {cam.generation} / {cam.soc}")
    print(f"Aliases          : {', '.join(cam.aliases)}")
    print(
        f"OpenGate         : {'Supported' if cam.opengate_supported else 'Not Supported'} "
        f"— {cam.opengate_mode}"
        + (f" (Required FW: {cam.opengate_required_fw})" if cam.opengate_required_fw else "")
    )
    print(
        f"Jailbreak / PMCA : {'Supported' if cam.jailbreak_supported else 'Not Supported'} "
        f"— {cam.jailbreak_mode}"
        + (" [PMCA APK Capable]" if cam.pmca_supported else " [No PMCA]")
    )
    if cam.jailbreak_features:
        print(f"Unlocked Features: {', '.join(cam.jailbreak_features)}")
    print(f"Film Backends    : {', '.join(cam.film_backends)}")
    print(f"Film Summary     : {cam.film_summary}")
    if cam.jp_font_restore_needed:
        print("JP Font Note     : JP-region bodies require `pmca-console fonts --restore` before switching to Chinese.")

    print("\nPinned Upstream Adapters:")
    for aid in cam.adapters:
        adapter = UPSTREAM_ADAPTERS.get(aid)
        if adapter:
            sha_short = adapter.commit_sha[:12] if len(adapter.commit_sha) > 12 else adapter.commit_sha
            fw_str = f" | FW {adapter.required_fw}" if adapter.required_fw else ""
            print(
                f"  - {adapter.id} ({adapter.repo} @ {sha_short}) "
                f"[{adapter.license}]{fw_str} — {adapter.description}"
            )
        else:
            print(f"  - {aid}")

    print("\nRecovery Guide:")
    print(f"  {cam.recovery_note}")
    if cam.notes:
        print(f"\nNotes:\n  {cam.notes}")
    return 0


def _cmd_opengate(args: argparse.Namespace) -> int:
    plan = build_workflow_plan(
        model=args.model,
        operation="opengate",
        current_fw=args.fw,
        dry_run=args.dry_run,
    )
    safety: SafetyReport = plan["safety"]

    print(
        f"=== OpenGate Workflow Plan: {plan.get('marketing_name', plan['model'])} "
        f"({plan['model']}) ==="
    )
    print(f"Mode        : {'DRY-RUN' if args.dry_run else 'LIVE-PLAN'}")
    print(f"Reported FW : {args.fw or '(not provided)'}")
    _print_safety_report(safety)

    if not plan["allowed"]:
        print("\nWorkflow BLOCKED by safety gate. Resolve the errors above before proceeding.")
        return 1

    print("\nPinned Adapters:")
    for aid in plan["adapters"]:
        adapter = UPSTREAM_ADAPTERS.get(aid)
        if adapter:
            print(f"  - {adapter.id} ({adapter.repo}, {adapter.license}, SHA {adapter.commit_sha[:12]})")
        else:
            print(f"  - {aid}")

    print("\nVerified Workflow Steps:")
    for idx, cmd in enumerate(plan["commands"], start=1):
        print(f"  {idx}. {cmd}")

    print(f"\nRecovery Note:\n  {plan['recovery_note']}")
    return 0


def _cmd_jailbreak(args: argparse.Namespace) -> int:
    plan = build_workflow_plan(
        model=args.model,
        operation="jailbreak",
        current_fw=args.fw,
        dry_run=args.dry_run,
    )
    safety: SafetyReport = plan["safety"]
    jp_warnings = check_jp_font_warning(args.model, args.region)

    print(
        f"=== Jailbreak / PMCA Workflow Plan: {plan.get('marketing_name', plan['model'])} "
        f"({plan['model']}) ==="
    )
    print(f"Mode        : {'DRY-RUN' if args.dry_run else 'LIVE-PLAN'}")
    print(f"Reported FW : {args.fw or '(any)'}")
    print(f"Region      : {args.region or '(unspecified)'}")
    _print_safety_report(safety, extra_warnings=jp_warnings)

    if not plan["allowed"]:
        print("\nWorkflow BLOCKED by safety gate. Resolve the errors above before proceeding.")
        return 1

    print("\nPinned Adapters:")
    for aid in plan["adapters"]:
        adapter = UPSTREAM_ADAPTERS.get(aid)
        if adapter:
            print(f"  - {adapter.id} ({adapter.repo}, {adapter.license}, SHA {adapter.commit_sha[:12]})")
        else:
            print(f"  - {aid}")

    print("\nVerified Workflow Steps:")
    for idx, cmd in enumerate(plan["commands"], start=1):
        print(f"  {idx}. {cmd}")

    print(f"\nRecovery Note:\n  {plan['recovery_note']}")
    return 0


def _cmd_film_list(args: argparse.Namespace) -> int:
    recipes = list_recipes(brand=args.brand)
    if not recipes:
        print(f"No recipes found for brand '{args.brand}'.", file=sys.stderr)
        return 1

    headers = ("ID", "Brand", "Name (EN)", "名稱 (繁體中文)", "Category")
    rows = [
        (r.id, r.brand, r.name, r.zh_name, r.category)
        for r in recipes
    ]
    title = f"Sony A7 Ultra Film Recipes ({len(recipes)} total)"
    if args.brand:
        title += f" — Brand: {args.brand}"
    print(title)
    print()
    print(_format_table(headers, rows))
    return 0


def _cmd_film_export(args: argparse.Namespace) -> int:
    try:
        recipe = get_recipe(args.recipe_id)
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    fmt = args.format
    written: list[tuple[str, str]] = []

    if fmt in ("cube17", "all"):
        p = export_cube(recipe, str(out_dir / f"{recipe.id}_17.cube"), size=17)
        written.append(("cube17", p))
    if fmt in ("cube33", "all"):
        p = export_cube(recipe, str(out_dir / f"{recipe.id}_33.cube"), size=33)
        written.append(("cube33", p))
    if fmt in ("a7look", "all"):
        p = export_a7look(recipe, str(out_dir / f"{recipe.id}.a7look"))
        written.append(("a7look", p))
    if fmt in ("recipe-lab", "all"):
        p = export_recipe_lab_v3(recipe, str(out_dir / f"{recipe.id}.txt"))
        written.append(("recipe-lab", p))
    if fmt in ("pmca-bin", "all"):
        p = export_sonyalpha_film_bin(recipe, str(out_dir / f"{recipe.id}.bin"))
        written.append(("pmca-bin", p))

    print(f"Exported {recipe.brand} {recipe.name} ({recipe.zh_name}):")
    for label, path in written:
        print(f"  [{label}] {path}")
    return 0


def _cmd_film_compile_all(args: argparse.Namespace) -> int:
    manifest = compile_all_presets(output_dir=args.out)
    print(
        f"Compiled {manifest['recipe_count']} film recipes into '{args.out}' "
        f"(manifest: {Path(args.out) / 'manifest.json'})."
    )
    return 0


def _cmd_safety_check_apk(args: argparse.Namespace) -> int:
    report = check_pmca_apk(args.apk_path)
    print(f"=== PMCA APK Preflight Check: {args.apk_path} ===")
    _print_safety_report(report)
    return 0 if report.ok else 1


def _cmd_adapter_list(_args: argparse.Namespace) -> int:
    adapters = list_adapters()
    headers = ("ID", "Repository", "License", "Category", "Req FW", "Pinned SHA")
    rows = [
        (
            a.id,
            a.repo,
            a.license,
            a.category,
            a.required_fw or "Any",
            a.commit_sha[:12] if len(a.commit_sha) > 12 else a.commit_sha,
        )
        for a in adapters
    ]
    print(f"Sony A7 Ultra Pinned Upstream Adapters ({len(adapters)} total)")
    print("Note: External adapters retain their respective upstream licenses (MIT/GPL-3.0/Apache-2.0/PolyForm-NC).")
    print()
    print(_format_table(headers, rows))
    return 0


def _cmd_adapter_fetch(args: argparse.Namespace) -> int:
    try:
        result = fetch_adapter(
            adapter_id=args.adapter_id,
            dest_root=args.dest,
            dry_run=args.dry_run,
        )
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover - runtime git failure
        print(f"Adapter fetch failed: {exc}", file=sys.stderr)
        return 1

    print(f"Adapter   : {result['adapter_id']} ({result['name']})")
    print(f"Repo      : {result['repo']} ({result['url']})")
    print(f"Commit    : {result['commit_sha']}")
    print(f"License   : {result['license']} (Upstream license terms apply)")
    print(f"Dest      : {result['dest_path']}")
    print(f"Status    : {result['status']}")
    print("Commands  :")
    for cmd in result["commands"]:
        print(f"  $ {cmd}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="a7ultra",
        description=(
            "Sony A7 Ultra — Unified Cross-Generation Toolkit "
            "(OpenGate · Jailbreak/PMCA · Fujifilm & Ricoh GR Film Engine)"
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # matrix
    p_matrix = subparsers.add_parser(
        "matrix",
        help="Show full capability matrix across all 8 Sony A7 models.",
    )
    p_matrix.add_argument("--json", action="store_true", help="Output matrix as JSON.")
    p_matrix.set_defaults(func=_cmd_matrix)

    # inspect
    p_inspect = subparsers.add_parser(
        "inspect",
        help="Inspect detailed profile, adapters, and recovery guide for a camera.",
    )
    p_inspect.add_argument("model", help="Camera model or alias (e.g. a7iv, a7cii, a7r2, ILCE-7M4).")
    p_inspect.set_defaults(func=_cmd_inspect)

    # opengate
    p_og = subparsers.add_parser(
        "opengate",
        help="Run safety gate and print verified OpenGate workflow plan.",
    )
    p_og.add_argument("model", help="Camera model or alias (e.g. a7iv, a7cii, a7siii).")
    p_og.add_argument("--fw", default=None, help="Current camera firmware version (e.g. 6.02).")
    p_og.add_argument("--dry-run", action="store_true", help="Print plan without executing.")
    p_og.set_defaults(func=_cmd_opengate)

    # jailbreak
    p_jb = subparsers.add_parser(
        "jailbreak",
        help="Run safety gate (including JP font check) and print Jailbreak/PMCA workflow plan.",
    )
    p_jb.add_argument("model", help="Camera model or alias (e.g. a7r2, a7m3, a7cii).")
    p_jb.add_argument("--fw", default=None, help="Current camera firmware version.")
    p_jb.add_argument(
        "--region",
        choices=["JP", "US", "HK", "CN"],
        default=None,
        help="Camera market region (triggers CN font restore warning on JP bodies).",
    )
    p_jb.add_argument("--dry-run", action="store_true", help="Print plan without executing.")
    p_jb.set_defaults(func=_cmd_jailbreak)

    # film
    p_film = subparsers.add_parser(
        "film",
        help="List, export, or compile Fujifilm & Ricoh GR film recipes.",
    )
    film_sub = p_film.add_subparsers(dest="film_command", required=True)

    p_film_list = film_sub.add_parser("list", help="List available film recipes.")
    p_film_list.add_argument(
        "--brand",
        choices=["Fujifilm", "Ricoh GR"],
        default=None,
        help="Filter recipes by brand.",
    )
    p_film_list.set_defaults(func=_cmd_film_list)

    p_film_export = film_sub.add_parser("export", help="Export a single film recipe.")
    p_film_export.add_argument("recipe_id", help="Recipe ID (e.g. fuji-classic-chrome).")
    p_film_export.add_argument(
        "--format",
        required=True,
        choices=["cube17", "cube33", "a7look", "recipe-lab", "pmca-bin", "all"],
        help="Target output format.",
    )
    p_film_export.add_argument("--out", required=True, help="Output directory.")
    p_film_export.set_defaults(func=_cmd_film_export)

    p_film_compile = film_sub.add_parser(
        "compile-all",
        help="Compile all 16 recipes across all formats with manifest.json.",
    )
    p_film_compile.add_argument("--out", default="presets", help="Output directory (default: presets).")
    p_film_compile.set_defaults(func=_cmd_film_compile_all)

    # safety
    p_safety = subparsers.add_parser(
        "safety",
        help="Anti-brick preflight safety checks.",
    )
    safety_sub = p_safety.add_subparsers(dest="safety_command", required=True)

    p_check_apk = safety_sub.add_parser(
        "check-apk",
        help="Inspect a PMCA APK for ScalarALauncher XML-icon bootloop risk.",
    )
    p_check_apk.add_argument("apk_path", help="Path to the .apk file.")
    p_check_apk.set_defaults(func=_cmd_safety_check_apk)

    # adapter
    p_adapter = subparsers.add_parser(
        "adapter",
        help="List or fetch pinned upstream adapters with license notices.",
    )
    adapter_sub = p_adapter.add_subparsers(dest="adapter_command", required=True)

    p_adapter_list = adapter_sub.add_parser("list", help="List pinned upstream adapters.")
    p_adapter_list.set_defaults(func=_cmd_adapter_list)

    p_adapter_fetch = adapter_sub.add_parser("fetch", help="Fetch a pinned upstream adapter.")
    p_adapter_fetch.add_argument("adapter_id", help="Adapter ID from `adapter list`.")
    p_adapter_fetch.add_argument(
        "--dest",
        default=".a7ultra_cache",
        help="Destination cache directory (default: .a7ultra_cache).",
    )
    p_adapter_fetch.add_argument(
        "--dry-run",
        action="store_true",
        help="Show exact git commands and license notice without cloning.",
    )
    p_adapter_fetch.set_defaults(func=_cmd_adapter_fetch)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
