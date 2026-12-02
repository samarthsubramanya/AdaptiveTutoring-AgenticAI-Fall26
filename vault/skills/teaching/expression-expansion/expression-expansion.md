---
name: expression-expansion
id: teaching.expression-expansion
domain: teaching
description: Expand products and powers by distribution, preserve signs, and verify polynomial coefficients.
related:
- skill: teaching.factoring
  description: Use for polynomial factoring when the task requires it.
- skill: teaching.algebra
  description: Use for algebra practice when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Polynomial expansion

## Procedure

1. Preserve the original expression, parentheses, and exponent. Clarify missing multiplication or ambiguous notation.
2. Apply distribution to every term and carry the sign of each product. For powers, account for cross terms; `(a+b)^2` is not `a^2+b^2`.
3. Combine like powers of the same variable and report the requested expanded form in a consistent order.
4. Independently multiply coefficient lists or re-expand by another grouping and compare all coefficients. Numerical spot checks can detect errors but do not establish an identity.
5. Explain the first mismatched coefficient for an attempted answer. A factored but equivalent answer may not satisfy an expansion request.

`(x+2)*(x-3)=x^2-x-6`; `(x+2)^2=x^2+4*x+4`. For numeric checking, use only confirmed coefficients in standard-library arithmetic; never evaluate arbitrary expression text as Python.

## SymPy verification

Call `verify_symbolic_answer` with operation `expand`. Supply the original product or power and proposed expanded polynomial. An equivalent expression left as an unexpanded product can return `needs_form`.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/factoring/factoring|teaching.factoring]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
