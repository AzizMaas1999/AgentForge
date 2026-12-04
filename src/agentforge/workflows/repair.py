from dataclasses import dataclass

from agentforge.agents.debugger import (
    DebuggerAgent,
    validate_repair_files,
)
from agentforge.core.schemas import ProjectPlan
from agentforge.llm.client import LLMResult
from agentforge.sandbox.runner import (
    DockerSandbox,
    SandboxResult,
    SandboxStatus,
)
from agentforge.tools.workspace import WorkspaceManager


@dataclass
class RepairReport:
    runs: list[SandboxResult]

    repair_metrics: list[LLMResult]

    @property
    def passed(self) -> bool:

        return bool(self.runs) and self.runs[-1].passed

    @property
    def repairs(self) -> int:

        return len(self.repair_metrics)

    @property
    def total_execution_seconds(self) -> float:

        return round(
            sum(result.duration_seconds for result in self.runs),
            4,
        )

    @property
    def total_repair_tokens(self) -> int | None:

        if any(metrics.total_tokens is None for metrics in self.repair_metrics):
            return None

        return sum(metrics.total_tokens for metrics in self.repair_metrics)


def repair_project(
    workspace: WorkspaceManager,
    plan: ProjectPlan,
    sandbox: DockerSandbox,
    debugger: DebuggerAgent,
    max_repairs: int = 3,
) -> RepairReport:

    if not 0 <= max_repairs <= 5:
        raise ValueError("max_repairs must be between 0 and 5.")

    report = RepairReport(
        runs=[],
        repair_metrics=[],
    )

    for attempt in range(max_repairs + 1):
        print(f"\n--- TEST RUN {attempt + 1} ---")

        result = sandbox.run_tests(workspace)

        report.runs.append(result)

        print(f"Status: {result.status.value}")
        print(result.output)

        if result.passed:
            print("\nAll tests passed.")
            break

        if result.status != SandboxStatus.FAILED:
            print("\nExecution failure is not automatically repairable.")

            break

        if attempt == max_repairs:
            print("\nMaximum repair attempts reached.")
            break

        print(f"\n--- REPAIR {attempt + 1}/{max_repairs} ---")

        context = workspace.get_context()

        correction, metrics = debugger.repair(
            plan=plan,
            context=context,
            failure=result,
        )

        # Enforce restrictions at the writing boundary.
        validate_repair_files(
            correction.files,
            context,
        )

        written = workspace.apply_files(correction.files)

        report.repair_metrics.append(metrics)

        print(f"Root cause: {correction.root_cause}")
        print(f"Correction: {correction.summary}")
        print(f"Modified files: {written}")
        print(f"Repair latency: {metrics.latency_seconds}s")
        print(f"Repair tokens: {metrics.total_tokens}")

    return report
