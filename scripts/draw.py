#!/usr/bin/env python3
"""Create or complete a drawing sheet for a design, headless.

    python3 scripts/draw.py design.sc --create --template iso-a3-part \
        --formats pdf,svg --dimensions --save design.sc

Without --create it opens the design's first drawing, brings each base view's model
dimensions in (`drawing.dimension.from_model`) and exports the sheets.

Why this script exists: a view's id is 13 random characters known only after
`drawing.create` or `drawing.open`, so annotation cannot be written into one static
command script. This reads the ids from the reply and builds the second script.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from common import evaluate, find_cli, run_script


def run(cli: str, commands: list[dict], design: Path, save: Path | None, cwd: Path) -> list:
    with tempfile.TemporaryDirectory() as td:
        script = Path(td) / "step.json"
        script.write_text(json.dumps({"commands": commands}))
        code, results, text = run_script(cli, script, design_in=design, save=save, cwd=cwd)
    if code != 0 or (isinstance(results, dict) and results.get("error")):
        err = results.get("error") if isinstance(results, dict) else None
        detail = (
            f"step {err.get('step')} ({err.get('command')}): {err.get('error')}"
            if err
            else (text[:400] or f"exit {code}")
        )
        raise SystemExit(f"FAIL {detail}")
    return results if isinstance(results, list) else []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("design", type=Path)
    ap.add_argument("--create", action="store_true", help="create a drawing first")
    ap.add_argument("--name", default=None, help="drawing name for --create")
    ap.add_argument("--template", default="iso-a3-part")
    ap.add_argument("--dimensions", action="store_true", help="bring model dimensions into each base view")
    ap.add_argument("--formats", default="pdf", help="comma list: pdf,svg,dxf,png")
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--save", type=Path, default=None, help="design file to write back (default: in place)")
    args = ap.parse_args()

    cli = find_cli()
    design = args.design.resolve()
    out_dir = (args.out_dir or design.parent).resolve()
    save = (args.save or design).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    existing = run(cli, [{"command": "drawing.list", "params": {}}], design, None, out_dir)
    existing = (existing[0].get("drawings") if existing and isinstance(existing[0], dict) else []) or []
    wanted = args.name or design.stem

    if args.create and not any(d.get("name") == wanted for d in existing):
        run(
            cli,
            [
                {
                    "command": "drawing.create",
                    "params": {
                        "name": wanted,
                        "template": args.template,
                        "standard_views": True,
                    },
                },
                {"command": "file.save", "params": {"path": str(save)}},
            ],
            design,
            None,
            out_dir,
        )
        design = save

    listing = run(cli, [{"command": "drawing.list", "params": {}}], design, None, out_dir)
    drawings = (listing[0].get("drawings") if listing and isinstance(listing[0], dict) else []) or []
    if not drawings:
        raise SystemExit("FAIL no drawing in the design (run with --create)")
    drawing_ref = drawings[0]["id"]

    opened = run(
        cli,
        [
            {"command": "drawing.open", "params": {"drawing": drawing_ref}},
            {"command": "drawing.inspect", "params": {}},
        ],
        design,
        None,
        out_dir,
    )
    drawing = next((r for r in opened if isinstance(r, dict) and "sheets" in r), None)
    if not drawing:
        raise SystemExit("FAIL no drawing in the design (run with --create)")
    sheets = drawing.get("sheets") or []
    views = [v for s in sheets for v in (s.get("views") or [])]
    print(f"drawing {drawing.get('name')}: {len(sheets)} sheet(s), {len(views)} view(s)")

    commands: list[dict] = [{"command": "drawing.open", "params": {"drawing": drawing_ref}}]
    if args.dimensions:
        for v in views:
            if v.get("kind") == "base":
                commands.append(
                    {"command": "drawing.dimension.from_model", "params": {"view": v["id"]}}
                )
    stem = design.stem
    for fmt in [f.strip() for f in args.formats.split(",") if f.strip()]:
        params = {"format": fmt, "path": str(out_dir / f"{stem}.{fmt}")}
        if fmt != "pdf":
            params["sheet"] = sheets[0]["name"]
        commands.append({"command": "drawing.export", "params": params})
    commands.append({"command": "drawing.check", "params": {}})
    commands.append({"command": "file.save", "params": {"path": str(save)}})

    results = run(cli, commands, design, None, out_dir)
    dims = sum(len(r.get("added") or []) for r in results if isinstance(r, dict) and "added" in r)
    check = next((r for r in results if isinstance(r, dict) and "findings" in r), None)
    print(f"dimensions added: {dims}")
    for fmt in [f.strip() for f in args.formats.split(",") if f.strip()]:
        p = out_dir / f"{stem}.{fmt}"
        print(f"{'ok  ' if p.exists() else 'MISS'} {p} {p.stat().st_size if p.exists() else 0} bytes")
    if check is not None:
        findings = check.get("findings") or []
        (out_dir / f"{stem}.check.json").write_text(json.dumps(check, indent=1))
        kinds: dict[str, int] = {}
        for f in findings:
            kinds[f.get("kind", "?")] = kinds.get(f.get("kind", "?"), 0) + 1
        print(f"drawing.check: {len(findings)} finding(s) {kinds} -> {stem}.check.json")
        for f in findings[:8]:
            print(f"  - {f.get('kind')}: {f.get('why')}")
        if len(findings) > 8:
            print(f"  ... {len(findings) - 8} more in the file")
    return 0


if __name__ == "__main__":
    sys.exit(main())
