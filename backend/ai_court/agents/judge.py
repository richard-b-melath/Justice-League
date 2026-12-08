from __future__ import annotations

from ai_court.agents.base import BaseAgent
from ai_court.models import CaseInput, JudgeDecision
from ai_court.openai_client import OpenAIChatClient
from ai_court.prompts.judge_prompts import JUDGE_JSON_INSTRUCTIONS, JUDGE_SYSTEM_PROMPT


class JudgeAgent(BaseAgent):
    def __init__(self, client: OpenAIChatClient) -> None:
        super().__init__("Judge", JUDGE_SYSTEM_PROMPT, client)

    def evaluate_round(
        self,
        round_number: int,
        case_input: CaseInput,
        case_context: str,
        round_transcript: str,
        full_history: str,
        is_final_round: bool,
    ) -> JudgeDecision:
        final_instruction = (
            "This is the final round. You must set decision to final_verdict."
            if is_final_round
            else "Set decision to continue only if more questioning is genuinely useful."
        )
        return self.ask_json(
            f"""
Evaluate courtroom round {round_number} as an Indian court judge.

Case title: {case_input.case_title}
Case type: {case_input.case_type}
Jurisdiction: {case_input.jurisdiction}
Standard of proof: {case_input.standard_of_proof}

Case context:
{case_context}

This round's transcript:
{round_transcript}

Full argument history:
{full_history or "No earlier history."}

Evidence items:
{[item.model_dump(mode="json") for item in case_input.evidence_items]}

{final_instruction}

{JUDGE_JSON_INSTRUCTIONS}

The "round_number" field must be {round_number}.
""".strip(),
            response_model=JudgeDecision,
            temperature=0.2,
        )
