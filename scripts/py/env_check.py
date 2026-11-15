#!/usr/bin/env python3
"""
env_check.py — Proactive Environment Verification

Detects all development tools, updates the tool registry, and reports gaps.
Run at session start. Run before any task. Run when things "don't work."

Usage:
    python scripts/py/env_check.py              # Check + update registry
    python scripts/py/env_check.py --json       # JSON output
    python scripts/py/env_check.py --quick      # Fast check only (skip version queries)
"""

import io
import json
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime

REGISTRY_PATH = Path(__file__).parent.parent.parent / "tools" / "tool-registry.json"


def _local_app_data() -> str:
    return os.environ.get("LOCALAPPDATA", "")


def derive_win_paths(tool_name: str, localappdata: str | None = None) -> list[str]:
    """Env-derived candidate install locations.

    User-scoped tools resolve from LOCALAPPDATA instead of a fixed profile;
    machine-wide defaults stay below. Non-default drive roots (D:\\, G:\\)
    are intentionally not retained.
    """
    local = localappdata if localappdata is not None else _local_app_data()
    paths: dict[str, list[str]] = {
        "node": [r"C:\Program Files\nodejs\node.exe"],
        "npm": [r"C:\Program Files\nodejs\npm.cmd"],
        "python": [r"C:\Python3*\python.exe"],
        "git": [r"C:\Program Files\Git\bin\git.exe"],
        "java": [r"C:\Program Files\Eclipse Adoptium\*\bin\java.exe"],
        "mysql": [r"C:\Program Files\MySQL\*\bin\mysql.exe"],
        "docker": [
            r"C:\Program Files\Docker\Docker\resources\bin\docker.exe",
            r"C:\Program Files\Docker\Docker\Docker Desktop.exe",
        ],
        "codex": [os.path.join(local, "OpenAI", "Codex", "bin", "*", "codex.exe")] if local else [],
        "flutter": [],  # PATH / registry only; drive-root fallbacks dropped
        "curl": [r"C:\Windows\System32\curl.exe"],
        "playwright": [os.path.join(local, "ms-playwright", "chromium-*", "chrome.exe")] if local else [],
        "edge": [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ],
    }
    return paths.get(tool_name, [])


def _build_tools() -> dict:
    local = _local_app_data()
    cmds = {
        "node": ("node", ["--version"]),
        "npm": ("npm", ["--version"]),
        "python": ("python", ["--version"]),
        "git": ("git", ["--version"]),
        "java": ("java", ["--version"]),
        "mysql": ("mysql", ["--version"]),
        "docker": ("docker", ["--version"]),
        "codex": ("codex", ["--version"]),
        "flutter": ("flutter", ["--version"]),
        "curl": ("curl", ["--version"]),
        "playwright": ("npx.cmd", ["playwright", "--version"]),
        "edge": (None, []),
    }
    return {
        name: {"cmd": cmd, "args": args, "win_paths": derive_win_paths(name, local)}
        for name, (cmd, args) in cmds.items()
    }


TOOLS = _build_tools()


def run_cmd(cmd, args, timeout=10):
    """Run a command and return (success, output, error).

    Success requires the probe to locate the binary AND exit with code 0; a
    non-zero exit is reported as unavailable with stderr in the error field.
    """
    try:
        result = subprocess.run([cmd] + args, capture_output=True, text=True, timeout=timeout)
        output = (result.stdout + result.stderr).strip()
        if result.returncode == 0:
            return True, output, ""
        reason = (result.stderr or result.stdout).strip()
        return False, output, reason or f"exited with code {result.returncode}"
    except FileNotFoundError:
        return False, "", f"{cmd} not found on PATH"
    except subprocess.TimeoutExpired:
        return False, "", f"{cmd} timed out"
    except Exception as e:
        return False, "", str(e)


def find_tool_path(tool_name, known_paths, registry_entry=None):
    """Find tool executable by checking known paths, a stored registry entry, or PATH."""
    import glob
    for pattern in known_paths:
        for found in glob.glob(pattern):
            if os.path.exists(found):
                return found

    if registry_entry and registry_entry.get("path") and os.path.exists(registry_entry["path"]):
        return registry_entry["path"]

    cmd = TOOLS.get(tool_name, {}).get("cmd")
    if cmd:
        finder = "where" if os.name == "nt" else "which"
        try:
            result = subprocess.run([finder, cmd], capture_output=True, text=True)
        except FileNotFoundError:
            return ""
        if result.returncode == 0:
            paths = result.stdout.strip().split("\n")
            if paths:
                return paths[0].strip()
    return ""


def check_tools(quick=False, registry=None, tools=None):
    """Check all tools and return results.

    quick=True skips version queries and reports availability from path
    localization only; otherwise each located binary is probed for its
    version and the probe exit code decides availability.
    """
    results = {}
    tool_map = tools if tools is not None else TOOLS
    reg_tools = (registry or {}).get("tools", {})
    for name, config in tool_map.items():
        success, version, error = False, "", ""
        exe_path = ""
        reg_entry = reg_tools.get(name, {})

        if not quick and config["cmd"]:
            success, version, error = run_cmd(config["cmd"], config["args"])

        if not success and config["win_paths"]:
            exe_path = find_tool_path(name, config["win_paths"], reg_entry)
            if exe_path and not quick:
                success, version, error = run_cmd(exe_path, config["args"])

        if not exe_path:
            exe_path = find_tool_path(name, config["win_paths"], reg_entry)

        if quick:
            success = bool(exe_path)
            version, error = "", ""

        results[name] = {
            "available": success,
            "version": version[:50] if version else "",
            "path": exe_path,
            "error": error[:100] if error else ""
        }
    return results


def load_registry():
    """Load existing registry."""
    if REGISTRY_PATH.exists():
        with open(REGISTRY_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"tools": {}, "_schema": "1.0"}


def save_registry(registry):
    """Save updated registry."""
    registry["last_updated"] = datetime.now().isoformat()
    with open(REGISTRY_PATH, 'w', encoding='utf-8') as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)


def update_registry(results, registry):
    """Update registry with check results."""
    today = datetime.now().strftime("%Y-%m-%d")
    for name, result in results.items():
        if name not in registry["tools"]:
            registry["tools"][name] = {}
        tool = registry["tools"][name]
        if result["available"]:
            tool["version"] = result["version"]
            tool["path"] = result["path"] or tool.get("path", "")
            tool["verified"] = today
        else:
            if "verified" not in tool or not tool.get("verified"):
                tool["path"] = ""
                tool["version"] = ""
                tool["verified"] = ""


def _configure_stdout() -> None:
    """Reconfigure stdout encoding. Kept out of module scope so importing this
    file has no import-time side effect."""
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    except Exception:
        pass


def main():
    _configure_stdout()
    quick = "--quick" in sys.argv
    json_out = "--json" in sys.argv

    if not json_out:
        print("=" * 60)
        print("  ENVIRONMENT CHECK")
        print("=" * 60)

    registry = load_registry()
    results = check_tools(quick=quick, registry=registry)
    update_registry(results, registry)
    save_registry(registry)

    if json_out:
        print(json.dumps(results, indent=2))
        return

    available = 0
    missing = 0
    for name, result in results.items():
        status = "[OK]" if result["available"] else "[MISSING] MISSING"
        version_info = f"({result['version']})" if result["version"] else ""
        print(f"  {status} {name:<15} {version_info}")
        if result["available"]:
            available += 1
        else:
            missing += 1

    print("-" * 60)
    print(f"  Available: {available}  |  Missing: {missing}")
    print(f"  Registry: {REGISTRY_PATH}")
    print("=" * 60)

    if missing > 0:
        print("\n[WARN]  Run the bootstrapper to install missing tools:")
        print("   ai-tool-bootstrapper will auto-install missing tools")
        sys.exit(1)
    else:
        print("\n[OK] All tools available. Ready to work.")
        sys.exit(0)


if __name__ == "__main__":
    main()
