---
name: interactive-tutor
id: teaching.interactive-tutor
domain: teaching
description: Sequence a learner attempt, diagnosis, graduated hints, prerequisite review, and a fresh unaided problem using explicit conversation evidence.
related:
- skill: teaching.algebra
  description: Use for algebra practice when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
- skill: teaching.unassisted-evidence-checkpoint
  description: Distinguish fresh independent work from helped success.
- skill: teaching.stuck-and-error-diagnosis-coach
  description: Locate an observed difficulty before choosing prerequisite review.
---

# Interactive mathematics tutoring

## Procedure

1. Establish the learner's goal, subject, current problem, and any attempt they actually supplied. Start with one suitable problem, not an unsolicited syllabus.
2. For practice, ask for an attempt before giving help. Diagnose from the learner's work, then provide a conceptual hint; ask what they tried before moving to a more procedural hint. Never invent attempts or answers on the learner's behalf.
3. If the difficulty points to a prerequisite, present one focused prerequisite and explain how it relates to the original. Return to the original problem after the prerequisite is addressed.
4. After an assisted success, offer a different problem to try unaided when the learner wants further practice. Keep assisted and unaided outcomes distinct; a corrected retry is not a first-attempt success.
5. Generate further appropriately varied problems on request; check each proposed problem's solvability, assumptions, and intended answer before presenting it. Use a different item, not only a renamed solved example, for an independence check.
6. Stop and ask for the next learner turn when it is needed. A Worker cannot observe future student answers inside one asynchronous request. The current Chat sends independent requests: use only history explicitly supplied in this request or made available through an authorized mechanism. Offer a compact problem/attempt/hint recap the learner can include next time.
7. Describe the support recommendation using observed evidence. Do not claim server-enforced hint gates, stored learner mastery, persistent journey sessions, or automatically recorded STUDENT.md evidence.

## Scope

These are model-facing teaching instructions, not a replacement for the removed journey engine. A request for a direct worked solution should receive that solution with checks, rather than being forced into a practice dialogue. When tutoring is requested, maintain the learner's cognitive work and explicitly request their response before progressing.

## SymPy verification

Before judging a supported learner answer, use the matching bounded verifier described in `teaching.solution-checking`. Before offering a generated problem, independently verify your own proposed answer and label it as internal preparation, not a learner attempt. Do not reveal the tool’s expected answer prematurely during requested practice. This adds answer verification, not persistent sessions, automatic mastery or server-enforced hint gates.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/algebra/algebra|teaching.algebra]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
- [[skills/teaching/unassisted-evidence-checkpoint/unassisted-evidence-checkpoint|teaching.unassisted-evidence-checkpoint]]
- [[skills/teaching/stuck-and-error-diagnosis-coach/stuck-and-error-diagnosis-coach|teaching.stuck-and-error-diagnosis-coach]]
