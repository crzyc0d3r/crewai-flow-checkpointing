"""Print a compact table of every checkpoint: branch, trigger, parent, stages.

A dependency-free peek into the JSON files that `crewai checkpoint` (the
interactive TUI) browses. Handy in CI logs or anywhere a TUI can't run.

Checkpoint layout (JsonProvider):
    checkpoints/<branch>/<id>_p-<parent_id>.json

Usage:
    python inspect_checkpoints.py [checkpoint_dir]
"""

import json
import sys
from pathlib import Path

from pipeline import CHECKPOINT_DIR


def summarize(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))

    completed: list[str] = []
    for entity in data.get("entities", []):
        if entity.get("entity_type") == "flow":
            completed = entity.get("checkpoint_completed_methods") or []
            break

    checkpoint_id = path.stem.split("_p-")[0]
    return {
        "id": checkpoint_id,
        "branch": data.get("branch", "?"),
        "parent": data.get("parent_id") or "-",
        "trigger": data.get("trigger", "?"),
        "completed_methods": ", ".join(sorted(completed)) or "-",
        "kb": f"{path.stat().st_size / 1024:.0f}",
    }


def main() -> None:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(CHECKPOINT_DIR)
    files = sorted(directory.glob("*/*.json"), key=lambda p: (p.parent.name, p.name))
    if not files:
        raise SystemExit(f"No checkpoints in {directory} - run the demo first.")

    rows = [summarize(f) for f in files]
    widths = {k: max(len(k), *(len(str(r[k])) for r in rows)) for k in rows[0]}
    header = "  ".join(k.ljust(widths[k]) for k in rows[0])
    print(header)
    print("-" * len(header))
    for r in rows:
        print("  ".join(str(r[k]).ljust(widths[k]) for k in r))

    branches = sorted({r["branch"] for r in rows})
    print(f"\n{len(files)} checkpoint(s) across branch(es): {', '.join(branches)}.")
    print("Each branch keeps its own lineage - forks never overwrite the original run.")


if __name__ == "__main__":
    main()
