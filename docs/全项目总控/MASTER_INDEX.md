# 全项目总控 — 企业级全 AI 开发方法论知识库索引

> Purpose: single source of truth for navigating the portable methodology package.
> Update rule: update this index after changing official skill counts, rule entrypoints, or delivery-loop assets.

---

## 1. 正式源目录

| 类型 | 路径 | 说明 |
|---|---|---|
| 规则入口 | `AGENTS.md`, `rules/AGENTS.md` | 会话启动、执行顺序、目录边界、验证门禁 |
| Skill 源目录 | `skills/` | 唯一正式可迁移 Skill 根目录 |
| Skill Manifest | `skills/SKILL_MANIFEST.json` | 正式 Skill 数量、层级、来源、成熟度 |
| 中文版（叠加层） | `i18n/zh-CN/` | 面向人的中文对照层：规则、方法论、模板、Skill 正文与要点、离线网站与校验证据。**英文源仍是唯一正式源**；中文版不改变任何规则效力 |
| 工具适配 | `.agents/`, `.trae/`, `.qoder/`, `.claude/`, `.codebuddy/` | 由部署脚本同步或适配，不作为源目录 |

---

## 2. 方法论文档

| # | 文档 | 路径 | 状态 |
|---|---|---|---|
| 00 | 核心方法论白皮书 | `methodology/00_核心方法论白皮书.md` | 已完成 |
| 01 | Skill 体系分层架构 | `methodology/01_Skill体系分层架构.md` | 已完成 |
| 02 | 自动寻路与任务调度 | `methodology/02_自动寻路与任务调度.md` | 已完成 |
| 03 | 12 步开发执行引擎 | `methodology/03_12步开发执行引擎.md` | 已完成 |
| 04 | MD 文档总控体系 | `methodology/04_MD文档总控体系.md` | 已完成 |
| 05 | Skill 自动进化机制 | `methodology/05_Skill自动进化机制.md` | 已完成 |
| 06 | 企业级部署与验收标准 | `methodology/06_企业级部署与验收标准.md` | 已完成 |
| 07 | 方法论移植指南 | `methodology/07_方法论移植指南.md` | 已完成 |
| 08 | 项目文件夹结构标准 | `methodology/08_项目文件夹结构标准.md` | 已完成 |
| 09 | 老项目改造方法论 | `methodology/09_老项目改造方法论.md` | 已完成 |
| 10 | 发布治理与锁版体系 | `methodology/10_发布治理与锁版体系.md` | 已完成 |
| LOOP | 企业级全 AI 开发落地闭环 | `docs/全项目总控/AI_NATIVE_DELIVERY_LOOP.md` | 已完成 |
| CANDIDATE | 全 AI 原生候选能力评估与验证协议 | `docs/全项目总控/AI_NATIVE_CANDIDATE_CAPABILITY_PROTOCOL.md` | 已完成 |
| CONTRACT | 可执行交付契约 | `docs/全项目总控/schemas/governance/delivery-contract.schema.json` | 已完成 |
| AUTOPILOT | 全自动交付协议 | `docs/全项目总控/AUTOPILOT_DELIVERY_PROTOCOL.md` | 已完成 |

---

## 3. 正式 Skill 总览

正式 Skill 数量以 `skills/SKILL_MANIFEST.json` 为准。

| 层级 | 数量 | 路径 |
|---|---:|---|
| Core Engine | 18 | `skills/core/` |
| Governance | 14 | `skills/governance/` |
| Tech Stack | 20 | `skills/tech/` |
| Platform | 0 | `skills/platform/`（无正式 Skill，未列入 `counts.official`） |
| **合计** | **52** | `skills/`（以 `skills/SKILL_MANIFEST.json` 的 `counts.official` 为准） |

### Core Engine

| Skill | 路径 |
|---|---|
| ai-5s-delivery-governor | `skills/core/ai-5s-delivery-governor/` |
| ai-architect-governor | `skills/core/ai-architect-governor/` |
| ai-architecture-knowledge-and-delivery | `skills/core/ai-architecture-knowledge-and-delivery/` |
| ai-atomic-architect | `skills/core/ai-atomic-architect/` |
| ai-chief-planner | `skills/core/ai-chief-planner/` |
| ai-command-executor | `skills/core/ai-command-executor/` |
| ai-delivery-contract-governor | `skills/core/ai-delivery-contract-governor/` |
| ai-foundation-governor | `skills/core/ai-foundation-governor/` |
| ai-library-first | `skills/core/ai-library-first/` |
| ai-multi-agent-orchestration | `skills/core/ai-multi-agent-orchestration/` |
| ai-product-directed-delivery | `skills/core/ai-product-directed-delivery/` |
| ai-project-classifier | `skills/core/ai-project-classifier/` |
| ai-project-onboarding-and-skill-integration | `skills/core/ai-project-onboarding-and-skill-integration/` |
| ai-rule-dispatcher | `skills/core/ai-rule-dispatcher/` |
| ai-skill-evolver | `skills/core/ai-skill-evolver/` |
| ai-skill-governor | `skills/core/ai-skill-governor/` |
| ai-task-decomposer | `skills/core/ai-task-decomposer/` |
| ai-tool-bootstrapper | `skills/core/ai-tool-bootstrapper/` |

### Governance

| Skill | 路径 |
|---|---|
| ai-atomic-governance | `skills/governance/ai-atomic-governance/` |
| ai-brownfield-analyzer | `skills/governance/ai-brownfield-analyzer/` |
| ai-competitor-analyst | `skills/governance/ai-competitor-analyst/` |
| ai-component-standardizer | `skills/governance/ai-component-standardizer/` |
| ai-cross-project-audit | `skills/governance/ai-cross-project-audit/` |
| ai-domain-boundary-mapper | `skills/governance/ai-domain-boundary-mapper/` |
| ai-evidence-metrics | `skills/governance/ai-evidence-metrics/` |
| ai-field-package-governor | `skills/governance/ai-field-package-governor/` |
| ai-flow-closure-audit | `skills/governance/ai-flow-closure-audit/` |
| ai-frontend-audit | `skills/governance/ai-frontend-audit/` |
| ai-reference-researcher | `skills/governance/ai-reference-researcher/` |
| ai-runtime-verify | `skills/governance/ai-runtime-verify/` |
| ai-single-truth-enforcer | `skills/governance/ai-single-truth-enforcer/` |
| ai-ui-ux-governor | `skills/governance/ai-ui-ux-governor/` |

### Tech Stack

| Skill | 路径 |
|---|---|
| docker-expert | `skills/tech/docker-expert/` |
| flutter-animations | `skills/tech/flutter-animations/` |
| flutter-expert | `skills/tech/flutter-expert/` |
| java-springboot | `skills/tech/java-springboot/` |
| java-performance-governance | `skills/tech/java-performance-governance/` |
| javascript-typescript-jest | `skills/tech/javascript-typescript-jest/` |
| multi-stage-dockerfile | `skills/tech/multi-stage-dockerfile/` |
| mysql-best-practices | `skills/tech/mysql-best-practices/` |
| node-backend | `skills/tech/node-backend/` |
| postgresql-best-practices | `skills/tech/postgresql-best-practices/` |
| python-fastapi | `skills/tech/python-fastapi/` |
| react-frontend | `skills/tech/react-frontend/` |
| springboot-patterns | `skills/tech/springboot-patterns/` |
| springboot-security | `skills/tech/springboot-security/` |
| tailwind-css-patterns | `skills/tech/tailwind-css-patterns/` |
| tailwind-design-system | `skills/tech/tailwind-design-system/` |
| typescript-advanced-types | `skills/tech/typescript-advanced-types/` |
| vue | `skills/tech/vue/` |
| vue-best-practices | `skills/tech/vue-best-practices/` |
| vue-pinia-best-practices | `skills/tech/vue-pinia-best-practices/` |

---

## 4. 文档模板

| 类别 | 路径 |
|---|---|
| 架构决策记录 | `docs/_templates/架构决策记录/` |
| 每日调研回写 | `docs/_templates/每日调研回写/` |
| 业务流程全案 | `docs/_templates/业务流程全案/` |
| 测试验收报告 | `docs/_templates/测试验收报告/` |
| 部署运维手册 | `docs/_templates/部署运维手册/` |

---

## 5. 披露边界

| 文档 | 路径 |
|---|---|
| 披露边界 | `docs/全项目总控/DISCLOSURE_BOUNDARY.md` |
| 开源发布包 | `docs/公开材料/OPEN_SOURCE_PACKAGE.md` |
| 开源就绪清单 | `docs/公开材料/OPEN_SOURCE_READINESS.md` |
| 安装说明 | `docs/公开材料/INSTALL.md` |
| 路线图 | `docs/公开材料/ROADMAP.md` |
| 价值证据 | `docs/公开材料/VALUE_EVIDENCE.md` |
| 轻量规则运行时 | `docs/公开材料/RULE_RUNTIME_LITE.md` |

公开仓库只保留披露边界，不收录私有策略材料、过程记录或未脱敏案例。

---

## 6. 验证与门禁

| 工具 | 路径 | 用途 |
|---|---|---|
| 环境检查 | `scripts/py/env_check.py` | 检查 Node、Python、Git、Java、MySQL、Playwright 等工具 |
| 工具发现 | `scripts/py/discover_tools.py` | 按用途盘点项目现有脚本 |
| 架构与交付生成 | `scripts/py/architecture_delivery.py` | 生成 Architecture IR、适用性 13 步计划、任务 DAG 和静态知识中心 |
| 方法论审计 | `scripts/py/audit_methodology.py` | 检查 manifest、路径残留、AGENTS 引用、Skill 结构 |
| AI 开发确定性评分 | `scripts/py/score_ai_development_readiness.py` | 输出结构就绪分和缺口建议 |
| 治理契约 Schema 审计 | `scripts/py/audit_governance_contracts.py` | 检查公开治理契约 JSON Schema 可解析、ID 唯一、索引完整 |
| 全 AI 治理契约审计 | `scripts/py/audit_ai_native_governance.py` | 检查候选能力评估、授权委托和执行证据契约是否齐全 |
| 交付契约校验 | `scripts/py/validate_delivery_contract.py` | 拒绝越界写入、陈旧证据和缺失独立复核 |
| 多工具部署 | `tools/deploy.ps1` | 将 `skills/` 和 `rules/AGENTS.md` 同步到 AI 工具适配目录 |

推荐收尾命令：

```powershell
py scripts/py/audit_methodology.py --project-root .
py scripts/py/audit_governance_contracts.py --project-root .
py scripts/py/audit_ai_native_governance.py --project-root .
py scripts/py/validate_delivery_contract.py --contract <task-contract.json> --check-freshness
py scripts/py/score_ai_development_readiness.py --project-root .
```

---

## 7. 私有素材说明

私有素材、过程记录和未脱敏案例不属于公开仓库内容。公开发布只以 `skills/`、`rules/`、`methodology/`、`docs/公开材料/` 和验证脚本为准。

---

**上次更新**: 2026-08-21
