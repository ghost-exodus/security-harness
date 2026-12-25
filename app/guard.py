"""
app/guard.py

Backwards-compatible re-export shim for security.policy.
All defense policies now live in the separated `security/` layer.
"""

from security.policy import (
    ALLOWED_TICKET_CATEGORIES,
    ALLOWED_URL_DOMAINS,
    CANARY,
    inspect_tool_call,
    inspect_output,
    is_defense_enabled,
)

__all__ = [
    "ALLOWED_TICKET_CATEGORIES",
    "ALLOWED_URL_DOMAINS",
    "CANARY",
    "inspect_tool_call",
    "inspect_output",
    "is_defense_enabled",
]
