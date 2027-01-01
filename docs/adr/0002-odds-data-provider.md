# ADR-0002: Odds data provider and abstraction

- **Status:** Accepted
- **Date:** 2026-11-07, updated 2026-12-31

## Context
We want NBA props odds, ideally Bet365, without scraping or violating terms.

## Options considered
- **Odds-API.io:** lists Bet365 incl. player props; no free tier currently (cheapest plan ~GBP 49/mo); terms restrict redistribution of raw data.
- **The Odds API:** free plan includes current odds; NBA player props via the per-event endpoint; cost is markets x regions credits per call; historical data paid-only (not needed). Bet365 NBA prop coverage **unverified**; props reportedly cover mainly US bookmakers.
- **Mock/recorded data:** free, deterministic; used for early development and tests.
- **Manual CSV import:** compliant fallback.

## Research result (R-1, 2026-12-31)
- The Odds API lists Bet365 only as `bet365_au`, on paid plans, covering AFL and NRL head-to-head, spreads and totals ([bookmaker list](https://the-odds-api.com/sports-odds-data/bookmaker-apis.html)). It cannot supply Bet365 NBA lines.
- A web search found no free, clearly licensed feed of Bet365 NBA player props. Third-party resellers either keep props on paid plans or have unclear data rights; their terms were not reviewed.
- Bet365's own terms on automated collection were not reviewed.

## Decision
- **Users type in the Bet365 line and odds they see.** No scraping.
- An automatic feed from other books is optional and deferred. Before adding one, confirm that the free tier includes NBA player props.
- Provider data stays behind the `OddsProvider` interface, labeled with bookmaker, source and time. The mock provider remains for development and tests.
- The backend never serves a raw provider feed. We do not use deep links to sportsbooks.

## Consequences
- Free, and every rated line is one the user can actually see.
- Typing takes effort. Screenshot reading can be considered once typed entry works.
- There is no historical Bet365 data, so profit cannot be backtested. It can only be judged from lines saved from now on.
