"""Shared helpers for the SolidCraft automation scripts (stdlib only)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_TIMEOUT = 600


def find_cli() -> str:
    """The solidcraft-cli to drive: $SOLIDCRAFT_CLI, then PATH, then the app bundle."""
    env = os.environ.get("SOLIDCRAFT_CLI")
    if env:
        return env
    from shutil import which

    found = which("solidcraft-cli")
    if found:
        return found
    mac = "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli"
    if os.path.exists(mac):
        return mac
    raise SystemExit(
        "solidcraft-cli not found. Install the SolidCraft app, or set SOLIDCRAFT_CLI."
    )


def cli_version(cli: str) -> str:
    try:
        out = subprocess.run(
            [cli, "--version"], capture_output=True, text=True, timeout=60
        )
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except Exception:
        return "unknown"


def run_cli(
    args: list[str],
    timeout: int = DEFAULT_TIMEOUT,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        args, capture_output=True, text=True, timeout=timeout, cwd=str(cwd) if cwd else None
    )


def run_script(
    cli: str,
    script: Path,
    *,
    design_in: Path | None = None,
    save: Path | None = None,
    cwd: Path | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    extra: list[str] | None = None,
) -> tuple[int, dict | list | None, str]:
    """Run a command script; return (exit code, parsed results, stderr/stdout text)."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "results.json"
        args = [cli, "run", str(script), "--json-out", str(out), "--results"]
        if design_in:
            args += ["--in", str(design_in)]
        if save:
            args += ["--save", str(save)]
        args += extra or []
        proc = run_cli(args, timeout, cwd=cwd)
        parsed = None
        if out.exists():
            try:
                parsed = json.loads(out.read_text())
            except json.JSONDecodeError:
                parsed = None
        text = (proc.stderr or "") + (proc.stdout or "")
        return proc.returncode, parsed, text.strip()


def evaluate(
    cli: str,
    target: Path,
    *,
    design_in: Path | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict | None:
    """Measure a design or replay a script; returns the measurement JSON."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "eval.json"
        args = [cli, "eval", str(target), "--json-out", str(out)]
        if design_in:
            args += ["--in", str(design_in)]
        run_cli(args, timeout)
        if out.exists():
            try:
                return json.loads(out.read_text())
            except json.JSONDecodeError:
                return None
        return None


def execute_one(cli: str, command: str, params: dict, *, design_in: Path) -> dict | None:
    """Run one command on a design via `exec`; returns its JSON reply or None."""
    proc = run_cli([cli, "exec", "--in", str(design_in), command, json.dumps(params)])
    text = (proc.stdout or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def fmt(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}"


def fail(msg: str) -> None:
    print(f"FAIL {msg}")
    sys.exit(1)
