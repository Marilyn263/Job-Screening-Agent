"""
Sanity check that the tailored-resume prompt path runs end-to-end against
a mocked LLM call (no real API calls in tests).
"""
from unittest.mock import patch

from agents.resume_optimization_agent import ResumeOptimizationAgent


def test_generate_tailored_text_calls_llm_with_no_fabrication_instructions():
    with patch("agents.resume_optimization_agent.call_llm", return_value="SUMMARY\nExperienced engineer.") as mock_call:
        agent = ResumeOptimizationAgent()
        text = agent.generate_tailored_text(
            parsed_resume={"skills": ["Python"]},
            job_requirements={"required_skills": ["Python"]},
        )

    assert "SUMMARY" in text
    system_prompt_used = mock_call.call_args.kwargs["system_prompt"]
    assert "never" in system_prompt_used.lower() or "not invent" in system_prompt_used.lower() or "do not" in system_prompt_used.lower()
