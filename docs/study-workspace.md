# Collections, self-checks, and weekly study plans

Open **Study workspace** in the React sidebar. The workspace has three connected
sections: Collections, Self-check quizzes, and Weekly planner. It works without
model credentials. The existing mathematical verifiers decide every quiz grade.

## 1. Save a practice collection

1. Select **New collection** and enter a descriptive title.
2. Search the existing problem bank or filter it by subject and topic.
3. Select 1–30 distinct problems. Use the up/down controls to choose their order.
4. Optionally add a description and up to eight comma-separated tags.
5. Save the collection. Preview it, edit it later, or duplicate it as a new set.

Search collection titles, descriptions and tags from the collections list. The
JSON export contains problem references and collection metadata, not learner
identity, quiz answers or grades. Import accepts only version-1 KernelAI collection
exports no larger than 128 KB in the browser. The server validates all fields and
checks every problem ID against the current bank before creating a collection.

Archives are recoverable. Archived collections remain in old quizzes and plans,
but they cannot be newly edited, quizzed or scheduled until restored. Duplicating
a collection gives it a fresh ID and independent metadata. Each learner can save
up to 100 collections, including archived collections.

## 2. Take a self-check

Choose **Start self-check** on a collection or open the quiz section. Choose a
collection, an optional time limit, and whether to shuffle the question order.
The server snapshots the selected problems so later collection edits do not
rewrite an existing quiz. The current bank covers algebra, inequalities,
statistics, geometry and two-variable linear systems.

Save each answer explicitly. The question buttons show which answers are saved;
an asterisk identifies a draft that exists only in the current browser tab.
Navigation keeps drafts, but a page reload discards unsaved text. Saved answers
survive page reloads and API restarts. Open the saved self-check list and choose
**Resume** to continue. At most ten quizzes may be active for one learner.

Answer formats are shown with each problem. Invalid/unsupported input remains
ungraded, with no change to the saved-answer count. Students can revise a saved
answer while the quiz is active. The latest saved answer counts. No correctness
feedback or solution payloads are returned while a self-check is active.

Submission is final. The review shows correct, incorrect and unanswered counts,
per-question feedback, and a percentage whose denominator includes every quiz
question. Quiz results can be exported as JSON or CSV. Ending a quiz early leaves
an explicit abandoned status and keeps the saved answers for review.

Timed sessions use a server deadline. Browser time is only an approximate display;
reloading, changing a local clock or pausing the browser does not extend it.
Attempts that finish verification after the deadline are not saved. Expiry is
checked when quiz state is read or changed; no always-running scheduler is needed.
Untimed quizzes have no deadline.

These self-checks are practice, not secure exams. Repeated questions and retakes
are not fresh independent evidence. Scores intentionally do not update STUDENT.md
or adaptive mastery/support policy.

## 3. Plan a manageable study week

Select a Monday and create a weekly plan. The date picker normalizes any selected
day to the Monday of its week. Each learner has at most one plan per week.

Add a session by choosing a collection, weekday, target duration (5–120 minutes),
and optional note. A week can contain up to 28 sessions. Move a session to another
day or change its collection using **Edit**. Mark it incomplete before changing
the schedule of an already completed session.

A session can be marked completed by the learner's own report, or linked to a
submitted quiz from the same collection and learner. A quiz link records
participation, not a passing result. The UI distinguishes self-reported completion
from completion with a quiz. Undoing completion clears the old quiz reference.

Weekly totals sum planning targets. They do not measure actual study time. A
completed 20-minute target is not proof that the learner studied for 20 minutes.
Plans never write grades or learner evidence.

Copy a routine into another empty week to reuse its schedule. Copied sessions get
new IDs, start incomplete, and do not inherit old quiz links. The destination must
be a Monday without an existing plan. Restore any archived collections first.

## Export and overview

The expandable overview combines collection counts, quiz statuses, planning
counters, a recent score trend, and per-topic self-check counts. Performance is
limited to the most recent 100 submitted or expired quizzes; abandoned and active
quizzes are excluded. The displayed percentage is weighted by question count.
An empty history has no artificial accuracy value.

Download an entire study report as JSON, up to 100 recent quizzes and 52 weekly
plans. This is a portable report, not a database backup or an importable learner
grade file. It includes saved answers and notes, so share it deliberately.

Plan exports include JSON, CSV, and an iCalendar file. Calendar events are all-day
entries because schedules specify weekdays and target durations, not start times.
Stable event IDs let calendar applications recognize repeated exports. Text is
escaped and UTF-8 lines are folded for calendar interoperability. The file adds
no alarms, remote URLs, or automatic uploads. CSV exports quote text and prefix
formula-like values to reduce spreadsheet formula execution.

## Persistence and access

Study records live in a SQLite database under
learning/data/study/workspace.sqlite3. Set KERNELAI_STUDY_DB to an alternative
path before starting the API. The default directory is ignored by Git. Keep the
database file if you want collections, quizzes and schedules to survive restarts.
Stop the API before making a filesystem-level backup of the database.

The database uses transactions, foreign keys and revision checks. Concurrent edits
with stale revisions return HTTP 409 instead of overwriting newer work. Refresh
an affected resource before retrying. Learner IDs scope every lookup and mutation,
but they are not authentication. The local app still has no public multi-user
identity/access system. Do not expose these endpoints as an authenticated service.

The study workspace is separate from learner STUDENT.md files and the browser
practice journal. Neither collection imports nor planner checkboxes can inject
verified learner evidence.

## HTTP and tool integration

All paths begin with /study:

- GET /catalog searches the shared problem bank.
- GET/POST /{learner}/collections lists/creates collections.
- POST /{learner}/collections/import imports a versioned collection.
- GET/POST /{learner}/collections/{id} reads/edits a collection.
- POST /{learner}/collections/{id}/archive archives or restores it.
- POST /{learner}/collections/{id}/clone creates an independent copy.
- GET /{learner}/collections/{id}/export downloads collection JSON.
- GET/POST /{learner}/quizzes lists/starts self-checks.
- GET /{learner}/quizzes/{id} reads current state.
- POST /{learner}/quizzes/{id}/answers saves a verified answer.
- POST /{learner}/quizzes/{id}/finish or /abandon ends a self-check.
- GET /{learner}/quizzes/{id}/results.csv exports a finished result.
- GET/POST /{learner}/plans lists/creates weekly schedules.
- GET /{learner}/plans/week/{monday} reads a week or returns null.
- GET /{learner}/plans/{id} reads a saved plan.
- POST /{learner}/plans/{id}/tasks adds a planned session.
- POST /{learner}/plans/{id}/tasks/{task} edits a session.
- POST /{learner}/plans/{id}/tasks/{task}/completion sets its completion.
- POST /{learner}/plans/{id}/tasks/{task}/remove removes a session.
- POST /{learner}/plans/{id}/title renames the plan.
- POST /{learner}/plans/{id}/copy copies its schedule into another week.
- GET /{learner}/plans/{id}/schedule.csv or /calendar.ics exports a plan.
- GET /{learner}/overview aggregates study counters.
- GET /{learner}/export downloads the bounded study report.

Mutations to existing records require the latest nonnegative revision. Request
models forbid unknown fields and client-supplied grades. Missing learner-scoped
resources return 404; malformed data returns 422; storage outages return 503.

Read-only MCP tools get_study_overview, list_practice_collections, get_self_check,
and get_study_week use the same HTTP authority as React. The study_workspace skill
permits only those read operations and instructs agents not to answer active
self-checks or invent completion evidence.

## Verification

Run python -m pytest tests/study -q for the focused study suite. Tests cover
storage isolation, rollback, restart persistence, concurrent edits, answer
validation, revision conflicts, server-clock expiry, archived collections,
quiz-to-plan links, copy reset semantics, export safety, UTF-8 calendar folding,
MCP routing, and a complete collection-to-quiz-to-plan workflow.

Run the selected deterministic regression suite in readme.md, npm --prefix
frontend test, npm --prefix frontend run build, and npm --prefix frontend run
format:check before publishing further changes. Live provider tests require
separate credentials and services; the study features do not.
