#!/usr/bin/env python3
"""Fixed-action execution and workspace evidence for the local console.

Only curated command IDs are accepted. The runner uses argv arrays without a
shell, serializes jobs in the shared workspace, and keeps complete log files.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from methodology_command_catalog import (
    build_catalog,
    display_command,
    load_config,
    resolve_command,
)

TERMINAL_STATES = {"passed", "failed", "timeout", "interrupted"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def public_job(job: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(job, ensure_ascii=False))


def run_git(root: Path, arguments: list[str], timeout: int = 15) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [shutil.which("git") or "git", *arguments],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def workspace_snapshot(root: Path) -> dict[str, Any]:
    """Read one consistent Git snapshot without five sequential child processes."""
    root = Path(root).resolve()
    status_result = run_git(
        root,
        ["-c", "core.quotepath=false", "status", "--porcelain=v2", "--branch", "--untracked-files=all"],
    )
    headers: dict[str, str] = {}
    changes: list[str] = []
    for line in status_result.stdout.splitlines():
        if line.startswith("# branch."):
            key, _, value = line[2:].partition(" ")
            headers[key] = value
        elif line.strip():
            changes.append(line)
    remote_result = run_git(root, ["remote", "-v"])
    remotes: dict[str, str] = {}
    for line in remote_result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            remotes.setdefault(parts[0], parts[1])
    upstream = headers.get("branch.upstream", "")
    ahead = behind = None
    divergence = headers.get("branch.ab", "").split()
    if len(divergence) == 2 and divergence[0].startswith("+") and divergence[1].startswith("-"):
        ahead, behind = int(divergence[0][1:]), int(divergence[1][1:])
    branch = headers.get("branch.head", "")
    head = headers.get("branch.oid", "")
    return {
        "root": str(root),
        "branch": "(detached)" if branch == "(detached)" else branch or "(unknown)",
        "head": "" if head == "(initial)" else head,
        "upstream": upstream,
        "ahead": ahead,
        "behind": behind,
        "dirty_count": len(changes),
        "untracked_count": sum(1 for line in changes if line.startswith("? ")),
        "changes": changes[:200],
        "changes_truncated": len(changes) > 200,
        "remotes": [{"name": name, "url": url} for name, url in sorted(remotes.items())],
        "git_available": status_result.returncode == 0,
        "checked_at": utc_now(),
    }


def workspace_audit(root: Path) -> dict[str, Any]:
    snapshot = workspace_snapshot(root)
    temporary_markers = (".log", ".tmp", ".bak", ".pyc", ".swp")
    candidates = []
    for line in snapshot["changes"]:
        path = line[2:] if line.startswith("? ") else line.rsplit("\t", 1)[-1]
        path = path.split(" -> ", 1)[-1].strip().strip('"')
        if line.startswith("? ") and path.lower().endswith(temporary_markers):
            candidates.append(path)
    return {
        **snapshot,
        "temporary_candidates": candidates,
        "scope_warning": "Review ownership before staging. No cleanup, staging, commit, merge, or push was performed.",
        "allowed_follow_up": ["Review exact paths", "Stage exact task-owned files", "Use the approved delivery flow"],
    }


class ActionError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class ActionRunner:
    def __init__(self, root: Path, runtime_dir: Path | None = None):
        self.root = Path(root).resolve()
        self.runtime_dir = Path(runtime_dir) if runtime_dir else self.root / ".console" / "command-center"
        self.jobs_dir = self.runtime_dir / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.jobs_path = self.runtime_dir / "jobs.json"
        self.audit_path = self.runtime_dir / "audit.jsonl"
        self._lock = threading.RLock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._threads: dict[str, threading.Thread] = {}
        self._processes: dict[str, subprocess.Popen[str]] = {}
        self._active_job_id = ""
        self._closed = False
        self._load_jobs()

    def _load_jobs(self) -> None:
        if not self.jobs_path.exists():
            return
        try:
            records = json.loads(self.jobs_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        for job in records:
            if job.get("status") in {"queued", "running"}:
                job["status"] = "interrupted"
                job["ended_at"] = utc_now()
                job["error"] = "The server restarted while this job was active."
            self._jobs[job["id"]] = job
        self._save_jobs()

    def _save_jobs(self) -> None:
        with self._lock:
            records = sorted(self._jobs.values(), key=lambda job: job["created_at"], reverse=True)[:200]
            temp = self.jobs_path.with_suffix(".tmp")
            temp.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp, self.jobs_path)

    def _audit(self, event: str, job: dict[str, Any]) -> None:
        record = {
            "event": event,
            "at": utc_now(),
            "job_id": job["id"],
            "action_id": job["action_id"],
            "status": job["status"],
            "exit_code": job.get("exit_code"),
        }
        with self.audit_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _entries(self) -> dict[str, dict[str, Any]]:
        config = load_config(self.root)
        return {entry["id"]: entry for entry in config["commands"]}

    def start(self, action_id: str, confirm: bool = False) -> dict[str, Any]:
        with self._lock:
            if self._closed:
                raise ActionError(503, "The action runner is shutting down.")
            entries = self._entries()
            entry = entries.get(action_id)
            if not entry or not entry.get("console", {}).get("enabled"):
                raise ActionError(404, f"Unknown or disabled console action: {action_id}")
            if entry.get("console", {}).get("requiresConfirmation") and not confirm:
                raise ActionError(409, "This action requires explicit confirmation.")
            if self._active_job_id:
                active = self._jobs[self._active_job_id]
                raise ActionError(409, f"Another action is running: {active['action_id']} ({active['id']})")
            job_id = f"job_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}_{uuid.uuid4().hex[:8]}"
            job = {
                "id": job_id,
                "action_id": action_id,
                "title": entry["title"],
                "status": "queued",
                "created_at": utc_now(),
                "started_at": None,
                "ended_at": None,
                "exit_code": None,
                "current_step": "",
                "steps": [],
                "log_file": f"jobs/{job_id}.log",
                "error": "",
            }
            self._jobs[job_id] = job
            self._active_job_id = job_id
            self._save_jobs()
            self._audit("job_started", job)
            thread = threading.Thread(target=self._run_job, args=(job_id, entry), daemon=True)
            self._threads[job_id] = thread
            thread.start()
            return public_job(job)

    def _append_log(self, job: dict[str, Any], text: str) -> None:
        path = self.runtime_dir / job["log_file"]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="") as stream:
            stream.write(text)
            stream.flush()

    def _set_job(self, job_id: str, **updates: Any) -> None:
        with self._lock:
            self._jobs[job_id].update(updates)
            self._save_jobs()

    def _run_job(self, job_id: str, entry: dict[str, Any]) -> None:
        job = self._jobs[job_id]
        self._set_job(job_id, status="running", started_at=utc_now())
        self._append_log(job, f"COMMAND_CENTER_JOB={job_id}\nCOMMAND_CENTER_ACTION={entry['id']}\n")
        step_ids = entry.get("steps") or [entry["id"]]
        entries = self._entries()
        overall_status = "passed"
        overall_exit = 0
        deadline = time.monotonic() + entry.get("console", {}).get("timeout", 300)
        for step_id in step_ids:
            step = entries[step_id]
            remaining = max(1, int(deadline - time.monotonic()))
            timeout = min(step.get("console", {}).get("timeout", remaining), remaining)
            self._set_job(job_id, current_step=step_id)
            result = self._execute_step(job, step, timeout)
            with self._lock:
                self._jobs[job_id]["steps"].append(result)
                self._save_jobs()
            if result["exit_code"] != 0:
                overall_exit = result["exit_code"]
                overall_status = "timeout" if result["status"] == "timeout" else "failed"
                break
        if time.monotonic() > deadline and overall_status == "passed" and len(job["steps"]) < len(step_ids):
            overall_status = "timeout"
            overall_exit = 124
        final_step = ""
        self._set_job(
            job_id,
            status=overall_status,
            exit_code=overall_exit,
            current_step=final_step,
            ended_at=utc_now(),
            error="" if overall_status == "passed" else f"Action ended with {overall_status}; inspect the complete log.",
        )
        self._append_log(job, f"\nCOMMAND_CENTER_JOB_STATUS={overall_status}\nCOMMAND_CENTER_JOB_EXIT={overall_exit}\n")
        with self._lock:
            self._audit("job_finished", self._jobs[job_id])
            self._processes.pop(job_id, None)
            self._active_job_id = ""
            self._save_jobs()

    def _execute_step(self, job: dict[str, Any], step: dict[str, Any], timeout: int) -> dict[str, Any]:
        started = time.monotonic()
        argv = resolve_command(self.root, step)
        header = f"\nCOMMAND_CENTER_STEP={step['id']}\nCOMMAND_CENTER_ARGV={display_command(step)}\n"
        self._append_log(job, header)
        process: subprocess.Popen[str] | None = None
        reader: threading.Thread | None = None
        timed_out = False
        try:
            process = subprocess.Popen(
                argv,
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
                start_new_session=os.name != "nt",
            )
            with self._lock:
                self._processes[job["id"]] = process

            def stream_output() -> None:
                assert process is not None and process.stdout is not None
                for line in process.stdout:
                    self._append_log(job, line)

            reader = threading.Thread(target=stream_output, daemon=True)
            reader.start()
            try:
                exit_code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                self._append_log(job, f"COMMAND_CENTER_STEP_TIMEOUT={timeout}\n")
                self._terminate(process)
                process.wait(timeout=10)
                exit_code = 124
            if reader:
                reader.join(timeout=10)
            if process.stdout:
                process.stdout.close()
        except Exception as exc:
            self._append_log(job, f"COMMAND_CENTER_EXECUTION_ERROR={type(exc).__name__}: {exc}\n")
            exit_code = 1
        finally:
            with self._lock:
                self._processes.pop(job["id"], None)
        status = "timeout" if timed_out else ("passed" if exit_code == 0 else "failed")
        result = {
            "id": step["id"],
            "status": status,
            "exit_code": exit_code,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
        self._append_log(job, f"COMMAND_CENTER_STEP_STATUS={status}\nCOMMAND_CENTER_STEP_EXIT={exit_code}\n")
        return result

    @staticmethod
    def _terminate(process: subprocess.Popen[str]) -> None:
        if process.poll() is not None:
            return
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    capture_output=True,
                    timeout=10,
                    check=False,
                )
            else:
                os.killpg(process.pid, signal.SIGTERM)
        except (OSError, subprocess.SubprocessError):
            process.terminate()

    def get_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise ActionError(404, f"Unknown job: {job_id}")
            return public_job(self._jobs[job_id])

    def list_jobs(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            records = sorted(self._jobs.values(), key=lambda job: job["created_at"], reverse=True)
            return [public_job(job) for job in records[:limit]]

    def read_log(self, job_id: str, offset: int = 0, limit: int = 131072) -> dict[str, Any]:
        job = self.get_job(job_id)
        path = (self.runtime_dir / job["log_file"]).resolve()
        if self.runtime_dir.resolve() not in path.parents:
            raise ActionError(400, "Invalid log path")
        offset = max(0, int(offset))
        limit = min(max(1, int(limit)), 262144)
        size = path.stat().st_size if path.exists() else 0
        with path.open("rb") as stream:
            stream.seek(offset)
            data = stream.read(limit)
        return {
            "job_id": job_id,
            "offset": offset,
            "next_offset": offset + len(data),
            "size": size,
            "has_more": offset + len(data) < size,
            "text": data.decode("utf-8", errors="replace"),
        }

    def log_path(self, job_id: str) -> Path:
        job = self.get_job(job_id)
        path = (self.runtime_dir / job["log_file"]).resolve()
        if self.runtime_dir.resolve() not in path.parents or not path.is_file():
            raise ActionError(404, "Log file not found")
        return path

    def overview(self) -> dict[str, Any]:
        catalog = build_catalog(self.root)
        actions = [
            {
                "id": entry["id"],
                "title": entry["title"],
                "group": entry["group"],
                "description": entry["description"],
                "requiresConfirmation": bool(entry.get("console", {}).get("requiresConfirmation")),
            }
            for entry in catalog["commands"]
            if entry["consoleAction"]
        ]
        return {
            "workspace": workspace_snapshot(self.root),
            "catalog": catalog["summary"],
            "source_hash": catalog["source_hash"],
            "actions": actions,
            "jobs": self.list_jobs(20),
            "server_time": utc_now(),
        }

    def close(self) -> None:
        with self._lock:
            self._closed = True
            processes = list(self._processes.values())
            threads = list(self._threads.values())
        for process in processes:
            self._terminate(process)
        for thread in threads:
            thread.join(timeout=10)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only workspace commands used by the unified catalog.")
    parser.add_argument("command", choices=["workspace-status", "workspace-audit"])
    parser.add_argument("--project-root", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project_root).resolve() if args.project_root else Path(__file__).resolve().parents[2]
    result = workspace_snapshot(root) if args.command == "workspace-status" else workspace_audit(root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["git_available"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
