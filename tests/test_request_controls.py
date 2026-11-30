import asyncio

import httpx
import pytest

import api.app as api


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.setattr(api, "request_store", {})
    monkeypatch.setattr(api, "request_tasks", {})
    monkeypatch.setattr(api, "active_request_ids", set())


def client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app), base_url="http://test")


@pytest.mark.asyncio
async def test_list_filters_orders_and_paginates_without_results():
    for index, status in enumerate(["completed", "running", "completed"]):
        record = api.RequestRecord(request_id=f"r{index}", query=f"Question {index}", status=status,
                                   result={"content": "large response"})
        api.request_store[record.request_id] = record
    async with client() as http:
        result = (await http.get("/requests?status=completed&limit=1")).json()
        assert result["total"] == 2 and result["items"][0]["request_id"] == "r2"
        assert "result" not in result["items"][0]
        assert (await http.get("/requests?q=QUESTION%201")).json()["total"] == 1
        assert (await http.get("/requests?offset=20")).json()["items"] == []
        for query in ["limit=0", "offset=-1", "status=bogus"]:
            assert (await http.get("/requests?" + query)).status_code == 422


@pytest.mark.asyncio
async def test_running_cancel_stops_work_and_releases_tracking(monkeypatch):
    started = asyncio.Event()
    stopped = asyncio.Event()
    async def submit(request):
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()
    monkeypatch.setattr(api.orchestrator, "submit", submit)
    async with client() as http:
        record = (await http.post("/requests", json={"query": "  research this  "})).json()
        await asyncio.wait_for(started.wait(), 2)
        path = f"/requests/{record['request_id']}/cancel"
        response = await http.post(path)
        assert response.status_code == 200 and response.json()["status"] == "cancelled"
        assert stopped.is_set()
        assert (await http.post(path)).json()["status"] == "cancelled"
        assert not api.request_tasks and not api.active_request_ids
        assert record["query"] == "research this"


@pytest.mark.asyncio
async def test_cancel_before_execution_also_updates_record():
    record = api.RequestRecord(request_id="queued", query="Question", status="submitted")
    api.request_store["queued"] = record
    api.active_request_ids.add("queued")
    task = asyncio.create_task(asyncio.sleep(30))
    api.request_tasks["queued"] = task
    task.add_done_callback(lambda done: api.finish_request(done, "queued"))
    await api.cancel_request("queued")
    assert record.status == "cancelled"
    assert "queued" not in api.active_request_ids


@pytest.mark.asyncio
async def test_cancel_unknown_and_terminal_requests():
    async with client() as http:
        assert (await http.post("/requests/missing/cancel")).status_code == 404
        for status in ["completed", "failed"]:
            api.request_store[status] = api.RequestRecord(request_id=status, query="Q", status=status)
            assert (await http.post(f"/requests/{status}/cancel")).status_code == 409
            assert api.request_store[status].status == status


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [{"query": "   "}, {"query": "x" * 5001},
    {"query": 123}, {"query": "valid", "status": "completed"}])
async def test_bad_submissions_do_not_reserve_ids(body):
    async with client() as http:
        assert (await http.post("/requests", json=body)).status_code == 422
    assert not api.active_request_ids and not api.request_store and not api.request_tasks
