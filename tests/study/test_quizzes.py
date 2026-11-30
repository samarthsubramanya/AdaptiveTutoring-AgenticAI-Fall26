from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from tutoring.study.api import create_router
from tutoring.study.collections import CollectionStore
from tutoring.study.database import StudyConflict, StudyDatabase
from tutoring.study.quizzes import QuizStore


OWNER = "quiz-learner"


@pytest.fixture
def setup_quiz(study_db):
    collection = CollectionStore(study_db).create(OWNER, {"title": "Two questions", "item_ids": ["linear-01", "linear-02"]})
    return QuizStore(study_db), collection


def start(setup_quiz, **kwargs):
    quizzes, collection = setup_quiz
    return quizzes.start(OWNER, collection["id"], shuffle=False, **kwargs)


def test_start_snapshots_collection_and_hides_scores_until_finished(setup_quiz):
    state = start(setup_quiz)
    assert state["status"] == "active" and state["total"] == 2
    assert [item["id"] for item in state["items"]] == ["linear-01", "linear-02"]
    assert "score" not in state and "topics" not in state
    assert all("verification" not in item and "spec" not in item and "hints" not in item for item in state["items"])
    assert state["remaining_seconds"] == 900


def test_answers_are_persisted_but_feedback_is_hidden_until_submit(setup_quiz, study_db):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    state = quizzes.answer(OWNER, state["id"], state["revision"], "linear-01", "6")
    assert state["answered"] == 1 and state["revision"] == 1
    assert state["items"][0]["answer"] == "6" and "verification" not in state["items"][0]
    state = quizzes.answer(OWNER, state["id"], state["revision"], "linear-02", "0")
    state = quizzes.finish(OWNER, state["id"], state["revision"])
    assert state["score"] == {"correct": 1, "incorrect": 1, "unanswered": 0, "percent": 50.0}
    assert state["items"][0]["verification"]["status"] == "correct"
    assert QuizStore(StudyDatabase(study_db.path)).get(OWNER, state["id"])["score"] == state["score"]


def test_saved_answers_can_change_before_finish_but_only_latest_counts(setup_quiz):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    state = quizzes.answer(OWNER, state["id"], 0, "linear-01", "0")
    state = quizzes.answer(OWNER, state["id"], 1, "linear-01", "6")
    assert state["answered"] == 1
    final = quizzes.finish(OWNER, state["id"], 2)
    assert final["score"]["correct"] == 1 and final["score"]["unanswered"] == 1
    assert final["topics"][0] == {"topic": "algebra.one-step", "total": 2, "correct": 1, "unanswered": 1}


def test_invalid_answers_never_increment_revision_or_turn_into_wrong_grades(setup_quiz):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    for answer in ["", "  ", "not a number", "1/0", "x" * 301]:
        with pytest.raises(ValueError):
            quizzes.answer(OWNER, state["id"], 0, "linear-01", answer)
    latest = quizzes.get(OWNER, state["id"])
    assert latest["revision"] == 0 and latest["answered"] == 0


def test_wrong_problem_and_stale_revisions_are_rejected(setup_quiz):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    with pytest.raises(ValueError):
        quizzes.answer(OWNER, state["id"], 0, "linear-05", "3/2")
    quizzes.answer(OWNER, state["id"], 0, "linear-01", "6")
    with pytest.raises(StudyConflict):
        quizzes.answer(OWNER, state["id"], 0, "linear-02", "5")
    with pytest.raises(StudyConflict):
        quizzes.finish(OWNER, state["id"], 0)


def test_expiry_uses_server_time_even_after_restart(setup_quiz, study_db, clock):
    quizzes, _ = setup_quiz
    state = start(setup_quiz, minutes=1)
    quizzes.answer(OWNER, state["id"], 0, "linear-01", "6")
    clock.advance(minutes=2)
    restored = QuizStore(StudyDatabase(study_db.path, clock=clock)).get(OWNER, state["id"])
    assert restored["status"] == "expired" and restored["remaining_seconds"] == 0
    assert restored["score"]["correct"] == 1 and restored["score"]["unanswered"] == 1
    with pytest.raises(StudyConflict):
        quizzes.answer(OWNER, state["id"], restored["revision"], "linear-02", "5")


def test_grading_that_crosses_deadline_cannot_be_saved(setup_quiz, clock):
    quizzes, _ = setup_quiz
    state = start(setup_quiz, minutes=1)
    from tutoring.study.quizzes import evaluate as real_evaluate
    def delayed(*args):
        result = real_evaluate(*args)
        clock.advance(minutes=2)
        return result
    with patch("tutoring.study.quizzes.evaluate", delayed):
        with pytest.raises(StudyConflict):
            quizzes.answer(OWNER, state["id"], 0, "linear-01", "6")
    result = quizzes.get(OWNER, state["id"])
    assert result["status"] == "expired" and result["answered"] == 0


def test_untimed_quizzes_do_not_expire(setup_quiz, clock):
    quizzes, _ = setup_quiz
    state = start(setup_quiz, minutes=None)
    clock.advance(days=90)
    assert quizzes.get(OWNER, state["id"])["status"] == "active"
    assert state["deadline"] is None and state["remaining_seconds"] is None


def test_finished_quiz_is_immutable_and_finish_is_idempotent(setup_quiz):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    final = quizzes.finish(OWNER, state["id"], 0)
    repeat = quizzes.finish(OWNER, state["id"], 0)
    assert repeat == final
    with pytest.raises(StudyConflict):
        quizzes.answer(OWNER, state["id"], final["revision"], "linear-01", "6")
    assert final["score"]["unanswered"] == 2


def test_abandon_keeps_saved_work_and_reports_explicit_status(setup_quiz):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    final = quizzes.finish(OWNER, state["id"], 0, abandon=True)
    assert final["status"] == "abandoned"
    assert quizzes.list(OWNER, status="active") == []
    assert quizzes.list(OWNER, status="abandoned")[0]["id"] == state["id"]


def test_collection_edits_and_archives_do_not_rewrite_existing_quiz(setup_quiz, study_db):
    quizzes, collection = setup_quiz
    state = start(setup_quiz)
    collections = CollectionStore(study_db)
    collections.edit(OWNER, collection["id"], 0, {"title": "Changed", "item_ids": ["linear-03"]})
    collections.archive(OWNER, collection["id"], 1, True)
    restored = quizzes.get(OWNER, state["id"])
    assert restored["title"] == "Two questions" and restored["total"] == 2
    with pytest.raises(StudyConflict):
        quizzes.start(OWNER, collection["id"])


def test_quizzes_never_write_adaptive_learner_evidence(setup_quiz, study_db):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    state = quizzes.answer(OWNER, state["id"], 0, "linear-01", "6")
    quizzes.finish(OWNER, state["id"], state["revision"])
    assert not list(study_db.path.parent.rglob("STUDENT.md"))


def test_learner_namespace_is_checked_for_quiz_reads_and_writes(setup_quiz):
    quizzes, _ = setup_quiz
    state = start(setup_quiz)
    for operation in [lambda: quizzes.get("different-learner", state["id"]),
                      lambda: quizzes.answer("different-learner", state["id"], 0, "linear-01", "6"),
                      lambda: quizzes.finish("different-learner", state["id"], 0)]:
        with pytest.raises(KeyError):
            operation()
    assert quizzes.list("different-learner") == []


def test_quiz_api_hides_scores_and_rejects_client_grades(study_db, setup_quiz):
    _, collection = setup_quiz
    app = FastAPI()
    app.include_router(create_router(study_db))
    client = TestClient(app)
    base = f"/study/{OWNER}/quizzes"
    state = client.post(base, json={"collection_id": collection["id"], "shuffle": False}).json()
    endpoint = base + f"/{state['id']}"
    bad = client.post(endpoint + "/answers", json={"revision": 0, "item_id": "linear-01", "answer": "6", "correct": True})
    assert bad.status_code == 422
    accepted = client.post(endpoint + "/answers", json={"revision": 0, "item_id": "linear-01", "answer": "6"})
    assert accepted.status_code == 200 and "score" not in accepted.json()
    final = client.post(endpoint + "/finish", json={"revision": 1})
    assert final.status_code == 200 and final.json()["score"]["correct"] == 1
    assert client.get(base + "?status=completed").json()[0]["status"] == "completed"
    assert client.get(base + "?status=unknown").status_code == 422


@pytest.mark.parametrize("item_id,answer", [
    ("linear-05", "3/2"),
    ("stats-center-1", "3"),
    ("stats-spread-1", "8/3"),
    ("ineq-linear-1", "(-inf, 3]"),
    ("ineq-quadratic-1", "(-inf, -1] U [1, inf)"),
    ("geo-measure-1", "12"),
    ("geo-pythagoras-1", "5"),
    ("geo-coordinate-1", "5"),
    ("geo-angles-1", "89"),
    ("systems-1", "(1, 2)"),
])
def test_quiz_uses_shared_verifiers_across_every_supported_subject(study_db, item_id, answer):
    collection = CollectionStore(study_db).create(OWNER, {"title": "Subject check", "item_ids": [item_id]})
    quizzes = QuizStore(study_db)
    state = quizzes.start(OWNER, collection["id"])
    state = quizzes.answer(OWNER, state["id"], 0, item_id, answer)
    result = quizzes.finish(OWNER, state["id"], state["revision"])
    assert result["score"]["correct"] == 1


def test_active_quiz_limit_releases_after_submission(setup_quiz):
    quizzes, collection = setup_quiz
    sessions = [quizzes.start(OWNER, collection["id"]) for _ in range(10)]
    with pytest.raises(StudyConflict):
        quizzes.start(OWNER, collection["id"])
    quizzes.finish(OWNER, sessions[0]["id"], 0)
    assert quizzes.start(OWNER, collection["id"])["status"] == "active"
