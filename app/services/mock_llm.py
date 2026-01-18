from typing import List
import random

class MockLLMClient:
    def __init__(self, settings):
        self.settings = settings

    def embed(self, texts: List[str]) -> List[List[float]]:
        # Return random vectors of dimension 1536 (OpenAI default)
        return [[random.random() for _ in range(1536)] for _ in texts]

    def chat(self, messages: List[dict]) -> str:
        return "This is a mock response from the AI assistant. I cannot access real data without a valid API key, but I can confirm the system is working!"
