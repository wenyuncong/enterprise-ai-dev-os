#!/usr/bin/env python3
"""Build and validate the single methodology command catalog.

Curated entries are the only executable commands. Discovered scripts are shown
for coverage and documentation, but never become runnable merely because they
exist on disk.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIG_PATH = Path("scripts/config/methodology-command-catalog.json")
SCRIPT_EXTENSIONS = {".py", ".ps1", ".sh", ".js", ".mjs", ".cjs"}
SCAN_ROOTS = ("scripts", "tools", "skills", "i18n", "bootstrap")
SKIP_PARTS = {
    ".git", ".console", "node_modules", "__pycache__", ".venv", "venv",
    "candidates", "quarantine", "reference", "备用", "dist", "build",
}
ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*(?:\.[a-z0-9-]+)+$")
ALLOWED_RUNTIMES = {"{python}", "{node}", "{git}"}
ALLOWED_TOKENS = ALLOWED_RUNTIMES | {"{repo}"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_config(root: Path) -> dict[str, Any]:
    root = Path(root).resolve()
    config = read_json(root / CONFIG_PATH)
    if not isinstance(config.get("commands"), list):
        raise ValueError("command catalog must contain a commands array")
    if not isinstance(config.get("aliases", {}), dict):
        raise ValueError("command catalog aliases must be an object")
    return config


def iter_script_files(root: Path) -> list[Path]:
    root = Path(root).resolve()
    result: list[Path] = []
    for scan_root in SCAN_ROOTS:
        base = root / scan_root
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in SCRIPT_EXTENSIONS:
                continue
            relative = path.relative_to(root)
            if any(part in SKIP_PARTS for part in relative.parts):
                continue
            result.append(path)
    return sorted(result, key=lambda path: path.relative_to(root).as_posix())


def script_path(entry: dict[str, Any]) -> str:
    for argument in entry.get("command", []):
        if not isinstance(argument, str) or "*" in argument:
            continue
        candidate = Path(argument)
        if candidate.suffix.lower() in SCRIPT_EXTENSIONS and "/" in argument.replace("\\", "/"):
            return argument.replace("\\", "/")
    return ""


def display_command(entry: dict[str, Any]) -> str:
    if entry.get("steps"):
        return " -> ".join(entry["steps"])
    display = {
        "{python}": "python",
        "{node}": "node",
        "{git}": "git",
        "{repo}": ".",
    }
    return " ".join(display.get(argument, argument) for argument in entry.get("command", []))


def curated_entries(config: dict[str, Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for raw in config["commands"]:
        entry = dict(raw)
        entry.update({
            "source": "curated",
            "registered": True,
            "runnable": bool(raw.get("command") or raw.get("steps")),
            "path": script_path(raw),
            "displayCommand": display_command(raw),
            "consoleAction": bool(raw.get("console", {}).get("enabled")),
        })
        entries.append(entry)
    return entries


def source_hash(root: Path, config_path: Path, scripts: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in [config_path, *scripts]:
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def build_catalog(root: Path) -> dict[str, Any]:
    root = Path(root).resolve()
    config_path = root / CONFIG_PATH
    config = load_config(root)
    curated = curated_entries(config)
    covered = {entry["path"] for entry in curated if entry["path"]}
    scripts = iter_script_files(root)
    discovered: list[dict[str, Any]] = []
    for path in scripts:
        relative = path.relative_to(root).as_posix()
        if relative in covered:
            continue
        discovered.append({
            "id": f"discovered.{relative}",
            "title": path.stem.replace("_", " "),
            "group": relative.split("/", 1)[0],
            "description": "Discovered existing automation. Register a reviewed fixed argv before execution.",
            "path": relative,
            "source": "discovered",
            "registered": False,
            "runnable": False,
            "consoleAction": False,
            "displayCommand": relative,
        })
    commands = sorted([*curated, *discovered], key=lambda entry: (entry["group"], entry["source"], entry["id"]))
    registered_count = sum(1 for entry in commands if entry["registered"])
    return {
        "schema_version": "1.0",
        "generated_at": utc_now(),
        "source_hash": source_hash(root, config_path, scripts),
        "aliases": dict(config.get("aliases", {})),
        "summary": {
            "total": len(commands),
            "registered": registered_count,
            "discovered": len(commands) - registered_count,
            "console_actions": sum(1 for entry in commands if entry["consoleAction"]),
            "groups": len({entry["group"] for entry in commands}),
        },
        "commands": commands,
    }


def resolve_command(root: Path, entry: dict[str, Any]) -> list[str]:
    """Resolve only catalog-owned placeholders; never invoke a shell."""
    root = Path(root).resolve()
    runtimes = {
        "{python}": sys.executable,
        "{node}": shutil.which("node") or "node",
        "{git}": shutil.which("git") or "git",
    }
    command = entry.get("command")
    if not isinstance(command, list) or not command:
        raise ValueError(f"command {entry.get('id', '<unknown>')} has no fixed argv")
    resolved: list[str] = []
    for argument in command:
        if not isinstance(argument, str):
            raise ValueError("every command argument must be a string")
        if argument in runtimes:
            resolved.append(runtimes[argument])
        elif argument == "{repo}":
            resolved.append(str(root))
        elif argument.startswith("{") and argument.endswith("}"):
            raise ValueError(f"unsupported command placeholder: {argument}")
        else:
            resolved.append(argument)
    return resolved


def validate_catalog(root: Path) -> list[str]:
    root = Path(root).resolve()
    errors: list[str] = []
    try:
        config = load_config(root)
        catalog = build_catalog(root)
    except Exception as exc:
        return [f"catalog cannot be loaded: {exc}"]
    raw_entries = config["commands"]
    by_id: dict[str, dict[str, Any]] = {}
    for entry in raw_entries:
        action_id = entry.get("id", "")
        if not isinstance(action_id, str) or not ID_PATTERN.fullmatch(action_id):
            errors.append(f"invalid command id: {action_id!r}")
            continue
        if action_id in by_id:
            errors.append(f"duplicate command id: {action_id}")
        by_id[action_id] = entry
        if not entry.get("title") or not entry.get("group") or not entry.get("description"):
            errors.append(f"{action_id}: title, group and description are required")
        has_command = bool(entry.get("command"))
        has_steps = bool(entry.get("steps"))
        if has_command == has_steps:
            errors.append(f"{action_id}: exactly one of command or steps is required")
        if has_command:
            command = entry["command"]
            if not isinstance(command, list) or not all(isinstance(value, str) and value for value in command):
                errors.append(f"{action_id}: command must be a non-empty string array")
                continue
            if command[0] not in ALLOWED_RUNTIMES:
                errors.append(f"{action_id}: command runtime must be one of {sorted(ALLOWED_RUNTIMES)}")
            for argument in command:
                if argument.startswith("{") and argument.endswith("}") and argument not in ALLOWED_TOKENS:
                    errors.append(f"{action_id}: unsupported placeholder {argument}")
                if any(token in argument for token in ("&&", "||", ";", "`", "$(", ">", "<")):
                    errors.append(f"{action_id}: shell syntax is forbidden in fixed argv")
            path = script_path(entry)
            if path and not (root / path).is_file():
                errors.append(f"{action_id}: registered script is missing: {path}")
        console = entry.get("console", {})
        if not isinstance(console, dict):
            errors.append(f"{action_id}: console must be an object")
        elif console.get("enabled"):
            timeout = console.get("timeout")
            if not isinstance(timeout, int) or not 1 <= timeout <= 3600:
                errors.append(f"{action_id}: console timeout must be between 1 and 3600 seconds")
    for action_id, entry in by_id.items():
        for step in entry.get("steps", []):
            if step not in by_id:
                errors.append(f"{action_id}: unknown step {step}")
            elif step == action_id:
                errors.append(f"{action_id}: direct group cycle")
            elif by_id[step].get("steps"):
                errors.append(f"{action_id}: nested groups are not allowed")
    for alias, action_id in config.get("aliases", {}).items():
        if action_id not in by_id:
            errors.append(f"alias {alias} points to unknown command {action_id}")
    if catalog["summary"]["registered"] < 1:
        errors.append("catalog has no registered commands")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and validate the methodology command catalog.")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.project_root).resolve()
    errors = validate_catalog(root)
    if args.check:
        result = {"passed": not errors, "errors": errors}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    catalog = build_catalog(root)
    if args.json:
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
    else:
        for entry in catalog["commands"]:
            if entry["registered"]:
                print(f"{entry['id']:<28} {entry['displayCommand']}")
        print(json.dumps(catalog["summary"], ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
