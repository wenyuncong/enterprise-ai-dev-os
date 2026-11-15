#!/usr/bin/env python3
"""Second-round regression: collect and aggregate gate lists must align.

aggregate_evidence reads cached collect evidence; every gate key it checks
must be produced by collect_evidence, otherwise a cached run fails closed
with a spurious `missing` verdict.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import aggregate_evidence  # noqa: E402
import collect_evidence  # noqa: E402


class TestGateAlignment(unittest.TestCase):
    def test_every_aggregate_gate_key_is_collected(self) -> None:
        collected = {c["key"] for c in collect_evidence.CHECKS}
        for gate in aggregate_evidence.GATES:
            self.assertIn(gate["key"], collected, f"collect does not produce {gate['key']}")

    def test_skill_health_collect_check_exists(self) -> None:
        skill = next((c for c in collect_evidence.CHECKS if c["key"] == "skill_health"), None)
        self.assertIsNotNone(skill)
        self.assertEqual(skill["script"], "scripts/py/audit_skill_health.py")


def _write_run(root: Path, checks: list[dict]) -> None:
    run_dir = root / "evidence" / "runs" / "20260101-000000"
    run_dir.mkdir(parents=True)
    (run_dir / "evidence.json").write_text(
        json.dumps({"checks": checks}), encoding="utf-8"
    )


def _pass_checks(exclude: set[str] | None = None) -> list[dict]:
    exclude = exclude or set()
    return [
        {"key": gate["key"], "status": "pass", "exitCode": 0}
        for gate in aggregate_evidence.GATES
        if gate["key"] not in exclude
    ]


class TestCachedAggregate(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_missing_skill_health_cached_run_fails_closed(self) -> None:
        _write_run(self.tmp, _pass_checks(exclude={"skill_health"}))
        rc = aggregate_evidence.main(["--project-root", str(self.tmp), "--json"])
        self.assertEqual(rc, 1)

    def test_all_gates_present_cached_run_passes(self) -> None:
        _write_run(self.tmp, _pass_checks())
        rc = aggregate_evidence.main(["--project-root", str(self.tmp), "--json"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
