"""Step 3 of the demo: fork a new branch from a saved checkpoint.

`Flow.fork()` restores the checkpoint under a NEW lineage: the fork and the
original run write their subsequent checkpoints side by side instead of
overwriting each other. Before kicking off the branch we tweak the state
(a stricter alert threshold), so the remaining stages re-run against a
"what if" variant of the same upstream data.

Usage:
    python fork.py [checkpoint.json] [--threshold 30]
"""

import argparse
from pathlib import Path

from crewai import CheckpointConfig

from pipeline import CHECKPOINT_DIR, SensorPipeline, checkpoint_config


def latest_checkpoint(branch: str = "main") -> Path:
    # Fork from the mainline by default. Filename timestamps only have
    # second precision, so use file mtime to find the true newest one.
    files = sorted(
        Path(CHECKPOINT_DIR).glob(f"{branch}/*.json"),
        key=lambda p: p.stat().st_mtime_ns,
    )
    if not files:
        raise SystemExit("No checkpoints found - run `python run_crash.py` first.")
    return files[-1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", nargs="?", default=None)
    parser.add_argument(
        "--threshold", type=float, default=30.0,
        help="Alert threshold to try on the forked branch (default: 30.0)",
    )
    args = parser.parse_args()

    path = Path(args.checkpoint) if args.checkpoint else latest_checkpoint()
    print(f"Forking from {path.name} into branch 'what-if-threshold'\n")

    flow = SensorPipeline.fork(
        CheckpointConfig(restore_from=str(path)),
        branch="what-if-threshold",
    )

    # Keep checkpointing on the new branch too - its files land in
    # checkpoints/what-if-threshold/, beside (never over) the original run's.
    flow.checkpoint = checkpoint_config()

    # The branch diverges here: same upstream data, different parameter.
    flow.state.threshold = args.threshold
    result = flow.kickoff()

    print("\nForked branch finished (original run untouched).")
    print(f"Branch output: {result}")
    print("\nInspect lineage with: python inspect_checkpoints.py")
    print(f"Or browse the TUI:    crewai checkpoint --location {CHECKPOINT_DIR}")


if __name__ == "__main__":
    main()
