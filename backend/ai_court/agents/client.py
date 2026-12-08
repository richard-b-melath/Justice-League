from __future__ import annotations

from ai_court.agents.base import BaseAgent
from ai_court.openai_client import OpenAIChatClient
from ai_court.prompts.client_prompts import CLIENT_SYSTEM_PROMPT


class ClientAgent(BaseAgent):
    def __init__(
        self,
        role: str,
        client: OpenAIChatClient,
        prepared_answers: str,
        profile: str = "cooperative",
    ) -> None:
        super().__init__(
            name=role,
            system_prompt=f"{CLIENT_SYSTEM_PROMPT}\n\nYou are the {role}. Profile: {profile}.",
            client=client,
        )
        self.prepared_answers = prepared_answers
        self.profile = profile
        self.remember(
            "user",
            "Prepared case facts and answers you must stay consistent with:\n"
            f"{prepared_answers}",
        )

    def respond_to_question(self, question: str, case_context: str) -> str:
        return self.ask(
            f"""
Answer this courtroom question as the {self.name}.

Question:
{question}

Case context:
{case_context}

Use your prepared answers. Stay in profile: {self.profile}. Keep the response under 120 words.
""".strip(),
            temperature=0.45,
        )


class ComplainantClientAgent(ClientAgent):
    pass


class OppositionClientAgent(ClientAgent):
    pass


class AccusedClientAgent(ClientAgent):
    pass


class DefendantClientAgent(ClientAgent):
    pass
