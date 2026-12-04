import re
from enum import Enum
from graphlib import CycleError, TopologicalSorter
from typing import Self

from pydantic import BaseModel, Field, model_validator


# Phase 2 schema
class ProjectAnalysis(BaseModel):
    project_name: str
    description: str
    programming_language: str
    dependencies: list[str]
    tasks: list[str] = Field(min_length=1)


# Available agent roles
class AgentRole(str, Enum):
    MANAGER = "manager"
    DEVELOPER = "developer"
    REVIEWER = "reviewer"
    TESTER = "tester"
    DEBUGGER = "debugger"


# Task execution states
class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


# Individual development task
class Task(BaseModel):
    id: str = Field(pattern=r"^T[1-9][0-9]*$")
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)

    assigned_to: AgentRole

    dependencies: list[str] = Field(default_factory=list)

    priority: int = Field(default=2, ge=1, le=3)

    acceptance_criteria: list[str] = Field(min_length=1)


# Complete software development plan
class ProjectPlan(BaseModel):
    project_name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    programming_language: str
    architecture: str

    requirements: list[str] = Field(min_length=1)
    technologies: list[str] = Field(min_length=1)

    tasks: list[Task] = Field(
        min_length=1,
        max_length=10,
    )

    @model_validator(mode="after")
    def validate_dependencies(self) -> Self:

        task_ids = [task.id for task in self.tasks]

        # Detect duplicate task IDs
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("Duplicate task IDs detected.")

        known_ids = set(task_ids)

        for task in self.tasks:
            # Detect duplicate dependencies
            if len(task.dependencies) != len(set(task.dependencies)):
                raise ValueError(f"{task.id} has duplicate dependencies.")

            for dependency in task.dependencies:
                # Detect unknown dependencies
                if dependency not in known_ids:
                    raise ValueError(f"{task.id} depends on unknown task {dependency}.")

                # Detect self-dependencies
                if dependency == task.id:
                    raise ValueError(f"{task.id} cannot depend on itself.")

        # Detect circular dependencies
        graph = {task.id: task.dependencies for task in self.tasks}

        try:
            tuple(TopologicalSorter(graph).static_order())

        except CycleError as exc:
            raise ValueError("Circular task dependencies detected.") from exc

        return self


class GeneratedFile(BaseModel):
    path: str = Field(
        min_length=1,
        max_length=240,
    )

    content: str = Field(
        max_length=50000,
    )


class DeveloperOutput(BaseModel):
    task_id: str = Field(pattern=r"^T[1-9][0-9]*$")

    summary: str = Field(min_length=1)

    files: list[GeneratedFile] = Field(
        min_length=1,
        max_length=8,
    )

    notes: list[str] = Field(default_factory=list)


class ReviewSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewIssue(BaseModel):
    severity: ReviewSeverity

    category: str = Field(min_length=1)

    file_path: str | None = None

    line_number: int | None = Field(
        default=None,
        ge=1,
    )

    description: str = Field(min_length=1)

    recommendation: str = Field(min_length=1)


class ReviewOutput(BaseModel):
    task_id: str = Field(pattern=r"^T[1-9][0-9]*$")

    approved: bool

    summary: str = Field(min_length=1)

    issues: list[ReviewIssue] = Field(
        default_factory=list,
        max_length=20,
    )

    @model_validator(mode="after")
    def validate_approval(self) -> Self:

        blocking_issues = any(
            issue.severity
            in {
                ReviewSeverity.CRITICAL,
                ReviewSeverity.HIGH,
            }
            for issue in self.issues
        )

        if self.approved == blocking_issues:
            raise ValueError(
                "Approval is inconsistent with the reported issue severities."
            )

        return self


class TesterOutput(BaseModel):
    task_id: str = Field(pattern=r"^T[1-9][0-9]*$")

    summary: str = Field(min_length=1)

    files: list[GeneratedFile] = Field(
        min_length=1,
        max_length=8,
    )

    covered_requirements: list[str] = Field(
        min_length=1,
    )

    notes: list[str] = Field(
        default_factory=list,
    )

    @model_validator(mode="after")
    def validate_test_files(self) -> Self:

        for file in self.files:
            if not re.fullmatch(
                r"tests/test_[A-Za-z0-9_]+\.py",
                file.path,
            ):
                raise ValueError(f"Invalid test file path: {file.path}")

        return self


class DebuggerOutput(BaseModel):
    summary: str = Field(min_length=1)

    root_cause: str = Field(min_length=1)

    files: list[GeneratedFile] = Field(
        min_length=1,
        max_length=8,
    )

    notes: list[str] = Field(
        default_factory=list,
    )
