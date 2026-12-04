import json
import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from agentforge.tools.workspace import WorkspaceManager


class SandboxStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    NO_TESTS = "no_tests"
    ERROR = "error"


@dataclass(frozen=True)
class SandboxResult:
    status: SandboxStatus
    exit_code: int | None
    output: str
    duration_seconds: float

    @property
    def passed(self) -> bool:
        return self.status == SandboxStatus.PASSED


# Trusted test entry point.
PYTEST_ENTRYPOINT = """
import sys
import pytest

sys.path.insert(0, "/project")

raise SystemExit(
    pytest.main([
        "-q",
        "--tb=short",
        "-c", "/dev/null",
        "--rootdir=/project",
        "--noconftest",
        "-p", "no:cacheprovider",
        "tests",
    ])
)
"""


class DockerSandbox:
    def __init__(
        self,
        image: str = "agentforge-sandbox:phase6",
        timeout: int = 30,
    ):

        if timeout <= 0:
            raise ValueError("Timeout must be positive.")

        self.image = image
        self.timeout = timeout

    @staticmethod
    def _docker(
        arguments: list[str],
        timeout: int = 30,
    ) -> str:

        try:
            result = subprocess.run(
                ["docker", *arguments],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=True,
                stdin=subprocess.DEVNULL,
            )

            return result.stdout.strip()

        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"\nDocker command failed:\n"
                f"Command: docker {' '.join(arguments)}\n"
                f"Exit code: {exc.returncode}\n"
                f"STDOUT: {exc.stdout}\n"
                f"STDERR: {exc.stderr}"
            ) from exc

    @staticmethod
    def classify_exit_code(
        exit_code: int,
        oom_killed: bool = False,
    ) -> SandboxStatus:

        if oom_killed:
            return SandboxStatus.ERROR

        if exit_code == 0:
            return SandboxStatus.PASSED

        if exit_code in (1, 2):
            return SandboxStatus.FAILED

        if exit_code == 5:
            return SandboxStatus.NO_TESTS

        return SandboxStatus.ERROR

    def _create_container(
        self,
        name: str,
        snapshot: Path,
    ) -> None:

        self._docker(
            [
                "create",
                "--name",
                name,
                "--pull",
                "never",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges=true",
                "--user",
                "65534:65534",
                "--cpus",
                "1.0",
                "--memory",
                "256m",
                "--memory-swap",
                "256m",
                "--pids-limit",
                "64",
                "--init",
                "--no-healthcheck",
                "--log-driver",
                "local",
                "--log-opt",
                "max-size=64k",
                "--log-opt",
                "max-file=1",
                "--log-opt",
                "compress=false",
                "--tmpfs",
                "/tmp:rw,noexec,nosuid,nodev,size=64m,mode=1777",
                "--mount",
                (f"type=bind,source={snapshot},target=/project,readonly"),
                "--workdir",
                "/project",
                "--entrypoint",
                "/usr/local/bin/python",
                self.image,
                "-I",
                "-B",
                "-c",
                PYTEST_ENTRYPOINT,
            ]
        )

    def _read_logs(self, name: str) -> str:

        result = subprocess.run(
            ["docker", "logs", "--tail", "200", name],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=True,
            stdin=subprocess.DEVNULL,
        )

        raw = result.stdout + "\n" + result.stderr

        # Remove terminal control characters.
        cleaned = "".join(char for char in raw if char.isprintable() or char in "\n\t")

        return cleaned.strip()[-16000:]

    def run_tests(
        self,
        workspace: WorkspaceManager,
    ) -> SandboxResult:

        name = f"agentforge-{uuid4().hex}"

        start = perf_counter()

        # Copy only validated project files.
        context = workspace.get_context()

        with TemporaryDirectory(prefix="agentforge-") as directory:
            snapshot = Path(directory) / "project"

            snapshot.mkdir(mode=0o755)

            for relative_path, content in context.items():
                target = snapshot / relative_path

                target.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                target.write_text(
                    content,
                    encoding="utf-8",
                )

            self._create_container(name, snapshot)

            try:
                self._docker(["start", name])

                try:
                    exit_code = int(
                        self._docker(
                            ["wait", name],
                            timeout=self.timeout,
                        )
                    )

                except subprocess.TimeoutExpired:
                    return SandboxResult(
                        status=SandboxStatus.TIMEOUT,
                        exit_code=None,
                        output=(f"Execution exceeded {self.timeout} seconds."),
                        duration_seconds=round(
                            perf_counter() - start,
                            4,
                        ),
                    )

                state = json.loads(
                    self._docker(
                        [
                            "inspect",
                            "--format",
                            "{{json .State}}",
                            name,
                        ]
                    )
                )

                logs = self._read_logs(name)

                status = self.classify_exit_code(
                    exit_code,
                    oom_killed=state.get(
                        "OOMKilled",
                        False,
                    ),
                )

                if state.get("Error"):
                    status = SandboxStatus.ERROR
                    logs += "\n" + state["Error"]

                if state.get("OOMKilled"):
                    logs += "\nMemory limit exceeded."

                return SandboxResult(
                    status=status,
                    exit_code=exit_code,
                    output=logs,
                    duration_seconds=round(
                        perf_counter() - start,
                        4,
                    ),
                )

            finally:
                # Runs even on timeout or exceptions.
                self._docker(
                    [
                        "rm",
                        "--force",
                        name,
                    ]
                )
