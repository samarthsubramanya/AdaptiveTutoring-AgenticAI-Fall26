"""Weekly study schedules with revision checks and explicit completion provenance."""
from datetime import date, timedelta
import json
import sqlite3

from tutoring.study.database import StudyConflict, StudyDatabase, fresh_id, learner_id, revision_matches
from tutoring.study.models import PlanStart, TaskInput


class PlannerStore:
    def __init__(self, database: StudyDatabase):
        self.db = database

    def _public(self, connection, row) -> dict:
        tasks = connection.execute("SELECT * FROM plan_tasks WHERE plan_id=? ORDER BY day, created, id", (row["id"],)).fetchall()
        items = []
        for task in tasks:
            collection = connection.execute("SELECT title, archived FROM collections WHERE id=? AND learner=?",
                                            (task["collection_id"], row["learner"])).fetchone()
            item = dict(task)
            item.pop("plan_id")
            item["completed"] = bool(item["completed"])
            item["collection_title"] = collection["title"] if collection else "Unavailable collection"
            item["collection_archived"] = bool(collection["archived"]) if collection else True
            item["date"] = (date.fromisoformat(row["week_start"]) + timedelta(days=task["day"])).isoformat()
            item["completion_source"] = ("quiz" if task["quiz_id"] else "self_report") if task["completed"] else None
            items.append(item)
        total_minutes = sum(item["minutes"] for item in items)
        completed_minutes = sum(item["minutes"] for item in items if item["completed"])
        return {
            "id": row["id"], "title": row["title"], "week_start": row["week_start"],
            "revision": row["revision"], "created": row["created"], "updated": row["updated"],
            "tasks": items,
            "summary": {"tasks": len(items), "completed": sum(item["completed"] for item in items),
                        "planned_minutes": total_minutes, "completed_planned_minutes": completed_minutes,
                        "remaining_planned_minutes": total_minutes - completed_minutes,
                        "active_days": len({item["day"] for item in items})},
            "days": [{"day": day, "date": (date.fromisoformat(row["week_start"]) + timedelta(days=day)).isoformat(),
                      "tasks": sum(item["day"] == day for item in items),
                      "completed": sum(item["day"] == day and item["completed"] for item in items),
                      "planned_minutes": sum(item["minutes"] for item in items if item["day"] == day)}
                     for day in range(7)],
            "scope": "A personal schedule. Completed planned minutes are targets, not measured study time or mastery.",
        }

    def _task(self, connection, plan_id: str, task_id: str):
        row = connection.execute("SELECT * FROM plan_tasks WHERE id=? AND plan_id=?", (task_id, plan_id)).fetchone()
        if row is None:
            raise KeyError("Study task not found in this plan.")
        return row

    def _touch(self, connection, identifier: str) -> None:
        connection.execute("UPDATE plans SET revision=revision+1, updated=? WHERE id=?", (self.db.now(), identifier))

    def create(self, owner: str, week_start: str, title="My study week") -> dict:
        learner_id(owner)
        body = PlanStart(week_start=week_start, title=title)
        identifier, now = fresh_id(), self.db.now()
        with self.db.connect() as connection:
            existing = connection.execute("SELECT id FROM plans WHERE learner=? AND week_start=?", (owner, str(body.week_start))).fetchone()
            if existing:
                raise StudyConflict("A plan already exists for this week. Open it to make changes.")
            connection.execute("INSERT INTO plans VALUES (?, ?, ?, ?, 0, ?, ?)",
                               (identifier, owner, str(body.week_start), body.title, now, now))
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def get(self, owner: str, identifier: str) -> dict:
        with self.db.connect() as connection:
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def week(self, owner: str, week_start: str) -> dict | None:
        learner_id(owner)
        week = str(PlanStart(week_start=week_start).week_start)
        with self.db.connect() as connection:
            row = connection.execute("SELECT * FROM plans WHERE learner=? AND week_start=?", (owner, week)).fetchone()
            return self._public(connection, row) if row else None

    def list(self, owner: str, limit=12) -> list[dict]:
        learner_id(owner)
        if type(limit) is not int or not 1 <= limit <= 52:
            raise ValueError("Choose a plan limit between 1 and 52.")
        with self.db.connect() as connection:
            return [self._public(connection, row) for row in connection.execute(
                "SELECT * FROM plans WHERE learner=? ORDER BY week_start DESC LIMIT ?", (owner, limit)).fetchall()]

    def rename(self, owner: str, identifier: str, revision: int, title: str) -> dict:
        with self.db.connect() as connection:
            row = self.db.require(connection, "plans", owner, identifier)
            revision_matches(row, revision)
            title = PlanStart(week_start=row["week_start"], title=title).title
            connection.execute("UPDATE plans SET title=? WHERE id=?", (title, identifier))
            self._touch(connection, identifier)
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def add(self, owner: str, identifier: str, revision: int, data: dict) -> dict:
        body = TaskInput.model_validate(data)
        with self.db.connect() as connection:
            plan = self.db.require(connection, "plans", owner, identifier)
            revision_matches(plan, revision)
            collection = self.db.require(connection, "collections", owner, body.collection_id)
            if collection["archived"]:
                raise StudyConflict("Restore this collection before scheduling it.")
            count = connection.execute("SELECT COUNT(*) FROM plan_tasks WHERE plan_id=?", (identifier,)).fetchone()[0]
            if count >= 28:
                raise StudyConflict("A weekly plan can contain at most 28 sessions.")
            connection.execute("""INSERT INTO plan_tasks
                (id, plan_id, collection_id, day, minutes, note, created) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (fresh_id(), identifier, body.collection_id, body.day, body.minutes, body.note, self.db.now()))
            self._touch(connection, identifier)
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def edit_task(self, owner: str, identifier: str, task_id: str, revision: int, data: dict) -> dict:
        body = TaskInput.model_validate(data)
        with self.db.connect() as connection:
            plan = self.db.require(connection, "plans", owner, identifier)
            revision_matches(plan, revision)
            task = self._task(connection, identifier, task_id)
            if task["completed"]:
                raise StudyConflict("Mark this session incomplete before editing its schedule.")
            collection = self.db.require(connection, "collections", owner, body.collection_id)
            if collection["archived"]:
                raise StudyConflict("Restore this collection before scheduling it.")
            connection.execute("UPDATE plan_tasks SET collection_id=?, day=?, minutes=?, note=? WHERE id=?",
                               (body.collection_id, body.day, body.minutes, body.note, task_id))
            self._touch(connection, identifier)
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def complete(self, owner: str, identifier: str, task_id: str, revision: int,
                 completed: bool, quiz_id: str | None = None) -> dict:
        with self.db.connect() as connection:
            plan = self.db.require(connection, "plans", owner, identifier)
            revision_matches(plan, revision)
            task = self._task(connection, identifier, task_id)
            if quiz_id is not None:
                if not completed:
                    raise ValueError("A quiz can be linked only to a completed session.")
                quiz = self.db.require(connection, "quizzes", owner, quiz_id)
                if quiz["status"] != "completed" or quiz["collection_id"] != task["collection_id"]:
                    raise StudyConflict("Link a submitted quiz from this session's collection.")
            connection.execute("UPDATE plan_tasks SET completed=?, completed_at=?, quiz_id=? WHERE id=?",
                               (int(completed), self.db.now() if completed else None, quiz_id, task_id))
            self._touch(connection, identifier)
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def remove(self, owner: str, identifier: str, task_id: str, revision: int) -> dict:
        with self.db.connect() as connection:
            plan = self.db.require(connection, "plans", owner, identifier)
            revision_matches(plan, revision)
            self._task(connection, identifier, task_id)
            connection.execute("DELETE FROM plan_tasks WHERE id=?", (task_id,))
            self._touch(connection, identifier)
            return self._public(connection, self.db.require(connection, "plans", owner, identifier))

    def copy_week(self, owner: str, identifier: str, target_week: str) -> dict:
        target = str(PlanStart(week_start=target_week).week_start)
        with self.db.connect() as connection:
            original = self.db.require(connection, "plans", owner, identifier)
            if connection.execute("SELECT id FROM plans WHERE learner=? AND week_start=?", (owner, target)).fetchone():
                raise StudyConflict("The destination week already has a plan.")
            tasks = connection.execute("SELECT * FROM plan_tasks WHERE plan_id=?", (identifier,)).fetchall()
            for task in tasks:
                collection = self.db.require(connection, "collections", owner, task["collection_id"])
                if collection["archived"]:
                    raise StudyConflict("Restore archived collections before copying this plan.")
            new_id, now = fresh_id(), self.db.now()
            connection.execute("INSERT INTO plans VALUES (?, ?, ?, ?, 0, ?, ?)",
                               (new_id, owner, target, original["title"], now, now))
            for task in tasks:
                connection.execute("""INSERT INTO plan_tasks
                    (id, plan_id, collection_id, day, minutes, note, created) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (fresh_id(), new_id, task["collection_id"], task["day"], task["minutes"], task["note"], now))
            return self._public(connection, self.db.require(connection, "plans", owner, new_id))
