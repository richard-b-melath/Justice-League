from ai_court.config import AppConfig
from ai_court.models import (
    AgentTurnEvent,
    CaseInput,
    ChargeOrClaim,
    JudgeDecision,
    JudgeDecisionEvent,
    Party,
    RoundSummary,
    RoundSummaryEvent,
    SpeakerSummaries,
    SpeakerSummariesEvent,
    SpeakerSummary,
)
from ai_court.workflows.round_controller import RoundController


class FakeClient:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, messages, temperature=0.7):
        self.calls += 1
        return f"response {self.calls}"

    def complete_json(self, messages, response_model, temperature=0.2):
        if response_model is JudgeDecision:
            return JudgeDecision(
                decision="continue",
                round_number=1,
                prosecution_score=72,
                defense_score=61,
                evidence_score=68,
                reasoning="The record requires one more round.",
                legal_basis=["BSA relevance"],
                key_contradictions=[],
                questions_for_next_round=["Clarify CCTV source."],
                warnings=[],
                verdict=None,
                confidence=0.7,
            )
        if response_model is RoundSummary:
            return RoundSummary(
                round_number=1,
                summary_line_1="The round centered on the disputed use of force.",
                summary_line_2="The prosecution gained ground, while the defense preserved evidentiary doubt.",
                current_advantage="prosecution",
                key_legal_shift="Medical evidence became more central.",
            )
        if response_model is SpeakerSummaries:
            return SpeakerSummaries(
                round_number=1,
                summaries=[
                    SpeakerSummary(
                        speaker="Prosecution Lawyer",
                        role="prosecution_lawyer",
                        summary="The prosecution emphasized injury and force.",
                        key_points=["injury", "force"],
                    )
                ],
            )
        raise AssertionError("Unexpected response model")


def test_round_controller_runs_one_round_and_pauses() -> None:
    case = CaseInput(
        case_title="Test Assault",
        facts="The complainant alleges assault in Delhi with medical evidence and unclear CCTV.",
        parties=[Party(name="A", role="complainant"), Party(name="B", role="accused")],
        claims_or_charges=[ChargeOrClaim(title="Assault allegation", description="Use of force")],
    )
    config = AppConfig(openai_api_key="test", max_court_rounds=3)
    controller = RoundController(case, FakeClient(), config)  # type: ignore[arg-type]

    controller.start_simulation()
    events = list(controller.run_next_round())
    result = controller.get_round_result()

    agent_events = [event for event in events if isinstance(event, AgentTurnEvent)]
    assert agent_events
    assert all(event.summary for event in agent_events)
    assert any(isinstance(event, JudgeDecisionEvent) for event in events)
    assert any(isinstance(event, SpeakerSummariesEvent) for event in events)
    assert isinstance(events[-1], RoundSummaryEvent)
    assert result is not None
    assert result.speaker_summaries.summaries
    assert result.round_number == 1
    assert result.should_continue
    assert controller.state.status == "paused"
    assert controller.transcript_service.save_json().exists()
