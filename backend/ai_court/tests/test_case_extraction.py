from ai_court.ingestion.case_validator import CaseValidator
from ai_court.ingestion.document_loader import DocumentLoader
from ai_court.models import CaseExtractionResult, CaseInput, ChargeOrClaim, Party


def test_document_loader_normalizes_pasted_text() -> None:
    document = DocumentLoader().from_text("Line 1\r\n\r\n\r\nLine   2")

    assert document.source_type == "text"
    assert document.raw_text == "Line 1\n\nLine 2"


def test_case_validator_marks_ready_case() -> None:
    result = CaseExtractionResult(
        case_input=CaseInput(
            facts="The complainant alleges assault in Delhi with medical evidence and witnesses.",
            parties=[Party(name="A", role="complainant"), Party(name="B", role="accused")],
            claims_or_charges=[
                ChargeOrClaim(title="Assault allegation", description="Alleged use of force")
            ],
            extracted_from_document=True,
        ),
        extraction_confidence=0.8,
        missing_fields=[],
        contradictions=[],
        warnings=[],
        ready_status="needs_minor_clarification",
    )

    validated = CaseValidator().validate_extraction(result)

    assert validated.ready_status == "ready"
