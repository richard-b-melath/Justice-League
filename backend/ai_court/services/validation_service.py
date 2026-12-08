from __future__ import annotations

import json
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ai_court.exceptions import CaseValidationError, ModelJSONError
from ai_court.models import CaseInput


T = TypeVar("T", bound=BaseModel)


class ValidationService:
    @staticmethod
    def validate_case(case_input: CaseInput) -> None:
        errors: list[str] = []
        if len(case_input.facts.strip()) < 20:
            errors.append("Case facts should contain at least a short factual narrative.")
        if not case_input.parties:
            errors.append("At least one party should be identified.")
        if case_input.case_type == "criminal" and not case_input.claims_or_charges:
            errors.append("Criminal simulations should include at least one charge or alleged offence.")
        if errors:
            raise CaseValidationError("\n".join(errors))

    @staticmethod
    def parse_json_model(raw: str, response_model: type[T]) -> T:
        try:
            payload = _extract_json_object(raw)
            return response_model.model_validate(payload)
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
            raise ModelJSONError(f"Invalid {response_model.__name__} JSON: {exc}") from exc


def _extract_json_object(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()

    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise
        value = json.loads(text[start : end + 1])

    if not isinstance(value, dict):
        raise TypeError("Expected a JSON object.")
    return value
