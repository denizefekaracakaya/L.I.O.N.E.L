"""Golden-artifact integrity: deterministic recording, and a lock gate that hashes files.
ADR-0013, ADR-0041 item 2.

`eval_golden_read_a_file_ollama` was pinned to the SHA-256 of a CRLF working copy on
Windows while git stored, and every checkout produced, the LF file. The artifacts gate
checked only that the pin was 64 hex characters, so it passed. These tests pin both halves
of the fix: `record_response()` writes the bytes it hashes, with LF on every platform, and
ART-017/ART-018 open a project-produced artifact and compare its bytes with its pin.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci" / "gates"))

import gate_artifacts as ga  # noqa: E402
from _lib import Gate  # noqa: E402
from evals.harness import record_response, serialize_recording  # noqa: E402

GOLDEN = "evals/golden/read_a_file/ollama.json"
EVENTS = [
    {"turn_id": "01JQ4X8ZK9P2M7VN3RTYB6WCDE", "seq": 1, "provider": "ollama",
     "type": "tool_call_delta", "tool_call": {"name": "fs.read",
                                             "arguments": {"path": "dosya_ı.toml"}}},
    {"turn_id": "01JQ4X8ZK9P2M7VN3RTYB6WCDE", "seq": 2, "provider": "ollama",
     "type": "done", "stop_reason": "tool_use"},
]


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _entry(path: str, sha: str) -> dict:
    return {"status": "RESOLVED", "path": path, "sha256": sha,
            "verification": {"provenance": "project-produced"}}


def _rules(g: Gate) -> list[str]:
    return [f.rule for f in g.findings]


class RecordingIsDeterministic(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_record_response_writes_lf_only_and_returns_the_hash_of_what_it_wrote(self):
        digest = record_response(self.dir, "ollama", EVENTS)
        data = (self.dir / "ollama.json").read_bytes()
        self.assertNotIn(b"\r", data)
        self.assertTrue(data.endswith(b"}\n]\n"))
        self.assertEqual(digest, _sha(data))

    def test_recording_the_same_events_twice_gives_identical_bytes(self):
        first = record_response(self.dir, "a", EVENTS)
        second = record_response(self.dir, "b", EVENTS)
        self.assertEqual(first, second)
        self.assertEqual((self.dir / "a.json").read_bytes(), (self.dir / "b.json").read_bytes())

    def test_non_ascii_is_written_as_utf8_not_escaped(self):
        record_response(self.dir, "ollama", EVENTS)
        self.assertIn("dosya_ı.toml".encode("utf-8"), (self.dir / "ollama.json").read_bytes())

    def test_the_committed_golden_recording_is_canonical(self):
        # The serializer reproduces the file byte for byte, so a re-recording of the same
        # events cannot move the pin by formatting alone.
        on_disk = (ROOT / GOLDEN).read_bytes()
        self.assertNotIn(b"\r", on_disk)
        self.assertEqual(serialize_recording(json.loads(on_disk.decode("utf-8"))), on_disk)


class LocalArtifactVerification(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        (self.root / "evals" / "golden" / "c").mkdir(parents=True)
        self.rel = "evals/golden/c/ollama.json"
        self.data = serialize_recording(EVENTS)
        (self.root / self.rel).write_bytes(self.data)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, entry: dict) -> list[str]:
        g = Gate("artifacts", "test")
        ga.check_project_produced(g, "source.case", entry, self.root, "artifacts.lock.yaml")
        return _rules(g)

    def test_correct_file_and_hash_pass(self):
        self.assertEqual(self.check(_entry(self.rel, _sha(self.data))), [])

    def test_sha256_prefix_is_accepted(self):
        self.assertEqual(self.check(_entry(self.rel, "sha256:" + _sha(self.data))), [])

    def test_one_changed_byte_fails(self):
        changed = bytearray(self.data)
        changed[10] ^= 0x01
        (self.root / self.rel).write_bytes(bytes(changed))
        self.assertEqual(self.check(_entry(self.rel, _sha(self.data))), ["ART-018"])

    def test_a_wrong_hash_fails(self):
        self.assertEqual(self.check(_entry(self.rel, "0" * 64)), ["ART-018"])

    def test_a_missing_file_fails(self):
        (self.root / self.rel).unlink()
        self.assertEqual(self.check(_entry(self.rel, _sha(self.data))), ["ART-017"])

    def test_a_malformed_hash_fails(self):
        for bad in ("abc", "Z" * 64, "8BC776D7" + "0" * 56, None, 12345):
            with self.subTest(pin=bad):
                self.assertEqual(self.check(_entry(self.rel, bad)), ["ART-017"])

    def test_a_missing_path_fails(self):
        entry = _entry(self.rel, _sha(self.data))
        del entry["path"]
        self.assertEqual(self.check(entry), ["ART-017"])

    def test_a_crlf_copy_of_an_lf_pin_fails_the_same_way_every_time(self):
        # The original defect: same content, different line endings, different bytes.
        (self.root / self.rel).write_bytes(self.data.replace(b"\n", b"\r\n"))
        entry = _entry(self.rel, _sha(self.data))
        self.assertEqual(self.check(entry), ["ART-018"])
        self.assertEqual(self.check(entry), ["ART-018"])

    def test_paths_that_leave_or_obscure_the_repository_fail(self):
        outside = Path(self.tmp.name) / "outside.json"
        outside.write_bytes(self.data)
        for bad in ("../outside.json", "evals/../../outside.json", str(outside),
                    "/etc/passwd", "C:/Windows/win.ini", "evals\\golden\\c\\ollama.json",
                    "./evals/golden/c/ollama.json", "", "evals/golden/c"):
            with self.subTest(path=bad):
                self.assertEqual(self.check(_entry(bad, _sha(self.data))), ["ART-017"])

    def test_a_symlink_on_the_path_fails_even_when_it_points_at_matching_bytes(self):
        outside = Path(self.tmp.name) / "outside.json"
        outside.write_bytes(self.data)
        link = self.root / "evals" / "golden" / "c" / "link.json"
        try:
            os.symlink(outside, link)
        except (OSError, NotImplementedError) as e:
            self.skipTest(f"cannot create a symlink here: {e}")
        self.assertEqual(self.check(_entry("evals/golden/c/link.json", _sha(self.data))),
                         ["ART-017"])

    def test_an_unread_top_level_section_fails(self):
        g = Gate("artifacts", "test")
        ga.check_sections(g, {"meta": {}, "models": {}, "evals": {"x": {}}}, "lock")
        self.assertEqual(_rules(g), ["ART-017"])

    def test_the_known_sections_pass(self):
        g = Gate("artifacts", "test")
        ga.check_sections(g, {"meta": {}, "models": {}, "images": {}, "source": {}}, "lock")
        self.assertEqual(_rules(g), [])

    def test_a_finding_makes_the_gate_exit_1(self):
        g = Gate("artifacts", "test")
        ga.check_project_produced(g, "source.case", _entry(self.rel, "0" * 64), self.root, "lock")
        with open(os.devnull, "w", encoding="utf-8") as sink:
            stdout, sys.stdout = sys.stdout, sink
            try:
                with self.assertRaises(SystemExit) as cm:
                    g.report_and_exit()
            finally:
                sys.stdout = stdout
        self.assertEqual(cm.exception.code, 1)


class TheRealLockfile(unittest.TestCase):
    def test_every_project_produced_entry_in_the_repository_verifies(self):
        import yaml
        d = yaml.safe_load((ROOT / "artifacts.lock.yaml").read_text(encoding="utf-8"))
        checked = 0
        for section in ga.SECTIONS:
            for name, a in (d.get(section) or {}).items():
                prov = (a.get("verification") or {}).get("provenance")
                if a.get("status") == "RESOLVED" and prov == "project-produced":
                    g = Gate("artifacts", "test")
                    ga.check_project_produced(g, name, a, ROOT, "artifacts.lock.yaml")
                    self.assertEqual(_rules(g), [], name)
                    checked += 1
        self.assertGreaterEqual(checked, 1, "the golden recording is no longer being checked")

    def test_the_gate_passes_on_the_repository(self):
        out = subprocess.run([sys.executable, str(ROOT / "ci" / "gates" / "gate_artifacts.py")],
                             capture_output=True, text=True, encoding="utf-8",
                             env={**os.environ, "NO_COLOR": "1"})
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
