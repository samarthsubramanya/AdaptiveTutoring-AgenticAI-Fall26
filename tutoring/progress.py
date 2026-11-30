"""Read-only progress summaries from server-verified learner evidence.

Totals describe retained counters, not mastery, recent learning gains or a
complete event log. No model output is used to create grades.
"""
from __future__ import annotations

from typing import Any

from tutoring.learners import LearnerStore, TOPICS


SKILLS = frozenset(topic.split(".", 1)[0] for topic in TOPICS)
COUNTERS = ("attempts", "correct", "independent_correct", "assisted_correct", "hints_used")


def _totals(rows: list[dict]) -> dict:
    totals = {key: sum(row[key] for row in rows) for key in COUNTERS}
    totals["incorrect"] = totals["attempts"] - totals["correct"]
    totals["accuracy"] = (round(totals["correct"] / totals["attempts"], 4)
                          if totals["attempts"] else None)
    totals["independent_success_share"] = (
        round(totals["independent_correct"] / totals["correct"], 4)
        if totals["correct"] else None
    )
    return totals


def progress_summary(store: LearnerStore, learner_id: str,
                     skill: str | None = None) -> dict[str, Any]:
    """Summarize cumulative verified counters, optionally for one subject."""
    if skill is not None and skill not in SKILLS:
        raise ValueError("Unknown skill. Choose: " + ", ".join(sorted(SKILLS)))
    profile = store.profile(learner_id)
    rows = [row for row in profile["topics"]
            if skill is None or row["topic"].startswith(skill + ".")]
    grouped = {}
    for row in rows:
        subject = row["topic"].split(".", 1)[0]
        grouped.setdefault(subject, []).append(row)
    return {
        "learner_id": learner_id,
        "exists": profile["exists"],
        "updated": profile["updated"],
        "skill": skill,
        "totals": _totals(rows),
        "topics_practiced": len(rows),
        "topics": rows,
        "subjects": [{"skill": name, **_totals(grouped[name])}
                     for name in sorted(grouped)],
        "scope": "Cumulative verified practice evidence; not a mastery assessment.",
    }


def progress_csv(summary: dict) -> str:
    """Spreadsheet-friendly topic counters with formula-safe text cells."""
    import csv
    import io

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["topic", "label", *COUNTERS, "support", "last_verified"])
    for row in summary["topics"]:
        values = [row["topic"], row["label"], *(row[key] for key in COUNTERS),
                  row["support"], row["last_verified"] or ""]
        writer.writerow([
            "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
            else value for value in values
        ])
    return output.getvalue()
