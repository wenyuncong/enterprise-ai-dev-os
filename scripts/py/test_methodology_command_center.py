#!/usr/bin/env python3
"""Focused regressions for the unified methodology command center."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "py"))

from methodology_command_catalog import build_catalog, resolve_command, validate_catalog  # noqa: E402
from methodology_command_dashboard import render_pages  # noqa: E402
from methodology_console_actions import ActionError, ActionRunner, workspace_audit, workspace_snapshot  # noqa: E402
from methodology_knowledge_server import create_server  # noqa: E402


def write_config(root: Path, entries: list[dict]) -> None:
    config = root / "scripts" / "config" / "methodology-command-catalog.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"version": 1, "aliases": {}, "commands": entries}), encoding="utf-8")


def command_entry(action_id: str, source: str, *, confirm: bool = False, timeout: int = 10) -> dict:
    return {
        "id": action_id,
        "title": action_id,
        "group": "测试",
        "description": "Focused test action",
        "command": ["{python}", "-c", source],
        "console": {"enabled": True, "timeout": timeout, "requiresConfirmation": confirm},
    }


class CatalogTests(unittest.TestCase):
    def test_repository_catalog_is_valid_and_covers_critical_groups(self) -> None:
        self.assertEqual(validate_catalog(ROOT), [])
        catalog = build_catalog(ROOT)
        ids = {entry["id"] for entry in catalog["commands"] if entry["registered"]}
        self.assertTrue({"workspace.status", "workspace.fetch", "env.check", "knowledge.update", "audit.all", "test.all"} <= ids)
        self.assertGreaterEqual(catalog["summary"]["registered"], 20)

    def test_discovered_scripts_are_not_implicitly_executable(self) -> None:
        catalog = build_catalog(ROOT)
        discovered = [entry for entry in catalog["commands"] if not entry["registered"]]
        self.assertTrue(discovered)
        self.assertTrue(all(not entry["runnable"] for entry in discovered))
        self.assertIn("tools/deploy.ps1", {entry["path"] for entry in discovered})

    def test_curated_commands_resolve_to_fixed_argv(self) -> None:
        catalog = build_catalog(ROOT)
        entry = next(item for item in catalog["commands"] if item["id"] == "audit.methodology")
        argv = resolve_command(ROOT, entry)
        self.assertIsInstance(argv, list)
        self.assertTrue(argv[0])
        self.assertIn("--project-root", argv)
        self.assertNotIn("shell=True", argv)

    def test_generated_pages_keep_details_and_execution_separate(self) -> None:
        pages = render_pages(build_catalog(ROOT))
        self.assertEqual(set(pages), {"index.html", "commands.html", "console.html"})
        self.assertIn("CLI 命令详情", pages["commands.html"])
        self.assertIn("研发控制台", pages["console.html"])
        self.assertIn("__CONSOLE_SESSION_TOKEN__", pages["console.html"])
        self.assertNotIn(str(ROOT), pages["console.html"])

    def test_generated_inline_javascript_passes_node_syntax_check(self) -> None:
        node = shutil.which("node")
        self.assertTrue(node, "Node.js is required for generated-page syntax checks")
        for name, content in render_pages(build_catalog(ROOT)).items():
            scripts = re.findall(r"<script>([\s\S]*?)</script>", content)
            if not scripts:
                continue
            with self.subTest(page=name):
                    completed = subprocess.run(
                        [node, "--check", "-"],
                        input="\n".join(scripts),
                        text=True,
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual(completed.returncode, 0, completed.stderr)


class WorkspaceSnapshotTests(unittest.TestCase):
    def test_porcelain_v2_reads_git_state_with_two_commands(self) -> None:
        status = """# branch.oid abc123
# branch.head main
# branch.upstream origin/main
# branch.ab +2 -1
1 M. N... 100644 100644 100644 aaa bbb tracked.txt
? scratch.log
? notes.txt
"""
        remotes = "origin\thttps://example.invalid/repo.git (fetch)\norigin\thttps://example.invalid/repo.git (push)\n"
        with mock.patch(
            "methodology_console_actions.run_git",
            side_effect=[
                subprocess.CompletedProcess(["git", "status"], 0, stdout=status, stderr=""),
                subprocess.CompletedProcess(["git", "remote"], 0, stdout=remotes, stderr=""),
            ],
        ) as run:
            snapshot = workspace_snapshot(ROOT)
        self.assertEqual(run.call_count, 2)
        self.assertIn("--porcelain=v2", run.call_args_list[0].args[1])
        self.assertEqual(snapshot["head"], "abc123")
        self.assertEqual(snapshot["branch"], "main")
        self.assertEqual((snapshot["ahead"], snapshot["behind"]), (2, 1))
        self.assertEqual(snapshot["dirty_count"], 3)
        self.assertEqual(snapshot["untracked_count"], 2)

    def test_workspace_audit_recognizes_v2_untracked_paths(self) -> None:
        status = "# branch.oid abc123\n# branch.head main\n? scratch.log\n? notes.txt\n"
        with mock.patch(
            "methodology_console_actions.run_git",
            side_effect=[
                subprocess.CompletedProcess(["git", "status"], 0, stdout=status, stderr=""),
                subprocess.CompletedProcess(["git", "remote"], 0, stdout="", stderr=""),
            ],
        ):
            audit = workspace_audit(ROOT)
        self.assertEqual(audit["temporary_candidates"], ["scratch.log"])


class ActionRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="methodology-actions-")
        self.root = Path(self.temp.name)
        write_config(self.root, [
            command_entry("test.safe", "print('safe-ok')"),
            command_entry("test.fail", "import sys; print('expected-failure'); sys.exit(7)"),
            command_entry("test.confirm", "print('confirmed')", confirm=True),
            command_entry("test.slow", "import time; print('started', flush=True); time.sleep(5)", timeout=1),
        ])
        self.runner = ActionRunner(self.root)

    def tearDown(self) -> None:
        self.runner.close()
        self.temp.cleanup()

    def wait(self, job_id: str) -> dict:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            job = self.runner.get_job(job_id)
            if job["status"] in {"passed", "failed", "timeout", "interrupted"}:
                return job
            time.sleep(0.05)
        self.fail(f"job did not finish: {job_id}")

    def test_async_job_returns_real_exit_code_and_complete_log(self) -> None:
        job = self.runner.start("test.safe")
        result = self.wait(job["id"])
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["exit_code"], 0)
        log = self.runner.read_log(job["id"])
        self.assertIn("safe-ok", log["text"])
        self.assertGreater(log["next_offset"], 0)

    def test_nonzero_exit_is_not_reported_as_success(self) -> None:
        job = self.runner.start("test.fail")
        result = self.wait(job["id"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["exit_code"], 7)
        self.assertIn("expected-failure", self.runner.read_log(job["id"])["text"])

    def test_confirmation_and_unknown_action_are_enforced(self) -> None:
        with self.assertRaises(ActionError) as unknown:
            self.runner.start("not.registered")
        self.assertEqual(unknown.exception.status, 404)
        with self.assertRaises(ActionError) as confirmation:
            self.runner.start("test.confirm")
        self.assertEqual(confirmation.exception.status, 409)
        result = self.wait(self.runner.start("test.confirm", confirm=True)["id"])
        self.assertEqual(result["status"], "passed")

    def test_timeout_is_visible(self) -> None:
        result = self.wait(self.runner.start("test.slow")["id"])
        self.assertEqual(result["status"], "timeout")
        self.assertNotEqual(result["exit_code"], 0)


class ServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="methodology-server-")
        self.root = Path(self.temp.name)
        write_config(self.root, [command_entry("test.safe", "print('server-safe-ok')", timeout=30)])
        knowledge = self.root / "knowledge"
        knowledge.mkdir()
        (knowledge / "index.html").write_text("index", encoding="utf-8")
        (knowledge / "console.html").write_text(
            "<html><body>研发控制台<script>const token='__CONSOLE_SESSION_TOKEN__';</script></body></html>",
            encoding="utf-8",
        )
        self.server = create_server(self.root, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.token = self.server.console_token

    def tearDown(self) -> None:
        self.server.action_runner.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.temp.cleanup()

    def request(self, path: str, *, token: str | None = None, origin: str | None = None, payload: dict | None = None) -> tuple[int, bytes]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(self.base + path, data=data, method="POST" if data else "GET")
        if token:
            req.add_header("X-Console-Token", token)
        if origin:
            req.add_header("Origin", origin)
        if data:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    def test_loopback_token_and_origin_are_required(self) -> None:
        status, _ = self.request("/api/overview")
        self.assertEqual(status, 403)
        status, body = self.request("/api/overview", token=self.token)
        self.assertEqual(status, 200)
        self.assertIn("catalog", json.loads(body))
        status, _ = self.request(
            "/api/actions", token=self.token, origin="https://attacker.invalid", payload={"actionId": "test.safe"}
        )
        self.assertEqual(status, 403)
        status, _ = self.request(
            "/api/actions", token=self.token, origin=self.base, payload={"actionId": "not.registered"}
        )
        self.assertEqual(status, 404)

    def test_console_token_is_runtime_only_and_action_log_round_trips(self) -> None:
        status, body = self.request("/console.html")
        self.assertEqual(status, 200)
        text = body.decode("utf-8")
        self.assertIn(self.token, text)
        self.assertNotIn("__CONSOLE_SESSION_TOKEN__", text)
        status, body = self.request(
            "/api/actions", token=self.token, origin=self.base, payload={"actionId": "test.safe"}
        )
        self.assertEqual(status, 202)
        job_id = json.loads(body)["job"]["id"]
        deadline = time.monotonic() + 35
        job = {"status": "unknown"}
        while time.monotonic() < deadline:
            status, body = self.request(f"/api/jobs/{job_id}", token=self.token)
            job = json.loads(body)["job"]
            if job["status"] in {"passed", "failed", "timeout"}:
                break
            time.sleep(0.05)
        self.assertEqual(job["status"], "passed")
        status, body = self.request(f"/api/jobs/{job_id}/log", token=self.token)
        self.assertEqual(status, 200)
        self.assertIn("server-safe-ok", json.loads(body)["text"])
        status, body = self.request(f"/api/jobs/{job_id}/download", token=self.token)
        self.assertEqual(status, 200)
        self.assertIn(b"server-safe-ok", body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
