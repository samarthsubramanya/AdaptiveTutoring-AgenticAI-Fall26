from datetime import datetime
import json
import sqlite3

import pytest
from pydantic import ValidationError

from tutoring.study.catalog import catalog, public_item, snapshot_item
from tutoring.study.database import StudyConflict, StudyDatabase, encoded, learner_id, revision_matches
from tutoring.study.models import CollectionInput, PlanStart, QuizAnswer, QuizStart, TaskAdd


def test_catalog_reuses_existing_bank_without_exposing_answer_keys():
    result = catalog()
    assert result["total"] >= 50
    assert set(result["skills"]) == {"algebra", "geometry", "statistics", "inequalities", "linear_systems"}
    for item in result["items"]:
        assert item["prompt"] and item["answer_format"] and item["topic_label"]
        assert not {"spec", "hints", "solution", "answer"} & item.keys()
    assert sum(topic["count"] for topic in result["topics"]) == result["total"]


def test_catalog_filters_combine_and_search_ignores_case():
    assert catalog(skill="algebra")["total"] == 8
    result = catalog(query="MEAN", skill="statistics", topic="statistics.center")
    assert result["items"]
    assert all(item["skill"] == "statistics" for item in result["items"])
    assert catalog(query="a word that does not exist")["items"] == []
    assert catalog(skill="not-a-subject")["items"] == []


def test_snapshots_are_deep_copies():
    one = snapshot_item("stats-center-1")
    one["spec"]["values"][0] = "999"
    assert snapshot_item("stats-center-1")["spec"]["values"][0] == "1"
    with pytest.raises(ValueError, match="catalogue"):
        snapshot_item("../../private")


@pytest.mark.parametrize("identifier", ["", "a", "Astudent", "../secret", "contains space", "x" * 41, None])
def test_learner_identifiers_cannot_escape_namespaces(identifier):
    with pytest.raises(ValueError):
        learner_id(identifier)


def test_schema_is_persistent_and_connections_close(study_db):
    with study_db.connect() as connection:
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"collections", "quizzes", "quiz_answers", "plans", "plan_tasks"} <= names
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")
    with StudyDatabase(study_db.path).connect() as again:
        assert again.execute("SELECT COUNT(*) FROM collections").fetchone()[0] == 0


def test_transactions_rollback_after_failed_operations(study_db):
    with pytest.raises(RuntimeError):
        with study_db.connect() as connection:
            connection.execute("INSERT INTO plans VALUES (?, ?, ?, ?, ?, ?, ?)",
                               ("test", "learner-1", "2026-11-23", "Test", 0, "now", "now"))
            raise RuntimeError("interrupted")
    with study_db.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM plans").fetchone()[0] == 0


def test_foreign_keys_prevent_orphaned_answers(study_db):
    with pytest.raises(sqlite3.IntegrityError):
        with study_db.connect() as connection:
            connection.execute("INSERT INTO quiz_answers VALUES (?, ?, ?, ?, ?)",
                               ("missing", "linear-01", "6", "{}", "now"))


def test_table_identifiers_are_never_taken_from_clients(study_db):
    with study_db.connect() as connection:
        with pytest.raises(ValueError):
            study_db.require(connection, "collections; DROP TABLE plans", "learner-1", "anything")


def test_scoped_lookup_cannot_read_another_learners_plan(study_db):
    with study_db.connect() as connection:
        connection.execute("INSERT INTO plans VALUES (?, ?, ?, ?, ?, ?, ?)",
                           ("plan-1", "learner-1", "2026-11-23", "Personal", 0, "now", "now"))
        with pytest.raises(KeyError):
            study_db.require(connection, "plans", "learner-2", "plan-1")
        assert study_db.require(connection, "plans", "learner-1", "plan-1")["title"] == "Personal"


def test_revision_checks_require_exact_integers():
    revision_matches({"revision": 2}, 2)
    for stale in (1, 3, True, "2", None):
        with pytest.raises(StudyConflict):
            revision_matches({"revision": 2}, stale)


def test_clock_must_be_timezone_aware(tmp_path):
    with pytest.raises(ValueError, match="timezone"):
        StudyDatabase(tmp_path / "clock.db", clock=lambda: datetime(2026, 1, 1)).now()


def test_json_encoding_keeps_unicode_without_executing_text():
    original = {"note": "π and =HYPERLINK(unsafe)", "items": [1, 2]}
    assert json.loads(encoded(original)) == original
    assert "π" in encoded(original)


def test_collection_validation_preserves_order_and_normalizes_tags():
    body = CollectionInput(title="  Review  ", item_ids=["linear-02", "linear-01"], tags=["Math", "MATH", "review"])
    assert body.title == "Review" and body.tags == ["math", "review"]
    assert body.item_ids == ["linear-02", "linear-01"]


@pytest.mark.parametrize("data", [
    {"title": " ", "item_ids": ["linear-01"]},
    {"title": "Test", "item_ids": []},
    {"title": "Test", "item_ids": ["linear-01", "linear-01"]},
    {"title": "Test", "item_ids": [str(i) for i in range(31)]},
    {"title": "Test", "item_ids": ["linear-01"], "tags": ["x" * 25]},
    {"title": "Test", "item_ids": ["linear-01"], "learner": "other"},
])
def test_collection_models_reject_invalid_or_injected_fields(data):
    with pytest.raises(ValidationError):
        CollectionInput.model_validate(data)


def test_plans_require_a_monday_and_tasks_have_bounded_durations():
    assert str(PlanStart(week_start="2026-11-23").week_start) == "2026-11-23"
    with pytest.raises(ValidationError):
        PlanStart(week_start="2026-11-24")
    for field in ({"day": 7}, {"minutes": 4}, {"minutes": 121}, {"revision": True}):
        payload = {"collection_id": "abc", "day": 0, "minutes": 20, "revision": 0, **field}
        with pytest.raises(ValidationError):
            TaskAdd.model_validate(payload)


def test_quiz_models_disallow_client_grades_and_oversized_answers():
    with pytest.raises(ValidationError):
        QuizAnswer(revision=0, item_id="linear-01", answer="6", correct=True)
    with pytest.raises(ValidationError):
        QuizAnswer(revision=0, item_id="linear-01", answer="x" * 301)
    with pytest.raises(ValidationError):
        QuizStart(collection_id="abc", minutes=0)
    assert QuizStart(collection_id="abc", minutes=None).minutes is None
