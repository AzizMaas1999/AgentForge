from agentforge.agents.base import BaseAgent
from agentforge.agents.quality_context import (
    build_quality_prompt,
)
from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    ReviewOutput,
    Task,
)
from agentforge.llm.client import (
    LLMClient,
    LLMResult,
)
from agentforge.prompts.reviewer import (
    REVIEWER_SYSTEM_PROMPT,
)


class ReviewerAgent(BaseAgent[ReviewOutput]):
    def __init__(
        self,
        llm_client: LLMClient | None = None,
    ):

        super().__init__(
            name="Reviewer",
            role="Senior Software Engineer and Code Reviewer",
            system_prompt=REVIEWER_SYSTEM_PROMPT,
            output_schema=ReviewOutput,
            llm_client=llm_client,
        )

    def review(
        self,
        task: Task,
        plan: ProjectPlan,
        context: dict[str, str],
    ) -> tuple[ReviewOutput, LLMResult]:

        prompt = build_quality_prompt(
            task=task,
            plan=plan,
            context=context,
            expected_role=AgentRole.REVIEWER,
        )

        result, metrics = self.run(prompt)

        if result.task_id != task.id:
            raise ValueError(f"Expected task {task.id}, but received {result.task_id}.")

        return result, metrics
