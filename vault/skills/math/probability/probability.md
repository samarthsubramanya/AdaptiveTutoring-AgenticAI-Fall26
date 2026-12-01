---
id: math.probability
name: probability
domain: math
description: Explore coin, dice, and population sampling through reproducible simulations,
  theoretical distributions, and sampling-variation comparisons.
related: []
---

# Probability Experiments

Use `run_probability_experiment` to explore probability through simulation
and compare observed outcomes with a theoretical distribution.

Supported experiments:

- `coin_heads`: count heads in a set of independent coin tosses. The coin
  may be biased. Use `coin_tosses` and `heads_probability` to set the model.
- `dice_sum`: sum two independent, fair six-sided dice. Do not pass coin options.
- `urn_draw`: count marked items in a uniform sample without replacement.
  Set `population_size`, `marked_items`, and `draws`. Their defaults are 20,
  5, and 5. Each trial starts with the full population, takes the sample, and
  records its marked count. Explain that draws within a trial are dependent.
  Use populations of 2 to 200 items and 1 to 20 draws, with both marked items
  and draws bounded by the population size.

For an event such as a dice sum of at least 9, use `event_operator: gte`
and `event_value: 9`. Use `eq` for exactly and `lte` for at most. Explain the
theoretical probability as the sum of the probabilities of matching outcomes.
The 95% Wilson confidence interval estimates the underlying event probability
from the simulated hits and trial count. The theoretical probability is already
known under the model. Explain that 95% refers to long-run coverage of the method.
To compare sample sizes, use an earlier and a later point in the event's
convergence series. Each point gives the hit count and confidence interval for
the first `trial` trials of the same run. Compare interval widths separately
from how close the observed estimates are to theory.

Preserve the user's requested settings. Ask for clarification if their random
experiment differs from these assumptions. Use a stated seed to reproduce a run.
Report observed counts as simulated measurements, and theoretical probabilities
as model predictions. Explain what counts as one trial.

Sampling variation can remain even after many trials. Do not claim that a
larger sample must be closer in every run, that a short run proves fairness,
or that a random event becomes due after a streak. No live physical experiment
or student-learning evaluation is performed by this tool.

For charts, settings, and downloadable run data, direct users to Probability Lab.


## Connections

- [[skills/math/DOMAIN|Mathematics]]
- [[skills/math/statistics/statistics|Descriptive statistics]]
- [[skills/teaching/transfer-bridge/transfer-bridge|Transfer to another setting]]
