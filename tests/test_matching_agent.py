"""
Placeholder tests. Run with: pytest

These mock the LLM call so tests run without an OpenAI API key / network.
Fill in more cases as you build out each agent.
"""
from unittest.mock import patch

from agents.matching_agent import MatchingAgent


def test_matching_agent_returns_expected_shape():
    fake_response = """{
        "overall_score": 91,
        "skill_score": 90,
        "experience_score": 95,
        "location_score": 100,
        "language_score": 100,
        "salary_score": 80,
        "missing_skills": ["Docker"],
        "reasoning": "Strong skills overlap, minor gap in containerization."
    }"""

    with patch("agents.matching_agent.call_llm", return_value=fake_response):
        agent = MatchingAgent()
        result = agent.score(
            parsed_resume={"skills": ["Python", "SQL"]},
            job_requirements={"required_skills": ["Python", "SQL", "Docker"]},
            profile={"preferred_countries": ["Germany"]},
        )

    assert result["overall_score"] == 91
    assert "Docker" in result["missing_skills"]
