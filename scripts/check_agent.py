from agentforge.agents.base import BaseAgent
from agentforge.core.schemas import ProjectAnalysis


def main():

    agent = BaseAgent(
        name="Architect",
        role="Senior Software Architect",
        system_prompt=(
            "Analyze software requirements and "
            "produce a realistic development plan. "
            "Prefer simple and maintainable solutions."
        ),
        output_schema=ProjectAnalysis,
    )

    analysis, metrics = agent.run(
        "Create a command-line expense tracker using Python and SQLite."
    )

    print(f"\nAgent: {agent.name}")
    print(f"Role: {agent.role}")

    print("\n--- RESULT ---")
    print(analysis.model_dump_json(indent=2))

    print("\n--- METRICS ---")
    print(f"Latency: {metrics.latency_seconds}s")
    print(f"Tokens: {metrics.total_tokens}")


if __name__ == "__main__":
    main()
