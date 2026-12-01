---
# AGENT SKILLS STANDARD FIELDS (v2)
name: update-student
description: "Maintain durable student memory from a completed teaching interaction, when the runtime has authorized memory operations."

# KERNELAI CANONICAL FIELDS
id: memory-management.update-student
related: []

# UPSTREAM / ADDITIONAL FIELDS
domain: memory-management
---

# Update Student Memory

## Purpose

Maintain durable student memory using what a completed teaching interaction
actually demonstrated. This methodology concerns the memory update only; the
teaching interaction itself belongs to the `teaching` domain.

## Inputs

- The completed teaching interaction, or the Task-provided account of it.
- The student memory the runtime makes available for this Task.
- The Task instruction, which scopes which part of memory is being maintained.

## Procedure

1. Establish which memory the runtime has provided and which changes it permits.
2. Identify what in the interaction is durable knowledge about the student rather
   than transient detail of the session.
3. Reconcile that against the existing state before proposing any change.
4. Apply changes only through the memory capabilities the runtime provided, and
   only within the Task's stated scope.
5. Report what was updated and what was deliberately left unchanged.

## Boundaries

- This methodology grants no memory access, no memory-write authority, no tools,
  and no additional domains.
- The representation and storage of student memory are runtime decisions, not
  methodology. This skill does not define them.
- Information the interaction does not support is not recorded, and existing
  memory is not rewritten without evidence from the interaction.
