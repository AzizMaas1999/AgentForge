import json

from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    Task,
)


def build_quality_prompt(
    task: Task,
    plan: ProjectPlan,
    context: dict[str, str],
    expected_role: AgentRole,
) -> str:

    if task.assigned_to != expected_role:
        raise ValueError(
            f"Task {task.id} is not assigned to the {expected_role.value} agent."
        )

    if task not in plan.tasks:
        raise ValueError(f"Task {task.id} is not in the project plan.")

    payload = {
        "project_plan": plan.model_dump(mode="json"),
        "assigned_task": task.model_dump(mode="json"),
        "existing_files": context,
    }

    return (
        "Complete the assigned task using "
        "the following project information.\n\n"
        + json.dumps(
            payload,
            indent=2,
            ensure_ascii=False,
        )
    )
