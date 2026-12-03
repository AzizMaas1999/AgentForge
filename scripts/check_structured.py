from agentforge.core.schemas import ProjectAnalysis
from agentforge.llm.client import LLMClient


def main():
    client = LLMClient()

    analysis, metrics = client.generate_structured(
        system_prompt=(
            "You are a senior software architect. "
            "Analyze software project requirements."
        ),
        user_prompt=(
            "Build a REST API for managing a personal "
            "book library using FastAPI and SQLite."
        ),
        schema=ProjectAnalysis,
    )

    print("\n--- STRUCTURED OUTPUT ---")
    print(analysis.model_dump_json(indent=2))

    print("\n--- METRICS ---")
    print(f"Latency: {metrics.latency_seconds}s")
    print(f"Total tokens: {metrics.total_tokens}")

    print("\n--- INDIVIDUAL TASKS ---")

    for i, task in enumerate(analysis.tasks, start=1):
        print(f"{i}. {task}")


if __name__ == "__main__":
    main()
