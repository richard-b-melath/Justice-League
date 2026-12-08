from ai_court.models import JudgeDecision
from ai_court.services.validation_service import ValidationService


def test_judge_decision_parses_strict_json() -> None:
    raw = """
    {
      "decision": "continue",
      "round_number": 1,
      "prosecution_score": 60,
      "defense_score": 50,
      "evidence_score": 40,
      "reasoning": "More evidence is needed.",
      "legal_basis": ["BSA relevance and admissibility"],
      "key_contradictions": [],
      "questions_for_next_round": ["Who produced the document?"],
      "warnings": ["No final legal advice."],
      "verdict": null,
      "confidence": 0.62
    }
    """

    decision = ValidationService.parse_json_model(raw, JudgeDecision)

    assert decision.decision == "continue"
    assert decision.evidence_score == 40
    assert decision.verdict is None


def test_judge_decision_rejects_bad_score() -> None:
    raw = """
    {
      "decision": "continue",
      "round_number": 1,
      "prosecution_score": 120,
      "defense_score": 5,
      "evidence_score": 4,
      "reasoning": "Invalid score.",
      "legal_basis": [],
      "key_contradictions": [],
      "questions_for_next_round": [],
      "warnings": [],
      "verdict": null,
      "confidence": 0.5
    }
    """

    try:
        ValidationService.parse_json_model(raw, JudgeDecision)
    except Exception as exc:
        assert "Invalid JudgeDecision JSON" in str(exc)
    else:
        raise AssertionError("Expected invalid judge JSON")
