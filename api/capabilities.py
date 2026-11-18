"""Read-only library reports and explicitly simulated tool budgets."""
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from second_brain.audit import audit_vault
from second_brain.inspection import audit_csv, configured_vault, inspect_method, library_page
from worker.budget_report import preview_budget

router = APIRouter(prefix="/capabilities", tags=["Capability library"])
Role = Literal["worker", "supervisor"]
Health = Literal["ok", "warning", "error"]
ToolName = Annotated[str, Field(min_length=1, max_length=80, strict=True)]
Counter = Annotated[int, Field(ge=0, le=1000, strict=True)]


class BudgetPreview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limits: dict[ToolName, Counter] = Field(max_length=32)
    used: dict[ToolName, Counter] = Field(default_factory=dict, max_length=32)


@router.get("/library")
def library(q: str = Query(default="", max_length=200), role: Role | None = None,
            domain: str | None = Query(default=None, max_length=80), status: Health | None = None,
            offset: int = Query(default=0, ge=0), limit: int = Query(default=25, ge=1, le=100)):
    return library_page(configured_vault(), q, role=role, domain=domain,
                        status=status, offset=offset, limit=limit)


@router.get("/audit")
def audit(max_skills: int = Query(default=250, ge=1, le=1000)):
    return audit_vault(configured_vault(), max_skills=max_skills)


@router.get("/inspect")
def inspect(identifier: str = Query(min_length=1, max_length=160), role: Role = "worker"):
    try:
        return inspect_method(configured_vault(), identifier, role=role)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


@router.get("/audit.csv")
def export_audit():
    return Response(audit_csv(audit_vault(configured_vault())), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="skill-library-audit.csv"'})


@router.post("/budget-preview")
def budget_preview(body: BudgetPreview):
    try:
        return preview_budget(body.limits, body.used)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
