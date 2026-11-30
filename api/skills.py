"""HTTP discovery for registered capabilities, independent of model credentials."""
from fastapi import APIRouter, HTTPException, Query

from skills.catalog import search_skills, skill_detail, skill_domains

router = APIRouter(prefix="/skills", tags=["Skill discovery"])


@router.get("")
def catalog(q: str = Query(default="", max_length=200),
            domain: str | None = Query(default=None, max_length=80),
            tool: list[str] = Query(default=[]),
            offset: int = Query(default=0, ge=0),
            limit: int = Query(default=50, ge=1, le=100)):
    rows = search_skills(q, domain=domain, tools=tool)
    return {"items": rows[offset:offset + limit], "total": len(rows),
            "offset": offset, "limit": limit}


@router.get("/domains")
def domains():
    return skill_domains()


@router.get("/{name}")
def detail(name: str):
    try:
        return skill_detail(name)
    except ValueError:
        raise HTTPException(404, "Skill not found.") from None
    except (OSError, UnicodeError):
        raise HTTPException(503, "Skill instructions are unavailable.") from None
