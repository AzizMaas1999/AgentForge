import pytest
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)

from agentforge.agents.developer import DeveloperAgent
from agentforge.core.schemas import (
    AgentRole,
    DeveloperOutput,
    GeneratedFile,
    ProjectPlan,
    Task,
)
from agentforge.llm.client import LLMClient
from agentforge.tools.workspace import WorkspaceManager


@pytest.fixture
def plan():

    return ProjectPlan(
        project_name="Calculator",
        description="A simple calculator.",
        programming_language="Python",
        architecture="Single Python module.",
        requirements=["Support addition."],
        technologies=["Python"],
        tasks=[
            Task(
                id="T1",
                title="Implement calculator",
                description="Implement addition.",
                assigned_to=AgentRole.DEVELOPER,
                acceptance_criteria=["add(2, 3) returns 5."],
            )
        ],
    )


def make_agent(task_id="T1"):

    output = DeveloperOutput(
        task_id=task_id,
        summary="Implemented addition.",
        files=[
            GeneratedFile(
                path="calculator.py",
                content=("def add(a, b):\n    return a + b\n"),
            )
        ],
        notes=[],
    )

    fake_model = FakeListChatModel(responses=[output.model_dump_json()])

    return DeveloperAgent(llm_client=LLMClient(model=fake_model))


def test_developer_agent(plan):

    agent = make_agent()

    result, metrics = agent.implement(
        task=plan.tasks[0],
        plan=plan,
        context={},
    )

    assert result.task_id == "T1"
    assert len(result.files) == 1

    assert result.files[0].path == ("calculator.py")

    assert metrics.latency_seconds >= 0


def test_wrong_task_id(plan):

    agent = make_agent(task_id="T99")

    with pytest.raises(
        ValueError,
        match="Expected task T1",
    ):
        agent.implement(
            task=plan.tasks[0],
            plan=plan,
            context={},
        )


def test_developer_workspace_integration(
    plan,
    tmp_path,
):

    agent = make_agent()

    workspace = WorkspaceManager(tmp_path / "project")

    result, _ = agent.implement(
        task=plan.tasks[0],
        plan=plan,
        context=workspace.get_context(),
    )

    written = workspace.apply_files(result.files)

    assert written == ["calculator.py"]

    assert "def add(a, b):" in (workspace.read_file("calculator.py"))

    assert (workspace.root / "calculator.py").exists()
