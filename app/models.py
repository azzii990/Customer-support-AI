from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    order_id: Optional[str] = None
    customer_email: Optional[str] = None
    history: List[ChatMessage] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Source(BaseModel):
    id: str
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    score: float


class OrderInfo(BaseModel):
    order_id: str
    status: str
    estimated_delivery: Optional[str] = None
    tracking_url: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    escalated: bool
    confidence: float
    sources: List[Source] = Field(default_factory=list)
    order: Optional[OrderInfo] = None


class DocumentIngest(BaseModel):
    id: Optional[str] = None
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IngestRequest(BaseModel):
    documents: List[DocumentIngest]