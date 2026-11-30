"""Bounded request models shared by the study HTTP routes."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Title = Annotated[str, Field(min_length=1, max_length=100, strict=True)]
Identifier = Annotated[str, Field(min_length=1, max_length=80, strict=True)]


class CollectionInput(StrictModel):
    title: Title
    description: str = Field(default="", max_length=1000)
    item_ids: list[Identifier] = Field(min_length=1, max_length=30)
    tags: list[Annotated[str, Field(min_length=1, max_length=24)]] = Field(default_factory=list, max_length=8)

    @field_validator("item_ids")
    @classmethod
    def unique_items(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Each problem can appear only once in a collection.")
        return values

    @field_validator("tags")
    @classmethod
    def unique_tags(cls, values):
        return list(dict.fromkeys(value.casefold() for value in values))


class Revision(StrictModel):
    revision: int = Field(ge=0, strict=True)


class CollectionEdit(CollectionInput, Revision):
    pass


class Archive(Revision):
    archived: bool = Field(strict=True)


class Clone(StrictModel):
    title: Title


class QuizStart(StrictModel):
    collection_id: Identifier
    minutes: int | None = Field(default=15, ge=1, le=120, strict=True)
    shuffle: bool = True


class QuizAnswer(Revision):
    item_id: Identifier
    answer: str = Field(min_length=1, max_length=300, strict=True)


class PlanStart(StrictModel):
    week_start: date
    title: Title = "My study week"

    @field_validator("week_start")
    @classmethod
    def monday(cls, value):
        if value.weekday() != 0:
            raise ValueError("Choose the Monday at the start of your study week.")
        return value


class TaskInput(StrictModel):
    collection_id: Identifier
    day: int = Field(ge=0, le=6, strict=True)
    minutes: int = Field(default=20, ge=5, le=120, strict=True)
    note: str = Field(default="", max_length=300)


class TaskAdd(TaskInput, Revision):
    pass


class TaskDone(Revision):
    completed: bool = Field(strict=True)
    quiz_id: str | None = Field(default=None, max_length=80)


class PlanRename(Revision):
    title: Title


class PlanCopy(StrictModel):
    week_start: date

    @field_validator("week_start")
    @classmethod
    def monday(cls, value):
        if value.weekday() != 0:
            raise ValueError("Choose a Monday for the destination week.")
        return value
