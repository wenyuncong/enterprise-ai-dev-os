---
name: ai-runtime-verify
description: "Verify runtime behavior with browser/API checks, console inspection, loading-state removal, DOM rendering, screenshots, logs, and structured evidence. Use before claiming code or page work is complete, especially for frontend and integration changes."
metadata:
  requires:
    bins: [node]
    scope: runtime
    declared-by: enterprise-ai-dev-os
---

## Rule

Runtime verification must: 1) Execute the actual code path, 2) Capture output/errors/logs, 3) Validate against expected behavior, 4) Check side effects (DB, files, API), 5) Record evidence. Never claim working without runtime proof.

The verification discipline is language- and tool-neutral; the shipped Node `verify.js` is only the reference runner. A project may substitute an equivalent browser or API tool that produces the same fresh evidence. This note does not relax any existing requirement: console errors, DOM rendering, API behavior, loading-state removal, screenshots/logs, and business-regression evidence remain mandatory.

# ai-runtime-verify — Browser Runtime Verification

## Purpose

Automatically verify frontend pages render correctly in a real browser before claiming development complete. This skill is **AI-executable** — it runs headless browser checks without human intervention.

**Problem it solves**: AI frequently claims "done" based on static code analysis alone, but the page may have runtime errors (ReferenceError, loading spinner stuck, blank screen, infinite refresh). This skill closes that gap.

## Trigger | 触发条件

- After every frontend code change (any rendered component or page source under the project's frontend tree)
- Before any "done / complete / finished" claim
- After `ai-frontend-audit` completes its static analysis
- After server restart or deployment

## Verification Dimensions | 验证维度

### P0 — Must pass (page is broken if fails)

| Check | What it verifies |
|---|---|
| **No console errors** | Zero `console.error` or uncaught exceptions |
| **Loading overlay disappears** | Any `.loading-overlay.active` or similar is removed within timeout |
| **Core DOM renders** | Key elements (`#app`, `#board`, main content area) exist and are visible |
| **API responses OK** | No 4xx/5xx responses from API calls during page load |
| **No white screen** | Body has visible text content, not just empty divs |
| **No infinite refresh** | Page does not reload in a loop (detect consecutive navigations) |

### P1 — Should pass (degraded experience if fails)

| Check | What it verifies |
|---|---|
| **Key interactions work** | Primary CTA buttons are clickable (not disabled/covered) |
| **Form inputs functional** | First form input can receive focus and accept input |
| **Tab switching works** | If tabs exist, switching between them updates content |
| **Network calls complete** | All fetch/XHR complete without hanging |

### P2 — Nice to have

| Check | What it verifies |
|---|---|
| **No layout overflow** | No horizontal scrollbar on viewport <= 1920px |
| **Fonts loaded** | System fonts or custom fonts render (no invisible text) |
| **No 404 assets** | All CSS/JS/images load successfully |

---

## Usage | 使用方式

### AI Agent invokes this skill by running:

```bash
node skills/governance/ai-runtime-verify/scripts/verify.js --url http://localhost:3000 --project-root . [--selector "#app"] [--timeout 15000]
```

### Output format:

```json
{
  "url": "http://localhost:3000",
  "passed": true,
  "checks": {
    "no_console_errors": { "passed": true, "details": "0 errors" },
    "loading_overlay_removed": { "passed": true, "details": "Removed after 320ms" },
    "core_dom_renders": { "passed": true, "details": "#board visible with 3 columns" },
    "api_responses_ok": { "passed": true, "details": "4/4 API calls returned 2xx" },
    "no_white_screen": { "passed": true, "details": "Page has visible content" },
    "no_infinite_refresh": { "passed": true, "details": "Page stable" }
  },
  "console_errors": [],
  "failed_api_calls": [],
  "screenshot": "/path/to/screenshot.png",
  "duration_ms": 2340
}
```

---

## Structured Verdict Aggregation

Runtime completion must be derived from machine-readable results, not from a console `PASS`, a single HTTP 200, or one successful interaction.

1. Declare the required steps and authoritative postconditions before execution.
2. Bind the result to the target and code commit, and record each required step as passed, failed, or blocked.
3. Compute the aggregate fail-closed: a failed or unknown required step, a missing required step, malformed or unreadable results, and a missing postcondition read-back all fail the run.
4. Treat exit codes and human-readable summaries as supporting diagnostics only. Report pass/fail/blocked counts and the target identity alongside the verdict.

Negative tests must prove that zero exit code plus a failed step, a missing required step, and malformed result JSON are all rejected.

## Postcondition-Checked Idempotent Replay

A timeout, disconnect, parser failure, or nonzero exit code does not prove that a side effect was absent. Before retrying any write:

1. Read the authoritative postcondition. If it is already satisfied, return `ALREADY_OK` and do not repeat the write.
2. If the state is partial, repair only missing steps; never replay completed steps. Use a durable idempotency identity for cross-process retries.
3. Keep regression fixtures unique and scoped to their owner and run. Locate them deterministically instead of using fixed shared identifiers, default pagination, or the first list row.
4. Run the complete flow twice as an acceptance gate. The second run must add zero side effects and pass the same authoritative read-backs.

A damaged console summary must never trigger either a duplicate write or a successful aggregate verdict.

## Integration with Methodology | 方法论集成

This skill sits at **Step 13** in the development execution engine (`methodology/03_12步开发执行引擎.md`):

```
Step 11: Code Implementation   → AI writes code
Step 12: Static Audit          → ai-frontend-audit checks code quality
Step 13: Runtime Verify        → ai-runtime-verify checks browser behavior  ← THIS
Step 14: Mark Complete         → Only if Step 13 passes
```

**Rule**: An AI agent MUST NOT claim "development complete" unless `ai-runtime-verify` returns `passed: true` from a run performed after the final relevant frontend or runtime change. A previous report, a health endpoint, or an agent report does not prove current behavior.

---

## Guardrails | 防护规则

- Use --project-root to auto-archive evidence JSON to docs/测试验收报告/ — this is the task completion proof


- Run against the actual running server, not a mock
- Identify the exact claim being made and run the check that proves it after the final relevant change
- A failed P0 check means the page is broken — fix before proceeding
- Do not ignore "minor" console errors; every error is a real bug
- Screenshot on failure for debugging
- Timeout means failure — a page that never settles is broken

## Dependencies | 依赖

- Node.js >= 18
- `playwright` npm package (with chromium browser installed)
- Target server running and accessible

## Maturity | 成熟度

**Stage**: New — Created to fill the gap between static audit and human review. First deployment.

## Evolution History | 进化记录

- v1.2.0: Added fail-closed structured verdict aggregation and postcondition-checked idempotent replay

- v1.1.0: Added --project-root auto-archive to docs/测试验收报告/ for mandatory task completion evidence

- v1.0.0: Initial creation — P0/P1/P2 verification dimensions, Playwright-based headless verification
