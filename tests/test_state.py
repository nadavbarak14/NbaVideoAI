import json
from pathlib import Path
from lib.state import write_state

def test_write_state_atomic(tmp_path):
    state_root = tmp_path / "state"
    state_root.mkdir()
    payload = {"view": "plays", "title": "test", "plays": [], "filters": {}}
    write_state(payload, state_root=state_root)
    assert (state_root / "current.json").exists()
    assert json.loads((state_root / "current.json").read_text()) == payload
    snaps = list((state_root / "queries").glob("*.json"))
    assert len(snaps) == 1
