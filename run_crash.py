"""Step 1 of the demo: run the pipeline and crash it mid-flight.

The flow checkpoints after every finished method, so when `analyze` blows up
(CRASH_AT defaults to `analyze` here), the checkpoints for `ingest` and
`clean` are already on disk - restarting from zero is no longer the only
option.

Usage:
    python run_crash.py            # crashes in analyze
    CRASH_AT=publish python run_crash.py
"""

import os
from pathlib import Path

from pipeline import CHECKPOINT_DIR, SensorPipeline, checkpoint_config

os.environ.setdefault("CRASH_AT", "analyze")


def main() -> None:
    flow = SensorPipeline(checkpoint=checkpoint_config())
    try:
        flow.kickoff()
        print("Flow finished without crashing - unset CRASH_AT to run clean.")
    except RuntimeError as exc:
        print(f"\nCRASHED as intended: {exc}")

    # Checkpoints are grouped one subdirectory per branch (main/, forks, ...)
    files = sorted(Path(CHECKPOINT_DIR).glob("*/*.json"))
    print(f"\n{len(files)} checkpoint(s) in {CHECKPOINT_DIR}:")
    for f in files:
        print(f"  {f.parent.name}/{f.name}")
    print("\nNext: python resume.py")


if __name__ == "__main__":
    main()
