"""Local study workspace HTTP routes; IDs partition data, they do not authenticate users."""
import json
import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response

from tutoring.study.catalog import catalog
from tutoring.study.collections import CollectionStore
from tutoring.study.database import StudyConflict, StudyDatabase
from tutoring.study.models import Archive, Clone, CollectionEdit, CollectionInput, QuizStart, QuizAnswer, Revision
from tutoring.study.quizzes import QuizStore
from tutoring.study.planner import PlannerStore
from tutoring.study.reports import StudyReports, plan_calendar, plan_csv, quiz_csv
from tutoring.study.models import PlanStart, PlanRename, PlanCopy, TaskAdd, TaskDone


class CollectionImport(CollectionInput):
    format_version: Literal[1]
    kind: Literal["kernel.collection"]


def call(operation, *args, **kwargs):
    try:
        return operation(*args, **kwargs)
    except KeyError:
        raise HTTPException(404, "Study item not found for this learner.") from None
    except StudyConflict as error:
        raise HTTPException(409, str(error)) from None
    except (ValueError, TypeError) as error:
        raise HTTPException(422, str(error)) from None
    except (sqlite3.Error, OSError):
        raise HTTPException(503, "Study storage is unavailable. Retry in a moment.") from None


def create_router(database: StudyDatabase):
    router = APIRouter(prefix="/study", tags=["Study workspace"])
    collections = CollectionStore(database)
    quizzes = QuizStore(database)
    planner = PlannerStore(database)
    reports = StudyReports(database)

    @router.get("/catalog")
    def problem_catalog(q: str = Query(default="", max_length=200),
                        skill: str | None = Query(default=None, max_length=40),
                        topic: str | None = Query(default=None, max_length=80)):
        return catalog(q, skill, topic)

    @router.get("/{learner}/collections")
    def list_collections(learner: str, archived: bool = False,
                         q: str = Query(default="", max_length=200),
                         tag: str | None = Query(default=None, max_length=24)):
        return call(collections.list, learner, archived=archived, query=q, tag=tag)

    @router.post("/{learner}/collections", status_code=201)
    def create_collection(learner: str, body: CollectionInput):
        return call(collections.create, learner, body.model_dump())

    @router.post("/{learner}/collections/import", status_code=201)
    def import_collection(learner: str, body: CollectionImport):
        return call(collections.create, learner, body.model_dump(exclude={"format_version", "kind"}))

    @router.get("/{learner}/collections/{identifier}")
    def get_collection(learner: str, identifier: str):
        return call(collections.get, learner, identifier)

    @router.post("/{learner}/collections/{identifier}")
    def edit_collection(learner: str, identifier: str, body: CollectionEdit):
        return call(collections.edit, learner, identifier, body.revision,
                    body.model_dump(exclude={"revision"}))

    @router.post("/{learner}/collections/{identifier}/archive")
    def archive_collection(learner: str, identifier: str, body: Archive):
        return call(collections.archive, learner, identifier, body.revision, body.archived)

    @router.post("/{learner}/collections/{identifier}/clone", status_code=201)
    def clone_collection(learner: str, identifier: str, body: Clone):
        return call(collections.clone, learner, identifier, body.title)

    @router.get("/{learner}/collections/{identifier}/export")
    def export_collection(learner: str, identifier: str):
        row = call(collections.get, learner, identifier)
        data = {key: row[key] for key in ("title", "description", "item_ids", "tags")}
        data.update(format_version=1, kind="kernel.collection")
        return Response(json.dumps(data, ensure_ascii=False, indent=2), media_type="application/json",
                        headers={"Content-Disposition": 'attachment; filename="practice-collection.json"',
                                 "Cache-Control": "no-store"})

    @router.get("/{learner}/quizzes")
    def list_quizzes(learner: str, status: str | None = None,
                     limit: int = Query(default=30, ge=1, le=100)):
        return call(quizzes.list, learner, status=status, limit=limit)

    @router.post("/{learner}/quizzes", status_code=201)
    def start_quiz(learner: str, body: QuizStart):
        return call(quizzes.start, learner, body.collection_id, minutes=body.minutes, shuffle=body.shuffle)

    @router.get("/{learner}/quizzes/{identifier}")
    def get_quiz(learner: str, identifier: str):
        return call(quizzes.get, learner, identifier)

    @router.post("/{learner}/quizzes/{identifier}/answers")
    def save_quiz_answer(learner: str, identifier: str, body: QuizAnswer):
        return call(quizzes.answer, learner, identifier, body.revision, body.item_id, body.answer)

    @router.post("/{learner}/quizzes/{identifier}/finish")
    def finish_quiz(learner: str, identifier: str, body: Revision):
        return call(quizzes.finish, learner, identifier, body.revision)

    @router.post("/{learner}/quizzes/{identifier}/abandon")
    def abandon_quiz(learner: str, identifier: str, body: Revision):
        return call(quizzes.finish, learner, identifier, body.revision, abandon=True)

    @router.get("/{learner}/plans")
    def list_plans(learner: str, limit: int = Query(default=12, ge=1, le=52)):
        return call(planner.list, learner, limit)

    @router.get("/{learner}/plans/week/{week_start}")
    def get_week(learner: str, week_start: str):
        return call(planner.week, learner, week_start)

    @router.post("/{learner}/plans", status_code=201)
    def create_plan(learner: str, body: PlanStart):
        return call(planner.create, learner, str(body.week_start), body.title)

    @router.get("/{learner}/plans/{identifier}")
    def get_plan(learner: str, identifier: str):
        return call(planner.get, learner, identifier)

    @router.post("/{learner}/plans/{identifier}/title")
    def rename_plan(learner: str, identifier: str, body: PlanRename):
        return call(planner.rename, learner, identifier, body.revision, body.title)

    @router.post("/{learner}/plans/{identifier}/tasks", status_code=201)
    def add_task(learner: str, identifier: str, body: TaskAdd):
        return call(planner.add, learner, identifier, body.revision, body.model_dump(exclude={"revision"}))

    @router.post("/{learner}/plans/{identifier}/tasks/{task_id}")
    def edit_task(learner: str, identifier: str, task_id: str, body: TaskAdd):
        return call(planner.edit_task, learner, identifier, task_id, body.revision, body.model_dump(exclude={"revision"}))

    @router.post("/{learner}/plans/{identifier}/tasks/{task_id}/completion")
    def complete_task(learner: str, identifier: str, task_id: str, body: TaskDone):
        return call(planner.complete, learner, identifier, task_id, body.revision, body.completed, body.quiz_id)

    @router.post("/{learner}/plans/{identifier}/tasks/{task_id}/remove")
    def remove_task(learner: str, identifier: str, task_id: str, body: Revision):
        return call(planner.remove, learner, identifier, task_id, body.revision)

    @router.post("/{learner}/plans/{identifier}/copy", status_code=201)
    def copy_plan(learner: str, identifier: str, body: PlanCopy):
        return call(planner.copy_week, learner, identifier, str(body.week_start))

    @router.get("/{learner}/overview")
    def study_overview(learner: str):
        return call(reports.overview, learner)

    @router.get("/{learner}/export")
    def export_workspace(learner: str):
        document = call(reports.export, learner)
        return Response(json.dumps(document, ensure_ascii=False, indent=2), media_type="application/json",
                        headers={"Content-Disposition": 'attachment; filename="study-report.json"', "Cache-Control": "no-store"})

    @router.get("/{learner}/quizzes/{identifier}/results.csv")
    def export_quiz_csv(learner: str, identifier: str):
        quiz = call(quizzes.get, learner, identifier)
        return Response(call(quiz_csv, quiz), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="self-check-results.csv"', "Cache-Control": "no-store"})

    @router.get("/{learner}/plans/{identifier}/schedule.csv")
    def export_plan_csv(learner: str, identifier: str):
        plan = call(planner.get, learner, identifier)
        return Response(plan_csv(plan), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="study-schedule.csv"', "Cache-Control": "no-store"})

    @router.get("/{learner}/plans/{identifier}/calendar.ics")
    def export_calendar(learner: str, identifier: str):
        plan = call(planner.get, learner, identifier)
        return Response(plan_calendar(plan), media_type="text/calendar",
                        headers={"Content-Disposition": 'attachment; filename="study-calendar.ics"', "Cache-Control": "no-store"})

    return router


database = StudyDatabase()
router = create_router(database)
