"""Shared AI Pipe/OpenAI-compatible structured JSON generation."""

import json
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.errors import AppError

logger = logging.getLogger(__name__)
ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


async def generate_structured_json(
    system_prompt: str,
    user_prompt: str,
    response_schema: type[ResponseModel],
) -> ResponseModel:
    """Ask AI Pipe for JSON matching a Pydantic schema, with a strict timeout."""
    settings = get_settings()
    if not settings.aipipe_token:
        raise AppError(503, "AI_SERVICE_UNAVAILABLE", "The AI assistant is not configured.")

    schema = response_schema.model_json_schema()
    full_system_prompt = (
        f"{system_prompt}\n\nReturn only valid JSON matching this schema:\n"
        f"{json.dumps(schema, ensure_ascii=False)}"
    )
    try:
        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
            response = await client.post(
                f"{settings.aipipe_base_url.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.aipipe_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.aipipe_model,
                    "messages": [
                        {"role": "system", "content": full_system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
        response.raise_for_status()
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        if not content:
            raise ValueError("The AI provider returned no JSON content.")
        return response_schema.model_validate_json(content)
    except (
        httpx.HTTPError,
        KeyError,
        IndexError,
        TypeError,
        ValidationError,
        json.JSONDecodeError,
        ValueError,
    ) as exc:
        logger.warning("AI Pipe request failed: %s", exc)
        raise AppError(503, "AI_SERVICE_UNAVAILABLE", "The AI assistant is temporarily unavailable. Please try again.") from exc
