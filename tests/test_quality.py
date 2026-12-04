import pytest
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)
from pydantic import ValidationError

from agentforge.agents.reviewer import ReviewerAgent
from agentforge.agents.tester import TesterAgent as QAAgent
from agentforge.core.schemas import (
    AgentRole,
    GeneratedFile,
    ProjectPlan,
    ReviewOutput,
    Task,
)
from agentforge.core.schemas import (
    TesterOutput as QualityTestOutput,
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
        technologies=["Python", "Pytest"],
        tasks=[
            Task(
                id="T1",
                title="Implement addition",
                description="Create add function.",
                assigned_to=AgentRole.DEVELOPER,
                acceptance_criteria=["add(2, 3) returns 5."],
            ),
            Task(
                id="T2",
                title="Generate tests",
                description="Test addition.",
                assigned_to=AgentRole.TESTER,
                dependencies=["T1"],
                acceptance_criteria=["Addition is tested."],
            ),
            Task(
                id="T3",
                title="Review implementation",
                description="Review code and tests.",
                assigned_to=AgentRole.REVIEWER,
                dependencies=["T1", "T2"],
                acceptance_criteria=["Identify implementation issues."],
            ),
        ],
    )


def make_client(output):

    model = FakeListChatModel(responses=[output.model_dump_json()])

    return LLMClient(model=model)


def make_issue():

    return {
        "severity": "high",
        "category": "correctness",
        "file_path": "calculator.py",
        "line_number": 2,
        "description": "Addition returns an incorrect result.",
        "recommendation": "Return a + b.",
    }


def make_test_output(task_id="T2"):

    return QualityTestOutput(
        task_id=task_id,
        summary="Generated addition tests.",
        files=[
            GeneratedFile(
                path="tests/test_calculator.py",
                content=(
                    "from calculator import add\n\n"
                    "def test_add():\n"
                    "    assert add(2, 3) == 5\n"
                ),
            )
        ],
        covered_requirements=["Support addition."],
    )


def make_review_output(task_id="T3"):

    return ReviewOutput(
        task_id=task_id,
        approved=True,
        summary="Implementation is satisfactory.",
        issues=[],
    )


def test_reviewer_approval(plan):

    output = make_review_output()

    agent = ReviewerAgent(llm_client=make_client(output))

    result, metrics = agent.review(
        task=plan.tasks[2],
        plan=plan,
        context={"calculator.py": ("def add(a, b):\n    return a + b\n")},
    )

    assert result.approved is True
    assert result.issues == []
    assert metrics.latency_seconds >= 0


def test_reviewer_rejection(plan):

    output = ReviewOutput(
        task_id="T3",
        approved=False,
        summary="Blocking issue detected.",
        issues=[make_issue()],
    )

    agent = ReviewerAgent(llm_client=make_client(output))

    result, _ = agent.review(
        task=plan.tasks[2],
        plan=plan,
        context={"calculator.py": ("def add(a, b):\n    return a - b\n")},
    )

    assert result.approved is False
    assert len(result.issues) == 1
    assert result.issues[0].severity.value == "high"


@pytest.mark.parametrize(
    "approved, issues",
    [
        (True, [make_issue()]),
        (False, []),
    ],
)
def test_inconsistent_approval(approved, issues):

    with pytest.raises(
        ValidationError,
        match="Approval is inconsistent",
    ):
        ReviewOutput(
            task_id="T3",
            approved=approved,
            summary="Review completed.",
            issues=issues,
        )


def test_tester_workspace_integration(
    plan,
    tmp_path,
):

    workspace = WorkspaceManager(tmp_path / "project")

    original_code = "def add(a, b):\n    return a + b\n"

    workspace.apply_files(
        [
            GeneratedFile(
                path="calculator.py",
                content=original_code,
            )
        ]
    )

    agent = QAAgent(llm_client=make_client(make_test_output()))

    result, metrics = agent.generate_tests(
        task=plan.tasks[1],
        plan=plan,
        context=workspace.get_context(),
    )

    written = workspace.apply_files(result.files)

    assert written == ["tests/test_calculator.py"]

    assert workspace.read_file("calculator.py") == original_code

    assert "def test_add()" in (workspace.read_file("tests/test_calculator.py"))

    assert result.covered_requirements == ["Support addition."]

    assert metrics.latency_seconds >= 0


@pytest.mark.parametrize(
    "path",
    [
        "calculator.py",
        "requirements.txt",
        "tests/../calculator.py",
    ],
)
def test_tester_cannot_modify_application(path):

    with pytest.raises(
        ValidationError,
        match="Invalid test file path",
    ):
        QualityTestOutput(
            task_id="T2",
            summary="Invalid file modification.",
            files=[
                GeneratedFile(
                    path=path,
                    content="Modified content",
                )
            ],
            covered_requirements=["Support addition."],
        )


def test_reviewer_wrong_task_id(plan):

    agent = ReviewerAgent(llm_client=make_client(make_review_output(task_id="T99")))

    with pytest.raises(
        ValueError,
        match="Expected task T3",
    ):
        agent.review(
            task=plan.tasks[2],
            plan=plan,
            context={},
        )


def test_tester_wrong_task_id(plan):

    agent = QAAgent(llm_client=make_client(make_test_output(task_id="T99")))

    with pytest.raises(
        ValueError,
        match="Expected task T2",
    ):
        agent.generate_tests(
            task=plan.tasks[1],
            plan=plan,
            context={},
        )


def test_reviewer_rejects_wrong_role(plan):

    agent = ReviewerAgent(llm_client=make_client(make_review_output()))

    with pytest.raises(
        ValueError,
        match="not assigned",
    ):
        agent.review(
            task=plan.tasks[0],
            plan=plan,
            context={},
        )


def test_tester_rejects_wrong_role(plan):

    agent = QAAgent(llm_client=make_client(make_test_output()))

    with pytest.raises(
        ValueError,
        match="not assigned",
    ):
        agent.generate_tests(
            task=plan.tasks[0],
            plan=plan,
            context={},
        )
