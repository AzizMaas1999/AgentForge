from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)

from agentforge.agents.base import BaseAgent
from agentforge.core.schemas import ProjectAnalysis
from agentforge.llm.client import LLMClient


def test_base_agent():

    fake_model = FakeListChatModel(
        responses=[
            """
            {
                "project_name": "Test API",
                "description": "A simple API",
                "programming_language": "Python",
                "dependencies": ["fastapi"],
                "tasks": ["Implement endpoints"]
            }
            """
        ]
    )

    client = LLMClient(model=fake_model)

    agent = BaseAgent(
        name="TestAgent",
        role="Software Engineer",
        system_prompt="Analyze software requirements.",
        output_schema=ProjectAnalysis,
        llm_client=client,
    )

    result, metrics = agent.run("Build an API")

    assert agent.name == "TestAgent"
    assert result.project_name == "Test API"
    assert metrics.latency_seconds >= 0
