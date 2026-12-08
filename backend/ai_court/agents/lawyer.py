from __future__ import annotations

from ai_court.agents.base import BaseAgent
from ai_court.models import CaseInput
from ai_court.openai_client import OpenAIChatClient
from ai_court.prompts.lawyer_prompts import (
    DEFENSE_FOCUS,
    LAWYER_SYSTEM_PROMPT,
    PROSECUTION_FOCUS,
)


class LawyerAgent(BaseAgent):
    def __init__(self, side: str, client: OpenAIChatClient) -> None:
        focus = DEFENSE_FOCUS if side.lower().startswith("defense") else PROSECUTION_FOCUS
        super().__init__(
            name=f"{side} Lawyer",
            system_prompt=f"{LAWYER_SYSTEM_PROMPT}\n\n{focus}\n\nYou represent: {side}.",
            client=client,
        )
        self.side = side

    def generate_preparation_questions(self, case_context: str, count: int = 4) -> str:
        return self.ask(
            f"""
Generate {count} concise client-preparation questions for the {self.side}.

Case context:
{case_context}

Focus on Indian legal issues, evidence, timeline, contradictions, and burden of proof.
Return only a numbered list of questions.
""".strip(),
            temperature=0.6,
        )

    def present_opening(self, case_input: CaseInput, case_context: str) -> str:
        return self.ask(
            f"""
Present an opening statement for the {self.side}.

Case type: {case_input.case_type}
Standard of proof: {case_input.standard_of_proof}

Case context:
{case_context}

Keep it under 180 words.
""".strip(),
            temperature=0.55,
        )

    def present_argument(self, round_number: int, case_context: str, history: str) -> str:
        return self.ask(
            f"""
Round {round_number}: Present your strongest courtroom argument.

Case context:
{case_context}

Arguments so far:
{history or "No arguments yet."}

Use Indian-law framing, cite only available law/context, and keep it under 220 words.
""".strip(),
            temperature=0.65,
        )

    def rebut(self, round_number: int, case_context: str, opposing_argument: str, history: str) -> str:
        return self.ask(
            f"""
Round {round_number}: Rebut the opposing argument.

Case context:
{case_context}

Opposing argument:
{opposing_argument}

Arguments so far:
{history or "No earlier arguments."}

Keep it strategic, specific, and under 220 words.
""".strip(),
            temperature=0.65,
        )

    def cross_question(self, opponent_client_role: str, case_context: str, history: str) -> str:
        return self.ask(
            f"""
Ask exactly one cross-examination question to the {opponent_client_role}.

Case context:
{case_context}

Arguments so far:
{history or "No arguments yet."}

Return only the question.
""".strip(),
            temperature=0.75,
        )


class ProsecutionLawyerAgent(LawyerAgent):
    def __init__(self, client: OpenAIChatClient) -> None:
        super().__init__("Prosecution", client)


class PlaintiffLawyerAgent(LawyerAgent):
    def __init__(self, client: OpenAIChatClient) -> None:
        super().__init__("Plaintiff", client)


class DefenseLawyerAgent(LawyerAgent):
    def __init__(self, client: OpenAIChatClient) -> None:
        super().__init__("Defense", client)
