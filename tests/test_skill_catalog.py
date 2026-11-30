"""Discovery must filter capabilities without exposing unrelated prompt files."""
from pathlib import Path

import pytest

from skills import catalog
from skills.registry import Skill


@pytest.fixture
def registry(tmp_path, monkeypatch):
    vault = tmp_path / "vault"
    math = vault / "math" / "solve.md"
    math.parent.mkdir(parents=True)
    math.write_text("Solve with verified answers.", encoding="utf-8")
    research = vault / "research" / "search.md"
    research.parent.mkdir()
    research.write_text("Search instructions.", encoding="utf-8")
    entries = {
        "solve": Skill("solve", "Verify polynomial answers", math, {"verify", "explain"}),
        "search": Skill("search", "Research external answers", research, {"web_search"}),
        "missing": Skill("missing", "Unavailable skill", tmp_path / "missing.md", set()),
    }
    monkeypatch.setattr(catalog, "VAULT_ROOT", vault)
    monkeypatch.setattr(catalog, "SKILLS", entries)
    monkeypatch.setattr(catalog, "get_skill", entries.__getitem__)
    return entries


def test_search_is_case_insensitive_and_all_words_must_match(registry):
    assert [r["name"] for r in catalog.search_skills("VERIFY polynomial")] == ["solve"]
    assert catalog.search_skills("verify external") == []
    assert len(catalog.search_skills("  ")) == 3


def test_domain_and_tools_are_combined(registry):
    assert [r["name"] for r in catalog.search_skills(domain="math", tools=["verify"])] == ["solve"]
    assert catalog.search_skills(domain="math", tools=["web_search"]) == []
    assert catalog.search_skills(tools=["verify", "unknown"]) == []


def test_metadata_is_sorted_and_contains_no_prompt_or_absolute_path(registry):
    rows = catalog.search_skills()
    assert [r["name"] for r in rows] == ["missing", "search", "solve"]
    assert rows[-1]["allowed_tools"] == ["explain", "verify"]
    assert rows[0]["available"] is False
    assert "instructions" not in rows[0] and "path" not in rows[0]


def test_detail_loads_only_registered_content(registry):
    assert catalog.skill_detail("solve")["instructions"] == "Solve with verified answers."
    with pytest.raises(KeyError):
        catalog.skill_detail("../../secret")


def test_domain_counts_include_unavailable_entries(registry):
    assert catalog.skill_domains() == [
        {"domain": "local", "skills": 1, "available": 0},
        {"domain": "math", "skills": 1, "available": 1},
        {"domain": "research", "skills": 1, "available": 1},
    ]


def test_repository_registered_prompts_are_available():
    assert all(row["available"] for row in catalog.search_skills())
