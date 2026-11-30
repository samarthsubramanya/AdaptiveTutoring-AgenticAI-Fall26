# Discovery, progress reports, and request controls

These features work without a model key unless an actual research request is
started. All new status and report reads leave learner evidence unchanged.

## Skill discovery

- GET /skills: search names/descriptions with q, filter by domain and repeated
  tool parameters, and page with offset and limit (1–100).
- GET /skills/domains: counts of registered and locally available prompts.
- GET /skills/{name}: metadata and instructions for a registered skill.
- MCP: discover_skills, discover_skill_domains, read_skill_instructions.

Search returns metadata only. Reading instructions accepts registered names,
not arbitrary filesystem paths. Domain counts cover runtime-delegatable skills,
not every document in the vault.

Run a read-only prompt check before deploying a new skill pack:

    python -m skills.check_vault --json

Exit 0 means the registered prompt files are readable and their metadata is
valid. Exit 1 reports named issues. This does not verify mathematical correctness
or certify imported prose.

## Learner progress

- GET /learners/{learner_id}/progress, optionally with skill=geometry (or another
  supported subject), returns cumulative verified attempts and correct counts.
- GET /learners/{learner_id}/progress.csv downloads the same per-topic counters.
- MCP get_learner_progress uses the same summary.

Accuracy divides verified correct answers by verified attempts. The independent
success share divides independent successes by all successes. Missing denominators
are null, not zero. Invalid/ungraded answers do not become failed attempts.
These are practice statistics, not a mastery assessment. The server stores no new
profile fields for these reports. Existing local learner-ID access rules apply.

## Runtime and trace status

GET /runtime reports request admission, configured concurrency, retained trace
counts, and registered prompt diagnostics. It does not contact external model,
MCP, search, or database services. GET /health keeps its original response.

GET /observability/summary counts the retained in-memory trace window; optional
component and request_id filters combine. Counts exclude events already evicted
from the global window and must not be read as lifetime totals. Event payloads
and credentials are not returned.

## Request management

GET /requests lists newest-first request metadata. Filter by status or q and use
offset/limit pagination. It does not load results or individual event payloads.

POST /requests/{request_id}/cancel cancels queued or running work. Repeating a
successful cancellation returns the cancelled record. Finished requests return
409 and missing IDs return 404. The React Research desk now offers Cancel research;
Pause checking only stops browser polling. Research questions must contain
non-whitespace text and may be at most 5,000 characters.

Cancellation stops local runtime work; it cannot undo external side effects that
were already completed by a tool or guarantee cancellation of a provider request
already accepted remotely.

## Practice journal

Search across problems and answers, filter by subject/outcome, or choose an
inclusive local-calendar date range. Reset filters restores all browser checks.
Ungraded checks are shown separately from incorrect answers. Exports use the
currently filtered journal rows. JSON preserves the original values; CSV quotes
special characters and prefixes formula-like text for spreadsheet safety.

The separate Progress CSV button downloads server-verified learner topic counts.
The existing STUDENT.md download remains available. Browser history exports are
not imported into server-side evidence.

## Verification

New deterministic tests cover discovery, prompt diagnostics, progress counters,
CSV handling, trace summaries, runtime status, request cancellation and filtering.
Frontend tests exercise journal exports and request-state handling. Run the
selected regression commands in readme.md as well as the new test files, then
run npm --prefix frontend test, npm --prefix frontend run build, and npm --prefix
frontend run format:check. Live provider tests need separate credentials/services.

Frontend formatting respects checked-out line endings on Windows and Unix.
The formatter configuration prevents untouched CRLF files from failing checks.
