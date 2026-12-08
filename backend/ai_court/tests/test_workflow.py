from ai_court.models import CaseInput, CourtTranscript, RoundState


def test_round_state_starts_not_complete() -> None:
    case = CaseInput(facts="A detailed Indian-law fact pattern for simulation.")
    state = RoundState(
        case_input=case,
        max_rounds=3,
        transcript=CourtTranscript(case=case),
    )

    assert state.round_number == 1
    assert not state.is_complete
