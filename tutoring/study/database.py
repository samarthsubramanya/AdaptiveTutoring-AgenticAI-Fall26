"""SQLite persistence for the local study workspace; learner evidence stays separate."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from typing import Callable
import uuid

from tutoring.learners import LEARNER_ID


class StudyConflict(ValueError):
    """A stale revision or a state transition that is no longer allowed."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS collections (
 id TEXT PRIMARY KEY, learner TEXT NOT NULL, title TEXT NOT NULL,
 description TEXT NOT NULL, tags TEXT NOT NULL, items TEXT NOT NULL,
 archived INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0,
 created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS collections_learner ON collections(learner, updated);
CREATE TABLE IF NOT EXISTS quizzes (
 id TEXT PRIMARY KEY, learner TEXT NOT NULL, collection_id TEXT NOT NULL,
 title TEXT NOT NULL, items TEXT NOT NULL, status TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL,
 deadline TEXT, ended TEXT
);
CREATE INDEX IF NOT EXISTS quizzes_learner ON quizzes(learner, created);
CREATE TABLE IF NOT EXISTS quiz_answers (
 quiz_id TEXT NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
 item_id TEXT NOT NULL, answer TEXT NOT NULL, verification TEXT NOT NULL,
 saved TEXT NOT NULL, PRIMARY KEY(quiz_id, item_id)
);
CREATE TABLE IF NOT EXISTS plans (
 id TEXT PRIMARY KEY, learner TEXT NOT NULL, week_start TEXT NOT NULL,
 title TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0,
 created TEXT NOT NULL, updated TEXT NOT NULL, UNIQUE(learner, week_start)
);
CREATE TABLE IF NOT EXISTS plan_tasks (
 id TEXT PRIMARY KEY, plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
 collection_id TEXT NOT NULL, day INTEGER NOT NULL,
 minutes INTEGER NOT NULL, note TEXT NOT NULL,
 completed INTEGER NOT NULL DEFAULT 0, completed_at TEXT,
 quiz_id TEXT, created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS tasks_plan ON plan_tasks(plan_id, day, created);
"""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def encoded(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def fresh_id() -> str:
    return uuid.uuid4().hex


def learner_id(value: str) -> str:
    if not isinstance(value, str) or not LEARNER_ID.fullmatch(value):
        raise ValueError("Learner ID: 3–40 lowercase letters, digits, hyphens or underscores.")
    return value


def revision_matches(row, revision: int) -> None:
    if type(revision) is not int or revision != row["revision"]:
        raise StudyConflict("This item changed in another tab. Refresh before trying again.")


class StudyDatabase:
    def __init__(self, path: Path | str | None = None,
                 clock: Callable[[], datetime] = utc_now):
        default = Path(__file__).resolve().parents[2] / "learning/data/study/workspace.sqlite3"
        self.path = Path(path or os.environ.get("KERNELAI_STUDY_DB") or default)
        self.clock = clock

    def now(self) -> str:
        moment = self.clock()
        if moment.tzinfo is None:
            raise ValueError("The study clock must include a timezone.")
        return moment.astimezone(timezone.utc).isoformat(timespec="microseconds")

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def require(self, connection, table: str, owner: str, identifier: str):
        # Table identifiers are internal constants, never HTTP parameters.
        if table not in {"collections", "quizzes", "plans"}:
            raise ValueError("Unsupported study resource.")
        learner_id(owner)
        row = connection.execute(
            f"SELECT * FROM {table} WHERE id = ? AND learner = ?", (identifier, owner)
        ).fetchone()
        if row is None:
            raise KeyError("Study item not found for this learner.")
        return row
