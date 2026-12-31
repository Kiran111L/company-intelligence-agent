# Company Intelligence Agent — LH2 Automation Intern task

Companies in, judgment out, and it keeps itself running.

## What “fit” means
A company is a **fit** for an AI-automation vendor when public evidence shows: a growing/hiring team, operational complexity worth automating, a digital product/presence, and recent momentum. No web presence, defunct, or purely offline micro-business = weak fit. **Weak or missing evidence forces `insufficient_evidence` and confidence < 0.4** — the agent must say “I don't know” rather than invent a verdict. Every evidence item cites the signal (kind + source URL) it came from.

## Architecture
```
Google Sheet (new row) ──poll 5 min / POST /trigger / GitHub cron──▶ FastAPI pipeline
  1. Enrich: Playwright browser automation on the company homepage (public page only)
             + careers/about page probe + public web-search signal (independent sources)
  2. Persist: SQLAlchemy → Postgres in prod (DATABASE_URL), SQLite locally.
             Companies / Signals / Verdicts tables; sheet_row_id unique → reruns never duplicate.
  3. Judge: LLM (OpenAI-compatible, Groq free tier default) → validated JSON verdict
             {fit, confidence, evidence[], follow_up_question}; confidence capped by evidence volume.
             No LLM key → transparent heuristic fallback, labelled as such, low confidence.
  4. Sync back: verdict written to the same Sheet row via service-account auth.
Failure handling: each signal/company fails independently, errors are stored, the run continues.
```

## Why these choices
- **FastAPI + Playwright (official Docker image)**: one container, real browser signal, no host browser setup.
- **Postgres via `DATABASE_URL`, SQLite fallback**: real DB in prod, zero-setup local/demo.
- **Groq free tier via OpenAI-compatible API**: free key, swappable provider by env vars only.
- **Polling the Sheet** (not webhooks): Sheets has no row webhook; 5-min poll + on-demand trigger + GitHub cron covers “keeps itself running”.

## Sheet format (row 1 headers)
`Company | Website | Fit | Confidence | Evidence | Follow-up | Status | Updated`
Add a row with Company (+ Website) → verdict appears in the same row. Share the Sheet (Editor) with the service-account email.

## Setup
```bash
pip install -r requirements.txt && playwright install chromium
cp .env.example .env   # fill values, never commit
uvicorn app.main:app --reload
# or: docker build -t company-intel . && docker run -p 8000:8000 --env-file .env company-intel
```
Env: `DATABASE_URL`, `GOOGLE_SHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_JSON` (raw JSON or base64),
`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `POLL_SECONDS`, `TRIGGER_TOKEN`, `PORT`.

Google setup: Cloud Console → enable Sheets API → create service account → JSON key → share Sheet with its email.
LLM key: free at console.groq.com (or any OpenAI-compatible provider).

## API
- `GET /health` — config status · `GET /companies` · `GET /companies/{id}`
- `POST /companies {"name","website"}` — add & judge on demand
- `POST /trigger` (header `X-Trigger-Token`) — poll Sheet now

## GitHub
- `.github/workflows/ci.yml` — tests + Docker build on every push.
- `.github/workflows/schedule.yml` — cron every 30 min calls deployed `/trigger` (secrets: `APP_URL`, `TRIGGER_TOKEN`). The app also self-polls every `POLL_SECONDS`.

## Deploy (free)
Render/Railway/Fly: deploy this repo as Docker web service, set env vars above, add free Postgres, set `DATABASE_URL`. `render.yaml` included.

## Tests
`python -m pytest tests -q` — schema validation, evidence→confidence rule, idempotent pipeline.

## Next improvements
Sheets change-detection via Drive API, richer signals (funding/jobs APIs), verdict re-judge on signal change, auth on read endpoints.
