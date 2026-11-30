import httpx
from fastapi import FastAPI
import pytest

from mcp_server.tools import journeys, study
from tutoring.study.api import create_router
from tutoring.study.collections import CollectionStore
from tutoring.study.planner import PlannerStore
from tutoring.study.quizzes import QuizStore


@pytest.mark.asyncio
async def test_study_tools_read_the_same_http_authority(study_db, monkeypatch):
    app = FastAPI()
    app.include_router(create_router(study_db))
    real_client = httpx.AsyncClient
    def client(**kwargs):
        return real_client(transport=httpx.ASGITransport(app=app), **kwargs)
    monkeypatch.setattr(journeys.httpx, "AsyncClient", client)
    collection = CollectionStore(study_db).create("tool-learner", {"title": "Tool collection", "item_ids": ["linear-01"]})
    quiz = QuizStore(study_db).start("tool-learner", collection["id"])
    plan = PlannerStore(study_db).create("tool-learner", "2026-11-23")
    rows = await study.list_practice_collections("tool-learner")
    assert rows[0]["id"] == collection["id"]
    assert (await study.get_study_overview("tool-learner"))["quizzes"]["active"] == 1
    state = await study.get_self_check("tool-learner", quiz["id"])
    assert state["status"] == "active" and "score" not in state
    assert (await study.get_study_week("tool-learner", "2026-11-23"))["id"] == plan["id"]


@pytest.mark.asyncio
async def test_study_tools_reject_path_injection_before_network_calls(monkeypatch):
    async def fail(*args):
        raise AssertionError("No request should be made")
    monkeypatch.setattr(study, "_request", fail)
    assert (await study.get_study_overview("../escape"))["status"] == "invalid_input"
    assert (await study.get_self_check("valid-learner", "../escape"))["status"] == "invalid_input"
    assert (await study.get_study_week("valid-learner", "2026-11-24"))["status"] == "invalid_input"


def test_study_skill_loads_registered_read_only_instructions():
    from skills.registry import get_skill
    skill = get_skill("study_workspace")
    assert len(skill.allowed_tools) == 4
    assert "read-only" in skill.load()
