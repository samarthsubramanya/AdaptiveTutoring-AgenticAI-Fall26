---
name: geometry
id: teaching.geometry
domain: teaching
description: Guide elementary geometry with explicit dimensions, assumptions, units, and independent formula or coordinate checks.
related:
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.interactive-tutor
  description: Use for interactive mathematics tutoring when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Geometry practice

## Procedure

1. Record the shape, supplied lengths/coordinates, target quantity, units, and assumptions. Do not infer a right angle, equal lengths, or scale from a sketch alone.
2. Select the relevant formula: rectangle area/perimeter, triangle area, circle area/circumference, Pythagoras for an established right triangle, or the Euclidean triangle angle sum.
3. For coordinates, use distance, midpoint, or slope as requested. A vertical line has undefined slope; coincident points do not define a unique line slope.
4. Compute symbolically where feasible: retain pi and square roots. Check positivity, dimensional consistency, and whether the result concerns length, area, or angle.
5. Check via another formula or direct coordinate calculation where available. Explain what has actually been checked; a numerical result does not verify a geometric proof.
6. In tutoring mode, ask the learner to identify the needed measurement before giving substitution steps. Offer a different-sized or differently oriented problem for transfer.

Examples for internal checks: radius 3 gives area `9*pi`; legs 3 and 4 give hypotenuse 5. Circle circumference is `2*pi*r`, not `pi*r^2`. State that these are planar Euclidean calculations.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. The old subject-specific MCP checkers, predefined problem-bank API, and server-controlled journey API are not present in this revamp. No skill note alone restores them.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/interactive-tutor/interactive-tutor|teaching.interactive-tutor]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
