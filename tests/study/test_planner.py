from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from tutoring.study.api import create_router
from tutoring.study.collections import CollectionStore
from tutoring.study.database import StudyConflict, StudyDatabase
from tutoring.study.planner import PlannerStore
from tutoring.study.quizzes import QuizStore


OWNER = "planner-learner"


@pytest.fixture
def setup_plan(study_db):
    collection = CollectionStore(study_db).create(OWNER, {"title": "Warm up", "item_ids": ["linear-01"]})
    planner = PlannerStore(study_db)
    plan = planner.create(OWNER, "2026-11-23", "My first week")
    return planner, plan, collection


def add(setup_plan, **kwargs):
    planner, plan, collection = setup_plan
    return planner.add(OWNER, plan["id"], plan["revision"],
                       {"collection_id": collection["id"], "day": 0, "minutes": 20, **kwargs})


def test_plan_creation_is_unique_per_learner_and_monday(setup_plan):
    planner, plan, _ = setup_plan
    assert plan["summary"]["tasks"] == 0 and len(plan["days"]) == 7
    assert plan["days"][6]["date"] == "2026-11-29"
    with pytest.raises(StudyConflict):
        planner.create(OWNER, "2026-11-23")
    with pytest.raises(ValueError):
        planner.create(OWNER, "2026-11-24")
    assert planner.create("different-learner", "2026-11-23")["id"] != plan["id"]


def test_add_edit_and_remove_sessions_update_totals(setup_plan):
    planner, _, collection = setup_plan
    plan = add(setup_plan, day=2, note="Review fractions")
    task = plan["tasks"][0]
    assert task["date"] == "2026-11-25" and task["collection_title"] == "Warm up"
    assert plan["summary"]["planned_minutes"] == 20
    plan = planner.edit_task(OWNER, plan["id"], task["id"], plan["revision"],
        {"collection_id": collection["id"], "day": 4, "minutes": 35, "note": "Moved"})
    assert plan["tasks"][0]["day"] == 4 and plan["summary"]["planned_minutes"] == 35
    plan = planner.remove(OWNER, plan["id"], task["id"], plan["revision"])
    assert plan["tasks"] == [] and plan["summary"]["planned_minutes"] == 0


def test_completion_is_self_reported_and_can_be_undone(setup_plan):
    planner, _, _ = setup_plan
    plan = add(setup_plan)
    task = plan["tasks"][0]
    plan = planner.complete(OWNER, plan["id"], task["id"], plan["revision"], True)
    assert plan["tasks"][0]["completion_source"] == "self_report"
    assert plan["summary"]["completed_planned_minutes"] == 20
    assert plan["summary"]["remaining_planned_minutes"] == 0
    plan = planner.complete(OWNER, plan["id"], task["id"], plan["revision"], False)
    assert plan["tasks"][0]["completed_at"] is None and plan["tasks"][0]["completion_source"] is None


def test_completed_tasks_cannot_be_silently_rescheduled(setup_plan):
    planner, _, collection = setup_plan
    plan = add(setup_plan)
    task = plan["tasks"][0]
    plan = planner.complete(OWNER, plan["id"], task["id"], plan["revision"], True)
    with pytest.raises(StudyConflict):
        planner.edit_task(OWNER, plan["id"], task["id"], plan["revision"],
                         {"collection_id": collection["id"], "day": 1, "minutes": 20})


def test_linked_quiz_requires_same_learner_collection_and_completed_status(setup_plan, study_db):
    planner, _, collection = setup_plan
    plan = add(setup_plan)
    task = plan["tasks"][0]
    quizzes = QuizStore(study_db)
    quiz = quizzes.start(OWNER, collection["id"])
    with pytest.raises(StudyConflict):
        planner.complete(OWNER, plan["id"], task["id"], plan["revision"], True, quiz["id"])
    quizzes.finish(OWNER, quiz["id"], 0)
    plan = planner.complete(OWNER, plan["id"], task["id"], plan["revision"], True, quiz["id"])
    assert plan["tasks"][0]["quiz_id"] == quiz["id"]
    assert plan["tasks"][0]["completion_source"] == "quiz"
    with pytest.raises(ValueError):
        planner.complete(OWNER, plan["id"], task["id"], plan["revision"], False, quiz["id"])
    other = CollectionStore(study_db).create(OWNER, {"title": "Other", "item_ids": ["linear-02"]})
    unrelated = quizzes.start(OWNER, other["id"])
    quizzes.finish(OWNER, unrelated["id"], 0)
    with pytest.raises(StudyConflict):
        planner.complete(OWNER, plan["id"], task["id"], plan["revision"], True, unrelated["id"])


def test_copy_week_resets_completion_and_quiz_references(setup_plan):
    planner, _, _ = setup_plan
    plan = add(setup_plan)
    plan = planner.complete(OWNER, plan["id"], plan["tasks"][0]["id"], plan["revision"], True)
    copied = planner.copy_week(OWNER, plan["id"], "2026-11-30")
    assert copied["revision"] == 0 and copied["id"] != plan["id"]
    assert copied["tasks"][0]["id"] != plan["tasks"][0]["id"]
    assert copied["tasks"][0]["quiz_id"] is None and not copied["tasks"][0]["completed"]
    assert copied["summary"]["completed"] == 0
    with pytest.raises(StudyConflict):
        planner.copy_week(OWNER, plan["id"], "2026-11-30")


def test_archived_collections_remain_visible_but_cannot_be_newly_scheduled(setup_plan, study_db):
    planner, _, collection = setup_plan
    plan = add(setup_plan)
    CollectionStore(study_db).archive(OWNER, collection["id"], 0, True)
    assert planner.get(OWNER, plan["id"])["tasks"][0]["collection_archived"]
    with pytest.raises(StudyConflict):
        planner.add(OWNER, plan["id"], plan["revision"], {"collection_id": collection["id"], "day": 2})
    with pytest.raises(StudyConflict):
        planner.copy_week(OWNER, plan["id"], "2026-11-30")


def test_namespaces_revisions_and_wrong_plan_tasks_are_protected(setup_plan):
    planner, _, collection = setup_plan
    plan = add(setup_plan)
    task = plan["tasks"][0]
    with pytest.raises(StudyConflict):
        planner.remove(OWNER, plan["id"], task["id"], 0)
    with pytest.raises(KeyError):
        planner.get("different-learner", plan["id"])
    other = planner.create(OWNER, "2026-11-30")
    with pytest.raises(KeyError):
        planner.complete(OWNER, other["id"], task["id"], 0, True)
    assert planner.week(OWNER, "2026-12-07") is None
    assert planner.list("different-learner") == []


def test_schedule_survives_restart_and_renames_update_revision(setup_plan, study_db):
    planner, _, _ = setup_plan
    plan = add(setup_plan)
    plan = planner.rename(OWNER, plan["id"], plan["revision"], "  Exam practice  ")
    restored = PlannerStore(StudyDatabase(study_db.path)).get(OWNER, plan["id"])
    assert restored["title"] == "Exam practice" and restored["tasks"] == plan["tasks"]


def test_planner_api_returns_empty_week_and_supports_completion(study_db, setup_plan):
    _, plan, collection = setup_plan
    app = FastAPI()
    app.include_router(create_router(study_db))
    http = TestClient(app)
    base = f"/study/{OWNER}/plans"
    assert http.get(base + "/week/2026-12-07").json() is None
    response = http.post(base + f"/{plan['id']}/tasks", json={"revision": 0, "collection_id": collection["id"], "day": 1, "minutes": 25})
    assert response.status_code == 201
    current = response.json()
    task = current["tasks"][0]
    response = http.post(base + f"/{plan['id']}/tasks/{task['id']}/completion", json={"revision": current["revision"], "completed": True})
    assert response.status_code == 200 and response.json()["summary"]["completed"] == 1
    assert http.post(base, json={"week_start": "2026-11-24"}).status_code == 422
    assert http.get(base + "?limit=53").status_code == 422
    assert http.get(base + "/week/not-a-date").status_code == 422
