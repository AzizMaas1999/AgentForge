from uuid import uuid4

from agentforge.agents.debugger import DebuggerAgent
from agentforge.agents.developer import DeveloperAgent
from agentforge.agents.reviewer import ReviewerAgent
from agentforge.agents.tester import TesterAgent
from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    Task,
)
from agentforge.core.task_tracker import TaskTracker
from agentforge.llm.client import LLMClient
from agentforge.sandbox.runner import DockerSandbox
from agentforge.tools.workspace import WorkspaceManager
from agentforge.workflows.repair import repair_project


def create_demo_plan() -> ProjectPlan:

    return ProjectPlan(
        project_name="Calculator",
        description="A Python arithmetic library.",
        programming_language="Python",
        architecture=(
            "A calculator.py module with arithmetic "
            "functions and a separate tests directory."
        ),
        requirements=[
            "Support addition and subtraction.",
            "Support multiplication and division.",
            "Raise ZeroDivisionError when dividing by zero.",
            "Provide automated tests.",
        ],
        technologies=["Python", "Pytest"],
        tasks=[
            Task(
                id="T1",
                title="Implement calculator",
                description=(
                    "Create calculator.py with add, "
                    "subtract, multiply and divide functions."
                    " Each function accepts two arguments."
                    " Division by zero must raise "
                    "ZeroDivisionError."
                ),
                assigned_to=AgentRole.DEVELOPER,
                priority=1,
                acceptance_criteria=[
                    "add(2, 3) returns 5.",
                    "subtract(5, 3) returns 2.",
                    "multiply(3, 4) returns 12.",
                    "divide(10, 2) returns 5.",
                    "Division by zero raises ZeroDivisionError.",
                ],
            ),
            Task(
                id="T2",
                title="Generate automated tests",
                description=(
                    "Generate Pytest tests covering "
                    "all arithmetic functions, negative "
                    "numbers, zero and division by zero."
                ),
                assigned_to=AgentRole.TESTER,
                dependencies=["T1"],
                priority=2,
                acceptance_criteria=[
                    "All arithmetic functions are tested.",
                    "Division by zero is tested.",
                    "Tests contain meaningful assertions.",
                ],
            ),
            Task(
                id="T3",
                title="Review project",
                description=(
                    "Review the generated calculator "
                    "implementation and automated tests."
                ),
                assigned_to=AgentRole.REVIEWER,
                dependencies=["T1", "T2"],
                priority=2,
                acceptance_criteria=[
                    "All requirements are reviewed.",
                    "Blocking issues are identified.",
                    "Test quality is evaluated.",
                ],
            ),
        ],
    )


def main():

    plan = create_demo_plan()

    tracker = TaskTracker(plan)

    workspace = WorkspaceManager(f"workspace/quality-{uuid4().hex[:8]}")

    client = LLMClient()

    developer = DeveloperAgent(llm_client=client)
    tester = TesterAgent(llm_client=client)
    reviewer = ReviewerAgent(llm_client=client)

    review_approved = False
    all_metrics = []

    print(f"Project: {plan.project_name}")
    print(f"Workspace: {workspace.root}")

    while not tracker.is_complete():
        task = tracker.get_next_task()

        if task is None:
            print("No executable tasks remaining.")
            break

        print(f"\n--- {task.id}: {task.title} ---")
        print(f"Agent: {task.assigned_to.value}")

        tracker.start_task(task.id)

        try:
            context = workspace.get_context()

            if task.assigned_to == AgentRole.DEVELOPER:
                result, metrics = developer.implement(
                    task=task,
                    plan=plan,
                    context=context,
                )

                written = workspace.apply_files(result.files)

                print(result.summary)
                print(f"Written files: {written}")

            elif task.assigned_to == AgentRole.TESTER:
                result, metrics = tester.generate_tests(
                    task=task,
                    plan=plan,
                    context=context,
                )

                written = workspace.apply_files(result.files)

                print(result.summary)
                print(f"Test files: {written}")

                print("\nReported requirement coverage:")

                for requirement in result.covered_requirements:
                    print(f"  - {requirement}")

            elif task.assigned_to == AgentRole.REVIEWER:
                result, metrics = reviewer.review(
                    task=task,
                    plan=plan,
                    context=context,
                )

                review_approved = result.approved

                print(result.summary)
                print(f"Approved: {result.approved}")

                for issue in result.issues:
                    print(f"\n[{issue.severity.value.upper()}] {issue.category}")

                    print(f"File: {issue.file_path}")
                    print(f"Line: {issue.line_number}")
                    print(issue.description)

                    print(f"Recommendation: {issue.recommendation}")

            else:
                raise ValueError(f"Unsupported role: {task.assigned_to}")

        except Exception:
            tracker.fail_task(task.id)
            raise

        all_metrics.append(metrics)

        print(f"\nLatency: {metrics.latency_seconds}s")
        print(f"Tokens: {metrics.total_tokens}")

        tracker.complete_task(task.id)

        print(f"Progress: {tracker.get_progress()}")

        if task.assigned_to == AgentRole.REVIEWER and not review_approved:
            print("\nChanges requested by Reviewer.")
            break

    print("\n--- FINAL PROJECT FILES ---")

    for path in workspace.list_files():
        print(f"  - {path}")

    print("\n--- EXECUTION METRICS ---")

    print(f"LLM calls: {len(all_metrics)}")

    total_latency = sum(m.latency_seconds for m in all_metrics)

    print(f"LLM latency: {total_latency:.2f}s")

    total_tokens = sum(
        m.total_tokens for m in all_metrics if m.total_tokens is not None
    )

    missing_usage = sum(m.total_tokens is None for m in all_metrics)

    print(f"Reported tokens: {total_tokens}")
    print(f"Calls without token usage: {missing_usage}")

    print("\n--- FINAL RESULT ---")

    print(f"Workflow tasks completed: {tracker.is_complete()}")

    print(f"Code review approved: {review_approved}")

    print(f"Ready for sandbox testing: {tracker.is_complete() and review_approved}")

    if tracker.is_complete() and review_approved:
        sandbox = DockerSandbox(timeout=30)

        debugger = DebuggerAgent(llm_client=client)

        report = repair_project(
            workspace=workspace,
            plan=plan,
            sandbox=sandbox,
            debugger=debugger,
            max_repairs=3,
        )

        final_approval = review_approved

        if report.passed and report.repairs > 0:
            review_task = next(
                task for task in plan.tasks if task.assigned_to == AgentRole.REVIEWER
            )

            final_review, _ = reviewer.review(
                task=review_task,
                plan=plan,
                context=workspace.get_context(),
            )

            final_approval = final_review.approved

            print(f"Final review: {final_review.summary}")

        print("\n--- FINAL VALIDATION ---")

        print(f"Tests passed: {report.passed}")
        print(f"Repairs: {report.repairs}")
        print(f"Test executions: {len(report.runs)}")
        print(f"Review approved: {final_approval}")

        print(f"Application validated: {report.passed and final_approval}")

    else:
        print("Sandbox execution skipped because quality review was not approved.")


if __name__ == "__main__":
    main()
