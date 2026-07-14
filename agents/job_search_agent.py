"""
Job Search Agent (PRD section 12 + workflow steps "Search Jobs" -> "Collect
Jobs" -> "Remove Duplicate Jobs").

New sources are added by writing an adapter in agents/adapters/ and
registering it in ADAPTER_REGISTRY below -- this class and everything
downstream (matching, UI) is unaffected.
"""
from sqlalchemy.orm import Session

from agents.adapters.ashby import AshbyAdapter
from agents.adapters.greenhouse import GreenhouseAdapter
from agents.adapters.lever import LeverAdapter
from database.models import Job

ADAPTER_REGISTRY = {
    "greenhouse": GreenhouseAdapter,
    "lever": LeverAdapter,
    "ashby": AshbyAdapter,
}


class JobSearchAgent:
    def __init__(self, adapters_config: dict[str, list[str]]):
        """
        adapters_config example:
          {"greenhouse": ["stripe", "figma"], "lever": ["netlify"]}
        i.e. which company boards to watch per source. This intentionally
        does NOT crawl arbitrary company career pages -- you tell it which
        boards to watch, respecting each source's own public API.
        """
        self.adapters = [
            ADAPTER_REGISTRY[name](tokens)
            for name, tokens in adapters_config.items()
            if name in ADAPTER_REGISTRY
        ]

    def collect(self, keywords: list[str], locations: list[str]) -> list:
        raw_jobs = []
        for adapter in self.adapters:
            raw_jobs.extend(adapter.fetch_jobs(keywords, locations))
        return raw_jobs

    def save_new_jobs(self, db: Session, raw_jobs: list) -> list[Job]:
        """De-duplicates against existing (source, external_id) pairs and
        persists only genuinely new postings. Returns the newly-inserted rows."""
        existing_keys = {
            (j.source, j.external_id) for j in db.query(Job.source, Job.external_id).all()
        }

        new_rows = []
        for raw in raw_jobs:
            key = (raw.source, raw.external_id)
            if key in existing_keys:
                continue
            existing_keys.add(key)  # guard against dupes within this same batch

            row = Job(
                source=raw.source,
                external_id=raw.external_id,
                title=raw.title,
                company=raw.company,
                location=raw.location,
                remote=raw.remote,
                salary_text=raw.salary_text,
                job_url=raw.job_url,
                description_raw=raw.description_raw,
                posted_date=raw.posted_date,
            )
            db.add(row)
            new_rows.append(row)

        db.commit()
        for row in new_rows:
            db.refresh(row)
        return new_rows
