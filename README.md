# Checkpointing CrewAI flows

Resume a [CrewAI](https://github.com/crewAIInc/crewAI) flow after a failed step or fork it from a saved state. The example uses event-driven checkpoints to preserve completed work and track where each branch began.

This project is a minimal, fully offline demonstration of that machinery. The flow is a four-stage data pipeline with **no LLM calls** — pure Python methods — so crash, resume, and fork behavior is observable in seconds with no API keys.

## What it demonstrates

![Checkpointing CrewAI flows · Architecture and data flow](docs/architecture.svg)

The three-act demo: `run_crash.py` runs the pipeline and kills it inside `analyze` — the checkpoints for `ingest` and `clean` are already on disk. `resume.py` restores the newest checkpoint and finishes the run; completed methods are skipped, and `analyze` executes against the exact state the crashed run had. `fork.py` restores the same checkpoint under a **new lineage** (`branch="what-if-threshold"`), tweaks one state field (the alert threshold), and re-runs the remaining stages — a "what if" branch that never overwrites the original run's history.

## Code map

| File | Responsibility |
|---|---|
| [`pipeline.py`](pipeline.py) | The `SensorPipeline` flow (ingest → clean → analyze → publish), its typed `PipelineState`, the shared `CheckpointConfig` (checkpoint on `method_execution_finished`, JSON provider, keep last 20), and the `CRASH_AT` fault-injection hook. |
| [`run_crash.py`](run_crash.py) | Act 1 — run with checkpointing enabled, crash mid-flight (default `CRASH_AT=analyze`), list the surviving checkpoint files. |
| [`resume.py`](resume.py) | Act 2 — the one-line resume: `flow.kickoff(from_checkpoint=CheckpointConfig(restore_from=...))` on the newest checkpoint. |
| [`fork.py`](fork.py) | Act 3 — `SensorPipeline.fork(config, branch=...)`: same checkpoint, new lineage, modified `state.threshold`, divergent result. |
| [`inspect_checkpoints.py`](inspect_checkpoints.py) | Dependency-free table of every checkpoint (stage completed, lineage, branch, size) — a CI-friendly stand-in for the interactive TUI. |

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # crewai >= 1.14

python run_crash.py           # 1. crash inside `analyze`; checkpoints survive
python resume.py              # 2. resume from the newest checkpoint, finish the run
python fork.py --threshold 30 # 3. branch a what-if run from the same checkpoint
python inspect_checkpoints.py # 4. see lineages/branches side by side
```

No API keys are needed — the flow methods are plain Python. (CrewAI may print a warning about missing LLM configuration; it's irrelevant here.)

## Beyond the demo

Checkpointing is not flow-specific: `Crew` and `Agent` accept the same `checkpoint=` argument (children inherit the parent's setting unless they opt out with `checkpoint=False`). Storage can be swapped from per-file JSON to SQLite (`SqliteProvider`) for high-frequency events, and `on_events` accepts any event in the CrewAI catalog — from coarse `task_completed` to fine-grained `llm_call_completed`. An interactive TUI ships with the CLI:

```bash
crewai checkpoint --location ./checkpoints   # browse, inspect, resume, or fork from a UI
```

See the [CrewAI repository](https://github.com/crewAIInc/crewAI) for the full checkpointing reference.
