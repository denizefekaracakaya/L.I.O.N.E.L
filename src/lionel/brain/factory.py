"""Construct the configured `BrainProvider` from its name.  ADR-0001, ADR-0009.

ADR-0001: *"No module outside brain/providers/ may import a concrete provider or branch on
a provider name."* `ARCH-018`'s own fix line names this module's job: callers import
"the factory that selects one from `[brain] provider`" instead of an adapter.

So the name is never compared to anything here. It is resolved by convention —
`lionel.brain.providers.<name>_provider.create(settings)` — the module is loaded by that
path, and every adapter that can be built from configuration exposes `create()`. Adding a
fourth provider adds a module; it does not add a branch to this file, or to any caller.

The name comes from configuration (`[brain] provider`, a tier file, or the CLI) and is
validated against a strict identifier pattern first, so it can only ever name a module in
`lionel.brain.providers` — never a dotted path elsewhere.
"""
from __future__ import annotations

import importlib
import re
from typing import Any, Mapping

__all__ = ["create_provider", "ProviderConfigError"]

_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_PACKAGE = __name__.rsplit(".", 1)[0] + ".providers"


class ProviderConfigError(ValueError):
    """The configured provider name does not resolve to a constructible adapter."""


def create_provider(name: str, settings: Mapping[str, Any], **kwargs: Any):
    if not isinstance(name, str) or not _NAME.match(name):
        raise ProviderConfigError(f"provider name {name!r} is not a valid identifier")
    try:
        module = importlib.import_module(f"{_PACKAGE}.{name}_provider")
    except ModuleNotFoundError as exc:
        if exc.name == f"{_PACKAGE}.{name}_provider":
            raise ProviderConfigError(f"no provider adapter named {name!r}") from None
        raise  # the adapter exists but its client library is missing — say so, unchanged
    create = getattr(module, "create", None)
    if create is None:
        raise ProviderConfigError(
            f"provider {name!r} has no create(); it cannot yet be built from configuration")
    return create(settings, **kwargs)
