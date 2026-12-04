from agentforge.agents.base import BaseAgent
from agentforge.agents.quality_context import (
    build_quality_prompt,
)
from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    Task,
    TesterOutput,
)
from agentforge.llm.client import (
    LLMClient,
    LLMResult,
)
from agentforge.prompts.tester import (
    TESTER_SYSTEM_PROMPT,
)


class TesterAgent(BaseAgent[TesterOutput]):
    def __init__(
        self,
        llm_client: LLMClient | None = None,
    ):

        super().__init__(
            name="Tester",
            role="Senior QA Automation Engineer",
            system_prompt=TESTER_SYSTEM_PROMPT,
            output_schema=TesterOutput,
            llm_client=llm_client,
        )

    def generate_tests(
        self,
        task: Task,
        plan: ProjectPlan,
        context: dict[str, str],
    ) -> tuple[TesterOutput, LLMResult]:

        prompt = build_quality_prompt(
            task=task,
            plan=plan,
            context=context,
            expected_role=AgentRole.TESTER,
        )

        result, metrics = self.run(prompt)

        if result.task_id != task.id:
            raise ValueError(f"Expected task {task.id}, but received {result.task_id}.")

        return result, metrics
