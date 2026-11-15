#!/usr/bin/env python3
"""Second-round regression: CLI argument handling must fail closed.

tool_registry get/set with missing operands and an unknown command must
exit 2 (usage error) instead of printing the docstring and returning 0.
discover_tools must accept flags before the target path.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tool_registry  # noqa: E402
import discover_tools  # noqa: E402


class TestToolRegistryCli(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self._orig_path = tool_registry.REGISTRY_PATH
        tool_registry.REGISTRY_PATH = self.tmp / "tool-registry.json"

    def tearDown(self) -> None:
        tool_registry.REGISTRY_PATH = self._orig_path

    def _run(self, argv: list[str]) -> int:
        try:
            return tool_registry.main(argv)
        except SystemExit as exc:
            return int(exc.code)

    def test_get_without_name_is_usage_error(self) -> None:
        self.assertEqual(self._run(["get"]), 2)

    def test_set_without_operands_is_usage_error(self) -> None:
        self.assertEqual(self._run(["set", "node"]), 2)
        self.assertEqual(self._run(["set", "node", "C:\\x.exe"]), 2)

    def test_unknown_command_is_usage_error(self) -> None:
        self.assertEqual(self._run(["drop-table"]), 2)

    def test_list_works_with_empty_registry(self) -> None:
        self.assertEqual(self._run(["list"]), 0)


class TestDiscoverToolsCli(unittest.TestCase):
    def test_flag_before_target_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(discover_tools.main(["--by-purpose", tmp]), 0)

    def test_missing_target_fails(self) -> None:
        rc = discover_tools.main(["./no-such-project-dir-xyz-qwerty"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
