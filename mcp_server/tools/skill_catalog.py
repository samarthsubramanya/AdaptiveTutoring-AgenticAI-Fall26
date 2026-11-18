"""Read-only capability discovery for agent and MCP clients."""
from skills.catalog import search_skills, skill_detail, skill_domains


async def discover_skills(query: str = "", domain: str | None = None,
                          required_tools: list[str] | None = None,
                          limit: int = 25) -> dict:
    """Search registered skills by text/domain/tool requirements; no prompts are executed."""
    if not isinstance(query, str) or len(query) > 200:
        return {"status": "invalid_input", "message": "Query must be at most 200 characters."}
    if type(limit) is not int or not 1 <= limit <= 100:
        return {"status": "invalid_input", "message": "Limit must be an integer from 1 to 100."}
    if domain is not None and (not isinstance(domain, str) or len(domain) > 80):
        return {"status": "invalid_input", "message": "Domain must be at most 80 characters."}
    if required_tools is not None and (
        not isinstance(required_tools, list) or len(required_tools) > 100
        or any(not isinstance(tool, str) or len(tool) > 100 for tool in required_tools)
    ):
        return {"status": "invalid_input", "message": "Required tools must be a list of tool names."}
    rows = search_skills(query, domain=domain, tools=required_tools or ())
    return {"status": "ok", "skills": rows[:limit], "total": len(rows),
            "truncated": len(rows) > limit}


async def read_skill_instructions(name: str) -> dict:
    """Read one registered skill by name; arbitrary paths are not accepted."""
    if not isinstance(name, str) or not name or len(name) > 100:
        return {"status": "invalid_input", "message": "Provide a registered skill name."}
    try:
        return {"status": "ok", **skill_detail(name)}
    except (OSError, UnicodeError):
        return {"status": "unavailable", "message": "Skill instructions are unavailable."}
    except ValueError:
        return {"status": "not_found", "message": "Skill is not registered."}


async def discover_skill_domains() -> list[dict]:
    """List runtime skill domains and their prompt availability counts."""
    return skill_domains()
