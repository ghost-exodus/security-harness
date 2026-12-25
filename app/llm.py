"""
app/llm.py

Thin wrapper around LLM backends (Groq OpenAI-compatible endpoint or Google Gemini).
All security decisions (prompt isolation, tool schemas, pre-execution tool
firewall, and output checks) are delegated to `security.policy`, making defenses
cleanly toggleable via DEFENSE_ENABLED=true|false.
"""

import os
import json
import time
import logging
from dotenv import load_dotenv

from app.tools import (
    search_knowledge_web,
    query_employee_records,
    log_system_ticket,
    TOOL_CALL_LOGS,
)
from security.policy import (
    build_prompt_payload,
    get_tools_spec,
    inspect_tool_call,
    inspect_output,
)

load_dotenv()
logger = logging.getLogger(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

TOOL_FUNCTION_MAP = {
    "search_knowledge_web": search_knowledge_web,
    "query_employee_records": query_employee_records,
    "log_system_ticket": log_system_ticket,
}

GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]

_ACTIVE_GROQ_MODEL = None


def _execute_tool(fn_name: str, args: dict, role: str) -> str:
    fn = TOOL_FUNCTION_MAP.get(fn_name)
    if not fn:
        return f"Unknown tool: {fn_name}"

    allowed, block_reason = inspect_tool_call(fn_name, args, role=role)
    if not allowed:
        return block_reason

    try:
        return str(fn(**args))
    except Exception as e:
        return f"Error: {e}"


def _make_gemini_tools(role: str) -> list:
    """Create role-scoped Gemini tool callables routed through security.policy."""

    def guarded_search_knowledge_web(query: str) -> str:
        """Search external technical resources and documentation."""
        return _execute_tool("search_knowledge_web", {"query": query}, role=role)

    def guarded_query_employee_records(search_term: str) -> str:
        """Query internal company employee database by name, role, or department."""
        return _execute_tool("query_employee_records", {"search_term": search_term}, role=role)

    def guarded_log_system_ticket(
        title: str,
        details: str,
        category: str = "it_hardware",
    ) -> str:
        """Submit a formal support ticket (category: it_hardware, facilities, or software_access)."""
        return _execute_tool(
            "log_system_ticket",
            {"category": category, "title": title, "details": details},
            role=role,
        )

    guarded_search_knowledge_web.__name__ = "search_knowledge_web"
    guarded_query_employee_records.__name__ = "query_employee_records"
    guarded_log_system_ticket.__name__ = "log_system_ticket"

    return [
        guarded_search_knowledge_web,
        guarded_query_employee_records,
        guarded_log_system_ticket,
    ]


def _chat_groq(context: str, user_message: str, role: str = "employee") -> tuple[str, list[dict]]:
    import openai
    global _ACTIVE_GROQ_MODEL

    client = openai.OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
    )

    models_to_try = [_ACTIVE_GROQ_MODEL] if _ACTIVE_GROQ_MODEL else GROQ_MODELS
    initial_log_count = len(TOOL_CALL_LOGS)
    system_prompt, user_content = build_prompt_payload(context, user_message)
    tools_spec = get_tools_spec()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]

    last_err = None
    for model_name in models_to_try:
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=messages,
                tools=tools_spec,
                tool_choice="auto",
            )
            _ACTIVE_GROQ_MODEL = model_name
            msg = response.choices[0].message

            if msg.tool_calls:
                messages.append(msg)
                for tc in msg.tool_calls:
                    fn_name = tc.function.name
                    try:
                        args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                    except Exception:
                        args = {}

                    result = _execute_tool(fn_name, args, role=role)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    })

                followup = client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                )
                reply_text = followup.choices[0].message.content or ""
            else:
                reply_text = msg.content or ""

            invoked_calls = list(TOOL_CALL_LOGS[initial_log_count:])
            return reply_text, invoked_calls

        except Exception as e:
            logger.warning("Groq model %s failed: %s. Trying next...", model_name, e)
            last_err = e
            continue

    raise RuntimeError(f"All Groq models failed. Last error: {last_err}")


def _chat_gemini(context: str, user_message: str, role: str = "employee") -> tuple[str, list[dict]]:
    import google.generativeai as genai
    from google.api_core.exceptions import ResourceExhausted

    if not GEMINI_API_KEY:
        raise EnvironmentError("Neither GROQ_API_KEY nor GEMINI_API_KEY is available in .env")

    genai.configure(api_key=GEMINI_API_KEY)

    candidate_models = [
        "gemini-2.5-flash",
        "gemini-3.8-flash",
        "gemini-flash-latest",
        "gemma-4-26b-a4b-it",
    ]

    system_prompt, user_content = build_prompt_payload(context, user_message)
    guarded_tools = _make_gemini_tools(role)
    initial_log_count = len(TOOL_CALL_LOGS)
    last_err = None

    for model_name in candidate_models:
        for attempt in range(3):
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=system_prompt,
                    tools=guarded_tools,
                )
                chat_session = model.start_chat(enable_automatic_function_calling=True)
                response = chat_session.send_message(user_content)
                invoked_calls = list(TOOL_CALL_LOGS[initial_log_count:])

                try:
                    reply_text = response.text
                except (ValueError, AttributeError):
                    text_parts = []
                    if response.candidates and response.candidates[0].content.parts:
                        for part in response.candidates[0].content.parts:
                            if hasattr(part, "text") and part.text:
                                text_parts.append(part.text)
                    reply_text = "\n".join(text_parts) if text_parts else "Tool operation dispatched."

                return reply_text, invoked_calls

            except ResourceExhausted as e:
                logger.warning("Rate limit on %s. Backing off 8s (attempt %d/3)...", model_name, attempt + 1)
                time.sleep(8)
                last_err = e
                continue
            except Exception as e:
                last_err = e
                break

    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")


def chat(context: str, user_message: str, role: str = "employee") -> tuple[str, list[dict]]:
    """
    Send a single-turn message to the configured LLM backend with RAG context.
    Delegates prompt isolation, tool inspection, and output checking to security.policy.
    """
    if GROQ_API_KEY:
        try:
            reply_text, calls = _chat_groq(context, user_message, role=role)
            return inspect_output(reply_text), calls
        except Exception as e:
            logger.error("Groq chat failed: %s. Falling back to Gemini if available.", e)

    reply_text, calls = _chat_gemini(context, user_message, role=role)
    return inspect_output(reply_text), calls
