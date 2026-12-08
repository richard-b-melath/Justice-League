from ai_court.workflows.round_controller import _one_line_summary


def test_agent_summary_does_not_stop_at_mr_abbreviation() -> None:
    text = (
        "Mr. Verma, can you confirm whether you raised your voice before the accused "
        "physically engaged with you?"
    )

    summary = _one_line_summary(text)

    assert summary.startswith("Mr. Verma")
    assert summary.endswith("?")


def test_agent_summary_truncates_at_word_boundary() -> None:
    text = (
        "The most relevant testimony from my statement is that the complainant was "
        "aggressive and disruptive, but there is some uncertainty because visibility "
        "and memory may be limited during a stressful retail altercation."
    )

    summary = _one_line_summary(text, max_chars=120)

    assert len(summary) <= 120
    assert not summary.endswith("empl...")
    assert summary.endswith("...")
