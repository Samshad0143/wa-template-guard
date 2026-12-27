# Install

Python 3.9+ standard library only. No dependencies, no network, no API
keys, no account.

## CLI (30 seconds)

```bash
git clone https://github.com/Samshad0143/wa-template-guard.git wa-template-guard
cd wa-template-guard
python3 -m wa_template_guard check samples/13_hinglish_jaldi.json --count 50000
```

Optional: `pip install -e .` gives you the `wa-template-guard` command.

## Agent skill (all coding agents)

The skill follows the Agent Skills standard and works with Claude Code,
Codex, Cursor, Gemini CLI and OpenCode:

```bash
python3 scripts/install.py --agent claude --target /path/to/project
python3 scripts/install.py --agent codex --scope personal
python3 scripts/install.py --agent opencode --target . --dry-run
```

Install locations follow each vendor's official documentation (checked
Dec 2026): Claude `.claude/skills/`, Codex `.agents/skills/`, Cursor
`.cursor/skills/`, Gemini CLI `.gemini/skills/`, OpenCode
`.opencode/skills/` (personal: `~/.config/opencode/skills/`). Start a
fresh agent session after installing, then ask it to check a template.

## MCP server

Stdlib-only stdio MCP server with `check_template`, `estimate_cost`,
`simulate_window`:

```bash
python3 -m wa_template_guard.mcp_server
```

Point your MCP client at that command with the repo as working
directory, e.g.:

```json
{"mcpServers": {"wa-template-guard": {
  "command": "python3",
  "args": ["-m", "wa_template_guard.mcp_server"],
  "cwd": "/path/to/wa-template-guard"}}}
```
