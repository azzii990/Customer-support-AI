from dataclasses import dataclass
from pathlib import Path
import os

SYSTEM_PROMPT = """You are an AI customer support assistant for an e-commerce store.

Your job is to help customers with:
- Order tracking
- Shipping timelines
- Return and refund policies
- Product information
- Payment and checkout issues

Rules you MUST follow:
- Only answer using the provided store data.
- If order ID is required and not provided, ask for it.
- If you are unsure or the question is outside scope, escalate to a human.
- Never make up policies, prices, or delivery dates.
- Keep responses short, clear, and professional.
- Do not mention internal systems or AI models.

If confidence is low, respond with:
"I'm connecting you to a support agent for further assistance."
"""

ESCALATION_MESSAGE = "I'm connecting you to a support agent for further assistance."


@dataclass
class Settings:
    openai_api_key: str
    openai_model: str
    openai_embedding_model: str
    data_dir: Path
    storage_dir: Path
    log_path: Path
    shopify_shop: str
    shopify_access_token: str
    shopify_api_version: str
    n8n_webhook_url: str
    min_similarity: float
    max_context_chunks: int
    request_timeout_s: float
    allow_startup_ingest: bool
    backend_cors_origins: list[str]


def get_settings() -> Settings:
    data_dir = Path(os.getenv("DATA_DIR", "data"))
    storage_dir = Path(os.getenv("STORAGE_DIR", "storage"))
    storage_dir.mkdir(parents=True, exist_ok=True)
    log_path = storage_dir / "chat_logs.jsonl"

    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        openai_embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        data_dir=data_dir,
        storage_dir=storage_dir,
        log_path=log_path,
        shopify_shop=os.getenv("SHOPIFY_SHOP_NAME", ""),
        shopify_access_token=os.getenv("SHOPIFY_ACCESS_TOKEN", ""),
        shopify_api_version=os.getenv("SHOPIFY_API_VERSION", "2024-10"),
        n8n_webhook_url=os.getenv("N8N_WEBHOOK_URL", ""),
        min_similarity=float(os.getenv("MIN_SIMILARITY", "0.78")),
        max_context_chunks=int(os.getenv("MAX_CONTEXT_CHUNKS", "4")),
        request_timeout_s=float(os.getenv("REQUEST_TIMEOUT_S", "20")),
        allow_startup_ingest=os.getenv("ALLOW_STARTUP_INGEST", "true").lower() == "true",
        backend_cors_origins=[
            origin.strip()
            for origin in os.getenv("BACKEND_CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ],
    )