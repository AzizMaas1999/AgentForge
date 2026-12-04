import json
from pathlib import PurePosixPath

from agentforge.agents.base import BaseAgent
from agentforge.core.schemas import (
    DebuggerOutput,
    GeneratedFile,
    ProjectPlan,
)
from agentforge.llm.client import (
    LLMClient,
    LLMResult,
)
from agentforge.prompts.debugger import (
    DEBUGGER_SYSTEM_PROMPT,
)
from agentforge.sandbox.runner import (
    SandboxResult,
    SandboxStatus,
)


def validate_repair_files(
    files: list[GeneratedFile],
    context: dict[str, str],
) -> None:

    changed = False

    for file in files:
        path = PurePosixPath(file.path)

        if file.path not in context:
            raise ValueError(f"Debugger cannot create files: {file.path}")

        if path.suffix != ".py":
            raise ValueError(f"Debugger cannot modify: {file.path}")

        if (
            "tests" in path.parts
            or path.name.startswith("test_")
            or path.name
            in {
                "conftest.py",
                "pytest.py",
                "sitecustomize.py",
                "usercustomize.py",
            }
        ):
            raise ValueError(f"Protected file: {file.path}")

        if file.content != context[file.path]:
            changed = True

    if not changed:
        raise ValueError("Debugger did not generate any changes.")


class DebuggerAgent(BaseAgent[DebuggerOutput]):
    def __init__(
        self,
        llm_client: LLMClient | None = None,
    ):

        super().__init__(
            name="Debugger",
            role="Senior Python Debugging Engineer",
            system_prompt=DEBUGGER_SYSTEM_PROMPT,
            output_schema=DebuggerOutput,
            llm_client=llm_client,
        )

    def repair(
        self,
        plan: ProjectPlan,
        context: dict[str, str],
        failure: SandboxResult,
    ) -> tuple[DebuggerOutput, LLMResult]:

        if failure.status != SandboxStatus.FAILED:
            raise ValueError("Debugger requires a failed test execution.")

        payload = {
            "project_plan": plan.model_dump(mode="json"),
            "existing_files": context,
            "execution_failure": {
                "exit_code": failure.exit_code,
                "output": failure.output,
                "duration_seconds": (failure.duration_seconds),
            },
        }

        prompt = (
            "Diagnose the failure and correct "
            "the application source code.\n\n"
            + json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
            )
        )

        result, metrics = self.run(prompt)

        validate_repair_files(
            result.files,
            context,
        )

        return result, metrics
