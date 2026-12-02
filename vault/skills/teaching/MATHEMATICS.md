# Mathematics

Mathematics subject guidance restored from the earlier learning studio and adapted to the revamp's canonical skill format. These execution methodologies live in the existing **teaching** domain, so the current runtime can authorize and load them without a new tool-grant configuration.

## Subject and practice skills

- [[skills/teaching/algebra/algebra|Algebra practice]] — `teaching.algebra`. Guide algebra practice by preserving the original problem, eliciting an attempt when tutoring is requested, and checking equivalent transformations.
- [[skills/teaching/inequalities/inequalities|Inequality practice]] — `teaching.inequalities`. Solve and check real linear/quadratic inequality solution sets with sign reversal, sign charts, and correct endpoint inclusion.
- [[skills/teaching/statistics/statistics|Descriptive statistics]] — `teaching.statistics`. Check mean, median, range, variance, and standard deviation with explicit observations and population/sample conventions.
- [[skills/teaching/geometry/geometry|Geometry practice]] — `teaching.geometry`. Guide elementary geometry with explicit dimensions, assumptions, units, and independent formula or coordinate checks.
- [[skills/teaching/linear-systems/linear-systems|Two-variable linear systems]] — `teaching.linear-systems`. Solve two-variable linear systems by substitution or elimination and distinguish unique, inconsistent, and dependent cases.
- [[skills/teaching/probability/probability|Probability and simulation]] — `teaching.probability`. Distinguish theoretical probability from simulation, make sampling assumptions explicit, and use reproducible small experiments.
- [[skills/teaching/equation-solving/equation-solving|Equation solving]] — `teaching.equation-solving`. Find complete real solutions of linear/quadratic equations, preserve restrictions, and substitute into the original equation.
- [[skills/teaching/factoring/factoring|Polynomial factoring]] — `teaching.factoring`. Produce and verify the requested factored form, including constant factors and multiplicities.
- [[skills/teaching/expression-expansion/expression-expansion|Polynomial expansion]] — `teaching.expression-expansion`. Expand products and powers by distribution, preserve signs, and verify polynomial coefficients.
- [[skills/teaching/polynomial-derivatives/polynomial-derivatives|Polynomial derivatives]] — `teaching.polynomial-derivatives`. Differentiate polynomial terms with the power rule and distinguish symbolic verification from finite-difference sanity checks.
- [[skills/teaching/solution-checking/solution-checking|Mathematical solution checking]] — `teaching.solution-checking`. Separate answer validity, completeness, requested form, assumptions, and evidence when checking a proposed mathematics solution.
- [[skills/teaching/interactive-tutor/interactive-tutor|Interactive mathematics tutoring]] — `teaching.interactive-tutor`. Sequence a learner attempt, diagnosis, graduated hints, prerequisite review, and a fresh unaided problem using explicit conversation evidence.

## Teaching connections

- [[skills/teaching/progressive-hint-ladder/progressive-hint-ladder|Graduated hints]]
- [[skills/teaching/retrieve-first-gate/retrieve-first-gate|Retrieval before help]]
- [[skills/teaching/unassisted-evidence-checkpoint/unassisted-evidence-checkpoint|Unaided evidence]]
- [[skills/teaching/fading-manager/fading-manager|Support fading]]
- [[skills/teaching/stuck-and-error-diagnosis-coach/stuck-and-error-diagnosis-coach|Error diagnosis]]
- [[skills/REGISTRY|Registry]]
- [[skills/teaching/DOMAIN|Teaching domain]]

## What is available

The runtime discovers the teaching domain from REGISTRY.md, the Worker sees these entries in DOMAIN.md, and get_skill resolves the canonical ID and validated metadata. The model receives the selected methodology lazily; Obsidian links alone do not activate it. Existing teaching tool grants permit generic shell and web-search execution. Standard-library numeric checks can use shell without reinstating a dedicated mathematics package.

## What the notes do not restore

The earlier subject-specific mathematics MCP tools, deterministic grading endpoints, server-owned adaptive journey state, learner profile UI, and Probability Lab UI were removed in the revamp. These notes do not recreate those capabilities. Guidance can improve consistency of reasoning, assumptions, and hints when it is loaded, but this is not evidence of improved accuracy or student learning. Independent requests do not automatically become a persistent interactive tutoring session.


## Attribution of these additions

These twelve mathematics subject/procedure notes are project additions adapted from the earlier project work. They are separate from the thirteen imported learning methodologies documented in [[skills/teaching/ATTRIBUTION|upstream attribution]]. The imported methodologies and their license/attribution files are preserved.
