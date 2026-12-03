import json

from agentforge.agents.base import BaseAgent
from agentforge.core.schemas import (
    AgentRole,
    DeveloperOutput,
    ProjectPlan,
    Task,
)
from agentforge.llm.client import (
    LLMClient,
    LLMResult,
)
from agentforge.prompts.developer import (
    DEVELOPER_SYSTEM_PROMPT,
)


class DeveloperAgent(BaseAgent[DeveloperOutput]):
    def __init__(
        self,
        llm_client: LLMClient | None = None,
    ):

        super().__init__(
            name="Developer",
            role="Senior Python Software Engineer",
            system_prompt=DEVELOPER_SYSTEM_PROMPT,
            output_schema=DeveloperOutput,
            llm_client=llm_client,
        )

    def implement(
        self,
        task: Task,
        plan: ProjectPlan,
        context: dict[str, str],
    ) -> tuple[DeveloperOutput, LLMResult]:

        if task.assigned_to != AgentRole.DEVELOPER:
            raise ValueError(f"Task {task.id} is not assigned to the Developer Agent.")

        if task not in plan.tasks:
            raise ValueError(f"Task {task.id} is not in the project plan.")

        payload = {
            "project": {
                "name": plan.project_name,
                "description": plan.description,
                "programming_language": (plan.programming_language),
                "architecture": plan.architecture,
                "requirements": plan.requirements,
                "technologies": plan.technologies,
            },
            "assigned_task": task.model_dump(mode="json"),
            "existing_files": context,
        }

        prompt = (
            "Implement the assigned development task "
            "using the following project context.\n\n"
            + json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
            )
        )

        result, metrics = self.run(prompt)

        if result.task_id != task.id:
            raise ValueError(f"Expected task {task.id}, but received {result.task_id}.")

        return result, metrics
