from __future__ import annotations

from ai_court.models import CaseExtractionResult, DocumentInput
from ai_court.openai_client import OpenAIChatClient
from ai_court.prompts.extraction_prompts import (
    CASE_EXTRACTION_JSON_INSTRUCTIONS,
    CASE_EXTRACTION_SYSTEM_PROMPT,
)


class CaseExtractor:
    def __init__(self, client: OpenAIChatClient) -> None:
        self.client = client

    def extract(self, document: DocumentInput) -> CaseExtractionResult:
        messages = [
            {"role": "system", "content": CASE_EXTRACTION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"""
Extract a structured Indian-law courtroom simulation case from this document.

Source type: {document.source_type}
Uploaded filename: {document.uploaded_filename or "pasted text"}

Document:
{document.raw_text}

{CASE_EXTRACTION_JSON_INSTRUCTIONS}
""".strip(),
            },
        ]
        result = self.client.complete_json(
            messages,
            response_model=CaseExtractionResult,
            temperature=0.1,
        )
        assert isinstance(result, CaseExtractionResult)
        result.case_input.extracted_from_document = True
        return result
