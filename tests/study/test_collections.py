from concurrent.futures import ThreadPoolExecutor
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from tutoring.study.api import create_router
from tutoring.study.collections import CollectionStore
from tutoring.study.database import StudyConflict, StudyDatabase


OWNER = "sample-learner"
BODY = {"title": "Equation review", "description": "Two introductory equations",
        "item_ids": ["linear-01", "linear-02"], "tags": ["algebra", "review"]}


@pytest.fixture
def collections(study_db):
    return CollectionStore(study_db)


@pytest.fixture
def client(study_db):
    app = FastAPI()
    app.include_router(create_router(study_db))
    return TestClient(app)


def test_create_edit_preserves_order_and_survives_process_restart(collections, study_db):
    row = collections.create(OWNER, BODY)
    assert row["revision"] == 0 and row["item_ids"] == BODY["item_ids"]
    changed = {**BODY, "title": "Reversed", "item_ids": list(reversed(BODY["item_ids"]))}
    edited = collections.edit(OWNER, row["id"], 0, changed)
    assert edited["revision"] == 1 and edited["items"][0]["id"] == "linear-02"
    restarted = CollectionStore(StudyDatabase(study_db.path))
    assert restarted.get(OWNER, row["id"]) == edited


def test_stale_edits_do_not_overwrite_newer_changes(collections):
    row = collections.create(OWNER, BODY)
    collections.edit(OWNER, row["id"], 0, {**BODY, "title": "First change"})
    with pytest.raises(StudyConflict):
        collections.edit(OWNER, row["id"], 0, {**BODY, "title": "Late change"})
    assert collections.get(OWNER, row["id"])["title"] == "First change"


def test_parallel_editors_have_one_winner(collections):
    row = collections.create(OWNER, BODY)
    def edit(title):
        try:
            return collections.edit(OWNER, row["id"], 0, {**BODY, "title": title})["title"]
        except StudyConflict:
            return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(edit, ["First", "Second"]))
    assert outcomes.count("conflict") == 1
    assert collections.get(OWNER, row["id"])["revision"] == 1


def test_archive_is_recoverable_and_blocks_editing(collections):
    row = collections.create(OWNER, BODY)
    archived = collections.archive(OWNER, row["id"], 0, True)
    assert archived["archived"] and not collections.list(OWNER)
    assert collections.list(OWNER, archived=True)[0]["id"] == row["id"]
    with pytest.raises(StudyConflict):
        collections.edit(OWNER, row["id"], 1, BODY)
    restored = collections.archive(OWNER, row["id"], 1, False)
    assert restored["revision"] == 2 and collections.list(OWNER)


def test_cloning_creates_independent_metadata_and_ids(collections):
    original = collections.create(OWNER, BODY)
    cloned = collections.clone(OWNER, original["id"], "My second copy")
    assert cloned["id"] != original["id"] and cloned["title"] == "My second copy"
    assert cloned["item_ids"] == original["item_ids"] and cloned["revision"] == 0
    collections.archive(OWNER, cloned["id"], 0, True)
    assert not collections.get(OWNER, original["id"])["archived"]


def test_search_matches_words_and_tags(collections):
    collections.create(OWNER, BODY)
    assert len(collections.list(OWNER, query="EQUATION review", tag="ALGEBRA")) == 1
    assert collections.list(OWNER, query="nonexistent") == []
    assert collections.list(OWNER, tag="geometry") == []


def test_unknown_problem_rolls_back_entire_creation(collections):
    with pytest.raises(ValueError):
        collections.create(OWNER, {**BODY, "item_ids": ["linear-01", "missing"]})
    assert collections.list(OWNER) == []


def test_namespace_isolation_applies_to_all_mutations(collections):
    row = collections.create(OWNER, BODY)
    assert not collections.list("someone-else")
    for operation in [lambda: collections.get("someone-else", row["id"]),
                      lambda: collections.edit("someone-else", row["id"], 0, BODY),
                      lambda: collections.archive("someone-else", row["id"], 0, True),
                      lambda: collections.clone("someone-else", row["id"], "Stolen")]:
        with pytest.raises(KeyError):
            operation()


def test_sql_characters_in_title_are_stored_as_text(collections):
    row = collections.create(OWNER, {**BODY, "title": "'); DROP TABLE collections; --"})
    assert collections.get(OWNER, row["id"])["title"].startswith("');")
    assert len(collections.list(OWNER)) == 1


def test_api_roundtrip_export_and_import_do_not_leak_owner(client):
    base = f"/study/{OWNER}/collections"
    response = client.post(base, json=BODY)
    assert response.status_code == 201
    row = response.json()
    exported = client.get(base + f"/{row['id']}/export")
    assert exported.status_code == 200 and exported.headers["cache-control"] == "no-store"
    document = exported.json()
    assert document["kind"] == "kernel.collection" and "learner" not in document
    imported = client.post(base + "/import", json=document)
    assert imported.status_code == 201 and imported.json()["id"] != row["id"]
    assert imported.json()["item_ids"] == BODY["item_ids"]


def test_api_rejects_bad_imports_without_creating_partial_collections(client):
    base = f"/study/{OWNER}/collections"
    for payload in [{**BODY, "kind": "kernel.collection", "format_version": 2},
                    {**BODY, "kind": "kernel.collection", "format_version": 1, "learner": "injected"},
                    {**BODY, "kind": "kernel.collection", "format_version": 1, "item_ids": ["unknown"]}]:
        assert client.post(base + "/import", json=payload).status_code == 422
    assert client.get(base).json() == []


def test_api_maps_missing_and_conflicting_resources(client):
    base = f"/study/{OWNER}/collections"
    row = client.post(base, json=BODY).json()
    assert client.get(base + "/missing").status_code == 404
    assert client.post(base + f"/{row['id']}", json={**BODY, "revision": 5}).status_code == 409
    assert client.get("/study/INVALID/collections").status_code == 422
    assert client.get("/study/catalog?skill=algebra").json()["total"] == 8


def test_unavailable_storage_has_no_internal_path_in_http_error(client, study_db, monkeypatch):
    def broken():
        raise OSError("private/location")
    monkeypatch.setattr(study_db, "connect", broken)
    response = client.get(f"/study/{OWNER}/collections")
    assert response.status_code == 503 and "private" not in response.text
