# Backend

FastAPI service. Run all commands from this `backend/` folder.

```powershell
uv sync                                   # create .venv with Python 3.12 and install deps
uv run pytest                             # run tests
uv run ruff check .                       # lint
uv run ruff format .                      # auto-format
uv run uvicorn app.main:app --reload      # run the server
```

Then open http://127.0.0.1:8000/health and http://127.0.0.1:8000/docs.

## Layout
- `app/main.py`: builds the FastAPI app
- `app/config.py`: settings from environment variables / `.env`
- `app/api/`: HTTP routes
- `app/db.py`: database engine and table models
- `app/data/`: stats ingestion (`uv run python -m app.data.ingest`)
- `app/analytics/`: projection model and backtest (`uv run python -m app.analytics.backtest`,
  add `--tune` to search the settings again). Results: [docs/backtest.md](../docs/backtest.md)
- `app/data/daily.py`: the daily job (`uv run python -m app.data.daily`): ingest, then save
  today's suggestions. Scheduled by `.github/workflows/daily.yml`, which needs the
  `DATABASE_URL`, `MIGRATION_DATABASE_URL` and `SUPABASE_CA_CERT` repository secrets.
- `app/providers/`: odds data behind the `OddsProvider` interface (mock for now)
- `tests/`: pytest tests
