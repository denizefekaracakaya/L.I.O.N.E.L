"""The `memory` capability, in-process.  ADR-0010, ADR-0012.

THE MODEL DECIDES WHETHER, NEVER WHAT
    `memory.remember` stores the user's own message, verbatim. The tool takes a category and
    no text, so neither a hallucinated paraphrase nor a sentence planted in a file can become
    a remembered fact: the only words that can be stored are ones the user typed this turn.

    The write still goes through ToolRouter, where the policy refuses it once external
    content is in the session. `memory.forget` is not offered to the model at all; it is
    destructive, and per-invocation confirmation is G4's.
"""
from __future__ import annotations

import re
from typing import Any, Mapping

from lionel.memory import EmbeddingSpec, FastEmbedEmbedder, QdrantBackend
from lionel.memory.service import MemoryService, fold_text

__all__ = ["MemoryCapability", "connect"]

CATEGORIES = ("preference", "personal_fact", "project", "instruction", "decision")
MAX_CHARS = 500

# Matched against `fold_text`, so Turkish spelling and casing are already normalised.
_SECRET_WORDS = re.compile(
    r"\b(sifre(?!siz)|parola|passw|passphrase|api key|api anahtar|apikey|secret\b|"
    r"private key|token\b|pin kod|cvv)")
# Identity, card, IBAN and phone numbers; and anything shaped like a generated key.
_LONG_NUMBER = re.compile(r"(?:\d[ .-]?){10,}")
_KEY_SHAPED = re.compile(r"(?=\S*\d)(?=\S*[A-Za-z])[\w./+=-]{20,}")


def _refusal(text: str) -> str | None:
    if not text:
        return "there is nothing to save"
    if len(text) > MAX_CHARS:
        return f"the message is longer than {MAX_CHARS} characters"
    if text.endswith("?"):
        return "the message is a question, not a fact"
    if (_SECRET_WORDS.search(fold_text(text)) or _LONG_NUMBER.search(text)
            or _KEY_SHAPED.search(text)):
        return "it looks like it contains a password, key or identity number"
    return None


class MemoryCapability:
    """`ToolBackend` over a `MemoryService`, plus the two operations only a person runs."""

    specs = [{
        "name": "memory.remember",
        "description": (
            "Permanently save the user's current message for future conversations. Call it "
            "when the user states a lasting fact about themselves, a preference, a project "
            "decision, or asks you to remember something. Never for questions, greetings or "
            "one-off requests."),
        "input_schema": {
            "type": "object",
            "properties": {"category": {"type": "string", "enum": list(CATEGORIES)}},
            "required": ["category"], "additionalProperties": False},
        "side_effect": "write",
        "trust_required": "user_originated",
        "idempotent": True,
    }]

    def __init__(self, service: MemoryService) -> None:
        self.service = service

    def call(self, tool_name: str, arguments: Mapping[str, Any], *, utterance: str = "",
             turn_id: str = "") -> tuple[str, bool]:
        return self.remember(utterance, category=str(arguments.get("category", "")),
                             turn_id=turn_id)

    def remember(self, text: str, *, category: str = "", turn_id: str = "") -> tuple[str, bool]:
        """Returns (message, failed). Says "Saved" only after the store accepted the write."""
        text = text.strip()
        refusal = _refusal(text)
        if refusal:
            return f"NOT saved: {refusal}.", True
        result = self.service.remember(
            text, kind="durable", tags=[category] if category in CATEGORIES else [],
            trust="user_originated",
            provenance={"origin": "text_input", "turn_id": turn_id or None})
        if result["stored"]:
            return "Saved.", False
        if result["duplicate_of"]:
            return "Already remembered.", False
        return "NOT saved: not worth keeping.", True

    def forget(self, handle: str) -> bool:
        """`handle` is the end of a record id, as `/memory` prints it. Must match one record."""
        handle = handle.strip().upper()
        hits = [r["id"] for r in self.service.records() if r["id"].endswith(handle)]
        return (len(handle) >= 6 and len(hits) == 1
                and self.service.forget(hits[0], reason="user request")["redacted"])


def connect() -> tuple[MemoryCapability, dict[str, Any]]:
    """The real service: Qdrant on loopback and the pinned embedder. Raises if either is down.

    Returns the capability and `MemoryService.load()`'s report."""
    spec = EmbeddingSpec.from_lock()
    service = MemoryService(backend=QdrantBackend(spec=spec), embedder=FastEmbedEmbedder(spec),
                            spec=spec)
    service.ensure_collections()
    report = service.load()
    service.embedder.embed(["ready"])
    return MemoryCapability(service), report
