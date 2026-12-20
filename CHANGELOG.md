# Changelog

All notable changes to this project will be documented here.

## Unreleased

### Security and resource hardening
- Authentication, a 52 MiB request-body cap (413) and atomic run admission (429) now happen before any request body is parsed.
- Python tool calls are re-authorized at execution time; the Docker sandbox is uniquely named, offline, capability-free, deadline- and output-bounded, and always removed.
- Secrets are redacted across streamed output (even when split across chunks), chat, errors, logs, feedback, metrics, memory, skills, replays and exports; numeric token-usage fields are preserved.
- A self-hosted Content-Security-Policy, and model Markdown can no longer load remote images.
- PDF extraction runs in a disposable child process with a deadline, page cap and memory ceiling; code-graph processing is bounded and reports truncation.
- Configuration is loaded from the environment, `COUNCIL_ENV_FILE`, or the checkout's `.env` only, never from the working directory (LiteLLM's own `.env` loading is disabled too).

### Consensus and commit gate
- The consensus gate reads a member's position however the model formats it (backticks, bold, inline heading). Previously a `**BLOCK**` went unread and the debate could be skipped.
- A position that cannot be read next to one that can now forces the debate.
- `check_diff` blocks the commit when the review yields no readable verdict. Previously the commit passed unreviewed.
- `check_diff` no longer blocks harmless methods such as `model.eval()` and `re.exec()`, or prose files that mention `eval()`.

### Reliability
- The chairman verdict and member results now reach the web UI and CLI (`council ask`, `check_diff`) in real runs.
- Client disconnects cancel the run's model calls; shutdown drains, then cancels, background work; stale `running` runs become `interrupted` on startup.
- Memory embedding, model lookups and other blocking work no longer stall the event loop; Ollama is reached on `127.0.0.1` (model lookups ~2.8 s → 0.02 s).
- One 300 s `COUNCIL_LLM_TIMEOUT` default everywhere.

### Usability and accessibility
- CPU-only machines get a small shared-model roster; `council ask/review/check_diff` accept `--model` and `--preset`.
- Every control is keyboard-operable; badge contrast fixed; Reset and Clear keys ask for confirmation.

### Hardware-fit roster (local-first usability)
- The hardware suggester is now **memory-footprint aware**: it sizes the council to a concurrent memory budget (`RAM − reserve`, padded for KV cache) instead of a naive RAM tier. Real model diversity is only proposed when ≥2 strong (7B-class) models fit at once; otherwise a single best-fit model is shared across every seat so it stays resident. This stops the default 3-distinct-model roster from thrashing and timing out on 16GB machines.
- The suggester now only proposes models that are actually installed locally (probed and briefly cached), and lists `ollama pull` commands for any gaps. `/hardware/suggest` returns `strategy`, `budget_gb`, and a human `reason`.
- The web UI fits preset rosters to the detected hardware (`fitModelsToHardware`) and surfaces the fit reason, so choosing a preset never over-subscribes local memory.

### Bug fixes
- `GET /runs/{id}` and `DELETE /runs/{id}` now return **404** for an unknown run id (previously `200` with `{}` / `{"deleted": false}`).
- Feedback `rating` is now a validated enum (`thumbs_up` / `thumbs_down` / `ignored`) — an invalid value returns **422**, and feedback for a nonexistent run returns **404** instead of a false `recorded: true` (the underlying FK insert was silently swallowed).
- Fixed `env.example` / `.env` so an empty `COUNCIL_API_KEY` no longer captured its trailing inline comment as the key value (which made every endpoint return `403 Forbidden` on a fresh setup).

### Exposed-deployment hardening
- The Docker image now starts via `main.py` (default bind `127.0.0.1`), so the startup guard that requires `COUNCIL_API_KEY` before binding a non-localhost interface can no longer be bypassed. Exposing the container now requires both `COUNCIL_HOST=0.0.0.0` and an API key.
- Confined `review-project` / `code-graph` to `COUNCIL_PROJECT_ROOT` (default cwd) — arbitrary-filesystem reads are rejected with 403.
- Added a concurrent-council-run cap (429 when exceeded) on the streaming endpoints to bound resource/cost exhaustion.

### Grounding & summarization (NLP)
- The chairman now reports a `confidence` (0–10) and is instructed to ground claims in what members actually wrote and to treat web-search context as low-trust.
- Summarizer now overlaps chunks (cross-chunk references survive), hard-splits oversized single lines, and runs a reduce/consolidation pass so many-segment inputs collapse into one coherent brief.

### Answer quality (NLP)
- Fixed token counting for the local model fleet: non-OpenAI models (Ollama/Anthropic/Gemini) now apply a safety margin so budgets no longer silently overflow the real context window.
- Rebuilt the consensus gate: whole-document embedding (chunk + mean-pool, beating MiniLM's 256-token cap), gating on the **minimum** pairwise similarity so a single dissenter blocks the Phase 2 skip, plus a high-precision explicit-disagreement veto and richer calibration logging.
- Fair-share truncation in Phase 2 and Phase 3 so every member's analysis/review survives under context pressure instead of the last ones being dropped wholesale.
- The chairman is now told honestly when Phase 2 was skipped (and why, with the similarity score) instead of being fed fabricated "unanimous agreement" review stubs.

### Security (local-first)
- Value-level secret scrubbing: keys pasted into a topic/note/attachment or echoed by a model are now masked before they touch `council_runs.db`, `council_metrics.jsonl`, or exports.
- Capped `execute_python` tool-call recursion to stop an injected model looping the sandbox for DoS / cost amplification.

### Event-loop hygiene
- Moved blocking SQLite/file work off the event loop in the run/metrics endpoints, cached `index.html`, and offloaded Ollama model checks from the streaming path.
- Shutdown now drains active streams on any exit (Ctrl-C/SIGINT, SIGTERM, or normal), and dev auto-reload is opt-in (`COUNCIL_RELOAD`) instead of always on.

### Reliability & audit hardening
- Added a per-call `timeout` (`COUNCIL_LLM_TIMEOUT`, default 180s) to every LLM request so a hung provider can no longer stall a run.
- Bounded council concurrency with a semaphore (`COUNCIL_MAX_PARALLEL_MEMBERS`, default 4) and a hard roster cap (8) to prevent unbounded fan-out.
- Failed members are now surfaced as `errored` in the stream and persisted; runs with any member failure finish as `partial` instead of silently `completed`.
- Runs interrupted by client disconnect now cancel in-flight member tasks and finalize as `cancelled` (no more stuck `running` rows or leaked provider calls).
- Guarded the shared embedder singleton against a startup init race.
- Sandbox REPL now uses a unique per-invocation temp file (no cross-run collision) plus memory/CPU/PID/no-new-privileges limits; fixed the misleading timeout message.
- Chairman JSON parsing gained a tolerant repair tier (prose-wrapped / trailing-comma output); specificity scoring now distinguishes unparseable output from a merely vague one.
- Malformed `council_config` now emits a warning to the client instead of failing silently.

- Hardened local-first defaults for OSS sharing.
- Added API-key dependency support, upload limits, URL-fetch controls, and safer markdown rendering.
- Added run persistence, export, replay, metrics, memory, and skill-registry improvements.
- Added packaging and contributor documentation groundwork.
