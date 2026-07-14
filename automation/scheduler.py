"""
Daily automation (PRD sections 3 and 17).

Runs once a day at DAILY_RUN_TIME:
  Search -> Collect -> De-dup -> Analyze -> Match -> Filter -> Sort -> Notify

Started from backend/main.py on app startup.
"""
import json
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from agents.job_analysis_agent import JobAnalysisAgent
from agents.job_search_agent import JobSearchAgent
from agents.learning_agent import LearningAgent
from agents.matching_agent import MatchingAgent
from automation.notifier import notify
from backend.core.config import settings, yaml_config
from database.db import SessionLocal
from database.models import Job, Match, Profile

logger = logging.getLogger("career_agent.scheduler")


def run_daily_pipeline():
    db = SessionLocal()
    try:
        profile = db.query(Profile).first()
        if profile is None:
            logger.warning("No profile configured yet -- skipping daily run.")
            return

        keywords = json.loads(profile.keywords or "[]")
        locations = json.loads(profile.preferred_cities or "[]") + json.loads(
            profile.preferred_countries or "[]"
        )

        sources_cfg = yaml_config.get("sources", {}).get("enabled", [])
        # NOTE: you still need to tell each adapter *which company boards*
        # to watch (see agents/job_search_agent.py docstring). Wire that
        # list up via your own config once you know which companies you
        # want tracked -- left empty here so this doesn't silently call
        # arbitrary endpoints.
        adapters_config = {name: [] for name in sources_cfg}

        search_agent = JobSearchAgent(adapters_config)
        raw_jobs = search_agent.collect(keywords, locations)
        new_jobs = search_agent.save_new_jobs(db, raw_jobs)
        logger.info("Collected %d new jobs", len(new_jobs))

        analysis_agent = JobAnalysisAgent()
        matching_agent = MatchingAgent()
        profile_dict = {c.name: getattr(profile, c.name) for c in profile.__table__.columns}

        min_score = yaml_config.get("matching", {}).get(
            "minimum_match_score", profile.minimum_match_score
        )

        for job in new_jobs:
            requirements = analysis_agent.analyze(job.description_raw)
            job.description_parsed = json.dumps(requirements)

            # In a real resume-parsed setup you'd load the latest ParsedResume
            # row here instead of an empty dict.
            score = matching_agent.score(
                parsed_resume={}, job_requirements=requirements, profile=profile_dict
            )

            if score["overall_score"] < min_score:
                continue

            match_row = Match(
                job_id=job.id,
                overall_score=score["overall_score"],
                skill_score=score["skill_score"],
                experience_score=score["experience_score"],
                location_score=score["location_score"],
                language_score=score["language_score"],
                salary_score=score["salary_score"],
                missing_skills=json.dumps(score["missing_skills"]),
                reasoning=score["reasoning"],
            )
            db.add(match_row)

        db.commit()

        today_matches = (
            db.query(Match, Job)
            .join(Job, Match.job_id == Job.id)
            .filter(Match.overall_score >= min_score)
            .order_by(Match.overall_score.desc(), Job.posted_date.desc())
            .all()
        )
        notify(
            [
                {
                    "overall_score": m.overall_score,
                    "title": j.title,
                    "company": j.company,
                    "location": j.location,
                    "job_url": j.job_url,
                }
                for m, j in today_matches
            ]
        )
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    hour, minute = settings.daily_run_time.split(":")
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_daily_pipeline,
        CronTrigger(hour=int(hour), minute=int(minute)),
        id="daily_job_search",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started -- daily run at %s", settings.daily_run_time)
    return scheduler
