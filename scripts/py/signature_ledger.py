#!/usr/bin/env python3
"""Defect-signature ledger: turn "the same mistake twice" into a binding obligation.

This is the signature-mode counter for the methodology's evolution loop. The
legacy free-text counter (evolution_counter.py) stays available for quick
notes; this module adds the parts that mode cannot express:

  * normalised five-part signature (rule_id, truth_owner, atomic_boundary,
    host_kind, defect_class) -> stable signature_id
  * idempotent event registration (event_id dedup, append-only history)
  * separate counters for same_mistake / rework subtypes
  * rolling window (default 90 days), counts always recomputed from events
  * thresholds: >=2 attributed events -> skill obligation;
    >=3, or same_mistake>=1 and rework>=1 on a verified skill -> reinforce
  * SLA: obligation_due_at = trigger recorded_at + 5 business days
  * unattributed events are recorded but never enter the threshold denominator
  * fail-closed: a corrupt/unreadable ledger is an error, never an empty ledger

This script never creates or edits a skill. It emits obligations; the reviewed
creation/reinforcement step still belongs to ai-skill-evolver, and the result is
written back with the `close` command. Advisory only: no git hook, no CI binding.

Commands:
  signature_ledger.py record --rule-id R --truth-owner O --atomic-boundary B \
      --host-kind H --defect-class C --contract-id ID --finding-seq N \
      [--source-ref REF] [--event-kind finding|same_mistake|rework] \
      [--skill-ref PATH --skill-maturity MATURITY] [--now ISO] [--project-root DIR]
  signature_ledger.py report [--json] [--now ISO] [--project-root DIR]
  signature_ledger.py obligations [--json] [--now ISO] [--project-root DIR]
  signature_ledger.py close --signature-id sig_xxx --action create|reinforce \
      --skill-ref PATH [--note TEXT] [--now ISO] [--project-root DIR]
  signature_ledger.py show --signature-id sig_xxx [--project-root DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

LEDGER = "docs/全项目总控/defect_signature_ledger.json"
SCHEMA_VERSION = "2.0.0"
DEFAULT_WINDOW_DAYS = 90
SKILL_THRESHOLD = 2
REINFORCE_THRESHOLD = 3
SLA_BUSINESS_DAYS = 5
EVENT_KINDS = ("finding", "same_mistake", "rework")
CLOSE_ACTIONS = ("create", "reinforce")


class LedgerError(Exception):
    """Raised for any condition that must fail closed instead of guessing."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_now(value: str | None) -> datetime:
    if not value:
        return utc_now()
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise LedgerError(f"invalid --now timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def normalise(value: str) -> str:
    """Lower-case, trim, fold inner whitespace and path separators."""
    folded = " ".join(str(value).replace("\\", "/").split())
    return folded.strip().lower()


def canonical_json(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def signature_id(parts: dict) -> str:
    """Hash a canonical, self-normalised form so callers cannot skip normalisation."""
    canonical = {key: normalise(parts.get(key, "")) for key in sorted(parts)}
    digest = hashlib.sha256(canonical_json(canonical).encode("utf-8")).hexdigest()
    return "sig_" + digest[:16]


def event_id(contract_id: str, finding_seq: int, source_ref: str) -> str:
    raw = f"{contract_id}|{finding_seq}|{source_ref}"
    return "evt_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def add_business_days(start: datetime, days: int) -> datetime:
    """SLA clock: business days only (Sat/Sun skipped; holidays out of scope)."""
    current = start
    remaining = days
    while remaining > 0:
        current += timedelta(days=1)
        if current.weekday() < 5:
            remaining -= 1
    return current


def empty_ledger() -> dict:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "windowDays": DEFAULT_WINDOW_DAYS,
        "thresholds": {
            "skill": SKILL_THRESHOLD,
            "reinforce": REINFORCE_THRESHOLD,
            "slaBusinessDays": SLA_BUSINESS_DAYS,
        },
        "signatures": {},
        "events": [],
    }


def load(root: Path) -> dict:
    path = root / LEDGER
    if not path.exists():
        return empty_ledger()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise LedgerError(f"ledger unreadable or corrupt: {path}: {exc}") from exc
    if not isinstance(data, dict) or "signatures" not in data or "events" not in data:
        raise LedgerError(f"ledger missing required keys (signatures/events): {path}")
    return data


def save(root: Path, ledger: dict) -> None:
    path = root / LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(ledger, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def window_start(now: datetime, window_days: int) -> datetime:
    return now - timedelta(days=window_days)


def attributed_events(ledger: dict, sig_id: str, now: datetime) -> list[dict]:
    """Window-filtered, attributed events for one signature; the only denominator."""
    days = int(ledger.get("windowDays", DEFAULT_WINDOW_DAYS))
    start = window_start(now, days)
    selected = []
    for event in ledger.get("events", []):
        if event.get("signatureId") != sig_id:
            continue
        if event.get("attribution") == "unattributed":
            continue
        recorded = parse_now(event.get("recordedAt"))
        if start <= recorded <= now:
            selected.append(event)
    return selected


def evaluate(ledger: dict, sig_id: str, now: datetime) -> dict:
    """Recompute counters and obligation state from events; never trust cached counts."""
    signature = ledger.get("signatures", {}).get(sig_id)
    if signature is None:
        raise LedgerError(f"unknown signature: {sig_id}")
    events = attributed_events(ledger, sig_id, now)
    counts = {kind: 0 for kind in EVENT_KINDS}
    for event in events:
        kind = event.get("eventKind", "finding")
        counts[kind] = counts.get(kind, 0) + 1
    active = sum(counts.values())
    maturity = str(signature.get("skillMaturity", "")).strip().lower()
    has_verified_skill = bool(signature.get("skillRef")) and maturity == "verified"

    obligation = None
    if active >= REINFORCE_THRESHOLD or (counts["same_mistake"] >= 1 and counts["rework"] >= 1):
        kind = "reinforce_required" if has_verified_skill else "skill_required"
        obligation = kind
    elif active >= SKILL_THRESHOLD:
        obligation = "skill_required"

    closed_at = signature.get("closedAt")
    reopened = False
    if closed_at and obligation:
        # A closed obligation reopens if the defect recurs after the closure:
        # that recurrence is exactly the same_mistake signal this ledger exists for.
        close_time = parse_now(closed_at)
        reopened = any(parse_now(e["recordedAt"]) > close_time for e in events)

    result = {
        "signatureId": sig_id,
        "activeEvents": active,
        "byKind": counts,
        "windowDays": int(ledger.get("windowDays", DEFAULT_WINDOW_DAYS)),
        "obligation": obligation,
        "status": signature.get("status", "observing"),
        "skillRef": signature.get("skillRef"),
        "skillMaturity": signature.get("skillMaturity"),
        "obligationDueAt": signature.get("obligationDueAt"),
        "triggeredAt": signature.get("triggeredAt"),
        "reopened": reopened,
    }
    if not obligation:
        return result
    if reopened or signature.get("status") == "observing":
        result["status"] = "obligation_due"
    if signature.get("obligationDueAt") and result["status"] != "closed":
        if now > parse_now(signature["obligationDueAt"]):
            result["status"] = "obligation_open"
    return result


def first_trigger_time(ledger: dict, sig_id: str, now: datetime,
                       after: datetime | None = None) -> datetime | None:
    """Recorded time of the earliest event that first satisfies any obligation rule."""
    events = sorted(attributed_events(ledger, sig_id, now),
                    key=lambda e: parse_now(e["recordedAt"]))
    counts = {kind: 0 for kind in EVENT_KINDS}
    active = 0
    for event in events:
        recorded = parse_now(event["recordedAt"])
        if after is not None and recorded <= after:
            continue
        kind = event.get("eventKind", "finding")
        counts[kind] = counts.get(kind, 0) + 1
        active += 1
        if (active >= SKILL_THRESHOLD
                or counts["same_mistake"] >= 1 and counts["rework"] >= 1):
            return recorded
    return None


def refresh_states(ledger: dict, now: datetime) -> dict:
    """Materialise evaluated state back onto signatures (derived, never hand-set)."""
    for sig_id, signature in ledger.get("signatures", {}).items():
        state = evaluate(ledger, sig_id, now)
        if not state["obligation"]:
            signature["obligation"] = None
            continue
        after = parse_now(signature["closedAt"]) if state["reopened"] else None
        if state["reopened"] or not signature.get("triggeredAt"):
            trigger_at = first_trigger_time(ledger, sig_id, now, after=after)
            if trigger_at is None:
                continue
            signature["triggeredAt"] = trigger_at.isoformat()
            signature["obligationDueAt"] = add_business_days(
                trigger_at, SLA_BUSINESS_DAYS
            ).isoformat()
            if state["reopened"]:
                signature["reopenedAt"] = now.isoformat()
        signature["obligation"] = state["obligation"]
        signature["status"] = evaluate(ledger, sig_id, now)["status"]
    return ledger


def cmd_record(root: Path, args: argparse.Namespace) -> int:
    now = parse_now(args.now)
    ledger = load(root)
    parts = {
        "rule_id": normalise(args.rule_id),
        "truth_owner": normalise(args.truth_owner),
        "atomic_boundary": normalise(args.atomic_boundary),
        "host_kind": normalise(args.host_kind),
        "defect_class": normalise(args.defect_class),
    }
    missing = [k for k in ("truth_owner", "atomic_boundary") if not parts[k]]
    for key, value in parts.items():
        if key in ("truth_owner", "atomic_boundary"):
            continue
        if not value:
            raise LedgerError(f"signature component {key} must not be empty")
    sig_id = signature_id(parts)
    evt_id = event_id(args.contract_id, args.finding_seq, args.source_ref)

    for existing in ledger.get("events", []):
        if existing.get("eventId") == evt_id:
            print(json.dumps({
                "eventId": evt_id, "signatureId": sig_id, "deduplicated": True,
                "activeEvents": evaluate(ledger, sig_id, now)["activeEvents"]
                if sig_id in ledger["signatures"] else 0,
            }, ensure_ascii=False))
            return 0

    signature = ledger["signatures"].setdefault(sig_id, {
        "signatureId": sig_id,
        "parts": parts,
        "firstSeenAt": now.isoformat(),
        "status": "observing",
        "skillRef": args.skill_ref,
        "skillMaturity": args.skill_maturity,
    })
    if args.skill_ref:
        signature["skillRef"] = args.skill_ref
    if args.skill_maturity:
        signature["skillMaturity"] = args.skill_maturity
    signature["lastSeenAt"] = now.isoformat()

    event = {
        "eventId": evt_id,
        "signatureId": sig_id,
        "recordedAt": now.isoformat(),
        "eventKind": args.event_kind,
        "contractId": args.contract_id,
        "findingSeq": args.finding_seq,
        "sourceRef": args.source_ref,
        "attribution": "unattributed" if missing else "attributed",
        "missingAttribution": missing,
        "supersedesEvent": args.supersedes_event,
    }
    ledger["events"].append(event)  # append-only: history is never rewritten
    refresh_states(ledger, now)
    save(root, ledger)
    state = evaluate(ledger, sig_id, now)
    print(json.dumps({
        "eventId": evt_id, "signatureId": sig_id, "deduplicated": False,
        "attribution": event["attribution"], "activeEvents": state["activeEvents"],
        "byKind": state["byKind"], "obligation": state["obligation"],
        "status": state["status"], "obligationDueAt": state["obligationDueAt"],
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_report(root: Path, now: datetime, as_json: bool) -> int:
    ledger = refresh_states(load(root), now)
    save(root, ledger)
    rows = []
    for sig_id in sorted(ledger.get("signatures", {})):
        state = evaluate(ledger, sig_id, now)
        state["parts"] = ledger["signatures"][sig_id]["parts"]
        rows.append(state)
    rows.sort(key=lambda r: (-r["activeEvents"], r["signatureId"]))
    if as_json:
        print(json.dumps({"signatures": rows, "total": len(rows)},
                         ensure_ascii=False, indent=2))
    else:
        print(f"Signatures: {len(rows)} (window {DEFAULT_WINDOW_DAYS}d, advisory only)")
        for row in rows:
            print(f"  [{row['activeEvents']}x] {row['signatureId']} "
                  f"{row['status']} obligation={row['obligation']}")
    return 0


def cmd_obligations(root: Path, now: datetime, as_json: bool) -> int:
    ledger = refresh_states(load(root), now)
    save(root, ledger)
    open_items = []
    for sig_id, signature in sorted(ledger.get("signatures", {}).items()):
        state = evaluate(ledger, sig_id, now)
        if not state["obligation"] or state["status"] == "closed":
            continue
        open_items.append({
            "signatureId": sig_id,
            "kind": state["obligation"],
            "status": state["status"],
            "activeEvents": state["activeEvents"],
            "byKind": state["byKind"],
            "dueAt": state["obligationDueAt"],
            "overdue": state["status"] == "obligation_open",
            "parts": signature["parts"],
        })
    payload = {
        "openObligations": len(open_items),
        "overdue": sum(1 for item in open_items if item["overdue"]),
        "binding": "advisory",
        "note": "Obligations are mandatory work items, not optional suggestions; "
                "this command does not block commits until B/V/E/O binding exists.",
        "items": open_items,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_close(root: Path, args: argparse.Namespace) -> int:
    now = parse_now(args.now)
    ledger = load(root)
    signature = ledger.get("signatures", {}).get(args.signature_id)
    if signature is None:
        raise LedgerError(f"unknown signature: {args.signature_id}")
    state = evaluate(ledger, args.signature_id, now)
    if not state["obligation"]:
        raise LedgerError(
            f"{args.signature_id} has no open obligation; refusing to fabricate a closure"
        )
    if state["status"] == "closed" and not state["reopened"]:
        raise LedgerError(
            f"{args.signature_id} is already closed and has not recurred; nothing to close"
        )
    if args.action == "create" and state["obligation"] == "reinforce_required":
        raise LedgerError(
            f"{args.signature_id} requires reinforce of {signature.get('skillRef')}; "
            "creating a second skill would fork the truth"
        )
    signature["status"] = "closed"
    signature["skillRef"] = args.skill_ref
    signature["closedAt"] = now.isoformat()
    signature["closeAction"] = args.action
    signature["closeNote"] = args.note
    ledger.setdefault("closures", []).append({
        "signatureId": args.signature_id,
        "action": args.action,
        "skillRef": args.skill_ref,
        "closedAt": now.isoformat(),
        "note": args.note,
    })
    save(root, ledger)
    print(json.dumps({"signatureId": args.signature_id, "status": "closed",
                      "action": args.action, "skillRef": args.skill_ref},
                     ensure_ascii=False))
    return 0


def cmd_show(root: Path, sig_id: str, now: datetime) -> int:
    ledger = load(root)
    state = evaluate(ledger, sig_id, now)
    state["parts"] = ledger["signatures"][sig_id]["parts"]
    state["events"] = [e for e in ledger.get("events", []) if e.get("signatureId") == sig_id]
    print(json.dumps(state, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Signature-mode defect ledger (advisory; obligations, not auto-edits)."
    )
    parser.add_argument("--project-root", dest="project_root_global", default=".")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def allow_root(cmd: argparse.ArgumentParser) -> None:
        # Accept --project-root after the subcommand too; a trailing global flag
        # must never make an otherwise valid record/obligations call fail.
        cmd.add_argument("--project-root", dest="project_root", default=None)

    rec = sub.add_parser("record", help="Register one independent finding event.")
    allow_root(rec)
    rec.add_argument("--rule-id", required=True)
    rec.add_argument("--truth-owner", default="")
    rec.add_argument("--atomic-boundary", default="")
    rec.add_argument("--host-kind", required=True)
    rec.add_argument("--defect-class", required=True)
    rec.add_argument("--contract-id", required=True)
    rec.add_argument("--finding-seq", type=int, required=True)
    rec.add_argument("--source-ref", default="")
    rec.add_argument("--event-kind", default="finding", choices=EVENT_KINDS)
    rec.add_argument("--supersedes-event", default=None)
    rec.add_argument("--skill-ref", default=None)
    rec.add_argument("--skill-maturity", default=None)
    rec.add_argument("--now", default=None)

    for name, help_text in (("report", "Recomputed counters for every signature."),
                            ("obligations", "Open/overdue skill obligations.")):
        cmd = sub.add_parser(name, help=help_text)
        allow_root(cmd)
        cmd.add_argument("--json", action="store_true")
        cmd.add_argument("--now", default=None)

    close = sub.add_parser("close", help="Record the reviewed skill creation/reinforcement.")
    allow_root(close)
    close.add_argument("--signature-id", required=True)
    close.add_argument("--action", required=True, choices=CLOSE_ACTIONS)
    close.add_argument("--skill-ref", required=True)
    close.add_argument("--note", default="")
    close.add_argument("--now", default=None)

    show = sub.add_parser("show", help="Full derived state and events for one signature.")
    allow_root(show)
    show.add_argument("--signature-id", required=True)
    show.add_argument("--now", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(getattr(args, "project_root", None) or args.project_root_global).resolve()
    try:
        if args.cmd == "record":
            return cmd_record(root, args)
        if args.cmd == "report":
            return cmd_report(root, parse_now(args.now), args.json)
        if args.cmd == "obligations":
            return cmd_obligations(root, parse_now(args.now), args.json)
        if args.cmd == "close":
            return cmd_close(root, args)
        return cmd_show(root, args.signature_id, parse_now(args.now))
    except LedgerError as exc:
        print(json.dumps({"error": str(exc), "failedClosed": True}, ensure_ascii=False),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
