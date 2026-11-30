"""Aggregate the retained trace window without returning event payloads."""
from collections import Counter
from datetime import datetime, timezone
from typing import Iterable

from observability.event import RuntimeEvent


def summarize_events(events: Iterable[RuntimeEvent], *,
                     component: str | None = None,
                     request_id: str | None = None) -> dict:
    rows = [event for event in events
            if (component is None or event.component == component)
            and (request_id is None or event.request_id == request_id)]
    components = Counter(event.component for event in rows)
    names = Counter(event.event for event in rows)
    times = [event.timestamp.replace(tzinfo=timezone.utc) if event.timestamp.tzinfo is None
             else event.timestamp.astimezone(timezone.utc) for event in rows]
    return {
        "scope": "Retained in-memory events, not lifetime totals.",
        "events": len(rows),
        "requests": len({event.request_id for event in rows if event.request_id is not None}),
        "tasks": len({event.task_id for event in rows if event.task_id is not None}),
        "failure_events": sum(count for name, count in names.items() if name.endswith("_failed")),
        "by_component": dict(sorted(components.items())),
        "by_event": dict(sorted(names.items())),
        "first_at": min(times).isoformat() if times else None,
        "last_at": max(times).isoformat() if times else None,
        "duration_seconds": (max(times) - min(times)).total_seconds() if times else None,
    }
