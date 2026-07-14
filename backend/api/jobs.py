"""
Jobs + recommendations (PRD section 5: "the page should contain only one
table"). This router is what the single-page React frontend calls.
"""
import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from backend.core.security import get_current_user
from database.db import get_db
from database.models import Job, Match, Profile

router = APIRouter()


@router.get("/today")
def get_today_recommendations(
    db: Session = Depends(get_db), user: str = Depends(get_current_user)
):
    """Returns the table shown on the single-page UI: match %, position,
    company, location, job link. Sorted highest match, then newest."""
    profile = db.query(Profile).first()
    min_score = profile.minimum_match_score if profile else 90

    since = datetime.now(timezone.utc) - timedelta(days=1)
    rows = (
        db.query(Match, Job)
        .join(Job, Match.job_id == Job.id)
        .filter(Match.overall_score >= min_score)
        .filter(Match.computed_at >= since)
        .order_by(Match.overall_score.desc(), Job.posted_date.desc())
        .all()
    )

    return [
        {
            "job_id": j.id,
            "match": m.overall_score,
            "position": j.title,
            "company": j.company,
            "location": j.location,
            "job_link": j.job_url,
            "missing_skills": json.loads(m.missing_skills or "[]"),
            "reasoning": m.reasoning,
        }
        for m, j in rows
    ]


@router.post("/run-now")
def run_pipeline_now(
    background_tasks: BackgroundTasks, user: str = Depends(get_current_user)
):
    """Manual trigger, useful while developing instead of waiting for 08:00."""
    from automation.scheduler import run_daily_pipeline

    background_tasks.add_task(run_daily_pipeline)
    return {"message": "Pipeline started in the background"}
