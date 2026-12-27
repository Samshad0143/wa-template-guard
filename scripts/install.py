#!/usr/bin/env python3
"""Install the WaTemplateGuard agent skill into a coding agent's skills dir.

Python standard library only. Local file copy; no network, no accounts.

Works with all coding agents that support the Agent Skills standard.
Install locations follow each vendor's official documentation
(checked Dec 2026; see docs/install.md).

  Agent     Project scope                       Personal scope
  claude    <target>/.claude/skills/<name>/     ~/.claude/skills/<name>/
  codex     <target>/.agents/skills/<name>/     ~/.agents/skills/<name>/
  cursor    <target>/.cursor/skills/<name>/     ~/.cursor/skills/<name>/
  gemini    <target>/.gemini/skills/<name>/     ~/.gemini/skills/<name>/
  opencode  <target>/.opencode/skills/<name>/   ~/.config/opencode/skills/<name>/

Usage:
  python3 scripts/install.py --agent claude --target /path/to/project
  python3 scripts/install.py --agent codex --scope personal
  python3 scripts/install.py --agent cursor --target . --dry-run

Refuses to overwrite an existing install unless --force.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_SRC = REPO_ROOT / "skill" / "whatsapp-template-guard"
SKILL_NAME = "whatsapp-template-guard"

SKILLS_ROOT = {
    "claude": (Path(".claude/skills"), Path(".claude/skills")),
    "codex": (Path(".agents/skills"), Path(".agents/skills")),
    "cursor": (Path(".cursor/skills"), Path(".cursor/skills")),
    "gemini": (Path(".gemini/skills"), Path(".gemini/skills")),
    "opencode": (Path(".opencode/skills"), Path(".config/opencode/skills")),
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--agent", required=True, choices=sorted(SKILLS_ROOT))
    parser.add_argument("--scope", default="project",
                        choices=["project", "personal"])
    parser.add_argument("--target", default=".",
                        help="project dir (project scope) or home dir "
                             "(personal scope, default: your home)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true",
                        help="overwrite an existing install")
    args = parser.parse_args(argv)

    if not (SKILL_SRC / "SKILL.md").exists():
        print(f"skill not found at {SKILL_SRC}", file=sys.stderr)
        return 2

    project_root, personal_root = SKILLS_ROOT[args.agent]
    if args.scope == "personal":
        base = Path(args.target).expanduser() if args.target != "." \
            else Path.home()
        dest = base / personal_root / SKILL_NAME
    else:
        dest = Path(args.target).expanduser() / project_root / SKILL_NAME

    if args.dry_run:
        print(f"Would copy {SKILL_SRC} -> {dest}")
        return 0
    if dest.exists() and not args.force:
        print(f"Already installed at {dest} — use --force to overwrite.",
              file=sys.stderr)
        return 1
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL_SRC, dest)
    print(f"Installed {SKILL_NAME} for {args.agent} -> {dest}")
    print("Start a fresh agent session and ask it to check a WhatsApp "
          "template, or run: python3 -m wa_template_guard check <file>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
