---
name: inequalities
id: teaching.inequalities
domain: teaching
description: Solve and check real linear/quadratic inequality solution sets with sign reversal, sign charts, and correct endpoint inclusion.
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

# Inequality practice

## Procedure

1. Preserve the comparison sign, both sides, variable, and domain. Distinguish an interval solution set from one satisfying example.
2. For linear inequalities, show when multiplication or division by a negative reverses the relation. Avoid division by a quantity whose sign is unknown.
3. For quadratics, move everything to one side, find all real critical points, and test the sign on every resulting interval. Account for repeated roots and the sign of the leading coefficient.
4. Include roots only for non-strict comparisons when equality holds. Infinity is always open. Describe empty and all-real solution sets explicitly.
5. Check representative interior points, roots, and an exterior point against the original inequality. Combine this with the critical-point/sign analysis to establish completeness; sampling alone is insufficient.
6. For a learner error, ask for the step where the sign or boundary changed; offer a conceptual hint before a worked solution.

Checks: `-2*x + 3 <= 11` has solution `[-4, inf)`. `x^2 - 5*x + 6 >= 0` has `(-inf, 2] U [3, inf)`. Variable denominators require separate domain and sign analysis; do not silently treat them as polynomials.

## SymPy verification

Call `verify_inequality_answer` with the original expression, relation and rhs, and the full proposed real interval set. Use `[-4, inf)`, `(-inf, 2] U [3, inf)`, `{0}`, `empty`, or `R`. Constant, linear and quadratic rational polynomials are supported. It verifies the complete set and endpoint inclusion, not just selected test values.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/interactive-tutor/interactive-tutor|teaching.interactive-tutor]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
