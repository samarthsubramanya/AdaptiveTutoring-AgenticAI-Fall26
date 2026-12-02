# KernelAI React workspace

A separate React interface for the existing KernelAI backend. Streamlit remains available. All data and execution use the established HTTP endpoints; the frontend adds no runtime, model, database or tool layer.

## Run

From the repository root, configure `.env`, initialize memory and start the Python services:

```bash
source .venv/bin/activate
bash init_mem.sh
bash start.sh
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. Streamlit remains at http://127.0.0.1:8501. The frontend was verified with Node 26.4.0; Vite's supported Node versions are declared in its installed package metadata.

Vite forwards `/api` to `http://127.0.0.1:8000`. Set `KERNEL_API_URL` when using another backend address. `VITE_API_BASE` can override the browser-facing API prefix. Never put provider credentials in `VITE_*` variables; those variables are public browser configuration.

## Available pages

- **Chat:** request submission, independent request history, progress, final Markdown response, raw-result inspection and links into the trace.
- **Observability:** request selection, API/trace status, Supervisor and Task/Worker details, loaded methodologies, timing/call/error counters, task/component/text filters, pause/resume and JSON export.
- **Offline Learning:** read-only policy state, evaluations, metric history, chart and data downloads, and snapshot export. Viewing this page does not run learning or release a candidate.

Polling is serialized and abortable. Failed refreshes preserve the last successful snapshot, expose a connection error and retry with bounded backoff. Pausing browser updates does not cancel backend execution. The UI removes provider control fragments from the reading view; raw results remain inspectable.

## Mathematics vault compatibility

Twelve mathematics methodologies are discoverable through the existing `teaching` domain. They use the tools available on this branch and do not assume SymPy checkers, learner-session APIs or a new tool grant. Open `vault/` in Obsidian and follow Registry → Teaching → Mathematics.

## Check and build

```bash
npm test
npm run format:check
npm run build
```

`npm run build` checks TypeScript and creates `dist/`. A deployed static build needs SPA fallback and an `/api` reverse proxy. `vite preview` serves the build but does not supply the development server's backend proxy.

The integration checks and current screenshots are documented in [the verification record](../docs/verification/ui-vault/README.md).
