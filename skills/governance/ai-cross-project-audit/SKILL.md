---
name: ai-cross-project-audit
description: "Cross-project governance audit pipeline: consume existing audit data, orchestrate L3 domain atoms, produce L5 evidence + index + report. Supports read-only (report only) and active (modify target) modes. Use when auditing one project from another project's atomic governance system."
metadata:
  requires:
    scope: universal
    declared-by: enterprise-ai-dev-os
---

# ai-cross-project-audit — Cross-Project Governance Auditor

## Purpose

Orchestrate governance audits across independent projects using an atomic governance system. This skill enables the pattern: **one project's atomic system audits another project's codebase** — without modifying the target.

**Problem it solves**: Governance audits are typically siloed within a single project. Cross-project audits require manual data transfer, inconsistent formats, and no reusable pipeline. This skill defines the standard pipeline for consuming existing audit data, orchestrating multi-source findings, and producing unified governance reports.

---

## The Pipeline

```text
Existing Audit Data (gaps.json, result.json)
        │
        ▼
┌───────────────────────────────────┐
│  L3 Domain Atoms                  │
│  domain_code_audit                │
│  domain_field_check               │
│  domain_sql_validate              │
│  domain_api_test                  │
│  domain_config_diff               │
└───────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────┐
│  L5 Governance Orchestrator       │
│  host project's L5 orchestrator    │
│  audit → evidence → index → report│
└───────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────┐
│  Outputs                          │
│  evidence.json  (audit trail)     │
│  knowledge_index.json (searchable)│
│  report.md      (human readable)  │
└───────────────────────────────────┘
```

---

## Rule 1: Read-Only by Default (P0)

When auditing another project, default to **read-only mode**:

- Consume existing audit data files (no re-scan of target)
- Produce reports and recommendations
- Do NOT modify target project code
- Tag all evidence with source project and audit cycle ID

**Exception**: If the audited project's team explicitly requests active remediation, switch to active mode with explicit scope boundaries.

---

## Rule 2: Data Reuse (P1)

Before generating new audit data, search for existing audit outputs in the evidence directory:

```text
evidence/{target_project}/
  {audit_name}/
    gaps.json        ← code audit findings
    result.json      ← field/rule audit results
    review_queue.json ← review queue / recommendations
```

Existing data can be directly consumed by L3 atoms without re-scanning the target project. This saves computation and ensures audit consistency.

---

## Rule 3: Evidence Chain Integrity (P0)

Every cross-project audit must produce a complete evidence chain:

| Stage | Output | Verification |
|-------|--------|-------------|
| 1. Audit | Structured findings from L3 atoms | Findings count > 0 |
| 2. Evidence | JSON file with cycle_id, stages, findings_sample | File exists and is valid JSON |
| 3. Index | JSON index with searchable entries | entries_added > 0 |
| 4. Report | Markdown report with executive summary | Report path exists |

---

## Audit Types

### Code Audit (domain_code_audit)

Consumes gaps.json with findings like:
- direct_db_write_in_controller
- action_endpoint_without_command_pattern

Produces: module-grouped finding groups, risk scores, remediation recommendations.

### Field / Metadata Audit (domain_field_check)

Consumes result.json from the field-metadata truth-audit rulepack (owned by
`ai-field-package-governor`; this skill does not redefine the field model).

Produces: field pattern violations, field-package gaps, frontend duplicate field definitions.

### SQL Audit (domain_sql_validate)

Consumes SQL migration files.

Produces: schema drift, missing migrations, naming convention violations.

### API Audit (domain_api_test)

Consumes API endpoint list.

Produces: endpoint health, response schema consistency, auth coverage.

### Config Audit (domain_config_diff)

Consumes configuration files.

Produces: environment drift, missing tenant configs, hardcoded values.

---

## Governance Orchestrator Usage

> The orchestrator and risk-matrix names below are illustrative external
> application modules, not packages shipped in this methodology repository. The
> host project supplies its own orchestrator and risk matrix implementation.

```python
from <host_package>.orchestrator import OrchestratorExecutor
from <host_package>.governance import RiskMatrixService

gov = RiskMatrixService()
orch = OrchestratorExecutor()

result = orch.execute(
    project_root="/path/to/<target-project>",
    gaps_path="/path/to/evidence/<target-project>/audit/gaps.json",
    audit_types=["code", "field"],
    output_dir="/path/to/evidence/<target-project>/cross_project_audit",
    tag="cross_project_audit_cycle",
    governance=gov,
)

# result = {
#     "cycle_id": "<cycle-id>",
#     "stages_completed": ["code_audit", "evidence_writeback", "knowledge_index", "report_generated"],
#     "total_findings": "<findings-count>",
#     "evidence_path": "...",
#     "report_path": "...",
#     "index_entries": "<entries-count>",
# }
```

---

## Report Structure Template

Every cross-project audit report must include:

```markdown
# {Target Project} 跨项目治理审计报告

## 执行摘要
- Total findings, severity distribution, module coverage

## 1. 代码审计 — 模块分布
- Per-module breakdown with risk levels
- Top affected files

## 2. 字段 / 元数据审计
- Field pattern violations
- Field-package gaps (see `ai-field-package-governor`)

## 3. 修复路线图
- P0: Immediate fixes (architecture violations)
- P1: Short-term fixes (pattern completion)
- P2: Long-term improvements (coverage expansion)

## 4. 方法论洞察
- Cross-project governance patterns validated
- Comparison with other audited projects
```

---

## Verification Checklist

Before declaring a cross-project audit complete:

- [ ] All existing audit data files identified and consumed
- [ ] L3 atoms executed without modifying target project
- [ ] Evidence file written with complete cycle metadata
- [ ] Knowledge index populated with searchable entries
- [ ] Report generated with all required sections
- [ ] No files modified in target project
- [ ] Audit cycle ID recorded for traceability

---

## Case Study: Cross-Project Audit of a Large Enterprise System

**Source**: an atomic governance system (L0-L5)
**Target**: a large enterprise production repository
**Mode**: Read-only

**Inputs**:
- a code-audit findings file (hundreds of backend-truth findings)
- a field-audit findings file (roughly a hundred field findings)

**Pipeline**:
1. L3 code audit -> hundreds of findings across multiple modules, with risk scores
2. L3 field check -> field findings across many candidates
3. L5 governance orchestrator -> evidence + index + report

**Output**:
- Evidence: a versioned evidence folder
- Index: a knowledge index (bounded entries)
- Report: a dated cross-project governance audit report

**Key insight**: audit data produced by an earlier pass was directly reusable by L3 atoms — no re-scanning required. The L5 orchestrator chained L3 outputs through evidence -> index -> report in a single execution.
