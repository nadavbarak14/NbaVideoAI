from pathlib import Path
import json
from lib.pbp_fetch import fetch_pbp

def test_fetch_pbp_uses_cache(tmp_path, fixtures_dir, monkeypatch):
    cache_dir = tmp_path / "pbp"
    cache_dir.mkdir()
    sample = json.loads((fixtures_dir / "pbp_v3_sample.json").read_text())
    (cache_dir / "0022400061.json").write_text(json.dumps(sample))

    calls = {"n": 0}
    def boom(): calls["n"] += 1; raise AssertionError("should not be called")
    monkeypatch.setattr("lib.pbp_fetch._fetch_remote", lambda gid: boom())

    out = fetch_pbp("0022400061", cache_root=cache_dir)
    assert out == sample
    assert calls["n"] == 0

def test_fetch_pbp_writes_cache(tmp_path, fixtures_dir, monkeypatch):
    cache_dir = tmp_path / "pbp"
    cache_dir.mkdir()
    sample = json.loads((fixtures_dir / "pbp_v3_sample.json").read_text())
    monkeypatch.setattr("lib.pbp_fetch._fetch_remote", lambda gid: sample)

    out = fetch_pbp("0022400061", cache_root=cache_dir)
    assert out == sample
    assert (cache_dir / "0022400061.json").exists()
