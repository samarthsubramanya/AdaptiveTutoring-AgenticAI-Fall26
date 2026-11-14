"""Check a proposed execution budget without calling execution tools."""
from worker.execution_budget import ExecutionBudget


def preview_budget(limits: dict, used: dict | None = None) -> dict:
    """Return deterministic allowances for caller-supplied preview counters.

    This is not the state of a live task. Bounds limit preview computation;
    they do not change the execution runtime's supported budget values.
    """
    if not isinstance(limits, dict) or len(limits) > 32:
        raise ValueError("Provide at most 32 tool limits.")
    if used is None:
        used = {}
    if not isinstance(used, dict) or len(used) > 32:
        raise ValueError("Provide at most 32 usage counters.")
    if any(not isinstance(name, str) or not name.strip() or len(name) > 80 for name in limits):
        raise ValueError("Tool names must contain between 1 and 80 characters.")
    if any(type(limit) is not int or not 0 <= limit <= 1000 for limit in limits.values()):
        raise ValueError("Preview limits must be integers between 0 and 1000.")
    for name, count in used.items():
        if name not in limits or type(count) is not int or not 0 <= count <= limits[name]:
            raise ValueError("Usage must be an integer within its declared tool limit.")
    budget = ExecutionBudget()
    budget.register_tool_limits(limits)
    for name, count in used.items():
        for _ in range(count):
            budget.reserve_tool(name)
    return {"scope": "preview", "authority_changed": False, **budget.snapshot()}
