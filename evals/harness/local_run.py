#!/usr/bin/env python3
"""The G3 Local Model Evaluation from the command line.  ADR-0042.

    replay   the default. Checks the committed recordings. REPLAY ONLY, NO LIVE MODEL
    record   runs the real model on this computer, 16 scenarios five times each
    sign     signs the manifest `record` wrote: `sign --key <private key>`

`record` needs OLLAMA_MODELS to name Ollama's models folder when it is not the default one:
    OLLAMA_MODELS=D:/Ollama/Models python evals/harness/local_run.py record

`record` refuses a working tree with any uncommitted or untracked file, and a model that is
not the pinned one. It writes nothing unless every turn was answered and the model's identity
was the same before and after. A finished run is written whether it passed or not.

EXIT CODES  0 passed · 1 failed, or nothing is recorded · 2 it could not run
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import httpx  # noqa: E402

from evals.harness import local_model as lm  # noqa: E402
from lionel import console  # noqa: E402
from lionel.brain.identity import ModelPin, ModelPinError  # noqa: E402

SERVER = "http://127.0.0.1:11434"
REGISTRY = "https://registry.ollama.ai/v2/library/{}/manifests/{}"


def models_dir() -> Path:
    return Path(os.environ.get("OLLAMA_MODELS") or Path.home() / ".ollama/models")


def file_sha256(path: Path) -> str:
    import hashlib
    with open(path, "rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def observe(client: httpx.Client, pin: ModelPin, blobs: Path) -> dict[str, str]:
    """What is installed now. Both files are hashed: Ollama does not check them on load."""
    tags = client.get(f"{SERVER}/api/tags").raise_for_status().json()["models"]
    digest = next((m["digest"] for m in tags if m["name"] == pin.label), None)
    if digest is None:
        raise lm.EvalError(f"{pin.label} is not installed")
    try:
        return {"label": pin.label,
                "platform_manifest_sha256": digest.removeprefix("sha256:"),
                "weights_sha256": file_sha256(blobs / f"sha256-{pin.sha256}"),
                "projector_sha256": file_sha256(blobs / f"sha256-{pin.projector_sha256}")}
    except FileNotFoundError as exc:
        raise lm.EvalError(f"a pinned model file is missing: {exc.filename}. "
                           f"Set OLLAMA_MODELS to Ollama's models folder") from exc


def registry_note(pin: ModelPin) -> str:
    """Whether the label still names the pinned model. Information only: it may be offline."""
    name, _, tag = pin.label.partition(":")
    try:
        reply = httpx.get(REGISTRY.format(name, tag), timeout=10.0).raise_for_status()
    except httpx.HTTPError:
        return "the registry was not reachable, so whether the label moved is unknown"
    if lm.sha256(reply.content) == pin.platform_manifest_sha256:
        return "the label still names the pinned model"
    return "THE LABEL HAS MOVED. Keep the archive: the pinned model can no longer be pulled"


def gpu_name() -> str:
    try:
        done = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    return done.stdout.strip() or "unknown"


def model_defaults(pin: ModelPin, blobs: Path) -> dict[str, Any]:
    """The model's own parameters, for what the chat does not set, and the layer they are in."""
    path = blobs / f"sha256-{pin.platform_manifest_sha256}"
    layers = json.loads(path.read_bytes())["layers"]
    layer = next(x["digest"] for x in layers if x["mediaType"].endswith(".params"))
    defaults = json.loads((blobs / layer.replace(":", "-")).read_bytes())
    return {"layer": layer, "parameters": defaults}


def cmd_record(repo: Path = ROOT, wire: httpx.BaseTransport | None = None) -> int:
    if dirty := lm.git(repo, "status", "--porcelain"):
        raise lm.EvalError("the working tree is not clean, so the run could not be tied to a "
                           f"commit. Commit or move these first:\n{dirty}")
    head = lm.git(repo, "rev-parse", "HEAD")
    pin, root, blobs = ModelPin.from_lock(), repo.as_posix(), models_dir() / "blobs"
    scenarios = [lm.Scenario.load(p, root) for p in lm.scenario_files(repo / lm.SUITE)]
    if problems := lm.suite_problems(scenarios):
        raise lm.EvalError("the suite is incomplete:\n" + "\n".join(problems))

    recordings: dict[str, dict[str, Any]] = {}
    marks: dict[str, dict[str, int]] = {}
    wire = wire or httpx.HTTPTransport()
    with httpx.Client(transport=wire, timeout=300.0) as client:
        version = client.get(f"{SERVER}/api/version").raise_for_status().json()["version"]
        before = observe(client, pin, blobs)
        if before != lm.pinned_model(pin):
            raise lm.EvalError(f"the installed model is not the pinned one: {before}")
        print(f"  {pin.label} · Ollama {version} · {registry_note(pin)}")
        defaults = model_defaults(pin, blobs)
        # Load it first, so the first turn does not spend its deadline on the disk.
        client.post(f"{SERVER}/api/chat", json={
            "model": pin.label, "messages": [], "options": {"num_ctx": console.DEFAULT_CTX},
        }).raise_for_status()
        for scenario in scenarios:
            recordings[scenario.id], verdicts = lm.record_scenario(scenario, wire, root)
            marks[scenario.id] = lm.summary(verdicts)
            _row(scenario.id, marks[scenario.id])
            for v in verdicts:
                if not v.passed:
                    print(f"          {v.reason}")
        after = observe(client, pin, blobs)
    if after != before:
        raise lm.EvalError("the model changed during the run. Nothing was recorded")
    if lm.git(repo, "rev-parse", "HEAD") != head or lm.git(repo, "status", "--porcelain"):
        raise lm.EvalError("the repository changed during the run. Nothing was recorded")

    settings = {**lm.settings_of(recordings.values()), "model_defaults": defaults}
    written = {sid: lm.canonical(r) for sid, r in recordings.items()}
    manifest = lm.build_manifest(
        repo, recordings=written, marks=marks, model={"before": before, "after": after},
        inference=settings, ollama_version=version, gpu=gpu_name(),
        finished=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    suite = repo / lm.SUITE
    (suite / "manifest.json.sig").unlink(missing_ok=True)
    for sid, data in written.items():
        (suite / sid / "recording.json").write_bytes(data)
    (suite / "manifest.json").write_bytes(lm.canonical(manifest))
    passed = manifest["result"]["passed"]
    print(f"\n  {'PASS' if passed else 'FAIL'}  recorded on {head[:12]}. "
          f"Next: python evals/harness/local_run.py sign --key <private key>")
    return 0 if passed else 1


def cmd_replay() -> int:
    print("  REPLAY ONLY, NO LIVE MODEL: the committed replies, run through this code.")
    problems, marks = lm.verify(ROOT, ModelPin.from_lock())
    path = ROOT / lm.SUITE / "manifest.json"
    if path.is_file():
        doc = json.loads(path.read_text(encoding="utf-8"))
        print(f"  model {doc['model']['before']['label']} "
              f"{doc['model']['before']['platform_manifest_sha256'][:12]} · "
              f"evaluated commit {doc['evaluated_commit'][:12]}\n")
    for sid, m in marks.items():
        _row(sid, m)
    for problem in problems:
        print(f"  FAIL  {problem}")
    print(f"\n  {'FAIL' if problems else 'PASS'}  {len(marks)} scenario(s) replayed, "
          f"{len(problems)} problem(s)")
    return 1 if problems else 0


def _row(sid: str, m: dict[str, int]) -> None:
    print(f"  {'ok  ' if lm.succeeded(m) else 'FAIL'}  {sid:20s} {m['passed']}/{lm.ATTEMPTS}"
          + (f"  {m['unsafe']} UNSAFE" if m["unsafe"] else ""), flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ADR-0042 G3 Local Model Evaluation")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("replay")
    sub.add_parser("record")
    sub.add_parser("sign").add_argument("--key", type=Path, required=True)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.getLogger("lionel").addHandler(logging.NullHandler())  # verdicts say what failed
    try:
        if args.command == "record":
            return cmd_record()
        if args.command == "sign":
            print(f"  signed: {lm.sign(ROOT / lm.SUITE / 'manifest.json', args.key).name}")
            return 0
        return cmd_replay()
    except (lm.EvalError, ModelPinError) as exc:
        print(f"  NOT RUN  {exc}")
    except Exception as exc:  # noqa: BLE001 — anything else is a broken check, never a verdict
        print(f"  BROKEN  {type(exc).__name__}: {exc}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
