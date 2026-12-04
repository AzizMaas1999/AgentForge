import pytest
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)

from agentforge.agents.debugger import (
    DebuggerAgent,
    validate_repair_files,
)
from agentforge.core.schemas import (
    AgentRole,
    DebuggerOutput,
    GeneratedFile,
    ProjectPlan,
    Task,
)
from agentforge.llm.client import LLMClient
from agentforge.sandbox.runner import (
    SandboxResult,
    SandboxStatus,
)
from agentforge.tools.workspace import WorkspaceManager
from agentforge.workflows.repair import repair_project


class FakeSandbox:
    def __init__(self, statuses):

        self.statuses = iter(statuses)

        self.calls = 0

    def run_tests(self, workspace):

        self.calls += 1

        status = next(self.statuses)

        return SandboxResult(
            status=status,
            exit_code=0 if (status == SandboxStatus.PASSED) else 1,
            output="Simulated execution result.",
            duration_seconds=0.1,
        )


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
                description="Implement add function.",
                assigned_to=AgentRole.DEVELOPER,
                acceptance_criteria=["add(2, 3) returns 5."],
            )
        ],
    )


@pytest.fixture
def workspace(tmp_path):

    workspace = WorkspaceManager(tmp_path / "project")

    workspace.apply_files(
        [
            GeneratedFile(
                path="calculator.py",
                content=("def add(a, b):\n    return a - b\n"),
            ),
            GeneratedFile(
                path="tests/test_calculator.py",
                content=(
                    "from calculator import add\n\n"
                    "def test_add():\n"
                    "    assert add(2, 3) == 5\n"
                ),
            ),
        ]
    )

    return workspace


def make_debugger():

    output = DebuggerOutput(
        summary="Corrected addition.",
        root_cause="Incorrect arithmetic operator.",
        files=[
            GeneratedFile(
                path="calculator.py",
                content=("def add(a, b):\n    return a + b\n"),
            )
        ],
    )

    model = FakeListChatModel(responses=[output.model_dump_json()])

    return DebuggerAgent(llm_client=LLMClient(model=model))


def test_repair_success(plan, workspace):

    sandbox = FakeSandbox(
        [
            SandboxStatus.FAILED,
            SandboxStatus.PASSED,
        ]
    )

    original_tests = workspace.read_file("tests/test_calculator.py")

    report = repair_project(
        workspace=workspace,
        plan=plan,
        sandbox=sandbox,
        debugger=make_debugger(),
        max_repairs=3,
    )

    assert report.passed is True
    assert report.repairs == 1
    assert sandbox.calls == 2

    assert "return a + b" in (workspace.read_file("calculator.py"))

    assert workspace.read_file("tests/test_calculator.py") == original_tests


def test_repair_limit(plan, workspace):

    sandbox = FakeSandbox(
        [
            SandboxStatus.FAILED,
            SandboxStatus.FAILED,
        ]
    )

    report = repair_project(
        workspace=workspace,
        plan=plan,
        sandbox=sandbox,
        debugger=make_debugger(),
        max_repairs=1,
    )

    assert report.passed is False
    assert report.repairs == 1
    assert sandbox.calls == 2


@pytest.mark.parametrize(
    "status",
    [
        SandboxStatus.TIMEOUT,
        SandboxStatus.NO_TESTS,
        SandboxStatus.ERROR,
    ],
)
def test_nonrepairable_failure(
    plan,
    workspace,
    status,
):

    sandbox = FakeSandbox([status])

    report = repair_project(
        workspace=workspace,
        plan=plan,
        sandbox=sandbox,
        debugger=make_debugger(),
        max_repairs=3,
    )

    assert report.passed is False
    assert report.repairs == 0
    assert sandbox.calls == 1


@pytest.mark.parametrize(
    "path",
    [
        "tests/test_calculator.py",
        "requirements.txt",
        "new_file.py",
    ],
)
def test_forbidden_repair_files(path):

    context = {
        "calculator.py": "original code",
        "tests/test_calculator.py": "original tests",
        "requirements.txt": "pytest",
    }

    with pytest.raises(ValueError):
        validate_repair_files(
            files=[
                GeneratedFile(
                    path=path,
                    content="modified content",
                )
            ],
            context=context,
        )


def test_reject_unchanged_repair():

    with pytest.raises(
        ValueError,
        match="did not generate any changes",
    ):
        validate_repair_files(
            files=[
                GeneratedFile(
                    path="calculator.py",
                    content="original code",
                )
            ],
            context={"calculator.py": "original code"},
        )
