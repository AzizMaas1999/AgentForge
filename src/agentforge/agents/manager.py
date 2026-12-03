from agentforge.agents.base import BaseAgent
from agentforge.core.schemas import ProjectPlan
from agentforge.llm.client import LLMClient
from agentforge.prompts.manager import (
    MANAGER_SYSTEM_PROMPT,
)


class ManagerAgent(BaseAgent[ProjectPlan]):
    def __init__(
        self,
        llm_client: LLMClient | None = None,
    ):

        super().__init__(
            name="Manager",
            role="Technical Lead and Project Manager",
            system_prompt=MANAGER_SYSTEM_PROMPT,
            output_schema=ProjectPlan,
            llm_client=llm_client,
        )
