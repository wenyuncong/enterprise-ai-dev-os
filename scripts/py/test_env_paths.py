#!/usr/bin/env python3
"""Second-round regression: hard-coded local profile paths derive from env.

Skill roots and install-location candidates must resolve from LOCALAPPDATA /
USERPROFILE instead of a fixed Administrator profile, and non-default drive
roots must not be retained. Tests point the env vars at a temp dir so no real
user directory is scanned.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import scan_skill_health  # noqa: E402
import skill_requires_governor  # noqa: E402


class TestWorkspaceRoots(unittest.TestCase):
    def test_roots_resolve_under_localappdata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            roots_scan = scan_skill_health.derive_workspace_roots(localappdata=tmp)
            roots_gov = skill_requires_governor.derive_workspace_roots(localappdata=tmp)
            for roots in (roots_scan, roots_gov):
                self.assertTrue(roots)
                for root in roots:
                    self.assertIn(tmp, root)
                    self.assertNotIn("Administrator", root)

    def test_empty_localappdata_yields_no_user_roots(self) -> None:
        self.assertEqual(scan_skill_health.derive_workspace_roots(localappdata=""), [])
        self.assertEqual(skill_requires_governor.derive_workspace_roots(localappdata=""), [])

    def test_methodology_root_kept(self) -> None:
        self.assertIn(scan_skill_health.METHODOLOGY_SKILLS_ROOT, scan_skill_health.SKILL_ROOTS)
        self.assertIn(skill_requires_governor.METHODOLOGY_SKILLS_ROOT, skill_requires_governor.DEFAULT_ROOTS)


class TestInstallLocations(unittest.TestCase):
    def test_user_scoped_locations_resolve_from_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            locs = scan_skill_health.derive_install_locations(localappdata=tmp, userprofile=tmp)
            flat = [p for group in locs.values() for p in group]
            self.assertTrue(any(tmp in p for p in flat))
            self.assertFalse(any("Administrator" in p for p in flat))

    def test_non_default_drive_roots_dropped(self) -> None:
        locs = scan_skill_health.derive_install_locations(localappdata="", userprofile="")
        flat = [p for group in locs.values() for p in group]
        for path in flat:
            self.assertFalse(path.startswith(("D:", "G:")))
        self.assertNotIn(r"D:\flutter\bin\flutter.bat", locs["flutter"])
        self.assertNotIn(r"G:\DevTools\flutter\bin\flutter.bat", locs["flutter"])


if __name__ == "__main__":
    unittest.main()
