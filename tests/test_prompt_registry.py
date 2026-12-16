"""Public workflow, documentation and LawRuler-specific MCP checks."""

import asyncio
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest
from mcp import Client
from mcp.types import TextContent

from lawruler_mcp import client as api, server


README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")


def test_intake_uses_registered_name_and_contact_fields():
    sample = {
        "full_name": "Example Caller",
        "cell_phone": "555-0100",
        "email": "caller@example.com",
        "case_type": "Intake",
    }
    text = server.new_intake_workflow(**sample)
    payload = json.loads(
        next(line for line in text.splitlines() if line.startswith("{"))
    )
    assert payload == {**sample, "lead_provider": ""}
    for surface in (text, server.workflows_resource(), README):
        call = re.search(r"\bcreate_lead\(([^)]+)\)", surface)
        assert call
        keywords = set(re.findall(r"(\w+)=", call[1]))
        assert {"full_name", "cell_phone", "email"} <= keywords
        assert "name" not in keywords
    assert "duplicate" in text and "create_lead_obo" in text
    assert "get_lead(lead_id=<returned ID>)" in text


def test_public_guidance_preserves_ssn_warning_and_create_only_requirements():
    safety = server.safety_resource()
    assert server.security_notes_resource() == safety
    assert "Never echo SSN back in any output, log, or chat message" in safety
    assert "create_lead_with_custom_fields" not in safety
    assert "set_custom_field" in safety and "tool error" in " ".join(safety.split())
    fields = json.loads(server.lead_fields_reference_resource())
    assert fields["required_for_create"] == ["cell_phone", "email"]
    assert "required_for_most_operations" not in fields
    for tool in asyncio.run(server.mcp.list_tools()):
        assert "ssn" not in tool.input_schema["properties"]
    assert server.mcp.instructions is not None
    assert "Only creation requires" in server.mcp.instructions


def test_triage_is_limited_to_the_supplied_ids():
    text = server.lead_triage_report()
    assert "distinct supplied IDs" in text
    assert "partial" in text and "unknown" in text
    assert "Do not write changes" in text
    assert re.findall(r"\b(\w+_\w+)\(", text) == ["get_lead"]


@pytest.fixture
def portal(monkeypatch):
    monkeypatch.setattr(api, "API_KEY", "synthetic-key")
    monkeypatch.setattr(api, "BASE_URL", "https://example.lawruler.com")
    vendor = api.LawRulerClient()
    vendor.session.post = Mock(
        return_value=Mock(
            status_code=200, headers={}, text='{"LeadID":42,"Status":"New Lead"}'
        )
    )
    monkeypatch.setattr(server, "_c", lambda: vendor)
    return vendor.session.post


def test_reserved_field_returns_tool_error_before_post(portal, caplog):
    async def call():
        async with Client(server.mcp, cache=None) as client:
            return await client.call_tool(
                "set_custom_field",
                {"lead_id": 42, "field_name": "oPeRaTiOn", "value": "private-marker"},
            )

    result = asyncio.run(call())
    assert result.is_error and len(result.content) == 1
    assert isinstance(result.content[0], TextContent)
    assert result.content[0].text == (
        "VALIDATION_ERROR: Invalid argument 'field_name'. "
        "Supply a non-reserved LawRuler custom field name."
    )
    assert "private-marker" not in caplog.text
    portal.assert_not_called()


def test_readme_read_and_intake_examples_replay_against_portal(portal):
    match = re.search(r"get_lead\(lead_id=(\d+)\)\n(\{.*?\})", README)
    assert match and len(README[: match.end()].split()) <= 150
    lead_id = int(match[1])
    expected = json.loads(match[2])

    async def replay():
        async with Client(server.mcp, cache=None) as client:
            result = await client.call_tool("get_lead", {"lead_id": lead_id})
            assert not result.is_error
            assert isinstance(result.content[0], TextContent)
            assert json.loads(result.content[0].text) == expected
            assert portal.call_args.kwargs["data"]["Operation"] == "GetStatus"
            assert portal.call_args.kwargs["data"]["LeadID"] == str(lead_id)
            create = re.search(r"create_lead\(([^)]+)\)", README)
            assert create is not None
            args = dict(re.findall(r'(\w+)="([^"]+)"', create[1]))
            created = await client.call_tool("create_lead", args)
            assert not created.is_error
            assert portal.call_args.kwargs["data"] == {
                "FullName": args["full_name"],
                "CellPhone": args["cell_phone"],
                "Email1": args["email"],
                "ReturnJSON": "True",
                "Key": "synthetic-key",
            }

    asyncio.run(replay())
    assert portal.call_count == 2
