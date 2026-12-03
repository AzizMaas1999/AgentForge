from agentforge.agents.manager import ManagerAgent


def main():

    manager = ManagerAgent()

    requirements = """
    Build a REST API for a personal expense tracker.

    The application must:

    - Use FastAPI and SQLite.
    - Allow users to create expenses.
    - List all expenses.
    - Update and delete expenses.
    - Categorize expenses.
    - Validate user inputs.
    - Provide automated unit tests.
    - Include documentation.
    """

    plan, metrics = manager.run(requirements)

    print("\n--- PROJECT PLAN ---")
    print(plan.model_dump_json(indent=2))

    print("\n--- TASK SUMMARY ---")

    for task in plan.tasks:
        print(f"\n{task.id} - {task.title}")
        print(f"Agent: {task.assigned_to.value}")
        print(f"Priority: {task.priority}")

        dependencies = ", ".join(task.dependencies)

        print(f"Dependencies: {dependencies or 'None'}")

        print("Acceptance criteria:")

        for criterion in task.acceptance_criteria:
            print(f"  - {criterion}")

    print("\n--- EXECUTION METRICS ---")
    print(f"Model: {metrics.model}")
    print(f"Latency: {metrics.latency_seconds}s")
    print(f"Input tokens: {metrics.input_tokens}")
    print(f"Output tokens: {metrics.output_tokens}")
    print(f"Total tokens: {metrics.total_tokens}")


if __name__ == "__main__":
    main()
