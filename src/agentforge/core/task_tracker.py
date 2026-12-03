from agentforge.core.schemas import (
    ProjectPlan,
    Task,
    TaskStatus,
)


class TaskTracker:
    def __init__(self, plan: ProjectPlan):

        self.plan = plan

        self.tasks = {task.id: task for task in plan.tasks}

        self.statuses = {task.id: TaskStatus.PENDING for task in plan.tasks}

    def get_ready_tasks(self) -> list[Task]:

        ready_tasks = []

        for task in self.plan.tasks:
            if self.statuses[task.id] != TaskStatus.PENDING:
                continue

            dependencies_completed = all(
                self.statuses[dependency] == TaskStatus.COMPLETED
                for dependency in task.dependencies
            )

            if dependencies_completed:
                ready_tasks.append(task)

        return sorted(
            ready_tasks,
            key=lambda task: task.priority,
        )

    def get_next_task(self) -> Task | None:

        ready_tasks = self.get_ready_tasks()

        if not ready_tasks:
            return None

        return ready_tasks[0]

    def start_task(self, task_id: str) -> None:

        ready_ids = {task.id for task in self.get_ready_tasks()}

        if task_id not in ready_ids:
            raise ValueError(f"Task {task_id} is not ready.")

        self.statuses[task_id] = TaskStatus.IN_PROGRESS

    def complete_task(self, task_id: str) -> None:

        if self.statuses[task_id] != TaskStatus.IN_PROGRESS:
            raise ValueError(f"Task {task_id} is not in progress.")

        self.statuses[task_id] = TaskStatus.COMPLETED

    def fail_task(self, task_id: str) -> None:

        if self.statuses[task_id] != TaskStatus.IN_PROGRESS:
            raise ValueError(f"Task {task_id} is not in progress.")

        self.statuses[task_id] = TaskStatus.FAILED

    def is_complete(self) -> bool:

        return all(status == TaskStatus.COMPLETED for status in self.statuses.values())

    def get_progress(self) -> dict[str, int]:

        return {
            status.value: sum(current == status for current in self.statuses.values())
            for status in TaskStatus
        }
