"""Mathematical edge cases and HTTP contracts for the two added skills."""

import asyncio

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
import sympy as sp

from tutoring.inequalities import InequalitySpec, solve, verify
from tutoring.statistics import StatisticsSpec, summarize, verify as statistics_verify
from tutoring.studio_api import router
from skills.registry import SKILLS

app = FastAPI()
app.include_router(router)
client = TestClient(app)


@pytest.mark.parametrize("lhs,relation,rhs,answer,status", [
    ("2*x+3", "<=", "11", "(-inf, 4]", "correct"),
    ("2*x+3", "<=", "11", "(-inf, 4)", "incorrect"),
    ("-2*x+3", "<", "11", "(-4, inf)", "correct"),
    ("x^2", ">=", "4", "(-inf, -2] U [2, inf)", "correct"),
    ("x^2", ">=", "4", "[2, inf)", "incorrect"),
    ("x^2", "<=", "0", "{0}", "correct"),
    ("x^2", "<", "0", "empty", "correct"),
    ("x^2", ">=", "0", "R", "correct"),
    ("1", "<", "2", "(-inf, inf)", "correct"),
    ("2", "<", "1", "empty", "correct"),
    ("x^2", "<", "2", "(-sqrt(2), sqrt(2))", "correct"),
    ("x", "<", "1", "[-inf, 1)", "invalid_input"),
    ("x", "<", "1", "(2, 1)", "invalid_input"),
    ("x", "<", "1", "__import__('os')", "invalid_input"),
])
def test_inequality_solution_sets(lhs, relation, rhs, answer, status):
    assert verify(InequalitySpec(expression=lhs, relation=relation, rhs=rhs), answer)["status"] == status


@pytest.mark.parametrize("text", ["x^3", "x/(x-1)", "__import__('os')", "x^999999", "sin(x)"])
def test_unsupported_or_unsafe_inequality(text):
    with pytest.raises(ValueError):
        solve(InequalitySpec(expression=text))


@pytest.mark.parametrize("metric,convention,answer", [
    ("mean", "population", "3"), ("median", "population", "3"),
    ("range", "population", "4"), ("variance", "population", "2"),
    ("variance", "sample", "5/2"), ("standard_deviation", "sample", "sqrt(5/2)"),
])
def test_statistics_conventions(metric, convention, answer):
    spec = StatisticsSpec(values=["1", "2", "3", "4", "5"], metric=metric, convention=convention)
    assert statistics_verify(spec, answer)["status"] == "correct"


def test_statistics_ties_and_rounding():
    assert summarize(StatisticsSpec(values=["-2", "-2", "1", "1"]))["modes"] == ["-2", "1"]
    spec = StatisticsSpec(values=["1", "2", "2"])
    assert statistics_verify(spec, "1.666667")["status"] == "correct"
    assert statistics_verify(spec, "nan")["status"] == "invalid_input"


@pytest.mark.parametrize("values,metric,convention,answer,status", [
    # mean 5/3 = 1.6666…: a decimal is graded at the places the student wrote
    (["1", "2", "2"], "mean", "population", "1.67", "correct"),
    (["1", "2", "2"], "mean", "population", "1.7", "correct"),
    (["1", "2", "2"], "mean", "population", "1.6667", "correct"),
    (["1", "2", "2"], "mean", "population", "1.66", "incorrect"),
    (["1", "2", "2"], "mean", "population", "1.6666", "incorrect"),
    (["1", "2", "2"], "mean", "population", "2", "incorrect"),
    # sample sd of 1, 2, 4, 7 = sqrt(7) = 2.6457…; population sd of 2, 4, 4, 4, 5, 5, 7, 8 = 1.7633…
    (["1", "2", "4", "7"], "standard_deviation", "sample", "2.65", "correct"),
    (["1", "2", "4", "7"], "standard_deviation", "sample", "2.646", "correct"),
    (["1", "2", "4", "7"], "standard_deviation", "sample", "2.64", "incorrect"),
    (["1", "2", "4", "7"], "standard_deviation", "population", "2.65", "incorrect"),
    (["2", "4", "4", "4", "5", "5", "7", "8"], "standard_deviation", "population", "1.76", "correct"),
    (["2", "4", "4", "4", "5", "5", "7", "8"], "standard_deviation", "population", "-1.76", "incorrect"),
])
def test_statistics_accept_correctly_rounded_decimals(values, metric, convention, answer, status):
    assert statistics_verify(StatisticsSpec(values=values, metric=metric, convention=convention), answer)["status"] == status


@pytest.mark.parametrize("values,q1,q3", [
    (["1", "2", "3", "4", "5", "6", "7"], 2, 6),        # odd n: the median 4 is in neither half
    (["1", "2", "3", "4", "5", "6", "7", "8"], 2.5, 6.5),  # even n: halves split evenly
    (["7", "1", "5", "3"], 2, 6),                        # unsorted input is sorted first
    (["1", "2", "10"], 1, 10),
    (["3", "9"], 3, 9),
    (["1/2", "3/2", "5/2", "7/2"], 1, 3),
])
def test_quartiles_use_median_of_halves(values, q1, q3):
    metrics = summarize(StatisticsSpec(values=values))["metrics"]
    assert (metrics["q1"], metrics["q3"], metrics["iqr"]) == (q1, q3, q3 - q1)
    for metric, answer in (("q1", q1), ("q3", q3), ("iqr", q3 - q1)):
        assert statistics_verify(StatisticsSpec(values=values, metric=metric), str(answer))["status"] == "correct"


def test_quartiles_need_two_observations():
    assert summarize(StatisticsSpec(values=["7"]))["metrics"]["q1"] is None
    for metric in ("q1", "q3", "iqr"):
        with pytest.raises(ValueError, match="Quartiles need at least two observations"):
            summarize(StatisticsSpec(values=["7"], metric=metric))
    assert client.post("/studio/statistics/check", json={"values": ["7"], "answer": "0", "metric": "iqr"}).status_code == 422
    result = client.post("/studio/statistics/check", json={"values": ["1", "2", "3", "4", "5", "6", "7"], "answer": "4", "metric": "iqr"})
    assert result.status_code == 200 and result.json()["status"] == "correct"


def test_statistics_mcp_tool_accepts_quartile_metrics():
    from mcp_server.tools.math_studio import verify_statistics_answer
    assert asyncio.run(verify_statistics_answer(["3", "9"], "6", metric="iqr"))["status"] == "correct"
    assert asyncio.run(verify_statistics_answer(["7"], "0", metric="q1"))["status"] == "unsupported"


@pytest.mark.parametrize("lhs,relation,rhs,segments,solution", [
    ("x^2", "<=", "0", [{"low": 0.0, "high": 0.0, "left_open": False, "right_open": False}], "{0}"),
    ("x^2-2*x+1", "<=", "0", [{"low": 1.0, "high": 1.0, "left_open": False, "right_open": False}], "{1}"),
    ("x^2", "<", "0", [], "empty"),
    ("2*x+3", "<=", "11", [{"low": None, "high": 4.0, "left_open": True, "right_open": False}], "(-inf, 4]"),
    ("x^2", "<", "4", [{"low": -2.0, "high": 2.0, "left_open": True, "right_open": True}], "(-2, 2)"),
    ("x^2", ">", "0", [{"low": None, "high": 0.0, "left_open": True, "right_open": True},
                       {"low": 0.0, "high": None, "left_open": True, "right_open": True}], "(-inf, 0) U (0, inf)"),
])
def test_inequality_number_line_segments(lhs, relation, rhs, segments, solution):
    result = solve(InequalitySpec(expression=lhs, relation=relation, rhs=rhs))
    assert result["segments"] == segments and result["solution"] == solution


def test_isolated_point_inside_a_union_becomes_a_closed_segment(monkeypatch):
    # Degree-2 inequalities never yield interval-plus-point, so feed the mixed set directly.
    mixed = sp.Union(sp.Interval(2, 3), sp.FiniteSet(0))
    monkeypatch.setattr(sp, "solve_univariate_inequality", lambda *a, **k: mixed)
    assert sorted(solve(InequalitySpec(expression="x^2"))["segments"], key=lambda s: s["low"]) == [
        {"low": 0.0, "high": 0.0, "left_open": False, "right_open": False},
        {"low": 2.0, "high": 3.0, "left_open": False, "right_open": False},
    ]


@pytest.mark.parametrize("answer,status", [
    ("{0}", "correct"), ("[0, 0]", "correct"), ("{0} U [1, 2]", "incorrect"), ("(-inf, 0]", "incorrect"), ("empty", "incorrect"),
])
def test_isolated_point_answers(answer, status):
    result = verify(InequalitySpec(expression="x^2", relation="<=", rhs="0"), answer)
    assert result["status"] == status
    assert result["segments"] == [{"low": 0.0, "high": 0.0, "left_open": False, "right_open": False}]


def test_single_observation_and_fractional_data():
    assert summarize(StatisticsSpec(values=["1/3"]))["exact"] == "1/3"
    assert summarize(StatisticsSpec(values=["7"], convention="sample"))["metrics"]["variance"] is None
    with pytest.raises(ValueError):
        summarize(StatisticsSpec(values=["7"], convention="sample", metric="variance"))


@pytest.mark.parametrize("values", [["1/0"], ["inf"], ["sqrt(2)"], ["1000001"]])
def test_invalid_statistics(values):
    with pytest.raises(ValueError):
        summarize(StatisticsSpec(values=values))


def test_http_validation_and_skill_discovery():
    assert [s["id"] for s in client.get("/studio/skills").json()] == ["algebra", "inequalities", "statistics", "geometry"]
    result = client.post("/studio/inequalities/check", json={"expression": "x^2", "relation": ">=", "rhs": "4", "answer": "(-inf, -2] U [2, inf)"})
    assert result.status_code == 200 and result.json()["status"] == "correct"
    assert result.json()["segments"] == [
        {"low": None, "high": -2.0, "left_open": True, "right_open": False},
        {"low": 2.0, "high": None, "left_open": False, "right_open": True},
    ]
    assert client.post("/studio/statistics/check", json={"values": [], "answer": "0"}).status_code == 422
    assert client.post("/studio/statistics/check", json={"values": ["1"], "answer": "0", "metric": "variance", "convention": "sample"}).status_code == 422
    assert client.post("/studio/inequalities/check", json={"expression": "x", "relation": "=", "answer": "1"}).status_code == 422
    for skill in SKILLS.values():
        assert skill.load().strip()
