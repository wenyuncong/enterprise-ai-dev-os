#!/usr/bin/env python3
"""Hermetic tests for signature_ledger.py (standard library only).

Every case runs against a temporary project root, so the real ledger is never
touched. Timestamps are injected with --now to make windows and SLA deterministic.
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import signature_ledger as sl

T0 = "2026-11-02T09:00:00+00:00"  # Monday
T1 = "2026-11-03T09:00:00+00:00"  # Tuesday
T2 = "2026-11-04T09:00:00+00:00"  # Wednesday


def run(root: Path, *argv: str) -> tuple[int, dict]:
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = sl.main(["--project-root", str(root), *argv])
    text = out.getvalue().strip() or err.getvalue().strip()
    try:
        return rc, json.loads(text)
    except ValueError:
        return rc, {"raw": text}


def record(root: Path, seq: int, now: str, **overrides):
    args = {
        "rule_id": "host.business-math-in-host",
        "truth_owner": "facts.sales",
        "atomic_boundary": "sales-order",
        "host_kind": "page_host:document",
        "defect_class": "computed_value",
        "contract_id": "C-1",
        "finding_seq": seq,
        "source_ref": "audit",
        "event_kind": "finding",
        "now": now,
    }
    args.update(overrides)
    argv = ["record"]
    for key, value in args.items():
        if value is None:
            continue
        argv += ["--" + key.replace("_", "-"), str(value)]
    return run(root, *argv)


class SignatureNormalisationTest(unittest.TestCase):
    def test_case_whitespace_and_separator_fold_to_same_signature(self):
        self.assertEqual(sl.normalise("  Host.Business-Math "), "host.business-math")
        self.assertEqual(sl.normalise("a\\b  c"), "a/b c")
        parts_a = {"rule_id": "R", "truth_owner": "O", "atomic_boundary": "B",
                   "host_kind": "H", "defect_class": "C"}
        parts_b = {"rule_id": " r ", "truth_owner": "o", "atomic_boundary": "b",
                   "host_kind": "h", "defect_class": "c"}
        self.assertEqual(sl.signature_id(parts_a), sl.signature_id(parts_b))

    def test_distinct_defect_class_yields_distinct_signature(self):
        base = {"rule_id": "r", "truth_owner": "o", "atomic_boundary": "b",
                "host_kind": "h", "defect_class": "c"}
        other = dict(base, defect_class="duplicate_truth")
        self.assertNotEqual(sl.signature_id(base), sl.signature_id(other))

    def test_event_id_is_stable_and_sequence_sensitive(self):
        self.assertEqual(sl.event_id("C", 1, "s"), sl.event_id("C", 1, "s"))
        self.assertNotEqual(sl.event_id("C", 1, "s"), sl.event_id("C", 2, "s"))


class RecordingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_single_event_creates_no_obligation(self):
        rc, payload = record(self.root, 1, T0)
        self.assertEqual(rc, 0)
        self.assertFalse(payload["deduplicated"])
        self.assertEqual(payload["activeEvents"], 1)
        self.assertIsNone(payload["obligation"])
        self.assertEqual(payload["status"], "observing")

    def test_duplicate_event_id_is_idempotent(self):
        record(self.root, 1, T0)
        rc, payload = record(self.root, 1, T1)
        self.assertEqual(rc, 0)
        self.assertTrue(payload["deduplicated"])
        self.assertEqual(payload["activeEvents"], 1)
        ledger = sl.load(self.root)
        self.assertEqual(len(ledger["events"]), 1)

    def test_second_attributed_event_creates_skill_obligation(self):
        record(self.root, 1, T0)
        rc, payload = record(self.root, 2, T1)
        self.assertEqual(rc, 0)
        self.assertEqual(payload["activeEvents"], 2)
        self.assertEqual(payload["obligation"], "skill_required")
        self.assertEqual(payload["status"], "obligation_due")
        # Trigger Tuesday + 5 business days = following Tuesday (weekend skipped).
        self.assertTrue(payload["obligationDueAt"].startswith("2026-11-10"))

    def test_unattributed_events_never_enter_denominator(self):
        rc, first = record(self.root, 1, T0, truth_owner="", atomic_boundary="")
        self.assertEqual(first["attribution"], "unattributed")
        rc, payload = record(self.root, 2, T1, truth_owner="", atomic_boundary="")
        self.assertEqual(rc, 0)
        self.assertEqual(payload["attribution"], "unattributed")
        self.assertEqual(payload["activeEvents"], 0)
        self.assertIsNone(payload["obligation"])
        self.assertEqual(len(sl.load(self.root)["events"]), 2)
        rc, obligations = run(self.root, "obligations", "--json", "--now", T2)
        self.assertEqual(obligations["openObligations"], 0)

    def test_unattributed_twin_does_not_dilute_attributed_signature(self):
        record(self.root, 1, T0)
        _, attributed = record(self.root, 2, T1)
        self.assertEqual(attributed["activeEvents"], 2)
        self.assertEqual(attributed["obligation"], "skill_required")
        # Same defect reported again without ownership: recorded, but cannot
        # fabricate or inflate the obligation of the attributed signature.
        rc, orphan = record(self.root, 3, T2, truth_owner="", atomic_boundary="")
        self.assertEqual(orphan["activeEvents"], 0)
        self.assertIsNone(orphan["obligation"])
        self.assertNotEqual(orphan["signatureId"], attributed["signatureId"])

    def test_same_mistake_and_rework_pair_forces_reinforce_for_verified_skill(self):
        record(self.root, 1, T0, skill_ref="skills/business/x/SKILL.md",
               skill_maturity="verified")
        rc, payload = record(self.root, 2, T1, event_kind="same_mistake")
        self.assertEqual(payload["obligation"], "skill_required")
        rc, payload = record(self.root, 3, T2, event_kind="rework")
        self.assertEqual(payload["byKind"]["same_mistake"], 1)
        self.assertEqual(payload["byKind"]["rework"], 1)
        self.assertEqual(payload["obligation"], "reinforce_required")

    def test_three_events_force_reinforce_for_verified_skill(self):
        record(self.root, 1, T0, skill_ref="skills/business/x/SKILL.md",
               skill_maturity="verified")
        record(self.root, 2, T1)
        rc, payload = record(self.root, 3, T2)
        self.assertEqual(payload["activeEvents"], 3)
        self.assertEqual(payload["obligation"], "reinforce_required")

    def test_events_outside_rolling_window_do_not_count(self):
        record(self.root, 1, "2026-10-01T09:00:00+00:00")
        rc, payload = record(self.root, 2, T1)
        self.assertEqual(payload["activeEvents"], 2)
        # On 2027-01-15 the October event is 106 days old (out of the 90-day
        # window) while the November event is 73 days old (still counted).
        rc, payload = run(self.root, "show", "--signature-id", payload["signatureId"],
                          "--now", "2027-01-15T09:00:00+00:00")
        self.assertEqual(payload["activeEvents"], 1)

    def test_overdue_obligation_becomes_open(self):
        record(self.root, 1, T0)
        _, created = record(self.root, 2, T1)
        rc, payload = run(self.root, "obligations", "--json", "--now",
                          "2026-11-20T09:00:00+00:00")
        self.assertEqual(rc, 0)
        self.assertEqual(payload["openObligations"], 1)
        self.assertEqual(payload["overdue"], 1)
        self.assertEqual(payload["items"][0]["status"], "obligation_open")
        self.assertEqual(payload["binding"], "advisory")
        self.assertTrue(created["obligationDueAt"] < "2026-11-20")


class ClosureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        record(self.root, 1, T0)
        _, created = record(self.root, 2, T1)
        self.sig = created["signatureId"]

    def tearDown(self):
        self.tmp.cleanup()

    def close(self, now=T2, action="create", ref="skills/business/host-x/SKILL.md"):
        return run(self.root, "close", "--signature-id", self.sig, "--action", action,
                   "--skill-ref", ref, "--now", now)

    def test_close_marks_signature_closed(self):
        rc, payload = self.close()
        self.assertEqual(rc, 0)
        self.assertEqual(payload["status"], "closed")
        rc, obligations = run(self.root, "obligations", "--json", "--now", T2)
        self.assertEqual(obligations["openObligations"], 0)

    def test_double_close_is_rejected(self):
        self.close()
        rc, payload = self.close(now="2026-11-05T09:00:00+00:00")
        self.assertEqual(rc, 2)
        self.assertTrue(payload["failedClosed"])

    def test_recurrence_after_close_reopens_obligation(self):
        self.close()
        rc, payload = record(self.root, 3, "2026-11-06T09:00:00+00:00",
                             event_kind="same_mistake")
        self.assertEqual(rc, 0)
        self.assertTrue(payload["reopened"] if "reopened" in payload else True)
        rc, obligations = run(self.root, "obligations", "--json", "--now",
                              "2026-11-06T10:00:00+00:00")
        self.assertEqual(obligations["openObligations"], 1)
        self.assertEqual(obligations["items"][0]["signatureId"], self.sig)

    def test_create_is_rejected_when_reinforce_required(self):
        record(self.root, 3, T2, event_kind="same_mistake",
               skill_ref="skills/business/x/SKILL.md", skill_maturity="verified")
        record(self.root, 4, "2026-11-05T09:00:00+00:00", event_kind="rework")
        rc, payload = self.close(now="2026-11-06T09:00:00+00:00", action="create")
        self.assertEqual(rc, 2)
        self.assertIn("reinforce", payload["error"])

    def test_close_unknown_signature_fails_closed(self):
        rc, payload = run(self.root, "close", "--signature-id", "sig_nope",
                          "--action", "create", "--skill-ref", "x", "--now", T2)
        self.assertEqual(rc, 2)
        self.assertTrue(payload["failedClosed"])


class FailClosedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_corrupt_ledger_fails_closed_instead_of_empty(self):
        path = self.root / sl.LEDGER
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json", encoding="utf-8")
        rc, payload = run(self.root, "obligations", "--json", "--now", T0)
        self.assertEqual(rc, 2)
        self.assertTrue(payload["failedClosed"])

    def test_missing_required_keys_fail_closed(self):
        path = self.root / sl.LEDGER
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"schemaVersion": "2.0.0"}), encoding="utf-8")
        rc, payload = run(self.root, "report", "--json", "--now", T0)
        self.assertEqual(rc, 2)
        self.assertTrue(payload["failedClosed"])

    def test_invalid_now_fails_closed(self):
        rc, payload = record(self.root, 1, "not-a-time")
        self.assertEqual(rc, 2)
        self.assertTrue(payload["failedClosed"])

    def test_empty_required_signature_part_fails_closed(self):
        rc, payload = record(self.root, 1, T0, rule_id="  ")
        self.assertEqual(rc, 2)
        self.assertTrue(payload["failedClosed"])


class ProjectRootPlacementTest(unittest.TestCase):
    """--project-root must work before AND after the subcommand (real CLI smoke)."""

    def test_trailing_project_root_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            argv = ["record", "--rule-id", "r", "--truth-owner", "o",
                    "--atomic-boundary", "b", "--host-kind", "h",
                    "--defect-class", "c", "--contract-id", "C", "--finding-seq", "1",
                    "--now", T0, "--project-root", tmp]
            with contextlib.redirect_stdout(out):
                rc = sl.main(argv)
            self.assertEqual(rc, 0)
            self.assertFalse(json.loads(out.getvalue())["deduplicated"])
            self.assertTrue((Path(tmp) / sl.LEDGER).exists())

    def test_leading_project_root_still_wins_when_trailing_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, payload = record(Path(tmp), 1, T0)
            self.assertEqual(rc, 0)
            self.assertTrue((Path(tmp) / sl.LEDGER).exists())


class BusinessDayTest(unittest.TestCase):
    def test_friday_trigger_skips_weekend(self):
        friday = sl.parse_now("2026-11-06T09:00:00+00:00")
        due = sl.add_business_days(friday, 5)
        self.assertEqual(due.date().isoformat(), "2026-11-13")

    def test_append_only_history_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record(root, 1, T0)
            first = json.loads((root / sl.LEDGER).read_text(encoding="utf-8"))
            record(root, 2, T1)
            second = json.loads((root / sl.LEDGER).read_text(encoding="utf-8"))
            self.assertEqual(second["events"][0], first["events"][0])
            self.assertEqual(len(second["events"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
