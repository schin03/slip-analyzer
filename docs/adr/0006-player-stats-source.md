# ADR-0006: Player stats data source

- **Status:** Accepted
- **Date:** 2026-12-31, updated 2027-01-01

## Context
The model needs past and current-season player game logs. The data must be free (a project constraint) and reliable.

## Options considered
- **`nba_api` (NBA.com):** free, but [NBA.com's terms](https://www.nba.com/termsofuse) say its statistics may not be used in connection with any gambling activity. Developers also report that it blocks cloud servers.
- **balldontlie:** its [terms](https://www.balldontlie.io/terms) allow wagering products, storage and model training. Player game stats and injuries need the $9.99/month tier.
- **hoopR data (ESPN-sourced):** free season files from [sportsdataverse](https://github.com/sportsdataverse/sportsdataverse-data/releases/tag/espn_nba_player_boxscores). The [repository](https://github.com/sportsdataverse/hoopR-nba-data) is licensed CC BY 4.0.

## Decision
Use the hoopR `player_box` season files for history and current-season data, with attribution.

## Checks run (2026-12-31)
| Season | Rows | Games | Latest game | Team-games where player points differ from team score |
|---|---|---|---|---|
| 2025 (2024-25) | 35,250 | 1,324 | 2025-06-22 | 0 (all-star rows excluded) |
| 2026 (2025-26) | 34,883 | 1,326 | 2026-06-13 | 7, all Chicago, 2025-11-29 to 2026-03-05 |
| 2027 (2026-27) | 12,976 | 497 | 2026-12-30 | 0 |

No duplicate player-game rows were found. Individual stat lines were not compared with a second source.

## Rules for ingestion
- File URL: `https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_player_boxscores/player_box_{season}.parquet`, where `season` is the year the season ends.
- Games, including upcoming ones, come from the schedule files: `https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_schedules/nba_schedule_{season}.parquet`.
- Skip rows with no `athlete_id`. The 2026 file has 33 anonymous Chicago rows filled with zeros, a likely cause of the score differences above.
- Keep only the 30 NBA teams (ids 1-30). All-star and exhibition rows are marked as regular season (`season_type` 2).
- `season_type`: 2 = regular season, 3 = playoffs, 5 = play-in.
- `did_not_play` rows have empty stats. Some rows marked as played also have empty or zero minutes.
- Each season file is under 1 MB, so the current season can be downloaded again in full and upserted on (`game_id`, `athlete_id`).

## Consequences
- ESPN's own terms for the underlying data have **not** been reviewed. Revisit before a public launch.
- A volunteer project can stop or lag. Show the latest game date in the UI and keep ingestion behind one module so the source can be swapped.
- No free forward-looking injury feed has been confirmed, so injuries start as a manual flag.
