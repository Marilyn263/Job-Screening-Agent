"""
Matching Agent (PRD section 13).

Computes: overall / skill / experience / location / language / salary match,
plus a missing-skills list and a short human-readable reasoning string.

Design note: we ask the LLM to reason over the two structured JSON blobs
(parsed resume + parsed job requirements) rather than raw text -- this
keeps scoring grounded in facts that were already extracted, and keeps
prompts small even for long resumes/postings.
"""
from agents.base import call_llm, parse_json_response

SYSTEM_PROMPT = """You are a strict job-matching engine. You are given a
candidate's structured resume data and a job's structured requirements.
Score the match honestly -- do not inflate scores. Use 0-100 for every score.

Return strict JSON with exactly this shape:
{
  "overall_score": number,
  "skill_score": number,
  "experience_score": number,
  "location_score": number,
  "language_score": number,
  "salary_score": number,
  "missing_skills": [string],
  "reasoning": string   // 1-3 sentences, plain language
}

Guidance:
- skill_score: overlap between candidate skills/technologies and required_skills
  (nice_to_have_skills count for partial credit only).
- experience_score: candidate years_of_experience vs min_years_experience,
  and whether candidate's past titles/seniority roughly match seniority_level.
- location_score: 100 if remote job or candidate's preferred locations match
  location_requirement; lower otherwise; 0 if onsite in a country/city the
  candidate did not list as preferred.
- language_score: 100 if candidate languages cover required_languages.
- salary_score: 100 if no salary_range given or candidate's expectation fits
  within/below it; lower if candidate's expectation clearly exceeds it.
- overall_score: a weighted blend prioritizing skill_score and
  experience_score, with location/language/salary as secondary factors.
"""


class MatchingAgent:
    def score(self, parsed_resume: dict, job_requirements: dict, profile: dict) -> dict:
        payload = {
            "candidate_resume": parsed_resume,
            "candidate_preferences": {
                "preferred_countries": profile.get("preferred_countries"),
                "preferred_cities": profile.get("preferred_cities"),
                "salary_expectation": profile.get("salary_expectation"),
                "remote_preference": profile.get("remote_preference"),
                "hybrid_preference": profile.get("hybrid_preference"),
                "onsite_preference": profile.get("onsite_preference"),
            },
            "job_requirements": job_requirements,
        }
        raw_response = call_llm(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=str(payload),
            json_mode=True,
        )
        return parse_json_response(raw_response)
