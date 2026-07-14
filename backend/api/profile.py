"""
Profile management (PRD section 10).
"""
import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.core.security import get_current_user
from database.db import get_db
from database.models import Profile

router = APIRouter()


class ProfileIn(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""
    nationality: str = ""
    languages: list[str] = []
    visa_status: str = ""
    preferred_countries: list[str] = []
    preferred_cities: list[str] = []
    salary_expectation: str = ""
    remote_preference: bool = True
    hybrid_preference: bool = True
    onsite_preference: bool = False
    keywords: list[str] = []
    industries: list[str] = []
    companies_to_avoid: list[str] = []
    minimum_match_score: int = 90


def _serialize(profile: Profile) -> dict:
    d = {c.name: getattr(profile, c.name) for c in profile.__table__.columns}
    for list_field in (
        "languages",
        "preferred_countries",
        "preferred_cities",
        "keywords",
        "industries",
        "companies_to_avoid",
    ):
        d[list_field] = json.loads(d[list_field] or "[]")
    return d


@router.get("")
def get_profile(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    profile = db.query(Profile).first()
    if profile is None:
        return None
    return _serialize(profile)


@router.put("")
def upsert_profile(
    payload: ProfileIn,
    db: Session = Depends(get_db),
    user: str = Depends(get_current_user),
):
    profile = db.query(Profile).first()
    if profile is None:
        profile = Profile(id=1)
        db.add(profile)

    data = payload.model_dump()
    for list_field in (
        "languages",
        "preferred_countries",
        "preferred_cities",
        "keywords",
        "industries",
        "companies_to_avoid",
    ):
        data[list_field] = json.dumps(data[list_field])

    for key, value in data.items():
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return _serialize(profile)
