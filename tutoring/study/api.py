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

    return router


database = StudyDatabase()
router = create_router(database)
