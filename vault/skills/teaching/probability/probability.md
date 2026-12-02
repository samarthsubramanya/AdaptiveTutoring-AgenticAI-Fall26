---
name: probability
id: teaching.probability
domain: teaching
description: Distinguish theoretical probability from simulation, make sampling assumptions explicit, and use reproducible small experiments.
related:
- skill: teaching.statistics
  description: Use for descriptive statistics when the task requires it.
- skill: teaching.solution-checking
  description: Use for mathematical solution checking when the task requires it.
- skill: teaching.interactive-tutor
  description: Use for interactive mathematics tutoring when the task requires it.
- skill: teaching.progressive-hint-ladder
  description: Use when the learner needs graduated assistance or to explain their reasoning.
---

# Probability and simulation

## Procedure

1. Define the experiment, sample space, event, and whether outcomes are equally likely. Clarify replacement and independence instead of assuming them.
2. Compute theoretical probability from the model. For conditional probability, identify the restricted event and require a nonzero conditioning probability.
3. For a simulation request, use `shell` and Python standard-library `random.Random` with a stated seed and trial count. Report event count and empirical frequency separately from the theoretical value.
4. Explain sampling variation. More trials tend to stabilize estimates; exact agreement and monotonic convergence are not guaranteed.
5. Diagnose counting and independence assumptions before correcting arithmetic. A simulated estimate is not a proof of the model's exact probability.

## Reproducible example

```python
from random import Random
rng = Random(598)
trials = 10000
successes = sum(rng.randint(1, 6) % 2 == 0 for _ in range(trials))
print({'seed': 598, 'trials': trials, 'event': 'even on a fair six-sided die',
       'successes': successes, 'empirical': successes/trials, 'theoretical': 0.5})
```

This is an optional tool calculation, not a restored Probability Lab UI or a claim about measured student learning. Do not run arbitrary learner-supplied programs.

## SymPy verification

After confirming equally likely elementary outcomes and the event counts, call `verify_probability_answer(favorable=<integer>, total=<integer>, answer=<proposed probability>)`. It verifies the exact ratio, not the correctness of counting, independence or a probability model. Only set `decimal_places` for explicitly requested rounding. Simulation remains a separate optional shell calculation; do not use a simulation to assert an exact probability.

## Execution and evidence

Only attribute work the learner actually supplied to the learner. If only a final answer was supplied, label any intermediate steps you show as your own reconstruction, not "your work" or "the step you wrote". State a proposed error mechanism as a hypothesis unless their working demonstrates it.

Use this methodology only within the Task's authorized `teaching` domain. Loading it adds no tool permissions. Use the available, authorized tools only when needed, and report actual tool output rather than claiming a check ran. Bounded SymPy verification tools are available to authorized teaching Tasks. For a supported answer check, use the matching `verify_*_answer` tool rather than generating shell code. Preserve the confirmed problem, actual answer, convention and requested precision. Report its actual status: `correct`, `incorrect`, or `needs_form` are mathematical verdicts; `invalid_problem`, `invalid_input`, `unsupported`, `incomplete`, `unavailable`, `timeout`, and `inconclusive` remain ungraded. Tool evidence checks only the supplied mathematical specification, not the interpretation of a word problem, all reasoning steps, units, mastery or learning gains. Predefined problem-bank and server-controlled journey APIs remain absent.

Pair one subject skill with a teaching method only when the learner's request needs it. Related links are discovery hints, not a requirement to load every note. Do not claim improved learning outcomes without a separate evaluation.

## Related skills

- [[skills/teaching/MATHEMATICS|Mathematics hub]]
- [[skills/teaching/DOMAIN|Teaching domain]]
- [[skills/teaching/statistics/statistics|teaching.statistics]]
- [[skills/teaching/solution-checking/solution-checking|teaching.solution-checking]]
- [[skills/teaching/interactive-tutor/interactive-tutor|teaching.interactive-tutor]]
- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|teaching.progressive-hint-ladder]]
