"""A restarted MemoryService remembers.  ADR-0010, MASTER_PLAN_v2 §10 Phase 2.

G2's persistence clause was proved against the BACKEND: a point written to Qdrant survives
`compose down && up`. Nothing proved that a second MemoryService ever reads it back, and it
did not — `recall` ranks over a process-local dict. Every test here builds two services over
one backend, because one service cannot tell persistence from a variable.
"""
import sys
import unittest
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from lionel.memory import EmbeddingSpec, MemoryRecord  # noqa: E402
from lionel.memory.service import MemoryConfig, MemoryService  # noqa: E402
from tests.unit.test_memory_service import (  # noqa: E402
    DIMS, T0, FakeBackend, ScriptedEmbedder, vec)

PY = "My preferred programming language is Python."


def boot(backend, mapping=None, now=T0):
    """One process lifetime: construct, ensure collections, load."""
    svc = MemoryService(backend=backend, embedder=ScriptedEmbedder(mapping or {}),
                        config=MemoryConfig.from_toml(),
                        spec=EmbeddingSpec(name="test/fake", dims=DIMS), clock=lambda: now)
    svc.ensure_collections()
    return svc, svc.load()


class FailingBackend(FakeBackend):
    def __init__(self, *ops):
        super().__init__()
        self.ops = ops

    def upsert(self, collection, records):
        if "upsert" in self.ops:
            raise ConnectionError("store down")
        return super().upsert(collection, records)

    def delete(self, collection, ids):
        if "delete" in self.ops:
            raise ConnectionError("store down")
        return super().delete(collection, ids)


class TestRestart(unittest.TestCase):
    def test_a_second_service_recalls_what_the_first_stored(self):
        backend = FakeBackend()
        first, _ = boot(backend, {PY: vec(1.0)})
        rid = first.remember(PY, kind="durable", tags=["preference"])["id"]
        second, report = boot(backend, {"which language?": vec(1.0)}, T0 + timedelta(days=1))
        self.assertEqual({"loaded": 1, "skipped": []}, report)
        got = second.recall("which language?")["results"][0]["record"]
        before = first._records[rid].to_contract()
        for volatile in ("last_accessed_at", "access_count"):
            before.pop(volatile), got.pop(volatile)
        self.assertEqual(before, got)

    def test_an_empty_store_loads_to_nothing(self):
        svc, report = boot(FakeBackend())
        self.assertEqual({"loaded": 0, "skipped": []}, report)
        self.assertEqual([], svc.recall("anything")["results"])

    def test_a_corrupt_record_is_skipped_and_named(self):
        backend = FakeBackend()
        first, _ = boot(backend, {PY: vec(1.0)})
        first.remember(PY, kind="durable")
        bad = "01ARZ3NDEKTSV4RRFFQ69G5FAV"
        backend.upsert(first.config.durable_collection, [
            MemoryRecord(id=bad, text="x", vector=vec(1.0), trust="operator",
                         payload={"kind": "durable"})])
        _, report = boot(backend)
        self.assertEqual({"loaded": 1, "skipped": [bad]}, report)

    def test_forgotten_stays_forgotten(self):
        backend = FakeBackend()
        first, _ = boot(backend, {PY: vec(1.0)})
        first.forget(first.remember(PY, kind="durable")["id"])
        _, report = boot(backend)
        self.assertEqual(0, report["loaded"])

    def test_consolidated_sources_stay_superseded(self):
        backend = FakeBackend()
        first, _ = boot(backend, {PY: vec(1.0)}, T0 - timedelta(days=10))
        first.remember(PY, kind="episodic")
        first.clock = lambda: T0
        first.consolidate(dry_run=False)
        second, _ = boot(backend, {"q": vec(1.0)})
        self.assertEqual(["durable"],
                         [r["record"]["kind"] for r in second.recall("q")["results"]])


class TestStoreFailure(unittest.TestCase):
    """The store is the truth. Local state may not claim a write the store refused."""

    def test_a_failed_write_is_not_recallable(self):
        svc, _ = boot(FailingBackend("upsert"), {PY: vec(1.0)})
        with self.assertRaises(ConnectionError):
            svc.remember(PY, kind="durable")
        self.assertEqual([], svc.recall(PY)["results"])

    def test_a_failed_forget_is_not_reported_as_forgotten(self):
        backend = FailingBackend("delete")
        svc, _ = boot(backend, {PY: vec(1.0)})
        rid = svc.remember(PY, kind="durable")["id"]
        with self.assertRaises(ConnectionError):
            svc.forget(rid)
        self.assertEqual(1, len(svc.recall(PY)["results"]))


class TestCorrections(unittest.TestCase):
    def test_a_changed_number_is_an_update_not_a_duplicate(self):
        """Measured 2026-12-03 with the pinned model: these two score 0.96 against a 0.95
        dedup threshold, so the correction was folded into the mistake and lost."""
        old, new = "Doğum günüm 5 Mayıs.", "Doğum günüm 6 Mayıs."
        backend = FakeBackend()
        svc, _ = boot(backend, {old: vec(1.0), new: vec(1.0, 0.1)})
        svc.remember(old, kind="durable")
        self.assertTrue(svc.remember(new, kind="durable")["stored"])
        self.assertEqual([new], [r["record"]["text"] for r in svc.recall(new)["results"]])
        again, _ = boot(backend, {new: vec(1.0)})
        self.assertEqual([new], [r["record"]["text"] for r in again.recall(new)["results"]])


class TestTrustVocabulary(unittest.TestCase):
    def test_every_contract_trust_level_can_be_ingested(self):
        import json
        schema = json.loads((ROOT / "contracts/events/v1/trust-context.schema.json")
                            .read_text(encoding="utf-8"))
        for level in schema["$defs"]["TrustLevel"]["enum"]:
            with self.subTest(level=level):
                svc, _ = boot(FakeBackend(), {PY: vec(1.0)})
                svc.remember(PY, kind="durable", trust=level)
                self.assertEqual(level, svc.recall(PY)["trust_floor"])


if __name__ == "__main__":
    unittest.main()
