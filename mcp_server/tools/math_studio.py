"""Expose deterministic inequalities and statistics to skill workers."""

from typing import Literal

from tutoring.inequalities import InequalitySpec, verify as check_inequality
from tutoring.statistics import Metric, StatisticsSpec, verify as check_statistic


async def verify_inequality_answer(expression: str, answer: str,
                                   relation: Literal["<", "<=", ">", ">="] = "<=",
                                   rhs: str = "0", variable: Literal["x", "y", "t"] = "x") -> dict:
    """Verify all real intervals for a bounded linear/quadratic inequality.

    Confirm the expression, right side, variable and comparison with the user.
    Use interval notation: (-inf, 4], (-inf, -2] U [2, inf), {0}, or empty.
    """
    try:
        return check_inequality(InequalitySpec(expression=expression, relation=relation, rhs=rhs, variable=variable), answer)
    except ValueError as exc:
        return {"status": "unsupported", "message": str(exc)}


async def verify_statistics_answer(values: list[str], answer: str,
                                    metric: Metric = "mean",
                                    convention: Literal["population", "sample"] = "population") -> dict:
    """Check a statistic on 1–100 rational observations; ask which variance convention applies.

    Metrics: mean, median (Q2), range, variance, standard_deviation, q1, q3, iqr.
    Quartiles use the median of each half; with an odd count the median is left out of both halves.
    Grading uses exact arithmetic; a decimal is accepted when correctly rounded to the places given.
    This tool does not support inferential tests, correlations, or causal claims.
    """
    try:
        return check_statistic(StatisticsSpec(values=values, metric=metric, convention=convention), answer)
    except ValueError as exc:
        return {"status": "unsupported", "message": str(exc)}
