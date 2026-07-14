"""
Resume Agent (PRD section 11).

Responsibility: given an uploaded resume file (PDF or DOCX), extract the
raw text, then ask the LLM to structure it into JSON:
  skills, technologies, experience, industries, education,
  languages, certifications, years_of_experience

This structured JSON becomes the ground truth the Matching Agent and the
Resume Optimization Agent are allowed to draw from -- nothing beyond it.
"""
from pathlib import Path

import pdfplumber
from docx import Document

from agents.base import call_llm, parse_json_response

SYSTEM_PROMPT = """You are a resume parser. Extract ONLY information that is
explicitly present in the resume text. Never infer or invent skills,
experience, education, or certifications that are not stated.

Return strict JSON with exactly this shape:
{
  "skills": [string],
  "technologies": [string],
  "experience": [
    {"title": string, "company": string, "start": string, "end": string, "bullets": [string]}
  ],
  "industries": [string],
  "education": [{"degree": string, "institution": string, "year": string}],
  "languages": [string],
  "certifications": [string],
  "years_of_experience": number
}
"""


class ResumeAgent:
    def extract_text(self, file_path: str) -> str:
        path = Path(file_path)
        if path.suffix.lower() == ".pdf":
            text_chunks = []
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    text_chunks.append(page.extract_text() or "")
            return "\n".join(text_chunks)
        elif path.suffix.lower() in (".docx", ".doc"):
            doc = Document(path)
            return "\n".join(p.text for p in doc.paragraphs)
        else:
            raise ValueError(f"Unsupported resume format: {path.suffix}")

    def parse(self, file_path: str) -> dict:
        raw_text = self.extract_text(file_path)
        raw_response = call_llm(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=f"Resume text:\n\n{raw_text}",
            json_mode=True,
        )
        structured = parse_json_response(raw_response)
        structured["raw_text"] = raw_text
        return structured
