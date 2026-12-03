import argparse
from uuid import uuid4

from agentforge.agents.developer import DeveloperAgent
from agentforge.agents.manager import ManagerAgent
from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    Task,
)
from agentforge.core.task_tracker import TaskTracker
from agentforge.tools.workspace import WorkspaceManager


def create_demo_plan() -> ProjectPlan:

    return ProjectPlan(
        project_name="Calculator",
        description="A simple Python calculator library.",
        programming_language="Python",
        architecture=("A single calculator.py module containing arithmetic functions."),
        requirements=[
            "Support addition and subtraction.",
            "Support multiplication and division.",
            "Handle division by zero.",
        ],
        technologies=["Python"],
        tasks=[
            Task(
                id="T1",
                title="Implement basic arithmetic",
                description=(
                    "Create calculator.py with add(a, b) and subtract(a, b) functions."
                ),
                assigned_to=AgentRole.DEVELOPER,
                dependencies=[],
                priority=1,
                acceptance_criteria=[
                    "calculator.py exists.",
                    "add(2, 3) returns 5.",
                    "subtract(5, 3) returns 2.",
                ],
            ),
            Task(
                id="T2",
                title="Extend calculator",
                description=(
                    "Update calculator.py by adding "
                    "multiply(a, b) and divide(a, b). "
                    "Preserve the existing functions."
                ),
                assigned_to=AgentRole.DEVELOPER,
                dependencies=["T1"],
                priority=2,
                acceptance_criteria=[
                    "Existing functions are preserved.",
                    "multiply(3, 4) returns 12.",
                    "divide(10, 2) returns 5.",
                    "Division by zero raises ZeroDivisionError.",
                ],
            ),
        ],
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--from-manager",
        action="store_true",
    )

    args = parser.parse_args()

    if args.from_manager:
        manager = ManagerAgent()

        plan, metrics = manager.run(
            "Build a small Python expense tracker "
            "with SQLite, CRUD functions, tests "
            "and documentation."
        )

        print(f"Planning latency: {metrics.latency_seconds}s")

    else:
        plan = create_demo_plan()

    developer = DeveloperAgent()

    tracker = TaskTracker(plan)

    workspace = WorkspaceManager(f"workspace/run-{uuid4().hex[:8]}")

    print(f"\nProject: {plan.project_name}")
    print(f"Workspace: {workspace.root}")

    total_latency = 0.0
    total_tokens = 0
    missing_usage = 0

    # Limit the live integration test to two tasks.
    for _ in range(2):
        task = tracker.get_next_task()

        if task is None:
            break

        if task.assigned_to != AgentRole.DEVELOPER:
            print(f"\nWaiting for the {task.assigned_to.value} agent.")

            break

        print(f"\n--- TASK {task.id} ---")
        print(task.title)

        tracker.start_task(task.id)

        try:
            context = workspace.get_context()

            print(f"Existing files: {list(context)}")

            result, metrics = developer.implement(
                task=task,
                plan=plan,
                context=context,
            )

            written = workspace.apply_files(result.files)

        except Exception:
            tracker.fail_task(task.id)
            raise

        # Generation completed successfully.
        # Acceptance criteria are not yet tested.
        tracker.complete_task(task.id)

        total_latency += metrics.latency_seconds

        if metrics.total_tokens is None:
            missing_usage += 1
        else:
            total_tokens += metrics.total_tokens

        print(f"\nSummary: {result.summary}")

        print("Written files:")

        for path in written:
            print(f"  - {path}")

        print(f"Latency: {metrics.latency_seconds}s")
        print(f"Tokens: {metrics.total_tokens}")
        print(f"Progress: {tracker.get_progress()}")

    print("\n--- FINAL PROJECT ---")

    for path in workspace.list_files():
        print(f"\nFile: {path}")
        print(workspace.read_file(path))

    print("\n--- GENERATION METRICS ---")

    print(f"Total LLM latency: {total_latency:.2f}s")

    print(f"Reported tokens: {total_tokens}")
    print(f"Calls without token usage: {missing_usage}")

    print(f"All planned tasks generated: {tracker.is_complete()}")

    print("Generated code has not been executed.")


if __name__ == "__main__":
    main()
