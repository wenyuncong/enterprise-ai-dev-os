# `ai-single-truth-enforcer` — 唯一真相源治理

> **源文件**：skills/governance/ai-single-truth-enforcer/SKILL.md
> **源版本**：未标注（源文件 `## Evolution History` 最新记录为 v1.0.0）
> **译文日期**：2026-11-15
> **术语依据**：00_导读/02_术语对照表.md
> **翻译口径**：全量对应；英文标识符、命令、代码块、门禁代号原样保留。
> **注意**：本文件是中文对照版，不是 Skill 的正式加载源。正式源为英文 `skills/`。

```yaml
name: ai-single-truth-enforcer
description: "Enforce backend-owned truth, single source of business logic, no duplicate computation, correct notification severity, and no silent failures. Use for frontend/backend splits, validation, calculations, permissions, status transitions, and shared business rules."
```

**中文描述**：强制「真相归后端所有、业务逻辑只有一个来源、禁止重复计算、通知分级正确、无静默失败」。用于前后端职责切分、校验、计算、权限、状态流转与共享业务规则的场景。

---

## Purpose | 用途

强制一条根本规则：**前端展示，后端决策（frontend displays, backend decides）**。每一条业务逻辑、每一次校验、每一次计算、每一次数据变换都必须落在后端。前端是渲染层——仅此而已。

**它解决的问题**：智能体频繁把业务逻辑写进展示层组件、在客户端算金额、只在客户端校验表单数据，并把数据变换和渲染混在一起。这会造出脆弱的前端：同一套逻辑要跑到移动端、小程序或 MCP 上时就崩。

---

## The Prime Directive | 最高指令

```
┌────────────────────────────────────────────────────────────┐
│                                                            │
│   FRONTEND = DISPLAY ONLY                                  │
│   BACKEND  = SOLE SOURCE OF TRUTH                          │
│                                                            │
│   Never: compute, validate, transform, or decide in UI     │
│   Always: fetch, display, send back                        │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

**中文对照**：`frontend = display only`（前端纯展示），后端是唯一真相源。**禁止**在 UI 里做计算、校验、变换或决策；**必须**只做取值、展示、回传。

---

## Rule 1: Zero Business Logic in Frontend | 前端零业务逻辑

### What Belongs EXCLUSIVELY in Backend | 只属于后端的事项

| 关注点 | 后端职责 | 前端禁止（Must NOT） |
|---|---|---|
| **计算（Calculations）** | 金额计算、费率、调整、合计 | 用响应式派生值组合业务值 |
| **校验（Validation）** | 业务规则（限额、可用性检查、重复检测） | 用客户端分支套用业务阈值 |
| **数据变换（Data transformation）** | 格式化、单位换算、区域化格式 | 带业务逻辑的展示格式化调用 |
| **授权（Authorization）** | 权限检查、基于角色的访问 | 依据本地角色字符串隐藏界面（应使用后端返回的权限） |
| **状态机（State machines）** | 单据状态、工作流流转 | 用本地分支推进业务状态 |
| **业务决策（Business decisions）** | 依据状态决定显示哪些字段 | 用本地计算标记而非后端状态标记做条件渲染 |

### How Frontend Should Work | 前端应当怎么写

下面是技术中立的伪代码；映射到项目实际的前端框架。

```text
// ❌ WRONG: 业务逻辑写在展示组件里
total = 从 items 派生：
  subtotal = sum(item.amount * item.qty)
  rate = subtotal * 配置费率
  adjustment = subtotal * 分层调整
  return subtotal + rate - adjustment

// ✅ CORRECT: 后端计算，前端展示
total = 仅展示状态（初始为空）
加载时：
  resp = api.calculateTotal({ items })
  total = resp.total   // 已由后端计算
```

### What Frontend MAY Do | 前端可以做什么

- 依据后端返回的数据做条件渲染（不是本地计算出来的条件）
- 遍历后端返回的数组
- 基础 UI 格式化：仅用于展示（**禁止**用于计算）
- 事件绑定：把数据发给后端 API
- 客户端路由与导航

---

## Rule 2: Single Source of Data Truth | 数据唯一真相

### Hierarchy | 层级

```
Level 1: DATABASE       ← Ultimate truth (canonical values)
Level 2: BACKEND API    ← Computed truth (prices, statuses, permissions)
Level 3: FRONTEND STATE ← Display copy only, never the authority
```

**中文对照**：`Level 1: DATABASE` 是终极真相（权威取值）；`Level 2: BACKEND API` 是计算真相（价格、状态、权限）；`Level 3: FRONTEND STATE` 只是展示副本，永远不是权威。这就是 `single source of truth`（唯一真相源）在前端语境下的落地方式。

### Violations Detected by This Skill | 本 Skill 检出的违规

| 违规 | 检出模式 |
|---|---|
| 前端计算金额 | 响应式派生值中组合业务取值 |
| 前端校验业务规则 | 客户端分支把业务数量与阈值比较 |
| 重复真相源 | 同一字段在 2 个以上组件中定义且逻辑不同 |
| 前端在展示前改写数据 | 变换条目时新增本地计算的业务值 |

---

## Rule 3: Notification Severity Policy | 通知分级策略

**职责划分（单一真相）：**

- **本 Skill 拥有后端侧职责**：每一次破坏性操作、失败、成功与调试事件都携带严重度级别（P0/P1/P2/P3），且任何错误都不得被静默丢弃。
- **权威的严重度 → UI 通知映射**（模态框 / 常驻横幅 / 轻提示 / 控制台、自动消失时机、模式）仅在 `ai-ui-ux-governor`（Notification Severity Policy）中定义。本 Skill 不保留第二份映射表；前端按该责任方定义渲染每个级别。

### Backend Severity Duty | 后端严重度职责

- **P0** —— 破坏性 / 不可逆操作与关键失败：以 P0 发出；P0 的 UI 模式归 `ai-ui-ux-governor` 管。
- **P1** —— 需处理的失败、权限或会话错误：以 P1 发出；P1 的 UI 模式归 `ai-ui-ux-governor` 管。
- **P2** —— 信息 / 成功事件：以 P2 发出；P2 的 UI 模式归 `ai-ui-ux-governor` 管。
- **P3** —— 调试 / 瞬时事件：以 P3 发出；按 `ai-ui-ux-governor` 仅走控制台。

这里要防止的反模式是：破坏性或高代价操作以瞬时、可关闭事件的形式到达用户；每个级别的具体 UI 控件由 UI 责任方 Skill 定义。

---

## Audit Checklist | 审计清单

本 Skill 审计前端代码的以下各项：

- [ ] 零个带业务公式的响应式派生值（金额、费率、调整、合计）
- [ ] 零个带业务规则的客户端分支（限额、可用性检查、资格判定）
- [ ] 所有校验调用都走后端 API，而不是本地函数
- [ ] 所有数据变换都在后端完成后再发给前端
- [ ] 权限检查使用服务端返回的权限，而不是本地角色字符串
- [ ] 破坏性 / 不可逆操作以 P0 发出，并路由到 `ai-ui-ux-governor` 定义的 P0 UI 模式
- [ ] 需处理的失败以 P1 发出，并路由到 `ai-ui-ux-governor` 定义的 P1 UI 模式
- [ ] 成功事件以 P2 发出；P2 的 UI 模式遵循 `ai-ui-ux-governor`

---

## Integration | 集成

| Skill | 它如何使用 ai-single-truth-enforcer |
|---|---|
| `ai-frontend-audit` | 把「前端含业务逻辑」检测加入审计维度 |
| `ai-atomic-architect` | 强制：核心业务逻辑与传输层隔离 |
| `ai-runtime-verify` | 在浏览器测试中检查通知分级模式 |
| `ai-component-standardizer` | 模板强制纯展示（display-only）模式 |

---

## Guardrails | 防护规则

- **能在后端做的，必须（MUST）在后端做**
- **前端状态是缓存，永远不是权威**
- **通知携带正确的严重度级别；每个级别的 UI 模式遵循 `ai-ui-ux-governor`**
- **`no silent failures`（无静默失败）：每个错误都必须以正确的严重度暴露给用户**
- **一个概念一个真相：禁止在两地重复计算同一个业务取值**

## Maturity | 成熟度

**Stage**: New — 提炼自真实 AI 开发事故：前端承载业务逻辑，导致多平台重写成本。

## Evolution History | 进化记录

- v1.0.0: 初始创建 —— 3 条规则（零逻辑、单一真相、通知分级）、审计清单、集成关系

---

## 译注

1. **源版本未标注**：源文件头部只有 `name` 与 `description` 两个 frontmatter 字段，无版本号或日期，故「源版本」记为「未标注」，并以 `## Evolution History` 最新记录作为参考。
2. **通知分级职责划分**：源文件本轮将 Rule 3 改为职责划分——本 Skill 只拥有后端侧的严重度职责；权威的严重度 → UI 通知映射仅在 `ai-ui-ux-governor` 中定义，本 Skill 不保留第二份映射表。旧译中的分级速记、通知类型表、反模式表与实现检查代码块均随源文件移除，未在译文中保留。
3. **未做颜色字面量改写**：源文件不含颜色字面量，无示例需要改写。
4. 代码块（含 `The Prime Directive` 的 ASCII 框、Rule 1 的 `text` 伪代码块与 Rule 2 的层级框）按原文原样复制，仅在其后补中文对照说明。
