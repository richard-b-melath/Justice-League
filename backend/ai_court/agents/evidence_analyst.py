from __future__ import annotations

from ai_court.agents.base import BaseAgent
from ai_court.openai_client import OpenAIChatClient
from ai_court.prompts.evidence_prompts import EVIDENCE_ANALYST_SYSTEM_PROMPT


class EvidenceAnalystAgent(BaseAgent):
    def __init__(self, client: OpenAIChatClient) -> None:
        super().__init__("Evidence Analyst", EVIDENCE_ANALYST_SYSTEM_PROMPT, client)

    def analyze(self, case_context: str, round_history: str) -> str:
        return self.ask(
            f"""
Review the evidence for this round as a neutral Indian-law evidence analyst.

Case context:
{case_context}

Round history so far:
{round_history or "No round history yet."}

Assess relevance, credibility, disputed status, chain of custody, digital manipulation risk,
and possible admissibility concerns under BSA. Do not decide guilt or liability.
Keep the analysis under 180 words.
""".strip(),
            temperature=0.3,
        )
