import asyncio

from fastapi.testclient import TestClient

from orchestrator.orchestrator import Orchestrator
from tasks.request import Request


def test_idle_capacity_and_no_sensitive_configuration():
    runtime = Orchestrator(max_concurrent_requests=2, max_concurrent_tasks=3)
    assert runtime.status() == {"submitted_requests": 0, "active_requests": 0,
        "waiting_requests": 0, "request_capacity": 2, "available_request_slots": 2,
        "task_capacity_per_request": 3}


def test_queued_request_is_counted_and_cancellation_releases_it(monkeypatch):
    runtime = Orchestrator(max_concurrent_requests=1)
    async def run():
        await runtime.request_semaphore.acquire()
        task = asyncio.create_task(runtime.submit(Request("queued", "test query")))
        await asyncio.sleep(0)
        assert runtime.status()["waiting_requests"] == 1
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        assert runtime.status()["submitted_requests"] == 0
        runtime.request_semaphore.release()
    asyncio.run(run())


def test_active_snapshot_reports_available_slots():
    runtime = Orchestrator(max_concurrent_requests=2)
    runtime.submitted_request_ids.update({"one", "two", "three"})
    runtime.active_requests["one"] = object()
    snapshot = runtime.status()
    assert snapshot["waiting_requests"] == 2 and snapshot["available_request_slots"] == 1
    assert "one" not in str(snapshot)


def test_runtime_http_preserves_existing_health_endpoint():
    from api.app import app
    http = TestClient(app)
    assert http.get("/health").json() == {"status": "ok"}
    response = http.get("/runtime")
    assert response.status_code == 200
    data = response.json()
    assert data["skills"]["ok"] and data["skills"]["registered"] >= 19
    assert data["external_services_checked"] is False
    assert "API_KEY" not in response.text and "server_url" not in response.text
