---
name: equation-solving
id: teaching.equation-solving
domain: teaching
description: Find complete real solutions of linear/quadratic equations, preserve restrictions, and substitute into the original equation.
related:
- skill: teaching.algebra
  description: Use for algebra practice when the task requires it.
- skill: teaching.factoring
  description: Use for polynomial factoring when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Equation solving

## Procedure

1. Fix the original equation, variable, real/complex domain, and any restrictions. Work over the reals unless the task specifies otherwise and state this assumption.
2. Reduce a linear equation to `a*x=b`. Handle `a=0,b=0` (all allowed x) and `a=0,b!=0` (none) separately.
3. For a quadratic `a*x^2+b*x+c=0` with a!=0, inspect the discriminant. Give both real roots when positive, one distinct root when zero, and no real roots when negative.
4. Preserve exact fractions and radicals. Check every candidate against the original equation and exclusion conditions, especially after squaring, cancellation, or clearing denominators.
5. A correct proposed root may still be an incomplete solution set. Separate candidate validity from completeness and from proof of the student's intermediate reasoning.
6. In guided practice, let the learner propose the next inverse operation before revealing the complete worked answer.

For `x^2-5*x+6=0`, roots are 2 and 3; just 2 is incomplete. For `x^2+1=0`, there are no real roots, not no complex roots. Variable-denominator and transcendental equations need additional analysis beyond this basic workflow.

## SymPy verification

Call `verify_symbolic_answer(operation="solve", expression=<original left side>, rhs=<original right side>, answer=<all proposed real roots>)`. Use comma-separated roots, `empty`, or `R`. A single satisfying root of a two-root equation is incorrect because the required set is incomplete. Variable denominators and higher-degree solving are outside this checker.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/factoring/factoring|teaching.factoring]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
