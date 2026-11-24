# Capability library and health reports

Open **Skill library** in the React navigation, or visit `#/capabilities`.
The page searches the canonical vault, including task methods and the separate
Supervisor planning guides. The existing `/skills` API remains available.

## Browse and inspect

- Search names, descriptions and canonical identifiers.
- Combine purpose, subject and health filters.
- Use Previous/Next for stable, bounded result pages.
- Select a method to inspect validation issues and related-method availability.
- Check **Referenced by** to find other methods that point to the selection.
- Refresh after editing a vault note; the next request reads the current files.
- Download the CSV check report for a portable list of methods and issues.

The detail pane reports instruction **characters**, not tokens. Browsing does
not load instructions into a live Worker, authorize a domain or run tools.

## Health meanings

**Checks passed** means the runtime could validate the method document.
**Review** identifies advisory problems such as an unavailable related method.
**Needs attention** identifies a document the runtime could not validate.
Navigation errors also contribute to the library-wide issue count and CSV.

The report checks both library indexes, Worker domain guides, canonical note
locations, runtime metadata and relationships. Linked files outside the
configured corpus are excluded. Individual documents are limited to 256 KiB.
The default scan checks at most 250 methods and explicitly reports truncation.
Unresolved relationships are not inferred from an incomplete scan.

These checks describe library files. They do not measure teaching quality,
learner mastery, model accuracy or execution-tool availability.

## HTTP interfaces

All paths below are served by the Python API; the development frontend uses
its existing `/api` proxy. No model credentials are needed for these reports.

| Method/path | Purpose |
|---|---|
| `GET /capabilities/library` | Search with `q`, `role`, `domain`, `status`, `offset`, `limit` |
| `GET /capabilities/audit` | Full bounded report; optional `max_skills` from 1 to 1000 |
| `GET /capabilities/inspect` | Inspect `identifier`, optionally choosing `role` |
| `GET /capabilities/audit.csv` | Download the spreadsheet-safe check report |
| `POST /capabilities/budget-preview` | Check proposed limits and usage counters |

Example budget-preview body:

```json
{"limits": {"shell": 3, "web_search": 1}, "used": {"shell": 2}}
```

The result is explicitly marked `scope: "preview"`. It is not a live task's
budget and does not modify one. Preview computation accepts at most 32 tools,
with integer limits from 0 to 1000 and usage no greater than its limit.
These bounds do not change the execution runtime's supported budget values.
Actual `ExecutionBudget.snapshot()` callers can inspect reservations without
consuming them; unlimited-tool usage is reported as unknown, not zero.

## MCP and configuration

Equivalent read-only tools are `check_skill_library`, `find_skill_methods`,
`inspect_skill_method` and `preview_tool_budget`. Invalid input produces a
structured response. Registering these tools does not expand trusted domains.

Reports honor `KERNELAI_VAULT_PATH`, falling back to the repository's `vault`
directory when it is unset. An unavailable configured location produces an
error report. Responses omit absolute paths and instruction bodies.

## Verification

Run `python -m pytest -q tests/capabilities` and the existing frontend test
command. The cases cover corrupt/oversized notes, missing guides, linked-path
boundaries, relationship resolution, query limits, CSV escaping, budget
snapshots, API/MCP agreement and the complete search-to-export workflow.
