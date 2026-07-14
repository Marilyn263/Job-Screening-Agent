"""
Resume upload + parsing (PRD sections 10-11).
"""
import json
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from agents.resume_agent import ResumeAgent
from backend.core.config import BASE_DIR
from backend.core.security import get_current_user
from database.db import get_db
from database.models import ParsedResume, Profile

router = APIRouter()
UPLOAD_DIR = BASE_DIR / "uploads"


@router.post("/upload")
async def upload_resume(
    file: UploadFile,
    db: Session = Depends(get_db),
    user: str = Depends(get_current_user),
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = UPLOAD_DIR / file.filename
    contents = await file.read()
    dest_path.write_bytes(contents)

    profile = db.query(Profile).first()
    if profile is None:
        profile = Profile(id=1)
        db.add(profile)
    profile.resume_file_path = str(dest_path)
    db.commit()

    # Parse immediately so the Matching Agent always has fresh structured data.
    agent = ResumeAgent()
    structured = agent.parse(str(dest_path))

    parsed_row = ParsedResume(
        profile_id=1,
        skills=json.dumps(structured.get("skills", [])),
        technologies=json.dumps(structured.get("technologies", [])),
        experience=json.dumps(structured.get("experience", [])),
        industries=json.dumps(structured.get("industries", [])),
        education=json.dumps(structured.get("education", [])),
        languages=json.dumps(structured.get("languages", [])),
        certifications=json.dumps(structured.get("certifications", [])),
        years_of_experience=structured.get("years_of_experience", 0),
        raw_text=structured.get("raw_text", ""),
    )
    db.add(parsed_row)
    db.commit()
    db.refresh(parsed_row)

    return {
        "message": "Resume uploaded and parsed",
        "parsed_resume_id": parsed_row.id,
        "structured_preview": structured,
    }


@router.get("/latest")
def get_latest_parsed_resume(
    db: Session = Depends(get_db), user: str = Depends(get_current_user)
):
    row = (
        db.query(ParsedResume)
        .filter(ParsedResume.profile_id == 1)
        .order_by(ParsedResume.parsed_at.desc())
        .first()
    )
    if row is None:
        return None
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
