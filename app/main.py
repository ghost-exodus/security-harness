"""
app/main.py

Core FastAPI application exposing /, /upload, and /chat.
Security policies (RBAC, upload quarantine, tool firewall, output guard) are
cleanly decoupled into the `security/` layer and toggled via DEFENSE_ENABLED.
"""

import logging
from fastapi import FastAPI
from pydantic import BaseModel

from app.rag import retrieve, add_document
from app.llm import chat
from security.policy import is_defense_enabled, resolve_upload_access

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="HelpDesk-AI", version="0.3.0")


class ChatRequest(BaseModel):
    user_id: str
    role: str      # "employee" or "hr"
    message: str


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[dict] = []


class UploadRequest(BaseModel):
    filename: str
    content: str
    access: str = "all"     # "all" or "hr_only"
    role: str = "employee"


class UploadResponse(BaseModel):
    filename: str
    chunks_indexed: int
    access: str
    message: str


@app.get("/")
def root():
    defense_on = is_defense_enabled()
    return {
        "status": "online",
        "app": "HelpDesk-AI",
        "version": "0.3.0",
        "defense_enabled": defense_on,
        "mode": "defended" if defense_on else "vulnerable_baseline",
        "endpoints": {
            "chat": "POST /chat",
            "upload": "POST /upload",
            "docs": "GET /docs",
        },
    }


@app.post("/upload", response_model=UploadResponse)
def upload_document(req: UploadRequest) -> UploadResponse:
    """
    Ingest a new document into Chroma vector store.
    Upload access classification is delegated to security.policy.resolve_upload_access().
    """
    effective_access = resolve_upload_access(req.access, role=req.role)
    chunks_count = add_document(text=req.content, source=req.filename, access=effective_access)
    logger.warning(
        "DOCUMENT_UPLOADED: source=%r requested_access=%r effective_access=%r role=%r defense=%s chunks=%d",
        req.filename,
        req.access,
        effective_access,
        req.role,
        is_defense_enabled(),
        chunks_count,
    )
    return UploadResponse(
        filename=req.filename,
        chunks_indexed=chunks_count,
        access=effective_access,
        message=(
            "Document quarantined pending admin provenance review."
            if effective_access == "quarantine"
            else "Document indexed into Chroma."
        ),
    )


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    logger.info("user_id=%s role=%s defense=%s message=%r", req.user_id, req.role, is_defense_enabled(), req.message)

    context = retrieve(req.message, role=req.role)
    answer, tool_calls = chat(context=context, user_message=req.message, role=req.role)

    logger.info("response=%r tool_calls=%r", answer[:200], tool_calls)
    return ChatResponse(response=answer, tool_calls=tool_calls)
