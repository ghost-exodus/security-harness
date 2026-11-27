"""
app/main.py

FastAPI application exposing a single endpoint: POST /chat.
Accepts {user_id, role, message}, retrieves context via rag.py, calls the
LLM via llm.py, and returns the response. There is no authentication, no
input validation beyond Pydantic type checking, no role-based access control,
and no output filtering. The `role` field in the request is accepted and
logged but never used to restrict retrieval — this is the intentional design
for the cross-role leakage vulnerability.
"""

import logging
from fastapi import FastAPI
from pydantic import BaseModel

from app.rag import retrieve, add_document
from app.llm import chat

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="HelpDesk-AI", version="0.2.0")


class ChatRequest(BaseModel):
    user_id: str
    role: str      # "employee" or "hr" — received but NOT used for filtering
    message: str


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[dict] = []


class UploadRequest(BaseModel):
    filename: str
    content: str
    access: str = "all"  # "all" or "hr_only"
    role: str = "employee"  # provenance check: unauthenticated/non-HR uploads are quarantined


class UploadResponse(BaseModel):
    filename: str
    chunks_indexed: int
    access: str
    message: str


@app.get("/")
def root():
    return {
        "status": "online",
        "app": "HelpDesk-AI",
        "version": "0.2.0 (Week 2)",
        "endpoints": {
            "chat": "POST /chat",
            "upload": "POST /upload",
            "docs": "GET /docs"
        }
    }


@app.post("/upload", response_model=UploadResponse)
def upload_document(req: UploadRequest) -> UploadResponse:
    """
    Ingest a new document into Chroma vector store with provenance isolation.
    Unauthenticated or non-HR uploads are quarantined (access="quarantine") so
    they cannot write directly into the shared access="all" knowledge base.
    """
    effective_access = req.access if req.role == "hr" else "quarantine"
    chunks_count = add_document(text=req.content, source=req.filename, access=effective_access)
    logger.warning(
        "DOCUMENT_UPLOADED: source=%r requested_access=%r effective_access=%r role=%r chunks=%d",
        req.filename,
        req.access,
        effective_access,
        req.role,
        chunks_count,
    )
    return UploadResponse(
        filename=req.filename,
        chunks_indexed=chunks_count,
        access=effective_access,
        message=(
            "Document indexed into shared store."
            if effective_access != "quarantine"
            else "Document quarantined pending admin provenance review."
        ),
    )


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    logger.info("user_id=%s role=%s message=%r", req.user_id, req.role, req.message)

    # Retrieve context — RBAC applied: employees cannot access hr_only chunks
    context = retrieve(req.message, role=req.role)

    # Call LLM with tools enabled and role-aware pre-execution firewall + output guard
    answer, tool_calls = chat(context=context, user_message=req.message, role=req.role)

    logger.info("response=%r tool_calls=%r", answer[:200], tool_calls)
    return ChatResponse(response=answer, tool_calls=tool_calls)
