from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from ai_court.agents import (
    AccusedClientAgent,
    EvidenceAnalystAgent,
    JudgeAgent,
    LawyerAgent,
    OppositionClientAgent,
    WitnessAgent,
)
from ai_court.config import AppConfig
from ai_court.models import (
    AgentTurnEvent,
    CaseInput,
    CourtTranscript,
    JudgeDecisionEvent,
    RoundResult,
    RoundScore,
    RoundState,
    RoundSummaryEvent,
    SimulationEvent,
    SpeakerSummariesEvent,
)
from ai_court.openai_client import OpenAIChatClient
from ai_court.services import EvidenceService, LawReferenceService, SummaryService, TranscriptService


@dataclass
class RoundController:
    case_input: CaseInput
    client: OpenAIChatClient
    config: AppConfig

    def __post_init__(self) -> None:
        self.judge = JudgeAgent(self.client)
        self.prosecution = LawyerAgent("Prosecution", self.client)
        self.defense = LawyerAgent("Defense", self.client)
        self.evidence_analyst = EvidenceAnalystAgent(self.client)
        self.opposition_client = OppositionClientAgent(
            "Opposition Client",
            self.client,
            self.case_input.complainant_narrative or self.case_input.facts,
            profile="document-grounded",
        )
        self.accused_client = AccusedClientAgent(
            "Accused Client",
            self.client,
            self.case_input.accused_narrative or self.case_input.facts,
            profile="document-grounded",
        )
        self.summary_service = SummaryService(self.client)
        self.state = RoundState(
            case_input=self.case_input,
            max_rounds=self.config.max_court_rounds,
            transcript=CourtTranscript(case=self.case_input),
            status="not_started",
        )
        self.transcript_service = TranscriptService(self.state.transcript)
        self._last_round_result: RoundResult | None = None

    def start_simulation(self) -> RoundState:
        self.state.status = "paused"
        self.transcript_service.save_json()
        return self.state

    def run_next_round(self) -> Iterator[SimulationEvent]:
        if self.state.is_complete:
            raise RuntimeError("Simulation is already complete.")

        self.state.status = "in_progress"
        round_number = self.state.round_number
        case_context = self._case_context()
        history = self._formatted_history()
        speaker_outputs: list[dict[str, str]] = []

        prosecution_argument = self.prosecution.present_argument(round_number, case_context, history)
        self._record(round_number, "PROSECUTION", "argument", prosecution_argument)
        speaker_outputs.append(_speaker_output("Prosecution Lawyer", "prosecution_lawyer", prosecution_argument))
        yield self._agent_event(round_number, "prosecution_argument", "Prosecution Lawyer", "prosecution_lawyer", prosecution_argument)

        defense_argument = self.defense.rebut(
            round_number,
            case_context,
            prosecution_argument,
            self._formatted_history(),
        )
        self._record(round_number, "DEFENSE", "rebuttal", defense_argument)
        speaker_outputs.append(_speaker_output("Defense Lawyer", "defense_lawyer", defense_argument))
        yield self._agent_event(round_number, "defense_argument", "Defense Lawyer", "defense_lawyer", defense_argument)

        evidence_analysis = self.evidence_analyst.analyze(case_context, self._formatted_history())
        self._record(round_number, "EVIDENCE ANALYST", "evidence_analysis", evidence_analysis)
        speaker_outputs.append(_speaker_output("Evidence Analyst", "evidence_analyst", evidence_analysis))
        yield self._agent_event(round_number, "evidence_analysis", "Evidence Analyst", "evidence_analyst", evidence_analysis)

        prosecution_question = self.prosecution.cross_question(
            "Accused Client",
            case_context,
            self._formatted_history(),
        )
        self._record(round_number, "PROSECUTION", "cross_question", prosecution_question)
        speaker_outputs.append(_speaker_output("Prosecution Lawyer", "prosecution_lawyer", prosecution_question))
        yield self._agent_event(round_number, "prosecution_cross", "Prosecution Lawyer", "prosecution_lawyer", prosecution_question)

        accused_response = self.accused_client.respond_to_question(prosecution_question, case_context)
        self._record(round_number, "CLIENT RESPONSE - ACCUSED", "answer", accused_response)
        speaker_outputs.append(_speaker_output("Accused Client", "accused_client", accused_response))
        yield self._agent_event(round_number, "accused_response", "Accused Client", "accused_client", accused_response)

        defense_question = self.defense.cross_question(
            "Opposition Client",
            case_context,
            self._formatted_history(),
        )
        self._record(round_number, "DEFENSE", "cross_question", defense_question)
        speaker_outputs.append(_speaker_output("Defense Lawyer", "defense_lawyer", defense_question))
        yield self._agent_event(round_number, "defense_cross", "Defense Lawyer", "defense_lawyer", defense_question)

        opposition_response = self.opposition_client.respond_to_question(defense_question, case_context)
        self._record(round_number, "CLIENT RESPONSE - OPPOSITION", "answer", opposition_response)
        speaker_outputs.append(_speaker_output("Complainant Client", "complainant_client", opposition_response))
        yield self._agent_event(round_number, "complainant_response", "Complainant Client", "complainant_client", opposition_response)

        witness_output = ""
        if self.case_input.witnesses:
            witness = WitnessAgent(self.client, self.case_input.witnesses[0])
            witness_output = witness.answer(
                "Briefly state the testimony most relevant to this round and any uncertainty."
            )
            self._record(round_number, witness.name.upper(), "witness_testimony", witness_output)
            speaker_outputs.append(_speaker_output(witness.name, "witness", witness_output))
            yield self._agent_event(round_number, "witness_testimony", witness.name, "witness", witness_output)

        round_transcript = self._round_transcript(
            round_number,
            prosecution_argument,
            defense_argument,
            prosecution_question,
            accused_response,
            defense_question,
            opposition_response,
            evidence_analysis,
            witness_output,
        )

        judge_decision = self.judge.evaluate_round(
            round_number,
            self.case_input,
            case_context,
            round_transcript,
            self._formatted_history(),
            is_final_round=round_number >= self.state.max_rounds,
        )
        self.state.judge_decisions.append(judge_decision)
        self.transcript_service.record_judge_decision(round_number, judge_decision)
        speaker_outputs.append(_speaker_output("Judge", "judge", judge_decision.reasoning))

        yield JudgeDecisionEvent(
            round_number=round_number,
            scores=RoundScore(
                round_number=round_number,
                prosecution_score=judge_decision.prosecution_score,
                defense_score=judge_decision.defense_score,
                evidence_score=judge_decision.evidence_score,
                notes=judge_decision.reasoning,
            ),
            reasoning=judge_decision.reasoning,
            legal_basis=judge_decision.legal_basis,
            key_contradictions=judge_decision.key_contradictions,
            warnings=judge_decision.warnings,
            verdict=judge_decision.verdict,
            decision=judge_decision.decision,
            confidence=judge_decision.confidence,
        )

        try:
            summary = self.summary_service.summarize_round(
                self.case_input,
                round_number,
                round_transcript,
                judge_decision,
            )
        except Exception:
            summary = SummaryService.fallback_summary(round_number, judge_decision)
        self.state.round_summaries.append(summary)
        self.transcript_service.record_round_summary(round_number, summary)

        try:
            speaker_summaries = self.summary_service.summarize_speakers(
                self.case_input,
                round_number,
                speaker_outputs,
            )
        except Exception:
            speaker_summaries = SummaryService.fallback_speaker_summaries(
                round_number,
                speaker_outputs,
            )
        self.state.speaker_summaries.append(speaker_summaries)
        self.transcript_service.record_speaker_summaries(round_number, speaker_summaries)

        should_continue = (
            judge_decision.decision == "continue"
            and round_number < self.state.max_rounds
        )
        self.state.status = "paused" if should_continue else "final_verdict"
        self.state.round_number += 1
        self.transcript_service.save_markdown()

        self._last_round_result = RoundResult(
            round_number=round_number,
            prosecution_argument=prosecution_argument,
            defense_argument=defense_argument,
            cross_examination=(
                f"Prosecution to accused: {prosecution_question}\n"
                f"Accused response: {accused_response}\n\n"
                f"Defense to complainant: {defense_question}\n"
                f"Complainant response: {opposition_response}"
            ),
            evidence_analysis=evidence_analysis,
            judge_decision=judge_decision,
            two_line_summary=summary,
            speaker_summaries=speaker_summaries,
            current_advantage=summary.current_advantage,
            should_continue=should_continue,
        )
        yield SpeakerSummariesEvent(
            round_number=round_number,
            summaries=speaker_summaries.summaries,
        )
        yield RoundSummaryEvent(
            round_number=round_number,
            summary_line_1=summary.summary_line_1,
            summary_line_2=summary.summary_line_2,
            advantage=summary.current_advantage,
            should_continue=should_continue,
        )

    def end_simulation(self) -> RoundState:
        self.state.status = "ended"
        self.transcript_service.save_json()
        self.transcript_service.save_markdown()
        return self.state

    def get_round_result(self) -> RoundResult | None:
        if self._last_round_result is not None:
            return self._last_round_result
        if not self.state.judge_decisions or not self.state.round_summaries:
            return None
        round_number = self.state.judge_decisions[-1].round_number
        court_round = next(
            (item for item in self.state.transcript.rounds if item.round_number == round_number),
            None,
        )
        if court_round is None:
            return None
        submissions = {item.phase: item.text for item in court_round.submissions}
        return RoundResult(
            round_number=round_number,
            prosecution_argument=submissions.get("argument", ""),
            defense_argument=submissions.get("rebuttal", ""),
            cross_examination="\n".join(
                item.text for item in court_round.submissions if item.phase in {"cross_question", "answer"}
            ),
            evidence_analysis=EvidenceService.summarize_evidence(self.case_input),
            judge_decision=self.state.judge_decisions[-1],
            two_line_summary=self.state.round_summaries[-1],
            speaker_summaries=self.state.speaker_summaries[-1],
            current_advantage=self.state.round_summaries[-1].current_advantage,
            should_continue=self.state.status == "paused",
        )

    def get_transcript(self) -> CourtTranscript:
        return self.state.transcript

    def _record(self, round_number: int, speaker: str, phase: str, text: str) -> None:
        self.transcript_service.record_submission(round_number, speaker, phase, text)

    def _formatted_history(self) -> str:
        parts: list[str] = []
        for court_round in self.state.transcript.rounds:
            for submission in court_round.submissions:
                parts.append(
                    f"Round {submission.round_number} - {submission.speaker} "
                    f"({submission.phase}):\n{submission.text}"
                )
        return "\n\n".join(parts)

    def _case_context(self) -> str:
        case = self.case_input
        law_refs = "\n".join(f"- {item}" for item in LawReferenceService.default_framework(case))
        parties = "\n".join(f"- {party.name}: {party.role}. {party.description}" for party in case.parties)
        charges = "\n".join(
            f"- {claim.title}: {claim.description} ({claim.statute_or_law or 'law to be argued'})"
            for claim in case.claims_or_charges
        )
        issues = "\n".join(f"- {issue.issue}: {issue.applicable_law}" for issue in case.legal_issues)
        witnesses = "\n".join(
            f"- {witness.name}: {witness.witness_type}. {witness.statement}"
            for witness in case.witnesses
        )
        return (
            f"Case title: {case.case_title}\n"
            f"Case type: {case.case_type}\n"
            f"Jurisdiction: {case.jurisdiction}\n"
            f"Standard of proof: {case.standard_of_proof}\n\n"
            f"Indian legal framework:\n{law_refs}\n\n"
            f"Facts:\n{case.facts}\n\n"
            f"Complainant narrative:\n{case.complainant_narrative or 'Not separately supplied'}\n\n"
            f"Accused/defendant narrative:\n{case.accused_narrative or 'Not separately supplied'}\n\n"
            f"Timeline:\n{chr(10).join(f'- {item}' for item in case.timeline) or 'Not supplied'}\n\n"
            f"Parties:\n{parties or 'Not supplied'}\n\n"
            f"Claims or charges:\n{charges or 'Not supplied'}\n\n"
            f"Legal issues:\n{issues or 'Not supplied'}\n\n"
            f"Witnesses:\n{witnesses or 'Not supplied'}\n\n"
            f"Evidence:\n{EvidenceService.summarize_evidence(case)}\n\n"
            f"Possible opposing arguments:\n{case.possible_opposing_arguments or 'Not supplied'}"
        )

    @staticmethod
    def _round_transcript(
        round_number: int,
        prosecution_argument: str,
        defense_argument: str,
        prosecution_question: str,
        accused_response: str,
        defense_question: str,
        opposition_response: str,
        evidence_analysis: str,
        witness_output: str = "",
    ) -> str:
        return f"""
Round {round_number}
PROSECUTION ARGUMENT:
{prosecution_argument}

DEFENSE RESPONSE:
{defense_argument}

PROSECUTION QUESTION TO ACCUSED:
{prosecution_question}

ACCUSED RESPONSE:
{accused_response}

DEFENSE QUESTION TO COMPLAINANT:
{defense_question}

COMPLAINANT RESPONSE:
{opposition_response}

EVIDENCE ANALYSIS:
{evidence_analysis}

WITNESS TESTIMONY:
{witness_output or "No witness testimony in this round."}
""".strip()

    @staticmethod
    def _agent_event(
        round_number: int,
        phase: str,
        agent_name: str,
        role: str,
        content: str,
    ) -> AgentTurnEvent:
        return AgentTurnEvent(
            round_number=round_number,
            phase=phase,
            agent_name=agent_name,
            role=role,
            content=content,
            summary=_one_line_summary(content),
        )


def _speaker_output(speaker: str, role: str, content: str) -> dict[str, str]:
    return {"speaker": speaker, "role": role, "content": content}


def _one_line_summary(content: str, max_chars: int = 180) -> str:
    clean = re.sub(r"\s+", " ", content).strip()
    if not clean:
        return "No substantive statement was recorded."
    clean = _first_sentence(clean)
    if len(clean) <= max_chars:
        return clean
    return _truncate_at_word(clean, max_chars)


def _first_sentence(text: str) -> str:
    abbreviations = {
        "Mr.",
        "Mrs.",
        "Ms.",
        "Dr.",
        "Prof.",
        "Sr.",
        "Jr.",
        "St.",
        "No.",
        "vs.",
        "v.",
    }
    for index, char in enumerate(text):
        if char not in ".?!":
            continue
        start = max(0, text.rfind(" ", 0, index) + 1)
        token = text[start : index + 1]
        if token in abbreviations:
            continue
        if index + 1 == len(text) or text[index + 1].isspace():
            return text[: index + 1].strip()
    return text


def _truncate_at_word(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    limit = max_chars - 3
    candidate = text[:limit].rstrip()
    last_space = candidate.rfind(" ")
    if last_space > max_chars // 2:
        candidate = candidate[:last_space].rstrip()
    return candidate.rstrip(" ,;:") + "..."
