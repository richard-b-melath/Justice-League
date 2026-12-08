from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Union
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


CaseType = Literal[
    "criminal",
    "civil",
    "contract",
    "consumer",
    "cyber",
    "family",
    "property",
    "constitutional",
    "other",
]
UserSide = Literal[
    "prosecution/complainant/plaintiff",
    "defense/accused/defendant",
    "neutral simulation",
]
EvidenceType = Literal[
    "document",
    "testimony",
    "digital",
    "image",
    "video",
    "audio",
    "forensic",
    "circumstantial",
]
AgentRole = Literal[
    "judge",
    "prosecution_lawyer",
    "plaintiff_lawyer",
    "defense_lawyer",
    "complainant_client",
    "accused_client",
    "witness",
    "evidence_analyst",
    "court_clerk",
]
JudgeDecisionType = Literal["continue", "final_verdict"]
DocumentSourceType = Literal["text", "txt", "md"]
ReadyStatus = Literal["ready", "needs_minor_clarification", "insufficient"]
SimulationStatus = Literal["not_started", "in_progress", "paused", "final_verdict", "ended"]
CurrentAdvantage = Literal["prosecution", "defense", "balanced"]
SimulationEventType = Literal[
    "agent_turn",
    "judge_decision",
    "round_summary",
    "speaker_summaries",
]


class Party(BaseModel):
    name: str
    role: str
    description: str = ""


class ChargeOrClaim(BaseModel):
    title: str
    description: str
    statute_or_law: str = ""
    elements_to_prove: list[str] = Field(default_factory=list)


class LegalIssue(BaseModel):
    issue: str
    applicable_law: str = ""
    burden_of_proof: str = ""
    notes: str = ""


class EvidenceItem(BaseModel):
    evidence_id: str = Field(default_factory=lambda: f"E-{uuid4().hex[:8]}")
    title: str
    type: EvidenceType = "document"
    description: str
    submitted_by: str = ""
    supports_claims: list[str] = Field(default_factory=list)
    disputed: bool = False
    authenticity_score: float = Field(default=0.5, ge=0, le=1)
    relevance_score: float = Field(default=0.5, ge=0, le=1)
    admissibility_notes: str = ""
    applicable_bsa_notes: str = ""


class WitnessStatement(BaseModel):
    witness_id: str = Field(default_factory=lambda: f"W-{uuid4().hex[:8]}")
    name: str
    witness_type: str = "fact witness"
    statement: str
    reliability_notes: str = ""
    supports_side: str = ""


class CaseInput(BaseModel):
    case_title: str = "Untitled Court Simulation"
    case_type: CaseType = "criminal"
    jurisdiction: str = "India"
    state: str = ""
    district_or_court_level: str = ""
    facts: str
    timeline: list[str] = Field(default_factory=list)
    parties: list[Party] = Field(default_factory=list)
    claims_or_charges: list[ChargeOrClaim] = Field(default_factory=list)
    legal_issues: list[LegalIssue] = Field(default_factory=list)
    evidence_items: list[EvidenceItem] = Field(default_factory=list)
    witnesses: list[WitnessStatement] = Field(default_factory=list)
    complainant_narrative: str | None = None
    accused_narrative: str | None = None
    desired_outcome: str = ""
    user_side: UserSide = "neutral simulation"
    key_points: str = ""
    possible_opposing_arguments: str = ""
    extracted_from_document: bool = False

    @field_validator("jurisdiction")
    @classmethod
    def require_indian_jurisdiction(cls, value: str) -> str:
        if "india" not in value.lower():
            raise ValueError("This simulation is currently scoped to Indian law only.")
        return value

    @property
    def standard_of_proof(self) -> str:
        if self.case_type == "criminal":
            return "beyond reasonable doubt"
        return "preponderance of probabilities"


class AgentProfile(BaseModel):
    name: str
    role: AgentRole
    style: str = ""
    ethical_constraints: list[str] = Field(default_factory=list)
    jurisdiction_focus: str = "Indian law"


class AgentMemory(BaseModel):
    agent_name: str
    messages: list[dict[str, str]] = Field(default_factory=list)


class ArgumentSubmission(BaseModel):
    round_number: int
    speaker: str
    phase: str
    text: str
    evidence_references: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TranscriptEntry(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    round_number: int
    phase: str
    speaker: str
    content: str
    referenced_evidence: list[str] = Field(default_factory=list)
    objections: list[str] = Field(default_factory=list)


class Objection(BaseModel):
    round_number: int
    raised_by: str
    ground: str
    target_text: str
    ruling: str = ""
    reasoning: str = ""


class RoundScore(BaseModel):
    round_number: int
    prosecution_score: int = Field(ge=0, le=100)
    defense_score: int = Field(ge=0, le=100)
    evidence_score: int = Field(ge=0, le=100)
    notes: str = ""


class JudgeDecision(BaseModel):
    decision: JudgeDecisionType
    round_number: int
    prosecution_score: int = Field(ge=0, le=100)
    defense_score: int = Field(ge=0, le=100)
    evidence_score: int = Field(ge=0, le=100)
    reasoning: str
    legal_basis: list[str] = Field(default_factory=list)
    key_contradictions: list[str] = Field(default_factory=list)
    questions_for_next_round: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    verdict: str | None = None
    confidence: float = Field(ge=0, le=1)

    @field_validator("verdict")
    @classmethod
    def normalize_empty_verdict(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class FinalVerdict(BaseModel):
    verdict: str
    reasoning: str
    legal_basis: list[str] = Field(default_factory=list)
    relief_or_sentence_notes: str = ""
    confidence: float = Field(ge=0, le=1)
    disclaimer: str = (
        "Simulation output for education, strategy testing, and research only. "
        "It is not legal advice and does not replace a licensed Indian advocate."
    )


class RoundSummary(BaseModel):
    round_number: int
    summary_line_1: str
    summary_line_2: str
    current_advantage: CurrentAdvantage
    key_legal_shift: str


class SpeakerSummary(BaseModel):
    speaker: str
    role: str
    summary: str
    key_points: list[str] = Field(default_factory=list)


class SpeakerSummaries(BaseModel):
    round_number: int
    summaries: list[SpeakerSummary] = Field(default_factory=list)


class CourtRound(BaseModel):
    round_number: int
    submissions: list[ArgumentSubmission] = Field(default_factory=list)
    objections: list[Objection] = Field(default_factory=list)
    judge_decision: JudgeDecision | None = None
    round_summary: RoundSummary | None = None
    speaker_summaries: SpeakerSummaries | None = None


class CourtTranscript(BaseModel):
    transcript_id: str = Field(default_factory=lambda: f"T-{uuid4().hex[:10]}")
    case: CaseInput
    rounds: list[CourtRound] = Field(default_factory=list)
    final_verdict: FinalVerdict | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def model_dump_compat(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class DocumentInput(BaseModel):
    source_type: DocumentSourceType
    file_path: str | None = None
    raw_text: str
    uploaded_filename: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("file_path")
    @classmethod
    def normalize_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return str(Path(value))


class CaseExtractionResult(BaseModel):
    case_input: CaseInput
    extraction_confidence: float = Field(ge=0, le=1)
    missing_fields: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    ready_status: ReadyStatus = "needs_minor_clarification"


class RoundResult(BaseModel):
    round_number: int
    prosecution_argument: str
    defense_argument: str
    cross_examination: str
    evidence_analysis: str
    judge_decision: JudgeDecision
    two_line_summary: RoundSummary
    speaker_summaries: SpeakerSummaries
    current_advantage: CurrentAdvantage
    should_continue: bool


class RoundState(BaseModel):
    case_input: CaseInput
    round_number: int = 1
    max_rounds: int = 3
    transcript: CourtTranscript
    judge_decisions: list[JudgeDecision] = Field(default_factory=list)
    round_summaries: list[RoundSummary] = Field(default_factory=list)
    speaker_summaries: list[SpeakerSummaries] = Field(default_factory=list)
    status: SimulationStatus = "not_started"

    @property
    def is_complete(self) -> bool:
        return self.status in {"final_verdict", "ended"} or self.round_number > self.max_rounds


class AgentTurnEvent(BaseModel):
    event_type: Literal["agent_turn"] = "agent_turn"
    round_number: int
    phase: str
    agent_name: str
    role: str
    content: str
    summary: str


class JudgeDecisionEvent(BaseModel):
    event_type: Literal["judge_decision"] = "judge_decision"
    round_number: int
    scores: RoundScore
    reasoning: str
    legal_basis: list[str] = Field(default_factory=list)
    key_contradictions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    verdict: str | None = None
    decision: JudgeDecisionType
    confidence: float = Field(ge=0, le=1)


class RoundSummaryEvent(BaseModel):
    event_type: Literal["round_summary"] = "round_summary"
    round_number: int
    summary_line_1: str
    summary_line_2: str
    advantage: CurrentAdvantage
    should_continue: bool


class SpeakerSummariesEvent(BaseModel):
    event_type: Literal["speaker_summaries"] = "speaker_summaries"
    round_number: int
    summaries: list[SpeakerSummary] = Field(default_factory=list)


SimulationEvent = Union[
    AgentTurnEvent,
    JudgeDecisionEvent,
    RoundSummaryEvent,
    SpeakerSummariesEvent,
]
