"""Metadata diagnostics; none of these tools executes a skill or grants authority."""
import asyncio

from second_brain.audit import audit_vault
from second_brain.inspection import configured_vault, inspect_method, library_page
from worker.budget_report import preview_budget


async def _report(operation):
    try:
        return {"status": "ok", "report": await asyncio.to_thread(operation)}
    except ValueError as error:
        return {"status": "invalid_input", "message": str(error)}


async def check_skill_library(max_skills: int = 250) -> dict:
    """Check canonical method notes and related links without running methods."""
    return await _report(lambda: audit_vault(configured_vault(), max_skills=max_skills))


async def find_skill_methods(query: str = "", role: str | None = None,
                           domain: str | None = None, status: str | None = None,
                           offset: int = 0, limit: int = 25) -> dict:
    """Search public skill metadata with bounded pages and health filters."""
    return await _report(lambda: library_page(configured_vault(), query, role=role,
                         domain=domain, status=status, offset=offset, limit=limit))


async def inspect_skill_method(identifier: str, role: str = "worker") -> dict:
    """Inspect a method's metadata and related methods; no authority is added."""
    return await _report(lambda: inspect_method(configured_vault(), identifier, role=role))


async def preview_tool_budget(limits: dict, used: dict | None = None) -> dict:
    """Preview caller-supplied allowances; this does not inspect or mutate a live task."""
    return await _report(lambda: preview_budget(limits, used))
