# NBA Video + Stats Demo — Design Spec

Date: 2026-04-26
Status: approved (awaiting plan)

## 1. Purpose

A personal-use demo, also shown to NBA teams, that turns Claude Code into a conversational front-end for searching NBA plays and computing stats over the result set. The user types a natural-language question in Claude Code; a skill translates it into a rich filter dict, fetches matching plays + clips from public NBA data, computes stats from the result set, and writes a state file. A polished local website renders that state file as a canvas — no chat surface on the website, Claude Code is the conversation.

Reference shape (commercial site, not embedding video): https://www.nbaplaydb.com/. We embed video for the demo.

## 2. Architecture

```
┌──────────────┐       JSON dict        ┌──────────────────┐    writes    ┌────────────────────┐    SSE on file change    ┌──────────────┐
│ Claude Code  │ ────────────────────▶ │ Python skill     │ ──────────▶ │ state/current.json │ ─────────────────────────▶ │  Next.js UI  │
│   (chat)     │                        │ (lib/nba_search) │              │                    │                            │  (canvas)    │
└──────────────┘                        └────────┬─────────┘              └────────────────────┘                            └──────────────┘
                                                  │
                                          public APIs:
                                          stats.nba.com (via nba_api)
                                          balldontlie (player metadata)
                                          videos.nba.com (mp4 clips)
```

Two processes, run side by side during the demo:

- `npm run dev` (Next.js) — the website, served at `http://localhost:3000`.
- Python skill — invoked on-demand by Claude Code; not a long-running server. Touches files only.

The website is a pure render of `state/current.json`. It auto-refreshes via SSE that watches the file for changes.

## 3. Data sources

| Need | Source |
|---|---|
| Play-by-play | `nba_api.stats.endpoints.PlayByPlayV3` (cached per game) |
| Clip URLs by stat context (bulk) | `nba_api.stats.endpoints.VideoDetailsAsset` |
| Clip URL by single event | `nba_api.stats.endpoints.VideoEventsAsset` |
| Shot detail (zones, X/Y, action type) | `nba_api.stats.endpoints.ShotChartDetail` |
| Per-game stats (used for derivations) | `nba_api.stats.endpoints.PlayerGameLogs` |
| On/off context (sanity check) | `nba_api.stats.endpoints.TeamPlayerOnOffDetails` |
| Player metadata + search | balldontlie `/v1/players?search=` |
| Player headshot | `https://cdn.nba.com/headshots/nba/latest/1040x760/<id>.png` |
| Team logo | `https://cdn.nba.com/logos/nba/<id>/global/L/logo.svg` |

stats.nba.com requires the standard headers (`User-Agent`, `Referer: https://www.nba.com/`, `Origin: https://www.nba.com`, `x-nba-stats-origin`, `x-nba-stats-token`). `nba_api` injects them. Default rate limit: 0.6-1.0 s between requests, exponential backoff on 429.

Time scope: current season `2025-26`. Spec keeps `season` parameterized so historical seasons work, but defaults are tuned for the current season.

## 4. The filter dict (the design's center of gravity)

The skill exposes a single rich filter dict. Every filter the v1 demo needs is a key in this dict. The skill prompt teaches Claude how to translate natural language into the dict; the Python entrypoint validates and executes.

```python
{
  # Subject of the play
  "player":   "LeBron James" | None,
  "team":     "LAL" | None,

  # Action type
  "event_type":   ["FG3M","FG3A","FGM","FGA","FTM","FTA",
                   "AST","BLK","STL","TOV","OREB","DREB","REB","PF","PFD"]
                  | str | None,                                  # accepts single or list
  "shot_made":    bool | None,
  "tov_subtype":  ["bad pass","lost ball","offensive foul",
                   "3-second","5-second","shot clock"] | str | None,
  "foul_subtype": ["shooting","personal","offensive",
                   "loose ball","technical","flagrant"] | str | None,
  "rebound_type": "off"|"def"|"team" | None,

  # Shot detail
  "shot_zone":         ["Restricted Area","In The Paint (Non-RA)","Mid-Range",
                        "Left Corner 3","Right Corner 3","Above the Break 3",
                        "Backcourt"] | str | None,
  "shot_zone_area":    "Left Side(L)"|"Left Side Center(LC)"|"Center(C)"
                       |"Right Side Center(RC)"|"Right Side(R)"|"Back Court(BC)" | None,
  "shot_zone_range":   "Less Than 8 ft."|"8-16 ft."|"16-24 ft."|"24+ ft."
                       |"Back Court Shot" | None,
  "shot_distance_min": int | None,
  "shot_distance_max": int | None,
  "shot_action":       ["layup","driving layup","floater","dunk","alley-oop",
                        "putback","tip","jumper","pullup","step-back",
                        "fadeaway","turnaround","hook","catch-and-shoot",
                        "running"] | str | None,
  "dribble_range":     "0 Dribbles"|"1 Dribble"|"2 Dribbles"
                       |"3-6 Dribbles"|"7+ Dribbles" | None,
  "touch_time":        "<2 Seconds"|"2-6 Seconds"|"6+ Seconds" | None,
  "defender_distance": "0-2 Very Tight"|"2-4 Tight"
                       |"4-6 Open"|"6+ Wide Open" | None,
  "shot_clock_range":  "24-22"|"22-18 Very Early"|"18-15 Early"
                       |"15-7 Average"|"7-4 Late"|"4-0 Very Late" | None,

  # Shot context
  "assisted":     bool | None,
  "blocked":      bool | None,
  "blocked_by":   "Rudy Gobert" | None,
  "and_one":      bool | None,
  "assisted_by":  "Anthony Davis" | None,
  "defended_by":  "Rudy Gobert" | None,

  # Possession context (PBP-derived)
  "fast_break":     bool | None,
  "second_chance":  bool | None,
  "off_turnover":   bool | None,

  # On-court / off-court
  "on_court_teammates":  ["Austin Reaves","Rui Hachimura"] | None,
  "off_court_teammates": ["Anthony Davis"] | None,
  "on_court_opponents":  ["Alperen Sengun"] | None,
  "off_court_opponents": ["Fred VanVleet"] | None,

  # When
  "season":        "2025-26",
  "season_type":   "Regular Season"|"Playoffs"|"Play In"|"All Star",
  "series":        "current" | None,                # auto-fills date range
  "date_from":     "2026-04-01" | None,
  "date_to":       "2026-04-25" | None,
  "last_n_games":  int | None,
  "vs_team":       "HOU" | None,
  "game_id":       "0022501234" | None,

  # Game context
  "location":             "Home"|"Road" | None,
  "outcome":              "W"|"L" | None,
  "period":               1|2|3|4 | "OT" | list | None,
  "game_segment":         "First Half"|"Second Half"|"Overtime" | None,
  "clutch":               "Last 5 Min"|"Last 4 Min"|"Last 3 Min"|"Last 2 Min"
                          |"Last 1 Min"|"Last 30 Sec"|"Last 10 Sec" | None,
  "ahead_behind":         "Ahead"|"Behind"|"Tied"
                          |"Behind or Tied"|"Ahead or Tied" | None,
  "point_diff_max":       int | None,
  "score_margin_at_least":int | None,

  # Result shaping
  "limit":     int (default 50),
  "order":     "chronological"|"recency"|"random" (default "recency"),
  "split_by":  { <one filter key>: <value> } | None,    # generic on-the-fly compare
}
```

### Filter execution pipeline

1. **Validate** the dict against a Pydantic schema. Coerce single values to lists where multi-valued.
2. **Resolve** human strings to NBA IDs: `player`, `team`, `vs_team`, `assisted_by`, `defended_by`, `blocked_by`, `on/off_court_*`. Uses balldontlie `/players?search=` + an on-disk cache (`cache/lookups.json`).
3. **Resolve `series: "current"`** if set: find the most recent in-progress or completed playoff series between `team` and `vs_team`; fill `date_from`/`date_to` from that series window.
4. **Pre-filter via API.** Push down everything natively supported:
   - `player`, `team`, `vs_team`, `season`, `season_type`, `last_n_games`, `date_from/to`, `location`, `outcome`, `period`, `clutch`, `ahead_behind`, `point_diff_max`, `event_type` (one of) → params on `VideoDetailsAsset`.
   - For shot-detail filters → use `ShotChartDetail` instead of `VideoDetailsAsset`, then pivot to clips by `(GAME_ID, GAME_EVENT_ID)`.
5. **Post-filter from PBP.** Fetch `PlayByPlayV3` once per affected `GameID` (cached). Reconstruct lineup state per event from substitution rows. Drop candidates that don't match:
   - `on_court_teammates` / `off_court_teammates` / `on_court_opponents` / `off_court_opponents`
   - `tov_subtype` / `foul_subtype` (regex match on description)
   - `assisted` / `assisted_by` / `blocked_by` (PLAYER2_ID, PLAYER3_ID)
   - `and_one` (made FGM + shooting foul on defender + made FT in same possession)
   - `fast_break` / `second_chance` / `off_turnover` (possession-context tags)
   - `shot_action` (regex over `ACTION_TYPE` if shot, otherwise skip)
6. **Resolve clip URLs.** Prefer `videoUrls.lurl` from the bulk `VideoDetailsAsset` response. Fall back to per-event `VideoEventsAsset` for survivors missing a URL.
7. **Auto-stats from result set.** Computed deterministically from the surviving plays:
   - For shot events: makes / attempts, FG%.
   - For TOV with `tov_subtype`: count + share of all TOVs in the wider filter (rerun without sub-type to denominator).
   - For AST: count + top assist target.
   - Always: count of plays, count of unique games, date span.
8. **`split_by`.** If set, run steps 4-7 twice — once with the split filter set, once with it explicitly inverted (`null` for absence-style filters; complement for enumerated values). Produce `view: "split"`.
9. **Write state.** `state/current.json` (atomic temp+rename) and append a snapshot to `state/queries/{ts}.json`.

### Caching

- `cache/pbp/{game_id}.json` — `PlayByPlayV3` raw response. Final games never change.
- `cache/shotchart/{player_id}-{season}-{season_type}.json` — refreshed daily.
- `cache/lookups.json` — player/team name → ID.
- `cache/video/{game_id}-{event_id}.json` — single-event resolution.

## 5. The skill

One skill: `.claude/skills/nba-search/SKILL.md`.

```
---
name: nba-search
description: Search NBA plays for the current season with rich filters and auto-computed stats. Triggers on any natural-language NBA query: a player and an action ("LeBron turnovers"), shot filters ("Tatum corner threes"), on-court context ("Avdija when Wemby off"), or comparisons ("Jokic in clutch vs not").
---
```

Body teaches Claude:
- The filter dict shape (copied from §4).
- A worked example mapping table (NL → dict). At least 12 examples covering: simple player+event, clutch, on-court teammates, on-court opponents (the use case), shot zones, shot actions, sub-types (bad pass), comparisons via `split_by`, series (`series: "current"`), date ranges, last-N-games, defender filters.
- The invocation: `python -m lib.nba_search '<json-dict>'` from repo root. Skill writes the URL after running.
- Hard rules: never invent a filter key not in the dict; resolve human nicknames to canonical names ("Wemby" → "Victor Wembanyama") before calling.

## 6. UI

Single-page Next.js 16 app, App Router. Reads `state/current.json` server-side and streams updates to the client over SSE that watches the file for mtime changes.

### Layout

- **Slim header**: `title` string + active filter chips (read from `state.filters`). No nav, no history.
- **Left rail (~30%)**: stat answer panel.
  - Big number / percentage (FG%, count, etc.).
  - Supporting numbers below (e.g., makes/attempts split, share of TOVs).
  - Player headshot row (subject + relevant teammates/opponents).
- **Right area (~70%)**: video grid.
  - Highlighted clip auto-plays (muted, looped).
  - Cards: thumbnail, description, game date, clock. Click a card to swap which is highlighted.
  - Hover: short preview. Click description: jump to full clip. Optional "next" keyboard nav.
- **Empty state**: dark splash, "Run a skill in Claude Code to populate this view" + 2-3 example commands the skill supports.

### View modes (set by the skill)

- `view: "plays"` — header + stat rail + video grid. Default.
- `view: "stats"` — full-width stat dashboard, no videos. Used when the filter pulls so many events the videos add no value.
- `view: "split"` — two columns side-by-side, each with its own stat panel + video grid. Used when `split_by` is set.

### Aesthetic

Dark theme, slightly editorial. Reference: The Athletic + Linear. Generous whitespace, tabular nums for stats, thin dividers, no decorative gradients. Inter for UI text, JetBrains Mono for stats. Built on Tailwind + shadcn/ui primitives.

## 7. Repo layout

```
NbaVideoAI/
├── README.md
├── pyproject.toml                    # Python deps: nba_api, pydantic, requests, python-dotenv
├── package.json                      # Next.js + Tailwind + shadcn
├── .claude/
│   └── skills/
│       └── nba-search/
│           └── SKILL.md
├── lib/                              # Python — the data engine
│   ├── nba_search.py                 # entrypoint: takes JSON dict, writes state
│   ├── filters.py                    # dict schema + endpoint mapping + post-filter logic
│   ├── pbp_lineup.py                 # reconstruct on-court state from PBP substitutions
│   ├── lookups.py                    # name → ID resolution (balldontlie + cache)
│   ├── video.py                      # VideoDetailsAsset + VideoEventsAsset wrappers
│   ├── stats.py                      # auto-stat computation from result set
│   └── series.py                     # resolve `series: "current"`
├── web/                              # Next.js
│   ├── app/
│   │   ├── page.tsx                  # canvas
│   │   ├── api/state/route.ts        # SSE endpoint reading state/current.json
│   │   └── layout.tsx
│   ├── components/
│   │   ├── stat-panel.tsx
│   │   ├── play-card.tsx
│   │   ├── play-grid.tsx
│   │   ├── filter-chips.tsx
│   │   └── empty-state.tsx
│   ├── lib/state.ts                  # state schema (matches Python writes)
│   └── ...                           # tailwind, shadcn, etc.
├── state/
│   ├── current.json                  # latest result (gitignored except .gitkeep)
│   └── queries/                      # snapshots (gitignored)
├── cache/                            # disk cache (gitignored)
└── docs/
    ├── research/nba-api-inventory.md
    └── superpowers/specs/2026-04-26-nba-video-search-demo-design.md
```

## 8. Out of scope (v1)

- A "scouting report" generator (user explicitly excluded).
- Lineup heat maps and shot charts as visualizations (data is fetched but rendered as text/numbers; v2 adds a shot map view).
- Authentication / multi-user / hosted deployment. Local-only.
- Historical seasons beyond 2025-26 — works in principle, defaults are tuned for current.
- Live betting odds, salaries, injuries from balldontlie paid tier.
- Pre-shot pass count, screener identity, PnR tagging — not in public APIs.

## 9. Open implementation questions (resolve during plan)

- **Defender distance per individual play.** `LeagueDashPlayerPtShot` exposes the bucket as a season-aggregate filter, not per event. Confirm whether `videodetails`/Synergy responses include a per-play defender-distance value; if not, the `defender_distance` filter degrades to "this player's plays in the season-aggregate bucket" with a UI note.
- **`split_by` invert semantics for list filters.** "Wemby on" inverted = "Wemby off" is clear. "Period: 4" inverted = "Periods 1-3 + OT" needs to be encoded. Spec the inversion table in `filters.py`.
- **Rate-limit budget for a single query.** A query touching 5 distinct games costs roughly: 1 `VideoDetailsAsset` + 5 `PlayByPlayV3` + (worst case) 5x `VideoEventsAsset` fallbacks. Budget ~12s end-to-end on a cold cache. Document if a query crosses 30 games (then we either cap `limit` lower or batch with longer waits).

## 10. Demo acceptance test

The use case the design must satisfy end-to-end:

> "Show me Deni Avdija finishing in the paint this series against San Antonio when Wembanyama is on/off the court."

Expected behavior:
1. Skill fires.
2. Filter dict resolves `series: "current"` to the active POR-SAS playoff window.
3. Pipeline pulls Avdija's paint FGAs in those games, post-filters by Wemby on-floor state, computes FG% per side.
4. State writes view `split`, two panels populated (~10-20 clips total).
5. Website refreshes; user sees both panels with stats and clips, both clip sets playable.

If this test passes the demo is real. Everything else is a slice of the same machinery.
