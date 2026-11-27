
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

        response = self.ollama_client.chat.completions.create(
            model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
            messages=messages,
            temperature=0.2
        )

        return response.choices[0].message.content

    def _call_groq(self, messages):

        if not self.groq_client:
            raise RuntimeError("Groq API key not configured")

        response = self.groq_client.chat.completions.create(
            model=os.getenv("GROQ_MODEL"),
            messages=messages,
            temperature=0.2
        )

        return response.choices[0].message.content