"""Curated problem collections with revision-safe editing and recoverable archives."""
import json

from tutoring.study.catalog import public_item, snapshot_item
from tutoring.study.database import StudyDatabase, StudyConflict, encoded, fresh_id, learner_id, revision_matches
from tutoring.study.models import CollectionInput


class CollectionStore:
    def __init__(self, database: StudyDatabase):
        self.db = database

    @staticmethod
    def public(row) -> dict:
        identifiers = json.loads(row["items"])
        problems = []
        for identifier in identifiers:
            try:
                problems.append(public_item(snapshot_item(identifier)))
            except ValueError:
                problems.append({"id": identifier, "unavailable": True,
                                 "prompt": "This problem is no longer in the current catalogue."})
        return {
            "id": row["id"], "title": row["title"], "description": row["description"],
            "tags": json.loads(row["tags"]), "item_ids": identifiers, "items": problems,
            "archived": bool(row["archived"]), "revision": row["revision"],
            "created": row["created"], "updated": row["updated"],
        }

    def _validate(self, data: dict) -> CollectionInput:
        body = CollectionInput.model_validate(data)
        for identifier in body.item_ids:
            snapshot_item(identifier)
        return body

    def create(self, owner: str, data: dict) -> dict:
        learner_id(owner)
        body = self._validate(data)
        identifier, now = fresh_id(), self.db.now()
        with self.db.connect() as connection:
            count = connection.execute("SELECT COUNT(*) FROM collections WHERE learner = ?", (owner,)).fetchone()[0]
            if count >= 100:
                raise StudyConflict("This learner has reached the 100-collection limit.")
            connection.execute("""INSERT INTO collections
                (id, learner, title, description, tags, items, created, updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (identifier, owner, body.title, body.description, encoded(body.tags),
                 encoded(body.item_ids), now, now))
            return self.public(self.db.require(connection, "collections", owner, identifier))

    def get(self, owner: str, identifier: str) -> dict:
        with self.db.connect() as connection:
            return self.public(self.db.require(connection, "collections", owner, identifier))

    def list(self, owner: str, *, archived: bool = False, query: str = "",
             tag: str | None = None) -> list[dict]:
        learner_id(owner)
        with self.db.connect() as connection:
            rows = connection.execute("""SELECT * FROM collections
                WHERE learner = ? AND archived = ? ORDER BY updated DESC, id""", (owner, int(archived))).fetchall()
            result = [self.public(row) for row in rows]
        terms = query.casefold().split()
        return [row for row in result
                if (tag is None or tag.casefold() in row["tags"])
                and all(term in (row["title"] + " " + row["description"] + " " + " ".join(row["tags"])).casefold()
                        for term in terms)]

    def edit(self, owner: str, identifier: str, revision: int, data: dict) -> dict:
        body = self._validate(data)
        with self.db.connect() as connection:
            row = self.db.require(connection, "collections", owner, identifier)
            revision_matches(row, revision)
            if row["archived"]:
                raise StudyConflict("Restore this collection before editing it.")
            connection.execute("""UPDATE collections SET title=?, description=?, tags=?, items=?,
                revision=revision+1, updated=? WHERE id=?""",
                (body.title, body.description, encoded(body.tags), encoded(body.item_ids), self.db.now(), identifier))
            return self.public(self.db.require(connection, "collections", owner, identifier))

    def archive(self, owner: str, identifier: str, revision: int, archived: bool) -> dict:
        with self.db.connect() as connection:
            row = self.db.require(connection, "collections", owner, identifier)
            revision_matches(row, revision)
            connection.execute("UPDATE collections SET archived=?, revision=revision+1, updated=? WHERE id=?",
                               (int(archived), self.db.now(), identifier))
            return self.public(self.db.require(connection, "collections", owner, identifier))

    def clone(self, owner: str, identifier: str, title: str) -> dict:
        original = self.get(owner, identifier)
        return self.create(owner, {"title": title, "description": original["description"],
                                   "tags": original["tags"], "item_ids": original["item_ids"]})
