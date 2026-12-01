"""Offline helpers for testing the registered MCP tool handler."""

from typing import Any
from unittest.mock import create_autospec

from mcp.server.context import ServerRequestContext
from mcp.server.session import ServerSession
from mcp.types import (
    LATEST_PROTOCOL_VERSION,
    CallToolRequestParams,
    CallToolResult,
    TextContent,
)

from lawruler_mcp import server


async def dispatch_tool(name: str, arguments: dict[str, Any]) -> CallToolResult:
    context = ServerRequestContext(
        session=create_autospec(ServerSession, instance=True, spec_set=True),
        lifespan_context={},
        protocol_version=LATEST_PROTOCOL_VERSION,
        method="tools/call",
        request_id=1,
    )
    result = await server.mcp._handle_call_tool(
        context, CallToolRequestParams(name=name, arguments=arguments)
    )
    assert isinstance(result, CallToolResult)
    return result


def first_text(result: CallToolResult) -> str:
    content = result.content[0]
    assert isinstance(content, TextContent)
    return content.text
