from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from api import skills

app = FastAPI()
app.include_router(skills.router)
client = TestClient(app)


def test_search_and_pagination():
    full = client.get("/skills").json()
    assert full["total"] >= 19
    assert client.get("/skills?limit=2&offset=1").json()["items"] == full["items"][1:3]
    empty = client.get("/skills?offset=10000").json()
    assert empty["items"] == [] and empty["total"] == full["total"]


def test_combined_filters_and_domains_route():
    result = client.get("/skills", params={"q": "polynomial", "domain": "math", "tool": "verify_symbolic_answer"})
    assert result.status_code == 200 and result.json()["items"]
    assert all(r["domain"] == "math" for r in result.json()["items"])
    assert any(r["domain"] == "math" for r in client.get("/skills/domains").json())


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "limit=oops"])
def test_bad_pagination_is_rejected(query):
    assert client.get("/skills?" + query).status_code == 422


def test_detail_and_unknown_skill():
    response = client.get("/skills/algebra")
    assert response.status_code == 200
    assert response.json()["instructions"]
    assert "path" not in response.json()
    assert client.get("/skills/does-not-exist").status_code == 404


def test_missing_prompt_returns_service_error_without_filesystem_path(monkeypatch):
    def missing(name):
        raise FileNotFoundError("C:/private/location/prompt.md")
    monkeypatch.setattr(skills, "skill_detail", missing)
    response = client.get("/skills/algebra")
    assert response.status_code == 503
    assert "private" not in response.text


def test_api_app_includes_discovery_router():
    from api.app import app as main
    assert TestClient(main).get("/skills").status_code == 200


def test_invalid_utf8_prompt_is_unavailable_instead_of_missing(monkeypatch):
    def unreadable(name):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
    monkeypatch.setattr(skills, "skill_detail", unreadable)
    response = client.get("/skills/algebra")
    assert response.status_code == 503
    assert response.json()["detail"] == "Skill instructions are unavailable."
