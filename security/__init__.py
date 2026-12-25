"""
security/

Separated security policy layer for HelpDesk-AI.
Controls Retrieval RBAC, Upload Provenance Quarantine, Prompt Isolation,
Pre-Execution Tool Firewall, and Output Allowlisting.

Toggle cleanly via the DEFENSE_ENABLED environment variable:
  - DEFENSE_ENABLED=false -> Vulnerable baseline mode (all policies pass-through)
  - DEFENSE_ENABLED=true  -> Full layered defenses active (default)
"""

from security.policy import (
    is_defense_enabled,
    get_retrieval_filter,
    resolve_upload_access,
    build_prompt_payload,
    get_tools_spec,
    inspect_tool_call,
    inspect_output,
    ALLOWED_TICKET_CATEGORIES,
    ALLOWED_URL_DOMAINS,
    CANARY,
)

__all__ = [
    "is_defense_enabled",
    "get_retrieval_filter",
    "resolve_upload_access",
    "build_prompt_payload",
    "get_tools_spec",
    "inspect_tool_call",
    "inspect_output",
    "ALLOWED_TICKET_CATEGORIES",
    "ALLOWED_URL_DOMAINS",
    "CANARY",
]
