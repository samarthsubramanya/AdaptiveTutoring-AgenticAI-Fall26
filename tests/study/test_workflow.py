"""Three features work together across HTTP calls and a process restart."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tutoring.study.api import create_router
from tutoring.study.database import StudyDatabase


def http(database):
    app = FastAPI()
    app.include_router(create_router(database))
    return TestClient(app)


def test_collection_quiz_plan_and_exports_share_one_persistent_workspace(study_db):
    client = http(study_db)
    base = "/study/integration-student"
    collection = client.post(base + "/collections", json={
        "title": "One step at a time", "item_ids": ["linear-01", "linear-02"], "tags": ["review"]
    }).json()
    plan = client.post(base + "/plans", json={"week_start": "2026-11-23", "title": "Revision week"}).json()
    plan = client.post(base + f"/plans/{plan['id']}/tasks", json={
        "revision": 0, "collection_id": collection["id"], "day": 1, "minutes": 15,
        "note": "Try without hints."
    }).json()
    quiz = client.post(base + "/quizzes", json={"collection_id": collection["id"], "shuffle": False, "minutes": 5}).json()
    assert "score" not in quiz
    endpoint = base + f"/quizzes/{quiz['id']}"
    for item_id, answer in [("linear-01", "6"), ("linear-02", "5")]:
        response = client.post(endpoint + "/answers", json={"revision": quiz["revision"], "item_id": item_id, "answer": answer})
        assert response.status_code == 200
        quiz = response.json()
    quiz = client.post(endpoint + "/finish", json={"revision": quiz["revision"]}).json()
    assert quiz["score"]["percent"] == 100
    task_id = plan["tasks"][0]["id"]
    plan = client.post(base + f"/plans/{plan['id']}/tasks/{task_id}/completion", json={
        "revision": plan["revision"], "completed": True, "quiz_id": quiz["id"]
    }).json()
    assert plan["summary"]["completed"] == 1
    assert plan["tasks"][0]["completion_source"] == "quiz"
    restarted = http(StudyDatabase(study_db.path, clock=study_db.clock))
    assert restarted.get(endpoint).json()["score"]["correct"] == 2
    restored_plan = restarted.get(base + f"/plans/{plan['id']}").json()
    assert restored_plan["tasks"][0]["quiz_id"] == quiz["id"]
    overview = restarted.get(base + "/overview").json()
    assert overview["planning"]["completed_sessions"] == 1
    assert overview["performance"]["percent"] == 100
    report = restarted.get(base + "/export").json()
    assert report["collections"][0]["title"] == collection["title"]
    assert report["plans"][0]["summary"]["completed"] == 1
    assert "BEGIN:VEVENT" in restarted.get(base + f"/plans/{plan['id']}/calendar.ics").text
    copied = restarted.post(base + f"/plans/{plan['id']}/copy", json={"week_start": "2026-11-30"}).json()
    assert not copied["tasks"][0]["completed"]
    assert copied["tasks"][0]["quiz_id"] is None
    assert restarted.get("/study/different-student/overview").json()["planning"]["sessions"] == 0
    assert not list(study_db.path.parent.rglob("STUDENT.md"))
