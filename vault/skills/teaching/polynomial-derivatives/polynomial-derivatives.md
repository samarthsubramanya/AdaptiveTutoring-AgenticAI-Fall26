---
name: polynomial-derivatives
id: teaching.polynomial-derivatives
domain: teaching
description: Differentiate polynomial terms with the power rule and distinguish symbolic verification from finite-difference sanity checks.
related:
- skill: teaching.algebra
  description: Use for algebra practice when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.interactive-tutor
  description: Use for interactive mathematics tutoring when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Polynomial derivatives

## Procedure

1. Identify the variable and confirm the expression is a polynomial in it. Treat other explicitly declared constants consistently.
2. Apply `d(a*x^n)/dx = a*n*x^(n-1)` term by term; a constant differentiates to zero. Combine terms and preserve coefficients and signs.
3. Verify by independently applying the power rule to the original coefficient list. Include the zero and constant-polynomial cases.
4. A numerical finite-difference comparison is only an approximate sanity check; it is not a proof of the symbolic derivative.
5. For a learner mistake, ask which term produced the coefficient/exponent in question. Use one parallel term before showing the whole derivative if guided practice was requested.

The derivative of `x^3-2*x+7` is `3*x^2-2`. The derivative of `5` is `0`. This skill does not imply the old symbolic checker or a general calculus/proof grader is installed; non-polynomial differentiation requires a different justified method.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. The old subject-specific MCP checkers, predefined problem-bank API, and server-controlled journey API are not present in this revamp. No skill note alone restores them.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/interactive-tutor/interactive-tutor|teaching.interactive-tutor]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
