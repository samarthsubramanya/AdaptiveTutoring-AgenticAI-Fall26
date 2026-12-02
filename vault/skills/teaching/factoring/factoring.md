---
name: factoring
id: teaching.factoring
domain: teaching
description: Produce and verify the requested factored form, including constant factors and multiplicities.
related:
- skill: teaching.expression-expansion
  description: Use for polynomial expansion when the task requires it.
- skill: teaching.equation-solving
  description: Use for equation solving when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Polynomial factoring

## Procedure

1. Establish the variable and coefficient domain (integers, rationals, reals, or complex numbers). Ask what form is requested when ambiguous.
2. Extract a greatest common factor, then consider difference of squares, perfect-square trinomials, or quadratic factors with the correct product and sum.
3. Preserve constant factors and repeated factors. A polynomial irreducible over the rationals may factor over the reals or complex numbers.
4. Re-expand the proposed factors and compare every coefficient with the original polynomial. Equality at selected x values alone does not prove a factorization.
5. Distinguish a mathematically equivalent expression from one that fulfills the requested factored form. If it does not factor over the chosen domain, explain why rather than invent factors.
6. In tutoring mode, ask the learner for the common factor or candidate pair before supplying it.

`x^2-9=(x-3)*(x+3)`. `2*x^2-8=2*(x-2)*(x+2)`; dropping 2 changes the polynomial. `x^2+1` is irreducible over the reals.

## SymPy verification

Call `verify_symbolic_answer` with operation `factor`, the original polynomial and proposed factorization. It checks rational polynomial equivalence and fully factored form over the rationals separately; `needs_form` is not a correct factored answer. Irreducible rational factors may remain.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/expression-expansion/expression-expansion|teaching.expression-expansion]]
- [[skills/teaching/equation-solving/equation-solving|teaching.equation-solving]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
