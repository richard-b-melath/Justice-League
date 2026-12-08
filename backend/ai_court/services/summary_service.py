from __future__ import annotations

from typing import TYPE_CHECKING

from ai_court.models import CaseInput, JudgeDecision, RoundSummary, SpeakerSummaries, SpeakerSummary
from ai_court.prompts.summary_prompts import (
    ROUND_SUMMARY_JSON_INSTRUCTIONS,
    ROUND_SUMMARY_SYSTEM_PROMPT,
    SPEAKER_SUMMARY_JSON_INSTRUCTIONS,
)

if TYPE_CHECKING:
    from ai_court.openai_client import OpenAIChatClient


class SummaryService:
    def __init__(self, client: OpenAIChatClient) -> None:
        self.client = client

    def summarize_round(
        self,
        case_input: CaseInput,
        round_number: int,
        round_transcript: str,
        judge_decision: JudgeDecision,
    ) -> RoundSummary:
        messages = [
            {"role": "system", "content": ROUND_SUMMARY_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"""
Create a two-line professional round summary.

Case title: {case_input.case_title}
Case type: {case_input.case_type}
Round number: {round_number}

Round transcript:
{round_transcript}

Judge decision JSON:
{judge_decision.model_dump_json()}

{ROUND_SUMMARY_JSON_INSTRUCTIONS}
""".strip(),
            },
        ]
        result = self.client.complete_json(messages, RoundSummary, temperature=0.2)
        assert isinstance(result, RoundSummary)
        return result

    def summarize_speakers(
        self,
        case_input: CaseInput,
        round_number: int,
        speaker_outputs: list[dict[str, str]],
    ) -> SpeakerSummaries:
        messages = [
            {"role": "system", "content": ROUND_SUMMARY_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"""
Create compact per-speaker summaries for frontend display.

Case title: {case_input.case_title}
Case type: {case_input.case_type}
Round number: {round_number}

Speaker outputs:
{speaker_outputs}

{SPEAKER_SUMMARY_JSON_INSTRUCTIONS}
""".strip(),
            },
        ]
        result = self.client.complete_json(messages, SpeakerSummaries, temperature=0.2)
        assert isinstance(result, SpeakerSummaries)
        return result

    @staticmethod
    def fallback_speaker_summaries(
        round_number: int,
        speaker_outputs: list[dict[str, str]],
    ) -> SpeakerSummaries:
        summaries: list[SpeakerSummary] = []
        for item in speaker_outputs:
            content = item.get("content", "")
            summaries.append(
                SpeakerSummary(
                    speaker=item.get("speaker", "Unknown"),
                    role=item.get("role", "unknown"),
                    summary=_compact_sentence(content),
                    key_points=_key_points(content),
                )
            )
        return SpeakerSummaries(round_number=round_number, summaries=summaries)

    @staticmethod
    def fallback_summary(round_number: int, judge_decision: JudgeDecision) -> RoundSummary:
        if judge_decision.prosecution_score > judge_decision.defense_score + 5:
            advantage = "prosecution"
            line_2 = "The prosecution gained ground on the current record, though the judge preserved procedural caution."
        elif judge_decision.defense_score > judge_decision.prosecution_score + 5:
            advantage = "defense"
            line_2 = "The defense gained ground by keeping factual or evidentiary doubt alive."
        else:
            advantage = "balanced"
            line_2 = "Neither side gained a decisive advantage, and the judge kept the focus on evidentiary clarity."
        return RoundSummary(
            round_number=round_number,
            summary_line_1="The round tested the parties' competing narratives against the available Indian-law evidence.",
            summary_line_2=line_2,
            current_advantage=advantage,  # type: ignore[arg-type]
            key_legal_shift=judge_decision.reasoning[:240],
        )


def _compact_sentence(content: str, max_chars: int = 180) -> str:
    clean = " ".join(content.split())
    if not clean:
        return "No substantive statement was recorded."
    clean = _first_sentence(clean)
    if len(clean) <= max_chars:
        return clean
    return _truncate_at_word(clean, max_chars)


def _key_points(content: str, max_points: int = 3) -> list[str]:
    clean = " ".join(content.split())
    if not clean:
        return []
    parts = [part.strip(" .") for part in clean.replace("?", ".").replace("!", ".").split(".")]
    return [part for part in parts if part][:max_points]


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
