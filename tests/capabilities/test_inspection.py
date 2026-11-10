import csv
import io
import json

import pytest

from second_brain.audit import audit_vault
from second_brain.inspection import audit_csv, configured_vault, inspect_method, library_page


def test_search_combines_words_role_and_domain_without_prompt_bodies(corpus):
    corpus.add("second", domain="research")
    result = library_page(corpus.root, "METHOD SECOND", role="worker", domain="research")
    assert result["total"] == 1 and result["items"][0]["id"] == "research.second"
    assert "Use a careful procedure" not in json.dumps(result)
    assert result["domains"] == ["coding", "research"]


def test_pages_have_stable_order_and_out_of_range_offsets_are_empty(corpus):
    corpus.add("zero")
    corpus.add("last")
    whole = library_page(corpus.root)
    assert library_page(corpus.root, offset=1, limit=2)["items"] == whole["items"][1:3]
    assert library_page(corpus.root, offset=999)["total"] == 4
    assert not library_page(corpus.root, offset=999)["items"]


@pytest.mark.parametrize("kwargs", [
    {"query": None}, {"query": "x" * 201}, {"role": "root"}, {"status": "missing"},
    {"domain": 3}, {"offset": -1}, {"offset": True}, {"limit": True}, {"limit": 0}, {"limit": 101},
])
def test_bad_search_arguments_have_actionable_errors(corpus, kwargs):
    with pytest.raises(ValueError):
        library_page(corpus.root, **kwargs)


def test_inspection_connects_outgoing_and_incoming_related_links(corpus):
    corpus.add(related=["coding.second", "research.absent"])
    corpus.add("second")
    first = inspect_method(corpus.root, "coding.first")
    assert first["found"] and not first["authority_changed"]
    assert [row["available"] for row in first["related"]] == [True, False]
    assert inspect_method(corpus.root, "coding.second")["referenced_by"] == ["coding.first"]


def test_missing_inspection_never_resolves_an_arbitrary_path(corpus):
    result = inspect_method(corpus.root, "../../.env")
    assert not result["found"] and result["method"] is None
    assert not result["authority_changed"]
    assert not inspect_method(corpus.root, "supervisor.coding")["found"]
    assert inspect_method(corpus.root, "supervisor.coding", role="supervisor")["found"]


@pytest.mark.parametrize("identifier", [None, "", " ", "x" * 161])
def test_bad_inspection_identifiers_are_rejected(corpus, identifier):
    with pytest.raises(ValueError):
        inspect_method(corpus.root, identifier)


def test_health_filter_exposes_validation_failures(corpus):
    corpus.add().write_bytes(b"invalid")
    page = library_page(corpus.root, status="error")
    assert page["total"] == 1 and page["items"][0]["id"] == "coding.first"
    assert page["audit"]["errors"] > 0


def test_csv_covers_healthy_rows_and_global_navigation_issues(corpus):
    (corpus.root / "skills/REGISTRY.md").unlink()
    report = audit_vault(corpus.root)
    rows = list(csv.DictReader(io.StringIO(audit_csv(report))))
    assert any(row["method"] == "coding.first" and row["status"] == "ok" for row in rows)
    assert any(row["code"] == "unreadable_index" for row in rows)
    assert str(corpus.root) not in audit_csv(report)


@pytest.mark.parametrize("payload", ["=1+1", " +SUM(A1)", "-3", "@name"])
def test_csv_neutralizes_formula_like_metadata(payload):
    report = {"skills": [], "issues": [{"role": "worker", "skill": payload,
              "severity": "error", "code": "invalid", "message": 'A comma, a "quote"\nand a line'}]}
    row = next(csv.DictReader(io.StringIO(audit_csv(report))))
    assert row["method"] == "'" + payload
    assert row["message"] == report["issues"][0]["message"]


def test_configured_location_honors_environment_without_rewriting_it(tmp_path, monkeypatch):
    monkeypatch.setenv("KERNELAI_VAULT_PATH", str(tmp_path))
    assert configured_vault() == tmp_path
    monkeypatch.delenv("KERNELAI_VAULT_PATH")
    assert configured_vault().name == "vault"
