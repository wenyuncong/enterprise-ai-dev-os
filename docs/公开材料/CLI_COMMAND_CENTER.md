# Unified CLI and Local Command Center

> 统一 CLI 与本地命令中心：一个目录、两类页面、固定动作、异步日志。

## Purpose | 目标

The methodology already ships audit, environment, architecture, onboarding, evidence, and test scripts. The command center makes those existing entrypoints discoverable and executable without creating a second implementation of their business logic.

方法论已经包含审计、环境、架构、项目接入、证据和测试脚本。本体系把这些**既有入口**统一收编，不另造一套业务实现：

- `commands.html`：保留可搜索、可筛选的 CLI 命令详情和脚本覆盖情况。
- `console.html`：动作优先的本地研发控制台，支持点击执行、任务终态和完整日志。
- `command_catalog.json`：机器可读目录，同时区分“已登记可执行”和“仅发现不可执行”。
- `scripts/js/cli.mjs`：唯一用户 CLI，复用同一目录运行固定命令。

## Quick Start | 快速开始

Run from the methodology repository root:

```bash
node scripts/js/cli.mjs commands
node scripts/js/cli.mjs catalog
node scripts/js/cli.mjs status
node scripts/js/cli.mjs run audit.methodology
node scripts/js/cli.mjs knowledge
node scripts/js/cli.mjs serve
```

The default local console is:

```text
http://127.0.0.1:8766/console.html
```

Use another loopback port when needed:

```bash
node scripts/js/cli.mjs serve --port 8767
```

The server is intentionally not a public website deployment. The static pages can be copied or browsed for documentation, but actions work only through the project-owned loopback service.

## CLI Commands | CLI 命令

| Command | Result |
| --- | --- |
| `commands` | Show curated command help and fixed argv |
| `catalog` | Print the complete curated plus discovered machine catalog |
| `run <command-id>` | Run one curated command or fixed group; extra argv is rejected |
| `status` | Read branch, upstream, HEAD, remotes, dirty and untracked files |
| `env` | Run the existing quick environment check |
| `discover` | Run the existing script-discovery engine |
| `audit` | Run all registered methodology quality gates |
| `test` | Run all registered Python, Node, and methodology-scenario regressions |
| `knowledge` | Refresh architecture IR, delivery plan, DAG, catalog, and local pages |
| `generate` | Refresh only command catalog and local command-center pages |
| `serve` | Start the loopback-only action service |

Existing `init`, `install`, and `validate` behavior remains available. Historical `sync` is still an explicit not-implemented command; it never claims that files were synchronized.

## Fixed Console Actions | 固定控制台动作

The catalog currently registers actions in these groups:

| Group | Examples | Side-effect boundary |
| --- | --- | --- |
| 工作区 | `workspace.status`, `workspace.audit`, `workspace.fetch` | Status is read-only; fetch updates remote-tracking refs only |
| 环境 | `env.check`, `tools.discover` | Environment gaps and nonzero exits remain visible |
| 项目接入 | `onboarding.inspect` | Bounded scan; local ignored output only |
| 知识中心 | `knowledge.update`, `commands.generate`, `commands.validate` | Generates declared artifacts; no source overwrite outside those artifacts |
| 质量门禁 | `audit.all` and individual audit commands | Runs existing scripts sequentially; first failure stops the group |
| 测试验收 | `test.command-center`, `test.all`, `mcp.selftest` | Preserves real test exit codes and logs |

The generic console does **not** accept arbitrary shell text, executable paths, extra arguments, SQL, or working directories. It does not automatically pull, merge, push, clean, deploy to production, or write a production database.

## Single Catalog | 单一目录

The reviewed source is [`scripts/config/methodology-command-catalog.json`](../../scripts/config/methodology-command-catalog.json).

A curated command contains:

1. a stable command ID, title, group, and description;
2. either a fixed argv array or a non-nested list of existing command IDs;
3. an explicit console enable flag, timeout, and confirmation requirement;
4. reviewed repository-relative script paths and runtime placeholders.

A newly discovered script remains `registered=false` and `runnable=false`. To make it executable, review its side effects and register a fixed command instead of adding page-local process code.

The related discipline is part of [`ai-command-executor`](../../skills/core/ai-command-executor/SKILL.md), so adopting projects can reproduce the same governance rather than only copying the UI.

## Generated Assets | 生成资产

```text
knowledge/index.html
knowledge/commands.html
knowledge/console.html
knowledge/command_catalog.json
knowledge/architecture/architecture-ir.json
knowledge/architecture/delivery-plan.json
knowledge/architecture/task-dag.json
knowledge/architecture/index.html
```

`commands.validate` checks the source fingerprint, summary, required files, and page markers. `knowledge` regenerates the declared artifacts and then runs that check. Architecture output remains bounded static discovery evidence; it is not runtime authorization, database truth, or business closure.

## Runtime Security | 运行安全

- Bind only to `127.0.0.1`; other bind addresses are rejected.
- Generate a random session token on every server start.
- Serve the token only by replacing the placeholder in the loopback `console.html` response.
- Require the token for overview, job, log, download, and action APIs.
- Require loopback Host and same-origin checks for action requests.
- Serialize jobs in the shared working tree and reject a second concurrent action.
- Keep complete logs under the ignored `.console/` runtime directory; never put live tokens, job state, or local Git status into generated static HTML.

## Verification Boundary | 验证边界

A page returning HTTP 200 proves only availability. Command-center acceptance requires all of the following:

1. focused catalog, fixed-action, authorization, timeout, and log regressions;
2. existing Node CLI and methodology-scenario regressions;
3. project-owned methodology and governance audits;
4. a real browser click on a safe fixed action;
5. terminal job state, real exit code, incremental log, and full-log download readback.

Optional environment gaps, stale generated artifacts, or a failed audit must be reported as observed; they must not be hidden to produce an “all actions passed” claim.
