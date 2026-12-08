from __future__ import annotations

from ai_court.models import ArgumentSubmission, CourtRound, CourtTranscript, JudgeDecision


class CourtClerkAgent:
    def __init__(self, transcript: CourtTranscript) -> None:
        self.transcript = transcript

    def record_submission(self, submission: ArgumentSubmission) -> None:
        self._round(submission.round_number).submissions.append(submission)

    def record_judge_decision(self, round_number: int, decision: JudgeDecision) -> None:
        self._round(round_number).judge_decision = decision

    def _round(self, round_number: int) -> CourtRound:
        for court_round in self.transcript.rounds:
            if court_round.round_number == round_number:
                return court_round
        court_round = CourtRound(round_number=round_number)
        self.transcript.rounds.append(court_round)
        return court_round
