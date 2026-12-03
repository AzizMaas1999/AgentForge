from agentforge.llm.client import LLMClient


def main():
    client = LLMClient()

    result = client.generate(
        system_prompt=(
            "You are a senior Python software engineer. Give clear and concise answers."
        ),
        user_prompt=(
            "Explain the difference between unit testing and integration testing."
        ),
    )

    print("\n--- LLM RESPONSE ---")
    print(result.content)

    print("\n--- EXECUTION METRICS ---")
    print(f"Model: {result.model}")
    print(f"Latency: {result.latency_seconds} seconds")
    print(f"Input tokens: {result.input_tokens}")
    print(f"Output tokens: {result.output_tokens}")
    print(f"Total tokens: {result.total_tokens}")


if __name__ == "__main__":
    main()
