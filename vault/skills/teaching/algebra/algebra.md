---
name: algebra
id: teaching.algebra
domain: teaching
description: Guide algebra practice by preserving the original problem, eliciting an attempt when tutoring is requested, and checking equivalent transformations.
related:
- skill: teaching.equation-solving
  description: Use for equation solving when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.interactive-tutor
  description: Use for interactive mathematics tutoring when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Algebra practice

## Procedure

1. Establish the original equation/expression, variable, domain, and requested form. Confirm ambiguous word-problem translations before computing.
2. For tutoring, ask what the learner tried and locate the first unsupported step. For a direct solution request, answer it without imposing an unsolicited assessment.
3. Use inverse operations consistently on both sides. Explain distribution, combining like terms, and restrictions before cancelling or dividing.
4. For polynomial equations, find every real solution and substitute each into the original equation. For identities, compare expanded coefficients; a few matching values do not prove an identity.
5. If a step introduced possible extraneous roots or excluded denominators, check those conditions explicitly. State any unsupported case rather than asserting a grade.
6. In guided practice, give one hint, wait for the learner's response, and follow helped success with a different unaided problem when requested.

For `3(x - 2) = 12`, dividing by 3 gives `x - 2 = 4`, then `x = 6`; the original left side is 12 at 6. Keep worked answers out of the initial hint when the learner is practicing.

## SymPy verification

Use `verify_symbolic_answer` with operation `solve`, `simplify`, `expand`, `factor`, or `differentiate` as appropriate. Supply explicit multiplication and the original left and right sides for equations. Solving is limited to constant, linear and quadratic real equations; polynomial transformations support rational coefficients and degree up to eight.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/equation-solving/equation-solving|teaching.equation-solving]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/interactive-tutor/interactive-tutor|teaching.interactive-tutor]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
