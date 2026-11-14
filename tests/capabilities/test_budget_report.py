import pytest

from worker.budget_report import preview_budget
from worker.execution_budget import ExecutionBudget


def test_snapshot_has_stable_order_and_does_not_consume_allowances():
    budget = ExecutionBudget()
    budget.register_tool_limits({"web_search": 0, "shell": 3})
    budget.reserve_tool("shell")
    snapshot = budget.snapshot()
    assert [row["name"] for row in snapshot["tools"]] == ["shell", "web_search"]
    assert snapshot["limited"] == 2 and snapshot["exhausted"] == 1
    assert snapshot["reserved_calls"] == 1
    assert budget.remaining_for("shell") == 2
    snapshot["tools"][0]["remaining"] = -999
    assert budget.snapshot()["tools"][0]["remaining"] == 2


def test_unlimited_tool_usage_is_not_falsely_reported_as_zero():
    budget = ExecutionBudget()
    budget.reserve_tool("shell")
    row = budget.snapshot(("shell",))["tools"][0]
    assert row == {"name": "shell", "limited": False, "limit": None,
                   "used": None, "remaining": None, "exhausted": False}


def test_lowered_limits_preserve_prior_reservations_in_status():
    budget = ExecutionBudget()
    budget.register_tool_limits({"shell": 4})
    budget.reserve_tool("shell")
    budget.reserve_tool("shell")
    budget.register_tool_limits({"shell": 1})
    row = budget.snapshot()["tools"][0]
    assert row["used"] == 2 and row["remaining"] == 0 and row["exhausted"]


@pytest.mark.parametrize("names", ["shell", ("",), (None,)])
def test_snapshot_rejects_invalid_requested_names(names):
    with pytest.raises(ValueError):
        ExecutionBudget().snapshot(names)


def test_preview_is_explicitly_not_live_execution_and_leaves_inputs_unchanged():
    limits, used = {"shell": 3, "web_search": 1}, {"shell": 2}
    result = preview_budget(limits, used)
    assert result["scope"] == "preview" and not result["authority_changed"]
    assert result["tools"][0]["remaining"] == 1
    assert limits == {"shell": 3, "web_search": 1} and used == {"shell": 2}
    assert preview_budget({})["tools"] == []


@pytest.mark.parametrize("limits, used", [
    ({"shell": -1}, {}), ({"shell": True}, {}), ({"shell": 1001}, {}),
    ({"shell": "2"}, {}), ({"shell": 1}, {"shell": 2}),
    ({"shell": 1}, {"shell": True}), ({"shell": 1}, {"unknown": 0}),
    ({"": 2}, {}), ({"x" * 81: 2}, {}), ([], {}), ({}, []),
])
def test_preview_rejects_invalid_or_inconsistent_counters(limits, used):
    with pytest.raises(ValueError):
        preview_budget(limits, used)


def test_preview_rejects_unbounded_tool_collections():
    with pytest.raises(ValueError, match="32"):
        preview_budget({f"tool_{number}": 1 for number in range(33)})
