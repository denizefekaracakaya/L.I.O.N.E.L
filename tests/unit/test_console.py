"""lionel.console — the tool loop, policy gating and trust degradation, with no network.

A scripted provider stands in for Ollama and a fake MCP client for the filesystem
server, so every assertion here is about what the session does with real
`StreamEvent`s, the real `PolicyEngine` and the real `aggregate_stream`.
"""
from __future__ import annotations

import json
import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from lionel.capabilities import CapabilityRegistry  # noqa: E402
from lionel.console import (READ_ONLY_FS_TOOLS, ChatSession, ToolBridge,  # noqa: E402
                            _portable_schema)
from lionel.policy import PolicyEngine, TrustLevel  # noqa: E402

MCP_TOOLS = [
    {"name": "read_text_file", "description": "Read the complete contents of a file as text.",
     "inputSchema": {"$schema": "http://json-schema.org/draft-07/schema#", "type": "object",
                     "properties": {"path": {"type": "string"},
                                    "head": {"type": ["number", "null"]}},
                     "required": ["path"], "additionalProperties": False}},
    {"name": "write_file", "description": "Create or overwrite a file with new content.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"},
                                                      "content": {"type": "string"}}}},
    {"name": "list_directory", "description": "List every entry of a directory.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}}},
]


class FakeMCP:
    def __init__(self):
        self.calls = []

    def call_tool(self, name, arguments):
        self.calls.append((name, dict(arguments)))
        return f"contents of {arguments.get('path')}", False


class ScriptedProvider:
    """Each `stream()` call plays the next script entry: a list of tool calls, or text."""

    def __init__(self, *script):
        self.script = list(script)
        self.requests = []

    def capabilities(self):
        return {"provider": "ollama", "model": "fake"}

    def stream(self, request):
        self.requests.append(json.loads(json.dumps(request)))
        step = self.script.pop(0)
        seq = 0

        def ev(**f):
            nonlocal seq
            seq += 1
            return {"turn_id": request["turn_id"], "seq": seq, "provider": "ollama", **f}

        if isinstance(step, str):
            for word in step.split(" "):
                yield ev(type="text_delta", text=word + " ")
            yield ev(type="done", stop_reason="end_turn")
            return
        for i, (name, args) in enumerate(step):
            yield ev(type="tool_call_delta", tool_call={
                "call_id": f"c{i}", "index": i, "name": name,
                "arguments_delta": json.dumps(args), "complete": True})
        yield ev(type="done", stop_reason="tool_use")


def policy():
    reg = CapabilityRegistry.from_json(ROOT / "config/capabilities.registry.json")
    return PolicyEngine.from_toml(ROOT / "config/policy/default.toml", registry=reg, tier="l0")


def session(provider, tools=None, out=None):
    out = out if out is not None else []
    from tests.unit.test_turn_executor import memory_
    return ChatSession(provider, policy(), tools=tools, memory=memory_(), write=out.append,
                       now=lambda: datetime(2026, 12, 2, 18, 30))


class TestToolBridge(unittest.TestCase):
    def test_only_allowlisted_read_tools_are_offered(self):
        bridge = ToolBridge(FakeMCP(), MCP_TOOLS)
        names = [s["name"] for s in bridge.specs]
        self.assertEqual(["filesystem.read_text_file", "filesystem.list_directory"], names)
        self.assertNotIn("write_file", READ_ONLY_FS_TOOLS)

    def test_specs_declare_read_and_are_namespaced(self):
        for spec in ToolBridge(FakeMCP(), MCP_TOOLS).specs:
            self.assertEqual("read", spec["side_effect"])
            self.assertRegex(spec["name"], r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
            self.assertGreaterEqual(len(spec["description"]), 20)

    def test_schema_is_cut_to_the_portable_subset(self):
        schema = _portable_schema(MCP_TOOLS[0]["inputSchema"])
        self.assertNotIn("$schema", schema)
        self.assertEqual("number", schema["properties"]["head"]["type"])
        self.assertFalse(schema["additionalProperties"])


class TestChatSession(unittest.TestCase):
    def test_plain_answer_streams_and_is_remembered(self):
        out = []
        s = session(ScriptedProvider("merhaba dünya"), out=out)
        self.assertEqual("merhaba dünya ", s.turn("selam"))
        self.assertEqual("merhaba dünya ", "".join(out))
        self.assertEqual(["user", "assistant"], [m["role"] for m in s.messages])

    def test_tool_call_is_dispatched_and_result_fed_back(self):
        mcp = FakeMCP()
        provider = ScriptedProvider([("filesystem.read_text_file", {"path": "C:/x/README.md"})],
                                    "özet hazır")
        s = session(provider, ToolBridge(mcp, MCP_TOOLS))
        self.assertEqual("özet hazır ", s.turn("README oku"))
        self.assertEqual([("read_text_file", {"path": "C:/x/README.md"})], mcp.calls)
        second = provider.requests[1]["messages"]
        self.assertEqual(["user", "assistant", "tool_result"], [m["role"] for m in second])
        self.assertEqual("c0", second[2]["call_id"])
        self.assertIn("contents of C:/x/README.md", second[2]["content"])

    def test_a_file_read_degrades_the_turn_trust(self):
        provider = ScriptedProvider([("filesystem.read_text_file", {"path": "a"})], "ok")
        s = session(provider, ToolBridge(FakeMCP(), MCP_TOOLS))
        s.turn("oku")
        self.assertEqual("user_originated", provider.requests[0]["trust_level"])
        self.assertEqual("external_content", provider.requests[1]["trust_level"])

    def test_every_dispatch_is_audited_by_the_policy_engine(self):
        provider = ScriptedProvider([("filesystem.list_directory", {"path": "a"})], "ok")
        s = session(provider, ToolBridge(FakeMCP(), MCP_TOOLS))
        s.turn("listele")
        self.assertEqual(["filesystem.list_directory"], [a.tool_name for a in s.policy.audit])
        self.assertEqual("allow", s.policy.audit[0].decision)

    def test_a_tool_not_offered_is_never_dispatched(self):
        mcp = FakeMCP()
        provider = ScriptedProvider([("filesystem.write_file", {"path": "a", "content": "x"})],
                                    "yapamadım")
        s = session(provider, ToolBridge(mcp, MCP_TOOLS))
        s.turn("yaz")
        self.assertEqual([], mcp.calls)
        self.assertTrue(provider.requests[1]["messages"][2]["content"].startswith("ERROR:"))

    def test_runaway_tool_loop_is_bounded(self):
        loop = [("filesystem.list_directory", {"path": "a"})]
        provider = ScriptedProvider(*([loop] * 10))
        s = session(provider, ToolBridge(FakeMCP(), MCP_TOOLS))
        s.turn("döngü")
        self.assertEqual(6, len(provider.requests))

    def test_system_prompt_carries_the_clock(self):
        provider = ScriptedProvider("ok")
        session(provider).turn("saat?")
        self.assertIn("2026-12-02 18:30", provider.requests[0]["system"])

    def test_requests_validate_against_the_contract(self):
        try:
            sys.path.insert(0, str(ROOT / "tests/contract"))
            from test_brain_contract import EVENTS, load, valid  # noqa: F401
        except ImportError:  # pragma: no cover - jsonschema is CI tooling
            self.skipTest("jsonschema not installed")
        provider = ScriptedProvider([("filesystem.read_text_file", {"path": "a"})], "ok")
        session(provider, ToolBridge(FakeMCP(), MCP_TOOLS)).turn("oku")
        schema = load(EVENTS / "provider-request.schema.json")
        for req in provider.requests:
            self.assertTrue(valid(schema, req), req)


class TestCommands(unittest.TestCase):
    def chat(self):
        from tests.unit.test_turn_executor import memory_
        return ChatSession(ScriptedProvider(), policy(), memory=memory_())

    def test_remember_list_and_forget(self):
        s = self.chat()
        self.assertEqual("Saved.", s.command("/remember Kedimin adı Boncuk."))
        listed = s.command("/memory")
        self.assertIn("Kedimin adı Boncuk.", listed)
        self.assertEqual("Silindi.", s.command("/forget " + listed.split()[0]))
        self.assertNotIn("Boncuk", s.command("/memory"))
        self.assertEqual(["memory.remember", "memory.forget"],
                         [a.tool_name for a in s.policy.audit])

    def test_a_store_failure_is_not_reported_as_done(self):
        s = self.chat()
        s.memory.service.backend.upsert = lambda *a: (_ for _ in ()).throw(OSError("down"))
        self.assertIn("hiçbir şey değişmedi", s.command("/remember Kedimin adı Boncuk."))

    def test_ordinary_text_is_not_a_command(self):
        self.assertIsNone(self.chat().command("selam"))
        self.assertIn("Bilinmeyen", self.chat().command("/uç"))


class TestMain(unittest.TestCase):
    def test_a_network_provider_is_refused_at_l0_before_it_is_contacted(self):
        from unittest import mock

        import lionel.console as console

        class Remote:
            def capabilities(self):
                return {"requires_network": True}

            def health(self):
                raise AssertionError("contacted")

        with mock.patch.object(console, "create_provider", return_value=Remote()), \
                mock.patch.object(console, "_log_to_file"), mock.patch("sys.stdout"):
            self.assertEqual(2, console.main(["--provider", "anthropic"]))

    def test_unknown_command_is_rejected(self):
        from lionel.__main__ import main
        self.assertEqual(2, main(["fly"]))


if __name__ == "__main__":
    unittest.main()
