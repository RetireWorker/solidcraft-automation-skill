#!/usr/bin/env python3
"""Rebuild every example from scratch and compare it with its expected numbers.

    python3 scripts/verify.py [--only 03] [--keep] [--snapshot]

Each examples/<name>/build.json is a command script; expected.json holds the volume,
face count, bounding box, joint values, flat-pattern area and exported files that a
correct build produces. The script does not trust the build reply: it re-measures the
saved design and checks each number against the tolerance in expected.json.

Exit status is 1 when any check fails, so this doubles as a CI gate.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
import tempfile
from pathlib import Path

from common import cli_version, evaluate, execute_one, find_cli, fmt, run_cli, run_script

ROOT = Path(__file__).resolve().parent.parent


def poly_area(points: list[list[float]]) -> float:
    s = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i][0], points[i][1]
        x2, y2 = points[(i + 1) % n][0], points[(i + 1) % n][1]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def close(a: float, b: float, rel: float, abs_tol: float = 1e-6) -> bool:
    return abs(a - b) <= max(abs_tol, abs(b) * rel)


def check_bodies(problems: list[str], got: list[dict], want: list[dict], tol: float) -> None:
    by_name = {b.get("name"): b for b in got}
    for exp in want:
        name = exp["name"]
        body = by_name.get(name)
        if body is None:
            problems.append(f"body {name}: missing (got {sorted(by_name)})")
            continue
        vol = body.get("volume_mm3", 0.0)
        if not close(vol, exp["volume_mm3"], tol):
            problems.append(
                f"body {name}: volume {fmt(vol)} != {fmt(exp['volume_mm3'])} mm3"
            )
        if "faces" in exp and body.get("faces") != exp["faces"]:
            problems.append(f"body {name}: {body.get('faces')} faces != {exp['faces']}")
        if "bbox" in exp:
            lo = body.get("bbox", {}).get("min", [])
            hi = body.get("bbox", {}).get("max", [])
            for got_v, want_v in zip(lo, exp["bbox"]["min"]):
                if abs(got_v - want_v) > 0.05:
                    problems.append(f"body {name}: bbox min {fmt(got_v, 3)} != {want_v}")
                    break
            for got_v, want_v in zip(hi, exp["bbox"]["max"]):
                if abs(got_v - want_v) > 0.05:
                    problems.append(f"body {name}: bbox max {fmt(got_v, 3)} != {want_v}")
                    break
        if not body.get("closed", True):
            problems.append(f"body {name}: not closed")


def check_joints(problems: list[str], cli: str, design: Path, want: list[dict]) -> None:
    reply = execute_one(cli, "joint.list", {}, design_in=design)
    if not reply:
        problems.append("joint.list: no reply")
        return
    joints = {j.get("name"): j for j in reply.get("joints") or []}
    for exp in want:
        j = joints.get(exp["name"])
        if j is None:
            problems.append(f"joint {exp['name']}: missing")
            continue
        if "type" in exp and j.get("type") != exp["type"]:
            problems.append(f"joint {exp['name']}: type {j.get('type')} != {exp['type']}")
        got_vals = {v.get("name"): v for v in j.get("values") or []}
        for ev in exp.get("values", []):
            gv = got_vals.get(ev["name"])
            if gv is None:
                problems.append(f"joint {exp['name']}: value {ev['name']} missing")
                continue
            if not close(float(gv.get("value", math.nan)), ev["value"], 1e-6):
                problems.append(
                    f"joint {exp['name']}.{ev['name']}: {gv.get('value')} != {ev['value']} {ev.get('unit', '')}"
                )
    if reply.get("conflicts"):
        problems.append(f"joint conflicts: {reply['conflicts']}")


def check_sheet(problems: list[str], cli: str, design: Path, want: dict, cwd: Path) -> None:
    tmp = Path(tempfile.mkdtemp())
    try:
        script = tmp / "flat.json"
        script.write_text(
            json.dumps(
                {
                    "commands": [
                        {
                            "command": "sheet.flat_pattern",
                            "params": {"body": want["body"]},
                        }
                    ]
                }
            )
        )
        code, results, text = run_script(cli, script, design_in=design, cwd=cwd)
        if code != 0 or not isinstance(results, list) or not results:
            problems.append(f"sheet.flat_pattern failed: {text[:200]}")
            return
        fp = results[0]
        area = sum(poly_area(loop) for loop in fp.get("outline") or [])
        rel = want.get("tolerance", 0.01)
        if not close(area, want["flat_area_mm2"], rel):
            problems.append(
                f"flat area {fmt(area)} != {fmt(want['flat_area_mm2'])} mm2"
            )
        if "thickness_mm" in want and not close(
            fp.get("thickness", 0), want["thickness_mm"], 1e-6
        ):
            problems.append(f"sheet thickness {fp.get('thickness')} != {want['thickness_mm']}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def count_pdf_pages(path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page(?![s])", path.read_bytes()))


def check_files(problems: list[str], work: Path, want: list[dict]) -> None:
    for f in want:
        p = work / f["path"]
        if not p.exists():
            problems.append(f"file {f['path']}: not written")
            continue
        size = p.stat().st_size
        if size < f.get("min_bytes", 1):
            problems.append(f"file {f['path']}: {size} bytes < {f['min_bytes']}")
        if "pdf_pages" in f:
            pages = count_pdf_pages(p)
            if pages != f["pdf_pages"]:
                problems.append(f"file {f['path']}: {pages} pages != {f['pdf_pages']}")
        if "contains" in f:
            data = p.read_bytes()
            for needle in f["contains"]:
                if needle.encode() not in data:
                    problems.append(f"file {f['path']}: missing {needle!r}")


def check_part(
    cli: str, ex: Path, work: Path, name: str, want: dict, tol: float = 0.001
) -> list[str]:
    """Build one command script and compare its measurement with `want`."""
    problems: list[str] = []
    design = work / f"{name}.sc"
    code, results, text = run_script(
        cli,
        ex / f"{name}.json",
        save=design,
        cwd=work,
        extra=["--validation", "each_feature"],
    )
    if code != 0 or (isinstance(results, dict) and results.get("error")):
        err = results.get("error") if isinstance(results, dict) else None
        detail = (
            f"step {err.get('step')} ({err.get('command')}): {err.get('error')}"
            if err
            else (text[:300] or f"exit {code}")
        )
        return [f"{name}: build failed: {detail}"]
    measurement = evaluate(cli, design)
    if measurement is None:
        return [f"{name}: eval gave no measurement"]
    check_bodies(
        problems, measurement.get("bodies") or [], want.get("bodies") or [],
        want.get("tolerance", tol),
    )
    for s in measurement.get("sketches") or []:
        if s.get("dof"):
            problems.append(f"{name}: sketch {s.get('name')} dof {s['dof']} left")
    for f in measurement.get("timeline") or []:
        if f.get("error"):
            problems.append(f"{name}: feature {f.get('name')}: {f['error']}")
    return problems


def run_example(cli: str, ex: Path, snapshot: bool) -> list[str]:
    problems: list[str] = []
    expected = json.loads((ex / "expected.json").read_text())
    work = Path(tempfile.mkdtemp(prefix=f"sc-{ex.name}-"))
    design = work / "out.sc"
    if "parts" in expected:
        try:
            tol = expected.get("tolerance", 0.001)
            for name, want in expected["parts"].items():
                problems.extend(check_part(cli, ex, work, name, want, tol))
        finally:
            shutil.rmtree(work, ignore_errors=True)
        return problems
    try:
        code, results, text = run_script(
            cli,
            ex / "build.json",
            save=design,
            cwd=work,
            extra=["--validation", "each_feature"],
        )
        if code != 0 or (isinstance(results, dict) and results.get("error")):
            err = results.get("error") if isinstance(results, dict) else None
            detail = (
                f"step {err.get('step')} ({err.get('command')}): {err.get('error')}"
                if err
                else (text[:300] or f"exit {code}")
            )
            return [f"build failed: {detail}"]

        measurement = evaluate(cli, design)
        if measurement is None:
            return ["eval: no measurement"]
        tol = expected.get("tolerance", 0.002)
        check_bodies(problems, measurement.get("bodies") or [], expected.get("bodies") or [], tol)

        for s in measurement.get("sketches") or []:
            if s.get("dof"):
                problems.append(f"sketch {s.get('name')}: dof {s['dof']} left")
        for f in measurement.get("timeline") or []:
            if f.get("error"):
                problems.append(f"feature {f.get('name')}: {f['error']}")

        if expected.get("joints"):
            check_joints(problems, cli, design, expected["joints"])
        if expected.get("sheet"):
            check_sheet(problems, cli, design, expected["sheet"], work)
        if expected.get("files"):
            check_files(problems, work, expected["files"])
        if snapshot and (measurement.get("bodies") or []):
            png = ROOT / "docs" / "evidence" / f"{ex.name}.png"
            png.parent.mkdir(parents=True, exist_ok=True)
            run_cli([cli, "snapshot", str(design), "--out", str(png), "--view", "iso",
                     "--width", "960", "--height", "640"], timeout=180)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default=None, help="run examples whose folder name contains this")
    ap.add_argument("--snapshot", action="store_true", help="write docs/evidence/<example>.png")
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    cli = find_cli()
    print(f"# {cli_version(cli)}")
    examples = sorted(p for p in (ROOT / "examples").iterdir() if (p / "expected.json").exists())
    if args.only:
        examples = [p for p in examples if args.only in p.name]
    if not examples:
        print("FAIL no examples found")
        return 1

    failures = 0
    for ex in examples:
        problems = run_example(cli, ex, args.snapshot)
        if problems:
            failures += 1
            print(f"FAIL {ex.name}")
            for p in problems:
                print(f"     {p}")
        else:
            print(f"PASS {ex.name}")
    print(f"{len(examples) - failures}/{len(examples)} examples pass")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
