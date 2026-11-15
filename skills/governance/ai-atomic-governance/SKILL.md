---
name: ai-atomic-governance
description: "Govern atomic system architecture: declaration+executor separation, layering (L0-L5), governance integration, and anti-pattern detection. Use when auditing or building atomic systems, adding new atoms, or integrating governance into existing atom executors."
metadata:
  requires:
    scope: universal
    declared-by: enterprise-ai-dev-os
---

# ai-atomic-governance — Atomic System Architecture Governor

## Purpose

Enforce atomic system discipline: every atom is a pure declaration, every executor is independently testable, every executor integrates governance. This skill prevents the most common atomic system failure mode — **layered decay**, where lower layers (L0) follow the pattern but upper layers (L2/L3) regress into logic-on-declaration anti-patterns.

**Problem it solves**: AI frequently writes business logic directly on DeclarationAtom classes, creates monolithic executor files, skips governance integration, and mixes L0 and L3 patterns inconsistently.

---

## The Prime Directive

```text
DECLARATION = CONTRACT ONLY (schema, meta, relations)
EXECUTOR    = ALL BUSINESS LOGIC (testable, replaceable)
GOVERNANCE  = MANDATORY PARAMETER ON EVERY EXECUTOR

Never: write an entry method on a declaration atom
Always: keep one executor per atom
```

---

## Rule 1: Declaration + Executor Separation (P0)

### What a DeclarationAtom MUST contain

| Field | Required | Description |
|-------|----------|-------------|
| _atom_name | Yes | Unique atom identifier |
| _atom_provider | Yes | Package name |
| _atom_category | Yes | Functional category |
| meta | Yes | AtomMeta with name, level, description, tags, version, lifecycle |
| input_schema | Yes | Dict of field_name: type_string |
| output_schema | Yes | Dict of field_name: type_string |
| provider | Yes | Short provider string |
| category | Yes | Short category string |

### What a DeclarationAtom MUST NOT contain

- An executable entry method carrying business logic
- Direct imports of services, stores, or external APIs
- A constructor/initializer that constructs business objects
- A data-binding decorator that mixes business state into the declaration

### Standard Declaration Pattern

> The `atoms.declarative_base` / `atoms.AtomMeta` names below are illustrative external application modules, not packages shipped in this methodology repository. Map them to the host project's own base class and meta types. The code shown is a Python reference implementation; the separation rule itself is language-neutral.

```python
from atoms.declarative_base import DeclarationAtom
from atoms import AtomMeta

class MyAtom(DeclarationAtom):
    _atom_name = "my_atom"
    _atom_provider = "domain"
    _atom_category = "audit"
    meta = AtomMeta(name="my_atom", level=3,
        description="[L3] Description here",
        tags=["l3","domain"], version="1.0.0", lifecycle="active")
    input_schema = {"field": "str"}
    output_schema = {"result": "dict", "evidence_id": "str"}
    provider = "domain"; category = "audit"
```

### Standard Executor Pattern

```python
from uuid import uuid4

class MyExecutor:
    def execute(self, field, governance=None, **inputs):
        if governance:
            result = governance.classify(action="my_action")
            if result.get("decision") in ("auto_reject",):
                return {"evidence_id": f"ev_{uuid4().hex[:12]}",
                        "error": "Governance denied"}
        # business logic here
        return {"result": {}, "evidence_id": f"ev_{uuid4().hex[:12]}"}
```

---

## Rule 2: Governance Integration (P0)

Every executor MUST:
1. Accept governance=None parameter
2. Call governance.classify(action="...") at entry
3. Return evidence_id in every return path
4. Handle the auto_reject decision path

### Governance Guard Template

```python
def execute(self, ..., governance=None):
    if governance:
        result = governance.classify(action="atomic_execute")
        if result.get("decision") in ("auto_reject",):
            return {"evidence_id": f"ev_{uuid4().hex[:12]}",
                    "error": "Governance denied"}
    # ... normal execution
```

---

## Rule 3: Atomic Layering (P1)

| Level | Name | Pattern | Example |
|-------|------|---------|---------|
| L0 | Base Atom | Pure function, zero external deps | comparator, validator |
| L1 | Operator | External API/lib call | external-API caller, library adapter |
| L2 | Composite | Orchestrates L0/L1 atoms | sequence orchestrator, delegation atom |
| L3 | Domain App | Full business scenario | domain audit, domain decision |
| L4 | Terminal | External-world side effects | persistence write, outbound message |
| L5 | Application | Composes L3+L4 into workflows | governance orchestrator, release pipeline |

**Key rule**: Higher layers compose lower layers through executor delegation, never by copying logic.

---

## Anti-Patterns

### AP1: Layered Decay

**Symptom**: L0 atoms follow the pattern perfectly, but L2/L3 atoms carry business logic in their entry methods on declarations, skip governance, and use inconsistent patterns.

**Cause**: Initial development focused on bottom layers; upper layers added later without governance review.

**Detection**: Run the host project's L5 governance orchestrator in code-audit mode — it detects atoms with entry methods on declarations and missing governance.

**Fix**: Extract the entry method into a separate executor, add the governance parameter, and return an evidence id on every path.

### AP2: Monolithic Executor File

**Symptom**: many executor classes packed into one oversized executor file.

**Fix**: One executor per atom file. Use AST-based bulk governance injection for existing monoliths before splitting.

### AP3: Governance Gap

**Symptom**: Executors work correctly but cannot be integrated into L5 governance orchestration because they lack the governance parameter.

**Fix**: Bulk governance injection via the language's own AST/tooling.

---

## Patterns

### Bulk Governance Injection (AST Transform)

When a monolithic executor file has many classes without governance, use an AST transformation in the language's own tooling (shown here with generic Python-style AST pseudocode):

```python
import ast

class GovernanceInjector(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        if node.name != "execute":
            return node
        node.args.args.append(ast.arg(arg="governance"))
        node.args.defaults.append(ast.Constant(value=None))
        guard = ast.parse('''
if governance is not None:
    result = governance.classify(action="atomic_execute")
    if result.get("decision") in ("auto_reject",):
        return {"evidence_id": f"ev_{uuid4().hex[:12]}", "error": "Governance denied"}
''').body[0]
        node.body.insert(0, guard)
        return node

new_tree = GovernanceInjector().visit(ast.parse(source))
new_source = ast.unparse(new_tree)
```

---

## Verification Checklist

Before declaring an atomic system "governed":

- [ ] All declaration atoms are pure (no entry method on the declaration, no business imports)
- [ ] Every executor has the governance parameter
- [ ] Every executor returns an evidence id
- [ ] All atoms match their declared level (L0-L5)
- [ ] No data-binding decorator on declaration subclasses
- [ ] No dead files in atom directories
- [ ] Full test coverage including governance integration tests
- [ ] The L5 host orchestrator can consume all atoms

---

## Case Studies

> Evidence grade for both records below: **E2** (first-party historical records). The atom/executor/test counts are project-specific anecdotal figures, not 6B-measured effect results; they must not be cited as a success rate, quality guarantee, or maturity conclusion.

### Internal Governance Remediation Case (E2)

**Before**: 21 atoms across several L0-L3 domains. L0 clean, L2/L3 carried entry methods on declarations, zero governance integration.

**After**: Extracted 3 executors from declarations, tooling-injected governance into 18 executors, 15 new governance tests; 151 total tests reported, 0 failures reported.

**Key record**: governance integration was brought from 0 to the above atom count in one session. These counts are project-specific anecdotal figures under the E2 caveat above.

### Cross-Project Audit on a Large Enterprise System

**Before**: a large number of code audit findings plus field audit findings in a large enterprise system, with no governance pipeline.

**After**: an L5 governance orchestrator consumed L3 domain code and field checks, produced evidence + index + report. Read-only mode, with no modification to the target system.