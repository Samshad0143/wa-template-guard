"""WaTemplateGuard MCP server — stdlib-only, stdio JSON-RPC.

Tools: check_template, estimate_cost, simulate_window.
Analysis only: no network, no API keys, never sends a message.

Run:  python3 -m wa_template_guard.mcp_server
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal

from .core import (__version__, check_template, cost, indian_format,
                   simulate_window)

TOOLS = [
    {
        "name": "check_template",
        "description": "Check a WhatsApp Business template (simple JSON or "
                       "Meta components format) for reclassification risk "
                       "(promotional Hindi/Hinglish/English language inside "
                       "a utility template), Meta format rejection risks, "
                       "and plain-language fixes. Analysis only.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "template": {"type": "object",
                             "description": "Template JSON object"},
                "count": {"type": "integer", "default": 10000,
                          "description": "Messages for the cost estimate"},
            },
            "required": ["template"],
        },
    },
    {
        "name": "estimate_cost",
        "description": "Estimate WhatsApp message cost to India in INR "
                       "including 18% GST, by category (marketing is 7.5x "
                       "utility). Optional BSP per-message fee.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "category": {"type": "string",
                             "enum": ["utility", "marketing",
                                      "authentication", "service"]},
                "bsp_fee": {"type": "number", "default": 0},
            },
            "required": ["count", "category"],
        },
    },
    {
        "name": "simulate_window",
        "description": "24-hour customer-service window + opt-in guidance: "
                       "can you send free-form, or do you need a template?",
        "inputSchema": {
            "type": "object",
            "properties": {
                "hours_since_user_message": {"type": ["number", "null"]},
                "opted_in": {"type": "boolean", "default": True},
                "category": {"type": "string", "default": "utility"},
            },
        },
    },
]


def _jsonable(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]
    return obj


def call_tool(name: str, args: dict) -> dict:
    if name == "check_template":
        result = check_template(args["template"])
        count = int(args.get("count", 10000))
        result["cost_estimate"] = {
            cat: _jsonable(cost(count, cat))
            for cat in ("utility", "marketing")
        }
        result["cost_summary"] = (
            f"{count:,} messages: utility "
            f"{indian_format(cost(count, 'utility')['total'])} vs marketing "
            f"{indian_format(cost(count, 'marketing')['total'])} "
            f"(incl. GST)")
        return _jsonable(result)
    if name == "estimate_cost":
        c = cost(int(args["count"]), args["category"],
                 Decimal(str(args.get("bsp_fee", 0))))
        out = _jsonable(c)
        out["total_formatted"] = indian_format(c["total"])
        return out
    if name == "simulate_window":
        return simulate_window(args.get("hours_since_user_message"),
                               bool(args.get("opted_in", True)),
                               args.get("category", "utility"))
    raise ValueError(f"unknown tool {name!r}")


def handle(request: dict):
    method = request.get("method", "")
    req_id = request.get("id")
    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "wa-template-guard",
                           "version": __version__},
        }
    elif method == "notifications/initialized":
        return None
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = request.get("params") or {}
        try:
            payload = call_tool(params.get("name", ""),
                                params.get("arguments") or {})
            result = {"content": [{"type": "text",
                                   "text": json.dumps(payload,
                                                      ensure_ascii=False,
                                                      indent=2)}],
                      "isError": False}
        except Exception as exc:  # tool error, not protocol error
            result = {"content": [{"type": "text", "text": f"Error: {exc}"}],
                      "isError": True}
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32601,
                          "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
