# tests/test_video.py
from lib.video import fetch_video_details, parse_video_details


def test_parse_video_details(load_fixture):
    raw = load_fixture("video_details_sample.json")
    plays = parse_video_details(raw)
    assert plays
    p = plays[0]
    assert "game_id" in p
    assert "event_id" in p
    assert "video_url" in p
    assert p["video_url"].startswith("https://videos.nba.com/")
    assert "description" in p


def test_parse_video_details_count(load_fixture):
    """Fixture has 11 plays; all should parse successfully."""
    raw = load_fixture("video_details_sample.json")
    plays = parse_video_details(raw)
    assert len(plays) == 11


def test_parse_video_details_all_have_urls(load_fixture):
    """Every play in the fixture must have a non-empty video_url."""
    raw = load_fixture("video_details_sample.json")
    plays = parse_video_details(raw)
    for p in plays:
        assert p["video_url"].startswith("https://videos.nba.com/"), (
            f"play {p.get('event_id')} missing valid video_url: {p.get('video_url')!r}"
        )


def test_parse_video_details_fields(load_fixture):
    """Spot-check first play's field values against known fixture data."""
    raw = load_fixture("video_details_sample.json")
    plays = parse_video_details(raw)
    first = plays[0]
    assert first["game_id"] == "0022401159"
    assert first["event_id"] == 57
    assert "Hayes" in first["description"]
    assert first["home"] == "DAL"
    assert first["away"] == "LAL"
    assert first["period"] == 1
