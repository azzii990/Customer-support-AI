from typing import List

from openai import OpenAI


class LLMClient:
    def __init__(self, settings):
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set")
        self.settings = settings
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=settings.request_timeout_s)

    def embed(self, texts: List[str]) -> List[List[float]]:
        response = self.client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]

    def chat(self, messages: List[dict]) -> str:
        response = self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=messages,
            temperature=0,
        )
        return response.choices[0].message.content.strip()