#!/usr/bin/env python3
"""Regression checks for FastMCP tool listing."""

from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from server import mcp  # noqa: E402


class ToolListingTests(unittest.TestCase):
    def test_readme_uses_list_tools(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("mcp.list_tools()", readme)
        self.assertNotIn("mcp.get_tools()", readme)

    def test_fastmcp_exposes_list_tools(self) -> None:
        self.assertTrue(hasattr(mcp, "list_tools"))
        tools = asyncio.run(mcp.list_tools())
        self.assertEqual(len(tools), 14)


if __name__ == "__main__":
    unittest.main()
