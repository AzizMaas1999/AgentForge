from uuid import uuid4

from check_quality import create_demo_plan

from agentforge.agents.debugger import DebuggerAgent
from agentforge.core.schemas import GeneratedFile
from agentforge.sandbox.runner import DockerSandbox
from agentforge.tools.workspace import WorkspaceManager
from agentforge.workflows.repair import repair_project

BUGGY_CODE = """
def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def multiply(a, b):
    return a + b


def divide(a, b):
    if b == 0:
        raise ZeroDivisionError()
    return a / b
"""


TEST_CODE = """
import pytest

from calculator import (
    add,
    subtract,
    multiply,
    divide,
)


def test_add():
    assert add(2, 3) == 5


def test_subtract():
    assert subtract(5, 3) == 2


def test_multiply():
    assert multiply(3, 4) == 12


def test_divide():
    assert divide(10, 2) == 5


def test_negative_numbers():
    assert multiply(-2, 3) == -6


def test_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        divide(10, 0)
"""


def main():

    plan = create_demo_plan()

    workspace = WorkspaceManager(f"workspace/debug-{uuid4().hex[:8]}")

    workspace.apply_files(
        [
            GeneratedFile(
                path="calculator.py",
                content=BUGGY_CODE,
            ),
            GeneratedFile(
                path="tests/test_calculator.py",
                content=TEST_CODE,
            ),
        ]
    )

    sandbox = DockerSandbox(timeout=30)

    debugger = DebuggerAgent()

    print(f"Workspace: {workspace.root}")

    report = repair_project(
        workspace=workspace,
        plan=plan,
        sandbox=sandbox,
        debugger=debugger,
        max_repairs=3,
    )

    print("\n--- FINAL SOURCE CODE ---")

    print(workspace.read_file("calculator.py"))

    print("\n--- FINAL REPORT ---")

    print(f"Tests passed: {report.passed}")
    print(f"Sandbox executions: {len(report.runs)}")
    print(f"Repair attempts: {report.repairs}")

    print(f"Total execution duration: {report.total_execution_seconds}s")

    print(f"Total repair tokens: {report.total_repair_tokens}")

    assert workspace.read_file("tests/test_calculator.py") == TEST_CODE

    print("Original tests preserved: True")

    assert report.passed, "AgentForge could not repair the project."


if __name__ == "__main__":
    main()
