from typing import Generic, TypeVar

from pydantic import BaseModel

from agentforge.llm.client import LLMClient, LLMResult

T = TypeVar("T", bound=BaseModel)


class BaseAgent(Generic[T]):
    def __init__(
        self,
        name: str,
        role: str,
        system_prompt: str,
        output_schema: type[T],
        llm_client: LLMClient | None = None,
    ):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.output_schema = output_schema

        self.llm_client = llm_client if llm_client is not None else LLMClient()

    def run(self, task: str) -> tuple[T, LLMResult]:

        return self.llm_client.generate_structured(
            system_prompt=(
                f"You are {self.name}.\n"
                f"Your role is {self.role}.\n\n"
                f"{self.system_prompt}"
            ),
            user_prompt=task,
            schema=self.output_schema,
        )
