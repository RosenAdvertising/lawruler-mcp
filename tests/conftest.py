"""Exercise the real MCP server with a synthetic, in-memory LawRuler portal."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import requests
from mcp import Client
from mcp.types import TextContent


def pytest_configure(config):
    """Isolate credentials before collection imports the client and its settings."""
    from lawruler_mcp import credentials

    profile = TemporaryDirectory()
    config.add_cleanup(profile.cleanup)
    isolate = pytest.MonkeyPatch()
    config.add_cleanup(isolate.undo)
    for key in ("LAWRULER_API_KEY", "LAWRULER_BASE_URL"):
        isolate.delenv(key, raising=False)
    isolate.setenv("LAWRULER_MCP_USE_KEYRING", "0")
    isolate.setattr(credentials, "CONFIG_DIR", Path(profile.name))
    isolate.setattr(credentials, "ENV_FILE", Path(profile.name) / ".env")
    # Subprocesses use the same empty profile and refuse network access.
    support = Path(__file__).parent / "offline_support"
    isolate.setenv("PYTHONPATH", str(support), prepend=os.pathsep)
    isolate.setenv("LAWRULER_OFFLINE_CONFIG_DIR", profile.name)


@pytest.fixture
def gold_adapter(monkeypatch):
    from lawruler_mcp import client as api, server

    settings = {
        "LAWRULER_MCP_USE_KEYRING": "0",
        "LAWRULER_API_KEY": "synthetic-key",
        "LAWRULER_BASE_URL": "https://example.lawruler.com",
    }
    monkeypatch.setattr(api, "API_KEY", settings["LAWRULER_API_KEY"])
    monkeypatch.setattr(api, "BASE_URL", settings["LAWRULER_BASE_URL"])

    @asynccontextmanager
    async def connect(contract):
        mutations = []
        reads = []

        def post(session, url, *, data, **kwargs):
            if data.get("Operation") not in contract["READ_POST_ALLOWLIST"]:
                mutations.append(data.copy())
                raise AssertionError("Unexpected write during discovery or read")
            assert url == settings["LAWRULER_BASE_URL"] + "/api-legalcrmapp.aspx"
            assert data == {
                "Operation": "GetStatus",
                "Key": settings["LAWRULER_API_KEY"],
                "LeadID": "42",
                "ReturnJSON": "True",
            }
            reads.append(data["LeadID"])
            response = requests.Response()
            response.status_code = 200
            response._content = b'{"LeadID":42,"Status":"New Lead"}'
            return response

        with patch.object(requests.Session, "post", post):
            async with Client(server.mcp, cache=None) as client:

                async def error_probe(code, marker):
                    if code == "TIMEOUT":
                        failure = requests.Timeout(marker)
                    else:
                        failure = requests.Response()
                        failure.status_code = {
                            "AUTH_FAILED": 401,
                            "PERMISSION_DENIED": 403,
                            "NOT_FOUND": 404,
                            "VALIDATION_ERROR": 422,
                            "RATE_LIMITED": 429,
                            "UPSTREAM_ERROR": 500,
                            "UNSUPPORTED": 501,
                        }[code]
                        failure.headers["Retry-After"] = "90"
                        failure._content = (
                            '{"error":"validation_error","message":"' + marker + '"}'
                        ).encode()
                    with patch.object(requests.Session, "post", side_effect=[failure]):
                        result = await client.call_tool("get_lead", {"lead_id": 42})
                    assert result.is_error and len(result.content) == 1
                    assert isinstance(result.content[0], TextContent)
                    return result.content[0].text

                yield SimpleNamespace(
                    server=server.mcp,
                    client=client,
                    stdio_env=settings,
                    metadata={
                        tool.name: {"group": server.TOOL_GROUP}
                        for tool in await server.mcp.list_tools()
                    },
                    prompt_samples={
                        "new_intake_workflow": {
                            "full_name": "Example Caller",
                            "cell_phone": "555-0100",
                            "email": "caller@example.com",
                            "case_type": "Intake",
                            "lead_provider": "Website",
                        },
                        "intake_status_progression": {"lead_id": "42"},
                        "lead_triage_report": {},
                        "intake_call_wrapup": {"lead_id": "42"},
                    },
                    tool_samples={"get_lead": {"lead_id": 42}},
                    mutations=mutations,
                    error_probe=error_probe,
                )
                assert reads == ["42"]
                assert not mutations

    return connect
