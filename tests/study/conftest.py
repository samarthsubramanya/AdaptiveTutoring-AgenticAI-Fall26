from datetime import datetime, timedelta, timezone

import pytest

from tutoring.study.database import StudyDatabase


class Clock:
    def __init__(self):
        self.value = datetime(2026, 11, 23, 12, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, **kwargs):
        self.value += timedelta(**kwargs)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def study_db(tmp_path, clock):
    return StudyDatabase(tmp_path / "study.sqlite3", clock=clock)
