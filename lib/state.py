"""Write state/current.json atomically + snapshot."""
import json, time
from pathlib import Path

DEFAULT_STATE = Path("state")

def write_state(payload: dict, *, state_root: Path | None = None) -> None:
    state_root = state_root or DEFAULT_STATE
    state_root.mkdir(parents=True, exist_ok=True)
    snap_dir = state_root / "queries"
    snap_dir.mkdir(exist_ok=True)
    text = json.dumps(payload, indent=2)
    cur = state_root / "current.json"
    tmp = cur.with_suffix(".tmp")
    tmp.write_text(text)
    tmp.replace(cur)
    snap = snap_dir / f"{int(time.time()*1000)}.json"
    snap.write_text(text)
