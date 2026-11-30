"""Search runtime skills without loading their complete prompts."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from skills.registry import SKILLS, Skill, get_skill

VAULT_ROOT = Path(__file__).resolve().parents[1] / "vault" / "skills"


def skill_domain(skill: Skill) -> str:
    """Use the canonical vault directory; legacy local prompts have no domain."""
    try:
        return skill.path.resolve().relative_to(VAULT_ROOT.resolve()).parts[0]
    except (ValueError, IndexError):
        return "local"


def describe_skill(skill: Skill) -> dict:
    return {
        "name": skill.name,
        "description": skill.description,
        "domain": skill_domain(skill),
        "allowed_tools": sorted(skill.allowed_tools),
        "available": skill.path.is_file(),
    }


def search_skills(query: str = "", *, domain: str | None = None,
                  tools: Iterable[str] = ()) -> list[dict]:
    """Case-insensitive word search, optionally requiring all named tools.

    Searches names and descriptions only. Prompt text and absolute filesystem
    paths are not returned. Results have a stable alphabetical order.
    """
    terms = query.casefold().split()
    required = set(tools)
    rows = []
    for skill in sorted(SKILLS.values(), key=lambda value: value.name):
        row = describe_skill(skill)
        searchable = (skill.name + " " + skill.description).casefold()
        if domain is not None and row["domain"] != domain:
            continue
        if not required.issubset(skill.allowed_tools):
            continue
        if all(term in searchable for term in terms):
            rows.append(row)
    return rows


def skill_detail(name: str) -> dict:
    """Return one registered skill with its instructions, never arbitrary files."""
    skill = get_skill(name)
    return {**describe_skill(skill), "instructions": skill.load()}


def skill_domains() -> list[dict]:
    domains: dict[str, dict] = {}
    for row in search_skills():
        domain = domains.setdefault(row["domain"], {
            "domain": row["domain"], "skills": 0, "available": 0,
        })
        domain["skills"] += 1
        domain["available"] += int(row["available"])
    return [domains[name] for name in sorted(domains)]
