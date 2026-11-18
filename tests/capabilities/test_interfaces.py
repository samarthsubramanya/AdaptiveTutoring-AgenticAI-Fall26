import csv
import io

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from api import capabilities
from mcp_server.tools import capabilities as tools


@pytest.fixture
def client(corpus, monkeypatch):
    monkeypatch.setattr(capabilities, "configured_vault", lambda: corpus.root)
    monkeypatch.setattr(tools, "configured_vault", lambda: corpus.root)
    app = FastAPI()
    app.include_router(capabilities.router)
    return TestClient(app)


def test_library_inspection_and_csv_work_without_model_credentials(client):
    assert client.get("/capabilities/library").json()["total"] == 2
    item = client.get("/capabilities/inspect", params={"identifier": "coding.first"}).json()
    assert item["found"] and not item["authority_changed"]
    response = client.get("/capabilities/audit.csv")
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    assert len(list(csv.DictReader(io.StringIO(response.text)))) == 2


@pytest.mark.parametrize("query", ["limit=0", "offset=-1", "role=root", "status=unknown", "limit=101"])
def test_http_search_rejects_invalid_inputs(client, query):
    assert client.get("/capabilities/library?" + query).status_code == 422


def test_http_audit_reports_missing_guide_without_exposing_paths(client, corpus):
    (corpus.root / "skills/REGISTRY.md").unlink()
    response = client.get("/capabilities/audit")
    assert response.status_code == 200 and not response.json()["ok"]
    assert str(corpus.root) not in response.text
    assert client.get("/capabilities/audit?max_skills=0").status_code == 422


def test_http_budget_preview_is_bounded_and_explicitly_not_live(client):
    response = client.post("/capabilities/budget-preview", json={"limits": {"shell": 2}, "used": {"shell": 1}})
    assert response.json()["scope"] == "preview"
    assert response.json()["tools"][0]["remaining"] == 1
    assert not response.json()["authority_changed"]


@pytest.mark.parametrize("body", [
    {"limits": {"shell": True}}, {"limits": {"shell": -1}},
    {"limits": {"shell": 2}, "used": {"shell": 3}},
    {"limits": {}, "extra": "not accepted"}, {"limits": {"shell": "3"}},
])
def test_http_budget_rejects_coercion_and_invalid_usage(client, body):
    assert client.post("/capabilities/budget-preview", json=body).status_code == 422


@pytest.mark.asyncio
async def test_mcp_reports_are_consistent_with_http(client):
    methods = await tools.find_skill_methods(role="worker")
    assert methods["status"] == "ok" and methods["report"]["total"] == 1
    inspected = await tools.inspect_skill_method("coding.first")
    assert inspected["report"]["method"]["id"] == "coding.first"
    audit = await tools.check_skill_library()
    assert audit["report"] == client.get("/capabilities/audit").json()
    preview = await tools.preview_tool_budget({"shell": 0})
    assert preview["report"]["tools"][0]["exhausted"]


@pytest.mark.asyncio
async def test_mcp_invalid_inputs_remain_structured(client):
    for kwargs in ({"limit": True}, {"role": []}, {"query": None}, {"status": []}):
        assert (await tools.find_skill_methods(**kwargs))["status"] == "invalid_input"
    assert (await tools.check_skill_library(max_skills=-1))["status"] == "invalid_input"
    assert (await tools.inspect_skill_method(""))["status"] == "invalid_input"
    assert (await tools.preview_tool_budget({"shell": 1}, {"shell": 5}))["status"] == "invalid_input"


def test_main_application_registers_the_read_only_routes(client):
    from api.app import app
    assert TestClient(app).get("/capabilities/library").status_code == 200
