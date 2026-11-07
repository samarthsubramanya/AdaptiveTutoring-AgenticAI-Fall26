import json

import pytest

from second_brain.audit import MAX_DOCUMENT_BYTES, audit_vault


def test_reports_both_corpora_without_instruction_bodies_or_absolute_paths(corpus):
    before = {str(p): p.read_bytes() for p in corpus.root.rglob("*.md")}
    report = audit_vault(corpus.root)
    assert report["ok"] and report["complete"]
    assert report["checked"] == report["valid"] == 2
    assert {row["role"] for row in report["skills"]} == {"worker", "supervisor"}
    assert all(row["instruction_characters"] > 0 for row in report["skills"])
    serialized = json.dumps(report)
    assert str(corpus.root) not in serialized
    assert "Use a careful procedure" not in serialized
    assert before == {str(p): p.read_bytes() for p in corpus.root.rglob("*.md")}


@pytest.mark.parametrize("limit", [True, 0, -1, 1001, "2"])
def test_invalid_bounds_are_rejected(corpus, limit):
    with pytest.raises(ValueError):
        audit_vault(corpus.root, max_skills=limit)


@pytest.mark.parametrize("limit, role", [(1, "worker"), (2, "supervisor")])
def test_truncation_is_explicit_and_does_not_claim_missing_relationships(corpus, limit, role):
    corpus.add(related=["coding.second"])
    corpus.add("second")
    report = audit_vault(corpus.root, max_skills=limit)
    assert not report["complete"] and report["checked"] == limit
    assert any(issue["code"] == "audit_truncated" and issue["role"] == role for issue in report["issues"])
    assert not any(issue["code"] == "unresolved_related" for issue in report["issues"])


@pytest.mark.parametrize("payload", [b"\xff", b"no frontmatter", b"---\nname: broken\n---\nBody"])
def test_malformed_notes_are_errors_without_raw_document_disclosure(corpus, payload):
    corpus.add().write_bytes(payload)
    report = audit_vault(corpus.root)
    assert not report["ok"] and report["errors"] >= 1
    assert next(row for row in report["skills"] if row["role"] == "worker")["status"] == "error"


def test_empty_and_missing_navigation_are_diagnosed(corpus):
    (corpus.root / "skills/REGISTRY.md").write_text(" ", encoding="utf-8")
    (corpus.root / "skills/coding/DOMAIN.md").unlink()
    codes = {issue["code"] for issue in audit_vault(corpus.root)["issues"]}
    assert {"empty_index", "unreadable_index"} <= codes


def test_missing_library_returns_a_report_without_creating_it(tmp_path):
    root = tmp_path / "missing"
    report = audit_vault(root)
    assert not report["ok"] and report["checked"] == 0
    assert report["errors"] == 2 and not root.exists()


def test_missing_and_oversized_canonical_documents_are_bounded(corpus):
    corpus.add("missing").unlink()
    corpus.add("large").write_bytes(b"x" * (MAX_DOCUMENT_BYTES + 1))
    report = audit_vault(corpus.root)
    assert {"unreadable_document", "document_too_large"} <= {i["code"] for i in report["issues"]}


def test_related_links_are_warnings_and_do_not_invalidate_a_loaded_method(corpus):
    corpus.add(related=["research.absent"])
    report = audit_vault(corpus.root)
    row = next(row for row in report["skills"] if row["id"] == "coding.first")
    assert row["valid"] and row["status"] == "warning"
    assert report["ok"] and report["warnings"] == 1


def test_cross_domain_related_methods_can_be_resolved(corpus):
    corpus.add(related=["research.search"])
    corpus.add("search", domain="research")
    assert not audit_vault(corpus.root)["issues"]


def test_declared_tool_limits_are_metadata_not_executed_calls(corpus):
    corpus.add(limits={"shell": 3})
    report = audit_vault(corpus.root)
    row = next(row for row in report["skills"] if row["id"] == "coding.first")
    assert row["tool_limits"] == {"shell": 3}


def test_hidden_directories_are_not_part_of_the_method_library(corpus):
    hidden = corpus.root / "skills/.private/secret/secret.md"
    hidden.parent.mkdir(parents=True)
    hidden.write_text("private body", encoding="utf-8")
    assert audit_vault(corpus.root)["checked"] == 2


def test_outside_resolved_documents_are_not_loaded(corpus, monkeypatch):
    from pathlib import Path
    document = corpus.add()
    original = Path.resolve
    def resolved(value, *args, **kwargs):
        return corpus.root.parent / "private.md" if value == document else original(value, *args, **kwargs)
    monkeypatch.setattr(Path, "resolve", resolved)
    assert any(issue["code"] == "outside_corpus" for issue in audit_vault(corpus.root)["issues"])
