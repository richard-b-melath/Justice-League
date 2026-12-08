from __future__ import annotations


class AICourtError(Exception):
    """Base exception for the court simulation backend."""


class ModelJSONError(AICourtError):
    """Raised when a model response cannot be parsed into the expected schema."""


class CaseValidationError(AICourtError):
    """Raised when a case is not sufficient to start a simulation."""


class OpenAIClientError(AICourtError):
    """Raised when the OpenAI client fails after retry attempts."""
