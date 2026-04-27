# NBA Data Surface Inventory (`nba_api` + `balldontlie`)

Reference for picking which filters the NbaVideoAI demo app exposes.
All `nba_api` classes live under `nba_api.stats.endpoints`; instantiate with parameters listed
below and call `.get_data_frames()` (or `.get_dict()`) to read results.

---

## 1. `nba_api` endpoints by use case

### Play-by-play
| Class | Purpose | Key params | Notable response columns |
|---|---|---|---|
| `PlayByPlayV3` | Modern PBP for a single game (preferred). | `GameID`, `StartPeriod`, `EndPeriod` | `actionId`, `actionNumber`, `clock`, `period`, `teamId`, `personId`, `actionType`, `subType`, `description`, `xLegacy`, `yLegacy`, `shotDistance`, `shotResult`, `isFieldGoal`, `scoreHome`, `scoreAway`, **`videoAvailable`** |
| `PlayByPlayV2` | Legacy PBP (still works, richer for older seasons). | `GameID`, `StartPeriod`, `EndPeriod` | `EVENTNUM`, `EVENTMSGTYPE`, `EVENTMSGACTIONTYPE`, `PERIOD`, `WCTIMESTRING`, `PCTIMESTRING`, `HOMEDESCRIPTION`, `NEUTRALDESCRIPTION`, `VISITORDESCRIPTION`, `SCORE`, `PLAYER1_ID`/`PLAYER2_ID`/`PLAYER3_ID` |
| `PlayByPlay` | Original v1, mostly superseded. | `GameID`, `StartPeriod`, `EndPeriod` | as v2 |

`EVENTMSGTYPE` legend (v2): 1=Made FG, 2=Missed FG, 3=FT, 4=Rebound, 5=Turnover, 6=Foul, 7=Violation, 8=Sub, 9=Timeout, 10=Jump ball, 11=Ejection, 12=Period start, 13=Period end, 18=Replay/instant.

### Video clip retrieval
| Class | Purpose | Key params |
|---|---|---|
| `VideoEventsAsset` | Get the clip for **one specific play** (the GameID + EventID pair from PBP). | `GameID` (required), `GameEventID` |
| `VideoDetailsAsset` | Bulk-query video for a player/team filtered by stat context (e.g. "all of LeBron's blocks vs BOS in the 4th"). | `PlayerID`, `TeamID`, `Season`, `SeasonType`, `ContextMeasure` (PTS/FGM/FGA/FG3M/AST/STL/BLK/TOV/REB/OREB/DREB/PF/PFD), plus the full filter set: `LastNGames`, `Month`, `Period`, `OpponentTeamID`, `Outcome`, `Location`, `RangeType`, `SeasonSegment`, `VsConference`, `VsDivision`, `DateFrom`, `DateTo`, `StartPeriod`, `EndPeriod`, `StartRange`, `EndRange`, `GameID`, `LeagueID`, `AheadBehind`, `ClutchTime`, `ContextFilter`, `Position`, `PointDiff`, `GameSegment`, `RookieYear` |
| `VideoStatus` | Per-game flag indicating whether video assets exist. | `GameDate`, `LeagueID` -> `GAME_ID`, `GAME_DATE`, `VISITOR_TEAM_ID`, `HOME_TEAM_ID`, `GAME_STATUS`, `IS_AVAILABLE` |

### Player stats (season + dashboards)
| Class | Purpose | Key filter params |
|---|---|---|
| `LeagueDashPlayerStats` | League-wide player season totals. | `Season`, `SeasonType`, `MeasureType` (Base/Advanced/Misc/Four Factors/Scoring/Opponent/Usage/Defense), `PerMode` (Totals/PerGame/Per36/Per48/Per100Possessions/etc.), `PaceAdjust`, `PlusMinus`, `Rank`, `LastNGames`, `Month`, `OpponentTeamID`, `Period`, `PlayerExperience`, `PlayerPosition`, `StarterBench`, `TwoWay`, `College`, `Country`, `Conference`, `Division`, `DraftPick`, `DraftYear`, `Height`, `Weight`, `GameSegment`, `Location`, `Outcome`, `SeasonSegment`, `ShotClockRange`, `VsConference`, `VsDivision`, `DateFrom`, `DateTo`, `PORound` |
| `PlayerCareerStats` | Career season-by-season splits. | `PlayerID`, `PerMode`, `LeagueID` |
| `PlayerGameLogs` (and `PlayerGameLog`) | Per-game stats for a player. | `PlayerID`, `Season`, `SeasonType`, `LastNGames`, `Location`, `Outcome`, `OpponentTeamID`, `DateFrom`, `DateTo`, `Period`, `VsConference`, `VsDivision`, `MeasureType` |
| `PlayerDashboardByGeneralSplits` | Splits (home/road, monthly, by half, by days rest, pre/post All-Star). | `PlayerID`, `Season`, `SeasonType`, `MeasureType`, `PerMode`, `LastNGames`, `Period`, `Month`, `OpponentTeamID`, `Outcome`, `Location`, `SeasonSegment`, `VsConference`, `VsDivision`, `DateFrom`, `DateTo`, `GameSegment`, `ShotClockRange` |
| `PlayerDashboardByLastNGames` / `ByYearOverYear` / `ByGameSplits` / `ByTeamPerformance` / `ByShootingSplits` | Cousin dashboards keyed on the same filter set. | same filter family |
| `PlayerEstimatedMetrics` | E_OFF_RATING, E_DEF_RATING, E_NET_RATING, E_USG_PCT, E_PIE. | `Season`, `SeasonType`, `LeagueID` |
| `LeagueDashPlayerBioStats` | Height/weight/age/draft + age-adjusted stats. | `Season`, `SeasonType`, `PerMode`, plus standard filters |

### Lineup stats
| Class | Purpose | Key params |
|---|---|---|
| `LeagueDashLineups` | Lineup-level box & advanced stats (2/3/4/5-man combos). | `GroupQuantity` (2-5), `Season`, `SeasonType`, `MeasureType` (Base/Advanced/Misc/Four Factors/Scoring/Opponent/Usage/Defense), `PerMode`, `PaceAdjust`, `PlusMinus`, `Rank`, `LastNGames`, `Month`, `OpponentTeamID`, `Period`, `Conference`, `Division`, `GameSegment`, `Location`, `Outcome`, `PORound`, `SeasonSegment`, `ShotClockRange`, `TeamID`, `VsConference`, `VsDivision`, `DateFrom`, `DateTo` -> response is the `Lineups` set with `GROUP_ID`, `GROUP_NAME`, all standard box columns + `_RANK` columns |
| `LeagueLineupViz` | Lineup viz/heatmap data. | similar filter set + `MinutesMin` |

### On / off splits
| Class | Purpose |
|---|---|
| `LeaguePlayerOnDetails` | "When player X is on the floor for team T, opp performance was…". Required: `Season`, `SeasonType`, `TeamID`, `MeasureType`, `PerMode`. Filters: standard set (`LastNGames`, `Month`, `OpponentTeamID`, `Period`, `GameSegment`, `Location`, `Outcome`, `SeasonSegment`, `VsConference`, `VsDivision`, `DateFrom`, `DateTo`, `PaceAdjust`, `PlusMinus`, `Rank`). |
| `TeamPlayerOnOffDetails` / `TeamPlayerOnOffSummary` / `TeamPlayerDashboard` | Player-level on/off splits by team. | `TeamID`, `Season`, `SeasonType`, `MeasureType`, `PerMode` + standard filters |

### Clutch stats
| Class | Purpose | Clutch-specific params |
|---|---|---|
| `LeagueDashPlayerClutch` / `LeagueDashTeamClutch` | League-wide clutch performance. | `ClutchTime` ("Last 5 Minutes" / "Last 4 Minutes" / "Last 3 Minutes" / "Last 2 Minutes" / "Last 1 Minute" / "Last 30 Seconds" / "Last 10 Seconds"), `AheadBehind` ("Ahead or Behind" / "Behind or Tied" / "Ahead or Tied"), `PointDiff` (int) - plus the full `LeagueDashPlayerStats` filter set |
| `PlayerDashboardByClutch` / `TeamDashboardByClutch` | Per-player/per-team clutch splits. Returns multiple result sets like `Last10Sec3PointTeamDashboard`, `Last1Min5PointTeamDashboard`, `OverallTeamDashboard`. | same family |

### Shot charts
| Class | Purpose | Notable response columns |
|---|---|---|
| `ShotChartDetail` | Every shot for a player/team with X/Y coords. Required: `PlayerID`, `TeamID`, `Season`, `SeasonType`, `ContextMeasure` (FGA/FGM/FG_PCT/FG3A/FG3M/PTS/etc.), `LastNGames`, `Month`, `OpponentTeamID`, `Period`, `LeagueID`, `VsConference`, `VsDivision`. Filters: `DateFrom`, `DateTo`, `GameID`, `GameSegment`, `Location`, `Outcome`, `PlayerPosition`, `RookieYear`, `SeasonSegment`. | `GAME_ID`, `GAME_EVENT_ID`, `PLAYER_ID`, `PERIOD`, `MINUTES_REMAINING`, `SECONDS_REMAINING`, `EVENT_TYPE`, `ACTION_TYPE`, `SHOT_TYPE`, `SHOT_ZONE_BASIC`, `SHOT_ZONE_AREA`, `SHOT_ZONE_RANGE`, `SHOT_DISTANCE`, `LOC_X`, `LOC_Y`, `SHOT_ATTEMPTED_FLAG`, `SHOT_MADE_FLAG`, `HTM`, `VTM`. Second result set: `LeagueAverages`. **`GAME_EVENT_ID` is the pivot to `VideoEventsAsset`.** |
| `ShotChartLineupDetail` | Same data filtered by lineup composition. | same + `GROUP_ID` |
| `LeagueDashPlayerShotLocations` / `LeagueDashTeamShotLocations` | Aggregated shot-zone splits. | standard filter set + `DistanceRange` |
| `LeagueDashPlayerPtShot` / `LeagueDashTeamPtShot` | Tracking-flavoured shot dashboards (catch-and-shoot, pull-up, etc.). | standard set + `ShotClockRange`, `DribbleRange`, `TouchTimeRange`, `CloseDefDistRange`, `GeneralRange` |

### Hustle stats
| Class | Purpose | Notable columns |
|---|---|---|
| `LeagueHustleStatsPlayer` / `LeagueHustleStatsTeam` | Season-aggregated hustle. Required: `PerMode`, `Season`, `SeasonType`, `LeagueID`. Standard filter family. | `DEFLECTIONS`, `CHARGES_DRAWN`, `SCREEN_ASSISTS`, `SCREEN_AST_PTS`, `OFF_LOOSE_BALLS_RECOVERED`, `DEF_LOOSE_BALLS_RECOVERED`, `LOOSE_BALLS_RECOVERED`, `CONTESTED_SHOTS`, `CONTESTED_SHOTS_2PT`, `CONTESTED_SHOTS_3PT`, `OFF_BOXOUTS`, `DEF_BOXOUTS`, `BOX_OUT_PLAYER_TEAM_REBS`, `BOX_OUT_PLAYER_REBS`, `BOX_OUTS` |
| `HustleStatsBoxScore` / `BoxScoreHustleV2` | Per-game hustle. | `GameID` |

### Tracking stats
| Class | Purpose | Required `PtMeasureType` |
|---|---|---|
| `LeagueDashPtStats` (player) / `LeagueDashPtTeamDefend` / `LeagueDashPtDefend` | Tracking dashboards. | `SpeedDistance`, `Rebounding`, `Possessions`, `CatchShoot`, `PullUpShot`, `Defense`, `Drives`, `Passing`, `ElbowTouch`, `PostTouch`, `PaintTouch`, `Efficiency` |
| `PlayerDashPtPass` | Passes made/received by player. | `PlayerID`, `TeamID`, season filters |
| `PlayerDashPtReb` | Rebounding chances by distance/contest. | same |
| `PlayerDashPtShots` | Returns 7 sets: `Overall`, `GeneralShooting`, `DribbleShooting`, `ShotClockShooting`, `TouchTimeShooting`, `ClosestDefenderShooting`, `ClosestDefender10ftPlusShooting`. | `PlayerID`, `TeamID`, `Season`, `SeasonType`, `PerMode` + filters |
| `PlayerDashPtShotDefend` | Defender vs shot type. | same |
| `LeagueSeasonMatchups` / `MatchupsRollup` / `BoxScoreMatchupsV3` | Defender-vs-offensive-player matchup data. | `Season`, `SeasonType`, optional `OffPlayerID`, `DefPlayerID`, `TeamID` |
| `SynergyPlayTypes` | Play-type efficiency (PnR ball-handler, isolation, post-up, spot-up, transition, etc.). Required: `LeagueID`, `PerMode` (Totals/PerGame), `PlayerOrTeam` (P/T), `SeasonType`, `SeasonYear`. Optional: `PlayType`, `TypeGrouping` (offensive/defensive). | `PLAY_TYPE`, `PERCENTILE`, `POSS_PCT`, `PPP`, `FG_PCT`, `EFG_PCT`, `SCORE_POSS_PCT`, `TOV_POSS_PCT` |

### Box scores
All take `GameID`, `StartPeriod`, `EndPeriod`, `StartRange`, `EndRange`, `RangeType`. v3 versions return cleaner JSON; v2 returns flat tables.

| Class (v2 / v3) | Purpose |
|---|---|
| `BoxScoreTraditionalV2` / `BoxScoreTraditionalV3` | PTS, REB, AST, FG/FT/3P, +/-, MIN |
| `BoxScoreAdvancedV2` / `BoxScoreAdvancedV3` | OFF_RATING, DEF_RATING, NET_RATING, AST%, AST/TO, AST_RATIO, OREB%, DREB%, REB%, TM_TOV%, EFG%, TS%, USG%, PACE, PIE |
| `BoxScoreScoringV2` / `BoxScoreScoringV3` | %FGA_2PT, %FGA_3PT, %PTS_2PT, %PTS_2PT_MR, %PTS_3PT, %PTS_FBPS, %PTS_FT, %PTS_OFF_TOV, %PTS_PAINT, %AST_2PM, %UAST_2PM, etc. |
| `BoxScoreMiscV2` / `BoxScoreMiscV3` | PTS_OFF_TOV, PTS_2ND_CHANCE, PTS_FB, PTS_PAINT, OPP_*, BLK, BLKA, PF, PFD |
| `BoxScoreFourFactorsV2` / `BoxScoreFourFactorsV3` | EFG_PCT, FTA_RATE, TM_TOV_PCT, OREB_PCT, OPP_* equivalents |
| `BoxScoreUsageV2` / `BoxScoreUsageV3` | Player USG_PCT and per-stat usage shares |
| `BoxScoreDefensiveV2` | Tracking defense (matchup mins, partial-poss FGA defended) |
| `BoxScorePlayerTrackV3` | Speed/distance/touches per player per game |
| `BoxScoreSummaryV2` / `BoxScoreSummaryV3` | Game header, line score, officials, inactives |
| `BoxScoreMatchupsV3` | Per-defender matchup minutes & stats |

---

## 2. Video endpoints in detail

### `VideoEventsAsset`
- **Input:** `GameID` (10-digit, e.g. `0022400123`) + `GameEventID` (the `EVENTNUM`/`actionId`/`GAME_EVENT_ID` from PBP or shot chart).
- **Output:** two result sets — `playlist` (one row, the event metadata) and `Meta.videoUrls` (one row, the actual mp4s).
- The `videoUrls` row contains: `uuid`, `sdur`/`mdur`/`ldur` (durations), `surl`/`murl`/`lurl` (small/medium/large mp4 URLs), `stt`/`mtt`/`ltt` (thumbnail URLs), and caption files (`vtt`, `scc`, `srt`).
- **URL pattern:** `https://videos.nba.com/nba/pbp/media/<season>/<MM>/<DD>/<gameId>/<eventId>/<uuid>_{sml,med,lrg}_{1,2}.mp4`. Embed `lurl` directly in an HTML5 `<video>` tag. Thumbnails follow the same pattern with `.jpg`.

### `VideoDetailsAsset`
- Same response shape as `VideoEventsAsset`, but you bulk-query by stat context (e.g. all of LeBron's made 3PA at home in March vs WEST). Best for "show me a reel of X."
- Required: `PlayerID`, `TeamID`. Practical-required: `Season`, `SeasonType`, `ContextMeasure`. Set `TeamID=0` for all-team if needed.
- All clutch/ahead-behind/range filters from the master list apply.

### `VideoStatus`
- Single-game availability check. Use before assuming `videoAvailable=1` rows actually resolve.

---

## 3. `balldontlie` API (gap-filler)

Auth: `Authorization: <API_KEY>` header. Cursor pagination via `meta.next_cursor`, `per_page` max 100. Tiers: **Free** (5 req/min), **ALL-STAR** ($9.99/mo, 60/min), **GOAT** ($39.99/mo, 600/min, 48hr free trial).

| Endpoint | Tier | Filters | Notes / Gap filled |
|---|---|---|---|
| `GET /v1/teams` (+ `/teams/<id>`) | Free | `division`, `conference` | Quick team metadata. |
| `GET /v1/players` (+ `/players/<id>`) | Free | `search`, `first_name`, `last_name`, `team_ids[]`, `player_ids[]`, `cursor`, `per_page` | Includes height, weight, jersey, college, country, draft year/round/pick, current team. Easier than `CommonAllPlayers`. **No headshots in payload** — fetch via `https://cdn.nba.com/headshots/nba/latest/1040x760/<PLAYER_ID>.png`. |
| `GET /v1/players/active` | ALL-STAR | same | Filters out retired/inactive. |
| `GET /v1/games` (+ `/games/<id>`) | Free | `dates[]`, `seasons[]`, `team_ids[]`, `postseason`, `start_date`, `end_date` | Schedule + final scores by quarter, status, period, time, bonus, timeouts. |
| `GET /v1/box_scores` / `/box_scores/live` | GOAT | `date` | Live-day box scores (real-time). |
| `GET /v1/stats` | ALL-STAR | `player_ids[]`, `game_ids[]`, `dates[]`, `seasons[]`, `postseason`, `start_date`, `end_date`, `period` | Per-game player stats. |
| `GET /v1/season_averages/<category>` | GOAT | `season`, `season_type` (regular/playoffs/ist), `player_ids[]` | Categories: `general`, `clutch`, `defense`, `shooting`, `playtype`, `tracking`, `hustle`, `shotdashboard`. With `type` (base/advanced/usage/scoring). Much simpler than the `LeagueDash*` family. |
| `GET /v1/team_season_averages/<category>` | GOAT | `team_ids[]` + season | Team-level mirror. |
| `GET /v1/stats/advanced`, `/v2/stats/advanced` | GOAT | `period`, etc. | PIE, ratings, hustle metrics in one call (since 2015). |
| `GET /v1/leaders` | GOAT | `stat_type` (pts/ast/reb/stl/blk/min/tov/eff/fg_pct/fg3_pct/ft_pct/...), `season`, `season_type` | League leaders. |
| `GET /v1/standings` | GOAT | `season` | Standings with conf/div + home/road records. |
| `GET /v1/lineups` | GOAT | `game_ids[]` | Starter/bench by game. **2025+ only.** |
| `GET /v1/plays` | GOAT | `game_id` | Play-by-play with coords + participants. **2025+ only.** |
| `GET /v1/player_injuries` | ALL-STAR | `team_ids[]`, `player_ids[]` | Injury report. |
| `GET /v2/odds`, `/v2/odds/player_props` | GOAT | `dates`, `game_ids`, `player_id`, `prop_type`, `vendors` | Real-time betting odds. |
| `GET /v1/contracts/{teams,players,aggregates}` | GOAT | `team_id` / `player_id`, `season` | Salaries / cap. |

**Where balldontlie wins over `nba_api`:** simpler season-average shape, active-player filtering, injury report, standings without scraping, betting odds, contracts, friendlier rate limits with a paid key. **Where it loses:** no shot charts with X/Y, no video URLs, no event-level filters, lineup/PBP only since 2025.

---

## 4. Unified filter taxonomy for the app

| Group | Filters |
|---|---|
| **Temporal** | `Season` ("YYYY-YY"), `SeasonType` (Regular Season / Playoffs / Pre Season / All Star / Play In), `DateFrom`, `DateTo`, `Month` (1-12, league month), `LastNGames` (0=all), `SeasonSegment` (Pre All-Star / Post All-Star), `PORound` (1-4), `RookieYear` |
| **Game context** | `Location` (Home/Road), `Outcome` (W/L), `GameSegment` (First Half / Second Half / Overtime), `Period` (1-4, 5+=OT), `ShotClockRange` (24-22 / 22-18 Very Early / 18-15 Early / 15-7 Average / 7-4 Late / 4-0 Very Late / Off), `ClutchTime` (Last 5/4/3/2/1 Min / Last 30/10 Sec), `AheadBehind` (Ahead or Behind / Behind or Tied / Ahead or Tied), `PointDiff` (int), `RangeType`/`StartRange`/`EndRange` (PBP slicing) |
| **Player** | `PlayerID`, `PlayerPosition` (G/F/C/G-F/F-G/F-C/C-F), `PlayerExperience` (Rookie/Sophomore/Veteran), `StarterBench`, `TwoWay`, `Height`, `Weight`, `College`, `Country`, `DraftYear`, `DraftPick`, `Position` (video endpoint), on/off teammate via `LeaguePlayerOnDetails`, `OffPlayerID`/`DefPlayerID` (matchups) |
| **Event / shot** | `EVENTMSGTYPE` (PBP), `actionType`/`subType` (PBP v3), `ContextMeasure` (FGM/FGA/FG3M/FG3A/PTS/AST/STL/BLK/REB/OREB/DREB/TOV/PF/PFD), `SHOT_ZONE_BASIC` (Restricted Area / In The Paint (Non-RA) / Mid-Range / Left Corner 3 / Right Corner 3 / Above the Break 3 / Backcourt), `SHOT_ZONE_AREA` (Left/Right/Center side), `SHOT_ZONE_RANGE` (8 ft / 16 ft / 24 ft / 24+), `SHOT_DISTANCE`, `SHOT_TYPE` (2PT/3PT), assisted-by via `PLAYER2_ID` in PBP |
| **Team** | `TeamID`, `OpponentTeamID`, `Conference` (East/West), `Division`, `VsConference`, `VsDivision` |
| **Advanced splits** | `StarterBench`, days rest (derive from gamelog), back-to-back flag (derive), `MeasureType` (Base/Advanced/Misc/Four Factors/Scoring/Opponent/Usage/Defense), `PerMode` (Totals/PerGame/Per36/Per48/Per40/PerMinute/PerPossession/PerPlay/Per100Possessions/Per100Plays), `PaceAdjust` (Y/N), `PlusMinus` (Y/N), `Rank` (Y/N), `GroupQuantity` (lineups, 2-5), tracking `PtMeasureType`, synergy `PlayType` + `TypeGrouping` |

---

## 5. Practical gotchas

- **Headers required.** `stats.nba.com` rejects bare requests. `nba_api` injects defaults (`User-Agent`, `Referer: https://www.nba.com/`, `Origin: https://www.nba.com`, `x-nba-stats-origin: stats`, `x-nba-stats-token: true`, `Accept-Language: en-US,en;q=0.9`). If wrapping it in a server, preserve them.
- **Rate limiting / blocks.** No published limit; in practice ~5-10 req/sec from one IP triggers 429s and IP bans. Add 0.6-1.0 s between calls, retry with backoff on 429/503/timeouts. `nba_api` requests timeout after 30 s by default — bump for `LeagueDash*` calls. From cloud IPs (AWS/GCP) bans are common; balldontlie is the safer remote option.
- **Season string.** Always `"YYYY-YY"` (e.g. `"2025-26"` for the season starting Oct 2025). Single-year `"YYYY"` form is only accepted by `SynergyPlayTypes` and a couple of others. `SeasonType` strings must match exactly: `"Regular Season"`, `"Pre Season"`, `"Playoffs"`, `"All Star"`, `"PlayIn"`. Playoffs require `SeasonType="Playoffs"` — most regular-season filters silently return empty otherwise.
- **GameID format.** 10 chars, zero-padded. Prefix encodes type: `001` Pre, `002` Regular, `003` All-Star, `004` Playoffs, `005` Play-In, `006` IST/NBA Cup. Example: `"0022500123"`.
- **Video coverage.** PBP v3 has a per-row `videoAvailable` flag (1/0). Many older seasons (pre-2014) and most pre-season games return 0. Substitutions, timeouts, period markers, and most violations have no clip. Always check the flag before calling `VideoEventsAsset`. `VideoStatus` gives game-level availability.
- **v2 vs v3 box scores.** v3 returns nested JSON (statistics objects per player); v2 is flat. Pick one and stick to it — column names differ (`pointsTotal` vs `PTS`, etc.).
- **`nba_api` response handling.** `.get_data_frames()` returns `list[pd.DataFrame]` in the order of `data_sets`; multi-set endpoints (e.g. `PlayerDashPtShots` with 7 sets, shot chart with 2) need indexed access — name them via `endpoint_obj.<set_name>.get_data_frame()`.
- **Tracking/Synergy availability.** Only seasons since 2013-14 (tracking) and 2015-16 (synergy) — older requests return empty. Hustle stats start 2015-16.
- **Headshots** are not in either API. Use `https://cdn.nba.com/headshots/nba/latest/1040x760/<PLAYER_ID>.png` (also `260x190` size). Team logos: `https://cdn.nba.com/logos/nba/<TEAM_ID>/global/L/logo.svg`.
- **Time zones.** `GAME_DATE` from stats.nba.com is ET. Filter `DateFrom`/`DateTo` are inclusive ET.

---

### Suggested minimal endpoint set for the demo

For a Claude-Code-driven NBA video + stats app, ten endpoints cover ~95% of demos:
`PlayByPlayV3`, `VideoEventsAsset`, `VideoDetailsAsset`, `ShotChartDetail`, `LeagueDashPlayerStats`, `LeagueDashPlayerClutch`, `LeagueDashLineups`, `BoxScoreTraditionalV3`, `BoxScoreAdvancedV3`, `PlayerGameLogs`. Augment with balldontlie `/players` (search + bio), `/standings`, and `/player_injuries` for UX polish.
