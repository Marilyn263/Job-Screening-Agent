# Personal AI Career Agent

A personal-use (not SaaS) system that searches for jobs every morning,
scores them against your resume, shows you one recommendation table, and
prepares tailored applications for the ones you check off.

This repo is a full working **scaffold**: the architecture, database
schema, API, agent boundaries, and UI are all in place and match the PRD.
The pieces that need a real OpenAI key / real company board tokens / a
real machine with a display (for Playwright) will need you to configure
and run them locally — see below.

## What's actually implemented vs. stubbed

| Piece | Status |
|---|---|
| Folder structure, DB models, FastAPI app, auth | Fully implemented |
| Resume parsing (PDF/DOCX → structured JSON) | Fully implemented (needs `OPENAI_API_KEY`) |
| Job adapters (Greenhouse / Lever / Ashby) | Fully implemented against each platform's public JSON API — but **you must list which company boards to watch** (see below); this does not crawl arbitrary sites |
| Job analysis + matching engine | Fully implemented (needs `OPENAI_API_KEY`) |
| Resume tailoring + cover letters | Fully implemented, with an explicit "never invent facts" system prompt |
| Application automation (Playwright) | Implemented as a generic best-effort form filler — **always stops before the real Submit click**, per your preference. Real ATS forms vary a lot, so expect to add per-form selector tweaks as you hit real sites |
| Scheduler (daily 08:00 run) | Implemented via APScheduler |
| Learning agent | Implemented as a simple, inspectable preference-weight tracker (not a black box) |
| Frontend | One page, one table, one button — exactly per the PRD, nothing else |

## Why some things need your input

- **Which companies to watch**: Greenhouse/Lever/Ashby all expose public,
  unauthenticated JSON APIs per company board, but there's no "search all
  jobs everywhere" endpoint. You tell the agent which company board tokens
  to watch (e.g. Greenhouse token `"stripe"`, Lever slug `"netlify"`).
  Wire your list into `automation/scheduler.py`'s `adapters_config`, or
  extend the Profile model with a `watched_boards` field and read it from
  there.
- **This sandbox has no live network access.** I couldn't run `pip
  install`, `npm install`, `playwright install`, or actually call the
  OpenAI/Greenhouse/Lever/Ashby APIs from here. Everything needs to be run
  on your own machine, where you do have network access.

## Setup (run this locally)

```bash
cd career-agent

# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

cp config/.env.example config/.env
# edit config/.env: OPENAI_API_KEY, SECRET_KEY, LOCAL_USERNAME, LOCAL_PASSWORD, etc.

uvicorn backend.main:app --reload
```

```bash
# Frontend, in a second terminal
cd career-agent/frontend
npm install
npm run dev
```

Or with Docker: `docker compose up` (still requires `config/.env` to exist first).

Open http://localhost:5173 — that's the whole UI.

## Important safety note (per your choice)

`REQUIRE_MANUAL_SUBMIT_CONFIRMATION=true` in `.env` is intentional and
should stay `true`. The Application Agent fills out every application form
it can, uploads your tailored resume + cover letter, and takes a
screenshot — but it **never clicks the real Submit button**. You do a
final check and submit yourself. This protects you from an AI-written
line going to a real employer unreviewed, and from possible ATS
terms-of-service issues around fully autonomous submission.

## Architecture at a glance

```
career-agent/
  backend/       FastAPI app: auth, profile, resume, jobs, applications routers
  agents/        The 8 AI modules from the PRD (resume, job search, job
                 analysis, matching, resume optimization, cover letter,
                 application, learning) + adapters/ for job sources
  automation/     Scheduler (daily 08:00 run) + notifier (webpage/email)
  database/       SQLAlchemy models + session management (SQLite)
  frontend/       React: one table, checkboxes, "Apply to Selected Jobs"
  config/         settings.yaml (defaults) + .env (secrets, gitignored)
  generated/      Tailored resumes/cover letters + pre-submit screenshots
  uploads/        Your raw uploaded resume
  tests/          Pytest stubs with mocked LLM calls (no network needed)
```

## Suggested next steps (matches PRD section 23)

1. Fill in `config/.env`, run the backend, upload your resume via
   `POST /resume/upload` to confirm parsing works end-to-end.
2. Pick 5-10 companies you actually want tracked and wire their board
   tokens into the scheduler (see "Why some things need your input" above).
3. Trigger `POST /jobs/run-now` manually a few times and sanity-check the
   match scores before trusting the 08:00 cron.
4. Try the full apply flow on one real job and review what the
   Application Agent fills in vs. flags as an unknown question — you'll
   likely want to extend `FIELD_LABEL_MAP` in `agents/application_agent.py`
   for the specific ATS platforms you apply through most.
5. Once satisfied, deploy wherever you like (a small VM, a home server,
   or just keep it running locally with cron).
