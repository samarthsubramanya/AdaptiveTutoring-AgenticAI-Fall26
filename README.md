# KernelAI — Generic Multi-Agent Adaptive Tutoring Agent

**CSE 598 Capstone · Group 5** · Stakeholder: Khwahish Ashish Patel (*Multi-Agent System for Adaptive Tutoring and Student Modeling*)

A subject-agnostic tutoring runtime. A Supervisor turns a learner's request into delegated tasks; Workers run them with **pedagogy loaded as skills** (retrieve-first, hint ladder, error diagnosis, fading, teach-back, unaided checks), **tools granted by the runtime**, and **learner memory** updated after each interaction. Subjects plug in as skill packs. Mathematics is the subject we built out and evaluated, so every example below is a math question.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/streamlit-chat.jpg" alt="Streamlit chat: stuck learner gets a hint, then the corrected linear-system solution"/></td>
    <td width="50%"><img src="docs/screenshots/streamlit-observability.jpg" alt="Streamlit Observability metrics for the same request"/></td>
  </tr>
  <tr>
    <td align="center"><b>Learner question:</b> "stuck on 2x + 3y = 12, x − y = 1, I got x = 2, y = 1" → hint first, error located, corrected x = 3, y = 2 checked in both equations</td>
    <td align="center"><b>Observability:</b> same request: 1 task, 5 LLM calls, 3 tool calls, 0 failures, 3 min 28 s</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/streamlit-trace.jpg" alt="Execution timeline: task started, Worker loads teaching.stuck-and-error-diagnosis-coach"/></td>
    <td><img src="docs/screenshots/streamlit-offline-learning.jpg" alt="Streamlit Offline Learning dashboard"/></td>
  </tr>
  <tr>
    <td align="center"><b>Agent trace:</b> task delegated to <code>teaching</code>; the Worker lazily loads <code>teaching.stuck-and-error-diagnosis-coach</code> via <code>get_skill</code></td>
    <td align="center"><b>Offline Learning:</b> 168 production executions, 4 evaluations, policy state per agent</td>
  </tr>
</table>

<sub>Streamlit UI on <code>main</code>, request <code>req_52c4e083231a488c909e55eee3dddfce</code> (Dec 2, 2026), recorded in <a href="learning/data/traces/production/runtime.jsonl"><code>runtime.jsonl</code></a>.</sub>


**Final branch:** `main` · 

---

## 1. Problem, users and success criteria

- **Users:** learners who want checked answers, graduated hints and a sensible next step in any subject; teachers/teams who need to see *why* the tutor did what it did.
- **Problem:** a plain LLM answer generator hands out solutions, forgets the learner between sessions, and does not grade or scaffold reliably. Building one bespoke agent per subject doesn't scale.
- **Approach:** keep one generic runtime and move all specialisation into **skills** (how to teach, how to solve) and **tool grants** (what may be executed). Adding a subject = adding a skill pack, not new agent code.
- **Agreed targets (Milestone 2, Table 1):** grading accuracy ≥ 98%; ≥ 20% fewer hints and ≥ 15% fewer attempts than B1; ≥ 80% prerequisite-gap reviews; ≥ 80% correct second-session first actions; ≥ 95% tool reliability; median latency ≤ 15 s.

| Stakeholder need | Delivered |
|---|---|
| Reusable agentic execution | Orchestrator → Supervisor → TaskExecutor → GenericWorker → MCP tools; no subject-specific agent classes |
| Adaptive pedagogy | 13 subject-agnostic `teaching.*` skills in [`vault/skills/teaching/`](vault/skills/teaching/DOMAIN.md) + Supervisor teaching methodology ([`teaching.md`](vault/supervisor_skills/teaching/teaching.md)) |
| Student modelling / memory | [`memory-management.update-student`](vault/skills/memory-management/update-student/update-student.md), [`init_mem.sh`](init_mem.sh); adaptive-journey engine ([`724b381`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/724b381)) |
| Core subject coverage (math: algebra, linear systems, geometry, probability, statistics) | Math skill pack ([`bcda686`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/bcda686)), verified with a `shell` check tool |
| Observable decisions | Streamlit Chat / Observability / Offline Learning, JSONL traces ([`runtime.jsonl`](learning/data/traces/production/runtime.jsonl): 166 requests, 11,286 events) |

## 2. System and agentic mechanisms

![System map](docs/architecture/system-map.png)

```mermaid
flowchart LR
  UI[Streamlit] --> API[FastAPI] --> ORCH[Orchestrator<br/>admission ≤5 requests]
  ORCH --> SUP[Supervisor<br/>decompose + choose domain]
  SUP --> TASK[TaskExecutor<br/>TaskState, budgets]
  TASK --> W[GenericWorker<br/>reason + act loop]
  VAULT[(Vault: teaching, subject,<br/>memory, research, data, coding)] -. lazy get_skill .-> W
  GRANTS[Domain→tool grants] --> TASK
  W <--> MCP[MCP tools: shell, web_search, SQL]
  W --> OUT[TaskOutcome / escalation] --> SUP --> UI
  SUP & W -. events .-> OBS[Observability traces] --> EVAL[Offline evaluation + policy candidates]
```

| Mechanism | Triggered when | Effect on behaviour |
|---|---|---|
| Supervisor delegation | Request needs specialised work | Splits into ≤5 concurrent tasks, picks the smallest sufficient domain (`teaching`, `memory-management`, `research`, `data`, `coding`) |
| Lazy skill discovery | Worker needs a teaching method or subject method | Loads one skill note via `get_skill` instead of the whole vault ([diagram](docs/architecture/skill-discovery.png)) |
| Pedagogical skills | Learner is stuck, wrong, overconfident, or ready to fade support | e.g. `progressive-hint-ladder` gives graduated hints, `stuck-and-error-diagnosis-coach` diagnoses before helping, `unassisted-evidence-checkpoint` checks unaided performance |
| Learner memory | A teaching interaction completes | `update-student` records evidence so the next session starts from what the learner showed |
| Trusted tool grants | Tools are exposed/dispatched | Grants come from the domain, so loading a skill never widens tool authority |
| Structured outcome + escalation | Task done, blocked or out of budget | Supervisor reviews, re-delegates or finishes; partial work is preserved ([control flow](docs/architecture/control-flow.png)) |
| Execution budgets | Iteration/tool limits approached | Explicit, predictable failure instead of runaway loops |
| Offline learning | After runs | Judges traces and proposes isolated policy candidates; release is manual ([diagram](docs/architecture/offline-learning.png)) |

**Teaching skills (subject-agnostic):** `retrieve-first-gate` · `explain-first-interrogator` · `progressive-hint-ladder` · `stuck-and-error-diagnosis-coach` · `productive-failure-protocol` · `fading-manager` · `teach-back-evaluator` · `transfer-bridge` · `confidence-calibration-check` · `unassisted-evidence-checkpoint` · `ai-claim-checker` · `srl-session-wrapper` · `weekly-agency-review`.

Code: [`orchestrator/`](orchestrator/) · [`supervisor/`](supervisor/) · [`tasks/`](tasks/) · [`worker/`](worker/) · [`second_brain/`](second_brain/) · [`skills/`](skills/) · [`tool_grants/`](tool_grants/) · [`mcp_server/`](mcp_server/) · [`observability/`](observability/) · [`learning/`](learning/) · [`api/`](api/app.py) · [`ui/`](ui/) · [`vault/`](vault/) · design notes in [`docs/`](docs/)

**End-to-end example** (`req_52c4e083231a488c909e55eee3dddfce`, screenshots above): *"I'm a student stuck on 2x + 3y = 12 and x − y = 1. I got x = 2, y = 1. Help me find my mistake with a hint first, then check the correct solution."* → Orchestrator admits the request → Supervisor loads its `supervisor.teaching` methodology (`get_supervisor_skill`) and delegates one task to the `teaching` domain (`delegate_task`) → Worker lazily loads `teaching.stuck-and-error-diagnosis-coach` (`get_skill`) → returns a hint (substitute your pair into both equations), locates the distribution slip, and checks x = 3, y = 2 in both equations (5 LLM calls, 3 tool calls, 0 failures, 3 min 28 s). For contrast, the plain question *"Solve 2x + 3y = 12 and x − y = 1"* (`req_70af2f36…`) was answered by the Supervisor directly in one LLM call (17 s), with no delegation: the runtime only engages tutoring skills when the objective is the learner's understanding.


## 3. Quick start

Requires Python 3.11+ and an OpenAI-compatible endpoint (ASU gateway by default).

```bash
git clone https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26.git
cd AdaptiveTutoring-AgenticAI-Fall26
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # set ASU_LLM_API_KEY, ASU_LLM_MODEL, KERNELAI_VAULT_PATH (abs path to vault/), SHELL_WORKSPACE
bash init_mem.sh          # initialise learner/agent memory
```

```bash
STREAMLIT_SERVER_HEADLESS=true bash start.sh   # MCP :8001, API :8000, Streamlit UI :8501
```

Try a math question in the chat, e.g. *"Solve 2x + 3y = 12 and x − y = 1, and give me a hint first"*, then open **Observability** to see the delegated task, loaded skill and tool calls.

**Add a subject:** drop skill notes under `vault/skills/<domain>/` with a `DOMAIN.md` index (see [`REGISTRY.md`](vault/skills/REGISTRY.md)); no runtime code changes.

**Tests** — offline regression suite (273 passed on `main`, 1.9 s; avoid bare `pytest tests/`, as some tests call the live model):

```bash
python -m pytest -q tests/test_skill_runtime.py tests/test_supervisor_skills.py tests/test_tool_grants.py \
  tests/test_execution_budget.py tests/test_worker_tool_authority.py tests/test_task_executor.py \
  tests/test_supervisor_escalation.py tests/test_observability.py tests/test_tool_observability.py \
  tests/test_task_executor_failures.py tests/test_task_state_merge.py tests/test_worker_finalization.py \
  tests/test_prompt_contracts.py tests/test_supervisor_methodology_integration.py tests/test_memory_init.py
```

**Offline evaluation** of recorded traces: `python -m learning.run` (config in [`learning/config/learning.yaml`](learning/config/learning.yaml); outputs to [`learning/data/evaluations/`](learning/data/evaluations/)).

## 4. Evaluation

All results evaluate the generic runtime on math, our evaluated subject.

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

Raw evidence: [`manifest.json`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/manifest.json), [`trials.jsonl`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/trials.jsonl), [`http_trace.jsonl`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/http_trace.jsonl), [`report.md`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/blob/9d2ed3e/evaluation/results/journeys_20261127/report.md). Offline judge runs: [`learning/data/evaluations/`](learning/data/evaluations/). Production trace: [`runtime.jsonl`](learning/data/traces/production/runtime.jsonl).

**Analysis.**
- **Improved:** memory and prerequisite routing — only the full system recalls prior evidence in the return session (4/4 vs 0/4), and both adaptive policies trigger prerequisite review where C0 does not. This is the student-modelling part of the stakeholder brief and holds identically on both datasets.
- **Comparable:** grading — all systems hit 24/24, meeting the ≥ 98% target, but the set is small and the wrong answers are all `0`, so it shows no advantage.
- **Underperformed:** web research — the multi-agent harness beat B1 but lost to B2 (0.60 vs 0.93) with one timeout, ~1.9× latency and 3.7× tokens. Single-topic prompts don't benefit from delegation; latency also misses the ≤ 15 s target.
- **Not yet measured:** hints/attempts vs B1, later-assessment gain, real-learner outcomes, and subjects other than math. Session trials use scripted students, so they measure workflow and memory correctness, not learning.

## 5. Failure analysis and limitations

| Case (evidence) | Observed | Suspected cause → fix |
|---|---|---|
| Custom-math schema error (*x² − x + 6 = 0*) | Model omitted answer field; API rejected | Malformed structured output → flattened schema + one repair attempt, 55 s cap |
| Reasoning leakage (all 9 tool-enabled W answers) | Text before `</think>` in output | Unfiltered model output → still visible in the Streamlit chat (see the chat screenshot above); needs a `</think>` filter before display |


**Limitations / next steps:** the generic claim is shown on one subject only — a second subject pack (e.g. physics) is the next test of "skills, not code"; latency (~90 s for the linear-systems example) is far above target; evaluation uses scripted students, so a small real-learner pilot is needed to measure hints, attempts and learning gain.

## 6. Team contributions

| Student | GitHub | Assigned feature | Specific contributions | Pinned commits / evidence |
|---|---|---|---|---|
| Samarth Agasthya Mandya Subramanya | [samarthsubramanya](https://github.com/samarthsubramanya) | KernelAI runtime migration & final validation; orchestration & observability | Request admission, trace sinks, stress tests; server-enforced adaptive journey; final 36-trial session evaluation; New UI and Vault improvements; final UI/vault validation; project management & milestone write-ups | [`fccb0d7`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/fccb0d7) admission · [`f23e258`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/f23e258) frontend sink · [`c4eb783`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c4eb783) stress · [`724b381`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/724b381) adaptive journey · [`9d2ed3e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/9d2ed3e) final evaluation · [`bcda686`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/bcda686) math vault(dev) · [`9dc8eb3`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/9dc8eb3) React UI (dev) |
| Harsh Sharma | [Harsh-Sharma-2002](https://github.com/Harsh-Sharma-2002) | KernelAI runtime migration & final validation; tutor completion & evaluation | Supervisor, TaskExecutor, worker/LLM connectors; verification suite; memory init; integration merge; stakeholder communication & minutes | [`d818432`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d818432) supervisor · [`fec46a3`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/fec46a3) orchestration · [`5399cbe`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/5399cbe) supervisor methodologies · [`a5dc49a`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/a5dc49a) worker runtime · [`96fbb6e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/96fbb6e) skill discovery · [`2fc0e38`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/2fc0e38) verification suite · [`d6da164`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d6da164)  |
| Jash Ramde Karangiya | [jashkarangiya](https://github.com/jashkarangiya) | Offline learning & evaluation | Offline learning: learning models, policy store and manual release flow, learning supervisor agent; evaluation: LLM semantic judge, evaluator and metric aggregation, isolated candidate runner; Milestone 2 baseline runs and analysis | [`78e2cb3`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/78e2cb3) learning models · [`008026e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/008026e) policy store/release · [`30354dc`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/30354dc) learning supervisor · [`d2e566e`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d2e566e) semantic judge · [`16be7f4`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/16be7f4) evaluator · [`7863bea`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/7863bea) candidate runner · [PR #3](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/pull/3) offline learning |
| Vardhan Rohit Patil | [Vardhanp09](https://github.com/Vardhanp09) | Second-brain vault, second-brain runtime & sequential skill discovery | Second-brain vault: validated vault runtime, staged skill guides and team metadata, bounded corpus audits and metadata checks, teaching-skill attribution; sequential discovery: skill registry, Supervisor domain delegation (`get_supervisor_skill` → `delegate_task`), lazy Worker skill loading (`get_skill`), discovery tracing | [`83a738f`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/83a738f) vault runtime · [`7b0c9ef`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/7b0c9ef) staged skill guides · [`316784f`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/316784f) corpus audits · [`e8c8883`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/e8c8883) skill registry · [`783517c`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/783517c) domain delegation · [`7d4429a`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/7d4429a) lazy skill discovery · [`d3547ee`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/d3547ee) discovery tracing |
| Sarvesh Rajendra Thakre | [sarveshthakre1](https://github.com/sarveshthakre1) | Tools & UI | Tools: MCP shell, web search and read-only SQL tools, learning tool interfaces; UI: Streamlit Chat, Observability and Offline Learning pages | [`6d9b895`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/6d9b895) MCP web/SQL · [`851ea18`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/851ea18) shell tool · [`00fb4f9`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/00fb4f9) tool interfaces · [`c8b1cf5`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/c8b1cf5) Streamlit chat · [`dd31596`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/dd31596) Observability page · [`3401536`](https://github.com/samarthsubramanya/AdaptiveTutoring-AgenticAI-Fall26/commit/3401536) Offline Learning page |


## 7. External code, models and services

- **Models:** ASU OpenAI-compatible API (`glm-5-3-flash` for reported runs); optional local `qwen3.5:4b` via Ollama.
- **Libraries:** OpenAI SDK, MCP SDK, FastAPI, Pydantic, Streamlit, DDGS, asyncpg, pandas (see [`requirements.txt`](requirements.txt)).
- **Imported skills:** G. Manning, *education-agent-skills* (CC BY-SA 4.0), see [ATTRIBUTION](vault/skills/teaching/ATTRIBUTION.md); Nous Research Hermes coding skills (MIT), see [coding ATTRIBUTION](vault/skills/coding/ATTRIBUTION.md).
- **AI assistance:** FreeBuff with GLM-5.3 and Claude assisted with code, documentation and this README; the team reviewed all content.
