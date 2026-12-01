#!/usr/bin/env python3
"""Check every command id this repo mentions against the live SolidCraft registry.

    python3 scripts/check_commands.py                 # uses solidcraft-cli on PATH
    python3 scripts/check_commands.py --registry ids.txt

Scans SKILL.md, README.md, capabilities.yaml, reference/, examples/ for tokens such
as `solid.hole` or `drawing.dimension.from_model` and fails on any the installed build
does not know. Run it after upgrading SolidCraft: a renamed command is a broken skill.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from common import find_cli

ROOT = Path(__file__).resolve().parent.parent
NS = (
    "parameters|sketch|solid|sheet|joint|component|occurrence|drawing|file|body|"
    "document|inspect|motion|contact|assembly|model|timeline|view|export"
)
TOKEN = re.compile(rf"\b(?:{NS})(?:\.[a-z0-9_]+)+\b")
SCAN = ("*.md", "*.yaml", "*.json")


def registry_from_cli() -> set[str]:
    cli = find_cli()
    out = subprocess.run([cli, "commands"], capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise SystemExit(f"solidcraft-cli commands failed: {out.stderr.strip()[:200]}")
    data = json.loads(out.stdout)
    commands = data if isinstance(data, list) else data.get("commands", data)
    return {c["id"] for c in commands}


def registry_from_file(path: Path) -> set[str]:
    return {line.strip() for line in path.read_text().splitlines() if line.strip()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registry", type=Path, default=None, help="file with one command id per line")
    args = ap.parse_args()

    known = registry_from_file(args.registry) if args.registry else registry_from_cli()
    seen: dict[str, list[str]] = {}
    for pattern in SCAN:
        for path in ROOT.rglob(pattern):
            if ".git" in path.parts:
                continue
            text = path.read_text(errors="ignore")
            for token in TOKEN.findall(text):
                seen.setdefault(token, []).append(str(path.relative_to(ROOT)))

    unknown = {t: v for t, v in seen.items() if t not in known}
    for token in sorted(unknown):
        places = ", ".join(sorted(set(unknown[token]))[:3])
        print(f"FAIL unknown command {token} ({places})")
    print(f"{len(seen)} command ids checked against {len(known)} in the registry; {len(unknown)} unknown")
    return 1 if unknown else 0


if __name__ == "__main__":
    sys.exit(main())
