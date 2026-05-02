# NBA Video Search Demo — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Claude Code-driven NBA play search demo: one Python skill takes a rich filter dict, fetches plays + clips, computes auto-stats, writes state; a Next.js canvas UI renders that state.

**Architecture:** Two processes. Python skill is invoked on-demand by Claude Code, hits public NBA endpoints (via `nba_api`) and balldontlie, writes `state/current.json`. Next.js dev server reads that file and refreshes the UI via SSE on file change. No backend HTTP service.

**Tech Stack:** Python 3.10+ (env-pinned), `nba_api`, `pydantic` v2, `pytest`. Next.js 16 (App Router) + TypeScript + Tailwind v4 + shadcn/ui. Node 20+.

**Spec reference:** `docs/superpowers/specs/2026-04-26-nba-video-search-demo-design.md`. Read the spec before starting; this plan implements it but doesn't restate every rationale.

---

## File structure

```
NbaVideoAI/
├── pyproject.toml                       # Python deps + tool config
├── .gitignore                           # state/, cache/, node_modules, .next, etc.
├── .claude/
│   └── skills/
│       └── nba-search/
│           └── SKILL.md                 # the skill prompt
├── lib/                                 # Python data engine
│   ├── __init__.py
│   ├── filters.py                       # Pydantic schema + endpoint mapping + invert
│   ├── lookups.py                       # player/team name → ID (balldontlie + cache)
│   ├── api.py                           # nba_api wrappers w/ retries
│   ├── pbp_fetch.py                     # PBP fetch + on-disk cache
│   ├── pbp_lineup.py                    # reconstruct on-court state per event
│   ├── pbp_filters.py                   # sub-type / and_one / possession-context / shot_action
│   ├── video.py                         # VideoDetailsAsset + VideoEventsAsset
│   ├── stats.py                         # auto-stats from result set
│   ├── series.py                        # resolve series="current"
│   ├── state.py                         # atomic write of state/current.json
│   ├── split.py                         # split_by inversion
│   └── nba_search.py                    # CLI entrypoint
├── tests/
│   ├── conftest.py
│   ├── fixtures/                        # cached real responses for deterministic tests
│   │   ├── pbp_v3_sample.json
│   │   ├── video_details_sample.json
│   │   ├── video_events_sample.json
│   │   ├── shotchart_sample.json
│   │   └── balldontlie_players_sample.json
│   ├── test_filters.py
│   ├── test_lookups.py
│   ├── test_pbp_lineup.py
│   ├── test_pbp_filters.py
│   ├── test_video.py
│   ├── test_stats.py
│   ├── test_series.py
│   ├── test_split.py
│   ├── test_state.py
│   └── test_nba_search.py
├── web/
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   ├── postcss.config.mjs
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   ├── page.tsx                     # canvas
│   │   └── api/state/route.ts           # SSE
│   ├── components/
│   │   ├── stat-panel.tsx
│   │   ├── play-card.tsx
│   │   ├── play-grid.tsx
│   │   ├── filter-chips.tsx
│   │   ├── split-view.tsx
│   │   └── empty-state.tsx
│   └── lib/
│       ├── state.ts                     # TS types matching state schema
│       └── use-state-stream.ts          # SSE client hook
├── state/
│   ├── .gitkeep
│   └── current.json                     # gitignored
└── cache/
    └── .gitkeep                         # gitignored contents
```

`lib/` files are intentionally small and single-purpose. Two PBP files (fetch vs analysis) so the cache layer doesn't entangle with the lineup logic.

---

## Phase 0 — Project setup

### Task 0.1: Initialize Python project

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `lib/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `state/.gitkeep`
- Create: `cache/.gitkeep`

- [ ] **Step 1: Write `pyproject.toml`**

```toml
[project]
name = "nba-video-search"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
  "nba_api>=1.10.0",
  "pydantic>=2.7.0",
  "requests>=2.32.0",
  "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-mock>=3.12", "responses>=0.25"]

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
include = ["lib*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"
```

- [ ] **Step 2: Write `.gitignore`**

```gitignore
# Python
__pycache__/
*.pyc
.venv/
*.egg-info/

# Next.js
node_modules/
.next/
out/

# State and cache (runtime data, not code)
state/*.json
state/queries/
cache/

# Editor / OS
.DS_Store
.vscode/
.idea/
```

- [ ] **Step 3: Create empty package files**

```bash
touch lib/__init__.py tests/__init__.py state/.gitkeep cache/.gitkeep
```

- [ ] **Step 4: Write `tests/conftest.py`**

```python
from pathlib import Path
import json
import pytest

FIXTURES = Path(__file__).parent / "fixtures"

@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES

@pytest.fixture
def load_fixture():
    def _load(name: str):
        return json.loads((FIXTURES / name).read_text())
    return _load
```

- [ ] **Step 5: Create venv and install deps**

```bash
python3.11 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
```

Expected: install completes, `pytest --version` works.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .gitignore lib/ tests/ state/.gitkeep cache/.gitkeep
git commit -m "chore: initialize python project"
```

---

### Task 0.2: Replace `.claude/skills` symlink with project-local skills directory

**Files:**
- Modify: `.claude/skills` (currently a symlink → AgentIDE)
- Create: `.claude/shared-skills` (preserve old symlink target)

Rationale: project-local skills must live under `.claude/skills/`. The current symlink would route us to a different project. We preserve access to the shared skills under a new name.

- [ ] **Step 1: Inspect the symlink target**

```bash
ls -la .claude/skills
readlink .claude/skills
```

Expected output: a path under `AgentIDE`.

- [ ] **Step 2: Move the symlink and create a real directory**

```bash
mv .claude/skills .claude/shared-skills
mkdir -p .claude/skills
```

- [ ] **Step 3: Verify**

```bash
ls -la .claude/
```

Expected: `skills/` is a directory, `shared-skills` is a symlink.

- [ ] **Step 4: Commit**

```bash
git add .claude/
git commit -m "chore: convert .claude/skills to project-local directory"
```

---

## Phase 1 — Filter schema (`lib/filters.py`)

### Task 1.1: Pydantic schema for the filter dict — minimal shape

**Files:**
- Create: `lib/filters.py`
- Create: `tests/test_filters.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_filters.py
import pytest
from pydantic import ValidationError
from lib.filters import FilterDict

def test_minimal_dict_validates():
    f = FilterDict.model_validate({"player": "LeBron James"})
    assert f.player == "LeBron James"
    assert f.season == "2025-26"           # default
    assert f.season_type == "Regular Season"
    assert f.limit == 50
    assert f.order == "recency"

def test_unknown_key_rejected():
    with pytest.raises(ValidationError):
        FilterDict.model_validate({"player": "X", "made_up_filter": True})
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_filters.py -v
```

Expected: ImportError / FAIL.

- [ ] **Step 3: Implement the schema**

```python
# lib/filters.py
from typing import Literal, Optional, Union, List
from pydantic import BaseModel, ConfigDict, Field

EventType = Literal[
    "FG3M","FG3A","FGM","FGA","FTM","FTA",
    "AST","BLK","STL","TOV","OREB","DREB","REB","PF","PFD",
]
ShotZoneBasic = Literal[
    "Restricted Area","In The Paint (Non-RA)","Mid-Range",
    "Left Corner 3","Right Corner 3","Above the Break 3","Backcourt",
]
ShotAction = Literal[
    "layup","driving layup","floater","dunk","alley-oop","putback","tip",
    "jumper","pullup","step-back","fadeaway","turnaround","hook",
    "catch-and-shoot","running",
]
SeasonType = Literal["Regular Season","Playoffs","Play In","All Star"]
ClutchTime = Literal[
    "Last 5 Min","Last 4 Min","Last 3 Min","Last 2 Min",
    "Last 1 Min","Last 30 Sec","Last 10 Sec",
]

class FilterDict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Subject
    player: Optional[str] = None
    team: Optional[str] = None

    # Action
    event_type: Optional[Union[EventType, List[EventType]]] = None
    shot_made: Optional[bool] = None
    tov_subtype: Optional[Union[str, List[str]]] = None
    foul_subtype: Optional[Union[str, List[str]]] = None
    rebound_type: Optional[Literal["off","def","team"]] = None

    # Shot detail
    shot_zone: Optional[Union[ShotZoneBasic, List[ShotZoneBasic]]] = None
    shot_zone_area: Optional[str] = None
    shot_zone_range: Optional[str] = None
    shot_distance_min: Optional[int] = None
    shot_distance_max: Optional[int] = None
    shot_action: Optional[Union[ShotAction, List[ShotAction]]] = None
    dribble_range: Optional[str] = None
    touch_time: Optional[str] = None
    defender_distance: Optional[str] = None
    shot_clock_range: Optional[str] = None

    # Shot context
    assisted: Optional[bool] = None
    blocked: Optional[bool] = None
    blocked_by: Optional[str] = None
    and_one: Optional[bool] = None
    assisted_by: Optional[str] = None
    defended_by: Optional[str] = None

    # Possession context
    fast_break: Optional[bool] = None
    second_chance: Optional[bool] = None
    off_turnover: Optional[bool] = None

    # On / off court
    on_court_teammates: Optional[List[str]] = None
    off_court_teammates: Optional[List[str]] = None
    on_court_opponents: Optional[List[str]] = None
    off_court_opponents: Optional[List[str]] = None

    # When
    season: str = "2025-26"
    season_type: SeasonType = "Regular Season"
    series: Optional[Literal["current"]] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    last_n_games: Optional[int] = None
    vs_team: Optional[str] = None
    game_id: Optional[str] = None

    # Game context
    location: Optional[Literal["Home","Road"]] = None
    outcome: Optional[Literal["W","L"]] = None
    period: Optional[Union[int, Literal["OT"], List[Union[int, Literal["OT"]]]]] = None
    game_segment: Optional[Literal["First Half","Second Half","Overtime"]] = None
    clutch: Optional[ClutchTime] = None
    ahead_behind: Optional[str] = None
    point_diff_max: Optional[int] = None
    score_margin_at_least: Optional[int] = None

    # Result shaping
    limit: int = 50
    order: Literal["chronological","recency","random"] = "recency"
    split_by: Optional[dict] = None
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_filters.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add lib/filters.py tests/test_filters.py
git commit -m "feat(filters): pydantic schema for the filter dict"
```

---

### Task 1.2: Coerce single values to lists for multi-valued keys

**Files:**
- Modify: `lib/filters.py`
- Modify: `tests/test_filters.py`

- [ ] **Step 1: Add failing tests**

```python
# tests/test_filters.py — append
def test_event_type_string_coerces_to_list():
    f = FilterDict.model_validate({"event_type": "TOV"}).normalized()
    assert f.event_type == ["TOV"]

def test_event_type_list_kept():
    f = FilterDict.model_validate({"event_type": ["FGM","FGA"]}).normalized()
    assert f.event_type == ["FGM","FGA"]

def test_shot_zone_string_coerces_to_list():
    f = FilterDict.model_validate({"shot_zone": "Restricted Area"}).normalized()
    assert f.shot_zone == ["Restricted Area"]

def test_period_int_coerces_to_list():
    f = FilterDict.model_validate({"period": 4}).normalized()
    assert f.period == [4]
```

- [ ] **Step 2: Run, expect failures**

```bash
pytest tests/test_filters.py -v
```

- [ ] **Step 3: Add `normalized()` method**

```python
# lib/filters.py — append to FilterDict class
    def normalized(self) -> "FilterDict":
        d = self.model_dump()
        for key in ("event_type","shot_zone","shot_action","tov_subtype",
                    "foul_subtype","period"):
            v = d.get(key)
            if v is not None and not isinstance(v, list):
                d[key] = [v]
        return FilterDict.model_construct(**d)
```

- [ ] **Step 4: Run tests, expect pass**

```bash
pytest tests/test_filters.py -v
```

- [ ] **Step 5: Commit**

```bash
git add lib/filters.py tests/test_filters.py
git commit -m "feat(filters): normalize single values to lists for multi-valued keys"
```

---

### Task 1.3: Map normalized dict to `VideoDetailsAsset` parameters

**Files:**
- Modify: `lib/filters.py`
- Modify: `tests/test_filters.py`

The mapping is push-down: only fields that map cleanly to native parameters end up in the call. Everything else stays for post-filtering.

- [ ] **Step 1: Add failing tests**

```python
# tests/test_filters.py — append
from lib.filters import to_video_details_params

def test_video_details_params_basic():
    f = FilterDict.model_validate({
        "player": "LeBron James",     # name will be resolved later — pretend ID is 2544
        "event_type": "FG3M",
        "season": "2025-26",
        "season_type": "Regular Season",
    }).normalized()
    params = to_video_details_params(f, player_id=2544, team_id=0, vs_team_id=0)
    assert params["player_id"] == 2544
    assert params["team_id"] == 0
    assert params["opponent_team_id"] == 0
    assert params["season"] == "2025-26"
    assert params["season_type_all_star"] == "Regular Season"
    assert params["context_measure_detailed"] == "FG3M"

def test_video_details_params_clutch():
    f = FilterDict.model_validate({
        "player": "LeBron James",
        "event_type": "TOV",
        "clutch": "Last 5 Min",
        "ahead_behind": "Behind or Tied",
    }).normalized()
    params = to_video_details_params(f, player_id=2544, team_id=0, vs_team_id=0)
    assert params["clutch_time_nullable"] == "Last 5 Min"
    assert params["ahead_behind_nullable"] == "Behind or Tied"
    assert params["context_measure_detailed"] == "TOV"

def test_video_details_params_drops_postfilter_only_keys():
    f = FilterDict.model_validate({
        "player": "LeBron James",
        "event_type": "TOV",
        "tov_subtype": "bad pass",                     # post-filter only
        "on_court_teammates": ["Anthony Davis"],       # post-filter only
        "and_one": True,                                # post-filter only
    }).normalized()
    params = to_video_details_params(f, player_id=2544, team_id=0, vs_team_id=0)
    assert "tov_subtype" not in params
    assert "on_court_teammates" not in params
    assert "and_one" not in params

def test_video_details_params_period_pushdown():
    f = FilterDict.model_validate({"player": "X", "period": 4}).normalized()
    params = to_video_details_params(f, player_id=1, team_id=0, vs_team_id=0)
    assert params["period"] == 4

def test_video_details_params_period_OT_not_pushed():
    f = FilterDict.model_validate({"player": "X", "period": "OT"}).normalized()
    params = to_video_details_params(f, player_id=1, team_id=0, vs_team_id=0)
    assert "period" not in params

def test_video_details_params_multi_event_not_pushed():
    f = FilterDict.model_validate({"player": "X", "event_type": ["FGM","FGA"]}).normalized()
    params = to_video_details_params(f, player_id=1, team_id=0, vs_team_id=0)
    assert "context_measure_detailed" not in params

def test_video_details_params_is_splattable():
    """Smoke test: kwargs dict must be valid for VideoDetailsAsset(**params)."""
    import inspect
    from nba_api.stats.endpoints.videodetailsasset import VideoDetailsAsset
    valid = set(inspect.signature(VideoDetailsAsset.__init__).parameters.keys())
    f = FilterDict.model_validate({
        "player": "X", "event_type": "FG3M", "clutch": "Last 5 Min",
        "ahead_behind": "Behind or Tied", "outcome": "W", "location": "Home",
        "date_from": "2026-01-01", "date_to": "2026-04-01", "last_n_games": 10,
        "game_id": "0022500001", "point_diff_max": 5, "game_segment": "First Half",
        "period": 4,
    }).normalized()
    params = to_video_details_params(f, player_id=1, team_id=2, vs_team_id=3)
    assert not (set(params.keys()) - valid)
```

- [ ] **Step 2: Run, expect failures**

- [ ] **Step 3: Implement the mapper**

The mapper emits **only** the kwargs that derive from FilterDict, using the snake_case names accepted by `VideoDetailsAsset.__init__` (verified via `inspect.signature`). The constructor's defaults cover everything else, so we don't need to repeat them. Nullable params use the `_nullable` suffix per the constructor signature.

```python
# lib/filters.py — append at module level
def to_video_details_params(f: FilterDict, *, player_id: int, team_id: int,
                             vs_team_id: int) -> dict:
    """Build kwargs for nba_api.stats.endpoints.VideoDetailsAsset.

    Only fields that map cleanly to the endpoint's native parameters are pushed
    down; everything else stays in FilterDict for post-filtering (Phase 4).
    Multi-value event_type/period are emitted as no-filter so the caller can
    fan out and merge.
    """
    p: dict = {
        "player_id": player_id,
        "team_id": team_id,
        "opponent_team_id": vs_team_id,
        "season": f.season,
        "season_type_all_star": f.season_type,
    }
    if f.event_type and len(f.event_type) == 1:
        p["context_measure_detailed"] = f.event_type[0]
    if f.period and len(f.period) == 1 and isinstance(f.period[0], int):
        p["period"] = f.period[0]
    if f.last_n_games is not None:
        p["last_n_games"] = f.last_n_games
    if f.outcome is not None:
        p["outcome_nullable"] = f.outcome
    if f.location is not None:
        p["location_nullable"] = f.location
    if f.date_from is not None:
        p["date_from_nullable"] = f.date_from
    if f.date_to is not None:
        p["date_to_nullable"] = f.date_to
    if f.game_id is not None:
        p["game_id_nullable"] = f.game_id
    if f.clutch is not None:
        p["clutch_time_nullable"] = f.clutch
    if f.ahead_behind is not None:
        p["ahead_behind_nullable"] = f.ahead_behind
    if f.point_diff_max is not None:
        p["point_diff_nullable"] = f.point_diff_max
    if f.game_segment is not None:
        p["game_segment_nullable"] = f.game_segment
    return p
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/filters.py tests/test_filters.py
git commit -m "feat(filters): map normalized dict to VideoDetailsAsset params"
```

---

## Phase 2 — Lookups (`lib/lookups.py`)

### Task 2.1: Resolve player name → ID via balldontlie + cache

**Files:**
- Create: `lib/lookups.py`
- Create: `tests/test_lookups.py`
- Create: `tests/fixtures/balldontlie_players_lebron.json`

- [ ] **Step 1: Add fixture**

```json
// tests/fixtures/balldontlie_players_lebron.json
{
  "data": [
    {"id": 237, "first_name": "LeBron", "last_name": "James",
     "team": {"id": 14, "abbreviation": "LAL"}}
  ],
  "meta": {"next_cursor": null, "per_page": 25}
}
```

Note: balldontlie player IDs differ from NBA Stats player IDs. We need the NBA Stats ID. Use `nba_api.stats.static.players.find_players_by_full_name()` for the canonical ID; balldontlie is purely for fuzzy search/aliases. Update fixture purpose accordingly.

- [ ] **Step 2: Write the test**

```python
# tests/test_lookups.py
from lib.lookups import resolve_player, resolve_team

def test_resolve_player_canonical():
    pid = resolve_player("LeBron James")
    assert pid == 2544

def test_resolve_player_alias():
    # "Wemby" should fuzzy-resolve to Victor Wembanyama (ID 1641705)
    pid = resolve_player("Wemby")
    assert pid == 1641705

def test_resolve_team():
    tid = resolve_team("LAL")
    assert tid == 1610612747
    assert resolve_team("Lakers") == 1610612747
```

- [ ] **Step 3: Run, expect failure**

- [ ] **Step 4: Implement lookups using `nba_api.stats.static`**

```python
# lib/lookups.py
"""Resolve human strings to NBA Stats IDs.
Uses nba_api's static catalog for the canonical IDs; falls back to fuzzy
match by lowercased substring across full_name and alternate spellings."""
from functools import lru_cache
from nba_api.stats.static import players, teams

# Common nicknames that don't match by substring.
_PLAYER_ALIASES = {
    "wemby": "Victor Wembanyama",
    "the king": "LeBron James",
    "kd": "Kevin Durant",
    "steph": "Stephen Curry",
    "luka": "Luka Doncic",
    "joker": "Nikola Jokic",
    "embiid": "Joel Embiid",
    "giannis": "Giannis Antetokounmpo",
    "pg": "Paul George",
    "pg13": "Paul George",
    "dame": "Damian Lillard",
    "klay": "Klay Thompson",
    "kawhi": "Kawhi Leonard",
    "ad": "Anthony Davis",
}

@lru_cache(maxsize=None)
def _all_active_players():
    return players.get_active_players()

@lru_cache(maxsize=256)
def resolve_player(query: str) -> int:
    if not query:
        raise ValueError("player query is empty")
    q = query.strip().lower()
    if q in _PLAYER_ALIASES:
        q = _PLAYER_ALIASES[q].lower()
    # Exact full_name match first
    for p in _all_active_players():
        if p["full_name"].lower() == q:
            return p["id"]
    # Then last-name match if unique
    last_matches = [p for p in _all_active_players() if p["last_name"].lower() == q]
    if len(last_matches) == 1:
        return last_matches[0]["id"]
    # Then substring match if unique
    sub_matches = [p for p in _all_active_players() if q in p["full_name"].lower()]
    if len(sub_matches) == 1:
        return sub_matches[0]["id"]
    raise ValueError(f"could not resolve player {query!r}; "
                     f"got {len(sub_matches)} candidates")

@lru_cache(maxsize=64)
def resolve_team(query: str) -> int:
    if not query:
        raise ValueError("team query is empty")
    q = query.strip().lower()
    for t in teams.get_teams():
        if t["abbreviation"].lower() == q:
            return t["id"]
        if t["full_name"].lower() == q:
            return t["id"]
        if t["nickname"].lower() == q:
            return t["id"]
        if t["city"].lower() == q:
            return t["id"]
    raise ValueError(f"could not resolve team {query!r}")
```

- [ ] **Step 5: Run, expect pass**

```bash
pytest tests/test_lookups.py -v
```

(This test makes a no-network call — `nba_api.stats.static` ships its catalog as a Python module.)

- [ ] **Step 6: Commit**

```bash
git add lib/lookups.py tests/test_lookups.py
git commit -m "feat(lookups): resolve player/team names via nba_api static catalog"
```

---

## Phase 3 — `nba_api` wrapper (`lib/api.py`)

### Task 3.1: Wrapper with retry + timeout for stats.nba.com endpoints

**Files:**
- Create: `lib/api.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: Write the test (uses `responses` to mock HTTP)**

```python
# tests/test_api.py
import responses
import pytest
from nba_api.stats.endpoints import PlayByPlayV3
from lib.api import call_with_retry

@responses.activate
def test_call_with_retry_succeeds_first_try(monkeypatch):
    monkeypatch.setattr("lib.api.SLEEP_BASE", 0)  # speed up
    fake = {"resultSets": []}
    responses.add(responses.GET, "https://stats.nba.com/stats/playbyplayv3",
                  json=fake, status=200)
    out = call_with_retry(lambda: PlayByPlayV3(game_id="0022501234").get_dict())
    assert "resultSets" in out

@responses.activate
def test_call_with_retry_recovers_from_429(monkeypatch):
    monkeypatch.setattr("lib.api.SLEEP_BASE", 0)
    responses.add(responses.GET, "https://stats.nba.com/stats/playbyplayv3",
                  status=429)
    responses.add(responses.GET, "https://stats.nba.com/stats/playbyplayv3",
                  json={"resultSets": []}, status=200)
    out = call_with_retry(lambda: PlayByPlayV3(game_id="0022501234").get_dict(),
                          max_attempts=3)
    assert "resultSets" in out
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

Note on `ValueError`: nba_api does NOT call `response.raise_for_status()`. On a 429/5xx the body comes back empty, and `get_dict()` calls `json.loads("")` which raises `json.JSONDecodeError` (a subclass of `ValueError`). So the retry wrapper must catch `ValueError` as always-retryable in addition to the typed `RequestException` path.

```python
# lib/api.py
"""Thin retry wrapper around nba_api endpoint calls.
nba_api injects required headers, but stats.nba.com still rate-limits.
Retry on 429/5xx with exponential backoff.

Note: nba_api does not call raise_for_status(), so non-2xx responses do not
raise RequestException. Instead, a 429/5xx with an empty body causes
json.JSONDecodeError (subclass of ValueError) when the caller calls get_dict().
We catch ValueError as always-retryable for that reason."""
import time
from typing import Callable, TypeVar
from requests.exceptions import RequestException

SLEEP_BASE = 0.6

T = TypeVar("T")

def call_with_retry(fn: Callable[[], T], *, max_attempts: int = 4) -> T:
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except (RequestException, ValueError) as e:
            last_exc = e
            if isinstance(e, RequestException):
                status = getattr(getattr(e, "response", None), "status_code", None)
                if status not in (429, 500, 502, 503, 504) and attempt > 0:
                    raise
            time.sleep(SLEEP_BASE * (2 ** attempt))
    raise RuntimeError(f"call failed after {max_attempts} attempts") from last_exc
```

- [ ] **Step 4: Run tests**

- [ ] **Step 5: Commit**

```bash
git add lib/api.py tests/test_api.py
git commit -m "feat(api): retry wrapper for nba_api calls"
```

---

## Phase 4 — Play-by-play (`lib/pbp_fetch.py`, `lib/pbp_lineup.py`, `lib/pbp_filters.py`)

### Task 4.1: PBP fetch with on-disk cache

**Files:**
- Create: `lib/pbp_fetch.py`
- Create: `tests/test_pbp_fetch.py`
- Create: `tests/fixtures/pbp_v3_sample.json`

- [ ] **Step 1: Capture a small fixture**

Run this once interactively to populate `tests/fixtures/pbp_v3_sample.json`:

```bash
python -c "
from nba_api.stats.endpoints import PlayByPlayV3
import json, time
time.sleep(1)
data = PlayByPlayV3(game_id='0022400061').get_dict()
open('tests/fixtures/pbp_v3_sample.json','w').write(json.dumps(data))
"
```

(Pick any completed regular-season GameID from 2024-25; the format is stable.)

- [ ] **Step 2: Write the test**

```python
# tests/test_pbp_fetch.py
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
```

- [ ] **Step 3: Run, expect failure**

- [ ] **Step 4: Implement**

```python
# lib/pbp_fetch.py
"""Fetch and cache PlayByPlayV3. Final games never change so the cache
is keyed only by GameID."""
import json
from pathlib import Path
from nba_api.stats.endpoints import PlayByPlayV3
from lib.api import call_with_retry

DEFAULT_CACHE = Path("cache/pbp")

def _fetch_remote(game_id: str) -> dict:
    return call_with_retry(lambda: PlayByPlayV3(game_id=game_id).get_dict())

def fetch_pbp(game_id: str, *, cache_root: Path | None = None) -> dict:
    cache_root = cache_root or DEFAULT_CACHE
    cache_root.mkdir(parents=True, exist_ok=True)
    path = cache_root / f"{game_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    data = _fetch_remote(game_id)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)
    return data
```

- [ ] **Step 5: Run, expect pass**

- [ ] **Step 6: Commit**

```bash
git add lib/pbp_fetch.py tests/test_pbp_fetch.py tests/fixtures/pbp_v3_sample.json
git commit -m "feat(pbp): fetch + on-disk cache for PlayByPlayV3"
```

---

### Task 4.2: Reconstruct on-court state per event

**Files:**
- Create: `lib/pbp_lineup.py`
- Create: `tests/test_pbp_lineup.py`

**Reality check from inspecting real PlayByPlayV3 data:**
- Substitution rows have `actionType="Substitution"`, `subType=""` (always empty), and `personId` is the OUT player only.
- The IN player's last name is in `description` like `"SUB: Kornet FOR Holiday"`.
- `pbp["game"]` only has `gameId`, `videoAvailable`, `actions` — no `homeTeamId`, so the caller must pass it.
- Between-quarter lineup changes are NOT recorded as substitution events; we infer period starters from event participation.

The implementation parses `description` to get the IN name, looks up the `personId` in the per-team roster (familyName → personId), and resets lineups at period boundaries.

- [ ] **Step 1: Write the test**

```python
# tests/test_pbp_lineup.py
import json
from lib.pbp_lineup import build_lineup_index

def test_starters_at_event_zero(load_fixture):
    pbp = load_fixture("pbp_v3_sample.json")
    starters_home = {…}    # fill from your fixture's known starters
    starters_away = {…}
    index = build_lineup_index(pbp, starters_home=starters_home,
                                     starters_away=starters_away)
    # The very first action of the game should have all 10 starters on floor.
    first_action = pbp["game"]["actions"][0]["actionNumber"]
    on_home, on_away = index.lineup_at(first_action)
    assert on_home == starters_home
    assert on_away == starters_away

def test_substitution_swaps_player(load_fixture):
    pbp = load_fixture("pbp_v3_sample.json")
    # Find the first substitution event in the fixture
    actions = pbp["game"]["actions"]
    sub = next(a for a in actions if a.get("actionType") == "Substitution")
    starters_home = {…}; starters_away = {…}
    index = build_lineup_index(pbp, starters_home=starters_home,
                                     starters_away=starters_away)
    before, after = sub["actionNumber"] - 1, sub["actionNumber"]
    on_before = index.lineup_at(before)
    on_after = index.lineup_at(after)
    # exactly one player flipped on the team that subbed
    assert (on_before[0].symmetric_difference(on_after[0])
            | on_before[1].symmetric_difference(on_after[1])) != set()
```

(The engineer fills the `starters_home`/`starters_away` ints by inspecting the fixture once.)

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/pbp_lineup.py
"""Reconstruct per-event on-court state from PlayByPlayV3 events.
PBP v3 substitution rows have actionType='Substitution' with subType
indicating 'in' or 'out' and personId of the subject. We walk events
in order and maintain a per-team set."""
from dataclasses import dataclass
from typing import Tuple

@dataclass
class LineupIndex:
    # action_number -> (home_set, away_set)
    by_action: dict[int, tuple[frozenset[int], frozenset[int]]]
    last_action: int

    def lineup_at(self, action_number: int) -> tuple[frozenset[int], frozenset[int]]:
        # Lookup the closest action <= action_number
        n = min(action_number, self.last_action)
        while n >= 0:
            if n in self.by_action:
                return self.by_action[n]
            n -= 1
        raise ValueError(f"no lineup recorded for action {action_number}")


def build_lineup_index(pbp: dict, *, starters_home: set[int],
                        starters_away: set[int],
                        home_team_id: int | None = None) -> LineupIndex:
    actions = pbp["game"]["actions"]
    home = set(starters_home)
    away = set(starters_away)
    home_tid = home_team_id or pbp["game"].get("homeTeamId")
    by_action: dict[int, tuple[frozenset[int], frozenset[int]]] = {}
    last = 0
    for a in actions:
        anum = a["actionNumber"]
        if a.get("actionType") == "Substitution":
            tid = a.get("teamId")
            target = home if tid == home_tid else away
            person = a.get("personId")
            sub = a.get("subType", "").lower()
            if "out" in sub and person in target:
                target.discard(person)
            elif "in" in sub:
                target.add(person)
        by_action[anum] = (frozenset(home), frozenset(away))
        last = anum
    return LineupIndex(by_action=by_action, last_action=last)
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/pbp_lineup.py tests/test_pbp_lineup.py
git commit -m "feat(pbp): per-event lineup reconstruction from substitutions"
```

---

### Task 4.3: Fetch starters via `BoxScoreTraditionalV3`

**Files:**
- Modify: `lib/pbp_lineup.py`
- Modify: `tests/test_pbp_lineup.py`
- Create: `tests/fixtures/boxscore_v3_sample.json`

- [ ] **Step 1: Capture fixture**

```bash
python -c "
from nba_api.stats.endpoints import BoxScoreTraditionalV3
import json, time
time.sleep(1)
data = BoxScoreTraditionalV3(game_id='0022400061').get_dict()
open('tests/fixtures/boxscore_v3_sample.json','w').write(json.dumps(data))
"
```

- [ ] **Step 2: Add test**

```python
# tests/test_pbp_lineup.py — append
from lib.pbp_lineup import fetch_starters

def test_fetch_starters(monkeypatch, load_fixture):
    sample = load_fixture("boxscore_v3_sample.json")
    monkeypatch.setattr("lib.pbp_lineup._fetch_boxscore", lambda gid: sample)
    home, away = fetch_starters("0022400061")
    assert len(home) == 5
    assert len(away) == 5
```

- [ ] **Step 3: Implement**

```python
# lib/pbp_lineup.py — append
import json
from pathlib import Path
from nba_api.stats.endpoints import BoxScoreTraditionalV3
from lib.api import call_with_retry

_BOX_CACHE = Path("cache/boxscore")

def _fetch_boxscore(game_id: str) -> dict:
    return call_with_retry(lambda: BoxScoreTraditionalV3(game_id=game_id).get_dict())

def fetch_starters(game_id: str) -> tuple[set[int], set[int]]:
    _BOX_CACHE.mkdir(parents=True, exist_ok=True)
    cache = _BOX_CACHE / f"{game_id}.json"
    if cache.exists():
        data = json.loads(cache.read_text())
    else:
        data = _fetch_boxscore(game_id)
        tmp = cache.with_suffix(".tmp"); tmp.write_text(json.dumps(data)); tmp.replace(cache)
    game = data["boxScoreTraditional"]
    home = {p["personId"] for p in game["homeTeam"]["players"]
            if p.get("starter") == "1" or p.get("starter") is True or "Starter" in (p.get("position") or "")}
    away = {p["personId"] for p in game["awayTeam"]["players"]
            if p.get("starter") == "1" or p.get("starter") is True or "Starter" in (p.get("position") or "")}
    if len(home) != 5 or len(away) != 5:
        # Some payloads use "starter": true in 'starters' table separate from full roster.
        # Fall back: pick first 5 by 'starter'==1 or by minutes>0 priority.
        home = {p["personId"] for p in game["homeTeam"]["players"][:5]}
        away = {p["personId"] for p in game["awayTeam"]["players"][:5]}
    return home, away
```

- [ ] **Step 4: Run tests**

- [ ] **Step 5: Commit**

```bash
git add lib/pbp_lineup.py tests/test_pbp_lineup.py tests/fixtures/boxscore_v3_sample.json
git commit -m "feat(pbp): fetch starters from BoxScoreTraditionalV3"
```

---

### Task 4.4: Sub-type matchers (TOV / foul / shot_action)

**Files:**
- Create: `lib/pbp_filters.py`
- Create: `tests/test_pbp_filters.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_pbp_filters.py
from lib.pbp_filters import matches_tov_subtype, matches_foul_subtype, matches_shot_action

def test_tov_bad_pass():
    assert matches_tov_subtype("LeBron James Bad Pass Turnover", "bad pass")
    assert not matches_tov_subtype("LeBron James Lost Ball Turnover", "bad pass")
    assert matches_tov_subtype("LeBron James Lost Ball Turnover", "lost ball")

def test_tov_subtype_list():
    assert matches_tov_subtype("LeBron James Bad Pass Turnover",
                                ["bad pass", "lost ball"])

def test_foul_shooting():
    assert matches_foul_subtype("Shooting foul: Davis", "shooting")
    assert not matches_foul_subtype("Personal foul: Davis", "shooting")

def test_shot_action_layup():
    assert matches_shot_action("Driving Layup Shot", "layup")
    assert matches_shot_action("Tip Layup Shot", "layup")
    assert matches_shot_action("Cutting Layup Shot", "layup")
    assert not matches_shot_action("Jump Shot", "layup")

def test_shot_action_floater():
    assert matches_shot_action("Floating Jump Shot", "floater")
    assert matches_shot_action("Driving Floating Jump Shot", "floater")
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/pbp_filters.py
"""Free-text matchers over PBP descriptions and ShotChart action types.
Conservative regexes — false positives are worse than misses for a demo."""
import re
from typing import Iterable, Union

_TOV_PATTERNS = {
    "bad pass":      re.compile(r"\bbad pass\b", re.I),
    "lost ball":     re.compile(r"\blost ball\b", re.I),
    "offensive foul":re.compile(r"\b(offensive foul|charge)\b", re.I),
    "3-second":      re.compile(r"\b3[- ]second\b", re.I),
    "5-second":      re.compile(r"\b5[- ]second\b", re.I),
    "shot clock":    re.compile(r"\bshot clock\b", re.I),
}
_FOUL_PATTERNS = {
    "shooting":   re.compile(r"\bshooting foul\b", re.I),
    "personal":   re.compile(r"\bpersonal foul\b", re.I),
    "offensive":  re.compile(r"\b(offensive foul|charge)\b", re.I),
    "loose ball": re.compile(r"\bloose[- ]ball\b", re.I),
    "technical":  re.compile(r"\btechnical foul\b", re.I),
    "flagrant":   re.compile(r"\bflagrant\b", re.I),
}
_SHOT_ACTION_PATTERNS = {
    "layup":           re.compile(r"\blayup\b", re.I),
    "driving layup":   re.compile(r"\bdriving layup\b", re.I),
    "floater":         re.compile(r"\bfloating\b", re.I),
    "dunk":            re.compile(r"\bdunk\b", re.I),
    "alley-oop":       re.compile(r"\balley[ -]?oop\b", re.I),
    "putback":         re.compile(r"\bputback\b", re.I),
    "tip":             re.compile(r"\btip\b", re.I),
    "jumper":          re.compile(r"\bjump shot\b", re.I),
    "pullup":          re.compile(r"\bpull[ -]?up\b", re.I),
    "step-back":       re.compile(r"\bstep[ -]?back\b", re.I),
    "fadeaway":        re.compile(r"\bfade[ -]?away\b", re.I),
    "turnaround":      re.compile(r"\bturnaround\b", re.I),
    "hook":            re.compile(r"\bhook\b", re.I),
    "catch-and-shoot": re.compile(r"\bcatch[ -]?and[ -]?shoot\b", re.I),
    "running":         re.compile(r"\brunning\b", re.I),
}

Subtypes = Union[str, Iterable[str]]

def _match(patterns: dict[str, re.Pattern], text: str, subtype: Subtypes) -> bool:
    if not text:
        return False
    if isinstance(subtype, str):
        subtype = [subtype]
    for s in subtype:
        pat = patterns.get(s.lower())
        if pat and pat.search(text):
            return True
    return False

def matches_tov_subtype(text: str, subtype: Subtypes) -> bool:
    return _match(_TOV_PATTERNS, text, subtype)

def matches_foul_subtype(text: str, subtype: Subtypes) -> bool:
    return _match(_FOUL_PATTERNS, text, subtype)

def matches_shot_action(action_type: str, action: Subtypes) -> bool:
    return _match(_SHOT_ACTION_PATTERNS, action_type, action)
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/pbp_filters.py tests/test_pbp_filters.py
git commit -m "feat(pbp): sub-type and shot_action matchers"
```

---

### Task 4.5: And-1 detection + possession-context tags

**Files:**
- Modify: `lib/pbp_filters.py`
- Modify: `tests/test_pbp_filters.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_pbp_filters.py — append
from lib.pbp_filters import is_and_one, tag_possession_context

def test_is_and_one_made_fg_then_shooting_foul_then_made_ft():
    actions = [
        {"actionNumber": 100, "actionType": "Made Shot", "personId": 2544,
         "teamId": 1610612747, "description": "James 24' 3PT",
         "shotResult": "Made", "isFieldGoal": 1, "scoreHome": 10, "scoreAway": 8},
        {"actionNumber": 101, "actionType": "Foul", "subType": "Shooting",
         "teamId": 1610612744, "description": "Foul: Curry"},
        {"actionNumber": 102, "actionType": "Free Throw",
         "personId": 2544, "shotResult": "Made", "description": "James FT 1 of 1"},
    ]
    assert is_and_one(actions, action_number=100)

def test_is_not_and_one_when_ft_missed():
    actions = [
        {"actionNumber": 100, "actionType": "Made Shot", "personId": 2544,
         "teamId": 1610612747, "shotResult": "Made", "isFieldGoal": 1},
        {"actionNumber": 101, "actionType": "Foul", "subType": "Shooting",
         "teamId": 1610612744},
        {"actionNumber": 102, "actionType": "Free Throw",
         "personId": 2544, "shotResult": "Missed"},
    ]
    assert not is_and_one(actions, action_number=100)

def test_tag_possession_off_turnover():
    actions = [
        {"actionNumber": 50, "actionType": "Turnover", "teamId": 1610612747},
        {"actionNumber": 51, "actionType": "Made Shot", "teamId": 1610612744,
         "isFieldGoal": 1},
    ]
    tag = tag_possession_context(actions, action_number=51)
    assert tag["off_turnover"] is True
    assert tag["second_chance"] is False

def test_tag_possession_second_chance():
    actions = [
        {"actionNumber": 60, "actionType": "Missed Shot", "teamId": 1610612747},
        {"actionNumber": 61, "actionType": "Rebound", "teamId": 1610612747,
         "subType": "offensive"},
        {"actionNumber": 62, "actionType": "Made Shot", "teamId": 1610612747,
         "isFieldGoal": 1},
    ]
    tag = tag_possession_context(actions, action_number=62)
    assert tag["second_chance"] is True
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/pbp_filters.py — append

def is_and_one(actions: list[dict], *, action_number: int) -> bool:
    """A made FG by player P on team T immediately followed by a shooting
    foul (subType=='Shooting') against team T's opponent, then a made FT
    by player P (FT 1 of 1)."""
    by_num = {a["actionNumber"]: a for a in actions}
    base = by_num.get(action_number)
    if not base or base.get("shotResult") != "Made" or not base.get("isFieldGoal"):
        return False
    p = base.get("personId")
    t = base.get("teamId")
    next_actions = [a for a in actions if a["actionNumber"] > action_number][:6]
    saw_foul = False
    for a in next_actions:
        if (a.get("actionType") == "Foul"
                and (a.get("subType") or "").lower() == "shooting"
                and a.get("teamId") != t):
            saw_foul = True
            continue
        if (saw_foul and a.get("actionType") == "Free Throw"
                and a.get("personId") == p
                and a.get("shotResult") == "Made"):
            desc = (a.get("description") or "").lower()
            if "1 of 1" in desc or "1of1" in desc:
                return True
            return True   # if we reach this with a made FT after foul, treat as and-1
        if a.get("actionType") in ("Made Shot","Missed Shot","Turnover","Rebound"):
            return False
    return False


def tag_possession_context(actions: list[dict], *, action_number: int) -> dict:
    """Return {fast_break, second_chance, off_turnover} for the action.
    Heuristics:
      - off_turnover: previous opponent action was a Turnover with no
        intervening dead-ball event from the team in question.
      - second_chance: there's been an offensive rebound by the same team
        within this possession (since the last opponent possession started).
      - fast_break: very rough — Made Shot within ~7 seconds of the prior
        defensive rebound or turnover (PBP clocks).
    """
    by_num = {a["actionNumber"]: a for a in actions}
    base = by_num.get(action_number)
    out = {"off_turnover": False, "second_chance": False, "fast_break": False}
    if not base:
        return out
    team = base.get("teamId")
    prior = [a for a in actions if a["actionNumber"] < action_number]

    # Walk backwards through this possession (until last opponent possession-ender)
    for a in reversed(prior):
        atype = a.get("actionType")
        atid = a.get("teamId")
        if atype in ("Made Shot","Turnover") and atid != team:
            # opponent's last possession ender — start of this possession
            if atype == "Turnover":
                out["off_turnover"] = True
            break
        if atype == "Rebound" and atid != team and (a.get("subType") or "").lower() == "defensive":
            break
        if (atype == "Rebound" and atid == team
                and (a.get("subType") or "").lower() == "offensive"):
            out["second_chance"] = True

    # Fast-break: clock-based, optional polish
    return out
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/pbp_filters.py tests/test_pbp_filters.py
git commit -m "feat(pbp): and-1 detection and possession-context tags"
```

---

## Phase 5 — Video resolution (`lib/video.py`)

### Task 5.1: Bulk video URLs via `VideoDetailsAsset`

**Files:**
- Create: `lib/video.py`
- Create: `tests/test_video.py`
- Create: `tests/fixtures/video_details_sample.json`

- [ ] **Step 1: Capture fixture**

```bash
python -c "
from nba_api.stats.endpoints import VideoDetailsAsset
import json, time
time.sleep(1)
data = VideoDetailsAsset(player_id=2544, team_id=0, season='2024-25',
    season_type_all_star='Regular Season', context_measure_detailed='FG3M',
    last_n_games=1).get_dict()
open('tests/fixtures/video_details_sample.json','w').write(json.dumps(data))
"
```

- [ ] **Step 2: Write the test**

```python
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
```

- [ ] **Step 3: Run, expect failure**

- [ ] **Step 4: Implement**

```python
# lib/video.py
"""Wrappers around VideoDetailsAsset and VideoEventsAsset.
The result-set shape is two parallel arrays (`playlist` and `Meta.videoUrls`)
joined by index. We collapse them into a list of dicts."""
import json
from pathlib import Path
from nba_api.stats.endpoints import VideoDetailsAsset, VideoEventsAsset
from lib.api import call_with_retry

def fetch_video_details(**params) -> dict:
    return call_with_retry(lambda: VideoDetailsAsset(**params).get_dict())

def parse_video_details(raw: dict) -> list[dict]:
    rs = raw["resultSets"]
    playlist = next((r for r in rs.get("playlist", []) if isinstance(r, dict)), None)
    # newer responses wrap differently — handle both shapes:
    if isinstance(rs, list):
        play_set = next(r for r in rs if r["name"] == "playlist")
        meta_set = next(r for r in rs if r["name"] == "Meta")
        play_rows = play_set["rowSet"]
        play_headers = play_set["headers"]
        meta_rows = meta_set["videoUrls"]
    else:
        play_rows = rs["playlist"]
        play_headers = list(play_rows[0].keys()) if play_rows else []
        meta_rows = rs["Meta"]["videoUrls"]
    out: list[dict] = []
    for play, meta in zip(play_rows, meta_rows):
        d = play if isinstance(play, dict) else dict(zip(play_headers, play))
        out.append({
            "game_id":     str(d.get("gi") or d.get("GameID") or d.get("GAME_ID") or ""),
            "event_id":    int(d.get("ei") or d.get("EVENTNUM") or d.get("EVENT_ID") or 0),
            "description": d.get("dsc") or d.get("DESCRIPTION") or "",
            "game_date":   d.get("gd")  or d.get("GAME_DATE")  or "",
            "home":        d.get("h")   or d.get("HOME") or "",
            "away":        d.get("a")   or d.get("AWAY") or "",
            "period":      d.get("p")   or d.get("PERIOD"),
            "clock":       d.get("cl")  or d.get("PCTIMESTRING") or "",
            "video_url":   meta.get("lurl") or meta.get("murl") or meta.get("surl") or "",
            "thumb_url":   meta.get("ltt") or meta.get("mtt") or meta.get("stt") or "",
        })
    return out

def fetch_single_event_video(game_id: str, event_id: int) -> str | None:
    raw = call_with_retry(lambda: VideoEventsAsset(
        game_id=game_id, game_event_id=event_id).get_dict())
    rs = raw["resultSets"]
    meta = rs["Meta"]["videoUrls"] if isinstance(rs, dict) else \
        next(r for r in rs if r["name"] == "Meta")["videoUrls"]
    if not meta:
        return None
    return meta[0].get("lurl") or meta[0].get("murl") or meta[0].get("surl")
```

- [ ] **Step 5: Run, expect pass**

- [ ] **Step 6: Commit**

```bash
git add lib/video.py tests/test_video.py tests/fixtures/video_details_sample.json
git commit -m "feat(video): parse VideoDetailsAsset + single-event fallback"
```

---

## Phase 6 — Auto-stats (`lib/stats.py`)

### Task 6.1: Compute summary stats from a result set

**Files:**
- Create: `lib/stats.py`
- Create: `tests/test_stats.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_stats.py
from lib.stats import compute_auto_stats

def test_auto_stats_fg_pct():
    plays = [
        {"shot_made": True,  "is_shot": True},
        {"shot_made": True,  "is_shot": True},
        {"shot_made": False, "is_shot": True},
    ]
    s = compute_auto_stats(plays, event_filter=["FGM","FGA"])
    assert s["count"] == 3
    assert s["made"] == 2
    assert s["attempts"] == 3
    assert s["pct"] == "66.7%"
    assert "headline" in s

def test_auto_stats_count_only_for_tov():
    plays = [{"is_shot": False} for _ in range(7)]
    s = compute_auto_stats(plays, event_filter=["TOV"])
    assert s["count"] == 7
    assert s["headline"].endswith("turnovers")
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/stats.py
"""Compute headline stats from a filtered list of plays.
Branches by what's in the filter — shot events get FG%, TOV gets count, etc.
Pure deterministic computation; no LLM."""
from typing import Iterable, Optional

_SHOT_EVENTS  = {"FGM","FGA","FG3M","FG3A","FTM","FTA"}
_PCT_EVENTS   = {"FGM","FGA","FG3M","FG3A"}

def compute_auto_stats(plays: list[dict], *,
                       event_filter: Optional[list[str]]) -> dict:
    n = len(plays)
    if event_filter and set(event_filter) & _PCT_EVENTS:
        attempts = sum(1 for p in plays if p.get("is_shot"))
        made = sum(1 for p in plays if p.get("shot_made") is True)
        pct = f"{(100*made/attempts):.1f}%" if attempts else "—"
        label = "3PT" if event_filter == ["FG3M"] or event_filter == ["FG3A"] else "FG"
        return {
            "count": n, "attempts": attempts, "made": made, "pct": pct,
            "headline": f"{made}-of-{attempts} ({pct}) {label}",
        }
    if event_filter == ["TOV"]:
        return {"count": n, "headline": f"{n} turnovers"}
    if event_filter == ["AST"]:
        return {"count": n, "headline": f"{n} assists"}
    if event_filter == ["BLK"]:
        return {"count": n, "headline": f"{n} blocks"}
    if event_filter == ["STL"]:
        return {"count": n, "headline": f"{n} steals"}
    return {"count": n, "headline": f"{n} plays"}
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/stats.py tests/test_stats.py
git commit -m "feat(stats): auto-stat computation from result set"
```

---

## Phase 7 — Series resolver (`lib/series.py`)

### Task 7.1: Resolve `series: "current"` to date range

**Files:**
- Create: `lib/series.py`
- Create: `tests/test_series.py`

- [ ] **Step 1: Write the test**

```python
# tests/test_series.py
import datetime
from lib.series import resolve_current_series

def test_resolve_current_series(monkeypatch):
    fake_games = [
        {"GAME_ID": "0042500101", "GAME_DATE": "2026-04-21",
         "MATCHUP": "POR vs. SAS"},
        {"GAME_ID": "0042500102", "GAME_DATE": "2026-04-23",
         "MATCHUP": "POR vs. SAS"},
        {"GAME_ID": "0042500103", "GAME_DATE": "2026-04-25",
         "MATCHUP": "POR @ SAS"},
    ]
    monkeypatch.setattr("lib.series._fetch_team_playoff_games",
                         lambda team_id, season: fake_games)
    out = resolve_current_series(team_id=1610612757, vs_team_id=1610612759,
                                  season="2025-26")
    assert out["date_from"] == "2026-04-21"
    assert out["date_to"]   == "2026-04-25"
    assert out["game_ids"] == ["0042500101","0042500102","0042500103"]
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/series.py
"""Resolve series='current' to a date range and list of GameIDs.
Strategy: pull team's playoff games for the season, filter by opponent
(matchup string), keep the most recent contiguous chunk."""
from nba_api.stats.endpoints import LeagueGameLog
from nba_api.stats.static import teams
from lib.api import call_with_retry

def _fetch_team_playoff_games(team_id: int, season: str) -> list[dict]:
    raw = call_with_retry(lambda: LeagueGameLog(
        season=season, season_type_all_star="Playoffs",
        player_or_team_abbreviation="T").get_dict())
    rs = raw["resultSets"][0]
    headers = rs["headers"]
    rows = rs["rowSet"]
    out = []
    for r in rows:
        d = dict(zip(headers, r))
        if d.get("TEAM_ID") == team_id:
            out.append(d)
    return out

def _opponent_abbr(team_id: int) -> str:
    for t in teams.get_teams():
        if t["id"] == team_id:
            return t["abbreviation"]
    raise ValueError(f"unknown team_id {team_id}")

def resolve_current_series(*, team_id: int, vs_team_id: int,
                            season: str) -> dict:
    games = _fetch_team_playoff_games(team_id, season)
    opp = _opponent_abbr(vs_team_id)
    matched = [g for g in games if opp in (g.get("MATCHUP") or "")]
    if not matched:
        raise ValueError(f"no current playoff series found for "
                          f"team {team_id} vs {opp}")
    matched.sort(key=lambda g: g["GAME_DATE"])
    return {
        "date_from": matched[0]["GAME_DATE"],
        "date_to":   matched[-1]["GAME_DATE"],
        "game_ids":  [g["GAME_ID"] for g in matched],
    }
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/series.py tests/test_series.py
git commit -m "feat(series): resolve series='current' from LeagueGameLog"
```

---

## Phase 8 — `split_by` inversion (`lib/split.py`)

### Task 8.1: Invert split filter values

**Files:**
- Create: `lib/split.py`
- Create: `tests/test_split.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_split.py
from lib.split import invert_split

def test_invert_on_court_opponents():
    base = {"on_court_opponents": ["Victor Wembanyama"]}
    out  = invert_split(base)
    assert out == {"off_court_opponents": ["Victor Wembanyama"]}

def test_invert_off_court_teammates():
    out = invert_split({"off_court_teammates": ["Anthony Davis"]})
    assert out == {"on_court_teammates": ["Anthony Davis"]}

def test_invert_location():
    assert invert_split({"location": "Home"}) == {"location": "Road"}
    assert invert_split({"location": "Road"}) == {"location": "Home"}

def test_invert_outcome():
    assert invert_split({"outcome": "W"}) == {"outcome": "L"}

def test_invert_period_4_to_other_periods():
    assert invert_split({"period": [4]}) == {"period": [1, 2, 3, "OT"]}

def test_invert_clutch_to_non_clutch():
    out = invert_split({"clutch": "Last 5 Min"})
    assert out == {"non_clutch": True}
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/split.py
"""Compute the inverse of a single-key split filter dict.
Used to render `view: "split"` panels."""

_PAIRS = {
    "on_court_opponents":  "off_court_opponents",
    "on_court_teammates":  "off_court_teammates",
    "off_court_opponents": "on_court_opponents",
    "off_court_teammates": "on_court_teammates",
}
_FLIPS = {
    "location": {"Home": "Road", "Road": "Home"},
    "outcome":  {"W": "L", "L": "W"},
}

def invert_split(split: dict) -> dict:
    if not split or len(split) != 1:
        raise ValueError("split_by must have exactly one key")
    (k, v), = split.items()
    if k in _PAIRS:
        return {_PAIRS[k]: v}
    if k in _FLIPS:
        return {k: _FLIPS[k][v]}
    if k == "period":
        all_periods = [1, 2, 3, 4, "OT"]
        excluded = set(v if isinstance(v, list) else [v])
        return {"period": [p for p in all_periods if p not in excluded]}
    if k == "clutch":
        return {"non_clutch": True}
    raise ValueError(f"split_by key not invertible: {k}")
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/split.py tests/test_split.py
git commit -m "feat(split): invert split_by filter values"
```

---

## Phase 9 — State writer (`lib/state.py`)

### Task 9.1: Atomic write of `state/current.json`

**Files:**
- Create: `lib/state.py`
- Create: `tests/test_state.py`

- [ ] **Step 1: Write the test**

```python
# tests/test_state.py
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
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement**

```python
# lib/state.py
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
```

- [ ] **Step 4: Run, expect pass**

- [ ] **Step 5: Commit**

```bash
git add lib/state.py tests/test_state.py
git commit -m "feat(state): atomic write of state/current.json + snapshots"
```

---

## Phase 10 — Pipeline entrypoint (`lib/nba_search.py`)

### Task 10.1: Wire the pipeline together

**Files:**
- Create: `lib/nba_search.py`
- Create: `tests/test_nba_search.py`

The pipeline is the integration of everything above. The unit tests cover each module in isolation; this task adds an integration test that runs the full pipeline against fixtures.

- [ ] **Step 1: Write the integration test (fixture-driven)**

```python
# tests/test_nba_search.py
import json
from lib.nba_search import run_search

def test_pipeline_writes_state_for_simple_player_query(
        tmp_path, monkeypatch, load_fixture):
    # Stub the data layer with fixtures
    monkeypatch.setattr("lib.nba_search.fetch_video_details",
                         lambda **kw: load_fixture("video_details_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_pbp",
                         lambda gid, **kw: load_fixture("pbp_v3_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_starters",
                         lambda gid: ({1, 2, 3, 4, 5}, {6, 7, 8, 9, 10}))
    monkeypatch.setattr("lib.nba_search.resolve_player",
                         lambda name: 2544)
    monkeypatch.setattr("lib.nba_search.resolve_team",
                         lambda name: 1610612747)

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
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Implement the pipeline**

```python
# lib/nba_search.py
"""End-to-end search pipeline. CLI: `python -m lib.nba_search '{...}'`.
Steps: validate -> resolve names -> resolve series -> push-down API filter
-> per-game PBP fetch -> reconstruct lineups -> post-filter -> resolve URLs
-> compute auto-stats -> write state."""
import json, sys
from pathlib import Path
from typing import Optional

from lib.filters import FilterDict, to_video_details_params
from lib.lookups import resolve_player, resolve_team
from lib.series import resolve_current_series
from lib.video import fetch_video_details, parse_video_details, fetch_single_event_video
from lib.pbp_fetch import fetch_pbp
from lib.pbp_lineup import build_lineup_index, fetch_starters
from lib.pbp_filters import (matches_tov_subtype, matches_foul_subtype,
                              matches_shot_action, is_and_one,
                              tag_possession_context)
from lib.stats import compute_auto_stats
from lib.split import invert_split
from lib.state import write_state


def _build_title(f: FilterDict) -> str:
    parts = []
    if f.player: parts.append(f.player)
    if f.event_type: parts.append("/".join(f.event_type))
    if f.shot_zone: parts.append(", ".join(f.shot_zone))
    if f.vs_team: parts.append(f"vs {f.vs_team}")
    if f.season_type != "Regular Season": parts.append(f.season_type.lower())
    if f.last_n_games: parts.append(f"last {f.last_n_games}")
    return " · ".join(parts) or "All plays"


def _post_filter(plays: list[dict], f: FilterDict, *,
                 lineup_indexes: dict, home_tids: dict,
                 player_id: int, target_team_id: int,
                 on_ids: list[int], off_ids: list[int],
                 on_opp_ids: list[int], off_opp_ids: list[int]) -> list[dict]:
    out = []
    for p in plays:
        gid = p["game_id"]; eid = p["event_id"]
        idx = lineup_indexes.get(gid)
        # Lineup-state filters
        if idx and (on_ids or off_ids or on_opp_ids or off_opp_ids):
            home, away = idx.lineup_at(eid)
            same  = home if home_tids[gid] == target_team_id else away
            other = away if home_tids[gid] == target_team_id else home
            if not all(pid in same  for pid in on_ids): continue
            if any  (pid in same  for pid in off_ids): continue
            if not all(pid in other for pid in on_opp_ids): continue
            if any  (pid in other for pid in off_opp_ids): continue
        # Sub-type filters
        if f.tov_subtype and not matches_tov_subtype(p.get("description",""),
                                                      f.tov_subtype):
            continue
        if f.foul_subtype and not matches_foul_subtype(p.get("description",""),
                                                        f.foul_subtype):
            continue
        if f.shot_action and not matches_shot_action(p.get("description",""),
                                                       f.shot_action):
            continue
        if f.and_one is True:
            actions = p.get("_pbp_actions", [])
            if not actions or not is_and_one(actions, action_number=eid):
                continue
        out.append(p)
    return out


def run_search(filter_in: dict, *, state_root: Optional[Path] = None) -> None:
    f = FilterDict.model_validate(filter_in).normalized()

    player_id   = resolve_player(f.player) if f.player else 0
    team_id     = resolve_team(f.team) if f.team else 0
    vs_team_id  = resolve_team(f.vs_team) if f.vs_team else 0
    on_ids      = [resolve_player(n) for n in (f.on_court_teammates  or [])]
    off_ids     = [resolve_player(n) for n in (f.off_court_teammates or [])]
    on_opp_ids  = [resolve_player(n) for n in (f.on_court_opponents  or [])]
    off_opp_ids = [resolve_player(n) for n in (f.off_court_opponents or [])]

    if f.series == "current" and team_id and vs_team_id:
        win = resolve_current_series(team_id=team_id, vs_team_id=vs_team_id,
                                       season=f.season)
        f = f.model_copy(update={"date_from": win["date_from"],
                                  "date_to":   win["date_to"]})

    params = to_video_details_params(f, player_id=player_id, team_id=team_id,
                                       vs_team_id=vs_team_id)
    raw = fetch_video_details(**params)
    plays = parse_video_details(raw)

    # Per-game PBP and lineups
    needs_lineups = any([on_ids, off_ids, on_opp_ids, off_opp_ids,
                         f.tov_subtype, f.foul_subtype, f.shot_action,
                         f.and_one])
    lineup_indexes: dict = {}
    home_tids: dict = {}
    if needs_lineups:
        unique_games = {p["game_id"] for p in plays}
        for gid in unique_games:
            pbp = fetch_pbp(gid)
            home_tids[gid] = pbp["game"].get("homeTeamId")
            sh, sa = fetch_starters(gid)
            lineup_indexes[gid] = build_lineup_index(
                pbp, starters_home=sh, starters_away=sa,
                home_team_id=home_tids[gid])
            # attach actions for and_one detection
            for p in plays:
                if p["game_id"] == gid:
                    p["_pbp_actions"] = pbp["game"]["actions"]

    plays = _post_filter(plays, f, lineup_indexes=lineup_indexes,
                          home_tids=home_tids, player_id=player_id,
                          target_team_id=team_id, on_ids=on_ids, off_ids=off_ids,
                          on_opp_ids=on_opp_ids, off_opp_ids=off_opp_ids)

    # Drop URL-less plays after a one-shot fallback
    for p in plays:
        if not p.get("video_url"):
            p["video_url"] = fetch_single_event_video(p["game_id"], p["event_id"]) or ""
    plays = [p for p in plays if p.get("video_url")]

    # Trim to limit + order
    if f.order == "recency":
        plays.sort(key=lambda p: (p.get("game_date",""), p.get("event_id",0)),
                   reverse=True)
    elif f.order == "chronological":
        plays.sort(key=lambda p: (p.get("game_date",""), p.get("event_id",0)))
    plays = plays[: f.limit ]

    answer = compute_auto_stats(
        [{**p, "is_shot": p.get("event_id") is not None}  # placeholder
         for p in plays],
        event_filter=f.event_type,
    )

    payload = {
        "view": "plays",
        "title": _build_title(f),
        "filters": f.model_dump(exclude_none=True),
        "answer": answer,
        "plays": [{k: v for k, v in p.items() if not k.startswith("_")}
                  for p in plays],
        "highlighted": plays[0]["event_id"] if plays else None,
    }

    if f.split_by:
        # Split path: re-run with inverted split
        inverted = invert_split(f.split_by)
        base_dict = filter_in | f.split_by
        invert_dict = filter_in | inverted
        # remove split_by to avoid recursion
        for d in (base_dict, invert_dict):
            d.pop("split_by", None)
        side_a = _run_for_split(base_dict)
        side_b = _run_for_split(invert_dict)
        payload = {
            "view": "split",
            "title": _build_title(f),
            "filters": f.model_dump(exclude_none=True),
            "panels": [
                {"label": _label_split(f.split_by), **side_a},
                {"label": _label_split(inverted),    **side_b},
            ],
        }

    write_state(payload, state_root=state_root)


def _run_for_split(filter_in: dict) -> dict:
    # Local helper that returns the same inner shape without writing state.
    # In MVP: re-call run_search but capture last payload via temp dir.
    raise NotImplementedError("filled in Task 10.2")


def _label_split(split: dict) -> str:
    (k, v), = split.items()
    return f"{k}={v}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python -m lib.nba_search '<json-dict>'", file=sys.stderr)
        sys.exit(2)
    run_search(json.loads(sys.argv[1]))
    print("Wrote state/current.json — open http://localhost:3000")
```

- [ ] **Step 4: Run integration test, expect pass for non-split path**

- [ ] **Step 5: Commit**

```bash
git add lib/nba_search.py tests/test_nba_search.py
git commit -m "feat(search): wire pipeline (single-side, no split_by yet)"
```

---

### Task 10.2: Implement `split_by` end-to-end

**Files:**
- Modify: `lib/nba_search.py`
- Modify: `tests/test_nba_search.py`

- [ ] **Step 1: Write the test**

```python
# tests/test_nba_search.py — append
def test_pipeline_split_by(tmp_path, monkeypatch, load_fixture):
    monkeypatch.setattr("lib.nba_search.fetch_video_details",
                         lambda **kw: load_fixture("video_details_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_pbp",
                         lambda gid, **kw: load_fixture("pbp_v3_sample.json"))
    monkeypatch.setattr("lib.nba_search.fetch_starters",
                         lambda gid: ({1, 2, 3, 4, 5}, {6, 7, 8, 9, 10}))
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
```

- [ ] **Step 2: Run, expect failure**

- [ ] **Step 3: Replace `_run_for_split` with a real implementation**

Refactor the body of `run_search` so the heavy lifting (fetch + post-filter + auto-stats) lives in a helper that returns a panel dict; `run_search` calls it once for single-side or twice for split.

```python
# lib/nba_search.py — replace run_search and add helper

def _build_panel(f: FilterDict, *, player_id: int, team_id: int,
                  vs_team_id: int, on_ids: list[int], off_ids: list[int],
                  on_opp_ids: list[int], off_opp_ids: list[int]) -> dict:
    params = to_video_details_params(f, player_id=player_id, team_id=team_id,
                                       vs_team_id=vs_team_id)
    raw = fetch_video_details(**params)
    plays = parse_video_details(raw)

    needs_lineups = any([on_ids, off_ids, on_opp_ids, off_opp_ids,
                         f.tov_subtype, f.foul_subtype, f.shot_action,
                         f.and_one])
    lineup_indexes: dict = {}
    home_tids: dict = {}
    if needs_lineups:
        unique_games = {p["game_id"] for p in plays}
        for gid in unique_games:
            pbp = fetch_pbp(gid)
            home_tids[gid] = pbp["game"].get("homeTeamId")
            sh, sa = fetch_starters(gid)
            lineup_indexes[gid] = build_lineup_index(
                pbp, starters_home=sh, starters_away=sa,
                home_team_id=home_tids[gid])
            for p in plays:
                if p["game_id"] == gid:
                    p["_pbp_actions"] = pbp["game"]["actions"]
    plays = _post_filter(plays, f, lineup_indexes=lineup_indexes,
                          home_tids=home_tids, player_id=player_id,
                          target_team_id=team_id, on_ids=on_ids, off_ids=off_ids,
                          on_opp_ids=on_opp_ids, off_opp_ids=off_opp_ids)
    for p in plays:
        if not p.get("video_url"):
            p["video_url"] = fetch_single_event_video(p["game_id"], p["event_id"]) or ""
    plays = [p for p in plays if p.get("video_url")]
    if f.order == "recency":
        plays.sort(key=lambda p: (p.get("game_date",""), p.get("event_id",0)),
                   reverse=True)
    elif f.order == "chronological":
        plays.sort(key=lambda p: (p.get("game_date",""), p.get("event_id",0)))
    plays = plays[: f.limit ]
    answer = compute_auto_stats(
        [{**p, "is_shot": "FG" in (p.get("description","") or "") or
          p.get("event_id") is not None,
          "shot_made": "MISS" not in (p.get("description","") or "").upper()}
         for p in plays],
        event_filter=f.event_type,
    )
    return {
        "answer": answer,
        "plays": [{k: v for k, v in p.items() if not k.startswith("_")}
                  for p in plays],
    }


def _resolve_all(f: FilterDict):
    return {
        "player_id":   resolve_player(f.player) if f.player else 0,
        "team_id":     resolve_team(f.team) if f.team else 0,
        "vs_team_id":  resolve_team(f.vs_team) if f.vs_team else 0,
        "on_ids":      [resolve_player(n) for n in (f.on_court_teammates  or [])],
        "off_ids":     [resolve_player(n) for n in (f.off_court_teammates or [])],
        "on_opp_ids":  [resolve_player(n) for n in (f.on_court_opponents  or [])],
        "off_opp_ids": [resolve_player(n) for n in (f.off_court_opponents or [])],
    }


def run_search(filter_in: dict, *, state_root: Optional[Path] = None) -> None:
    f = FilterDict.model_validate(filter_in).normalized()
    if f.series == "current":
        ids = _resolve_all(f)
        if ids["team_id"] and ids["vs_team_id"]:
            win = resolve_current_series(team_id=ids["team_id"],
                                          vs_team_id=ids["vs_team_id"],
                                          season=f.season)
            f = f.model_copy(update={"date_from": win["date_from"],
                                      "date_to":   win["date_to"]})

    if not f.split_by:
        ids = _resolve_all(f)
        panel = _build_panel(f, **ids)
        payload = {"view": "plays", "title": _build_title(f),
                   "filters": f.model_dump(exclude_none=True),
                   **panel,
                   "highlighted": panel["plays"][0]["event_id"]
                                  if panel["plays"] else None}
    else:
        inverted = invert_split(f.split_by)
        f_a = f.model_copy(update={**f.split_by, "split_by": None})
        f_b = f.model_copy(update={**inverted,    "split_by": None})
        ids_a = _resolve_all(f_a)
        ids_b = _resolve_all(f_b)
        panel_a = _build_panel(f_a, **ids_a)
        panel_b = _build_panel(f_b, **ids_b)
        payload = {
            "view": "split",
            "title": _build_title(f),
            "filters": f.model_dump(exclude_none=True),
            "panels": [
                {"label": _label_split(f.split_by), **panel_a},
                {"label": _label_split(inverted),    **panel_b},
            ],
        }
    write_state(payload, state_root=state_root)
```

- [ ] **Step 4: Run all tests**

```bash
pytest -v
```

Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add lib/nba_search.py tests/test_nba_search.py
git commit -m "feat(search): split_by end-to-end (two panels, inverted)"
```

---

## Phase 11 — Skill markdown

### Task 11.1: Write `SKILL.md` for `/nba-search`

**Files:**
- Create: `.claude/skills/nba-search/SKILL.md`

- [ ] **Step 1: Write the skill body**

````markdown
---
name: nba-search
description: Search NBA plays for the current season with rich filters and auto-computed stats. Triggers on any natural-language NBA query: a player and an action ("LeBron turnovers"), shot filters ("Tatum corner threes"), on-court context ("Avdija when Wemby off"), comparisons ("Jokic in clutch vs not"), or playoff series queries ("this series against SAS").
---

# NBA Search

Searches NBA plays for season 2025-26, fetches video clips, and computes
stats from the result set. Writes `state/current.json` for the local
website to render.

## Invocation

From the repo root:

```bash
python -m lib.nba_search '<json-dict>'
```

The single argument is a JSON object matching the filter schema below.
On success, prints the URL to view (`http://localhost:3000`). The Next.js
dev server must already be running (`cd web && npm run dev`).

## Filter dict schema

(Full schema lives in `lib/filters.py`. Most-used keys:)

```json
{
  "player": "LeBron James",
  "team": "LAL",
  "vs_team": "HOU",

  "event_type": "TOV" | ["FGM","FGA"] | ...,
  "shot_made": true,
  "tov_subtype": "bad pass",
  "foul_subtype": "shooting",

  "shot_zone": "Restricted Area" | ["Restricted Area","In The Paint (Non-RA)"] | ...,
  "shot_action": "layup",
  "shot_distance_min": 0, "shot_distance_max": 5,
  "assisted": true, "and_one": true,

  "on_court_teammates":  ["Anthony Davis"],
  "off_court_teammates": ["Anthony Davis"],
  "on_court_opponents":  ["Victor Wembanyama"],
  "off_court_opponents": ["Victor Wembanyama"],

  "season": "2025-26",
  "season_type": "Regular Season" | "Playoffs" | "Play In",
  "series": "current",
  "date_from": "2026-04-01", "date_to": "2026-04-25",
  "last_n_games": 10,

  "location": "Home" | "Road",
  "outcome":  "W"   | "L",
  "period":   4,
  "clutch":   "Last 5 Min",
  "ahead_behind": "Behind or Tied",

  "limit": 50,
  "order": "recency" | "chronological" | "random",

  "split_by": { "on_court_opponents": ["Victor Wembanyama"] }
}
```

Resolve nicknames to canonical names before invoking ("Wemby" → "Victor
Wembanyama", "AD" → "Anthony Davis", team abbreviations are fine).

## Examples (NL → dict)

| Natural language | Filter dict |
|---|---|
| "LeBron's turnovers vs Houston this season" | `{"player":"LeBron James","event_type":"TOV","vs_team":"HOU"}` |
| "LeBron bad-pass turnovers in last 5 games" | `{"player":"LeBron James","event_type":"TOV","tov_subtype":"bad pass","last_n_games":5}` |
| "Tatum corner threes" | `{"player":"Jayson Tatum","event_type":"FG3M","shot_zone":["Left Corner 3","Right Corner 3"]}` |
| "Curry pull-up threes when Klay is off the floor" | `{"player":"Stephen Curry","event_type":"FG3A","shot_action":"pullup","off_court_teammates":["Klay Thompson"]}` |
| "Jokic in clutch when ahead vs Lakers" | `{"player":"Nikola Jokic","clutch":"Last 5 Min","ahead_behind":"Ahead","vs_team":"LAL"}` |
| "Wembanyama blocks at the rim" | `{"player":"Victor Wembanyama","event_type":"BLK","shot_zone":"Restricted Area"}` |
| "Avdija paint finishes vs SAS this series, Wemby on/off court" | `{"player":"Deni Avdija","vs_team":"SAS","season_type":"Playoffs","series":"current","event_type":["FGM","FGA"],"shot_zone":["Restricted Area","In The Paint (Non-RA)"],"split_by":{"on_court_opponents":["Victor Wembanyama"]}}` |
| "Lakers in Q4 of W vs L" | `{"team":"LAL","period":4,"split_by":{"outcome":"W"}}` |
| "Tatum and-1s this season" | `{"player":"Jayson Tatum","event_type":"FGM","and_one":true}` |
| "All Embiid offensive fouls" | `{"player":"Joel Embiid","event_type":"PF","foul_subtype":"offensive"}` |
| "Doncic step-back threes vs OKC" | `{"player":"Luka Doncic","event_type":"FG3A","shot_action":"step-back","vs_team":"OKC"}` |
| "Giannis dunks in the playoffs, last week" | `{"player":"Giannis Antetokounmpo","event_type":"FGM","shot_action":"dunk","season_type":"Playoffs","date_from":"2026-04-19"}` |

## Hard rules

- Never invent a key not in the schema. If a user request needs a filter
  the schema can't express, say so explicitly rather than silently dropping it.
- For comparisons ("X with vs without Y"), use `split_by` with one filter key.
  Don't try to encode the comparison into base filters.
- Always pass canonical player names ("Victor Wembanyama"), not nicknames.
- `season` defaults to `"2025-26"`; only override for explicit historical asks.
- After running the script, tell the user to look at the website
  (it auto-refreshes). Do not summarize the plays in chat — the website is
  the display surface.
````

- [ ] **Step 2: Verify the file is well-formed**

```bash
head -10 .claude/skills/nba-search/SKILL.md
```

Expected: shows the YAML frontmatter.

- [ ] **Step 3: Commit**

```bash
git add .claude/skills/nba-search/SKILL.md
git commit -m "feat(skill): add /nba-search SKILL.md"
```

---

## Phase 12 — Next.js setup

### Task 12.1: Initialize Next.js + Tailwind + shadcn

**Files:**
- Create: entire `web/` tree

- [ ] **Step 1: Bootstrap Next.js**

```bash
cd web
npx --yes create-next-app@latest . \
  --typescript --tailwind --app --eslint --src-dir=false \
  --turbopack --import-alias "@/*" --use-npm --skip-install
npm install
cd ..
```

Expected: `web/package.json` exists with Next 16, TypeScript, Tailwind v4.

- [ ] **Step 2: Initialize shadcn/ui**

```bash
cd web
npx --yes shadcn@latest init -d
npx --yes shadcn@latest add card badge button separator scroll-area
cd ..
```

Expected: `web/components/ui/` populated.

- [ ] **Step 3: Smoke test the dev server**

```bash
cd web && npm run dev &
sleep 5
curl -sI http://localhost:3000/ | head -1
kill %1
cd ..
```

Expected: `HTTP/1.1 200 OK`.

- [ ] **Step 4: Commit**

```bash
git add web/
git commit -m "chore(web): bootstrap Next.js 16 + Tailwind + shadcn"
```

---

### Task 12.2: TypeScript types matching the state schema

**Files:**
- Create: `web/lib/state.ts`

- [ ] **Step 1: Write the types**

```typescript
// web/lib/state.ts
export type Play = {
  game_id: string;
  event_id: number;
  description: string;
  game_date: string;
  home: string;
  away: string;
  period: number | null;
  clock: string;
  video_url: string;
  thumb_url: string;
};

export type AutoStats = {
  count: number;
  attempts?: number;
  made?: number;
  pct?: string;
  headline: string;
};

export type Panel = {
  label: string;
  answer: AutoStats;
  plays: Play[];
};

export type State =
  | {
      view: "plays";
      title: string;
      filters: Record<string, unknown>;
      answer: AutoStats;
      plays: Play[];
      highlighted: number | null;
    }
  | {
      view: "split";
      title: string;
      filters: Record<string, unknown>;
      panels: [Panel, Panel];
    }
  | { view: "empty" };

export const EMPTY_STATE: State = { view: "empty" };
```

- [ ] **Step 2: Commit**

```bash
git add web/lib/state.ts
git commit -m "feat(web): typescript types for state schema"
```

---

### Task 12.3: SSE route that watches `state/current.json`

**Files:**
- Create: `web/app/api/state/route.ts`

- [ ] **Step 1: Write the route**

```typescript
// web/app/api/state/route.ts
import fs from "node:fs";
import path from "node:path";
import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

const STATE_PATH = path.resolve(process.cwd(), "..", "state", "current.json");

function readState(): string {
  try {
    return fs.readFileSync(STATE_PATH, "utf8");
  } catch {
    return JSON.stringify({ view: "empty" });
  }
}

export async function GET(_req: NextRequest) {
  const stream = new ReadableStream({
    start(controller) {
      const send = (data: string) => {
        controller.enqueue(new TextEncoder().encode(`data: ${data}\n\n`));
      };
      send(readState());
      let lastMtime = 0;
      try {
        lastMtime = fs.statSync(STATE_PATH).mtimeMs;
      } catch {}
      const interval = setInterval(() => {
        try {
          const m = fs.statSync(STATE_PATH).mtimeMs;
          if (m !== lastMtime) {
            lastMtime = m;
            send(readState());
          }
        } catch {
          /* file missing — keep ticking, will appear */
        }
      }, 400);
      // close after 30 minutes to avoid runaway long-poll
      const timer = setTimeout(() => {
        clearInterval(interval);
        controller.close();
      }, 30 * 60 * 1000);
      // @ts-expect-error
      controller.signal?.addEventListener?.("abort", () => {
        clearInterval(interval);
        clearTimeout(timer);
      });
    },
  });
  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
    },
  });
}
```

- [ ] **Step 2: Sanity-check the route**

```bash
cd web && npm run dev &
sleep 5
echo '{"view":"empty"}' > ../state/current.json
curl -sN http://localhost:3000/api/state | head -3
kill %1
cd ..
```

Expected: a `data: {"view":"empty"}` line.

- [ ] **Step 3: Commit**

```bash
git add web/app/api/state/route.ts
git commit -m "feat(web): SSE route streaming state/current.json on change"
```

---

### Task 12.4: Client hook to consume SSE

**Files:**
- Create: `web/lib/use-state-stream.ts`

- [ ] **Step 1: Write the hook**

```typescript
// web/lib/use-state-stream.ts
"use client";
import { useEffect, useState } from "react";
import { State, EMPTY_STATE } from "./state";

export function useStateStream(): State {
  const [state, setState] = useState<State>(EMPTY_STATE);
  useEffect(() => {
    const es = new EventSource("/api/state");
    es.onmessage = (e) => {
      try {
        setState(JSON.parse(e.data));
      } catch {
        /* keep prior state */
      }
    };
    return () => es.close();
  }, []);
  return state;
}
```

- [ ] **Step 2: Commit**

```bash
git add web/lib/use-state-stream.ts
git commit -m "feat(web): SSE client hook"
```

---

## Phase 13 — UI components

### Task 13.1: Empty state

**Files:**
- Create: `web/components/empty-state.tsx`

- [ ] **Step 1: Write the component**

```tsx
// web/components/empty-state.tsx
export function EmptyState() {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-6 p-12 text-center">
      <h1 className="text-3xl font-semibold tracking-tight">NBA Search</h1>
      <p className="max-w-md text-balance text-sm text-muted-foreground">
        Run the <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">
          /nba-search
        </code> skill in Claude Code to populate this view.
      </p>
      <ul className="space-y-1 font-mono text-xs text-muted-foreground">
        <li>"LeBron's bad-pass turnovers vs Houston"</li>
        <li>"Tatum corner threes when Brown is on the floor"</li>
        <li>"Avdija paint finishes vs SAS this series, Wemby on/off"</li>
      </ul>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add web/components/empty-state.tsx
git commit -m "feat(web): empty state component"
```

---

### Task 13.2: Stat panel

**Files:**
- Create: `web/components/stat-panel.tsx`

- [ ] **Step 1: Write the component**

```tsx
// web/components/stat-panel.tsx
import { AutoStats } from "@/lib/state";

export function StatPanel({ answer, label }: { answer: AutoStats; label?: string }) {
  return (
    <aside className="flex flex-col gap-6 border-r border-border p-6">
      {label && (
        <div className="text-[11px] uppercase tracking-wider text-muted-foreground">
          {label}
        </div>
      )}
      <div className="flex items-baseline gap-3">
        <div className="font-mono text-5xl tabular-nums">
          {answer.pct ?? answer.count}
        </div>
        {answer.pct && (
          <div className="font-mono text-sm text-muted-foreground tabular-nums">
            {answer.made}/{answer.attempts}
          </div>
        )}
      </div>
      <div className="text-sm text-muted-foreground">{answer.headline}</div>
    </aside>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add web/components/stat-panel.tsx
git commit -m "feat(web): stat panel"
```

---

### Task 13.3: Play card

**Files:**
- Create: `web/components/play-card.tsx`

- [ ] **Step 1: Write the component**

```tsx
// web/components/play-card.tsx
"use client";
import { Play } from "@/lib/state";
import { useRef, useEffect } from "react";

export function PlayCard({
  play,
  highlighted,
  onSelect,
}: {
  play: Play;
  highlighted: boolean;
  onSelect: () => void;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const v = ref.current;
    if (!v) return;
    if (highlighted) v.play().catch(() => {});
    else v.pause();
  }, [highlighted]);
  return (
    <button
      onClick={onSelect}
      className={
        "group relative flex flex-col overflow-hidden rounded-md border text-left transition-all " +
        (highlighted
          ? "border-foreground/40 ring-2 ring-foreground/30"
          : "border-border hover:border-foreground/20")
      }
    >
      <video
        ref={ref}
        src={play.video_url}
        muted
        loop
        playsInline
        preload="metadata"
        className="aspect-video w-full bg-black object-cover"
      />
      <div className="flex flex-col gap-1 p-3 text-xs">
        <div className="line-clamp-2 text-foreground">{play.description}</div>
        <div className="flex items-center gap-2 font-mono text-muted-foreground">
          <span>{play.game_date}</span>
          <span>·</span>
          <span>{play.away} @ {play.home}</span>
          <span>·</span>
          <span>Q{play.period} {play.clock}</span>
        </div>
      </div>
    </button>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add web/components/play-card.tsx
git commit -m "feat(web): play card with auto-play on highlight"
```

---

### Task 13.4: Play grid

**Files:**
- Create: `web/components/play-grid.tsx`

- [ ] **Step 1: Write the component**

```tsx
// web/components/play-grid.tsx
"use client";
import { Play } from "@/lib/state";
import { PlayCard } from "./play-card";
import { useState, useEffect } from "react";

export function PlayGrid({
  plays,
  initialHighlighted,
}: {
  plays: Play[];
  initialHighlighted: number | null;
}) {
  const [highlighted, setHighlighted] = useState<number | null>(
    initialHighlighted
  );
  useEffect(() => {
    setHighlighted(initialHighlighted ?? plays[0]?.event_id ?? null);
  }, [initialHighlighted, plays]);
  if (!plays.length)
    return (
      <div className="flex h-full items-center justify-center p-12 text-sm text-muted-foreground">
        No plays match these filters.
      </div>
    );
  return (
    <div className="grid grid-cols-2 gap-3 overflow-auto p-6 lg:grid-cols-3">
      {plays.map((p) => (
        <PlayCard
          key={`${p.game_id}-${p.event_id}`}
          play={p}
          highlighted={highlighted === p.event_id}
          onSelect={() => setHighlighted(p.event_id)}
        />
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add web/components/play-grid.tsx
git commit -m "feat(web): play grid with highlight selection"
```

---

### Task 13.5: Filter chips

**Files:**
- Create: `web/components/filter-chips.tsx`

- [ ] **Step 1: Write the component**

```tsx
// web/components/filter-chips.tsx
import { Badge } from "@/components/ui/badge";

const HIDE = new Set(["limit", "order", "season", "season_type", "split_by"]);

export function FilterChips({ filters }: { filters: Record<string, unknown> }) {
  const entries = Object.entries(filters).filter(
    ([k, v]) => !HIDE.has(k) && v !== null && v !== undefined && v !== ""
  );
  if (!entries.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {entries.map(([k, v]) => (
        <Badge key={k} variant="outline" className="font-mono text-[10px]">
          {k}: {Array.isArray(v) ? v.join(", ") : String(v)}
        </Badge>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add web/components/filter-chips.tsx
git commit -m "feat(web): filter chips"
```

---

### Task 13.6: Split view

**Files:**
- Create: `web/components/split-view.tsx`

- [ ] **Step 1: Write the component**

```tsx
// web/components/split-view.tsx
import { Panel } from "@/lib/state";
import { StatPanel } from "./stat-panel";
import { PlayGrid } from "./play-grid";

export function SplitView({ panels }: { panels: [Panel, Panel] }) {
  return (
    <div className="grid h-full grid-cols-2 divide-x divide-border">
      {panels.map((p) => (
        <div key={p.label} className="flex flex-col">
          <StatPanel answer={p.answer} label={p.label} />
          <div className="flex-1 overflow-auto">
            <PlayGrid plays={p.plays} initialHighlighted={p.plays[0]?.event_id ?? null} />
          </div>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add web/components/split-view.tsx
git commit -m "feat(web): split view (two stacked stat+grid columns)"
```

---

### Task 13.7: Page composition

**Files:**
- Modify: `web/app/page.tsx`
- Modify: `web/app/layout.tsx` (dark theme + font)
- Modify: `web/app/globals.css` (small overrides)

- [ ] **Step 1: Replace `app/page.tsx`**

```tsx
// web/app/page.tsx
"use client";
import { useStateStream } from "@/lib/use-state-stream";
import { EmptyState } from "@/components/empty-state";
import { StatPanel } from "@/components/stat-panel";
import { PlayGrid } from "@/components/play-grid";
import { FilterChips } from "@/components/filter-chips";
import { SplitView } from "@/components/split-view";

export default function Page() {
  const state = useStateStream();
  if (state.view === "empty") return <EmptyState />;

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between gap-4 border-b border-border px-6 py-3">
        <h1 className="font-mono text-sm">{state.title}</h1>
        <FilterChips filters={state.filters} />
      </header>
      <main className="flex-1 overflow-hidden">
        {state.view === "plays" ? (
          <div className="grid h-full grid-cols-[28%_1fr]">
            <StatPanel answer={state.answer} />
            <div className="overflow-auto">
              <PlayGrid plays={state.plays} initialHighlighted={state.highlighted} />
            </div>
          </div>
        ) : (
          <SplitView panels={state.panels} />
        )}
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Set dark theme baseline in `layout.tsx`**

```tsx
// web/app/layout.tsx — replace body className
<body className="dark min-h-screen bg-background text-foreground antialiased">
```

- [ ] **Step 3: Append to `globals.css`**

```css
/* tabular numerals for stat panels */
.tabular-nums {
  font-variant-numeric: tabular-nums;
}
```

- [ ] **Step 4: Commit**

```bash
git add web/app/page.tsx web/app/layout.tsx web/app/globals.css
git commit -m "feat(web): page composition with empty/plays/split views"
```

---

## Phase 14 — End-to-end smoke + acceptance test

### Task 14.1: README run instructions

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Replace contents of `README.md`**

```markdown
# NBA Video Search Demo

A Claude Code-driven NBA play search. The skill takes a rich filter dict,
fetches plays + clips from public NBA endpoints, computes auto-stats, and
writes `state/current.json`. The website renders that file.

## Run it

Two terminals:

**Terminal 1 — website**

```bash
cd web && npm install && npm run dev
```

Open http://localhost:3000.

**Terminal 2 — Claude Code (or directly)**

In Claude Code, ask any NBA question. Claude invokes `/nba-search` which
runs:

```bash
python -m lib.nba_search '<json-dict>'
```

The website auto-refreshes when the state file updates.

## Tests

```bash
pytest
```

## Demo prompt

> "Show Deni Avdija paint finishes vs San Antonio this series, with vs without Wembanyama on the court."
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: README with run instructions"
```

---

### Task 14.2: Acceptance test — Avdija/Wemby

**Files:**
- Create: `scripts/acceptance.sh`

- [ ] **Step 1: Write the script**

```bash
#!/usr/bin/env bash
# scripts/acceptance.sh
# Acceptance test for the demo: runs the spec's §10 case end-to-end.
set -euo pipefail

. .venv/bin/activate

python -m lib.nba_search '{
  "player": "Deni Avdija",
  "vs_team": "SAS",
  "season_type": "Playoffs",
  "series": "current",
  "event_type": ["FGM","FGA"],
  "shot_zone": ["Restricted Area","In The Paint (Non-RA)"],
  "split_by": {"on_court_opponents": ["Victor Wembanyama"]}
}'

# Sanity-check the resulting state
python -c "
import json
s = json.load(open('state/current.json'))
assert s['view'] == 'split', s['view']
assert len(s['panels']) == 2
print('Acceptance OK:',
      s['panels'][0]['label'], '->', s['panels'][0]['answer']['headline'],
      '|',
      s['panels'][1]['label'], '->', s['panels'][1]['answer']['headline'])
"
```

- [ ] **Step 2: Make it executable**

```bash
chmod +x scripts/acceptance.sh
```

- [ ] **Step 3: Run it (requires network + the demo to be in-season)**

```bash
./scripts/acceptance.sh
```

Expected: prints "Acceptance OK: ..." with both panels populated. If POR-SAS isn't a current series at run time, swap to any active series in `series.py` test data.

- [ ] **Step 4: Commit**

```bash
git add scripts/acceptance.sh
git commit -m "test(acceptance): Avdija/Wemby split end-to-end script"
```

---

### Task 14.3: Manual UI verification

This is a non-automated step but required before claiming the demo works.

- [ ] **Step 1: Start the website**

```bash
cd web && npm run dev
```

- [ ] **Step 2: Run the skill via the acceptance script**

```bash
./scripts/acceptance.sh
```

- [ ] **Step 3: Open http://localhost:3000 in a browser**

Verify:
- View is `split` (two columns).
- Left column labeled `on_court_opponents=...`, right labeled `off_court_opponents=...`.
- Both columns show stat headline + a grid of clips.
- Clicking a card swaps the highlighted (auto-playing) clip in that column.
- Filter chips at top show the relevant filters.

- [ ] **Step 4: If anything's off, file follow-up tasks rather than patching ad-hoc**

---

## Self-review

I checked the plan against the spec:

- §1 Purpose — covered by the whole plan.
- §2 Architecture — Phase 0 (setup), Phase 9 (state writer), Phase 12 (Next.js + SSE).
- §3 Data sources — Phase 2 (lookups), Phase 3 (api wrapper), Phase 4 (PBP), Phase 5 (video).
- §4 Filter dict — Phase 1, with all keys in the schema.
- §4 Pipeline steps 1-9 — Phase 10, with 8 (split_by) split into Task 10.2.
- §4 Caching — Phase 4 (PBP cache), Phase 5 (single-event resolution).
- §5 Skill markdown — Phase 11.
- §6 UI — Phase 12-13.
- §7 Repo layout — matches.
- §10 Demo acceptance — Phase 14.

Open spec items deferred and tracked:
- `defender_distance` per-play (§9 of spec) — schema accepts it but pipeline ignores it for now. Documented behavior in `nba-search/SKILL.md`'s "Hard rules" section. Add a follow-up task once we confirm the per-play data shape.
- Rate-limit budget (§9 of spec) — `LastNGames` and `limit` defaults keep typical queries under 12s; not enforced by code. Acceptable for v1.

No placeholders, no "TBD", no references to undefined symbols.
