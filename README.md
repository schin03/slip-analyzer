# NBA Slip Analyzer
[![CI](https://github.com/schin03/slip-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/schin03/slip-analyzer/actions/workflows/ci.yml)

An open-source, **analysis and education** tool for exploring NBA player props and game lines. It surfaces statistical "leans" with transparent, human-readable reasoning, and shows how pairing two picks changes payout, probability, and risk.

> **Status:** Sprint 0 (project skeleton): backend, mock odds provider, database baseline, frontend skeleton, and CI are done; data-source research and deployment are next. No product features yet. See [`docs/sprints/`](docs/sprints/) and the [GitHub Project board](../../projects).
## Disclaimer (please read)

- This project is for **informational and educational purposes only**. It is **not gambling advice**.
- It **does not place bets, process money, or link to wagering**.
- Odds change quickly and may be stale. Every number in the UI shows its source and freshness.
- **No outcome is guaranteed.** Estimated probabilities are model outputs, not certainties, and sportsbook markets are hard to beat.
- You must be of legal gambling age in your jurisdiction to bet. If gambling is causing harm, please contact a local support service.

## Planned stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | Vite + React + TypeScript + Tailwind | Simple, fast; skills transfer to React Native later |
| Backend | Python 3.12 + FastAPI | Typed, auto-generated OpenAPI docs |
| Database | PostgreSQL (Docker locally) | Good for time-series odds snapshots; auth-ready later |
| Odds data | The Odds API (free tier) behind a provider interface | Swappable; Bet365 availability still being verified |
| Analytics | Transparent rules-based scoring | ML deferred until the rules version is measurable |

Decisions are recorded in [`docs/adr/`](docs/adr/).

## Architecture (planned)

```
React dashboard  -->  FastAPI  -->  analytics (rules engine)
                          |              |
                          v              v
                    PostgreSQL  <--  OddsProvider interface --> Mock | The Odds API | (future)
```

The backend never exposes a raw provider feed; it serves derived analysis only. Provider credentials live only in backend environment variables.

## Local setup

Prerequisites: Git, [uv](https://docs.astral.sh/uv/), Python 3.12 (uv can install it), Node.js LTS, Docker Desktop (runs the local PostgreSQL database).

Environment files (run once from the repository root; `Copy-Item` overwrites an existing `.env`):

```powershell
Copy-Item .env.example .env                  # database settings for Docker Compose
Copy-Item backend/.env.example backend/.env  # backend settings
```

Set `POSTGRES_PASSWORD` in `.env`, then uncomment `DATABASE_URL` in `backend/.env`. Its password and port must match `POSTGRES_PASSWORD` and `POSTGRES_PORT` in `.env`.

Backend (see [`backend/README.md`](backend/README.md)):

```powershell
docker compose up -d
cd backend
uv sync
uv run alembic upgrade head
uv run pytest
uv run uvicorn app.main:app --reload   # http://127.0.0.1:8000/docs
```
Frontend (run from the `frontend/` folder, with the backend running):

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local   # edit only if your backend isn't at http://127.0.0.1:8000
npm run dev                         # http://localhost:5173
```

`VITE_API_URL` tells the frontend where the backend is. It is bundled into the public JavaScript, so **never put secrets in it**. The header shows a **Backend** status chip: green when `GET /health` succeeds, red when the backend is unreachable (not running, wrong URL, or blocked by CORS).

### CORS

The backend only accepts browser requests from origins listed in `CORS_ORIGINS` (default: `["http://localhost:5173"]`). Opening the frontend from `http://127.0.0.1:5173` is a different origin and will be blocked by the browser. To allow another origin, set it in `backend/.env`, for example:

```
CORS_ORIGINS=["http://localhost:5173","https://your-frontend.example"]
```

## Checks (what CI runs)

Every pull request runs these automatically ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). Run them locally first:

```powershell
# from backend/
uv run ruff check .
uv run ruff format --check .
uv run pytest

# from frontend/
npm run lint
npm run build
```

Dependabot opens weekly dependency-update PRs, which run the same checks.

## Contributing workflow

Work is tracked in GitHub Issues, grouped by milestone, with short sprints. Changes go through pull requests using [conventional commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`).

## License

Code is released under the [MIT License](LICENSE). Odds and statistics data remain subject to their providers' terms and are **not** covered by this license.
