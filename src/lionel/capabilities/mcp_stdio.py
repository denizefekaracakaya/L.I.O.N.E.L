"""A stdio MCP client for capabilities with `transport: "stdio"`.  ADR-0003, ADR-0014.

The runtime twin of `scripts/_preflight_table.py`'s `MCPClient`, with the two lessons that
one paid for kept intact:

  * stdin stays open until the reply arrives — a closed pipe reads as a hangup, and the
    server tears the session down before writing a byte (§9.13);
  * replies are matched by JSON-RPC id on a reader thread with a timeout — servers
    interleave notifications and log lines, and Windows cannot `select()` on a pipe.

What differs: the child is spawned through `ProcessSupervisor`, so it lives in the
kill-on-close Job Object (ADR-0014) and cannot outlive the session that started it. The
preflight runs for seconds and can afford a bare `Popen`; a session cannot.

Argv only, never a shell (ADR-0011). `npx` on Windows is `npx.cmd`, which `CreateProcess`
will not find from the bare name, so `shutil.which` resolves it first.
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import time
from typing import Any, Mapping

from lionel.platform.process_supervisor import ProcessSupervisor

__all__ = ["MCPStdioClient", "MCPError"]

PROTOCOL_VERSION = "2024-11-05"


class MCPError(RuntimeError):
    """The server could not be started, did not answer in time, or answered with an
    error object."""


class MCPStdioClient:
    def __init__(self, argv: list[str], supervisor: ProcessSupervisor, *,
                 env: Mapping[str, str] | None = None, timeout_s: float = 60.0,
                 name: str = "mcp") -> None:
        resolved = shutil.which(argv[0])
        if resolved is None:
            raise MCPError(f"{argv[0]!r} is not on PATH — cannot start capability {name!r}")
        self.timeout_s = timeout_s
        self._child = supervisor.spawn(
            [resolved, *argv[1:]], name=name,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", bufsize=1, env={**os.environ, **(env or {})})
        self._q: "queue.Queue[str | None]" = queue.Queue()
        self._lock = threading.Lock()
        self._next_id = 0
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self) -> None:
        for line in self._child.popen.stdout:  # type: ignore[union-attr]
            self._q.put(line)
        self._q.put(None)

    # -- JSON-RPC --------------------------------------------------------------------------
    def _send(self, message: Mapping[str, Any]) -> None:
        stdin = self._child.popen.stdin
        assert stdin is not None
        stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        stdin.flush()

    def request(self, method: str, params: Mapping[str, Any] | None = None) -> dict:
        with self._lock:
            self._next_id += 1
            rid = self._next_id
            self._send({"jsonrpc": "2.0", "id": rid, "method": method,
                        "params": dict(params or {})})
            deadline = time.monotonic() + self.timeout_s
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise MCPError(f"{method}: no reply within {self.timeout_s:.0f}s")
                try:
                    line = self._q.get(timeout=remaining)
                except queue.Empty:
                    continue
                if line is None:
                    raise MCPError(f"{method}: server exited before replying")
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    doc = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if doc.get("id") != rid:
                    continue
                if "error" in doc:
                    raise MCPError(f"{method}: {doc['error'].get('message', doc['error'])}")
                return doc.get("result") or {}

    def initialize(self) -> dict:
        result = self.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "lionel", "version": "0.1.0"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    def list_tools(self) -> list[dict]:
        return list(self.request("tools/list").get("tools", []))

    def call_tool(self, name: str, arguments: Mapping[str, Any]) -> tuple[str, bool]:
        """Returns `(text, is_error)`. A tool-level failure (`isError: true`) is data for
        the model, not an exception — "path outside allowed directories" is an answer."""
        result = self.request("tools/call", {"name": name, "arguments": dict(arguments)})
        parts = [c.get("text", "") for c in result.get("content", [])
                 if isinstance(c, dict) and c.get("type") == "text"]
        return "\n".join(p for p in parts if p), bool(result.get("isError"))
