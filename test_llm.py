def main():
    from engine.llm_client import LLMClient

    llm = LLMClient()

    response = llm.generate(
        prompt="Explain RAG in three simple sentences.",
        system_prompt="You are a helpful GenAI assistant."
    )

    print("\n--- LLM RESPONSE ---\n")
    print(response)

if __name__ == '__main__':
    main()
