---
name: ai-atomic-architect
description: "Design AI-native atomic services, atomic orchestration, aggregate interfaces, command gateways, and multi-platform capability exposure. Use when defining service decomposition, backend truth ownership, reusable business commands, Host clients, or MCP/agent capability surfaces."
metadata:
  requires:
    scope: universal
    declared-by: enterprise-ai-dev-os
---

## Rule

The declaration/executor/governance separation rule (declaration = contract only; executor = all business logic; governance = mandatory on every executor) is owned by `ai-atomic-governor` Rule 1; this skill applies that rule to service decomposition and interface design and does not keep a second copy of the directive.

# ai-atomic-architect — AI-Native Atomic Service Architecture

## Purpose

Define and enforce AI-native architecture patterns: **atomic services + atomic orchestration + unified interfaces**. This skill ensures that every project built with this methodology can evolve from a single web frontend into a multi-platform system (web, mobile app, mini-program, MCP server, API) without rewriting business logic.

**Problem it solves**: Traditional development creates tight coupling between business logic and presentation layer. When you need the same feature on a new platform (mobile, mini-program, MCP), you rewrite it. AI-native architecture prevents this by separating concerns from day one.

---

## The Three Pillars | 三大支柱

```
┌─────────────────────────────────────────────────────────┐
│                  UNIFIED INTERFACES                      │
│   REST · GraphQL · MCP · WebSocket · gRPC · Webhook     │
├─────────────────────────────────────────────────────────┤
│               ATOMIC ORCHESTRATION                       │
│        Workflow Engine · Event Bus · Saga Pattern        │
├─────────────────────────────────────────────────────────┤
│                 ATOMIC SERVICES                          │
│    Auth · User · Task · Note · File · Notify · Audit     │
└─────────────────────────────────────────────────────────┘
```

---

## Pillar 1: Atomic Services | 原子服务

### Definition
An atomic service is the **smallest independently understandable, testable, governable, and replaceable unit of business logic**. It:
- Does exactly ONE thing (single responsibility)
- Has an explicit truth owner and data boundary
- Communicates only through defined interfaces (never direct DB access)
- Is stateless where possible, stateful only where necessary

**Important boundary**: Atomicity is a capability boundary, not a mandatory deployment boundary. An atomic service MAY run inside a modular monolith, a service cluster, or an edge runtime. Deployment and database isolation are chosen from actual performance, organization, isolation, and operational-cost needs; they are not forced by the word "atomic".

### Atomic Service Template
```
atomic-service/
  ├── api/           # Interface definition (OpenAPI, GraphQL schema, MCP tools)
  ├── core/          # Business logic (pure, no framework dependency)
  ├── data/          # Data access (repository pattern)
  ├── transport/     # Transport adapters (REST, GraphQL, MCP, WebSocket)
  └── test/          # Unit + integration tests
```

### Anti-Patterns to Avoid
| ❌ Anti-Pattern | ✅ AI-Native Pattern |
|---|---|
| One giant "UserService" with 50 methods | `auth-service` + `profile-service` + `permission-service` |
| Business logic in presentation-layer components | Business logic in the service core, presentation components call the API only |
| Direct DB queries from frontend | All DB access through atomic service API |
| "Utils" folder with mixed concerns | Each utility belongs to a specific atomic service |
| One API endpoint that does 5 things | One endpoint per atomic operation |

---

## Pillar 2: Atomic Orchestration | 原子编排

### Definition
Orchestration composes atomic services into business workflows without coupling them together.

### Orchestration Patterns

| Pattern | When to Use | Example |
|---|---|---|
| **Direct Call** | Simple 1:1 service dependency | `task-service` → `notify-service` |
| **Event-Driven** | Loose coupling, fire-and-forget | `task-completed` → `audit-log` + `stats-update` |
| **Saga (Choreography)** | Distributed transaction with compensation | `create-commitment` -> `reserve-capacity` -> `settle` (with rollback) |
| **Workflow Engine** | Complex multi-step business process | Approval chain: submit → review → approve → notify |
| **API Gateway** | Client-facing aggregation | Mobile app calls one endpoint, gateway fans out to N services |

### Orchestration Rule
**Business workflows are compositions, not monoliths.**
```
❌ Monolith:        one service does everything in a single class
✅ AI-Native:       commitment-created event -> capacity-service.reserve()
                    -> settlement-service.charge()
                    -> notify-service.send()
```

---

## Pillar 3: Unified Interfaces | 统一接口

### Definition
The same atomic service exposes its business logic through multiple transport protocols **without duplicating logic**.

### Transport Adapter Pattern
```
                    ┌──────────────┐
                    │  ATOMIC      │
Web Browser ──────→│  SERVICE     │
Mobile Client ────→│              │
Mini-Program ─────→│  core/       │──────→ Database
MCP Client ───────→│  business    │
REST Client ──────→│  logic       │
GraphQL Client ───→│              │
                    └──────────────┘
```

### Interface Mapping by Platform

| Platform | Primary Interface | Notes |
|---|---|---|
| Web SPA | REST + WebSocket | Standard JSON API, real-time via WS |
| Mobile App | REST + WebSocket | Same API as web, different UI |
| Mini-Program | REST | Same API, platform auth adapter |
| MCP Server | MCP Tools Protocol | Expose same logic as MCP tools for AI agents |
| Third-party Integration | REST + Webhook | Public API with rate limiting |
| Admin/Internal Tools | GraphQL | Flexible querying for admin dashboards |


### Multi-Client Platform Matrix (General Template)

A single backend can serve many client types. This is the portable template:

| Client Type | Role | Shared Layer |
|---|---|---|
| Web administration client | Data-heavy SPA | Shared presentation assets (components, locales, utils) |
| Mobile client | Native/portable client | Shared API layer |
| Hosted mini-program client | Platform-hosted lightweight client | Shared API layer |
| Agent-facing web client | Focused operational SPA | Shared presentation assets |
| Separate admin web client | Privileged administration SPA | Shared presentation assets |
| Desktop shell client | Installed shell | Shared API layer |
| Client orchestrator | Composes other clients | N/A (orchestrates others) |

**Key pattern**: All clients share the same service API. The difference is only in the presentation layer; no client owns business logic.

---

## Delivery Spine: Aggregate Interface and Command Gateway

Atomic services and orchestration are not directly exposed as a client-side puzzle. Reusable business capability must follow this spine:

```text
domain facts
  -> atomic service
  -> atomic orchestration/application service
  -> aggregate interface
  -> command gateway
  -> transport adapters
  -> Web/App/AI/MCP/OpenAPI Host
```

### Aggregate Interface

The aggregate interface is the client-ready contract for one business object or workflow. It can include:

- runtime/profile facts;
- field metadata and display/edit constraints;
- permissions, tenant/version/data-scope result;
- current state, available commands, blockers, and related facts;
- presentation-oriented read models needed by a Host.

It does not move persistence, calculation, lifecycle transition, or authorization into the client.

### Command Gateway

The command gateway is the sole executable entrance for reusable business writes. Before dispatch it must evaluate:

1. authenticated actor and tenant;
2. permission, version policy, and data scope;
3. current business state and upstream/downstream blockers;
4. idempotency and confirmation/risk requirement;
5. provider/handler coverage;
6. audit trace and canonical response.

An action is not executable merely because an adapter or Host renders it. Unsupported, deferred, or blocked actions must remain explicitly non-executable with a stable reason.

### Capability Execution Maturity | 能力执行成熟度

> **Coordinate**: this chain rates **business/capability runtime maturity** — how far a declared operation progresses from registration to business closure. It is a different coordinate from the methodology skill-asset lifecycle (`ai-skill-evolver` rating) and governance effectiveness scores (`ai-skill-governor`); do not convert one scale into another.

Use one shared runtime maturity chain for atoms, tools, AI tasks, plugins, and
business capabilities (runtime-facing skill/tool entries included as capabilities):

```text
registered
  -> configured
  -> authorized
  -> provider-covered
  -> runtime-executable
  -> business-closed
```

Each transition needs its own evidence and a stable failure reason:

| State | Meaning | Evidence |
|---|---|---|
| `registered` | Identity, version, owner, and declared contract exist | Registry or manifest |
| `configured` | Required parameters, dependencies, and runtime profile resolve | Configuration or profile readback |
| `authorized` | Actor, tenant, role, version entitlement, and data scope permit use | Permission decision |
| `provider-covered` | A real provider, handler, or command covers the declared operation | Provider or command coverage audit |
| `runtime-executable` | The supported entrypoint executes with expected state and side effects | Runtime/API execution and authoritative readback |
| `business-closed` | The originating business flow, reconciliation, audit, and acceptance are complete | End-to-end closure and product or customer acceptance |

Rules:

1. A lower state must not be reported as a higher state.
2. Registry or catalog presence proves only `registered`; a visible button proves
   none of the later states.
3. Deferred, blocked, or unsupported actions remain explicitly non-executable
   and expose a stable reason.
4. The same chain applies across Web, App, AI, MCP, OpenAPI, and background-task
   adapters; adapters do not promote capability maturity.

### Host and Adapter Boundary

Web, App, AI, MCP, OpenAPI, desktop, and connectors are adapters over the same aggregate and command contract:

- adapters translate protocol, identity, input, and output;
- Hosts load/render permitted facts, collect input, call the gateway, and show feedback;
- neither adapters nor Hosts may compose domain services, run raw queries, calculate business facts, or invent a second state machine.

---

### Domain Module Decomposition Pattern

A large enterprise system can be decomposed along generic responsibility categories. Map the system's own modules to these categories rather than assuming a fixed module list:

| Category | Generic responsibility |
|---|---|
| **Foundation** | shared base, master/reference data, identity and access |
| **Core transaction** | primary transactional flows, resource/asset state, execution |
| **Finance** | accounting, settlement, funds |
| **Extended business** | partner channels, supply coordination, external trade |
| **Operations** | reporting, output, collaboration, quality and execution systems |
| **Platform** | multi-tenant provisioning, agent capabilities, AI/automation |

**Decomposition Rule**: Each bounded module = one atomic service. No module should depend on more than 3 other modules.

---

### Interface Definition First
```yaml
# api/task-service.openapi.yaml — Define interface BEFORE implementation
openapi: 3.0.0
paths:
  /tasks:
    get:
      operationId: listTasks
      summary: List tasks (used by web, mobile, mini-program, MCP)
    post:
      operationId: createTask
      summary: Create task (used by all platforms)
  /tasks/{id}/status:
    patch:
      operationId: updateTaskStatus
      summary: Update status (drag & drop, mobile swipe, MCP tool)
```

---

## Project Archetypes | 项目原型

### Archetype A: Single-Service (Rapid Prototype)
**When**: MVP, proof-of-concept, solo developer, < 10 screens
**Architecture**: One service with clear internal boundaries, monorepo
**Evolution path**: Split into atomic services when any module exceeds 500 lines of core logic

### Archetype B: Atomic Services (Production SaaS)
**When**: Multi-tenant, team of 3+, expected to scale
**Architecture**: 5-15 atomic services, event-driven orchestration
**Platforms**: Web + Mobile + API

### Archetype C: Multi-Platform (Enterprise)
**When**: Web + App + Mini-Program + MCP + Third-party API
**Architecture**: Atomic services + API Gateway + Transport Adapters
**Platforms**: All of the above

---

## Integration with Existing Methodology | 方法论集成

| Step | How ai-atomic-architect applies |
|---|---|
| Project Start | `ai-project-classifier` selects archetype A/B/C |
| Step 1 (DB) | Each atomic service gets its own schema/module |
| Step 2 (Entity) | Entity = one atomic concept, not "God entity" |
| Step 4 (Service) | Service = atomic, single-responsibility |
| Step 5 (API) | Define interface first, transport adapters second |
| Step 7 (Frontend) | Frontend calls atomic service APIs, never DB directly |
| Step 13 (Verify) | Verify that each atomic service can be tested independently |

---

## Guardrails | 防护规则

- **Never put business logic in the presentation layer** (web components, mobile widgets)
- **Define the interface before implementing** (OpenAPI/GraphQL schema first)
- **One atomic service = one explicit data boundary** — schema-per-service is appropriate only when independent deployment and isolation justify its operational cost
- **Transport is a detail** — the core business logic doesn't know if it's called via REST, MCP, or WebSocket
- **Aggregate before Host** — clients consume one aggregate contract instead of composing backend services themselves
- **Writes through the command gateway** — adapters and Hosts must not bypass authorization, state, idempotency, or audit checks
- **Start simple, split when needed** — Archetype A is valid; don't over-engineer
- **Every atomic service must be independently testable** without other services running

## Maturity | 成熟度

**Stage**: New — Extracted from enterprise multi-platform architecture requirements.

## Evolution History | 进化记录

- v1.0.0: Initial creation — 3 pillars, 3 archetypes, unified interface mapping
- v1.1.0: Added aggregate-interface, command-gateway, adapter, and Host boundaries from enterprise multi-client delivery evidence
- v1.2.0: Added a shared registered-to-business-closed maturity chain for
  capabilities across Atom, Skill, tool, task, plugin, and business adapters.
