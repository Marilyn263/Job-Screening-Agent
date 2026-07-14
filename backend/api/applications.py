"""
Applications router (PRD sections 6, 9, 16).

POST /applications/apply is what fires when you click "Apply to Selected
Jobs" on the single-page UI. For every job id, it runs:
  tailor resume -> tailor cover letter -> save files -> automate the
  application form -> STOP for your manual review/submit.
"""
import json
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from agents.application_agent import ApplicationAgent
from agents.cover_letter_agent import CoverLetterAgent
from agents.job_analysis_agent import JobAnalysisAgent
from agents.learning_agent import LearningAgent
from agents.resume_optimization_agent import ResumeOptimizationAgent
from backend.core.config import BASE_DIR
from backend.core.security import get_current_user
from database.db import get_db
from database.models import Application, Job, ParsedResume, Profile

router = APIRouter()
GENERATED_DIR = BASE_DIR / "generated"


class ApplyRequest(BaseModel):
    job_ids: list[int]


def _profile_dict(profile: Profile) -> dict:
    return {c.name: getattr(profile, c.name) for c in profile.__table__.columns}


def _latest_parsed_resume(db: Session) -> dict:
    row = (
        db.query(ParsedResume)
        .filter(ParsedResume.profile_id == 1)
        .order_by(ParsedResume.parsed_at.desc())
        .first()
    )
    if row is None:
        return {}
    return {
        "skills": json.loads(row.skills or "[]"),
        "technologies": json.loads(row.technologies or "[]"),
        "experience": json.loads(row.experience or "[]"),
        "industries": json.loads(row.industries or "[]"),
        "education": json.loads(row.education or "[]"),
        "languages": json.loads(row.languages or "[]"),
        "certifications": json.loads(row.certifications or "[]"),
        "years_of_experience": row.years_of_experience,
    }


@router.post("/apply")
def apply_to_selected(
    request: ApplyRequest,
    db: Session = Depends(get_db),
    user: str = Depends(get_current_user),
):
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    profile = db.query(Profile).first()
    parsed_resume = _latest_parsed_resume(db)

    analysis_agent = JobAnalysisAgent()
    resume_agent = ResumeOptimizationAgent()
    letter_agent = CoverLetterAgent()
    app_agent = ApplicationAgent(headless=False)

    results = []
    for job_id in request.job_ids:
        job = db.query(Job).get(job_id)
        if job is None:
            continue

        requirements = json.loads(job.description_parsed or "{}") or analysis_agent.analyze(
            job.description_raw
        )

        tailored_resume_text = resume_agent.generate_tailored_text(parsed_resume, requirements)
        resume_path = GENERATED_DIR / f"resume_{job_id}.docx"
        resume_agent.save_as_docx(tailored_resume_text, str(resume_path))

        cover_letter_text = letter_agent.generate(
            parsed_resume, requirements, job.company, job.title
        )
        letter_path = GENERATED_DIR / f"cover_letter_{job_id}.docx"
        letter_agent.save_as_docx(cover_letter_text, str(letter_path))

        automation_result = app_agent.apply(
            job_url=job.job_url,
            profile=_profile_dict(profile),
            resume_path=str(resume_path),
            cover_letter_path=str(letter_path),
            screenshot_dir=str(GENERATED_DIR),
        )

        application = Application(
            job_id=job_id,
            status="Awaiting Review",
            tailored_resume_path=str(resume_path),
            tailored_cover_letter_path=str(letter_path),
            unknown_questions=json.dumps(automation_result.unknown_questions),
        )
        db.add(application)

        results.append(
            {
                "job_id": job_id,
                "status": automation_result.status,
                "screenshot_path": automation_result.screenshot_path,
                "unknown_questions": automation_result.unknown_questions,
                "notes": automation_result.notes,
            }
        )

    db.commit()
    return {"results": results}


@router.get("/history")
def get_history(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    rows = db.query(Application, Job).join(Job, Application.job_id == Job.id).all()
    return [
        {
            "job_id": j.id,
            "position": j.title,
            "company": j.company,
            "status": a.status,
            "applied_at": a.submitted_at,
            "created_at": a.created_at,
        }
        for a, j in rows
    ]


class StatusUpdate(BaseModel):
    status: str  # Applied | Interview | Rejected | Offer | Waiting | Withdrawn


@router.put("/{application_id}/status")
def update_status(
    application_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    user: str = Depends(get_current_user),
):
    application = db.query(Application).get(application_id)
    if application is None:
        return {"error": "not found"}
    application.status = payload.status
    db.commit()

    # Feed this Yes/No-adjacent signal to the Learning Agent.
    learning_agent = LearningAgent()
    job = db.query(Job).get(application.job_id)
    learning_agent.record_decision(
        db,
        job_id=job.id,
        decision="applied",
        job_attributes={"remote": job.remote, "location": job.location},
    )
    return {"message": "updated"}
