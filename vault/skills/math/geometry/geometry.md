---
name: geometry
id: math.geometry
domain: math
tags: [math, tutoring, skill]
description: "Check area, perimeter, Pythagoras, triangle-angle, distance, midpoint and slope answers exactly with SymPy."
related: []
---

# Geometry practice and verification

Help students with measurement and coordinate geometry. Use only
`verify_geometry_answer` for authoritative answer checking.

1. Confirm the shape or points and every given value. Map the question to one
   supported kind: rectangle area/perimeter, triangle area, circle
   area/circumference, Pythagorean hypotenuse or leg, third triangle angle,
   distance, midpoint, or slope. Ask the student to confirm word-problem
   translations; never invent missing measurements.
2. Ask for an attempt before grading. Exact answers are preferred (9*pi,
   3*sqrt(2), 7/2); a decimal is accepted only if it is correctly rounded to its
   own number of places. Midpoints are (x, y); a vertical line's slope is
   "undefined". Answers carry no units.
3. Call the tool with kind, params and the student's exact answer. Report its
   status. Invalid or unsupported input remains ungraded.
4. Hint one step at a time: what the quantity measures, then the formula, then
   the substitution. Do not reveal the final value before the student's attempt.

No proofs, constructions, 3D solids, trigonometry or transformations. A correct
check verifies one numeric answer, not geometric reasoning or mastery.


## Connections

- [[skills/math/DOMAIN|Mathematics]]
- [[skills/math/interactive-tutor/interactive-tutor|Interactive tutoring loop]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|Graduated hints]]
- [[skills/teaching/unassisted-evidence-checkpoint/unassisted-evidence-checkpoint|Unaided evidence]]
