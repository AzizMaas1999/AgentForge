from dataclasses import dataclass
from time import perf_counter
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from agentforge.core.config import get_settings

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class LLMResult:
    content: str
    model: str
    latency_seconds: float
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None


class LLMClient:
    def __init__(self, model: BaseChatModel | None = None):
        if model is not None:
            self.model = model
            self.model_name = type(model).__name__
            return

        settings = get_settings()

        self.model_name = settings.llm_model

        extra_body = {}

        if settings.llm_model == "nvidia/nemotron-3.5-lightning-30b-a3b":
            extra_body["reasoning_budget"] = settings.llm_reasoning_budget

        self.model = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.llm_api_key.get_secret_value(),
            base_url=settings.llm_base_url,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout,
            max_retries=settings.llm_max_retries,
            extra_body=extra_body,
        )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> LLMResult:

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        start = perf_counter()

        response = self.model.invoke(messages)

        latency = perf_counter() - start

        if not isinstance(response.content, str):
            raise TypeError("Expected a text response from the LLM.")

        finish_reason = response.response_metadata.get("finish_reason")

        if finish_reason == "length" or not response.content.strip():
            raise RuntimeError(
                f"LLM returned an empty or truncated response. "
                f"Model: {self.model_name}. "
                f"Finish reason: {finish_reason}. "
                f"Usage: {response.usage_metadata}"
            )

        usage = response.usage_metadata or {}

        return LLMResult(
            content=response.content,
            model=self.model_name,
            latency_seconds=round(latency, 4),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            total_tokens=usage.get("total_tokens"),
        )

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
    ) -> tuple[T, LLMResult]:

        parser = PydanticOutputParser(pydantic_object=schema)

        instructions = parser.get_format_instructions()

        result = self.generate(
            system_prompt=(
                f"{system_prompt}\n\n"
                f"{instructions}\n\n"
                "Return only the requested JSON object."
            ),
            user_prompt=user_prompt,
        )

        parsed_result = parser.parse(result.content)

        return parsed_result, result
