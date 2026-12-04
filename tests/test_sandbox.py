import pytest

from agentforge.sandbox.runner import (
    DockerSandbox,
    SandboxStatus,
)


@pytest.mark.parametrize(
    "exit_code, expected",
    [
        (0, SandboxStatus.PASSED),
        (1, SandboxStatus.FAILED),
        (2, SandboxStatus.FAILED),
        (3, SandboxStatus.ERROR),
        (4, SandboxStatus.ERROR),
        (5, SandboxStatus.NO_TESTS),
        (137, SandboxStatus.ERROR),
    ],
)
def test_exit_classification(
    exit_code,
    expected,
):

    assert DockerSandbox.classify_exit_code(exit_code) == expected


def test_out_of_memory():

    assert (
        DockerSandbox.classify_exit_code(
            exit_code=137,
            oom_killed=True,
        )
        == SandboxStatus.ERROR
    )
