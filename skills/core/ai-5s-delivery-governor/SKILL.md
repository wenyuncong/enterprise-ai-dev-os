---
name: ai-5s-delivery-governor
description: "Govern change delivery with a lightweight Scope, Specify, Ship, Safeguard, Sell lifecycle. Use for versioned delivery, branch routing, release candidates, hotfixes, acceptance gates, deployment evidence, or any task whose completion must be auditable."
metadata:
  requires:
    scope: universal
    declared-by: enterprise-ai-dev-os
---

## Rule

Every deliverable change must have: 1) a bounded scope, 2) an owning truth and acceptance definition, 3) a traceable implementation, 4) independent evidence, and 5) an explicit release decision. Never treat a local code edit or local commit as delivered.

# ai-5s-delivery-governor - 5S Delivery Governance

## Purpose

Apply a compact delivery state machine without turning ordinary engineering work into paperwork:

```text
Scope -> Specify -> Ship -> Safeguard -> Sell
```

This skill is for delivery governance, not for replacing the project's existing Git, CI, deployment, test, or release scripts. Reuse those project entrypoints as the evidence source.

## When to Use

- A task changes a versioned product, shared service, schema, permission, release artifact, or deployment target.
- A bug may affect a supported or production baseline.
- A release candidate, hotfix, rollback, release tag, or acceptance decision is involved.
- The user asks for delivery status, formal closure, release readiness, or a change-management rule.

For a purely local experiment, documentation draft, or read-only audit, record the applicable stages but do not invent branch or release ceremony that the project does not use.

## 5S State Machine

| Stage | Question | Minimum record | Blocking condition |
|---|---|---|---|
| Scope | What changes, for whom, and what is explicitly out? | Change type, target version, in/out scope | Do not start implementation |
| Specify | Which truth owner, data, clients, and regressions are affected? | Owner, impact, acceptance gate, rollback/data notes | Do not integrate |
| Ship | Was the approved scope implemented through the project path? | Scoped diff, tests, migration/config changes | Do not promote |
| Safeguard | Has an independent check exercised the real risk boundary? | Build/API/browser/DB/flow evidence | Do not release |
| Sell | Is the version allowed to reach its intended audience? | Release/tag/deploy decision, known limits, rollback point | Do not claim delivery |

Use concise records. A short issue, PR description, release ledger row, or structured task record is sufficient when it carries the required facts.

## Branch and Baseline Routing

Projects may use different branch names, but the responsibilities must remain distinct:

| Line | Purpose | Typical allowed work |
|---|---|---|
| Integration line | Continuous development | New capability, usability work, non-baseline bugs |
| Stable line | Supported or production baseline | Reproducible baseline bugs, security, necessary compatibility fixes |
| Frozen candidate | Short-lived acceptance version | Registered release blockers only |

Rules:

1. Route a bug by the baseline where it reproduces, not by where it was discovered.
2. A stable fix must be returned to the integration line before closure.
3. A frozen candidate must reject new features and unrelated refactors.
4. Isolated worktrees can protect concurrent implementation, but formal integration and release still occur through the approved delivery lines.
5. A project with multiple required remotes must prove the approved commit reached each required remote before calling the delivery closed.

## Shared-Workspace Snapshot Integration

When parallel tasks share a working directory, path-limited staging is not enough: generators and commit helpers may still consume unrelated work-in-progress or a contended default index.

1. Freeze the base commit, target ref, and exact task-owned content set before editing.
2. Build a full candidate tree from that base plus only the current task's changes, using an independent index or isolated worktree. Commit messages and indexes must also be task-isolated.
3. Generate every derived artifact and run every final check against the same full candidate tree. Evidence records the candidate commit and tree hash.
4. Publish with compare-and-swap on the frozen base. If the target moved, discard the stale integration attempt, rebuild on the new base, and rerun affected checks.
5. Read back the commit parent, tree, message, file scope, and remote target. Never stash, clean, reset, or overwrite another task's work-in-progress to make the workspace appear clean.

A local commit is only a candidate. Delivery remains `paused` until the verified candidate reaches every required remote without including unrelated changes.

## Acceptance Gate Selection

Choose the smallest gate that proves the actual risk:

| Gate | Typical scope | Minimum evidence |
|---|---|---|
| L0 | Copy, read-only status, cosmetic local display | Target route/API is reachable and the intended display is visible |
| L1 | One component, page, endpoint, or local bug | Changed interaction plus the affected build/compile check |
| L2 | Shared business module, command, aggregate, metadata, or write path | Runtime profile or contract, command execution, and authoritative fact readback |
| L3 | Schema, tenant/permission/version policy, cross-module writeback, release, deployment, or production risk | Lifecycle regression plus DB, runtime, client, and release evidence |

A health endpoint only proves process availability. It never proves business closure.

## Delivery Qualification | 交付资格

The 5S lifecycle describes how work moves. Qualification describes what the
result is allowed to claim. Record the highest qualification supported by fresh
evidence:

| Qualification | Meaning | Minimum evidence |
|---|---|---|
| `Q0` | Capability is present in code, a registry, or a route | Source or registry inspection; existence is not execution |
| `Q1` | Parameters, permissions, states, configuration, and required materials are aligned | Baseline, configuration, or runtime-profile evidence |
| `Q2` | Backend orchestration, provider coverage, the unique side-effect path, and audit chain are closed | Command/API execution plus authoritative data and audit readback |
| `Q3` | A real customer or product-owner scenario is completed across required clients, reconciliation checks pass, and release evidence is accepted | Business-flow acceptance, cross-client/runtime evidence, reconciliation, and release decision |

Rules:

1. Never claim delivery, release readiness, or saleability from `Q0` or `Q1`.
2. `Q2` proves a technically executable business capability, not customer
   acceptance or commercial readiness.
3. `Q3` is required before describing a result as customer-ready, sellable, or
   generally released.
4. HTTP 200, a health check, a page opening, a green CI job, or a local commit
   is supporting evidence only; none is a qualification by itself.
5. A qualification claim below `Q3` must name the missing higher-level evidence.

## Standard Workflow

1. Inspect the current branch, working tree, required remotes, and project delivery scripts.
2. Classify the change as usability, bug, existing-flow semantic change, or new capability.
3. Record Scope and Specify before writing: target version, affected flow, truth owner, non-goals, gate, and rollback/data impact.
4. For L2/L3, parallel, or high-risk work, create and validate the project `DeliveryContract` through `ai-delivery-contract-governor` before writing and again before Safeguard.
5. Ship only the scoped change. Stage exact task files and preserve unrelated worktree changes.
6. Safeguard with project-owned commands and real runtime/DB evidence appropriate to L0-L3.
7. Sell only after the approved integration, tag/deploy decision, and required remote/CI evidence are complete.
8. Record non-blocking debt separately. Do not expand the task merely to make the ledger look clean.
9. Record the achieved `Q0-Q3` qualification separately from the 5S delivery
   state. `Safeguard` may pass at `Q2` while `Sell` remains blocked pending
   product acceptance or release evidence.

## Required Closure Statement

When reporting a delivery result, include:

```text
Change type:
Target version / line:
Affected flow:
Truth owner:
Selected gate:
Evidence:
Delivery state: complete / paused / blocked
Known limits or follow-up:
```

Use `complete` only when Safeguard has passed and the project's required integration or release action has actually happened. Use `paused` or `blocked` for unpushed commits, failed evidence, unavailable remotes, or ongoing integration.

## Guardrails

- Do not let a branch name replace evidence.
- Do not declare a task complete from a local commit alone.
- Do not call a capability sellable or customer-ready below `Q3`.
- Do not use a release candidate as a general "more stable" development branch.
- Do not let release governance duplicate or override backend truth, database facts, or project-owned scripts.
- Do not force L3 on a small local change merely because the project has release tooling.
- Do not skip L3 when schema, authorization, version entitlement, deployment, or cross-module writeback is actually in scope.
- Do not allow a DeliveryContract to replace the real project test, runtime, database, CI, or release gate it names.

## Evolution History

- v1.0.0: Generalized from real enterprise 5S delivery state-machine and release governance, with project-specific paths and remote names removed.
- v1.1.0: Added evidence-backed `Q0-Q3` delivery qualification so technical
  execution and customer or release readiness cannot be conflated.
- v1.2.0: Added snapshot-consistent integration for shared workspaces: full
  candidate trees, isolated indexes, deterministic derived artifacts,
  compare-and-swap publication, and preservation of unrelated work.
