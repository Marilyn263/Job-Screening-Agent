"""
Job Analysis Agent (PRD workflow step "Analyze Job Description").

Turns a raw job description (free text scraped from the source) into a
structured requirements JSON that the Matching Agent can compare against
the parsed resume.
"""
from agents.base import call_llm, parse_json_response

SYSTEM_PROMPT = """You analyze job descriptions for a job-matching system.
Extract structured requirements. Return strict JSON with exactly this shape:
{
  "required_skills": [string],
  "nice_to_have_skills": [string],
  "min_years_experience": number,
  "required_languages": [string],
  "location_requirement": string,       // e.g. "Remote", "Berlin, Germany", "Onsite - Munich"
  "salary_range": string or null,
  "seniority_level": string,            // e.g. "Junior", "Mid", "Senior", "Lead"
  "industry": string
}
Only extract what is stated or strongly implied by the text. Do not invent
requirements that aren't in the posting.
"""


class JobAnalysisAgent:
    def analyze(self, description_raw: str) -> dict:
        raw_response = call_llm(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=f"Job description:\n\n{description_raw}",
            json_mode=True,
        )
        return parse_json_response(raw_response)
