# Memory Management

Methodology for maintaining persistent and session memory when the runtime has explicitly authorized that work.

## When to Use

Use this domain when a Task's objective is to maintain memory rather than to perform the work that produced it:

- record durable information learned from a completed interaction
- correct or reconcile existing memory against newer evidence
- consolidate what a session established into durable state

The runtime must already have provided whichever memory capabilities the Task may use. This domain supplies methodology only; it never supplies access.

## When Not to Use

- The Task's objective is the work itself rather than the memory it produces. Use the domain that describes that work: `teaching`, `coding`, `research`, or `data`.
- The Task is to *use* memory — to personalize an answer or carry session context forward. That is runtime context supplied to the Supervisor, not a memory-maintenance Task.
- The runtime has not authorized memory operations for this Task. Assigning this domain cannot make them available.

## Skills

### [[skills/memory-management/update-student/update-student|memory-management.update-student]]

**Use when:** A teaching interaction has completed and durable learner state should be recorded or corrected from what it produced.

Produces a considered update to student memory from the evidence in that interaction, applied only through the memory capabilities the runtime provided for the Task.

**Avoid when:** No teaching interaction is in scope, or the Task's objective is the learner's own practice or understanding. Use `teaching`.

## Authority

This domain describes how memory maintenance is performed; it is not memory itself and it is not authority.

```text
methodology  → how a memory-maintenance Task is carried out
vault/memory → the state such a Task may eventually maintain, when authorized
```

Loading a methodology from this domain grants no memory read or write access, no tools, and no additional domains.

## Assignment Principle

Assign this domain only when a Task's explicit objective is memory maintenance and the runtime has authorized the corresponding memory operations. This domain carries a single methodology; additional maintenance methodologies may be introduced later, and should not be anticipated by assigning this one speculatively.
