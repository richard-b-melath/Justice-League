from __future__ import annotations

from ai_court.agents.base import BaseAgent
from ai_court.models import WitnessStatement
from ai_court.openai_client import OpenAIChatClient
from ai_court.prompts.witness_prompts import WITNESS_SYSTEM_PROMPT


class WitnessAgent(BaseAgent):
    def __init__(self, client: OpenAIChatClient, statement: WitnessStatement) -> None:
        super().__init__(
            name=f"Witness: {statement.name}",
            system_prompt=f"{WITNESS_SYSTEM_PROMPT}\n\nWitness statement:\n{statement.model_dump_json()}",
            client=client,
        )
        self.statement = statement

    def answer(self, question: str) -> str:
        return self.ask(
            f"Answer this question from your witness statement only:\n{question}",
            temperature=0.4,
        )
