# ADR-0005: Database access and migrations

- **Status:** Accepted
- **Date:** 2026-11-09, updated 2027-01-01

## Context
Sprint 1 needs persistent storage for odds snapshots and recommendation records. We want
reproducible local setup and versioned schema changes.

## Decisions
- **Local Postgres runs in Docker Compose; the backend runs natively with uv** (option C).
  A backend Dockerfile is added when we deploy (issue #10). Options considered: Postgres-only
  in Docker, both in Docker now, or Postgres now and backend later.
- **Synchronous SQLAlchemy 2 with psycopg 3.** Simpler to learn and test; V1 traffic is small.
  Async (asyncpg) was rejected as extra complexity with no V1 benefit and can be revisited.
- **Alembic for migrations**, in `backend/migrations/`, using the same engine and `DATABASE_URL`
  as the app. The baseline migration is intentionally empty.
- **Host port is configurable** via `POSTGRES_PORT` (default 5432) because 5432 may be taken.

## Hosted database (added 2027-01-01)
- **Supabase (free plan) holds the real data.** Local Docker Postgres stays for development and
  tests, so `backend/.env` points at the local database.
- **Only Postgres is used.** The Data API is off, and the frontend never connects to Supabase.
- **Two logins.** `postgres` (admin) runs migrations only. The app and ingest use `slip_app`,
  which can select, insert and update, but cannot change tables,
  and can delete only from `suggestions`.
- **Connection:** session pooler, port 5432, `sslmode=verify-full`, with the Supabase CA
  certificate in `%APPDATA%\postgresql\root.crt`.
- **Limits:** 500 MB, the project pauses after a week without activity, and there are no
  automatic backups. Stats can be downloaded again; typed prices and saved suggestions will
  need an export.

## Consequences
- Credentials live only in git-ignored `.env` files; the database is bound to 127.0.0.1.
- Tables are keyed on hoopR ids (see `backend/app/db.py`), so ingestion can be re-run.
- `docker compose down -v` deletes all local data; hosted databases need their own backup plan.