"""Read-only study tools backed by the same HTTP authority as the browser."""
from datetime import date
import re

from mcp_server.tools.journeys import _request
from tutoring.study.database import learner_id

RESOURCE = re.compile(r"[a-f0-9]{32}")


def _base(learner: str) -> str:
    return "/study/" + learner_id(learner)


async def get_study_overview(learner: str) -> dict:
    """Read collections, self-check counts and planning targets. Never claim mastery."""
    try:
        path = _base(learner) + "/overview"
    except ValueError as error:
        return {"status": "invalid_input", "message": str(error)}
    return await _request(path)


async def list_practice_collections(learner: str) -> list | dict:
    """List this learner's active saved collections, using the authoritative API."""
    try:
        path = _base(learner) + "/collections"
    except ValueError as error:
        return {"status": "invalid_input", "message": str(error)}
    return await _request(path)


async def get_self_check(learner: str, quiz_id: str) -> dict:
    """Read saved quiz state. Active quizzes hide solutions and grading feedback."""
    try:
        base = _base(learner)
        if not isinstance(quiz_id, str) or not RESOURCE.fullmatch(quiz_id):
            raise ValueError("Use the quiz ID returned by the study workspace.")
    except ValueError as error:
        return {"status": "invalid_input", "message": str(error)}
    return await _request(base + "/quizzes/" + quiz_id)


async def get_study_week(learner: str, week_start: str) -> dict | None:
    """Read a Monday-based weekly plan; completions are scheduling records, not grades."""
    try:
        base = _base(learner)
        week = date.fromisoformat(week_start)
        if week.weekday() != 0:
            raise ValueError("Choose the Monday at the start of the week.")
    except (ValueError, TypeError):
        return {"status": "invalid_input", "message": "Use a valid learner ID and Monday date (YYYY-MM-DD)."}
    return await _request(base + "/plans/week/" + week.isoformat())
