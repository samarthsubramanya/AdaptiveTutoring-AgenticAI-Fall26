# KernelAI

### An observable agent workspace for adaptive tutoring research

KernelAI turns a request into domain-authorized work: a Supervisor delegates tasks, Workers discover relevant skills, tools provide execution capabilities, and structured traces expose how the result was produced. A React workspace brings **Chat**, **Observability**, and **Offline Learning** together, with Streamlit available alongside it.

Built for **CSE 598, Group 5**, in response to the stakeholder project *Multi-Agent System for Adaptive Tutoring and Student Modeling*.

[Quick start](#quick-start) · [Architecture](#architecture-and-agentic-behavior) · [Demo](#end-to-end-demonstration) · [Results](#evaluation-and-results) · [Contributions](#team-contributions) · [Grading guide](#grading-and-presentation-guide)

![KernelAI React Observability dashboard showing a completed request and runtime metrics](frontend/screenshots/observability.jpg)

> **Scope at this revision:** the revamp implements the generic agent runtime, mathematics teaching methodologies, observability, and offline execution evaluation. Six bounded SymPy verification tools now check supported mathematical answers through the existing teaching-domain tool layer. Server-controlled tutoring pages remain absent. Historical Milestone 2 scores are preserved below with their original conditions; they are not results for this revamp or evidence of student learning gains.

## Project and stakeholder needs

**Intended users.** Students seeking mathematical explanations, checks, and targeted help; and the project team inspecting agent decisions, tool use, failures, and evaluation evidence.

**Problem.** A useful tutor must provide reliable feedback and select an appropriate next action from evidence about a learner. A general answer generator alone does not establish grading reliability, persistent learner understanding, or appropriate adaptation. KernelAI supplies reusable execution infrastructure and a discoverable teaching corpus; the current mathematics workflow uses that infrastructure through ordinary requests.

**Stakeholder.** Khwahish Ashish Patel authored the original adaptive-tutoring proposal and baseline notebook. The submitted [Milestone 2 report](docs/assessment/milestone2-report.pdf#page=1) records two follow-ups attended by all five team members:

| Meeting | Confirmed feedback | Project response |
|---|---|---|
| November 1, 2026 | Approved building the generic flow first; valued the harness, orchestration, and demonstrated web-search output. | Retain reusable orchestration and visible execution evidence. |
| November 6, 2026 | Requested faster delivery of core mathematics capabilities. | Prioritize mathematical subject guidance, verification, and learner-facing practice. The report demonstrated a separate SymPy-backed algebra path at its historical snapshot. |

The report records that earlier baseline findings were discussed with the stakeholder and subsequently cross-checked in the frozen pilot. Demonstration approval is not a general factual-accuracy measurement.

### Deliverables and current coverage

| Agreed need | Evidence in this checkout | Coverage |
|---|---|---|
| Reusable agentic execution | Orchestrator, Supervisor, TaskExecutor, Workers, MCP tools | Implemented |
| Observable decisions and failures | React and Streamlit dashboards; retained events and JSONL traces | Implemented |
| Mathematics subject and teaching guidance | Twelve canonical mathematics skills within the existing teaching domain | Implemented as model-facing methodology |
| Algebra, inequalities, statistics, linear systems, geometry, probability | Subject guidance plus six bounded SymPy tools | Supported answer verification implemented; dedicated practice pages remain absent |
| Reliable independent answer grading | Exact mathematical checks with explicit scope, completeness, conventions and ungraded failure states | Implemented for the supported specifications; see [contracts and limits](docs/sympy-verification.md) |
| Hints, prerequisite support, independent checks | Teaching methodologies can guide these interactions | No server-enforced adaptive tutoring state machine |
| Persistent student evidence | Local memory-vault initialization and memory methodologies | No integrated validated mastery model or automatic cross-session STUDENT.md adaptation |
| Two-baseline, two-dataset comparison | Archived Milestone 2 web and mathematics pilot | Historical evidence; a matched final comparison on the revamp remains necessary |

The current scope differs from the earlier tutoring implementation. The distinctions above keep the delivered runtime, methodology guidance, and historical experiments separately assessable. The submitted report explicitly deferred validated mastery estimation, generator-critic revision, a non-mathematics transfer demonstration, and offline consolidation of STUDENT.md; persistent student evidence and comparative tutoring evaluation remained agreed deliverables. Broad calculus is outside the agreed scope; the derivative methodology is limited to polynomial examples.

## Workspace

| Screen | Capabilities | Route |
|---|---|---|
| **Chat** | Submit independent requests, reopen recent requests, follow task progress, inspect final and raw results | `/#/chat` |
| **Observability** | Select requests; inspect Supervisor, tasks, workers, loaded methodologies, timings, calls, failures, and event payloads; filter and export traces | `/#/observability` |
| **Offline Learning** | Inspect policy modes, versions, candidates/releases, evaluation history, metric charts, and snapshots; export chart data and snapshots | `/#/learning` |

The React UI and Streamlit use the same FastAPI service. Chat requests are independent; reopening request history is not the same as restoring a learner profile. The learning dashboard is read-only and does not launch evaluations or release a policy.

<details>
<summary>Offline Learning screenshot</summary>

![KernelAI Offline Learning dashboard with persisted policy and evaluation state](frontend/screenshots/offline-learning.jpg)

</details>

<details>
<summary>Mobile navigation screenshot</summary>

<img src="frontend/screenshots/mobile-chat.jpg" alt="KernelAI mobile navigation with Chat, Observability, Offline Learning, and recent requests" width="390" />

</details>

## Architecture and agentic behavior

```mermaid
flowchart TD
    UI["React workspace / Streamlit"] --> API["FastAPI: request ID and status"]
    API --> ORCH["Orchestrator: admission and scheduling"]
    ORCH --> SUP["Supervisor: decomposition and authority decisions"]
    SUP --> TASK["TaskExecutor + resumable TaskState"]
    TASK --> WORKER["Worker: reasoning and tool-use loop"]
    VAULT["Vault: registry, domains, and lazy skill loading"] --> SUP
    VAULT --> WORKER
    GRANTS["Trusted domain-to-tool grants"] --> TASK
    WORKER --> MCP["MCP: web, shell, optional SQL, SymPy verifiers"]
    MCP --> WORKER
    WORKER --> OUTCOME["Structured TaskOutcome / escalation"]
    OUTCOME --> SUP
    SUP --> ANSWER["Final response"]
    ANSWER --> UI
    SUP -. events .-> TRACE["Observability and persisted traces"]
    WORKER -. events .-> TRACE
    TRACE --> EVAL["Offline deterministic and semantic evaluation"]
    EVAL --> CANDIDATE["Policy inspection / optional candidate"]
    CANDIDATE --> RELEASE["Separate manual release boundary"]
```

| Mechanism | When it is used | Effect on behavior | Implementation |
|---|---|---|---|
| Request admission and concurrent execution | A request is accepted | Bounds active requests; independent tasks can execute concurrently | [Orchestrator](orchestrator/orchestrator.py) |
| Supervisor decomposition | A request needs specialized work | Chooses task boundaries and the smallest sufficient authorized domains | [Supervisor](supervisor/supervisor.py), [control tools](supervisor/control_tools.py) |
| Lazy methodology discovery | A Worker needs subject or procedural guidance | Loads a canonical skill from the authorized domain instead of injecting the entire vault | [Second Brain](second_brain/runtime.py), [skill runtime](worker/skill_runtime.py) |
| Trusted domain grants | Tools are exposed and dispatched | Methodology loading does not grant extra execution authority | [Grant registry](tool_grants/registry.py), [task execution](tasks/task_executor.py) |
| Structured outcomes and escalation | Work completes, is blocked, or needs more authority | Preserves task progress across attempts and returns decisions to the Supervisor | [TaskState](tasks/models.py), [TaskOutcome](tasks/outcome.py), [escalation](supervisor/escalation.py) |
| Execution budgets and tool errors | A task approaches a limit or a tool fails | Makes limits and failures explicit; recovery remains subject to the available budget | [Execution budget](worker/execution_budget.py), [budgeted tools](worker/clients/budgeted.py) |
| Trace evaluation and policy candidates | Historical executions are reviewed offline | Scores recorded work and can produce isolated candidate policies; no automatic production release | [Learning tools](learning/tools.py), [release boundary](learning/release.py) |

The application configures up to **five active requests**, **five concurrent tasks per Supervisor**, and a **ten-iteration Supervisor limit**. These are current runtime settings, not the historical pilot's separate per-request call/time caps. TaskState retains work across attempts within the running process; it does not imply recovery after an API restart. See the [Second Brain contract](docs/second-brain.md).

### Mathematics skills and the vault

Open `vault/` using **Obsidian → Open folder as vault**. Follow [Registry](vault/skills/REGISTRY.md) → [Teaching](vault/skills/teaching/DOMAIN.md) → [Mathematics](vault/skills/teaching/MATHEMATICS.md). Graph view shows the relationships.

The twelve mathematics methodologies cover algebra, inequalities, statistics, geometry, linear systems, probability, equation solving, factoring, expansion, polynomial derivatives, solution checking, and interactive tutoring guidance. IDs use `teaching.<name>` so the existing teaching-domain authorization applies. For example, `teaching.statistics` establishes the population/sample convention before checking variance.

These notes influence reasoning and teaching behavior when loaded. Supported answer checks now use six explicit `verify_*_answer` MCP tools granted to the teaching domain. They check complete equation/inequality solution sets, polynomial equivalence and form, descriptive statistics, 2×2 linear systems, elementary geometry, and count-based probability. Inputs are validated before isolated SymPy execution; unsupported or inconclusive cases remain ungraded. This does not add persistent tutoring sessions, hint gates or measured learning gains. See [tool contracts, examples and verification](docs/sympy-verification.md).

## Quick start

### Prerequisites

- macOS, Linux, or WSL with Bash, Git, and curl.
- **Python 3.11–3.14** with `venv` and pip; the existing project environment used for local verification runs Python 3.14.
- **Node.js 22.12+**, on a version supported by Vite 8, and npm for React.
- A tool-capable model served through an OpenAI-compatible endpoint. The `.env.example` defaults to the ASU gateway; access and model availability depend on the configured account.
- PostgreSQL only if exercising the optional database tool. The repository does not provision a database or seed tables.

### 1. Check out the implementation

```bash
git clone https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26.git
cd AdaptiveTutoring-AgenticAI-Fall26
git switch samarth/updated_config
```

For a private repository, authenticate and ensure the grading team can access the submission branch. The [Milestone 2 repository URL](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26) remains the project URL.

**Implementation reference reviewed for this README:** [`5e13635ccb27ad1956cc785be83d5d7bc8b0fe61`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/5e13635ccb27ad1956cc785be83d5d7bc8b0fe61), branch `samarth/updated_config`. This README and its evidence archive are additions after that implementation commit. For grading, identify the committed revision that includes this README and the evidence, using `git rev-parse HEAD`; do not substitute an uncommitted working tree or an older mathematics branch for the submitted revision.

### 2. Install dependencies

From the repository root:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
npm --prefix frontend ci
```

Use a supported interpreter explicitly if your default `python3` is older or newer than the supported range. The Streamlit launcher expects a root `.venv` directory. Python dependencies are pinned in [requirements.txt](requirements.txt); JavaScript dependencies are recorded in [package-lock.json](frontend/package-lock.json).

### 3. Configure and initialize memory directories

```bash
cp .env.example .env
mkdir -p ../kernelai-workspace
bash init_mem.sh
```

Edit `.env` locally:

```dotenv
ASU_LLM_API_KEY=your-api-key
ASU_LLM_BASE_URL=https://openai.rc.asu.edu/v1
ASU_LLM_MODEL=your-tool-capable-model
MCP_SERVER_URL=http://127.0.0.1:8001/mcp
KERNELAI_VAULT_PATH=/absolute/path/to/AdaptiveTutoring-AgenticAI-Fall26/vault
SHELL_WORKSPACE=/absolute/path/to/kernelai-workspace
KERNELAI_AGENT=generic
API_BASE_URL=http://127.0.0.1:8000
DATABASE_URL=
```

| Setting | Meaning |
|---|---|
| `ASU_LLM_API_KEY`, `ASU_LLM_BASE_URL`, `ASU_LLM_MODEL` | Required hosted-model credentials, endpoint, and model; the code uses the configured model rather than a fixed model name. |
| `MCP_SERVER_URL` | Worker connection to MCP; matches the current server's port 8001. |
| `KERNELAI_VAULT_PATH` | Required absolute path to this checkout's **vault root**, not `vault/skills`. |
| `SHELL_WORKSPACE` | Existing dedicated directory for the shell tool used by coding/teaching tasks. |
| `KERNELAI_AGENT` | Keep `generic`, the implemented worker backend. |
| `API_BASE_URL` | Streamlit API target; `start.sh` also exports its loopback address. |
| `DATABASE_URL` | Optional PostgreSQL connection string for database requests only. |

`.env` is ignored by Git. Keep secrets out of `VITE_` variables, screenshots, prompts, and committed artifacts. Restart the Python services after configuration changes. `init_mem.sh` creates local user/domain profile files and session directories without overwriting existing files; initialization alone is not evidence of automatic learner adaptation.

### 4. Start the services

Terminal 1, repository root:

```bash
STREAMLIT_SERVER_HEADLESS=true bash start.sh
```

Terminal 2, repository root:

```bash
npm --prefix frontend run dev
```

| Service | Address |
|---|---|
| React workspace | [http://127.0.0.1:5173](http://127.0.0.1:5173) |
| Chat | [http://127.0.0.1:5173/#/chat](http://127.0.0.1:5173/#/chat) |
| Observability | [http://127.0.0.1:5173/#/observability](http://127.0.0.1:5173/#/observability) |
| Offline Learning | [http://127.0.0.1:5173/#/learning](http://127.0.0.1:5173/#/learning) |
| Streamlit | [http://127.0.0.1:8501](http://127.0.0.1:8501) |
| API documentation | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| MCP protocol endpoint | `http://127.0.0.1:8001/mcp` |

`start.sh` launches MCP, FastAPI, and Streamlit. React runs separately and proxies `/api` to FastAPI. Use Ctrl+C in both terminals to stop the services. The current backend launcher fixes API/MCP/Streamlit ports at 8000/8001/8501. Vite uses strict port 5173 by default. These local services have no public multi-user authentication; the existing MCP module binds to `0.0.0.0`, so use a trusted local environment.

### 5. Verify availability

```bash
curl --fail http://127.0.0.1:8000/health
curl --fail http://127.0.0.1:8501/_stcore/health
curl --fail http://127.0.0.1:5173/api/dashboard/requests
```

Expected health responses are `{"status":"ok"}` and `ok`. The request list can initially be empty. Health confirms service availability, not valid model credentials or working external retrieval.

## End-to-end demonstration

### A mathematics feedback request

1. In **Chat**, submit: “I am practicing descriptive statistics. For the sample [2, 4, 6], I calculated variance 8/3. Check my answer independently, explain the sample versus population distinction, and give one focused correction.”
2. Open **Inspect execution**. Follow domain delegation, lazy `get_skill`, and any `shell` calculation. Inspect actual task/event records rather than assuming a tool ran.
3. The reference calculation is mean 4 and squared-deviation sum 8. Sample variance is `8 / (3 - 1) = 4`; `8/3` is the population variance and is incorrect for the explicitly requested sample variance.
4. Reopen the request from **Recent requests** and inspect the raw response. A completed request does not by itself certify mathematical correctness or sound pedagogy.

Actual December 1 smoke checks loaded `teaching.statistics`, `teaching.solution-checking`, and `teaching.inequalities`, and invoked `shell`. The inequality check corrected `x <= -4` for `-2*x + 3 <= 11` to `[-4, inf)`. A separate web request completed with one delegated task and 51 retained events. These are representative runs, not a controlled benchmark.

Evidence: [initial statistics feedback](docs/evidence/revamp-smoke/statistics-initial.json), [statistics recheck](docs/evidence/revamp-smoke/statistics-recheck.json), [inequality feedback](docs/evidence/revamp-smoke/inequalities.json), and [five request traces](docs/evidence/revamp-smoke/runtime-excerpts.jsonl). Raw model control fragments remain visible in these source artifacts; the React reading view filters content before the final `</think>` marker while preserving raw output for inspection.

### Historical recovery example

The Milestone 2 report records an eight-company AI-accelerator request. The first AMD task produced three empty searches; the Supervisor re-delegated a narrower AMD query, retrieval succeeded, and a final comparison was produced. The recorded run used nine tasks, 35 searches, and approximately 341 seconds. This demonstrates review and re-delegation, not independently verified hardware facts or faster execution than a sequential baseline. See [the submitted case study](docs/assessment/milestone2-report.pdf#page=8) and request `req_59a2422c5176415f91e2ab2d6d1b2a51` in the [production trace](learning/data/traces/production/runtime.jsonl).

## Evaluation and results

### What is implemented

The offline evaluator combines trace-derived measurements with model-judged quality scores. Supported measurements in code must be distinguished from measurements actually present in a saved evaluation.

| Evaluation layer | Measurements | Evidence and interpretation |
|---|---|---|
| Deterministic execution metrics | Completion, tool/LLM calls, latency, exact duplicate calls, unchanged retries; input/output tokens when trace usage is available | [Calculator](learning/evaluation/deterministic_calculator.py). Completion means execution finished, not that the answer is correct. |
| Semantic quality | Task fulfilment, requirement coverage, supported/contradicted/unverifiable claims, scope overreach, sufficiency stopping; policy compliance when policy text is supplied | [Evaluator](learning/evaluation/evaluator.py), [judge](learning/evaluation/batch_judge.py). Scores depend on a model judge and available evidence. |
| Policy experimentation | Fixed workloads, isolated candidate execution, aggregate results, checkpoints, candidate storage, separate release | [Workload](learning/evaluation/workload.py), [candidate runner](learning/evaluation/candidate_runner.py), [learning tools](learning/tools.py). Infrastructure is not evidence that a candidate improved performance. |
| Software verification | Skill loading, tool authority, budgets, escalation, observability, UI helpers | [Tests](tests/), [frontend tests](frontend/tests/). Software tests are not student-outcome experiments. |

Metric names declared in [metrics.py](learning/evaluation/metrics.py) are not all implemented or populated. Missing measurements are not zero. There are no completed current-revamp measurements of hints-to-success, later assessment gains, or cross-session learner adaptation.

### Historical Milestone 2 comparison: two baselines, two datasets

These are the submitted report's **frozen historical results**, not fresh results from the revamp. Source snapshot: `fd6bd542e1c9d69081265d4c69a1d34e043f5850` on `samarth/math`.

| Dataset | Size per arm | Contents | What it measures |
|---|---:|---|---|
| **W: web research** | 5 prompts | MCP adoption, open-source language models, NVIDIA AI news, AI agents, AI coding agents | Research task fulfilment, coverage, evidence support, and execution usage; not tutoring. |
| **M: mathematics grading** | 24 cases | 16 correct/incorrect bank-equation cases and 8 custom quadratic, derivative, factoring, or expansion cases | Exact grading statuses on confirmed mathematical specifications; not a multi-turn adaptive tutor. |

- **B1:** same foundation model, fixed assistant prompt, one response, no tools or persistent memory. This provides a tool-free reference.
- **B2:** one tool-enabled GenericWorker without Supervisor delegation. This helps assess coordination against a single agent with tools.
- **System:** Supervisor/Worker execution for W; the dedicated deterministic checker for M. The M system arm bypasses model interpretation and the tutoring UI.

**W: five matched prompts per arm**

| System | Completed | Fulfilment | Coverage | Claim support | Median seconds | Mean tokens |
|---|---:|---:|---:|---:|---:|---:|
| Harness | 4/5 | 0.60 | 0.75 | 0.95 | 88.61 | 20,751 |
| B1, direct model | 5/5 | 0.25 | 0.40 | N/A | 13.44 | 408 |
| B2, single tool-enabled agent | 5/5 | 0.93 | 0.97 | 0.97 | 46.95 | 5,571 |

**M: 24 matched grading cases per arm**

| System | Completed | Exact verdicts | Median seconds | Mean tokens |
|---|---:|---:|---:|---:|
| Historical tutor checker | 24/24 | 24/24 (100%) | 0.0005 | 0 |
| B1, direct model | 24/24 | 24/24 (100%) | 1.8092 | 197 |
| B2, single tool-enabled agent | 24/24 | 24/24 (100%) | 2.8187 | 1,199 |

The harness exceeded B1 on W fulfilment but **underperformed B2**, with one failed request, higher latency, and more tokens. The live-search cause was not isolated. All arms matched all M labels, so this small dataset establishes no accuracy advantage. B2 used the same checker, and the bank's incorrect examples all used answer 0, limiting difficulty and independence.

Conditions recorded in the pilot include the same configured GLM endpoint, a 2,048-token generation cap, 20 model calls/12 external tool calls/180 seconds per request, and three concurrent requests. The archived runner sets temperature 0; that is an evaluation-adapter setting, not a guarantee about the general runtime. Tools were invoked directly rather than through MCP transport. The checker timing excludes UI, HTTP, and model interpretation.

For W, fulfilment anchors are 0 none, 0.25 weak, 0.50 partial, 0.75 substantial, and 1 full. Coverage is `(satisfied + 0.5 × partial) / total requirements`. Claim support is `supported / all classified factual claims` and measures support in supplied evidence, not independent factual truth. The report shows B1 support as N/A; do not reinterpret an archive's internal B1 score as comparable retrieved-evidence support. Two judge passes are averaged per available answer. Failed requests get zero fulfilment/coverage; failed judge calls remain missing. M accuracy uses all 24 cases, including failures as non-matches.

The [archived evidence bundle](docs/evidence/milestone2-baselines/) includes the [manifest](docs/evidence/milestone2-baselines/manifest.json), [87 trials](docs/evidence/milestone2-baselines/trials/), [judge outputs](docs/evidence/milestone2-baselines/judgements/), [summary](docs/evidence/milestone2-baselines/summary.json), checksums, and the original runner. There are `3 × (5 + 24) = 87` execution trials; judge passes are separate. The archive is preserved for audit and retains its original script path assumptions.

### Persisted offline evaluations

The checkout contains four historical evaluation files. Recomputing means from their per-execution scores gives:

| Saved run | Evaluated requests | Completion | Mean fulfilment | Mean coverage | Mean claim support |
|---|---:|---:|---:|---:|---:|
| [October 16, first](learning/data/evaluations/eval_20261016T234012822825Z.json) | 10 | 100% | 0.9250 | 0.9964 | 0.8150 |
| [October 16, second](learning/data/evaluations/eval_20261016T235538013846Z.json) | 20 | 100% | 0.7750 | 0.9792 | 0.8833 |
| [October 22, first](learning/data/evaluations/eval_20261022T203715826283Z.json) | 20 | 100% | 0.9350 | 0.9854 | 0.9181 |
| [October 22, second](learning/data/evaluations/eval_20261022T205711793000Z.json) | 30 | 100% | 0.8883 | 0.9794 | 0.8988 |

These runs contain **80 scored rows but only 30 distinct request IDs**; do not add their sample counts as independent evidence. They are system-only historical evaluations, not the W/M baseline comparison, current-revamp measurements, or student learning gains. No saved policy candidates, versions, or releases were present in the reviewed checkout.

### Reproduce or extend the evaluation

**Inspect saved results without making model calls:** open Offline Learning or request the dashboard snapshot.

```bash
curl --fail http://127.0.0.1:8000/dashboard/learning
```

**Score up to ten recent production executions:** from an activated root `.venv`, run this in the repository root. This makes real judge-model calls and writes a new evaluation artifact; it does not run baselines or change production policy.

```bash
python - <<'PY_EVAL'
import asyncio
import json
from learning.tools import evaluate_trace_batch

async def main():
    result = await evaluate_trace_batch(plane="production", limit=10)
    print(json.dumps(result, indent=2, default=str))

asyncio.run(main())
PY_EVAL
```

The broader `python -m learning.run` command can evaluate traces, diagnose results, inspect policies, and propose a candidate. It is not merely a read-only evaluation command and does not release candidates. Review [learning configuration](learning/config/learning.yaml) first. The dashboard's `enabled` state is configuration, not evidence of completed policy improvement.

**Historical pilot audit:** the [archive README](docs/evidence/milestone2-baselines/README.txt) describes the original layout and conditions. Its runner imports the old tutoring code and assumes a sibling `src/AdaptiveTutoring-AgenticAI-Fall26` checkout. It cannot execute against the revamp unchanged. Existing trial files are reused, so a cached run is not a new experiment. Re-execution requires the original source snapshot, its dependency/configuration environment, the documented directory layout, and an isolated run directory; live web results can differ.

**Final comparison still required:** freeze a matched workload with at least two datasets, B1 and B2, labels and scoring rules, model/budget settings, and sample counts; execute the revamp under those conditions and retain raw traces. To address the tutoring feedback, include the report's proposed 30 synthetic multi-session scenarios, with complete learner turns and second sessions measuring assistance, prerequisite decisions, later assessment, and use of prior evidence. Skills-only demonstrations and standalone checker tests do not satisfy that evaluation by themselves.

### Agreed targets and evidence status

These are the stakeholder-agreed targets from [Milestone 2, page 2](docs/assessment/milestone2-report.pdf#page=2), not achieved final scores.

| Criterion | Agreed target | Evidence status for the revamp |
|---|---|---|
| Grading accuracy | At least 98% | Historical M checker: 24/24 only. New bounded SymPy tools have regression and live integration checks, not a matched final grading benchmark. |
| Hints before unaided success | At least 20% fewer than B1 | Not measured in a matched current tutoring study. |
| Attempts before independent success | At least 15% fewer than B1 | Not measured. |
| Later assessment | At least 10 points above B1 on a predefined scale | Not measured; assessment scale must be frozen first. |
| Prerequisite gaps | At least 80% relevant review on planted-gap scenarios | Not measured end to end. |
| Student memory | At least 80% appropriate first actions in second sessions | Not demonstrated by request history or memory-directory initialization. |
| Tool reliability | At least 95% succeeding or recovering in the same turn | Representative successes and regression tests exist; no final workload-level rate. |
| Latency and tokens | Median at most 15 seconds; at most twice B1 tokens | Not established for tutoring turns; historical W shows substantial runtime overhead. |
| Runtime regressions | 0% reasoning leakage and 0% invalid skill requests on a declared workload | No final workload-level proof; raw control fragments remain in representative outputs. |

## Failure analysis and limitations

| Observed case | What the evidence establishes | Interpretation and next step |
|---|---|---|
| Historical W `web-02` timeout | Harness request failed after seven attempted model calls and ten searches; B2 completed. See [pilot trials](docs/evidence/milestone2-baselines/trials/) and [report](docs/assessment/milestone2-report.pdf#page=8). | A deadline failure is observed. Provider delay and orchestration overhead are hypotheses, not isolated causes; validate with bounded failure injection and matched reruns. |
| Revamp statistics feedback | The initial response calculated sample variance 4 but softened the explicitly wrong 8/3 answer into an ambiguous-convention discussion. See [initial output](docs/evidence/revamp-smoke/statistics-initial.json). | Arithmetic success does not guarantee appropriate feedback. Guidance was tightened and a [recheck](docs/evidence/revamp-smoke/statistics-recheck.json) clearly distinguishes the requested sample result. One recheck does not establish a reliability rate. |
| Attributed learner steps | The inequality answer reconstructed intermediate steps as if the learner had supplied them, although the prompt supplied only a final answer. See [output and traces](docs/evidence/revamp-smoke/inequalities.json). | Correct mathematics can coexist with unsupported learner claims. Skills now request explicit separation of supplied work, illustrative reconstruction, and inferred causes; broader evaluation remains necessary. |
| Raw reasoning/control fragments | Representative model outputs include material before `</think>`. The React reading view filters it; raw outputs retain it. | Presentation filtering is not a demonstrated runtime elimination of leakage. |

Other boundaries: the current agent can make incorrect explanations; a shell calculation is not an authoritative grading API; no student learning benefit has been measured. API request/task history is process-local. The shell tool's command checks and environment filtering are defense in depth, not a filesystem/container sandbox. External search can fail or vary. The bounded SymPy tools validate inputs and return explicit ungraded states when a verdict cannot be established. They verify the supplied mathematical specification; word-problem translation, reasoning steps, units and learner mastery require separate evidence.

## Verification

The earlier UI review passed 101 selected backend checks, three frontend helper tests, the React production build and formatting checks. The current selected backend suite passes **381 tests**, including mathematical correctness, completeness, conventions, malformed-input, process timeout/cancellation, MCP argument validation and authorization checks; [test summary](docs/evidence/sympy-regression-summary.json). Actual MCP transport checks cover all six tools; [recorded results](docs/evidence/sympy-mcp-verification.json) retain inputs and mathematical evidence. See the [verification guide](docs/sympy-verification.md) for the current test command and agent checks. These are implementation checks, separate from the historical evaluation tables and a controlled tutoring study.

```bash
source .venv/bin/activate
python -m pytest -q tests/test_math_verification.py tests/test_skill_runtime.py tests/test_supervisor_skills.py tests/test_tool_grants.py tests/test_execution_budget.py tests/test_worker_tool_authority.py
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run format:check
```

The selected tests are local/mocked checks. Other tests can call live providers, execute shell work, depend on externally provisioned databases or machine-specific paths, and write artifacts. Inspect a live integration test before running it; a bare `pytest` run is not a credential-free smoke test.

## Repository map

| Path | Responsibility |
|---|---|
| [frontend/](frontend/) | React Chat, Observability, Offline Learning, and UI assets |
| [ui/](ui/) | Streamlit application and dashboards |
| [api/](api/) | Request submission/status, trace projections, learning dashboard |
| [orchestrator/](orchestrator/), [supervisor/](supervisor/) | Scheduling, decomposition, authority, escalation, synthesis |
| [tasks/](tasks/), [worker/](worker/) | Task state, execution, model clients, skill loading, tool budgets |
| [second_brain/](second_brain/), [vault/](vault/) | Canonical skill discovery, methodologies, and local memory scaffolding |
| [tool_grants/](tool_grants/), [mcp_server/](mcp_server/) | Domain-to-tool authority and execution tools |
| [math_verification/](math_verification/) | Validated mathematical specifications, bounded AST parser and isolated SymPy checks |
| [observability/](observability/) | Events, redaction, projections, and sinks |
| [learning/](learning/) | Evaluators, workload/candidate infrastructure, policies, stored results |
| [tests/](tests/) | Runtime and integration verification |
| [docs/assessment/](docs/assessment/), [docs/evidence/](docs/evidence/) | Supplied grading/report references and auditable evidence |

For setup failures: confirm Python and `.venv`, run `pip check`, verify the configured model and vault/workspace directories, and check that required ports are free. To change the React proxy target, set `KERNEL_API_URL` for Vite. A static production build requires an HTTP server with SPA fallback and an `/api` reverse proxy; `vite preview` alone does not provide the development API proxy.

## Team contributions

Contributions below combine the supplied report's documented ownership with verified repository commit history. Historical component work is credited even where the revamp later changed its implementation. Planned work in the report is not presented as completed work. Project planning, writing, and stakeholder coordination are attributed as recorded in the submitted [contribution section](docs/assessment/milestone2-report.pdf#page=10).

| Student | GitHub username | Specific contributions | Supporting evidence |
|---|---|---|---|
| Samarth Agasthya Mandya Subramanya | [samarthsubramanya](https://github.com/samarthsubramanya) | Orchestration/observability, frontend sink, concurrency/stress evidence; React workspace integration and mathematics methodology adaptation; project planning, management, and milestone writing. | [Frontend sink](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/f23e2582e6a35ee7cbd4771350064e2c4082e015), [stress artifacts](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c4eb783ca5acf3b95fba21578e538d7507c0c5a8), [React UI](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/9dc8eb3249da587c92986ed725f02aa883b97fbd), [math vault](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/5e13635ccb27ad1956cc785be83d5d7bc8b0fe61) |
| Jash Ramde Karangiya | [jashkarangiya](https://github.com/jashkarangiya) | Offline evaluation and learning models, metrics/judges/aggregation, replay and policy candidates; historical experiment preparation and report analysis/writing; historical linear-system and probability work. | [Learning models/config](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/78e2cb36b951162a7ac45ac163df39d4c9eafd48), [learning CLI/workload generator](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/7bff72cf84e4f4147a47bc33ec02bc53ae4386a8), [PR 8](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/pull/8), [PR 9](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/pull/9) |
| Harsh Sharma | [Harsh-Sharma-2002](https://github.com/Harsh-Sharma-2002) | Architecture and integration; Supervisor, task execution and model/tool connectors; domain-routed runtime revamp; stakeholder communication, minutes, and action items. | [Supervisor runtime](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d81843205b6ae3ef87bba9bc3017f61a0fa3cb48), [revamp integration](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/66e23cc), [task state](tasks/models.py), [Supervisor](supervisor/supervisor.py) |
| Vardhan Rohit Patil | [Vardhanp09](https://github.com/Vardhanp09) | MCP web-search/SQL tools, skill registration and library; teaching-skill attribution; tool/coding-skill verification. | [MCP tools](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/6d9b895116126d3837dc4a76c5757c5a8068d5da), [skill vault](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/5235ff3dbb8d37165dbce8bef8edfcef27d5832a), [teaching attribution](vault/skills/teaching/ATTRIBUTION.md) |
| Sarvesh Rajendra Thakre | [sarveshthakre1](https://github.com/sarveshthakre1) | FastAPI request interfaces, Streamlit chat and observability/learning dashboards, service launcher, and technical documentation. | [API endpoints](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/b4747eeb4dc3b040cdee8dfffa0de00e165c5563), [launcher](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/bdf62855bf6c36cf232f58ddaf0699f6bbab3a28), [Streamlit](ui/) |

Shared review and work outside individual commits are described in the report. The mathematics-vault and UI commits above demonstrate current implementation work; the earlier mathematics PRs demonstrate historical contributions, not the presence of their removed pages in this checkout.

## Grading and presentation guide

The [final rubric](docs/assessment/final-rubric.docx) assesses the repository together with the poster, explanation, and individual participation. No final written report is required. This README is an evidence map, not a claim that documentation alone earns full credit.

| Rubric criterion | Points | Where to review |
|---|---:|---|
| Problem, stakeholder needs, final deliverables | 5 | Project/stakeholder section, scope table, and agreed-target table |
| Implemented agentic system and technical quality | 20 | Architecture, linked implementation, end-to-end walkthrough, current trace excerpts |
| Final evaluation and results analysis | 20 | Historical W/M comparison, original conditions/raw evidence, stored evaluations, target-status table; a final matched revamp comparison remains outstanding |
| Failure analysis and limitations | 5 | Actual timeout and feedback cases, distinction between observed effects and suspected causes |
| GitHub repository and reproducibility | 10 | Branch/reference commit, setup, dependencies, configuration, evaluation instructions, outputs and attribution |
| Group poster and presentation | 15 | Use the architecture, a real request trace, results tables, and one failure to explain the project; the poster/session itself is assessed separately |
| Individual explanation, Q&A, participation | 10 per student | Each member explains their component, evidence, results, limitations, and how it fits the system; in-person participation is required |
| Individual GitHub contribution | 15 per student | Five-person contribution table with verifiable commit/PR/file links and documented non-code work |

For a concise poster walkthrough: introduce the learner need, trace one mathematics or web request from input through domain/skill/tool decisions to output, show the measured baseline comparison including underperformance, then explain the verification and student-adaptation limits. Screenshots or recordings from actual runs can support the walkthrough; a live demo is optional under the rubric.

Before grading, commit and identify the exact submission revision, confirm grader access, and complete or explicitly resolve the missing final evaluation and agreed tutoring deliverables. If the repository URL changes, the rubric requires posting the new URL in the Poster assignment comments. A README cannot substitute for those project results or in-person participation.

## External code, models, services, and AI assistance

- **Models:** hosted OpenAI-compatible model selected by `ASU_LLM_MODEL`; the historical pilot records `glm-5-3-flash`. An optional local Ollama connector defaults to `qwen3.5:4b`; it is not the default `start.sh` path.
- **Services and libraries:** ASU/model provider, DDGS web retrieval, optional PostgreSQL, Python/asyncio, OpenAI SDK, MCP SDK, FastAPI, Pydantic, Streamlit, React, TypeScript, Vite, and Lucide. React also uses React Markdown/GFM. No foundation model is trained by this project.
- **Imported teaching methodologies:** Gareth Manning's `education-agent-skills`, recorded upstream revision and CC BY-SA 4.0 terms in [ATTRIBUTION.md](vault/skills/teaching/ATTRIBUTION.md) and [LICENSE](vault/skills/teaching/LICENSE). The twelve restored mathematics notes are project adaptations distinct from that imported thirteen-skill bundle.
- **Imported coding skills:** Nous Research's Hermes Agent skill pack; upstream revision, per-skill authors, and MIT terms are recorded in [coding attribution](vault/skills/coding/ATTRIBUTION.md).
- **Fonts:** the React stylesheet requests Google Fonts, with system-font fallbacks.
- **AI assistance:** Claude/Codex assisted development, documentation, and inspection. Contribution ownership is documented using the team-supplied report and repository history. Generated suggestions and successful smoke checks are not independent evidence of learning improvement.
