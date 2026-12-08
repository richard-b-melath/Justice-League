from pydantic import ValidationError

from ai_court.models import CaseInput, ChargeOrClaim, EvidenceItem, Party
from ai_court.services.validation_service import ValidationService


def test_case_input_defaults_to_indian_criminal_standard() -> None:
    case = CaseInput(
        facts="The complainant alleges a recent assault supported by medical records.",
        parties=[Party(name="A", role="complainant"), Party(name="B", role="accused")],
        claims_or_charges=[ChargeOrClaim(title="Assault allegation", description="Use of force")],
    )

    assert case.jurisdiction == "India"
    assert case.standard_of_proof == "beyond reasonable doubt"


def test_case_rejects_non_indian_jurisdiction() -> None:
    try:
        CaseInput(facts="A sufficiently detailed fact pattern.", jurisdiction="United Kingdom")
    except ValidationError as exc:
        assert "Indian law only" in str(exc)
    else:
        raise AssertionError("Expected validation error")


def test_evidence_scores_are_bounded() -> None:
    try:
        EvidenceItem(title="CCTV", description="Footage", authenticity_score=1.5)
    except ValidationError as exc:
        assert "less than or equal to 1" in str(exc)
    else:
        raise AssertionError("Expected validation error")


def test_validation_requires_criminal_charge() -> None:
    case = CaseInput(
        facts="The complainant alleges a detailed criminal incident with a clear timeline.",
        parties=[Party(name="A", role="complainant")],
    )

    try:
        ValidationService.validate_case(case)
    except Exception as exc:
        assert "Criminal simulations" in str(exc)
    else:
        raise AssertionError("Expected validation error")
