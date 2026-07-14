"""
Ashby adapter.

Ashby exposes a public job board API per company:
  https://api.ashbyhq.com/posting-api/job-board/{company_slug}
"""
import httpx

from agents.adapters.base_adapter import BaseJobAdapter, RawJob

ASHBY_API = "https://api.ashbyhq.com/posting-api/job-board/{slug}"


class AshbyAdapter(BaseJobAdapter):
    source_name = "ashby"

    def __init__(self, company_slugs: list[str]):
        self.company_slugs = company_slugs

    def fetch_jobs(self, keywords: list[str], locations: list[str]) -> list[RawJob]:
        results: list[RawJob] = []
        for slug in self.company_slugs:
            url = ASHBY_API.format(slug=slug)
            try:
                resp = httpx.get(url, timeout=15)
                resp.raise_for_status()
            except httpx.HTTPError:
                continue

            for job in resp.json().get("jobs", []):
                title = job.get("title", "")
                location = job.get("location", "")

                if keywords and not any(k.lower() in title.lower() for k in keywords):
                    continue
                if locations and not any(
                    loc.lower() in (location or "").lower() for loc in locations
                ):
                    continue

                results.append(
                    RawJob(
                        source=self.source_name,
                        external_id=str(job.get("id")),
                        title=title,
                        company=slug,
                        location=location or "",
                        job_url=job.get("jobUrl", ""),
                        description_raw=job.get("descriptionPlain", ""),
                        remote=bool(job.get("isRemote")),
                        posted_date=None,
                    )
                )
        return results
