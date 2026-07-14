"""
Lever adapter.

Lever also exposes a public JSON API per company:
  https://api.lever.co/v0/postings/{company_slug}?mode=json
"""
from datetime import datetime

import httpx

from agents.adapters.base_adapter import BaseJobAdapter, RawJob

LEVER_API = "https://api.lever.co/v0/postings/{slug}"


class LeverAdapter(BaseJobAdapter):
    source_name = "lever"

    def __init__(self, company_slugs: list[str]):
        self.company_slugs = company_slugs

    def fetch_jobs(self, keywords: list[str], locations: list[str]) -> list[RawJob]:
        results: list[RawJob] = []
        for slug in self.company_slugs:
            url = LEVER_API.format(slug=slug)
            try:
                resp = httpx.get(url, params={"mode": "json"}, timeout=15)
                resp.raise_for_status()
            except httpx.HTTPError:
                continue

            for job in resp.json():
                title = job.get("text", "")
                location = (job.get("categories") or {}).get("location", "")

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
                        job_url=job.get("hostedUrl", ""),
                        description_raw=job.get("descriptionPlain", job.get("description", "")),
                        remote="remote" in (location or "").lower(),
                        posted_date=self._parse_epoch(job.get("createdAt")),
                    )
                )
        return results

    @staticmethod
    def _parse_epoch(value):
        if not value:
            return None
        try:
            return datetime.fromtimestamp(int(value) / 1000)
        except (ValueError, TypeError):
            return None
