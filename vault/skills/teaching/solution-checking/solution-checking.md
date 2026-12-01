---
name: solution-checking
id: teaching.solution-checking
domain: teaching
description: Separate answer validity, completeness, requested form, assumptions, and evidence when checking a proposed mathematics solution.
related:
- skill: teaching.algebra
  description: Use for algebra practice when the task requires it.
- skill: teaching.inequalities
  description: Use for inequality practice when the task requires it.
- skill: teaching.statistics
  description: Use for descriptive statistics when the task requires it.
- skill: teaching.explain-first-interrogator
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Mathematical solution checking

## Procedure

1. Preserve the original problem and the learner's actual answer. Confirm a word-problem translation and requested domain before judging it.
2. Identify the obligation: every root of an equation; a complete interval set for an inequality; polynomial identity plus requested form; an exact or explicitly rounded statistic; a geometric quantity with units.
3. Compute an independent result or residual. For rational numeric calculations, the existing `shell` tool can run standard-library `Fraction` code with confirmed numeric inputs. Do not execute, eval, exec, or dynamically parse arbitrary learner text.
4. For equations, substitute into the original and establish completeness. For polynomial identities, compare coefficients. For inequalities, combine sign intervals with endpoint checks. For statistics, check observations and convention separately.
5. State evidence precisely: independently calculated, manually reasoned, or not verified. Separate final-answer correctness from the validity of every intermediate step. If a check fails or is inconclusive, leave the answer ungraded and explain the limit.
6. Diagnose the first demonstrated discrepancy. Do not infer a student's misconception or mastery from one final value alone.

## Available verification boundary

The revamp exposes generic `shell`, `web_search`, and optional `sql_executor` tools, subject to existing domain grants. It does not expose the earlier mathematics-checker tools or journey endpoints. Never claim those tools ran, fabricate a verification status, or install missing mathematics packages to make a claim true. If an independent check needs unavailable software, state that limitation or use a supported alternative.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. The old subject-specific MCP checkers, predefined problem-bank API, and server-controlled journey API are not present in this revamp. No skill note alone restores them.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/inequalities/inequalities|teaching.inequalities]]
- [[skills/teaching/statistics/statistics|teaching.statistics]]
- [[skills/teaching/explain-first-interrogator/explain-first-interrogator|teaching.explain-first-interrogator]]
