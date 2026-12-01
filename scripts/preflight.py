#!/usr/bin/env python3
"""Check this machine can run SolidCraft automation, and print the MCP setup to use.

    python3 scripts/preflight.py [--json]

Checks: solidcraft-cli on PATH (or in the app bundle), its version, the command
registry, a one-command smoke build, the app bundle, and the Python version. Exit
status 1 when something needed for headless automation is missing.
"""

from __future__ import annotations

import json
import platform
import shutil
import sys
import tempfile
from pathlib import Path

from common import cli_version, find_cli, run_cli

MIN_VERSION = (0, 40)


def parse_version(text: str) -> tuple[int, ...]:
    digits = []
    for part in text.replace("solidcraft-cli", "").strip().split("."):
        num = "".join(ch for ch in part if ch.isdigit())
        digits.append(int(num) if num else 0)
    return tuple(digits[:3])


def main() -> int:
    report: dict = {
        "python": platform.python_version(),
        "os": f"{platform.system()} {platform.machine()}",
        "checks": [],
    }
    ok = True

    def add(name: str, passed: bool, detail: str) -> None:
        nonlocal ok
        report["checks"].append({"name": name, "ok": passed, "detail": detail})
        ok = ok and passed

    try:
        cli = find_cli()
        add("solidcraft-cli", True, cli)
    except SystemExit as exc:
        add("solidcraft-cli", False, str(exc))
        cli = None

    version = cli_version(cli) if cli else "unknown"
    report["version"] = version
    if cli:
        parsed = parse_version(version)
        add("version", parsed >= MIN_VERSION, f"{version} (need >= {'.'.join(map(str, MIN_VERSION))})")

        proc = run_cli([cli, "commands", "hole"])
        registry_ok = proc.returncode == 0 and b"solid.hole" in proc.stdout.encode()
        add("command registry", registry_ok, "solid.hole found" if registry_ok else "solid.hole missing")

        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "smoke.json"
            script.write_text(
                json.dumps(
                    {
                        "commands": [
                            {
                                "command": "solid.box",
                                "params": {"length": 10, "width": 10, "height": 10},
                            }
                        ]
                    }
                )
            )
            design = Path(td) / "smoke.sc"
            proc = run_cli([cli, "run", str(script), "--save", str(design)])
            add(
                "smoke build",
                proc.returncode == 0 and design.exists(),
                "10 mm cube built" if design.exists() else (proc.stderr or "failed")[:160],
            )

    app = Path("/Applications/SolidCraft.app")
    add(
        "SolidCraft app",
        app.exists(),
        str(app) if app.exists() else "not installed (headless CLI only; the MCP server needs the app for live mode)",
    )
    add("python", sys.version_info >= (3, 9), platform.python_version())

    base = cli or "solidcraft-cli"
    report["mcp"] = {
        "headless": f"{base} mcp --headless",
        "setup": f"{base} mcp setup --client claude-code   # or: opencode, cursor, claude-desktop",
        "tools": [
            "find_commands", "call_command", "batch", "measure", "inspect_design",
            "body_topology", "skill_reference", "pending",
        ],
    }

    if "--json" in sys.argv:
        print(json.dumps(report, indent=1))
    else:
        for c in report["checks"]:
            print(f"{'OK  ' if c['ok'] else 'FAIL'} {c['name']}: {c['detail']}")
        print(f"version: {report.get('version')}")
        print(f"MCP headless: {report['mcp']['headless']}")
        print(f"MCP setup:    {report['mcp']['setup']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
