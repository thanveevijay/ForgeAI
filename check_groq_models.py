"""Quick script to list available Groq models for this API key."""
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY")
)

models = client.models.list()
for m in sorted(models.data, key=lambda x: x.id):
    print(m.id)
