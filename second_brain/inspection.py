"""Public metadata views and portable audit exports; no skill execution."""
from __future__ import annotations

import csv
import io
import os
from pathlib import Path

from second_brain.audit import audit_vault

ROLES = {"worker", "supervisor"}
STATUSES = {"ok", "warning", "error"}


def configured_vault() -> Path:
    configured = os.environ.get("KERNELAI_VAULT_PATH", "").strip()
    return Path(configured) if configured else Path(__file__).resolve().parents[1] / "vault"


def library_page(vault, query="", *, role=None, domain=None, status=None, offset=0, limit=25):
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError("Search must contain at most 200 characters.")
    if role is not None and (not isinstance(role, str) or role not in ROLES):
        raise ValueError("Choose worker or supervisor methods.")
    if status is not None and (not isinstance(status, str) or status not in STATUSES):
        raise ValueError("Choose an available health status.")
    if domain is not None and (not isinstance(domain, str) or len(domain) > 80):
        raise ValueError("Domain must contain at most 80 characters.")
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Choose a non-negative offset and a limit from 1 to 100.")
    report = audit_vault(vault)
    terms = query.casefold().split()
    rows = [row for row in report["skills"]
            if (role is None or row["role"] == role)
            and (domain is None or row["domain"] == domain)
            and (status is None or row["status"] == status)
            and all(term in " ".join((row["id"], row["name"], row["description"])).casefold() for term in terms)]
    return {"items": rows[offset:offset + limit], "total": len(rows),
            "offset": offset, "limit": limit,
            "domains": sorted({row["domain"] for row in report["skills"]}),
            "audit": {key: report[key] for key in ("ok", "complete", "checked", "valid", "errors", "warnings")}}


def inspect_method(vault, identifier, *, role="worker"):
    if not isinstance(identifier, str) or not identifier.strip() or len(identifier) > 160:
        raise ValueError("Provide a method identifier of at most 160 characters.")
    if not isinstance(role, str) or role not in ROLES:
        raise ValueError("Choose worker or supervisor methods.")
    report = audit_vault(vault)
    row = next((row for row in report["skills"] if row["id"] == identifier and row["role"] == role), None)
    by_id = {item["id"]: item for item in report["skills"] if item["role"] == role}
    related = [] if row is None else [
        {"id": key, "available": bool(by_id.get(key, {}).get("valid")),
         "name": by_id.get(key, {}).get("name", key)} for key in row["related"]]
    return {"found": row is not None, "complete": report["complete"], "method": row,
            "related": related,
            "referenced_by": sorted(item["id"] for item in report["skills"]
                                    if item["role"] == role and identifier in item["related"]),
            "authority_changed": False}


def audit_csv(report: dict) -> str:
    """Export issue records and healthy methods using spreadsheet-safe cells."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\r\n")
    writer.writerow(("role", "method", "status", "code", "message"))

    def cell(value):
        text = str(value)
        return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text

    for row in report["skills"]:
        if not row["issues"]:
            writer.writerow(map(cell, (row["role"], row["id"], row["status"], "", "")))
    for issue in report["issues"]:
        writer.writerow(map(cell, (issue["role"], issue["skill"], issue["severity"], issue["code"], issue["message"])))
    return stream.getvalue()
