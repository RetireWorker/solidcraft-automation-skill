#!/usr/bin/env python3
"""Build a SolidCraft design from a command script and report what it actually made.

    python3 scripts/run.py build.json [--in design.sc] [--save out.sc] [--strict]

Prints one line per problem, then the end state:

    FAIL step 4 (solid.shell): <error>
    WARN Corners: Boolean retry: ...
    SKETCH Port: dof 2 (solved)      # a sketch with dof left can move on a parameter change
    BODY Body1: 59062.50 mm3, 15 faces, closed, bbox ...
    OK 1 body, 4 features, 0 sketch dof, 0 warnings

Exit status: 1 when a step failed, or with --strict when a sketch has dof left or a
feature carries a warning. A step that "succeeded" but changed nothing is not caught
here: compare BODY volumes with the numbers you computed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import cli_version, evaluate, find_cli, fmt, run_script


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", type=Path)
    ap.add_argument("--in", dest="design_in", type=Path, default=None)
    ap.add_argument("--save", type=Path, default=None)
    ap.add_argument("--strict", action="store_true", help="fail on sketch dof or feature warnings")
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    cli = find_cli()
    print(f"# {cli_version(cli)}  script={args.script}")

    code, results, text = run_script(
        cli,
        args.script,
        design_in=args.design_in,
        save=args.save,
        timeout=args.timeout,
    )

    failed = None
    step_results = results
    if isinstance(results, dict) and "error" in results:
        failed = results["error"]
        step_results = results.get("results") or []
    if code != 0 and failed is None:
        print(f"FAIL run: {text or 'exit ' + str(code)}")
        return 1
    if failed:
        print(f"FAIL step {failed.get('step')} ({failed.get('command')}): {failed.get('error')}")

    target = args.save or args.design_in or args.script
    measurement = evaluate(cli, target, timeout=args.timeout)
    if measurement is None:
        print("FAIL eval: the design could not be measured")
        return 1

    warnings = 0
    features = 0
    for f in measurement.get("timeline") or []:
        features += 1
        if f.get("error"):
            print(f"FAIL feature {f.get('name')}: {f['error']}")
        if f.get("warning"):
            warnings += 1
            print(f"WARN {f.get('name')}: {f['warning']}")

    dof_total = 0
    for s in measurement.get("sketches") or []:
        dof = s.get("dof") or 0
        dof_total += dof
        if dof:
            print(f"SKETCH {s.get('name')}: dof {dof} ({s.get('status')})")

    bodies = measurement.get("bodies") or []
    for b in bodies:
        bbox = b.get("bbox") or {}
        lo = ",".join(fmt(v, 2) for v in bbox.get("min", []))
        hi = ",".join(fmt(v, 2) for v in bbox.get("max", []))
        print(
            f"BODY {b.get('name')}: {fmt(b.get('volume_mm3', 0))} mm3, "
            f"{b.get('faces')} faces, closed={b.get('closed')}, bbox [{lo}]..[{hi}]"
        )

    problems = (1 if failed else 0) + sum(1 for f in measurement.get("timeline") or [] if f.get("error"))
    strict_fail = args.strict and (dof_total > 0 or warnings > 0)
    if problems or strict_fail:
        print(f"FAIL {len(bodies)} bodies, {features} features, {dof_total} sketch dof, {warnings} warnings")
        return 1
    print(f"OK {len(bodies)} bodies, {features} features, {dof_total} sketch dof, {warnings} warnings")
    return 0


if __name__ == "__main__":
    sys.exit(main())
