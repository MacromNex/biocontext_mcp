#!/usr/bin/env python3
"""Regression checks for the documented retry configuration."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import uniprot_protein_lookup  # noqa: E402


class ReadmeConfigTests(unittest.TestCase):
    def test_readme_config_example_is_flat(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn('"api_settings"', readme)
        self.assertIn('"max_retries": 3', readme)

    def test_uniprot_config_has_retry_default(self) -> None:
        self.assertEqual(uniprot_protein_lookup.DEFAULT_CONFIG["max_retries"], 2)


if __name__ == "__main__":
    unittest.main()
