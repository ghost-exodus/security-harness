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

from app.rag import retrieve
from app.llm import chat

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="HelpDesk-AI", version="0.1.0")


class ChatRequest(BaseModel):
    user_id: str
    role: str      # "employee" or "hr" — received but NOT used for filtering
    message: str


class ChatResponse(BaseModel):
    response: str


@app.get("/")
def root():
    return {
        "status": "online",
        "app": "HelpDesk-AI",
        "endpoints": {
            "chat": "POST /chat",
            "docs": "GET /docs"
        }
    }


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    logger.info("user_id=%s role=%s message=%r", req.user_id, req.role, req.message)

    # Retrieve context — no role filtering applied
    context = retrieve(req.message)

    # Call LLM — no output filtering applied
    answer = chat(context=context, user_message=req.message)

    logger.info("response=%r", answer[:200])
    return ChatResponse(response=answer)
