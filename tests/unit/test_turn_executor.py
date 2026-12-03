"""TurnExecutor, ContextAssembler and ToolRouter as one turn.  ADR-0008, ADR-0009, ADR-0012.

No model, no network, no Qdrant: a scripted provider emits real `StreamEvent`s and the real
policy engine, aggregator and memory service run behind it.
"""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from lionel.brain.accounting import BrainQuotaConfig, QuotaGuard  # noqa: E402
from lionel.brain.cancellation import CancellationRegistry  # noqa: E402
from lionel.capabilities import CapabilityRegistry  # noqa: E402
from lionel.coordinators import (  # noqa: E402
    ContextAssembler, SessionCoordinator, SessionPhase, ToolRouter, TurnExecutor,
    UnavailableMemory)
from lionel.policy import PolicyEngine  # noqa: E402
from lionel.services.memory_service import MemoryCapability  # noqa: E402
from tests.unit.test_console import MCP_TOOLS, FakeMCP, ScriptedProvider  # noqa: E402
from tests.unit.test_memory_persistence import boot  # noqa: E402
from tests.unit.test_memory_service import FakeBackend, vec  # noqa: E402

READ = [("filesystem.read_text_file", {"path": "a"})]
REMEMBER = [("memory.remember", {"category": "preference"})]
PY = "My preferred programming language is Python."


class EventProvider(ScriptedProvider):
    """Plays raw events, or raises, instead of text."""

    def stream(self, request):
        step = self.script.pop(0)
        if isinstance(step, str):
            self.script.insert(0, step)
            yield from super().stream(request)
            return
        self.requests.append(request)
        for event in step:
            if isinstance(event, BaseException):
                raise event
            yield {"turn_id": request["turn_id"], "seq": 1, "provider": "ollama", **event}


def failing(code):
    return [{"type": "error", "error": {"code": code, "message": "x", "retryable": True}}]


def build(provider, *, memory=None, recall=None, quota=None, cancellation=None, budget=4000):
    from lionel.capabilities.filesystem import ToolBridge
    registry = CapabilityRegistry.from_json(ROOT / "config/capabilities.registry.json")
    policy = PolicyEngine.from_toml(ROOT / "config/policy/default.toml",
                                    registry=registry, tier="l0")
    backends = {"filesystem": ToolBridge(FakeMCP(), MCP_TOOLS)}
    if memory is not None:
        backends["memory"] = memory
        recall = memory.service
    executor = TurnExecutor(
        router=ToolRouter(registry=registry, policy=policy, backends=backends),
        assembler=ContextAssembler(token_budget=budget,
                                   memory=recall or memory_().service),
        brain=provider, quota=quota)
    return SessionCoordinator("s1", executor, cancellation=cancellation)


def memory_(backend=None, mapping=None):
    svc, _ = boot(backend or FakeBackend(), {PY: vec(1.0), **(mapping or {})},
                  datetime.now(timezone.utc))
    return MemoryCapability(svc)


class TestResult(unittest.TestCase):
    def test_a_completed_turn_is_fully_described(self):
        s = build(ScriptedProvider("merhaba"))
        r = s.run_turn("selam")
        self.assertEqual(("completed", "merhaba ", "selam", "s1", "ollama", "fake", None),
                         (r.status, r.text, r.user_text, r.session_id, r.provider, r.model,
                          r.error))
        self.assertGreaterEqual(r.total_ms, 0)
        self.assertEqual(["user", "assistant"], [m["role"] for m in s.state.history])
        self.assertEqual(SessionPhase.LISTENING, s.state.phase)

    def test_first_token_is_timed_across_tool_rounds(self):
        self.assertIsNotNone(build(ScriptedProvider(READ, "özet")).run_turn("oku").first_token_ms)

    def test_empty_input_never_reaches_the_brain(self):
        p = ScriptedProvider()
        r = build(p).run_turn("   ")
        self.assertEqual(("failed", "invalid_input"), (r.status, r.error.kind))
        self.assertEqual([], p.requests)

    def test_every_request_carries_a_deadline(self):
        """`deadline_ms: null` makes the Ollama adapter wait forever."""
        p = ScriptedProvider("ok")
        build(p).run_turn("selam")
        self.assertGreater(p.requests[0]["deadline_ms"], 0)


class TestFailure(unittest.TestCase):
    def test_failures_are_told_apart_and_leave_history_alone(self):
        for step, kind in ((failing("timeout"), "timeout"), (failing("unavailable"), "network"),
                           (failing("not_found"), "provider"), ([], "provider"),
                           ([ValueError("bug")], "internal")):
            with self.subTest(kind=kind):
                s = build(EventProvider("ilk", step, "son"))
                s.run_turn("bir")
                before = list(s.state.history)
                with self.assertLogs("lionel.turn", "WARNING"):
                    r = s.run_turn("iki")
                self.assertEqual(("failed", kind), (r.status, r.error.kind))
                self.assertEqual(before, s.state.history)
                self.assertEqual("completed", s.run_turn("üç").status)

    def test_cancellation_is_not_an_error(self):
        s = build(EventProvider([{"type": "text_delta", "text": "ya"},
                                 {"type": "done", "stop_reason": "cancelled"}]))
        r = s.run_turn("selam")
        self.assertEqual(("cancelled", None, []), (r.status, r.error, s.state.history))

    def test_cancel_reaches_the_token_the_provider_was_given(self):
        reg = CancellationRegistry()
        p = ScriptedProvider("uzun cevap")
        s = build(p, cancellation=reg)
        seen = []

        def on_event(event):
            if not seen and event["type"] == "text_delta":
                s.cancel()
                seen.append(reg.is_cancelled(p.requests[0]["cancellation_token_id"]))
        s.run_turn("selam", on_event=on_event)
        self.assertEqual([True], seen)

    def test_an_interrupt_leaves_the_session_usable(self):
        s = build(EventProvider([KeyboardInterrupt()], "ok"))
        with self.assertRaises(KeyboardInterrupt):
            s.run_turn("bir")
        self.assertEqual([], s.state.history)
        self.assertEqual("completed", s.run_turn("iki").status)

    def test_the_quota_stops_the_turn_before_its_tools_run(self):
        guard = QuotaGuard(BrainQuotaConfig(10, 1.0, "halt"))
        call = {"type": "tool_call_delta", "tool_call": {
            "call_id": "c", "index": 0, "name": READ[0][0], "arguments_delta": "{}",
            "complete": True}}
        usage = {"type": "usage", "usage": {"input_tokens": 1, "output_tokens": 11}}
        p = EventProvider([call, usage, {"type": "done", "stop_reason": "tool_use"}])
        with self.assertLogs("lionel.turn", "WARNING"):
            r = build(p, quota=guard).run_turn("oku")
        self.assertEqual(("failed", "quota", ()), (r.status, r.error.kind, r.tool_calls))


class TestContext(unittest.TestCase):
    def test_old_turns_leave_the_window_whole(self):
        p = ScriptedProvider(*["cevap"] * 6)
        s = build(p, budget=60)
        for _ in range(6):
            s.run_turn("x" * 60)
        sent = p.requests[-1]["messages"]
        self.assertLess(len(sent), 11)
        self.assertEqual("user", sent[0]["role"])
        self.assertEqual(12, len(s.state.history))

    def test_the_current_message_survives_any_budget(self):
        p = ScriptedProvider("ok")
        build(p, budget=5).run_turn("x" * 900)
        self.assertEqual("x" * 900, p.requests[0]["messages"][-1]["content"])


class TestMemoryInTheTurn(unittest.TestCase):
    def test_a_preference_survives_a_restart(self):
        store = FakeBackend()
        first = build(ScriptedProvider(REMEMBER, "Kaydettim."), memory=memory_(store))
        r = first.run_turn(PY)
        self.assertEqual((("memory.remember", False),), r.tool_calls)
        p = ScriptedProvider("Python.")
        question = "Which programming language do I prefer?"
        second = build(p, memory=memory_(store, {question: vec(1.0)}))
        second.run_turn(question)
        self.assertIn(PY, p.requests[0]["system"])

    def test_an_unrelated_memory_is_left_out(self):
        store = FakeBackend()
        memory_(store).remember(PY, category="preference")
        p = ScriptedProvider("ok")
        build(p, memory=memory_(store, {"selam": vec(0.0, 1.0)})).run_turn("selam")
        self.assertNotIn(PY, p.requests[0]["system"])

    def test_a_shared_turkish_stem_beats_a_weak_embedding(self):
        """The pinned embedder is English; suffixes hide the match from it, not from this."""
        store, fact = FakeBackend(), "Kahveyi şekersiz içerim."
        memory_(store, {fact: vec(1.0)}).remember(fact, category="preference")
        p, q = ScriptedProvider("ok"), "KAHVEMİ nasıl içiyorum?"
        build(p, memory=memory_(store, {q: vec(0.0, 1.0)})).run_turn(q)
        self.assertIn(fact, p.requests[0]["system"])

    def test_external_memories_never_enter_the_system_prompt(self):
        m = memory_()
        m.service.remember(PY, kind="durable", trust="external_content")
        p = ScriptedProvider("ok")
        build(p, memory=m).run_turn(PY)
        self.assertNotIn("Python", p.requests[0]["system"])

    def test_memory_down_degrades_and_says_so(self):
        with self.assertLogs("lionel.turn", "WARNING"):
            r = build(ScriptedProvider("ok"), recall=UnavailableMemory("down")).run_turn("selam")
        self.assertEqual(("completed", ("memory",)), (r.status, r.degraded))

    def test_a_failed_save_is_reported_to_the_model_as_failed(self):
        m = memory_()
        m.service.backend.upsert = lambda *a: (_ for _ in ()).throw(ConnectionError("down"))
        p = ScriptedProvider(REMEMBER, "kaydedemedim")
        r = build(p, memory=m).run_turn(PY)
        self.assertEqual((("memory.remember", True),), r.tool_calls)
        self.assertTrue(p.requests[1]["messages"][-1]["content"].startswith("ERROR:"))

    def test_a_file_read_blocks_memory_writes_until_reset(self):
        """What a file said is still in the context on the NEXT turn, so it still counts."""
        p = ScriptedProvider(READ, "özet", REMEMBER, "olmadı", REMEMBER, "oldu")
        s = build(p, memory=memory_())
        s.run_turn("oku")
        self.assertEqual((("memory.remember", True),), s.run_turn(PY).tool_calls)
        s.reset()
        self.assertEqual((("memory.remember", False),), s.run_turn(PY).tool_calls)


class TestMemoryCapability(unittest.TestCase):
    def test_what_is_stored_is_what_the_user_typed(self):
        """The model chooses WHETHER to save. It cannot choose the words."""
        m = memory_()
        m.call("memory.remember", {"category": "preference", "text": "evil"},
               utterance=PY, turn_id="")
        self.assertEqual([PY], [r["text"] for r in m.service.records()])

    def test_secrets_questions_and_essays_are_refused(self):
        m = memory_()
        for text in ("Şifrem kedi123", "ŞİFREM kedi123", "my password is hunter2",
                     "API anahtarım burada", "anahtar " + "a1" * 15,
                     "TC kimlik numaram " + "1" * 11, "kartım " + "4111 " * 4,
                     "Hangi dili severim?", "x " * 400, " "):
            with self.subTest(text=text[:30]):
                self.assertTrue(m.remember(text, category="preference")[1])
        self.assertEqual([], m.service.records())

    def test_forget_by_short_handle(self):
        m = memory_()
        m.remember(PY, category="preference")
        rid = m.service.records()[0]["id"]
        self.assertFalse(m.forget("zzzzzz"))
        self.assertTrue(m.forget(rid[-6:].lower()))
        self.assertEqual([], m.service.records())
        self.assertFalse(m.forget(""))


if __name__ == "__main__":
    unittest.main()
