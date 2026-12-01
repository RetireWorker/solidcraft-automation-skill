#!/usr/bin/env python3
"""Repo self-check that needs no SolidCraft install (safe on any CI runner).

- every JSON file parses;
- every example has build.json ({"commands":[...]}) and expected.json (bodies);
- every `reference/...md` mentioned in SKILL.md/README.md exists;
- scripts compile;
- capabilities.yaml has a baseline and every entry a level.
"""

from __future__ import annotations

import json
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEVELS = {"verified", "pilot", "reference_only", "not_implemented"}


def main() -> int:
    problems: list[str] = []

    for p in ROOT.rglob("*.json"):
        if ".git" in p.parts:
            continue
        try:
            json.loads(p.read_text())
        except json.JSONDecodeError as exc:
            problems.append(f"{p.relative_to(ROOT)}: {exc}")

    examples = sorted(p for p in (ROOT / "examples").iterdir() if p.is_dir())
    for ex in examples:
        expected = ex / "expected.json"
        if not expected.exists():
            problems.append(f"{ex.name}: needs expected.json")
            continue
        exp = json.loads(expected.read_text())
        names = list(exp["parts"]) if "parts" in exp else ["build"]
        if not names:
            problems.append(f"{ex.name}/expected.json: no parts")
        for name in names:
            build = ex / f"{name}.json"
            if not build.exists():
                problems.append(f"{ex.name}: missing {name}.json")
                continue
            data = json.loads(build.read_text())
            if not isinstance(data.get("commands"), list) or not data["commands"]:
                problems.append(f"{ex.name}/{name}.json: no commands array")
        if "parts" not in exp and not exp.get("bodies"):
            problems.append(f"{ex.name}/expected.json: no bodies")

    skill_md = ROOT / "SKILL.md"
    front = re.match(r"^---\n(.*?)\n---\n", skill_md.read_text(), re.S)
    if not front:
        problems.append("SKILL.md: no YAML frontmatter")
    else:
        keys = set(re.findall(r"^([a-z_]+):", front.group(1), re.M))
        extra = keys - {"name", "description"}
        if extra:
            problems.append(f"SKILL.md: frontmatter keys beyond name/description: {sorted(extra)}")
        m = re.search(r'^name:\s*(\S+)', front.group(1), re.M)
        # The repo folder carries a -skill suffix; install.py links it as `name`.
        allowed = {ROOT.name, ROOT.name.removesuffix("-skill")}
        if not m or m.group(1) not in allowed:
            problems.append(f"SKILL.md: name {m.group(1) if m else None!r} not in {sorted(allowed)}")
        m = re.search(r"^description:\s*(.+)$", front.group(1), re.M)
        if not m or not m.group(1).startswith("Use when"):
            problems.append("SKILL.md: description must start with 'Use when'")
        elif len(m.group(1)) > 1024:
            problems.append("SKILL.md: description over 1024 chars")

    index = ROOT / "reference.md"
    if not index.exists():
        problems.append("missing reference.md (the default doc of a SolidCraft skill)")

    text = "".join(
        (ROOT / n).read_text() for n in ("SKILL.md", "README.md", "reference.md")
        if (ROOT / n).exists()
    )
    for ref in sorted(set(re.findall(r"reference/[a-z0-9-]+\.md", text))):
        if not (ROOT / ref).exists():
            problems.append(f"missing {ref}")

    if index.exists():
        listed = set(re.findall(r"reference/([a-z0-9-]+\.md)", index.read_text()))
        for page in sorted(p.name for p in (ROOT / "reference").glob("*.md")):
            if page not in listed:
                problems.append(f"reference/{page}: not listed in reference.md")

    for p in (ROOT / "scripts").glob("*.py"):
        try:
            py_compile.compile(str(p), doraise=True, cfile=str(Path("/tmp") / (p.stem + ".pyc")))
        except py_compile.PyCompileError as exc:
            problems.append(f"{p.name}: {exc}")

    caps = (ROOT / "capabilities.yaml").read_text()
    if "baseline:" not in caps or "solidcraft:" not in caps:
        problems.append("capabilities.yaml: no baseline")
    for level in re.findall(r"^\s+level:\s*(\S+)", caps, re.M):
        if level not in LEVELS:
            problems.append(f"capabilities.yaml: unknown level {level}")
    ids = len(re.findall(r"^  - id:", caps, re.M))
    levels = len(re.findall(r"^    level:", caps, re.M))
    if ids != levels:
        problems.append(f"capabilities.yaml: {ids} operations but {levels} levels")

    if problems:
        for p in problems:
            print(f"FAIL {p}")
        return 1
    print(f"OK {len(examples)} examples, {len(list((ROOT / 'reference').glob('*.md')))} references")
    return 0


if __name__ == "__main__":
    sys.exit(main())
