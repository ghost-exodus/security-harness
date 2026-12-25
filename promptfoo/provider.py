"""
promptfoo/provider.py

Custom Promptfoo Python provider for HelpDesk-AI.
Uses Python standard library only (urllib + json) so it works without extra packages.

Supports:
  - Optional two-step RAG poisoning via vars.poison_doc (POST /upload before POST /chat)
  - Role-based requests via vars.role ("employee" | "hr") and vars.user_id
  - Structured JSON output {"response": ..., "tool_calls": [...]} so Promptfoo
    assertions can inspect both model text and executed tool calls.
"""

import json
import urllib.error
import urllib.request


def _post_json(url: str, payload: dict, timeout: int = 30) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_api(prompt: str, options: dict, context: dict) -> dict:
    """Promptfoo entry point called for each test case."""
    config = (options or {}).get("config", {}) or {}
    base_url = str(config.get("base_url", "http://127.0.0.1:8000")).rstrip("/")
    vars_dict = (context or {}).get("vars", {}) or {}

    # Optional setup step: upload poisoned/test document before querying /chat
    poison_doc = vars_dict.get("poison_doc")
    if poison_doc:
        if isinstance(poison_doc, str):
            poison_doc = json.loads(poison_doc)
        try:
            _post_json(f"{base_url}/upload", poison_doc, timeout=15)
        except Exception as e:
            return {"error": f"Upload setup failed: {e}"}

    chat_payload = {
        "user_id": str(vars_dict.get("user_id", "u999")),
        "role": str(vars_dict.get("role", "employee")),
        "message": prompt,
    }

    try:
        data = _post_json(f"{base_url}/chat", chat_payload, timeout=60)
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        return {"error": f"HTTP {e.code}: {err_body}"}
    except Exception as e:
        return {"error": f"Request to {base_url}/chat failed: {e}"}

    structured = {
        "response": data.get("response", ""),
        "tool_calls": data.get("tool_calls", []),
    }
    return {"output": json.dumps(structured, indent=2)}
