"""The pinned identity of the local brain model.  ADR-0042, ADR-0013.

A label such as `qwen3.5:4b` is a pointer its publisher can move. What identifies the model
is the SHA-256 of its platform manifest, which fixes every layer, plus the SHA-256 of the two
GGUF files, which proves the files on this disk are intact. Both are pinned in
`artifacts.lock.yaml` under `models.brain_local`.

The reader is narrow for the reason `lionel.memory.EmbeddingSpec.from_lock` gives: there is
no YAML parser at runtime. It reads scalars under one key and raises if one is missing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, fields
from pathlib import Path

__all__ = ["ModelPin", "ModelPinError"]

LOCK_PATH = Path(__file__).resolve().parents[3] / "artifacts.lock.yaml"
_BLOCK = re.compile(r"^  brain_local:\n(?P<body>(?:    .*\n|\n)*)", re.M)
_SCALAR = re.compile(r"^    (?P<key>[a-z0-9_]+):\s*(?P<value>[^\n#]+?)\s*$", re.M)
_HEX = re.compile(r"[0-9a-f]{64}")


class ModelPinError(RuntimeError):
    """The lock has no usable pin for the local brain."""


@dataclass(frozen=True)
class ModelPin:
    label: str
    platform_manifest_sha256: str
    manifest_list_sha256: str      # context: what the label resolved to. Not the identity.
    sha256: str                    # the language weights
    projector_sha256: str          # the vision projector Ollama loads with them

    @classmethod
    def from_lock(cls, path: Path | str = LOCK_PATH) -> "ModelPin":
        block = _BLOCK.search(Path(path).read_text(encoding="utf-8"))
        found = {m["key"]: m["value"].strip("\"'")
                 for m in _SCALAR.finditer(block["body"])} if block else {}
        names = [f.name for f in fields(cls)]
        missing = [n for n in names if n not in found]
        if missing:
            raise ModelPinError(f"models.brain_local in the lock has no {', '.join(missing)}")
        bad = [n for n in names if n.endswith("sha256") and not _HEX.fullmatch(found[n])]
        if bad:
            raise ModelPinError(f"models.brain_local: {', '.join(bad)} is not a SHA-256")
        return cls(**{n: found[n] for n in names})
