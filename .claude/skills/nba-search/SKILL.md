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
