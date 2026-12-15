"""Offline checks of the MCP decorators and served text, without importing the client."""

import ast
import re
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "lawruler_mcp" / "server.py"
MODULE = ast.parse(SERVER.read_text(encoding="utf-8"))


def registered(kind):
    functions = {}
    for fn in MODULE.body:
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in fn.decorator_list:
            if not isinstance(dec, ast.Call) or ast.unparse(dec.func) != f"mcp.{kind}":
                continue
            options = {kw.arg: kw.value for kw in dec.keywords}
            name = fn.name
            if kind == "resource":
                name = ast.literal_eval(dec.args[0])
            elif "name" in options:
                name = ast.literal_eval(options["name"])
            functions[name] = fn
    return functions


def served_text(fn):
    """Include docstrings and literal parts of formatted prompts, excluding decorators."""
    return "\n".join(
        node.value
        for statement in fn.body
        for node in ast.walk(statement)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    )


TOOLS = registered("tool")
SURFACES = {**registered("prompt"), **registered("resource")}
INSTRUCTIONS = next(
    ast.literal_eval(node.value)
    for node in ast.walk(MODULE)
    if isinstance(node, ast.keyword) and node.arg == "instructions"
)


def parameters(tool):
    args = TOOLS[tool].args
    return {arg.arg for arg in args.args + args.kwonlyargs}


class PromptRegistryTests(unittest.TestCase):
    def test_every_prompt_and_resource_references_registered_tools(self):
        expected = {
            "new_intake_workflow": {
                "create_lead",
                "update_lead_summary",
                "update_lead_assignee",
                "get_lead",
            },
            "intake_status_progression": {
                "get_lead",
                "update_lead_status",
                "add_conversation_note",
            },
            "lead_triage_report": {"get_lead"},
            "lawruler://lead_status_options": {"get_lead"},
            "lawruler://lead_fields_reference": {"create_lead_full"},
            "lawruler://security-notes": {
                "create_lead",
                "create_lead_full",
                "create_lead_obo",
                "set_custom_field",
                "update_lead_fields",
            },
        }
        self.assertEqual(SURFACES.keys(), expected.keys())
        fields = {field for tool in TOOLS for field in parameters(tool)}
        for name, fn in SURFACES.items():
            with self.subTest(name=name):
                text = served_text(fn)
                # This method is explicitly documented as client-only.
                text = text.replace("`create_lead_with_custom_fields` (client layer)", "")
                keys = {
                    key.value
                    for node in ast.walk(fn) if isinstance(node, ast.Dict)
                    for key in node.keys if isinstance(key, ast.Constant)
                }
                refs = set(re.findall(r"\b[a-z]\w*_\w+\b", text)) - fields - keys
                self.assertEqual(refs, expected[name])
                self.assertLessEqual(refs, TOOLS.keys())
                self.assertNotIn("wt/secfix", text)
                self.assertNotIn("Telegram", text)
        self.assertIn("field_name", parameters("set_custom_field"))
        self.assertIn("custom_fields_json", parameters("update_lead_fields"))
        self.assertLessEqual({"lead_id", "status"}, parameters("update_lead_status"))

    def test_intake_uses_registered_name_and_contact_fields(self):
        text = served_text(SURFACES["new_intake_workflow"])
        self.assertIn("Call create_lead with ", text)
        step = text.split("Call create_lead with ", 1)[1].split(".", 1)[0]
        fields = set(re.findall(r"\b\w+\b", step)) - {"and"}
        self.assertLessEqual({"full_name", "cell_phone", "email", "case_type"}, fields)
        self.assertNotIn("name", fields)
        self.assertLessEqual(fields | {"status"}, parameters("create_lead"))
        self.assertIn("contact name for full_name", text)
        self.assertIn("phone number for cell_phone", text)

    def test_public_guidance_preserves_ssn_warning(self):
        notes = served_text(SURFACES["lawruler://security-notes"])
        self.assertIn("Never echo SSN back in any output, log, or chat message", notes)
        self.assertIn("Mitigations in place", notes)
        for tool in ("create_lead", "create_lead_full", "create_lead_obo"):
            self.assertNotIn("ssn", parameters(tool))
        self.assertNotIn("wt/secfix", INSTRUCTIONS)
        self.assertNotIn("Telegram", INSTRUCTIONS)
