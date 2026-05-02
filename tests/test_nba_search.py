import json
from lib.nba_search import run_search, compute_payload


def test_pipeline_writes_state_for_simple_player_query(
        tmp_path, monkeypatch, load_fixture):
    monkeypatch.setattr("lib.nba_search.fetch_video_details",
                         lambda **kw: load_fixture("video_details_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_pbp",
                         lambda gid, **kw: load_fixture("pbp_v3_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_starters",
                         lambda gid: ({1, 2, 3, 4, 5}, {6, 7, 8, 9, 10}))
    monkeypatch.setattr("lib.nba_search.fetch_rosters",
                         lambda gid: ({1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 11: "F"},
                                       {6: "G", 7: "H", 8: "I", 9: "J", 10: "K", 12: "L"},
                                       1610612747, 1610612745))
    monkeypatch.setattr("lib.nba_search.resolve_player", lambda name: 2544)
    monkeypatch.setattr("lib.nba_search.resolve_team", lambda name: 1610612747)

    state_root = tmp_path / "state"
    state_root.mkdir()
    run_search({"player": "LeBron James", "event_type": "FG3M"},
               state_root=state_root)
    out = json.loads((state_root / "current.json").read_text())
    assert out["view"] == "plays"
    assert "title" in out
    assert "answer" in out
    assert "plays" in out
    assert isinstance(out["plays"], list)


def test_pipeline_split_by(tmp_path, monkeypatch, load_fixture):
    monkeypatch.setattr("lib.nba_search.fetch_video_details",
                         lambda **kw: load_fixture("video_details_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_pbp",
                         lambda gid, **kw: load_fixture("pbp_v3_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_starters",
                         lambda gid: ({1, 2, 3, 4, 5}, {6, 7, 8, 9, 10}))
    monkeypatch.setattr("lib.nba_search.fetch_rosters",
                         lambda gid: ({1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 11: "F"},
                                       {6: "G", 7: "H", 8: "I", 9: "J", 10: "K", 12: "L"},
                                       1610612747, 1610612745))
    monkeypatch.setattr("lib.nba_search.resolve_player",
                         lambda name: {"LeBron James": 2544,
                                        "Victor Wembanyama": 1641705}[name])
    monkeypatch.setattr("lib.nba_search.resolve_team",
                         lambda name: 1610612747)

    state_root = tmp_path / "state"
    state_root.mkdir()
    import json
    run_search({"player": "LeBron James", "event_type": "FGM",
                "split_by": {"on_court_opponents": ["Victor Wembanyama"]}},
               state_root=state_root)
    out = json.loads((state_root / "current.json").read_text())
    assert out["view"] == "split"
    assert len(out["panels"]) == 2
    assert out["panels"][0]["label"].startswith("on_court_opponents=")
    assert out["panels"][1]["label"].startswith("off_court_opponents=")
