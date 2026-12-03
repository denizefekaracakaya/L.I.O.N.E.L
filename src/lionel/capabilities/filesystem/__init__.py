"""The `filesystem` capability, read-only.  ADR-0003, ADR-0012.

TOOLS ARE READ-ONLY, BY ALLOWLIST
    The filesystem MCP server also offers write_file, edit_file, move_file and
    create_directory. `capabilities.registry.json` declares one `side_effect_default:
    "read"` for the whole capability, and `tool-spec.schema.json` says side effects are
    "declared, never inferred from the name" — so a write tool offered through this
    capability would reach the policy engine *classed as a read* and be allowed by the
    read rule. Only tools named in `READ_ONLY_FS_TOOLS` are offered. Exposing writes needs
    per-tool side-effect declarations in the registry first, which is a contract matter.
"""
from __future__ import annotations

from typing import Any, Mapping

from lionel.capabilities import CapabilityRegistry

__all__ = ["READ_ONLY_FS_TOOLS", "ToolBridge", "start"]

# Four, not every read tool the server has. Each ToolSpec costs prompt tokens on every
# round, and on a 4B model a longer menu measurably lowered how often the right tool was
# picked. `read_file` is the server's deprecated alias; `directory_tree` can return more
# text than the whole context window.
READ_ONLY_FS_TOOLS = ("read_text_file", "list_directory", "search_files", "get_file_info")


class ToolBridge:
    """Read-only tools of the `filesystem` capability, as ToolSpecs, dispatched through MCP."""

    capability = "filesystem"

    def __init__(self, client, mcp_tools: list[Mapping[str, Any]]) -> None:
        self._client = client
        self.specs: list[dict[str, Any]] = []
        for tool in mcp_tools:
            name = tool.get("name", "")
            if name not in READ_ONLY_FS_TOOLS:
                continue
            desc = (tool.get("description") or f"Filesystem operation {name}.").strip()
            self.specs.append({
                "name": f"{self.capability}.{name}",
                "description": desc[:1024].ljust(20),
                "input_schema": _portable_schema(tool.get("inputSchema") or {"type": "object"}),
                "side_effect": "read",
                "trust_required": "any",
                "idempotent": True,
            })

    def call(self, tool_name: str, arguments: Mapping[str, Any], *, utterance: str = "",
             turn_id: str = "") -> tuple[str, bool]:
        return self._client.call_tool(tool_name.split(".", 1)[1], arguments)


def _portable_schema(schema: Any, depth: int = 0) -> Any:
    """Cut an MCP inputSchema down to tool-spec.schema.json's ParameterSchema subset.

    MCP servers emit zod-generated JSON Schema (`$schema`, `anyOf`, `exclusiveMinimum`…);
    ToolSpec authors against the intersection every provider accepts."""
    if not isinstance(schema, Mapping):
        return {"type": "string"}
    keep = ("type", "properties", "required", "items", "enum", "description", "default",
            "minimum", "maximum", "minLength", "maxLength", "minItems", "maxItems",
            "pattern", "additionalProperties")
    out: dict[str, Any] = {}
    for key in keep:
        if key not in schema:
            continue
        value = schema[key]
        if key == "properties" and isinstance(value, Mapping):
            value = {k: _portable_schema(v, depth + 1) for k, v in value.items()}
        elif key == "items":
            value = _portable_schema(value, depth + 1)
        elif key == "additionalProperties" and not isinstance(value, bool):
            continue
        out[key] = value
    if "type" not in out:
        out["type"] = "string" if depth else "object"
    if isinstance(out["type"], list):
        out["type"] = next((t for t in out["type"] if t != "null"), "string")
    return out


def start(registry: CapabilityRegistry, supervisor, *, tier: str = "l0") -> ToolBridge | None:
    """Launch the registered MCP server under `supervisor`. None if the tier excludes it."""
    from lionel.capabilities.mcp_stdio import MCPStdioClient
    cap = registry.get("filesystem")
    if cap is None or not cap.available_at(tier):
        return None
    client = MCPStdioClient([cap.raw["command"], *cap.raw.get("args", [])], supervisor,
                            name="filesystem", timeout_s=90.0)
    client.initialize()
    return ToolBridge(client, client.list_tools())
