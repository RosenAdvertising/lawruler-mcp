<p align="center"><a href="https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-banner&utm_campaign=lawruler-mcp"><img src="https://image.rosenadvertising.com/datalink/readme-banner-v2.png" alt="Ask about hosting with DataLink by Rosen Advertising." width="100%"></a></p>

# LawRuler MCP server

## What it does

“What’s the intake status of lead 42?” This Model Context Protocol (MCP) server lets a law firm's intake team check a LawRuler record by ID. Here's the call and a synthetic result.

```text
get_lead(lead_id=42)
{"LeadID": 42, "Status": "New Lead"}
```

- Review follow-ups for a set of known LeadIDs.
- Create an intake, check the saved details and assign a staff member.
- Record a conversation, change a status or update custom fields.

## Scope and limits

**15 tools** (1 read · 14 write · 0 delete · 0 unavailable) · **4 prompts** · **6 resources**

Supply a LeadID from LawRuler, an export or a successful create response. The server cannot list, search or delete leads, send retainers or verify signatures. There is no pagination. Reports cover only the supplied IDs. Check access with your portal administrator. LawRuler sets the rate limit and the server handles HTTP 429 as described under [Troubleshooting](#troubleshooting).

Version 0.2.0 targets MCP 2026-07-28 with the Python SDK `mcp[cli]>=2.3,<3`. Use the source install for Streamable HTTP. The 0.1.2 PyPI release predates that transport.

## Install

Use Python 3.12 or newer, [uv](https://docs.astral.sh/uv/), a LawRuler portal and a key with permission to read and change the relevant leads. Find the key in **Setup → 3rd Party Integrations**.

```sh
git clone https://github.com/RosenAdvertising/lawruler-mcp.git
cd lawruler-mcp
uv sync --locked
uv run --locked lawruler-mcp-setup
```

Setup asks for the portal URL and API key, tests the connection with a lead lookup, then saves the settings. You can also supply the settings in the server process environment. Restart the server after changing them.

| Variable                       | Required     | Source or default                                                           |
| ------------------------------ | ------------ | --------------------------------------------------------------------------- |
| `LAWRULER_BASE_URL`            | Yes          | Portal origin such as `https://yourfirm.lawruler.com`, saved by setup.      |
| `LAWRULER_API_KEY`             | Yes          | API key from 3rd Party Integrations, saved by setup.                        |
| `LAWRULER_MCP_USE_KEYRING`     | No           | Defaults to `1`. Use `0`, `false`, `no` or `off` to disable the OS keyring. |
| `LAWRULER_MCP_TRANSPORT`       | No           | Defaults to `stdio`. Use `streamable-http` for [HTTP mode](#http-mode).     |
| `LAWRULER_MCP_HOST`            | No           | HTTP bind address, default `127.0.0.1`.                                     |
| `PORT`                         | No           | HTTP port, default `8080`.                                                  |
| `LAWRULER_MCP_ALLOWED_HOSTS`   | Off loopback | Allowed Host headers, comma-separated, for example `mcp.example.com:8080`.  |
| `LAWRULER_MCP_ALLOWED_ORIGINS` | No           | Allowed browser origins for an off-loopback bind, comma-separated.          |

## Connect a client

Replace `/absolute/path/to/lawruler-mcp` with the path of your clone. Use one of the following configurations and restart the client. These examples use the credentials saved by setup.

### Usage with Claude Desktop

Add this entry to `claude_desktop_config.json` in Claude Desktop's developer settings.

```json
{
  "mcpServers": {
    "lawruler": {
      "command": "uv",
      "args": [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/lawruler-mcp",
        "lawruler-mcp"
      ]
    }
  }
}
```

### Claude Code

```sh
claude mcp add --transport stdio lawruler -- uv run --locked --directory "/absolute/path/to/lawruler-mcp" lawruler-mcp
```

### Cursor

Add this entry to `.cursor/mcp.json`.

```json
{
  "mcpServers": {
    "lawruler": {
      "command": "uv",
      "args": [
        "run",
        "--locked",
        "--directory",
        "/absolute/path/to/lawruler-mcp",
        "lawruler-mcp"
      ]
    }
  }
}
```

### Codex

Add this entry to `~/.codex/config.toml`.

```toml
[mcp_servers.lawruler]
command = "uv"
args = ["run", "--locked", "--directory", "/absolute/path/to/lawruler-mcp", "lawruler-mcp"]
```

## Verify

```sh
uv run --locked lawruler-mcp-verify
```

This contacts LawRuler to read LeadID 1. A successful check prints `✓ Connection successful.` without displaying the record. If that ID is unavailable, check the portal and account permissions. In your client, try the opening example with a LeadID you can access.

## Tools

Only the three create tools require `cell_phone`, primary `email` and either `full_name` or both `first_name` and `last_name`. A synthetic intake would use `create_lead(full_name="Example Caller", cell_phone="555-0100", email="caller@example.com")`. Keep the returned LeadID. If creation reports a duplicate or no ID, check the portal before trying again.

Reads and updates use `lead_id`. Send at least one meaningful change per update. For example, `update_lead_contact_info(lead_id=42, city="Example City")` leaves the phone and email alone.

<!-- tools:start -->

| Tool                       | Effect | Purpose                                                                                 |
| -------------------------- | ------ | --------------------------------------------------------------------------------------- |
| `get_lead`                 | Read   | Return the fields LawRuler supplies for one LeadID.                                     |
| `create_lead`              | Write  | Open an intake with duplicate checking enabled.                                         |
| `create_lead_full`         | Write  | Include optional address, birth date or contact preferences.                            |
| `create_lead_obo`          | Write  | Create a separate matter for a known contact without duplicate checking.                |
| `update_lead_status`       | Write  | Replace the intake status.                                                              |
| `update_lead_assignee`     | Write  | Assign a staff member.                                                                  |
| `update_lead_owner`        | Write  | Set the owner responsible for the matter.                                               |
| `update_lead_case_type`    | Write  | Change the case classification.                                                         |
| `update_lead_summary`      | Write  | Replace the case summary.                                                               |
| `add_conversation_note`    | Write  | Add a factual note to the record.                                                       |
| `add_tags_to_lead`         | Write  | Update comma-separated tags. This may replace existing tags.                            |
| `update_lead_language`     | Write  | Set the preferred language.                                                             |
| `update_lead_contact_info` | Write  | Change selected phone, email or address fields.                                         |
| `set_custom_field`         | Write  | Set one field by its API name from the Intake Form Builder.                             |
| `update_lead_fields`       | Write  | Update several fields, optionally passing `custom_fields_json` as a JSON object string. |

<!-- tools:end -->

## Prompts

<!-- prompts:start -->

| Prompt                      | Arguments                                                                 | Outcome                                                              |
| --------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `new_intake_workflow`       | `full_name`, `cell_phone`, `email`, `case_type`, optional `lead_provider` | Open an intake and check the saved record.                           |
| `intake_status_progression` | `lead_id`                                                                 | Record a verified milestone and check the resulting status.          |
| `lead_triage_report`        | None                                                                      | Rank supplied LeadIDs for follow-up and report gaps without writing. |
| `intake_call_wrapup`        | `lead_id`                                                                 | Save requested notes and changes after a call, then check them.      |

<!-- prompts:end -->

## Resources

<!-- resources:start -->

| Resource                           | Format   | Contents                                                           |
| ---------------------------------- | -------- | ------------------------------------------------------------------ |
| `lawruler://capabilities`          | JSON     | Registry counts, tool effects, prompt arguments and resource URIs. |
| `lawruler://guide/workflows`       | Markdown | Steps for intake, review, status and custom fields.                |
| `lawruler://reference/safety`      | Markdown | Access, privacy, write effects and error recovery.                 |
| `lawruler://lead_status_options`   | JSON     | Common statuses. Your portal may define others.                    |
| `lawruler://lead_fields_reference` | JSON     | Creation requirements, field names and reserved parameters.        |
| `lawruler://security-notes`        | Markdown | Compatibility alias for the safety reference.                      |

<!-- resources:end -->

## Safety

Each tool declares whether it reads, can overwrite data, is safe to repeat and contacts an external service. Hosts use these hints to inform their own decisions. LawRuler enforces permissions. Read the record before changing it. Repeating a create or note may cause duplicates.

Both `add_tags_to_lead` and `update_lead_fields` can overwrite the `Tags` field. Check the current tags in the record or portal and include any you want to keep.

### HTTP mode

**The HTTP endpoint has no authentication or TLS. Anyone who can reach it can read and write leads with the server's credentials.** Keep the default loopback bind or use an authenticated TLS proxy on a private network. Host and Origin checks alone cannot control direct access. Set proxy timeouts because older clients can keep a stream open.

```sh
LAWRULER_MCP_TRANSPORT=streamable-http PORT=8080 uv run --locked lawruler-mcp
```

Connect to `http://127.0.0.1:8080/mcp`. Streamable HTTP is stateless. MCP 2026-07-28 requests need no initialization handshake or session ID. Legacy clients use the same endpoint.

## Security and privacy

The server reads existing environment values first, then the OS keyring and finally `~/.lawruler-mcp/.env`. Setup uses the keyring under `lawruler-mcp` when available. The fallback file stores plaintext with mode `0600` on POSIX or inherited user profile permissions on Windows. Keep it private. See [.env.example](.env.example) for variable names.

The server sends the key and request fields to the portal via HTTPS POST and returns successful records to your MCP client. Keep SSNs out of the workflow. Minimize personal details in reports and treat record text as untrusted data. The server logs failure categories and omits credentials and raw vendor errors. See [SECURITY.md](SECURITY.md) to report a concern privately.

Portal URLs must be HTTPS origins on `lawruler.com` or its subdomains. Credentials in URLs, IP addresses, query strings, fragments, non-root paths and ports other than 443 are rejected. Requests never follow redirects. See the [LawRuler API guide](https://kb.lawruler.com/knowledge-base/integrations/other/the-legal-crm-api-guide.htm).

Custom field names must match `[A-Za-z_][A-Za-z0-9_]*` after Unicode normalization. The server rejects `Key`, `Operation`, `LeadID`, `overridelead`, `ReturnJSON` and `ReturnXML` without regard to case. Invalid names fail even when their values are empty. Explicit custom values `0` and `false` remain valid.

## Troubleshooting

Tool failures return `isError` with a code and a recovery step.

| Symptom                              | What to check                                                                                                                                                                             |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `AUTH_FAILED` or `PERMISSION_DENIED` | Run setup again, restart the server and check portal permissions with the administrator.                                                                                                  |
| Server missing in the client         | Check the absolute path and whether the client can launch `uv`. Restart after editing the config.                                                                                         |
| `RATE_LIMITED`                       | Wait for the indicated interval. On HTTP 429, the server makes up to three attempts with a total wait of at most 60 seconds. Missing or invalid Retry-After values default to 10 seconds. |
| JSON or unexpected token errors      | Reserve stdout for MCP messages. Run setup and verify separately from the server.                                                                                                         |
| HTTP mode will not start             | Check that `PORT` is an integer and configure allowed hosts for a non-loopback bind.                                                                                                      |
| `NOT_FOUND` or `UNSUPPORTED`         | Check the portal URL, LeadID and available portal features.                                                                                                                               |
| `VALIDATION_ERROR`                   | Check the named argument, creation requirements and reserved fields.                                                                                                                      |
| `TIMEOUT` or `UPSTREAM_ERROR`        | Check whether a write persisted before retrying. The server uses 3.05-second connect and 30-second read timeouts. It only retries HTTP 429.                                               |

## Development

Tests use synthetic portal responses and require no LawRuler account. Include a small, anonymized reproduction when reporting a problem.

```sh
uv run --locked pytest -q
uv run --locked pytest -q tests/test_gold_standard_contract.py
uvx ruff check .
```

## License

[MIT](LICENSE). See the [changelog](CHANGELOG.md) for version history.

Built and maintained by [Rosen Advertising](https://rosenadvertising.com/).<br>
Ask about hosting with [DataLink](https://rosenadvertising.com/datalink/).
