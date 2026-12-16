"""Safe, anticipated errors exposed to MCP clients."""

from mcp.server.mcpserver.exceptions import ToolError


class LawRulerToolError(ToolError):
    """Only reviewed messages from known client failure paths."""


class MissingCredentialsError(LawRulerToolError):
    def __init__(self):
        super().__init__(
            "AUTH_FAILED: LawRuler credentials are missing. Run lawruler-mcp-setup "
            "or set LAWRULER_API_KEY and LAWRULER_BASE_URL, then restart the server."
        )


class AuthenticationError(LawRulerToolError):
    def __init__(self):
        super().__init__(
            "AUTH_FAILED: LawRuler rejected the API key. Run lawruler-mcp-setup and restart the server."
        )


class PermissionDeniedError(LawRulerToolError):
    def __init__(self):
        super().__init__(
            "PERMISSION_DENIED: LawRuler denied this action. Ask the portal administrator to check access."
        )


class TransportError(LawRulerToolError):
    def __init__(self, *, timed_out: bool):
        reason = (
            "TIMEOUT: LawRuler request timed out"
            if timed_out
            else "UPSTREAM_ERROR: Could not connect to LawRuler"
        )
        super().__init__(
            f"{reason} and the outcome is unknown. Check whether the action completed before retrying."
        )


class VendorHTTPError(LawRulerToolError):
    def __init__(self, status: int, reason: str):
        if status == 501:
            message = "UNSUPPORTED: LawRuler does not support this operation. Check the portal's available features."
        elif status in (400, 422) and reason in {"invalid_request", "validation_error"}:
            message = (
                f"VALIDATION_ERROR: LawRuler rejected the request (HTTP {status}, {reason}). "
                "Check the submitted fields against the portal configuration."
            )
        else:
            message = (
                f"UPSTREAM_ERROR: LawRuler request failed (HTTP {status}, {reason}). "
                "Check the record in the portal before retrying."
            )
        super().__init__(message)


class RateLimitError(LawRulerToolError):
    def __init__(self, retry_after: int, *, retries: int):
        noun = "retry" if retries == 1 else "retries"
        super().__init__(
            f"RATE_LIMITED: LawRuler rate limit reached after {retries} automatic {noun}. "
            f"Retry after {retry_after} seconds."
        )


class NotFoundError(LawRulerToolError):
    def __init__(self):
        super().__init__(
            "NOT_FOUND: LawRuler returned HTTP 404. Check the portal URL and the LeadID used with get_lead."
        )


class ArgumentError(LawRulerToolError):
    def __init__(self, argument: str, expected: str):
        super().__init__(
            f"VALIDATION_ERROR: Invalid argument '{argument}'. Supply {expected}."
        )
