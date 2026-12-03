from pydantic import BaseModel, Field


class ProjectAnalysis(BaseModel):
    project_name: str

    description: str

    programming_language: str

    dependencies: list[str]

    tasks: list[str] = Field(min_length=1)
