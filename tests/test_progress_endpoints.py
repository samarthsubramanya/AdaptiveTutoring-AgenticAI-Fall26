import csv
import io

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from tutoring import learner_api
from tutoring.learners import LearnerStore
from tutoring.progress import progress_csv
from mcp_server.tools import learners as tools


@pytest.fixture
def client(tmp_path, monkeypatch):
    store = LearnerStore(tmp_path)
    monkeypatch.setattr(learner_api, "learners", store)
    monkeypatch.setattr(tools, "learners", store)
    app = FastAPI()
    app.include_router(learner_api.router)
    return TestClient(app), store


def test_reading_empty_progress_creates_no_files(client):
    http, store = client
    response = http.get("/learners/example/progress")
    assert response.status_code == 200
    assert response.json()["totals"]["attempts"] == 0
    assert not store.path("example").exists()


def test_csv_export_matches_verified_summary(client):
    http, store = client
    store.record("example", skill="geometry", topic="geometry.measurement", key="rect",
                 label="Rectangle", status="correct")
    response = http.get("/learners/example/progress.csv")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert "attachment" in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert rows[0]["topic"] == "geometry.measurement" and rows[0]["correct"] == "1"
    assert http.get("/learners/example/progress.csv?skill=algebra").text.count("\n") == 1


@pytest.mark.parametrize("suffix", ["progress", "progress.csv"])
def test_invalid_subject_and_learner_id_are_rejected(client, suffix):
    http, _ = client
    assert http.get(f"/learners/example/{suffix}?skill=bogus").status_code == 422
    assert http.get(f"/learners/INVALID/{suffix}").status_code == 422


def test_csv_quotes_commas_and_disables_formula_cells():
    row = dict(topic="geometry.measurement", label=' =SUM(1,2)', attempts=1, correct=1,
               independent_correct=1, assisted_correct=0, hints_used=0,
               support="full", last_verified=None)
    result = list(csv.DictReader(io.StringIO(progress_csv({"topics": [row]}))))
    assert result[0]["label"] == "' =SUM(1,2)"


@pytest.mark.asyncio
async def test_mcp_and_http_share_verified_progress(client):
    http, _ = client
    assert await tools.get_learner_progress("example") == http.get("/learners/example/progress").json()
    assert (await tools.get_learner_progress("../escape"))["status"] == "unsupported"
