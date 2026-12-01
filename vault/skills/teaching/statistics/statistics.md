---
name: statistics
id: teaching.statistics
domain: teaching
description: Check mean, median, range, variance, and standard deviation with explicit observations and population/sample conventions.
related:
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.interactive-tutor
  description: Use for interactive mathematics tutoring when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Descriptive statistics

## Procedure

1. Confirm every observation, preserve duplicates and negative values, and identify the requested measure. For variance/standard deviation, ask whether population or sample is intended if unspecified.
2. Mean is sum/n; median uses sorted observations and averages the two central observations for even n; range is max-min.
3. Compute the mean, squared deviations, and their sum. Population variance divides by n; sample variance divides by n-1 and requires n >= 2. Standard deviation is the square root of the chosen variance.
4. When tool execution is appropriate, use `shell` with a short Python standard-library calculation containing only the confirmed numeric data. Use `fractions.Fraction` for exact arithmetic. Do not evaluate learner-provided expressions as code.
5. Compare the independently computed result with the learner's attempt and identify the arithmetic or convention difference. State exact fractions or an explicitly rounded decimal. Do not claim a nonexistent application tolerance or checker status.
6. All tied most-frequent values are modes; if every value occurs once, say there is no mode under that convention. Do not infer population effects, causation, or mastery from a descriptive answer.

## Reproducible convention check

This fixed reference uses no optional mathematics package. Replace only the numeric data with the confirmed observations when applying it; do not splice arbitrary student text into code.

```python
from fractions import Fraction
values = [Fraction(s) for s in ('1', '3', '5')]
n = len(values)
mean = sum(values) / n
ss = sum((value - mean) ** 2 for value in values)
assert mean == 3
assert ss / n == Fraction(8, 3)       # population variance
assert ss / (n - 1) == 4             # sample variance
print('mean:', mean, 'population variance:', ss/n, 'sample variance:', ss/(n-1))
```

The divisor is a definition, not a rounding choice. If the request explicitly says sample variance, a population variance is **incorrect for that request**, even if its arithmetic is correct under a different convention. Do not describe both values as equally acceptable for the stated task or ask the learner to clarify an already explicit convention. For sample [2, 4, 6], the required variance is 4; 8/3 is the population result and does not answer the sample-variance question. Diagnose that distinction before adding new practice.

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
