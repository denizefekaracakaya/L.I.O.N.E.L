"""lionel.brain.factory — a provider is selected by configured name, never by an import."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from lionel.brain.factory import ProviderConfigError, create_provider  # noqa: E402


class TestCreateProvider(unittest.TestCase):
    def test_builds_the_named_adapter_from_settings(self):
        p = create_provider("ollama", {"model": "qwen3.5:4b", "max_context_tokens": 8192})
        caps = p.capabilities()
        self.assertEqual(("ollama", "qwen3.5:4b", 8192),
                         (caps["provider"], caps["model"], caps["max_context_tokens"]))
        p.close()

    def test_unknown_provider_is_a_config_error(self):
        with self.assertRaises(ProviderConfigError):
            create_provider("nope", {})

    def test_a_name_cannot_escape_the_providers_package(self):
        for name in ("..secrets", "os.path", "Ollama", "", None):
            with self.assertRaises(ProviderConfigError, msg=repr(name)):
                create_provider(name, {})


if __name__ == "__main__":
    unittest.main()
