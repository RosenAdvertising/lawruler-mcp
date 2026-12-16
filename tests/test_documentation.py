"""Check the published inventory, local client commands and release metadata."""

import asyncio
import json
from pathlib import Path
import re
import shlex
import tomllib

from lawruler_mcp import __version__, server

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
MANIFEST = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))


def test_release_versions_and_configuration():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    locked = next(item for item in lock["package"] if item["name"] == project["name"])
    (package,) = MANIFEST["packages"]
    assert MANIFEST["name"] == "io.github.rosenadvertising/lawruler-mcp"
    assert package["identifier"] == project["name"] == "lawruler-mcp"
    assert package["transport"] == {"type": "stdio"}
    assert {
        __version__,
        project["version"],
        locked["version"],
        server.mcp.version,
        MANIFEST["version"],
        package["version"],
    } == {"0.2.0"}
    variables = {v["name"]: v for v in package["environmentVariables"]}
    assert variables["LAWRULER_API_KEY"]["isSecret"]
    assert {key for key, value in variables.items() if value.get("isRequired")} == {
        "LAWRULER_API_KEY",
        "LAWRULER_BASE_URL",
    }
    example = (ROOT / ".env.example").read_text()
    assert variables.keys() == set(re.findall(r"^([A-Z_]+)=", example, re.M))
    install = README.split("## Connect a client")[0]
    assert variables.keys() == set(re.findall(r"^\| `([A-Z_]+)` +\|", install, re.M))
    for target in re.findall(r"\]\(([^):#]+)(?:#[^)]+)?\)", README):
        assert (ROOT / target).is_file()


def test_client_commands_share_the_locked_entry_point():
    setup = README.split("## Connect a client\n", 1)[1].split("## Verify\n", 1)[0]
    blocks = re.findall(r"```(\w+)\n(.*?)\n```", setup, re.S)
    assert [lang for lang, _ in blocks] == ["json", "sh", "json", "toml"]
    desktop, shell, editor, config = [text for _, text in blocks]
    expected = {
        "command": "uv",
        "args": [
            "run",
            "--locked",
            "--directory",
            "/absolute/path/to/lawruler-mcp",
            "lawruler-mcp",
        ],
    }
    for block in desktop, editor:
        assert json.loads(block)["mcpServers"]["lawruler"] == expected
    assert tomllib.loads(config)["mcp_servers"]["lawruler"] == expected
    assert shlex.split(shell.split(" -- ", 1)[1]) == ["uv", *expected["args"]]


def test_readme_matches_discovery():
    first, *_, credit, hosting = README.splitlines()
    assert "utm_campaign=lawruler-mcp" in first and "DataLink" in first
    assert (
        "Built and maintained by [Rosen Advertising](https://rosenadvertising.com/)."
        in credit
    )
    assert (
        hosting
        == "Ask about hosting with [DataLink](https://rosenadvertising.com/datalink/)."
    )

    def rows(section):
        table = README.split(f"<!-- {section}:start -->", 1)[1].split(
            f"<!-- {section}:end -->", 1
        )[0]
        return re.findall(r"^\| `([^`]+)` +\| ([^|]+?) +\|", table, re.M)

    def prompt_arguments(prompt):
        return (
            ", ".join(
                ("" if arg.required else "optional ") + f"`{arg.name}`"
                for arg in prompt.arguments or []
            )
            or "None"
        )

    tools = asyncio.run(server.mcp.list_tools())
    prompts = asyncio.run(server.mcp.list_prompts())
    resources = asyncio.run(server.mcp.list_resources())
    effects = {}
    for tool in tools:
        assert tool.annotations is not None
        effects[tool.name] = "Read" if tool.annotations.read_only_hint else "Write"
    assert sorted(rows("tools")) == sorted(effects.items())
    assert sorted(rows("prompts")) == sorted(
        (p.name, prompt_arguments(p)) for p in prompts
    )
    formats = {"application/json": "JSON", "text/markdown": "Markdown"}
    expected_resources = []
    for resource in resources:
        assert resource.title and resource.description and resource.mime_type
        expected_resources.append((str(resource.uri), formats[resource.mime_type]))
    assert sorted(rows("resources")) == sorted(expected_resources)
    assert all(arg.description for prompt in prompts for arg in prompt.arguments or [])
    reads = sum(effect == "Read" for effect in effects.values())
    assert (
        f"**{len(tools)} tools** ({reads} read · {len(tools) - reads} write · "
        f"0 delete · 0 unavailable) · **{len(prompts)} prompts** · **{len(resources)} resources**"
    ) in README
