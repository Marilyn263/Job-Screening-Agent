"""
Base interface every job-source adapter must implement (PRD section 12).

Adding a new source = subclass this, implement `fetch_jobs`, register it
in agents/job_search_agent.py's ADAPTER_REGISTRY. The matching engine
never needs to know a new source was added.
"""
from abc import ABC, abstractmethod


class RawJob:
    """A minimal, source-agnostic representation of one job posting."""

    def __init__(
        self,
        source: str,
        external_id: str,
        title: str,
        company: str,
        location: str,
        job_url: str,
        description_raw: str,
        remote: bool = False,
        salary_text: str | None = None,
        posted_date=None,
    ):
        self.source = source
        self.external_id = external_id
        self.title = title
        self.company = company
        self.location = location
        self.job_url = job_url
        self.description_raw = description_raw
        self.remote = remote
        self.salary_text = salary_text
        self.posted_date = posted_date


class BaseJobAdapter(ABC):
    source_name: str = "base"

    @abstractmethod
    def fetch_jobs(self, keywords: list[str], locations: list[str]) -> list[RawJob]:
        """Return a list of RawJob for the given search criteria."""
        raise NotImplementedError
