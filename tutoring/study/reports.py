"""Portable study reports and calendar events; no report changes learner grades."""
import csv
from datetime import date, datetime, timedelta, timezone
import io
import json

from tutoring.study.collections import CollectionStore
from tutoring.study.database import StudyConflict, StudyDatabase, learner_id
from tutoring.study.planner import PlannerStore
from tutoring.study.quizzes import QuizStore


def safe_csv(headers: list[str], rows: list[list]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        safe = []
        for value in row:
            text = "" if value is None else str(value)
            if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r")):
                text = "'" + text
            safe.append(text)
        writer.writerow(safe)
    return output.getvalue()


def quiz_csv(quiz: dict) -> str:
    if quiz["status"] == "active":
        raise StudyConflict("Submit or end the quiz before exporting graded results.")
    return safe_csv(["question", "topic", "prompt", "saved_answer", "status", "feedback"], [
        [index + 1, item["topic"], item["prompt"], item["answer"],
         item["verification"]["status"] if item.get("verification") else "unanswered",
         (item.get("verification") or {}).get("message", (item.get("verification") or {}).get("feedback", ""))]
        for index, item in enumerate(quiz["items"])
    ])


def plan_csv(plan: dict) -> str:
    return safe_csv(["date", "collection", "target_minutes", "note", "completed", "completion_source", "quiz_id"], [
        [task["date"], task["collection_title"], task["minutes"], task["note"],
         "yes" if task["completed"] else "no", task["completion_source"], task["quiz_id"]]
        for task in plan["tasks"]
    ])


def _calendar_text(value: str) -> str:
    return (value.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n")
            .replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,"))


def _fold_calendar_line(line: str) -> str:
    parts, current = [], ""
    for character in line:
        if len((current + character).encode("utf-8")) > 75:
            parts.append(current)
            current = " " + character
        else:
            current += character
    parts.append(current)
    return "\r\n".join(parts)


def plan_calendar(plan: dict) -> str:
    """All-day calendar entries because planned sessions do not have clock times."""
    stamp = datetime.fromisoformat(plan["updated"]).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KernelAI//Study Planner//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:" + _calendar_text(plan["title"])]
    for task in plan["tasks"]:
        start = date.fromisoformat(task["date"])
        description = f"Target: {task['minutes']} minutes. This is a planning target, not measured study time."
        if task["note"]:
            description += "\n" + task["note"]
        if task["completed"]:
            description += "\nCompleted: " + str(task["completion_source"])
        lines += ["BEGIN:VEVENT", "UID:" + task["id"] + "@kernelai.local", "DTSTAMP:" + stamp,
                  "SEQUENCE:" + str(plan["revision"]), "DTSTART;VALUE=DATE:" + start.strftime("%Y%m%d"),
                  "DTEND;VALUE=DATE:" + (start + timedelta(days=1)).strftime("%Y%m%d"),
                  "SUMMARY:" + _calendar_text(task["collection_title"]),
                  "DESCRIPTION:" + _calendar_text(description), "TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold_calendar_line(line) for line in lines) + "\r\n"


class StudyReports:
    def __init__(self, database: StudyDatabase):
        self.db = database
        self.collections = CollectionStore(database)
        self.quizzes = QuizStore(database)
        self.planner = PlannerStore(database)

    def overview(self, owner: str) -> dict:
        learner_id(owner)
        with self.db.connect() as connection:
            self.quizzes._expire(connection, owner)
            collections = {bool(row[0]): row[1] for row in connection.execute(
                "SELECT archived, COUNT(*) FROM collections WHERE learner=? GROUP BY archived", (owner,))}
            statuses = {row[0]: row[1] for row in connection.execute(
                "SELECT status, COUNT(*) FROM quizzes WHERE learner=? GROUP BY status", (owner,))}
            plan_count = connection.execute("SELECT COUNT(*) FROM plans WHERE learner=?", (owner,)).fetchone()[0]
            tasks = connection.execute("""SELECT COUNT(*), COALESCE(SUM(completed),0),
                COALESCE(SUM(minutes),0), COALESCE(SUM(minutes*completed),0)
                FROM plan_tasks JOIN plans ON plans.id=plan_tasks.plan_id WHERE plans.learner=?""", (owner,)).fetchone()
            recent = connection.execute("""SELECT * FROM quizzes WHERE learner=?
                AND status IN ('completed','expired') ORDER BY ended DESC, id DESC LIMIT 100""", (owner,)).fetchall()
            results = [self.quizzes._public(connection, row, include_items=False) for row in recent]
        grouped = {}
        for result in results:
            for topic in result["topics"]:
                aggregate = grouped.setdefault(topic["topic"], {"topic": topic["topic"], "total": 0, "correct": 0, "unanswered": 0})
                for key in ("total", "correct", "unanswered"):
                    aggregate[key] += topic[key]
        total = sum(result["total"] for result in results)
        correct = sum(result["score"]["correct"] for result in results)
        return {
            "collections": {"active": collections.get(False, 0), "archived": collections.get(True, 0)},
            "quizzes": {key: statuses.get(key, 0) for key in ("active", "completed", "expired", "abandoned")},
            "planning": {"weeks": plan_count, "sessions": tasks[0], "completed_sessions": tasks[1],
                         "planned_minutes": tasks[2], "completed_target_minutes": tasks[3]},
            "performance": {"window_limit": 100, "quizzes": len(results), "questions": total,
                            "correct": correct, "percent": round(correct * 100 / total, 1) if total else None,
                            "topics": [grouped[key] for key in sorted(grouped)]},
            "trend": [{"id": row["id"], "title": row["title"], "ended": row["ended"],
                       "status": row["status"], "percent": row["score"]["percent"]}
                      for row in reversed(results[:10])],
            "scope": "Practice outcomes from the most recent 100 submitted/expired self-checks. Not learner mastery or measured study time.",
        }

    def export(self, owner: str) -> dict:
        learner_id(owner)
        quizzes = self.quizzes.list(owner, limit=100)
        return {
            "format_version": 1, "kind": "kernel.study-report", "learner_id": owner,
            "exported": self.db.now(),
            "collections": self.collections.list(owner) + self.collections.list(owner, archived=True),
            "quizzes": [self.quizzes.get(owner, quiz["id"]) for quiz in quizzes],
            "plans": self.planner.list(owner, limit=52),
            "limits": {"quizzes": 100, "plans": 52},
            "scope": "A portable report, not a database backup or an importable learner grade record.",
        }
