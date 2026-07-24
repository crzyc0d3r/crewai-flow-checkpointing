"""Step 2 of the demo: resume the crashed run from its latest checkpoint.

The resume itself is one line - `kickoff(from_checkpoint=...)`. Completed
methods (`ingest`, `clean`) are skipped and restored from the snapshot;
execution continues at `analyze` with the exact state the crashed run had.

Usage:
    python resume.py [checkpoint.json]   # defaults to the newest checkpoint
"""

import sys
from pathlib import Path

from crewai import CheckpointConfig

from pipeline import CHECKPOINT_DIR, SensorPipeline, checkpoint_config


def latest_checkpoint() -> Path:
    # One subdirectory per branch. Filename timestamps only have second
    # precision, so use file mtime to find the true newest checkpoint.
    files = sorted(
        Path(CHECKPOINT_DIR).glob("*/*.json"), key=lambda p: p.stat().st_mtime_ns
    )
    if not files:
        raise SystemExit("No checkpoints found - run `python run_crash.py` first.")
    return files[-1]


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_checkpoint()
    print(f"Resuming from {path.name}\n")

    # Reuse the normal write settings + restore_from, so the resumed run both
    # restores AND keeps checkpointing the stages it still has to execute.
    cfg = checkpoint_config().model_copy(update={"restore_from": str(path)})

    flow = SensorPipeline()
    result = flow.kickoff(from_checkpoint=cfg)

    print("\nResumed run finished.")
    print(f"Final output: {result}")
    print("\nNext: python fork.py  (branch a what-if run from the same checkpoint)")


if __name__ == "__main__":
    main()
