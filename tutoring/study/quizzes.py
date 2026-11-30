"""Persistent self-check quizzes with server-owned clocks and deterministic marking.

Quiz outcomes are intentionally separate from adaptive learner evidence. Retakes
and previously seen collection items are not new independent mastery evidence.
"""
from datetime import datetime, timedelta
import json
import random

from tutoring.learner_api import evaluate
from tutoring.study.catalog import public_item, snapshot_item
from tutoring.study.database import StudyConflict, StudyDatabase, encoded, fresh_id, learner_id, revision_matches
from tutoring.study.models import QuizStart


class QuizStore:
    def __init__(self, database: StudyDatabase):
        self.db = database

    def _expire(self, connection, owner: str) -> None:
        now = self.db.now()
        connection.execute("""UPDATE quizzes SET status='expired', ended=deadline,
            revision=revision+1 WHERE learner=? AND status='active'
            AND deadline IS NOT NULL AND deadline <= ?""", (owner, now))

    def _answers(self, connection, identifier: str) -> dict:
        return {row["item_id"]: dict(row) for row in connection.execute(
            "SELECT * FROM quiz_answers WHERE quiz_id=?", (identifier,)).fetchall()}

    def _public(self, connection, row, *, include_items=True) -> dict:
        items = json.loads(row["items"])
        answers = self._answers(connection, row["id"])
        final = row["status"] != "active"
        now = self.db.now()
        remaining = None
        if row["deadline"]:
            remaining = max(0, int((datetime.fromisoformat(row["deadline"]) - datetime.fromisoformat(now)).total_seconds()))
        result = {
            "id": row["id"], "collection_id": row["collection_id"], "title": row["title"],
            "status": row["status"], "revision": row["revision"],
            "created": row["created"], "deadline": row["deadline"], "ended": row["ended"],
            "server_time": now, "remaining_seconds": remaining,
            "total": len(items), "answered": len(answers),
            "scope": "Self-check practice, not a mastery certificate or fresh independent evidence.",
        }
        if include_items:
            result["items"] = []
            for item in items:
                saved = answers.get(item["id"])
                public = {**public_item(item), "answer": saved["answer"] if saved else "",
                          "answered": saved is not None}
                if final:
                    public["verification"] = json.loads(saved["verification"]) if saved else None
                result["items"].append(public)
        if final:
            correct = sum(json.loads(answer["verification"])["status"] == "correct" for answer in answers.values())
            result["score"] = {"correct": correct, "incorrect": len(answers) - correct,
                               "unanswered": len(items) - len(answers),
                               "percent": round(100 * correct / len(items), 1)}
            by_topic = {}
            for item in items:
                group = by_topic.setdefault(item["topic"], {"topic": item["topic"], "total": 0,
                                                            "correct": 0, "unanswered": 0})
                group["total"] += 1
                saved = answers.get(item["id"])
                if saved:
                    group["correct"] += int(json.loads(saved["verification"])["status"] == "correct")
                else:
                    group["unanswered"] += 1
            result["topics"] = list(by_topic.values())
        return result

    def start(self, owner: str, collection_id: str, *, minutes=15, shuffle=True) -> dict:
        learner_id(owner)
        request = QuizStart(collection_id=collection_id, minutes=minutes, shuffle=shuffle)
        now = self.db.now()
        with self.db.connect() as connection:
            self._expire(connection, owner)
            collection = self.db.require(connection, "collections", owner, collection_id)
            if collection["archived"]:
                raise StudyConflict("Restore this collection before starting a quiz.")
            count = connection.execute("SELECT COUNT(*) FROM quizzes WHERE learner=? AND status='active'", (owner,)).fetchone()[0]
            if count >= 10:
                raise StudyConflict("Finish or abandon an active quiz before starting another.")
            items = [snapshot_item(identifier) for identifier in json.loads(collection["items"])]
            if not items:
                raise ValueError("Choose a collection with at least one problem.")
            if request.shuffle:
                random.SystemRandom().shuffle(items)
            identifier = fresh_id()
            deadline = (datetime.fromisoformat(now) + timedelta(minutes=request.minutes)).isoformat(timespec="microseconds") if request.minutes else None
            connection.execute("""INSERT INTO quizzes
                (id, learner, collection_id, title, items, status, created, deadline)
                VALUES (?, ?, ?, ?, ?, 'active', ?, ?)""",
                (identifier, owner, collection_id, collection["title"], encoded(items), now, deadline))
            return self._public(connection, self.db.require(connection, "quizzes", owner, identifier))

    def get(self, owner: str, identifier: str) -> dict:
        with self.db.connect() as connection:
            self._expire(connection, learner_id(owner))
            return self._public(connection, self.db.require(connection, "quizzes", owner, identifier))

    def list(self, owner: str, *, status: str | None = None, limit=30) -> list[dict]:
        learner_id(owner)
        if status not in {None, "active", "completed", "expired", "abandoned"}:
            raise ValueError("Choose a valid quiz status.")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100.")
        with self.db.connect() as connection:
            self._expire(connection, owner)
            rows = connection.execute("""SELECT * FROM quizzes WHERE learner=?
                AND (? IS NULL OR status=?) ORDER BY created DESC, id DESC LIMIT ?""",
                (owner, status, status, limit)).fetchall()
            return [self._public(connection, row, include_items=False) for row in rows]

    def answer(self, owner: str, identifier: str, revision: int, item_id: str, answer: str) -> dict:
        if not isinstance(answer, str) or not answer.strip() or len(answer) > 300:
            raise ValueError("Enter an answer of at most 300 characters.")
        with self.db.connect() as connection:
            self._expire(connection, learner_id(owner))
            row = self.db.require(connection, "quizzes", owner, identifier)
            revision_matches(row, revision)
            if row["status"] != "active":
                raise StudyConflict("This quiz has ended. Start a new quiz to practice again.")
            item = next((item for item in json.loads(row["items"]) if item["id"] == item_id), None)
            if item is None:
                raise ValueError("This problem does not belong to the quiz.")
            verification, _, _, _ = evaluate(item["skill"], item["spec"], answer.strip())
            if verification.get("status") not in {"correct", "incorrect"}:
                raise ValueError("Use the displayed answer format. This answer has not been graded.")
            # Recheck after verification: work that crosses the deadline cannot be saved.
            now = self.db.now()
            if row["deadline"] and now >= row["deadline"]:
                raise StudyConflict("Time has expired. Refresh to view your results.")
            connection.execute("""INSERT INTO quiz_answers (quiz_id, item_id, answer, verification, saved)
                VALUES (?, ?, ?, ?, ?) ON CONFLICT(quiz_id, item_id) DO UPDATE SET
                answer=excluded.answer, verification=excluded.verification, saved=excluded.saved""",
                (identifier, item_id, answer.strip(), encoded(verification), now))
            connection.execute("UPDATE quizzes SET revision=revision+1 WHERE id=?", (identifier,))
            return self._public(connection, self.db.require(connection, "quizzes", owner, identifier))

    def finish(self, owner: str, identifier: str, revision: int, *, abandon=False) -> dict:
        with self.db.connect() as connection:
            self._expire(connection, learner_id(owner))
            row = self.db.require(connection, "quizzes", owner, identifier)
            if row["status"] == "active":
                revision_matches(row, revision)
                connection.execute("UPDATE quizzes SET status=?, ended=?, revision=revision+1 WHERE id=?",
                                   ("abandoned" if abandon else "completed", self.db.now(), identifier))
                row = self.db.require(connection, "quizzes", owner, identifier)
            return self._public(connection, row)
