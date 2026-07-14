"""
SQLAlchemy models for the Career Agent.

Single-user app, so there is no `users` table with multiple rows --
just one Profile row that represents you.
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utcnow():
    return datetime.now(timezone.utc)


class Profile(Base):
    """Section 10: the one permanent user profile."""

    __tablename__ = "profile"

    id = Column(Integer, primary_key=True, default=1)

    full_name = Column(String)
    email = Column(String)
    phone = Column(String)
    address = Column(String)
    linkedin = Column(String)
    github = Column(String)
    portfolio = Column(String)
    nationality = Column(String)
    languages = Column(Text)          # JSON-encoded list
    visa_status = Column(String)

    preferred_countries = Column(Text)  # JSON list
    preferred_cities = Column(Text)     # JSON list
    salary_expectation = Column(String)

    remote_preference = Column(Boolean, default=True)
    hybrid_preference = Column(Boolean, default=True)
    onsite_preference = Column(Boolean, default=False)

    keywords = Column(Text)             # JSON list
    industries = Column(Text)           # JSON list
    companies_to_avoid = Column(Text)   # JSON list

    minimum_match_score = Column(Integer, default=90)

    # Path to the most recently uploaded raw resume file
    resume_file_path = Column(String, nullable=True)

    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)


class ParsedResume(Base):
    """Section 11: structured JSON extracted from the uploaded resume."""

    __tablename__ = "parsed_resume"

    id = Column(Integer, primary_key=True)
    profile_id = Column(Integer, ForeignKey("profile.id"), default=1)

    skills = Column(Text)             # JSON list
    technologies = Column(Text)       # JSON list
    experience = Column(Text)         # JSON list of {title, company, start, end, bullets}
    industries = Column(Text)         # JSON list
    education = Column(Text)          # JSON list
    languages = Column(Text)          # JSON list
    certifications = Column(Text)     # JSON list
    years_of_experience = Column(Float)

    raw_text = Column(Text)           # original extracted text, kept for grounding
    parsed_at = Column(DateTime, default=utcnow)


class Job(Base):
    """A job posting collected from any adapter (section 12)."""

    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    source = Column(String)              # "greenhouse", "lever", "ashby", etc.
    external_id = Column(String, index=True)  # id/url used for de-duplication

    title = Column(String)
    company = Column(String)
    location = Column(String)
    remote = Column(Boolean, default=False)
    salary_text = Column(String, nullable=True)
    job_url = Column(String)
    description_raw = Column(Text)
    description_parsed = Column(Text)    # JSON: structured requirements from Job Analysis Agent

    posted_date = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, default=utcnow)

    matches = relationship("Match", back_populates="job")


class Match(Base):
    """Section 13: AI match score breakdown for one job."""

    __tablename__ = "matches"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))

    overall_score = Column(Float)
    skill_score = Column(Float)
    experience_score = Column(Float)
    location_score = Column(Float)
    language_score = Column(Float)
    salary_score = Column(Float)

    missing_skills = Column(Text)     # JSON list
    reasoning = Column(Text)

    computed_at = Column(DateTime, default=utcnow)

    job = relationship("Job", back_populates="matches")


class Application(Base):
    """Section 16: application history / pipeline status."""

    __tablename__ = "applications"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))

    status = Column(String, default="Preparing")
    # One of: Preparing, Awaiting Review, Applied, Interview, Rejected, Offer,
    # Waiting, Withdrawn

    tailored_resume_path = Column(String, nullable=True)
    tailored_cover_letter_path = Column(String, nullable=True)

    unknown_questions = Column(Text, nullable=True)  # JSON list awaiting human input
    submitted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    job = relationship("Job")


class Decision(Base):
    """
    Section 21: every Yes/No the user makes, so the Learning Agent can
    gradually adjust future recommendations.
    """

    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))
    decision = Column(String)   # "applied" | "skipped"
    job_attributes = Column(Text)  # JSON snapshot: company_size, remote/onsite, industry...
    created_at = Column(DateTime, default=utcnow)
