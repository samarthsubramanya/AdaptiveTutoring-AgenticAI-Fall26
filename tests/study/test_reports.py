import csv
import io
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from tutoring.study.api import create_router
from tutoring.study.collections import CollectionStore
from tutoring.study.database import StudyConflict
from tutoring.study.planner import PlannerStore
from tutoring.study.quizzes import QuizStore
from tutoring.study.reports import StudyReports, _fold_calendar_line, plan_calendar, plan_csv, quiz_csv, safe_csv

OWNER = "report-learner"


@pytest.fixture
def workspace(study_db):
    collections = CollectionStore(study_db)
    quizzes = QuizStore(study_db)
    planner = PlannerStore(study_db)
    row = collections.create(OWNER, {"title": "Practice, with π", "item_ids": ["linear-01", "linear-02"]})
    return collections, quizzes, planner, row


def test_empty_summary_has_no_made_up_accuracy(study_db):
    result = StudyReports(study_db).overview(OWNER)
    assert result["performance"]["percent"] is None
    assert result["planning"]["sessions"] == 0
    assert result["collections"] == {"active": 0, "archived": 0}
    assert result["trend"] == []


def test_summary_separates_active_abandoned_and_scored_quizzes(study_db, workspace):
    _, quizzes, planner, collection = workspace
    submitted = quizzes.start(OWNER, collection["id"], shuffle=False)
    quizzes.answer(OWNER, submitted["id"], 0, "linear-01", "6")
    quizzes.finish(OWNER, submitted["id"], 1)
    abandoned = quizzes.start(OWNER, collection["id"])
    quizzes.finish(OWNER, abandoned["id"], 0, abandon=True)
    quizzes.start(OWNER, collection["id"])
    plan = planner.create(OWNER, "2026-11-23")
    planner.add(OWNER, plan["id"], 0, {"collection_id": collection["id"], "day": 0, "minutes": 25})
    result = StudyReports(study_db).overview(OWNER)
    assert result["quizzes"] == {"active": 1, "completed": 1, "expired": 0, "abandoned": 1}
    assert result["performance"]["quizzes"] == 1 and result["performance"]["questions"] == 2
    assert result["performance"]["percent"] == 50
    assert result["planning"]["planned_minutes"] == 25
    assert result["performance"]["topics"][0]["unanswered"] == 1
    assert StudyReports(study_db).overview("someone-else")["collections"]["active"] == 0


def test_report_export_is_scoped_and_preserves_saved_answers(study_db, workspace):
    _, quizzes, _, collection = workspace
    quiz = quizzes.start(OWNER, collection["id"])
    quizzes.answer(OWNER, quiz["id"], 0, "linear-01", "6")
    export = StudyReports(study_db).export(OWNER)
    assert export["kind"] == "kernel.study-report" and export["format_version"] == 1
    assert len(export["collections"]) == 1 and export["quizzes"][0]["answered"] == 1
    assert StudyReports(study_db).export("someone-else")["quizzes"] == []


def test_quiz_csv_cannot_export_grading_during_active_quiz(workspace):
    _, quizzes, _, collection = workspace
    quiz = quizzes.start(OWNER, collection["id"], shuffle=False)
    with pytest.raises(StudyConflict):
        quiz_csv(quiz)
    quiz = quizzes.finish(OWNER, quiz["id"], 0)
    rows = list(csv.DictReader(io.StringIO(quiz_csv(quiz))))
    assert rows[0]["status"] == "unanswered" and rows[1]["saved_answer"] == ""


def test_csv_quotes_special_characters_and_disables_formula_text():
    output = safe_csv(["note", "answer"], [["π,\nquote\"", " =SUM(1,2)"]])
    result = list(csv.DictReader(io.StringIO(output)))[0]
    assert result["note"] == "π,\nquote\""
    assert result["answer"] == "' =SUM(1,2)"


def test_calendar_has_stable_uids_all_day_bounds_and_escaped_notes(workspace):
    _, _, planner, collection = workspace
    plan = planner.create(OWNER, "2026-11-23", "Review; then, practice")
    plan = planner.add(OWNER, plan["id"], 0, {"collection_id": collection["id"], "day": 6, "minutes": 30,
                                         "note": "First line\nBEGIN:VEVENT\nπ"})
    text = plan_calendar(plan)
    assert text.startswith("BEGIN:VCALENDAR\r\n") and text.endswith("END:VCALENDAR\r\n")
    assert "DTSTART;VALUE=DATE:20261129" in text and "DTEND;VALUE=DATE:20261130" in text
    assert text.count("\r\nBEGIN:VEVENT\r\n") == 1
    assert "Review\\; then\\, practice" in text
    assert plan_calendar(plan) == text
    assert list(csv.DictReader(io.StringIO(plan_csv(plan))))[0]["target_minutes"] == "30"


def test_calendar_folding_respects_utf8_octets_and_can_be_unfolded():
    original = "DESCRIPTION:" + "π🌱" * 80
    folded = _fold_calendar_line(original)
    assert all(len(line.encode("utf-8")) <= 75 for line in folded.split("\r\n"))
    assert folded.replace("\r\n ", "") == original


def test_http_export_routes_have_download_headers_and_no_store(study_db, workspace):
    _, quizzes, planner, collection = workspace
    quiz = quizzes.start(OWNER, collection["id"])
    plan = planner.create(OWNER, "2026-11-23")
    app = FastAPI()
    app.include_router(create_router(study_db))
    http = TestClient(app)
    base = f"/study/{OWNER}"
    assert http.get(base + f"/quizzes/{quiz['id']}/results.csv").status_code == 409
    quizzes.finish(OWNER, quiz["id"], 0)
    for suffix in ["/export", f"/quizzes/{quiz['id']}/results.csv", f"/plans/{plan['id']}/schedule.csv", f"/plans/{plan['id']}/calendar.ics"]:
        response = http.get(base + suffix)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert "attachment" in response.headers["content-disposition"]
    assert http.get("/study/different-learner/plans/" + plan["id"] + "/calendar.ics").status_code == 404
