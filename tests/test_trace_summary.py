from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from observability.event import RuntimeEvent
from observability.summary import summarize_events
from observability.sinks.frontend import FrontendSink


def event(name="request_completed", component="orchestrator", request="r1", task=None, seconds=0):
    return RuntimeEvent(timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds),
                        component=component, event=name, request_id=request, task_id=task,
                        data={"secret": "never expose this"})


def test_empty_window_is_explicitly_unknown_not_zero_duration():
    result = summarize_events([])
    assert result["events"] == 0 and result["duration_seconds"] is None
    assert result["first_at"] is None and result["by_component"] == {}


def test_out_of_order_trace_counts_unique_ids_and_failures():
    rows = [event(seconds=5), event("tool_call_failed", "worker", task="t1", seconds=2),
            event("tool_call_started", "worker", task="t1", seconds=1),
            event(request="r2", seconds=8)]
    result = summarize_events(rows)
    assert result["events"] == 4 and result["requests"] == 2 and result["tasks"] == 1
    assert result["failure_events"] == 1 and result["duration_seconds"] == 7
    assert result["by_component"] == {"orchestrator": 2, "worker": 2}
    assert "secret" not in str(result)


def test_filters_are_combined_without_mutating_input():
    rows = [event(), event(component="worker"), event(request="r2")]
    result = summarize_events(rows, component="orchestrator", request_id="r1")
    assert result["events"] == 1 and len(rows) == 3


def test_naive_and_aware_timestamps_share_utc_window():
    naive = RuntimeEvent(datetime(2026, 1, 1), "test", "ready")
    assert summarize_events([naive, event(seconds=2)])["duration_seconds"] == 2


def test_endpoint_reports_retained_window_only(monkeypatch):
    import api.app as api
    sink = FrontendSink(max_events=2)
    sink.emit(event("old_event"))
    sink.emit(event(seconds=1))
    sink.emit(event(seconds=2, component="worker"))
    monkeypatch.setattr(api, "frontend_sink", sink)
    result = TestClient(api.app).get("/observability/summary").json()
    assert result["events"] == 2 and "old_event" not in result["by_event"]
    assert TestClient(api.app).get("/observability/summary?component=worker").json()["events"] == 1
