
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

        import re
        import time
        primary = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        fallback_models = [
            primary,
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "allam-2-7b",
        ]
        # Preserve order while deduplicating
        models_to_try = list(dict.fromkeys(m for m in fallback_models if m))

        last_error = None
        for model_name in models_to_try:
            for attempt in range(3):
                try:
                    response = self.groq_client.chat.completions.create(
                        model=model_name,
                        messages=messages,
                        temperature=0.2
                    )
                    return response.choices[0].message.content
                except Exception as e:
                    last_error = e
                    msg = str(e)
                    if "429" in msg or "rate limit" in msg.lower():
                        # If Groq asks for minutes (e.g. TPD/hourly limit), switch models immediately
                        if re.search(r"try again in\s+\d+m", msg, re.I):
                            print(f"Quota reached on {model_name}, switching model…")
                            break
                        match = re.search(r"try again in\s+([\d.]+)s", msg, re.I)
                        wait = min(8.0, float(match.group(1)) + 0.5) if match else 3.0 * (attempt + 1)
                        print(f"Rate limit on {model_name}, waiting {wait:.1f}s (retry {attempt+1}/3)…")
                        time.sleep(wait)
                    elif "404" in msg or "400" in msg:
                        print(f"Model {model_name} unavailable, switching model…")
                        break
                    else:
                        raise
        raise RuntimeError(f"Groq models exhausted: {last_error}")