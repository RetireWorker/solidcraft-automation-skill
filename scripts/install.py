#!/usr/bin/env python3
"""Link this checkout into the skill folders the local agents read.

    python3 scripts/install.py                 # ~/.agents/skills, ~/.config/magpie/library/skills,
                                               # ~/.claude/skills, ~/.codebuddy/skills
    python3 scripts/install.py --bot gbot      # also <orcabot home>/skills + its .agents/skills
    python3 scripts/install.py --uninstall

The install is a symlink to this directory, so `git pull` updates every agent at once.
Existing entries are never overwritten: an entry that is not our symlink is reported
and left alone.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "solidcraft-automation"
HOME = Path.home()


def targets(bot: str | None) -> list[Path]:
    out = [
        HOME / ".agents" / "skills" / NAME,
        HOME / ".config" / "magpie" / "library" / "skills" / NAME,
        HOME / ".claude" / "skills" / NAME,
        HOME / ".codebuddy" / "skills" / NAME,
    ]
    if bot:
        home = HOME / ".orca" / "bots" / bot
        out.append(home / "skills" / NAME)
        out.append(home / ".agents" / "skills" / NAME)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bot", default=None, help="Orca bot name, e.g. gbot")
    ap.add_argument("--uninstall", action="store_true")
    args = ap.parse_args()

    failures = 0
    for link in targets(args.bot):
        if args.uninstall:
            if link.is_symlink() and Path(os.readlink(link)).resolve() == ROOT:
                link.unlink()
                print(f"removed {link}")
            elif link.exists() or link.is_symlink():
                print(f"SKIP  {link} (not our link)")
            continue
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink():
            if Path(os.readlink(link)).resolve() == ROOT:
                print(f"ok    {link}")
                continue
            print(f"SKIP  {link} -> {os.readlink(link)} (points elsewhere)")
            failures += 1
            continue
        if link.exists():
            print(f"SKIP  {link} (real directory, not overwritten)")
            failures += 1
            continue
        link.symlink_to(ROOT)
        print(f"link  {link} -> {ROOT}")

    if not args.uninstall:
        print("\nRestart the agent session to pick up a new skill.")
        print(f"Check it: python3 {ROOT / 'scripts' / 'preflight.py'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
