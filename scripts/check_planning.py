from agentforge.agents.manager import ManagerAgent
from agentforge.core.task_tracker import TaskTracker


def main():

    manager = ManagerAgent()

    requirements = (
        "Build a simple FastAPI task management API "
        "with SQLite storage, CRUD endpoints, "
        "input validation, unit tests and documentation."
    )

    plan, metrics = manager.run(requirements)

    tracker = TaskTracker(plan)

    print(f"\nProject: {plan.project_name}")
    print(f"Number of tasks: {len(plan.tasks)}")
    print(f"Planning latency: {metrics.latency_seconds}s")

    print("\n--- EXECUTION SIMULATION ---")

    while not tracker.is_complete():
        ready_tasks = tracker.get_ready_tasks()

        print(
            "\nReady tasks:",
            [task.id for task in ready_tasks],
        )

        task = tracker.get_next_task()

        if task is None:
            print("No executable tasks remaining.")
            break

        print(f"Executing: {task.id} - {task.title}")
        print(f"Assigned to: {task.assigned_to.value}")

        tracker.start_task(task.id)

        # Simulate successful execution.
        # Real agent execution will be added later.
        tracker.complete_task(task.id)

        print(f"Completed: {task.id}")
        print(f"Progress: {tracker.get_progress()}")

    print("\n--- FINAL RESULT ---")
    print(f"Project complete: {tracker.is_complete()}")
    print(f"Final progress: {tracker.get_progress()}")


if __name__ == "__main__":
    main()
