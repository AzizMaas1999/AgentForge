import pytest
from langchain_core.exceptions import OutputParserException
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)

from agentforge.core.schemas import ProjectAnalysis
from agentforge.llm.client import LLMClient


def test_generate():

    fake_model = FakeListChatModel(responses=["Hello from AgentForge"])

    client = LLMClient(model=fake_model)

    result = client.generate(
        system_prompt="You are a test assistant.",
        user_prompt="Say hello.",
    )

    assert result.content == "Hello from AgentForge"
    assert result.latency_seconds >= 0
    assert result.total_tokens is None


def test_generate_structured():

    fake_model = FakeListChatModel(
        responses=[
            """
            {
                "project_name": "Demo",
                "description": "A test project",
                "programming_language": "Python",
                "dependencies": ["pytest"],
                "tasks": ["Write tests"]
            }
            """
        ]
    )

    client = LLMClient(model=fake_model)

    result, metrics = client.generate_structured(
        system_prompt="Analyze the project.",
        user_prompt="Create a demo project.",
        schema=ProjectAnalysis,
    )

    assert isinstance(result, ProjectAnalysis)
    assert result.project_name == "Demo"
    assert result.tasks == ["Write tests"]
    assert metrics.latency_seconds >= 0


def test_invalid_structured_output():

    fake_model = FakeListChatModel(responses=["This is not valid JSON."])

    client = LLMClient(model=fake_model)

    with pytest.raises(OutputParserException):
        client.generate_structured(
            system_prompt="Return JSON.",
            user_prompt="Analyze this project.",
            schema=ProjectAnalysis,
        )
