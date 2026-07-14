"""
Career Agent -- FastAPI entrypoint.

Run locally with:
    uvicorn backend.main:app --reload

(Run this from the career-agent/ root so the `backend`, `agents`,
`database`, and `automation` packages resolve correctly.)
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import applications, auth, jobs, profile, resume
from database.db import init_db

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Personal Career Agent", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(profile.router, prefix="/profile", tags=["profile"])
app.include_router(resume.router, prefix="/resume", tags=["resume"])
app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
app.include_router(applications.router, prefix="/applications", tags=["applications"])

_scheduler = None


@app.on_event("startup")
def on_startup():
    init_db()
    global _scheduler
    from automation.scheduler import start_scheduler

    # Comment this out during early development if you'd rather trigger
    # POST /jobs/run-now manually instead of waiting for the daily cron.
    _scheduler = start_scheduler()


@app.get("/health")
def health():
    return {"status": "ok"}
