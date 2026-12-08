from __future__ import annotations

from ai_court.models import JudgeDecision, RoundScore


class ScoringService:
    @staticmethod
    def from_judge_decision(round_number: int, decision: JudgeDecision) -> RoundScore:
        return RoundScore(
            round_number=round_number,
            prosecution_score=decision.prosecution_score,
            defense_score=decision.defense_score,
            evidence_score=decision.evidence_score,
            notes=decision.reasoning,
        )
