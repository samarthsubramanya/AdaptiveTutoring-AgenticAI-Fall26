# KernelAI — Multi-Agent Adaptive Math Tutor

**CSE 598 Capstone · Group 5** · Stakeholder: Khwahish Ashish Patel (*Multi-Agent System for Adaptive Tutoring and Student Modeling*)

A Supervisor/Worker agent runtime that turns a student's request into delegated, skill-guided, tool-verified work, with every decision traced and evaluated offline.

<table>
  <tr>
    <td width="50%"><img src="frontend/screenshots/linear-chat.png" alt="Chat: linear system solved by substitution and verified"/></td>
    <td width="50%"><img src="frontend/screenshots/linear-observability.png" alt="Observability metrics for the linear-system request"/></td>
  </tr>
  <tr>
    <td align="center"><b>Math question:</b> solve 2x + 3y = 12, x − y = 1 → worked substitution, verified x = 3, y = 2</td>
    <td align="center"><b>Observability:</b> same request: 1 task, 5 LLM calls, 3 tool calls, 0 failures</td>
  </tr>
  <tr>
    <td><img src="frontend/screenshots/linear-trace.png" alt="Task trace showing teaching domain and teaching.linear-systems skill"/></td>
    <td><img src="frontend/screenshots/offline-learning.png" alt="Offline Learning dashboard"/></td>
  </tr>
  <tr>
    <td align="center"><b>Agent trace:</b> Supervisor's delegated task, <code>teaching</code> domain, lazily loaded <code>teaching.linear-systems</code> skill</td>
    <td align="center"><b>Offline Learning:</b> 168 production executions, 4 evaluations, policy state per agent</td>
  </tr>
</table>

<sub>Screenshots from the React workspace (request <code>req_699c9338ebef402f949acede99b943da</code>). The same runtime is also available through the Streamlit UI.</sub>

**Final branch:** `main` · **Final commit:** latest commit on `main` (`git log -1`).

---

## 1. Problem, users and success criteria

- **Users:** students who want checked answers, hints and targeted next steps in algebra, linear systems, geometry, probability and statistics; and the team, who need to inspect how each answer was produced.
- **Problem:** a plain LLM answer generator does not grade reliably, remember the learner, or pick an appropriate next action.
- **Agreed targets (Milestone 2, Table 1):** grading accuracy ≥ 98%; ≥ 20% fewer hints and ≥ 15% fewer attempts than B1; ≥ 80% prerequisite-gap reviews; ≥ 80% correct second-session first actions; ≥ 95% tool reliability; median latency ≤ 15 s.

| Stakeholder need | Delivered |
|---|---|
| Reusable agentic execution | Orchestrator → Supervisor → TaskExecutor → Workers → MCP tools |
| Core math (algebra, linear systems, geometry, probability) | 12 `teaching.*` math skills in [`vault/skills/teaching/`](vault/skills/teaching/MATHEMATICS.md) |
| Hints, retries, prerequisite support, learner evidence | Adaptive-journey engine + persisted learner state ([`724b381`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/724b381))|
| Observable decisions | React and Streamlit UIs (Chat, Observability, Offline Learning), JSONL traces |


## 2. System and agentic mechanisms

```mermaid
flowchart LR
  UI[React / Streamlit] --> API[FastAPI] --> ORCH[Orchestrator<br/>admission ≤5 requests]
  ORCH --> SUP[Supervisor<br/>decompose + choose domain]
  SUP --> TASK[TaskExecutor<br/>TaskState, budgets]
  TASK --> W[Worker<br/>reason + act loop]
  VAULT[(Vault skills)] -. lazy get_skill .-> W
  GRANTS[Domain→tool grants] --> TASK
  W <--> MCP[MCP tools: shell, web_search, SQL]
  W --> OUT[TaskOutcome / escalation] --> SUP --> UI
  SUP & W -. events .-> OBS[Observability traces] --> EVAL[Offline evaluation + policy candidates]
```

| Mechanism | Triggered when | Effect |
|---|---|---|
| Supervisor delegation | Request needs specialised work | Splits into ≤5 concurrent tasks, smallest sufficient domain |
| Lazy skill discovery | Worker needs subject/teaching method | Loads one `teaching.*` note instead of the whole vault |
| Trusted tool grants | Tools are exposed/dispatched | Loading a skill never widens tool authority |
| Structured outcome + escalation | Task done, blocked or out of budget | Supervisor reviews, re-delegates or finishes; work is preserved |
| Execution budgets | Iteration/tool limits approached | Explicit, predictable failure instead of runaway loops |
| Offline learning | After runs | Judges traces, proposes isolated policy candidates; release is manual |

Code: [`orchestrator/`](orchestrator/) · [`supervisor/`](supervisor/) · [`tasks/`](tasks/) · [`worker/`](worker/) · [`second_brain/`](second_brain/) · [`tool_grants/`](tool_grants/) · [`mcp_server/`](mcp_server/) · [`observability/`](observability/) · [`learning/`](learning/) · [`frontend/`](frontend/)

**End-to-end example** (`req_699c9338ebef402f949acede99b943da`, screenshots above): *"Solve 2x + 3y = 12 and x − y = 1"* → Supervisor delegates one task to the `teaching` domain → Worker lazily loads `teaching.linear-systems` → runs a `shell` check → returns a worked substitution with x = 3, y = 2 verified in both equations (5 LLM calls, 3 tool calls, 0 failures, ~92 s).

### User interfaces

Both UIs talk to the same FastAPI backend, so requests and traces are shared.

| UI | URL | Pages |
|---|---|---|
| **React workspace** ([`frontend/`](frontend/)) | http://127.0.0.1:5173 | Chat, Observability (per-request tasks, skills, tool calls, event timeline, JSON export), Offline Learning (evaluations, policy state, snapshot export) |
| **Streamlit** ([`ui/`](ui/)) | http://127.0.0.1:8501 | Chat ([`app.py`](ui/app.py)), [Observability](ui/pages/1_Observability.py), [Offline Learning](ui/pages/2_Offline_Learning.py) |

## 3. Quick start

Requires Python 3.11+, Node 22+, and an OpenAI-compatible endpoint (ASU gateway by default).

```bash
git clone https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26.git
cd AdaptiveTutoring-AgenticAI-Fall26
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm --prefix frontend ci
cp .env.example .env      # set ASU_LLM_API_KEY, ASU_LLM_MODEL, KERNELAI_VAULT_PATH (abs path to vault/), SHELL_WORKSPACE
bash init_mem.sh
```

```bash
STREAMLIT_SERVER_HEADLESS=true bash start.sh   # MCP :8001, API :8000, Streamlit UI :8501
```

```bash
npm --prefix frontend run dev                  # React UI at http://127.0.0.1:5173
```

Offline regression suite (273 tests pass; avoid bare `pytest tests/`, as some tests call the live model):

```bash
python -m pytest -q tests/test_skill_runtime.py tests/test_supervisor_skills.py tests/test_tool_grants.py \
  tests/test_execution_budget.py tests/test_worker_tool_authority.py tests/test_task_executor.py \
  tests/test_supervisor_escalation.py tests/test_observability.py tests/test_tool_observability.py \
  tests/test_task_executor_failures.py tests/test_task_state_merge.py tests/test_worker_finalization.py \
  tests/test_prompt_contracts.py tests/test_supervisor_methodology_integration.py tests/test_memory_init.py
npm --prefix frontend test
```

## 4. Evaluation

### Milestone 2 baselines — 2 datasets × 3 systems (frozen snapshot [`fd6bd54`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/fd6bd54))

**B1** = same model, no tools. **B2** = single tool-enabled agent, no Supervisor. Model `glm-5-3-flash`, 2,048-token cap, 20 calls / 12 tools / 180 s per request.

| W: web research (5 prompts) | Done | Fulfilment | Coverage | Claim support | Median s | Tokens |
|---|---:|---:|---:|---:|---:|---:|
| Harness | 4/5 | 0.60 | 0.75 | 0.95 | 88.6 | 20,751 |
| B1 | 5/5 | 0.25 | 0.40 | N/A | 13.4 | 408 |
| B2 | 5/5 | **0.93** | **0.97** | 0.97 | 47.0 | 5,571 |

| M: math grading (24 cases) | Done | Exact verdicts | Median s | Tokens |
|---|---:|---:|---:|---:|
| Tutor checker | 24/24 | 24/24 (100%) | 0.0005 | 0 |
| B1 | 24/24 | 24/24 (100%) | 1.81 | 197 |
| B2 | 24/24 | 24/24 (100%) | 2.82 | 1,199 |

### Final tutoring-session evaluation — 2 datasets × 3 policies, 36 trials ([`9d2ed3e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/tree/9d2ed3e/evaluation/results/journeys_20261127))

Six scripted multi-session students per dataset, run through the real HTTP API. **C0** = fixed sequence, no memory. **C1** = adaptive within a session, no memory.

| Dataset | Policy | Done | Prereq review | Fresh unaided check | Return-session recall |
|---|---|---:|---:|---:|---:|
| A: algebra | **System** | 6/6 | 1/1 | **4/4** | **4/4** |
| | C0 fixed | 6/6 | 0/1 | 0/4 | 0/4 |
| | C1 memoryless | 6/6 | 1/1 | 3/4 | 0/4 |
| B: statistics | **System** | 6/6 | 1/1 | **4/4** | **4/4** |
| | C0 fixed | 6/6 | 0/1 | 0/4 | 0/4 |
| | C1 memoryless | 6/6 | 1/1 | 3/4 | 0/4 |

Raw evidence: [`manifest.json`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/manifest.json), [`trials.jsonl`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/trials.jsonl), [`http_trace.jsonl`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/http_trace.jsonl). Offline judge runs: [`learning/data/evaluations/`](learning/data/evaluations/).

**Analysis.**
- **Improved:** memory and prerequisite routing — only the full system recalls prior evidence in the return session (4/4 vs 0/4) and both adaptive policies trigger prerequisite review where C0 does not.
- **Comparable:** grading — all systems hit 24/24, meeting the ≥ 98% target, but the set is small and the wrong answers are all `0`, so it shows no advantage.
- **Underperformed:** web research — the multi-agent harness beat B1 but lost to B2 (0.60 vs 0.93) with one timeout, ~1.9× latency and 3.7× tokens. Single-topic prompts don't benefit from delegation.
- **Not yet measured:** hints/attempts vs B1, later-assessment gain, and real-learner outcomes. Session trials use scripted students, so they measure workflow and memory correctness, not learning.

## 5. Failure analysis

| Case (evidence) | Observed | Suspected cause → fix |
|---|---|---|
| Web `web-02` timed out (M2 pilot) | 7 model calls, 10 searches, then `TimeoutError`; B2 finished | Orchestration overhead + empty searches (12/30 vs 3/22 for B2). Not isolated → per-task budgets added in the runtime migration |
| Custom-math schema error (*x² − x + 6 = 0*) | Model omitted answer field; API rejected | Malformed structured output → flattened schema + one repair attempt, 55 s cap |
| Reasoning leakage (all 9 tool-enabled W answers) | Text before `</think>` in output | Unfiltered model output → filtered in React view; raw output still contains it |
| Statistics feedback (Dec 1 smoke run) | Correct variance (4), but invented learner steps | Skill guidance not always followed → needs evaluation of explanation quality |

## 6. Team contributions



| Student | GitHub | Assigned feature | Specific contributions | Pinned commits / evidence |
|---|---|---|---|---|
| Samarth Agasthya Mandya Subramanya | [samarthsubramanya](https://github.com/samarthsubramanya) | KernelAI runtime migration & final validation; orchestration & observability | Request admission, trace sinks, stress tests; server-enforced adaptive journey; final 36-trial session evaluation; math skill vault; React workspace; final UI/vault validation; project management & milestone write-ups | [`fccb0d7`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/fccb0d7) admission · [`f23e258`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/f23e258) frontend sink · [`c4eb783`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c4eb783) stress · [`724b381`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/724b381) adaptive journey · [`9d2ed3e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/9d2ed3e) final evaluation · [`bcda686`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/bcda686) math vault · [`9dc8eb3`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/9dc8eb3) React UI |
| Harsh Sharma | [Harsh-Sharma-2002](https://github.com/Harsh-Sharma-2002) | KernelAI runtime migration & final validation; tutor completion & evaluation | Supervisor, TaskExecutor, worker/LLM connectors; domain-routed runtime revamp (orchestrator, supervisor methodologies, worker, skill discovery); verification suite; memory init; stakeholder communication & minutes | [`d818432`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d818432) supervisor · [`fec46a3`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/fec46a3) orchestration · [`5399cbe`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/5399cbe) supervisor methodologies · [`a5dc49a`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/a5dc49a) worker runtime · [`96fbb6e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/96fbb6e) skill discovery · [`2fc0e38`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/2fc0e38) verification suite · [`d6da164`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d6da164) docs + memory init |
| Jash Ramde Karangiya | [jashkarangiya](https://github.com/jashkarangiya) | Tutor completion & evaluation (linear systems, probability, statistics) | Linear-systems practice; probability lab, event uncertainty, sampling; statistics quartiles/intervals; offline evaluation & learning models; Milestone 2 baseline runs and analysis | [`01cca84`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/01cca84) linear systems · [`6d4e12f`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/6d4e12f) probability lab · [`c72e470`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c72e470) event uncertainty · [`c9901cd`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c9901cd) quartiles/intervals · [`78e2cb3`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/78e2cb3) learning models · [PR #8](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/pull/8) · [PR #9](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/pull/9) |
| Vardhan Rohit Patil | [Vardhanp09](https://github.com/Vardhanp09) | Tutor completion & evaluation; MCP tools & skill library | Verified problem catalog, learner progress, quizzes; migration of task contracts, trusted tool budgets, lazy skill loading, domain delegation and vault runtime; MCP web/SQL tools; teaching-skill attribution | [`e25f07c`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/e25f07c) verified catalog · [`9697f64`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/9697f64) learner progress · [`734460f`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/734460f) task contracts/budgets · [`7d4429a`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/7d4429a) lazy skills · [`783517c`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/783517c) domain delegation · [`83a738f`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/83a738f) vault runtime · [`6d9b895`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/6d9b895) MCP tools |
| Sarvesh Rajendra Thakre | [sarveshthakre1](https://github.com/sarveshthakre1) | Application layer & evaluation pipeline | FastAPI endpoints, Streamlit chat + dashboards, launcher; execution metrics, semantic judge, deterministic scoring, observability sinks; technical docs | [`b4747ee`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/b4747ee) API · [`c8b1cf5`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c8b1cf5) Streamlit · [`bdf6285`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/bdf6285) launcher · [`d720252`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d720252) metrics · [`cc6bc61`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/cc6bc61) semantic judge · [`0900829`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/0900829) scoring · [`decdf5a`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/decdf5a) tracing |

All five members attended both stakeholder meetings (Nov 1 and Nov 6, 2026).

## 7. External code, models and services

- **Models:** ASU OpenAI-compatible API (`glm-5-3-flash` for reported runs); optional local `qwen3.5:4b` via Ollama.
- **Libraries:** OpenAI SDK, MCP SDK, FastAPI, Pydantic, Streamlit, DDGS, React, Vite.
- **Imported skills:** G. Manning, *education-agent-skills* (CC BY-SA 4.0), see [ATTRIBUTION](vault/skills/teaching/ATTRIBUTION.md); Nous Research Hermes coding skills (MIT), see [coding ATTRIBUTION](vault/skills/coding/ATTRIBUTION.md).
- **AI assistance:** FreeBuff with GLM-5.3 assisted with code, documentation and this README; the team reviewed all content.
