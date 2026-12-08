from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ai_court.config import TRANSCRIPTS_DIR
from ai_court.models import (
    ArgumentSubmission,
    CourtTranscript,
    FinalVerdict,
    JudgeDecision,
    RoundSummary,
    SpeakerSummaries,
)


class TranscriptService:
    def __init__(self, transcript: CourtTranscript, output_dir: Path = TRANSCRIPTS_DIR) -> None:
        self.transcript = transcript
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def record_submission(
        self,
        round_number: int,
        speaker: str,
        phase: str,
        text: str,
        evidence_references: list[str] | None = None,
    ) -> ArgumentSubmission:
        submission = ArgumentSubmission(
            round_number=round_number,
            speaker=speaker,
            phase=phase,
            text=text,
            evidence_references=evidence_references or [],
        )
        court_round = self._round(round_number)
        court_round.submissions.append(submission)
        self._touch()
        self.save_json()
        return submission

    def record_judge_decision(self, round_number: int, decision: JudgeDecision) -> None:
        self._round(round_number).judge_decision = decision
        if decision.decision == "final_verdict":
            self.transcript.final_verdict = FinalVerdict(
                verdict=decision.verdict or "No explicit verdict stated.",
                reasoning=decision.reasoning,
                legal_basis=decision.legal_basis,
                confidence=decision.confidence,
            )
        self._touch()
        self.save_json()

    def record_round_summary(self, round_number: int, summary: RoundSummary) -> None:
        self._round(round_number).round_summary = summary
        self._touch()
        self.save_json()

    def record_speaker_summaries(self, round_number: int, summaries: SpeakerSummaries) -> None:
        self._round(round_number).speaker_summaries = summaries
        self._touch()
        self.save_json()

    def save_json(self) -> Path:
        path = self.output_dir / f"{self.transcript.transcript_id}.json"
        path.write_text(
            json.dumps(self.transcript.model_dump_compat(), indent=2),
            encoding="utf-8",
        )
        return path

    def save_markdown(self) -> Path:
        path = self.output_dir / f"{self.transcript.transcript_id}.md"
        lines = [f"# {self.transcript.case.case_title}", ""]
        for court_round in self.transcript.rounds:
            lines.extend([f"## Round {court_round.round_number}", ""])
            for submission in court_round.submissions:
                lines.extend([f"### {submission.speaker} ({submission.phase})", submission.text, ""])
            if court_round.judge_decision:
                lines.extend(["### Judge", court_round.judge_decision.reasoning, ""])
            if court_round.round_summary:
                lines.extend(
                    [
                        "### Round Summary",
                        f"1. {court_round.round_summary.summary_line_1}",
                        f"2. {court_round.round_summary.summary_line_2}",
                        "",
                    ]
                )
            if court_round.speaker_summaries:
                lines.extend(["### Speaker Summaries"])
                for item in court_round.speaker_summaries.summaries:
                    lines.extend([f"- {item.speaker} ({item.role}): {item.summary}"])
                lines.append("")
        if self.transcript.final_verdict:
            lines.extend(["## Final Verdict", self.transcript.final_verdict.verdict, ""])
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def _round(self, round_number: int):
        for court_round in self.transcript.rounds:
            if court_round.round_number == round_number:
                return court_round
        from ai_court.models import CourtRound

        court_round = CourtRound(round_number=round_number)
        self.transcript.rounds.append(court_round)
        return court_round

    def _touch(self) -> None:
        self.transcript.updated_at = datetime.now(timezone.utc)
