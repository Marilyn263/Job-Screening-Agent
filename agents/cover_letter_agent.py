"""
Cover Letter Agent (PRD section 8).

Generates a unique, professional, ATS-friendly cover letter per
application, grounded only in the candidate's real resume data plus the
specific job's company/title/description.
"""
from docx import Document

from agents.base import call_llm

SYSTEM_PROMPT = """You write concise, professional, ATS-friendly cover
letters. Ground every claim about the candidate strictly in the provided
structured resume data -- never invent experience, skills, or achievements.

Structure: brief opening naming the role and company, 2-3 body paragraphs
connecting real candidate experience to the job's actual requirements, a
short closing. Keep it under 350 words. Plain text output, no markdown.
"""


class CoverLetterAgent:
    def generate(
        self,
        parsed_resume: dict,
        job_requirements: dict,
        company: str,
        job_title: str,
    ) -> str:
        payload = {
            "company": company,
            "job_title": job_title,
            "candidate_resume": parsed_resume,
            "job_requirements": job_requirements,
        }
        return call_llm(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=str(payload),
            json_mode=False,
        )

    def save_as_docx(self, letter_text: str, output_path: str) -> str:
        doc = Document()
        for paragraph in letter_text.split("\n\n"):
            doc.add_paragraph(paragraph.strip())
        doc.save(output_path)
        return output_path
