"""Bounded, read-only health reports for both skill corpora.

Reports contain public metadata, not instruction bodies, absolute paths or
exception text. Auditing a method never grants a domain or executes a tool.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from second_brain.models import SecondBrainError
from second_brain.runtime import SecondBrainRuntime

MAX_DOCUMENT_BYTES = 256 * 1024


def inside(path: Path, root: Path) -> bool:
    try:
        return path.resolve().is_relative_to(root.resolve())
    except (OSError, RuntimeError):
        return False


def audit_vault(vault: str | Path, *, max_skills: int = 250) -> dict:
    """Inspect canonical notes and navigation without writing to the vault."""
    if type(max_skills) is not int or not 1 <= max_skills <= 1000:
        raise ValueError("Choose an audit limit between 1 and 1000.")
    runtime = SecondBrainRuntime(vault)
    issues: list[dict] = []
    rows: list[dict] = []
    complete = True

    def issue(role, identifier, code, message, severity="error"):
        issues.append({"role": role, "skill": identifier, "code": code,
                       "message": message, "severity": severity})

    def index(path, root, role, identifier):
        if not inside(path, root):
            issue(role, identifier, "outside_corpus", "The guide is outside its skill library.")
            return
        try:
            if path.stat().st_size > MAX_DOCUMENT_BYTES:
                issue(role, identifier, "document_too_large", "The guide exceeds the audit size limit.")
            elif not path.read_text(encoding="utf-8").strip():
                issue(role, identifier, "empty_index", "The navigation guide is empty.")
        except (OSError, UnicodeError):
            issue(role, identifier, "unreadable_index", "The navigation guide is missing or unreadable.")

    for role, root in (("worker", runtime.skills_path),
                       ("supervisor", runtime.supervisor_skills_path)):
        index(root / ("REGISTRY.md" if role == "worker" else "DOMAIN.md"), root, role, "")
        try:
            domains = sorted(path for path in root.iterdir() if path.is_dir() and not path.name.startswith("."))
        except OSError:
            continue  # The missing/unreadable root is already represented by its index issue.
        for domain in domains:
            if not inside(domain, root):
                issue(role, "", "outside_corpus", "A linked directory is outside its skill library.")
                continue
            if role == "worker":
                index(domain / "DOMAIN.md", root, role, domain.name)
                try:
                    notes = sorted(path for path in domain.iterdir() if path.is_dir() and not path.name.startswith("."))
                except OSError:
                    issue(role, domain.name, "unreadable_domain", "The domain directory is unreadable.")
                    continue
            else:
                notes = [domain]
            for note in notes:
                if len(rows) >= max_skills:
                    complete = False
                    break
                identifier = f"{domain.name}.{note.name}" if role == "worker" else f"supervisor.{domain.name}"
                document = note / f"{note.name}.md"
                row = {"id": identifier, "role": role, "domain": domain.name,
                       "name": note.name, "description": "", "valid": False,
                       "status": "error", "related": [], "tool_limits": {},
                       "instruction_characters": 0}
                rows.append(row)
                if not inside(document, root):
                    issue(role, identifier, "outside_corpus", "The method is outside its skill library.")
                    continue
                try:
                    if document.stat().st_size > MAX_DOCUMENT_BYTES:
                        issue(role, identifier, "document_too_large", "The method exceeds the audit size limit.")
                        continue
                    loaded = (runtime.get_skill(identifier, {domain.name}) if role == "worker"
                              else runtime.get_supervisor_skill(identifier))
                except (OSError, UnicodeError):
                    issue(role, identifier, "unreadable_document", "The method is missing or unreadable.")
                    continue
                if isinstance(loaded, SecondBrainError):
                    issue(role, identifier, loaded.code.value, "The method could not pass runtime validation.")
                    continue
                row.update(name=loaded.metadata.name,
                           description=loaded.projection.description,
                           valid=True, status="ok",
                           related=[item.skill_id for item in loaded.projection.related],
                           tool_limits=dict(loaded.metadata.tool_limits),
                           instruction_characters=len(loaded.projection.content))
            if not complete:
                break
        if not complete:
            break

    if not complete:
        issue(role, "", "audit_truncated", "The audit reached its skill limit; some methods were not checked.", "warning")
    known = {(row["role"], row["id"]) for row in rows if row["valid"]}
    if complete:
        for row in rows:
            for related in row["related"]:
                if (row["role"], related) not in known:
                    issue(row["role"], row["id"], "unresolved_related",
                          "A related method is unavailable in the same library.", "warning")
    for row in rows:
        own = [item for item in issues if item["role"] == row["role"] and item["skill"] == row["id"]]
        row["issues"] = own
        if own:
            row["status"] = "error" if any(item["severity"] == "error" for item in own) else "warning"
    rows.sort(key=lambda row: (row["role"], row["id"]))
    counts = Counter(item["severity"] for item in issues)
    return {"ok": counts["error"] == 0, "complete": complete, "checked": len(rows),
            "valid": sum(row["valid"] for row in rows),
            "errors": counts["error"], "warnings": counts["warning"],
            "skills": rows, "issues": issues}
