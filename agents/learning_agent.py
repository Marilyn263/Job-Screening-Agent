"""
Learning Agent (PRD section 21).

Watches your accumulated Yes/No decisions (Decision rows) and nudges
future match scoring. Kept intentionally simple and transparent: it
derives a small set of preference weights you can inspect, rather than a
black-box model, since this only needs to steer recommendations, not
replace the Matching Agent's grounded scoring.
"""
import json
from collections import Counter

from sqlalchemy.orm import Session

from database.models import Decision


class LearningAgent:
    def __init__(self, min_decisions_before_adjusting: int = 10):
        self.min_decisions = min_decisions_before_adjusting

    def compute_preference_adjustments(self, db: Session) -> dict:
        """
        Returns a dict of soft adjustments, e.g.:
          {"prefer_remote": 0.8, "avoid_onsite": 0.6, "prefer_enterprise": 0.5}
        These are meant to be blended as a small bonus/penalty on top of the
        Matching Agent's score -- not to override it.
        """
        decisions = db.query(Decision).all()
        if len(decisions) < self.min_decisions:
            return {}

        applied_attrs = Counter()
        skipped_attrs = Counter()

        for d in decisions:
            attrs = json.loads(d.job_attributes or "{}")
            bucket = applied_attrs if d.decision == "applied" else skipped_attrs
            for key, value in attrs.items():
                bucket[f"{key}:{value}"] += 1

        adjustments = {}
        all_keys = set(applied_attrs) | set(skipped_attrs)
        for key in all_keys:
            applied_count = applied_attrs.get(key, 0)
            skipped_count = skipped_attrs.get(key, 0)
            total = applied_count + skipped_count
            if total < 3:
                continue  # not enough signal yet for this specific attribute
            adjustments[key] = round((applied_count - skipped_count) / total, 2)

        return adjustments

    def record_decision(self, db: Session, job_id: int, decision: str, job_attributes: dict):
        row = Decision(
            job_id=job_id,
            decision=decision,
            job_attributes=json.dumps(job_attributes),
        )
        db.add(row)
        db.commit()
