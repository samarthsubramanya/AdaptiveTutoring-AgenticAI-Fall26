"""Public views of the existing verified mathematics bank."""
from copy import deepcopy

from tutoring.journey import ITEMS
from tutoring.learners import TOPICS

FORMATS = {
    "algebra": "A number or fraction, for example 3/2.",
    "statistics": "A number or exact fraction.",
    "geometry": "An exact value; sqrt(25) and fractions are accepted.",
    "inequalities": "The complete solution set in interval notation, for example (-inf, 3].",
    "linear_systems": "The pair (x, y), for example (2, -1).",
}


def snapshot_item(identifier: str) -> dict:
    try:
        return deepcopy(ITEMS[identifier])
    except KeyError:
        raise ValueError("Choose a problem from the current catalogue.") from None


def public_item(item: dict) -> dict:
    return {
        "id": item["id"],
        "skill": item["skill"],
        "topic": item["topic"],
        "topic_label": TOPICS.get(item["topic"], item["topic"]),
        "prompt": item["prompt"],
        "answer_format": FORMATS[item["skill"]],
    }


def catalog(query: str = "", skill: str | None = None,
            topic: str | None = None) -> dict:
    words = query.casefold().split()
    items = [public_item(item) for item in ITEMS.values()
             if (skill is None or item["skill"] == skill)
             and (topic is None or item["topic"] == topic)]
    items = [item for item in items if all(word in
             (item["prompt"] + " " + item["topic_label"] + " " + item["skill"]).casefold()
             for word in words)]
    topics = [{"id": key, "label": label,
               "skill": key.split(".")[0],
               "count": sum(item["topic"] == key for item in ITEMS.values())}
              for key, label in TOPICS.items() if any(item["topic"] == key for item in ITEMS.values())]
    return {"items": items, "total": len(items), "topics": topics,
            "skills": sorted(FORMATS)}
