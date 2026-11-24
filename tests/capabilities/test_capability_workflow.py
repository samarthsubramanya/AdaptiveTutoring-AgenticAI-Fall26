"""Exercise discovery, inspection, re-checking and export as one user workflow."""
import csv
import io
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from api import capabilities
from mcp_server.tools import capabilities as tools
from worker.clients.budgeted import BudgetedToolClient


@pytest.mark.asyncio
async def test_find_inspect_export_and_recheck_a_changed_library(corpus, monkeypatch):
    monkeypatch.setattr(capabilities, "configured_vault", lambda: corpus.root)
    monkeypatch.setattr(tools, "configured_vault", lambda: corpus.root)
    app = FastAPI()
    app.include_router(capabilities.router)
    client = TestClient(app)
    corpus.add(related=["coding.second"])
    second = corpus.add("second")

    page = client.get("/capabilities/library", params={"q": "first", "role": "worker"}).json()
    assert page["total"] == 1
    selected = page["items"][0]["id"]
    detail = client.get("/capabilities/inspect", params={"identifier": selected}).json()
    assert detail["related"] == [{"id": "coding.second", "name": "second", "available": True}]
    incoming = await tools.inspect_skill_method("coding.second")
    assert incoming["report"]["referenced_by"] == [selected]

    exported = client.get("/capabilities/audit.csv")
    records = list(csv.DictReader(io.StringIO(exported.text)))
    assert {record["method"] for record in records} == {"coding.first", "coding.second", "supervisor.coding"}
    second.write_bytes(b"\xff")
    audit = await tools.check_skill_library()
    assert not audit["report"]["ok"]
    errors = client.get("/capabilities/library?status=error").json()
    assert errors["items"][0]["id"] == "coding.second"
    refreshed = client.get("/capabilities/inspect", params={"identifier": selected}).json()
    assert not refreshed["related"][0]["available"]
    for response in (page, detail, incoming, audit, errors, refreshed):
        text = json.dumps(response)
        assert str(corpus.root) not in text
        assert "Use a careful procedure" not in text


@pytest.mark.asyncio
async def test_preview_and_inspection_do_not_invoke_execution_clients(corpus, monkeypatch):
    async def forbidden_call(*args, **kwargs):
        raise AssertionError("A reporting tool must not execute an underlying tool")
    monkeypatch.setattr(BudgetedToolClient, "call_tool", forbidden_call)
    monkeypatch.setattr(tools, "configured_vault", lambda: corpus.root)
    report = await tools.preview_tool_budget({"shell": 2}, {"shell": 1})
    assert report["report"]["scope"] == "preview"
    assert report["report"]["tools"][0]["remaining"] == 1
    inspected = await tools.inspect_skill_method("coding.first")
    assert not inspected["report"]["authority_changed"]
    assert report["status"] == inspected["status"] == "ok"
