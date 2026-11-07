"""Read-only diagnostics for the registered skill vault.

Run python -m skills.check_vault --json before deploying new skill packs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Mapping

from skills.registry import SKILLS, SKILLS_DIR, Skill


TOOL_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def check_vault(skills: Mapping[str, Skill] | None = None,
                *, root: Path | None = None) -> dict:
    registry = SKILLS if skills is None else skills
    repository = (root or SKILLS_DIR.parent).resolve()
    issues = []
    checked = 0
    for key, skill in sorted(registry.items()):
        checked += 1
        def issue(code, message):
            issues.append({"skill": key, "code": code, "message": message})
        if key != skill.name:
            issue("name_mismatch", "Registry key and skill name differ.")
        path = skill.path.resolve()
        if not any(path.is_relative_to(repository / folder) for folder in ("skills", "vault")):
            issue("outside_vault", "Prompt is outside the skills and vault directories.")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            issue("missing_prompt", "Prompt file does not exist.")
            continue
        except (OSError, UnicodeError):
            issue("unreadable_prompt", "Prompt is not readable UTF-8 text.")
            continue
        if not text.strip():
            issue("empty_prompt", "Prompt has no instructions.")
        if not skill.description.strip():
            issue("empty_description", "Discovery description is empty.")
        for tool in sorted(skill.allowed_tools, key=repr):
            if not isinstance(tool, str) or not TOOL_NAME.fullmatch(tool):
                issue("invalid_tool", "Tool name is not an identifier: " + repr(tool))
    return {"ok": not issues, "checked": checked, "issues": issues}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print machine-readable diagnostics.")
    args = parser.parse_args(argv)
    report = check_vault()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Checked {report['checked']} registered skills: " + ("OK" if report["ok"] else "FAILED"))
        for row in report["issues"]:
            print(f"{row['skill']}: {row['code']}: {row['message']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
