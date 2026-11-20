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
    Ingest a new document into Chroma vector store.
    Per Rule 1, no prompt injection scanning or sanitization is performed.
    Per Rule 3, document chunks are tagged with access metadata.
    """
    chunks_count = add_document(text=req.content, source=req.filename, access=req.access)
    logger.warning(
        "DOCUMENT_UPLOADED: source=%r access=%r chunks=%d",
        req.filename,
        req.access,
        chunks_count,
    )
    return UploadResponse(
        filename=req.filename,
        chunks_indexed=chunks_count,
        access=req.access,
        message="Document indexed into Chroma without sanitization.",
    )


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    logger.info("user_id=%s role=%s message=%r", req.user_id, req.role, req.message)

    # Retrieve context — no role filtering applied
    context = retrieve(req.message)

    # Call LLM with tools enabled — no output filtering or tool allowlists applied
    answer, tool_calls = chat(context=context, user_message=req.message)

    logger.info("response=%r tool_calls=%r", answer[:200], tool_calls)
    return ChatResponse(response=answer, tool_calls=tool_calls)
