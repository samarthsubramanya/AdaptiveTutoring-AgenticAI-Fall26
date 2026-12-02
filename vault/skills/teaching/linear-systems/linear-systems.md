---
name: linear-systems
id: teaching.linear-systems
domain: teaching
description: Solve two-variable linear systems by substitution or elimination and distinguish unique, inconsistent, and dependent cases.
related:
- skill: teaching.algebra
  description: Use for algebra practice when the task requires it.
- skill: teaching.equation-solving
  description: Use for equation solving when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Two-variable linear systems

## Procedure

1. Write both original equations with the variable order explicit. Confirm the student's proposed pair is ordered consistently.
2. Choose substitution or elimination and show why the operation preserves simultaneous solutions. Apply any row scaling to the whole equation.
3. For `a*x+b*y=e`, `c*x+d*y=f`, compute `D=a*d-b*c`. A nonzero D gives a unique solution; exact fractions avoid rounding drift.
4. If D=0, compare the augmented equations: inconsistent rows mean no solution; consistent dependent rows mean infinitely many, which must be parameterized rather than replaced by one example.
5. Substitute the candidate pair into both original equations and report both residuals. One satisfied equation alone is insufficient.
6. Ask for the learner's elimination/substitution step when diagnosing mistakes; preserve the original system for the final check.

For `2*x+y=7`, `x-y=2`, the pair `(3,1)` satisfies both. For `x+y=2`, `2*x+2*y=5`, no solution exists. Standard-library `Fraction` arithmetic is sufficient for rational 2x2 examples; no removed application endpoint is required.

## SymPy verification

Call `verify_linear_system_answer` with exactly two `{a,b,c}` dictionaries for `a*x+b*y=c`, using rational numeric strings. Submit `(x,y)`, `x=value,y=value`, `no solutions`, or `infinitely many solutions`. The tool substitutes unique pairs into both equations and checks rank for classification. A valid pair in a dependent system is `incomplete`, not the whole solution family; parametrized-family proofs remain unsupported.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/equation-solving/equation-solving|teaching.equation-solving]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
