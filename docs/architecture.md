# Architecture (living document)

See README for the high-level diagram. Sections to fill in as we build:

- Data sources: typed Bet365 lines ([ADR-0002](adr/0002-odds-data-provider.md)) and hoopR player box scores ([ADR-0006](adr/0006-player-stats-source.md))
- Provider abstraction (`OddsProvider`) and data freshness model
- Data model: events, markets, odds snapshots, recommendation snapshots
- Analytics pipeline: minutes and rate projection -> stat distribution -> adjustments -> edge ([ADR-0003](adr/0003-statistical-methodology-v0.md))
- API surface and OpenAPI-generated client
- Future: auth, saved slips, sharing, mobile client
