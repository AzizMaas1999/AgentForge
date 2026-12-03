import pytest
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)
from pydantic import ValidationError

from agentforge.agents.manager import ManagerAgent
from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    Task,
)
from agentforge.llm.client import LLMClient


def make_task(
    task_id,
    dependencies=None,
    priority=2,
):

    return Task(
        id=task_id,
        title=f"Task {task_id}",
        description="Implement the required feature.",
        assigned_to=AgentRole.DEVELOPER,
        dependencies=dependencies or [],
        priority=priority,
        acceptance_criteria=["Feature is implemented correctly."],
    )


def make_plan(tasks):

    return ProjectPlan(
        project_name="Test API",
        description="A simple test project.",
        programming_language="Python",
        architecture="Modular REST API",
        requirements=["Implement CRUD operations"],
        technologies=["FastAPI", "SQLite"],
        tasks=tasks,
    )


def test_manager_agent():

    expected_plan = make_plan(
        [
            make_task("T1"),
            make_task("T2", ["T1"]),
            make_task("T3", ["T2"]),
        ]
    )

    fake_model = FakeListChatModel(responses=[expected_plan.model_dump_json()])

    client = LLMClient(model=fake_model)

    manager = ManagerAgent(llm_client=client)

    plan, metrics = manager.run("Build a simple REST API.")

    assert isinstance(plan, ProjectPlan)
    assert plan.project_name == "Test API"
    assert len(plan.tasks) == 3
    assert plan.tasks[1].dependencies == ["T1"]
    assert metrics.latency_seconds >= 0


def test_valid_project_plan():

    plan = make_plan(
        [
            make_task("T1"),
            make_task("T2", ["T1"]),
        ]
    )

    assert len(plan.tasks) == 2


def test_duplicate_task_ids():

    with pytest.raises(
        ValidationError,
        match="Duplicate task IDs",
    ):
        make_plan(
            [
                make_task("T1"),
                make_task("T1"),
            ]
        )


def test_unknown_dependency():

    with pytest.raises(
        ValidationError,
        match="unknown task",
    ):
        make_plan(
            [
                make_task("T1", ["T99"]),
            ]
        )


def test_self_dependency():

    with pytest.raises(
        ValidationError,
        match="cannot depend on itself",
    ):
        make_plan(
            [
                make_task("T1", ["T1"]),
            ]
        )


def test_circular_dependency():

    with pytest.raises(
        ValidationError,
        match="Circular task dependencies",
    ):
        make_plan(
            [
                make_task("T1", ["T3"]),
                make_task("T2", ["T1"]),
                make_task("T3", ["T2"]),
            ]
        )


def test_duplicate_dependencies():

    with pytest.raises(
        ValidationError,
        match="duplicate dependencies",
    ):
        make_plan(
            [
                make_task("T1"),
                make_task("T2", ["T1", "T1"]),
            ]
        )
