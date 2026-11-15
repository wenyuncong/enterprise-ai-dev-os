#!/usr/bin/env python3
"""Focused regression tests for env_check command probing.

The availability verdict must honor the probe's exit code: a located binary
whose version probe exits non-zero is not available. FileNotFoundError and
timeout remain the not-found / not-running cases.

Second round: --quick must skip version queries and localize paths only;
user-scoped install paths must derive from LOCALAPPDATA instead of a fixed
Administrator profile; stdout reconfiguration must stay in main() so importing
the module has no side effect.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import env_check  # noqa: E402


class TestRunCmdExitCode(unittest.TestCase):
    def test_zero_exit_is_available(self) -> None:
        ok, output, error = env_check.run_cmd(sys.executable, ["-c", "pass"])
        self.assertTrue(ok)
        self.assertEqual(error, "")

    def test_nonzero_exit_is_not_available(self) -> None:
        ok, _output, error = env_check.run_cmd(
            sys.executable, ["-c", "import sys; sys.exit(1)"]
        )
        self.assertFalse(ok)
        self.assertNotEqual(error, "")

    def test_missing_command_is_not_found(self) -> None:
        ok, _output, error = env_check.run_cmd("definitely-not-installed-bin-xyz", [])
        self.assertFalse(ok)
        self.assertIn("not found", error)


class TestQuickMode(unittest.TestCase):
    def test_quick_does_not_run_version_probe(self) -> None:
        calls: list[tuple[str, list[str]]] = []

        def fake_run_cmd(cmd, args, timeout=10):
            calls.append((cmd, args))
            return True, "v-test", ""

        original = env_check.run_cmd
        env_check.run_cmd = fake_run_cmd
        try:
            tools = {"demo": {"cmd": "python", "args": ["--version"], "win_paths": []}}
            results = env_check.check_tools(quick=True, tools=tools)
        finally:
            env_check.run_cmd = original

        self.assertEqual(calls, [])
        self.assertEqual(results["demo"]["version"], "")

    def test_full_mode_runs_version_probe(self) -> None:
        calls: list[tuple[str, list[str]]] = []

        def fake_run_cmd(cmd, args, timeout=10):
            calls.append((cmd, args))
            return True, "v-test", ""

        original = env_check.run_cmd
        env_check.run_cmd = fake_run_cmd
        try:
            tools = {"demo": {"cmd": "python", "args": ["--version"], "win_paths": []}}
            env_check.check_tools(quick=False, tools=tools)
        finally:
            env_check.run_cmd = original

        self.assertEqual(calls, [("python", ["--version"])])


class TestEnvDerivedPaths(unittest.TestCase):
    def test_user_scoped_paths_resolve_from_localappdata(self) -> None:
        paths = env_check.derive_win_paths("codex", localappdata=r"C:\tmp\local")
        self.assertTrue(any("C:\\tmp\\local" in p for p in paths))
        self.assertFalse(any("Administrator" in p for p in paths))

    def test_non_default_drive_roots_dropped(self) -> None:
        flutter = env_check.derive_win_paths("flutter", localappdata=r"C:\tmp\local")
        self.assertEqual(flutter, [])
        for path in flutter:
            self.assertFalse(path.startswith(("D:", "G:")))

    def test_missing_localappdata_skips_user_paths(self) -> None:
        self.assertEqual(env_check.derive_win_paths("playwright", localappdata=""), [])

    def test_registry_entry_is_a_valid_path_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "tool.exe"
            marker.write_text("", encoding="utf-8")
            registry_entry = {"path": str(marker), "version": "1.0", "verified": "today"}
            found = env_check.find_tool_path("demo", [], registry_entry)
            self.assertEqual(found, str(marker))


class TestNoImportSideEffect(unittest.TestCase):
    def test_stdout_reconfigure_inside_main_only(self) -> None:
        src = Path(env_check.__file__).read_text(encoding="utf-8")
        for line in src.splitlines():
            if line.startswith("sys.stdout") and "=" in line:
                self.fail(f"module-level stdout side effect: {line!r}")


if __name__ == "__main__":
    unittest.main()
