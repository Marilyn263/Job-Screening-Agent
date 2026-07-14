"""
Resume Optimization Agent (PRD section 7).

HARD RULE, enforced via the system prompt below: this agent may only
reorder, emphasize, re-summarize, and improve wording/ATS-compatibility of
what already exists in parsed_resume. It must never introduce a skill,
employer, title, certification, or education entry that isn't already
present in the ground-truth JSON produced by the Resume Agent.
"""
from docx import Document

from agents.base import call_llm

SYSTEM_PROMPT = """You tailor resumes for a specific job. You are given the
candidate's ground-truth structured resume data and a target job's
requirements.

STRICT RULES (never violate these):
- Do NOT invent or add any skill, technology, employer, job title,
  certification, degree, or achievement that is not already present in the
  candidate's structured resume data.
- You MAY reorder sections/bullets, rephrase for clarity and impact,
  emphasize the most relevant existing experience, and improve ATS keyword
  alignment using terminology that already matches something the candidate
  truly has.
- If the candidate is missing something the job wants, do not paper over
  it -- simply don't fabricate it.

Output a complete, ready-to-use resume in clean plain text with clear
section headers (Summary, Skills, Experience, Education, Certifications).
"""


class ResumeOptimizationAgent:
    def generate_tailored_text(self, parsed_resume: dict, job_requirements: dict) -> str:
        payload = {
            "candidate_resume": parsed_resume,
            "job_requirements": job_requirements,
        }
        return call_llm(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=str(payload),
            json_mode=False,
        )

    def save_as_docx(self, tailored_text: str, output_path: str) -> str:
        """Very simple text->docx writer: one paragraph per line, bold
        section headers (all-caps or ending with ':'). Good enough as a
        starting point -- swap in a nicer template later if you like."""
        doc = Document()
        for line in tailored_text.splitlines():
            stripped = line.strip()
            if not stripped:
                doc.add_paragraph("")
                continue
            if stripped.isupper() or stripped.endswith(":"):
                doc.add_heading(stripped, level=2)
            else:
                doc.add_paragraph(stripped)
        doc.save(output_path)
        return output_path
