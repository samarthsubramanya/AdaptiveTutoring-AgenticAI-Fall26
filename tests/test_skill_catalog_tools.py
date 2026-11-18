import pytest
from mcp_server.tools import skill_catalog as tools


@pytest.mark.asyncio
async def test_search_has_bounded_results_and_tool_filter():
    result = await tools.discover_skills(domain="math", required_tools=["verify_symbolic_answer"], limit=1)
    assert result["status"] == "ok" and len(result["skills"]) == 1
    assert result["total"] > 1 and result["truncated"]
    assert "instructions" not in result["skills"][0]


@pytest.mark.asyncio
@pytest.mark.parametrize("kwargs", [{"limit": 0}, {"limit": True}, {"limit": 101},
    {"query": "x" * 201}, {"query": None}, {"required_tools": [1]},
    {"required_tools": "shell"}, {"domain": 3}])
async def test_invalid_discovery_input_is_structured(kwargs):
    assert (await tools.discover_skills(**kwargs))["status"] == "invalid_input"


@pytest.mark.asyncio
async def test_named_instructions_and_missing_skill():
    result = await tools.read_skill_instructions("algebra")
    assert result["status"] == "ok" and result["instructions"]
    assert (await tools.read_skill_instructions("../.env"))["status"] == "not_found"
    assert (await tools.read_skill_instructions(""))["status"] == "invalid_input"
    assert (await tools.read_skill_instructions([]))["status"] == "invalid_input"


@pytest.mark.asyncio
async def test_missing_prompt_does_not_leak_paths(monkeypatch):
    def broken(name):
        raise FileNotFoundError("private/prompt.md")
    monkeypatch.setattr(tools, "skill_detail", broken)
    result = await tools.read_skill_instructions("algebra")
    assert result["status"] == "unavailable" and "private" not in str(result)


@pytest.mark.asyncio
async def test_domain_counts_match_catalog():
    domains = await tools.discover_skill_domains()
    all_skills = await tools.discover_skills(limit=100)
    assert sum(d["skills"] for d in domains) == all_skills["total"]


@pytest.mark.asyncio
async def test_invalid_utf8_prompt_is_unavailable_instead_of_unregistered(monkeypatch):
    def unreadable(name):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
    monkeypatch.setattr(tools, "skill_detail", unreadable)
    result = await tools.read_skill_instructions("algebra")
    assert result == {"status": "unavailable", "message": "Skill instructions are unavailable."}
