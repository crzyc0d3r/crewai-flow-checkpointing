"""A four-stage data pipeline built as a CrewAI Flow, with auto-checkpointing.

The flow itself is deliberately LLM-free (pure Python methods) so the
checkpoint/resume/fork mechanics are the whole story and every script here
runs offline in seconds.

Stages:
    ingest -> clean -> analyze -> publish

A checkpoint is written automatically every time a method finishes
(`method_execution_finished`), so any crash leaves a recovery point right
before the failed stage.

Design note: the stages communicate ONLY through `self.state` (methods take
no payload arguments). That is the idiomatic style for checkpointed flows -
state is exactly what a checkpoint snapshots and restores, so a resumed or
forked run picks up with everything it needs. (It also sidesteps a replay
quirk in current CrewAI where the recorded return value of a skipped,
already-completed listener is not re-passed to its downstream listeners.)

Set CRASH_AT=<method name> to make that stage raise, e.g.:
    CRASH_AT=analyze python run_crash.py
"""

import os
import random
import statistics

# Keep demo runs fast and offline-friendly; delete to restore the default.
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")

from crewai import CheckpointConfig
from crewai.flow.flow import Flow, FlowState, listen, start

CHECKPOINT_DIR = "./checkpoints"


class PipelineState(FlowState):
    """Typed state carried across stages (and into every checkpoint)."""

    threshold: float = 25.0  # alert threshold, tweakable when forking
    readings: list[float] = []
    cleaned: list[float] = []
    stats: dict[str, float] = {}
    report: str = ""


def checkpoint_config() -> CheckpointConfig:
    """One checkpoint per finished method, JSON files, keep the last 20."""
    return CheckpointConfig(
        location=CHECKPOINT_DIR,
        on_events=["method_execution_finished"],
        max_checkpoints=20,
    )


def _maybe_crash(stage: str) -> None:
    if os.environ.get("CRASH_AT") == stage:
        raise RuntimeError(
            f"Simulated crash in '{stage}' (CRASH_AT={stage}). "
            "The previous stages' checkpoints survive in ./checkpoints."
        )


class SensorPipeline(Flow[PipelineState]):
    """Ingest noisy sensor readings, clean them, compute stats, publish."""

    @start()
    def ingest(self) -> int:
        _maybe_crash("ingest")
        rng = random.Random(42)  # deterministic so resume/fork demos are stable
        self.state.readings = [round(rng.gauss(22.0, 6.0), 2) for _ in range(50)]
        print(f"[ingest]  {len(self.state.readings)} raw readings")
        return len(self.state.readings)

    @listen(ingest)
    def clean(self) -> int:
        _maybe_crash("clean")
        self.state.cleaned = [r for r in self.state.readings if 10.0 <= r <= 32.0]
        dropped = len(self.state.readings) - len(self.state.cleaned)
        print(f"[clean]   kept {len(self.state.cleaned)}, dropped {dropped} outliers")
        return len(self.state.cleaned)

    @listen(clean)
    def analyze(self) -> dict[str, float]:
        _maybe_crash("analyze")
        cleaned = self.state.cleaned
        above = [r for r in cleaned if r > self.state.threshold]
        self.state.stats = {
            "count": float(len(cleaned)),
            "mean": round(statistics.fmean(cleaned), 3),
            "stdev": round(statistics.stdev(cleaned), 3),
            "max": max(cleaned),
            "above_threshold": float(len(above)),
        }
        print(f"[analyze] stats={self.state.stats} (threshold={self.state.threshold})")
        return self.state.stats

    @listen(analyze)
    def publish(self) -> str:
        _maybe_crash("publish")
        stats = self.state.stats
        self.state.report = (
            f"Sensor report - {int(stats['count'])} readings, "
            f"mean {stats['mean']} (sd {stats['stdev']}), max {stats['max']}; "
            f"{int(stats['above_threshold'])} exceeded the "
            f"{self.state.threshold} alert threshold."
        )
        print(f"[publish] {self.state.report}")
        return self.state.report
