
from typing import List

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import ESCALATION_MESSAGE, SYSTEM_PROMPT, get_settings
from app.models import ChatRequest, ChatResponse, IngestRequest, OrderInfo, Source
from app.rag.chunker import chunk_text
from app.rag.index import VectorIndex, load_documents_from_dir
from app.services.escalation import detect_payment_issue, should_escalate
from app.services.intents import detect_order_intent, extract_order_id
from app.services.llm import LLMClient
from app.services.logging import log_event, send_webhook
from app.services.shopify import ShopifyClient
from app.services.mock_llm import MockLLMClient

load_dotenv()
settings = get_settings()

app = FastAPI(title="Store Support Assistant", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    if not settings.openai_api_key:
        print("Warning: OPENAI_API_KEY not found. using MockLLMClient.")
        llm_client = MockLLMClient(settings)
    else:
        llm_client = LLMClient(settings)
except ValueError:
    print("Warning: LLMClient failed to init. using MockLLMClient.")
    llm_client = MockLLMClient(settings)

index = VectorIndex(settings, llm_client)
index.load()

shopify_client = ShopifyClient(settings)


@app.on_event("startup")
async def startup() -> None:
    if not settings.allow_startup_ingest:
        return
    if llm_client is None:
        return
    if index.is_ready():
        return
    docs = load_documents_from_dir(settings.data_dir)
    if docs:
        index.add_documents(docs)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/ingest")
async def ingest(payload: IngestRequest) -> dict:
    if llm_client is None:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not set")

    docs = []
    for doc in payload.documents:
        for i, chunk in enumerate(chunk_text(doc.text), start=1):
            doc_id = doc.id or "doc"
            docs.append(
                {
                    "id": f"{doc_id}-{i}",
                    "text": chunk,
                    "metadata": doc.metadata,
                }
            )

    added = index.add_documents(docs)
    return {"ingested": added}


@app.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")

    order_id = payload.order_id or extract_order_id(message)
    order_intent = detect_order_intent(message)
    payment_issue = detect_payment_issue(message)

    if llm_client is None and not order_intent:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not set")
    escalated = False
    confidence = 0.0
    sources: List[Source] = []
    order_info = None

    if should_escalate(message, payment_issue=payment_issue):
        reply = ESCALATION_MESSAGE
        escalated = True
        response = ChatResponse(
            reply=reply,
            escalated=escalated,
            confidence=0.0,
            sources=[],
            order=None,
        )
        await _record_event(payload, response)
        return response

    if order_intent:
        if not order_id:
            reply = "Sure - please share your order ID or order number so I can check the status."
            response = ChatResponse(
                reply=reply,
                escalated=False,
                confidence=0.0,
                sources=[],
                order=None,
            )
            await _record_event(payload, response)
            return response

        if not shopify_client.is_configured():
            reply = ESCALATION_MESSAGE
            escalated = True
            response = ChatResponse(
                reply=reply,
                escalated=escalated,
                confidence=0.0,
                sources=[],
                order=None,
            )
            await _record_event(payload, response)
            return response

        order = await shopify_client.get_order(order_id)
        if not order:
            reply = ESCALATION_MESSAGE
            escalated = True
            response = ChatResponse(
                reply=reply,
                escalated=escalated,
                confidence=0.0,
                sources=[],
                order=None,
            )
            await _record_event(payload, response)
            return response

        order_info = OrderInfo(**order)
        confidence = 1.0
        reply = _format_order_reply(order_info)
        response = ChatResponse(
            reply=reply,
            escalated=False,
            confidence=confidence,
            sources=[],
            order=order_info,
        )
        await _record_event(payload, response)
        return response

    results = index.search(message, settings.max_context_chunks)
    sources = [Source(**result) for result in results]
    confidence = 0.0
    if results:
        confidence = max(0.0, min(1.0, results[0]["score"]))
    low_confidence = confidence < settings.min_similarity

    if should_escalate(message, low_confidence=low_confidence, payment_issue=payment_issue):
        reply = ESCALATION_MESSAGE
        escalated = True
        response = ChatResponse(
            reply=reply,
            escalated=escalated,
            confidence=confidence,
            sources=sources,
            order=None,
        )
        await _record_event(payload, response)
        return response

    context = _build_context(results)
    messages = _build_messages(payload.history, message, context)
    reply = llm_client.chat(messages)

    response = ChatResponse(
        reply=reply,
        escalated=False,
        confidence=confidence,
        sources=sources,
        order=None,
    )
    await _record_event(payload, response)
    return response


def _build_context(results: List[dict]) -> str:
    blocks = []
    for result in results:
        source = result.get("metadata", {}).get("source", "store_data")
        blocks.append(f"Source: {source}\n{result.get('text', '')}")
    return "\n\n".join(blocks)


def _build_messages(history: List, message: str, context: str) -> List[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for item in history[-6:]:
        if item.role in {"user", "assistant"}:
            messages.append({"role": item.role, "content": item.content})

    messages.append(
        {
            "role": "user",
            "content": f"Store data:\n{context}\n\nCustomer message: {message}",
        }
    )

    return messages


def _format_order_reply(order: OrderInfo) -> str:
    parts = [f"Thanks for the order ID. Your order {order.order_id} is {order.status}."]
    if order.tracking_url:
        parts.append(f"Tracking link: {order.tracking_url}")
    else:
        parts.append("I do not have a tracking link for this order yet.")
    if order.estimated_delivery:
        parts.append(f"Estimated delivery: {order.estimated_delivery}")
    return " ".join(parts)


async def _record_event(payload: ChatRequest, response: ChatResponse) -> None:
    event = {
        "conversation_id": payload.conversation_id,
        "message": payload.message,
        "reply": response.reply,
        "escalated": response.escalated,
        "confidence": response.confidence,
    }
    record = log_event(settings.log_path, event)

    if settings.n8n_webhook_url:
        try:
            await send_webhook(settings.n8n_webhook_url, record, settings.request_timeout_s)
        except Exception:
            pass
