"""
Shared LLM helper used by every agent.

Keeping this in one place means: one spot to swap models, one spot to
add retry logic, one spot to enforce "respond with JSON only" parsing.
"""
import json
from openai import OpenAI

from backend.core.config import settings

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def call_llm(system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
    """
    Single entry point for all LLM calls. Returns raw text.
    Set json_mode=True to ask the model to return JSON only (still parse
    defensively on the caller side -- models occasionally wrap output in
    ```json fences despite instructions).
    """
    client = get_client()
    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"} if json_mode else None,
        temperature=0.2,
    )
    return response.choices[0].message.content


def parse_json_response(raw_text: str) -> dict:
    """Strip markdown fences if present, then json.loads."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())
