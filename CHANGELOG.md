# Changelog

All notable changes are documented here. Format based on [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- Daily job that suggests singles and 2-leg parlays with minimum odds, `GET /picks/today`, and a picks page.
- Projection model for points, rebounds, assists, threes and PRA, with a walk-forward backtest ([results](docs/backtest.md)).
- Tables for teams, games, players and player game stats, with a re-runnable hoopR ingest command.
- Hosted Supabase setup recorded in ADR-0005.
- GitHub Actions CI: backend (ruff, Alembic migrations, pytest against a Postgres service) and frontend (lint, build) jobs.
- Dependabot weekly updates for GitHub Actions, npm, and uv, with minor and patch updates grouped.
- Project workflow: issue templates, PR template, labels and milestones.
- Architecture decision records ADR-0001 to ADR-0004.
- README with disclaimers and planned stack.
- Backend skeleton: FastAPI app, `/health`, settings, pytest and ruff config.
- `OddsProvider` interface and deterministic mock provider.
- PostgreSQL via Docker Compose (configurable host port), SQLAlchemy engine, and Alembic baseline migration.
- Frontend skeleton: Vite, React, TypeScript, Tailwind v4, dark theme, header, footer disclaimers, and data-freshness chip.
- Backend status chip that calls `GET /health` using the `VITE_API_URL` setting.

### Changed
- Data sources decided: Bet365 lines are typed in (ADR-0002) and player stats come from hoopR (ADR-0006).
- Methodology revised to project player stats and rate any line (ADR-0003).

### Removed
- Leftover boilerplate: IDE settings, one-time setup script, placeholder docs and the Vite favicon.

### Fixed
- Database connection attempts now time out after 5 seconds instead of hanging.
- `frontend/src/lib/api.ts` was silently ignored by a `lib/` rule in `.gitignore` and never committed; it is now tracked.