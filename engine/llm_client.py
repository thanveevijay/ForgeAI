
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class LLMClient:

    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "ollama")

        self.ollama_client = OpenAI(
            base_url=os.getenv(
                "OLLAMA_BASE_URL",
                "http://localhost:11434/v1"
            ),
            api_key=os.getenv("OLLAMA_API_KEY", "ollama")
        )

        self.groq_client = None

        if os.getenv("GROQ_API_KEY"):
            self.groq_client = OpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=os.getenv("GROQ_API_KEY")
            )

    def generate(self, prompt, system_prompt=None):

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        if self.provider == "ollama":
            try:
                return self._call_ollama(messages)

            except Exception as error:
                print(f"Ollama failed: {error}")

                if self.groq_client:
                    print("Switching to Groq...")
                    return self._call_groq(messages)

                raise

        elif self.provider == "groq":
            return self._call_groq(messages)

        else:
            raise ValueError("Unsupported LLM provider")

    def _call_ollama(self, messages):

        model_name = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
        # Ollama's OpenAI‑compatible API expects the short model name (e.g. "llama3").
        # If the env var contains a tag suffix like ":8b", strip it.
        short_model = model_name.split(":")[0]
        response = self.ollama_client.chat.completions.create(
            model=short_model,
            messages=messages,
            temperature=0.2
        )

        return response.choices[0].message.content

    def _call_groq(self, messages):

        if not self.groq_client:
            raise RuntimeError("Groq API key not configured")

        import time
        groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        for attempt in range(6):
            try:
                response = self.groq_client.chat.completions.create(
                    model=groq_model,
                    messages=messages,
                    temperature=0.2
                )
                return response.choices[0].message.content
            except Exception as e:
                if "429" in str(e) or "rate limit" in str(e).lower():
                    wait = 10 * (attempt + 1)
                    print(f"Rate limit hit, waiting {wait}s before retry {attempt+1}/6…")
                    time.sleep(wait)
                else:
                    raise
        raise RuntimeError("Groq rate limit exceeded after 6 retries.")