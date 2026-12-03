import pytest

from agentforge.core.schemas import (
    AgentRole,
    ProjectPlan,
    Task,
    TaskStatus,
)
from agentforge.core.task_tracker import TaskTracker


def make_task(
    task_id,
    dependencies=None,
    priority=2,
):

    return Task(
        id=task_id,
        title=f"Task {task_id}",
        description="Implement feature.",
        assigned_to=AgentRole.DEVELOPER,
        dependencies=dependencies or [],
        priority=priority,
        acceptance_criteria=["Feature works."],
    )


@pytest.fixture
def tracker():

    plan = ProjectPlan(
        project_name="Demo",
        description="Test scheduling.",
        programming_language="Python",
        architecture="Simple application",
        requirements=["Build application"],
        technologies=["Python"],
        tasks=[
            make_task("T1"),
            make_task("T2", ["T1"], priority=2),
            make_task("T3", ["T1"], priority=1),
            make_task("T4", ["T2", "T3"]),
        ],
    )

    return TaskTracker(plan)


def test_initial_ready_tasks(tracker):

    ready = tracker.get_ready_tasks()

    assert len(ready) == 1
    assert ready[0].id == "T1"


def test_dependency_unlocking(tracker):

    tracker.start_task("T1")
    tracker.complete_task("T1")

    ready_ids = [
        task.id
        for task in tracker.get_ready_tasks()
    ]

    assert ready_ids == ["T3", "T2"]


def test_task_priority(tracker):

    tracker.start_task("T1")
    tracker.complete_task("T1")

    next_task = tracker.get_next_task()

    assert next_task.id == "T3"


def test_cannot_start_blocked_task(tracker):

    with pytest.raises(ValueError):
        tracker.start_task("T4")


def test_cannot_complete_pending_task(tracker):

    with pytest.raises(ValueError):
        tracker.complete_task("T1")


def test_failed_task(tracker):

    tracker.start_task("T1")
    tracker.fail_task("T1")

    assert tracker.statuses["T1"] == TaskStatus.FAILED
    assert tracker.get_ready_tasks() == []
    assert tracker.is_complete() is False


def test_complete_project(tracker):

    while not tracker.is_complete():

        task = tracker.get_next_task()

        assert task is not None

        tracker.start_task(task.id)
        tracker.complete_task(task.id)

    assert tracker.is_complete() is True

    assert tracker.get_progress() == {
        "pending": 0,
        "in_progress": 0,
        "completed": 4,
        "failed": 0,
    }
