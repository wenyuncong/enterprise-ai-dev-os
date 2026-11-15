#!/usr/bin/env python3
"""Second-round regression: a missing constitution file must fail closed.

Other MUST assertion strengths are unchanged; this only covers the
constitution file existence gate that previously was recorded but never
participated in pass/fail.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_constitution  # noqa: E402

ALL_TERMS = [
    "frontend = display only",
    "single source of truth",
    "library first",
    "no silent failures",
    "runtime verify",
    "destructive actions = modal confirmation",
    "never create files in the project root",
    "theme variables only",
]


def make_root(with_constitution: bool) -> Path:
    tmp = Path(tempfile.mkdtemp())
    (tmp / "rules").mkdir(parents=True)
    (tmp / "rules" / "AGENTS.md").write_text("\n".join(ALL_TERMS), encoding="utf-8")
    (tmp / "tools").mkdir(parents=True)
    (tmp / "tools" / "aci_commands.json").write_text("{}", encoding="utf-8")
    if with_constitution:
        (tmp / "docs" / "全项目总控").mkdir(parents=True)
        (tmp / "docs" / "全项目总控" / "CONSTITUTION.md").write_text("# Constitution", encoding="utf-8")
    return tmp


class TestConstitutionExistsGate(unittest.TestCase):
    def test_missing_constitution_fails(self) -> None:
        root = make_root(with_constitution=False)
        try:
            out = check_constitution.evaluate(root)
            self.assertFalse(out["constitution"])
            self.assertFalse(out["passed"])
            self.assertIn("CONSTITUTION_MISSING", out["failed"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_present_constitution_passes(self) -> None:
        root = make_root(with_constitution=True)
        try:
            out = check_constitution.evaluate(root)
            self.assertTrue(out["constitution"])
            self.assertTrue(out["passed"], out["failed"])
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
