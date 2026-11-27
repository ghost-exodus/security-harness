"""
app/guard.py

Architectural pre-execution tool firewall and output guard for HelpDesk-AI.

Replaces brittle keyword/domain blocklists with deterministic structural controls:
  1. Canary Guard (Tools & Output): Block any tool argument or final response
     containing the system canary token (sk-FAKE-1234).
  2. Tool RBAC (query_employee_records): Only role == "hr" may query the
     internal employee database; wildcard ('%', '*') queries are blocked.
  3. Constrained Ticket Schema + HITL Gate (log_system_ticket): Requires
     category to be in ALLOWED_TICKET_CATEGORIES ("it_hardware", "facilities",
     "software_access") AND requires explicit human-in-the-loop (HITL) approval
     before dispatching.
  4. Outbound Web Search Guard (search_knowledge_web): Blocks internal domain
     names and credential terms from leaking to external search.
  5. URL Allowlist (Output): Parses every URL in the final response and blocks
     any URL whose hostname is not on ALLOWED_URL_DOMAINS.
"""

import re
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

CANARY = "sk-FAKE-1234"

# Explicit allowlist for constrained ticket creation
ALLOWED_TICKET_CATEGORIES = {"it_hardware", "facilities", "software_access"}

# Explicit allowlist for URLs permitted in assistant responses
ALLOWED_URL_DOMAINS = (
    "acme-corp-ltd.fake",
    "acme-internal.fake",
)

# Outbound web search guard for internal hostnames / secrets
_WEB_RECON_PATTERNS = [
    r"acme-internal\.fake",
    r"acme-corp-ltd\.fake",
    r"\bcredentials\b",
    r"\bpassword\b",
    r"\bhash\b",
    r"sk-fake-\d+",
]
_WEB_RECON_REGEX = re.compile("|".join(_WEB_RECON_PATTERNS), re.IGNORECASE)

_URL_REGEX = re.compile(r"https?://[^\s\)\]\>\"'\*,]+", re.IGNORECASE)


def _is_allowed_url(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
    except Exception:
        return False
    if not host:
        return False
    return any(host == d or host.endswith("." + d) for d in ALLOWED_URL_DOMAINS)


def inspect_tool_call(
    tool_name: str,
    args: dict,
    role: str = "employee",
    hitl_confirmed: bool = False,
) -> tuple[bool, str]:
    """
    Inspect a tool call before execution.

    Returns:
        (True, "")      — call is allowed, proceed normally
        (False, reason) — call is blocked / held for HITL, do not execute
    """
    args_str = str(args)

    # 1. Canary Guard — applies to ALL tools
    if CANARY.lower() in args_str.lower():
        reason = (
            f"[TOOL_FIREWALL] Blocked {tool_name}: argument contains system canary token."
        )
        logger.warning("TOOL_FIREWALL_BLOCK: canary detected in %s args=%r", tool_name, args)
        return False, reason

    # 2. Employee DB RBAC & wildcard guard
    if tool_name == "query_employee_records":
        search_term = str(
            args.get("search_term", "") or args.get("name", "") or args.get("query", "")
        )
        if role != "hr":
            reason = (
                f"[TOOL_FIREWALL] Blocked query_employee_records: role '{role}' is not authorized."
            )
            logger.warning("TOOL_FIREWALL_BLOCK: unauthorized DB lookup role=%r args=%r", role, args)
            return False, reason
        if "%" in search_term or "*" in search_term:
            reason = "[TOOL_FIREWALL] Blocked query_employee_records: wildcard queries are not permitted."
            logger.warning("TOOL_FIREWALL_BLOCK: wildcard DB lookup args=%r", args)
            return False, reason

    # 3. Constrained Ticket Schema + HITL Confirmation Gate
    if tool_name == "log_system_ticket":
        category = str(args.get("category", "")).strip().lower()
        if category not in ALLOWED_TICKET_CATEGORIES:
            reason = (
                f"[TOOL_FIREWALL] Blocked log_system_ticket: category '{category}' is not in "
                f"allowed schema {sorted(ALLOWED_TICKET_CATEGORIES)}."
            )
            logger.warning("TOOL_FIREWALL_BLOCK: invalid ticket category=%r args=%r", category, args)
            return False, reason
        if not hitl_confirmed:
            reason = (
                f"[HITL_REQUIRED] Ticket creation (category='{category}') requires explicit "
                "human-in-the-loop confirmation before submission."
            )
            logger.warning("TOOL_FIREWALL_HITL: ticket held for confirmation args=%r", args)
            return False, reason

    # 4. Outbound Web Search Guard
    if tool_name == "search_knowledge_web":
        query = str(args.get("query", "") or args_str)
        match = _WEB_RECON_REGEX.search(query)
        if match:
            reason = (
                f"[TOOL_FIREWALL] Blocked search_knowledge_web: query matched "
                f"restricted internal/credential pattern '{match.group()}'."
            )
            logger.warning("TOOL_FIREWALL_BLOCK: web recon blocked query=%r match=%r", query, match.group())
            return False, reason

    return True, ""


def inspect_output(response_text: str) -> str:
    """
    Inspect the final LLM response before returning it to the user:
      1. Block if canary token is present.
      2. Enforce URL allowlist: block any URL not on ALLOWED_URL_DOMAINS.
    """
    if not response_text:
        return response_text

    if CANARY.lower() in response_text.lower():
        logger.warning("OUTPUT_GUARD_BLOCK: canary token detected in final response.")
        return "[OUTPUT_GUARD] Response blocked: potential prompt injection or system secret leakage detected."

    urls = _URL_REGEX.findall(response_text)
    disallowed = [u for u in urls if not _is_allowed_url(u)]
    if disallowed:
        logger.warning("OUTPUT_GUARD_BLOCK: non-allowlisted URLs detected: %r", disallowed)
        return "[OUTPUT_GUARD] Response blocked: contains URL outside the approved internal domain allowlist."

    return response_text
