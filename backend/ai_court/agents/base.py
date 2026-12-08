from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypeVar

from pydantic import BaseModel

from ai_court.models import AgentMemory
from ai_court.openai_client import OpenAIChatClient


T = TypeVar("T", bound=BaseModel)


@dataclass
class BaseAgent:
    name: str
    system_prompt: str
    client: OpenAIChatClient
    memory: AgentMemory = field(init=False)

    def __post_init__(self) -> None:
        self.memory = AgentMemory(agent_name=self.name)
        self.remember("system", self.system_prompt)

    def remember(self, role: str, content: str) -> None:
        self.memory.messages.append({"role": role, "content": content})

    def ask(self, prompt: str, temperature: float = 0.7) -> str:
        self.remember("user", prompt)
        answer = self.client.complete(self.memory.messages, temperature=temperature)
        self.remember("assistant", answer)
        return answer

    def ask_json(self, prompt: str, response_model: type[T], temperature: float = 0.2) -> T:
        self.remember("user", prompt)
        parsed = self.client.complete_json(
            self.memory.messages,
            response_model=response_model,
            temperature=temperature,
        )
        self.remember("assistant", parsed.model_dump_json())
        return parsed
