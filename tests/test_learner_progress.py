from copy import deepcopy

import pytest

from tutoring.learners import LearnerStore
from tutoring.progress import progress_summary


def record(store, topic, status="correct", key="first", **kwargs):
    return store.record("learner-123", skill=topic.split(".")[0], topic=topic,
                        key=key, label="Example", status=status, **kwargs)


def test_empty_summary_has_no_artificial_accuracy_or_created_record(tmp_path):
    store = LearnerStore(tmp_path)
    result = progress_summary(store, "learner-123")
    assert not result["exists"]
    assert result["totals"]["accuracy"] is None
    assert result["totals"]["independent_success_share"] is None
    assert result["subjects"] == [] and result["topics_practiced"] == 0
    assert not tmp_path.joinpath("learner-123").exists()


def test_totals_are_weighted_by_attempts_and_separate_assistance(tmp_path):
    store = LearnerStore(tmp_path)
    record(store, "geometry.measurement", key="g1")
    record(store, "algebra.one-step", "incorrect", key="a1")
    record(store, "algebra.one-step", "incorrect", key="a2")
    record(store, "algebra.one-step", key="a3", assisted_context=True)
    result = progress_summary(store, "learner-123")
    assert result["totals"]["attempts"] == 4
    assert result["totals"]["correct"] == 2
    assert result["totals"]["incorrect"] == 2
    assert result["totals"]["accuracy"] == .5
    assert result["totals"]["independent_correct"] == 1
    assert result["totals"]["assisted_correct"] == 1
    assert result["totals"]["independent_success_share"] == .5
    assert [r["skill"] for r in result["subjects"]] == ["algebra", "geometry"]


def test_filter_only_uses_requested_subject(tmp_path):
    store = LearnerStore(tmp_path)
    record(store, "geometry.measurement")
    result = progress_summary(store, "learner-123", "algebra")
    assert result["exists"] and result["totals"]["attempts"] == 0
    assert result["topics"] == []
    assert progress_summary(store, "learner-123", "geometry")["totals"]["correct"] == 1


def test_summary_is_read_only_and_does_not_share_mutable_state(tmp_path):
    store = LearnerStore(tmp_path)
    record(store, "geometry.measurement")
    before = store.path("learner-123").read_bytes()
    result = progress_summary(store, "learner-123")
    result["topics"][0]["correct"] = 999
    assert progress_summary(store, "learner-123")["totals"]["correct"] == 1
    assert store.path("learner-123").read_bytes() == before


def test_bad_ids_and_unknown_subjects_are_rejected(tmp_path):
    store = LearnerStore(tmp_path)
    for learner, skill in [("../escape", None), ("learner-123", "unknown")]:
        with pytest.raises(ValueError):
            progress_summary(store, learner, skill)


def test_ungraded_results_do_not_enter_progress(tmp_path):
    store = LearnerStore(tmp_path)
    record(store, "geometry.measurement", "invalid_input")
    assert progress_summary(store, "learner-123")["totals"]["attempts"] == 0
