#!/usr/bin/env python3
"""
tool_registry.py — Tool Registry Query & Management

Usage:
    python scripts/py/tool_registry.py list              # List all registered tools
    python scripts/py/tool_registry.py get node          # Get path for specific tool
    python scripts/py/tool_registry.py set node "C:\\path" "v1.0"  # Register a tool
    python scripts/py/tool_registry.py missing            # List missing tools
    python scripts/py/tool_registry.py --json             # JSON output
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

REGISTRY_PATH = Path(__file__).parent.parent.parent / "tools" / "tool-registry.json"


def load(path=REGISTRY_PATH):
    if Path(path).exists():
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"tools": {}, "_schema": "1.0"}


def save(registry, path=REGISTRY_PATH):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)


def cmd_list(registry, json_out=False):
    if json_out:
        print(json.dumps(registry["tools"], indent=2))
        return
    print(f"{'Tool':<20} {'Path':<60} {'Version':<15}")
    print("-" * 95)
    for name, info in sorted(registry["tools"].items()):
        path = info.get("path", "-")[:58]
        ver = info.get("version", "-")[:13]
        print(f"{name:<20} {path:<60} {ver:<15}")


def cmd_get(registry, name, json_out=False):
    tool = registry["tools"].get(name, {})
    if json_out:
        print(json.dumps(tool, indent=2))
        return
    if not tool or not tool.get("path"):
        print(f"❌ {name} not registered or no path known")
        sys.exit(1)
    print(tool["path"])


def cmd_set(registry, name, path, version):
    today = datetime.now().strftime("%Y-%m-%d")
    registry["tools"][name] = {
        "path": path,
        "version": version,
        "installed_by": "ai-tool-bootstrapper",
        "verified": today
    }
    save(registry)
    print(f"✅ Registered: {name} → {path} (v{version})")


def cmd_missing(registry, json_out=False):
    missing = {name: info for name, info in registry["tools"].items()
               if not info.get("path") or not info.get("verified")}
    if json_out:
        print(json.dumps(missing, indent=2))
        return
    if not missing:
        print("✅ All tools registered")
        return
    print(f"❌ {len(missing)} tools missing:")
    for name, info in missing.items():
        note = info.get("_note", "")
        print(f"   {name}: {note or 'not installed'}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tool_registry.py",
                                     description="Query and manage the local tool registry.")
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("list", help="List all registered tools")
    p_get = sub.add_parser("get", help="Get path for a specific tool")
    p_get.add_argument("name")
    p_set = sub.add_parser("set", help="Register a tool")
    p_set.add_argument("name")
    p_set.add_argument("path")
    p_set.add_argument("version")
    sub.add_parser("missing", help="List tools missing a path or verification")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2

    registry = load()
    if args.command == "list":
        cmd_list(registry, args.json)
    elif args.command == "get":
        cmd_get(registry, args.name, args.json)
    elif args.command == "set":
        cmd_set(registry, args.name, args.path, args.version)
    elif args.command == "missing":
        cmd_missing(registry, args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
