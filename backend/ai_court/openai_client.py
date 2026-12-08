from __future__ import annotations

import time
from typing import Iterable

from pydantic import BaseModel

from ai_court.config import AppConfig
from ai_court.exceptions import ModelJSONError, OpenAIClientError
from ai_court.services.validation_service import ValidationService


class OpenAIChatClient:
    """Thin wrapper around the OpenAI Responses API."""

    def __init__(self, config: AppConfig | None = None, model: str | None = None) -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "The installed openai package is missing the modern OpenAI client.\n"
                "Run: pip install -r requirements.txt"
            ) from exc

        self.config = config or AppConfig.from_env()
        self.model = model or self.config.openai_model
        self.client = OpenAI(
            api_key=self.config.openai_api_key,
            timeout=self.config.request_timeout_seconds,
            max_retries=self.config.openai_max_retries,
        )

    def complete(self, messages: Iterable[dict[str, str]], temperature: float = 0.7) -> str:
        attempts = self.config.openai_max_retries + 1
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                response = self.client.responses.create(
                    model=self.model,
                    input=list(messages),
                    temperature=temperature,
                )
                return response.output_text.strip()
            except Exception as exc:  # OpenAI SDK exception hierarchy can vary by version.
                last_error = exc
                if attempt < attempts - 1:
                    time.sleep(0.5 * (attempt + 1))
        raise OpenAIClientError(f"OpenAI request failed after {attempts} attempts: {last_error}")

    def complete_json(
        self,
        messages: Iterable[dict[str, str]],
        response_model: type[BaseModel],
        temperature: float = 0.2,
    ) -> BaseModel:
        base_messages = list(messages)
        attempts = self.config.openai_max_retries + 1
        last_error: Exception | None = None
        for attempt in range(attempts):
            retry_messages = list(base_messages)
            if attempt:
                retry_messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your previous response was invalid. Return strict JSON only, "
                            f"matching the {response_model.__name__} schema."
                        ),
                    }
                )
            raw = self.complete(retry_messages, temperature=temperature)
            try:
                return ValidationService.parse_json_model(raw, response_model)
            except ModelJSONError as exc:
                last_error = exc
        raise ModelJSONError(f"Failed to parse model JSON after {attempts} attempts: {last_error}")
