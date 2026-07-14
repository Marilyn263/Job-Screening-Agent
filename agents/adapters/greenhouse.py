"""
Greenhouse adapter.

Greenhouse exposes a public, unauthenticated JSON API per company board:
  https://boards-api.greenhouse.io/v1/boards/{company_token}/jobs?content=true

You configure which company tokens to watch in your Profile
(`companies` / a future `watched_boards` field) -- this adapter does not
crawl or guess tokens, it only calls the documented endpoint for boards
you've explicitly listed.
"""
from datetime import datetime

import httpx

from agents.adapters.base_adapter import BaseJobAdapter, RawJob

GREENHOUSE_API = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


class GreenhouseAdapter(BaseJobAdapter):
    source_name = "greenhouse"

    def __init__(self, company_tokens: list[str]):
        """company_tokens: e.g. ["stripe", "figma"] -- the slug Greenhouse
        uses in that company's public board URL."""
        self.company_tokens = company_tokens

    def fetch_jobs(self, keywords: list[str], locations: list[str]) -> list[RawJob]:
        results: list[RawJob] = []
        for token in self.company_tokens:
            url = GREENHOUSE_API.format(token=token)
            try:
                resp = httpx.get(url, params={"content": "true"}, timeout=15)
                resp.raise_for_status()
            except httpx.HTTPError:
                # One board being unreachable shouldn't kill the whole run.
                continue

            for job in resp.json().get("jobs", []):
                title = job.get("title", "")
                location = (job.get("location") or {}).get("name", "")

                if keywords and not any(k.lower() in title.lower() for k in keywords):
                    continue
                if locations and not any(
                    loc.lower() in location.lower() for loc in locations
                ):
                    continue

                results.append(
                    RawJob(
                        source=self.source_name,
                        external_id=str(job.get("id")),
                        title=title,
                        company=token,
                        location=location,
                        job_url=job.get("absolute_url", ""),
                        description_raw=job.get("content", ""),
                        remote="remote" in location.lower(),
                        posted_date=self._parse_date(job.get("updated_at")),
                    )
                )
        return results

    @staticmethod
    def _parse_date(value: str | None):
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
