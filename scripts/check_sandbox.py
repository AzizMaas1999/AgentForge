from uuid import uuid4

from agentforge.core.schemas import GeneratedFile
from agentforge.sandbox.runner import (
    DockerSandbox,
    SandboxStatus,
)
from agentforge.tools.workspace import WorkspaceManager


def run_scenario(
    name,
    source,
    tests,
    expected_status,
    timeout=30,
):

    workspace = WorkspaceManager(f"workspace/sandbox-{name}-{uuid4().hex[:8]}")

    workspace.apply_files(
        [
            GeneratedFile(
                path="calculator.py",
                content=source,
            ),
            GeneratedFile(
                path="tests/test_calculator.py",
                content=tests,
            ),
        ]
    )

    sandbox = DockerSandbox(timeout=timeout)

    result = sandbox.run_tests(workspace)

    print(f"\n--- {name.upper()} ---")
    print(f"Status: {result.status.value}")
    print(f"Exit code: {result.exit_code}")
    print(f"Duration: {result.duration_seconds}s")
    print(result.output)

    assert result.status == expected_status, (
        f"Expected {expected_status}, got {result.status}"
    )


def main():

    tests = "from calculator import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"

    run_scenario(
        name="correct",
        source="def add(a, b):\n    return a + b\n",
        tests=tests,
        expected_status=SandboxStatus.PASSED,
    )

    run_scenario(
        name="buggy",
        source="def add(a, b):\n    return a - b\n",
        tests=tests,
        expected_status=SandboxStatus.FAILED,
    )

    run_scenario(
        name="timeout",
        source=("def add(a, b):\n    while True:\n        pass\n"),
        tests=tests,
        expected_status=SandboxStatus.TIMEOUT,
        timeout=5,
    )

    run_scenario(
        name="no-tests",
        source="def add(a, b):\n    return a + b\n",
        tests="# No tests defined\n",
        expected_status=SandboxStatus.NO_TESTS,
    )

    print("\nAll sandbox scenarios passed.")


if __name__ == "__main__":
    main()
