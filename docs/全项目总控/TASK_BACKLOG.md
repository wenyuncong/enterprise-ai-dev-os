# TASK BACKLOG — Task Anti-Amnesia Tracker

> **Purpose**: Prevent task loss when users jump between tasks. Every task is recorded.
> **Rule**: Check this file at the START of every session. Update at the END of every session.
> **Never**: Start a new task without checking if old ones are unfinished.

---

## Active Tasks | 进行中

| ID | Task | Started | Status | Last Activity | Priority |
|---|---|---|---|---|---|
| | | | | | |

## Pending Tasks | 待处理

| ID | Task | Created | Priority | Blocked By |
|---|---|---|---|---|
| GERP-AUDIT-01 | ERP 发布 SQL 覆盖门禁缺口登记：仅记录今天检查出的缺口，当前不处理、不作为发版前硬要求 | 2026-06-21 | Later | 等本项目有客户、资金恢复或专项治理窗口 |
| GERP-AUDIT-02 | ERP AI/MCP 单据命令主链缺口登记：仅记录 AI/MCP runtime profile / command dry-run 未完全接回统一后端命令入口 | 2026-06-21 | Later | 等本项目有客户、资金恢复或 AI 能力专项治理窗口 |
| GERP-AUDIT-03 | ERP 新代码架构准入门禁：从现在开始，新增/修改代码不得扩大跨域 mapper/entity import、裸 JdbcTemplate、字段静态回退 | 2026-06-21 | P0-now | 后续每次功能/修复必须执行 |
| GERP-AUDIT-04 | ERP P0 页面 FieldPackage 静态回退治理：记录采购/销售/库存/收付款核心页静态回退问题，当前不强行统一迁移 | 2026-06-21 | Later | 等本项目有客户、资金恢复或专项治理窗口 |
| GERP-AUDIT-05 | ERP 跨模块直连与 JdbcTemplate 白名单化：记录历史债务，只冻结新增债务，历史债务后期分批处理 | 2026-06-21 | Later | 等本项目有客户、资金恢复或专项治理窗口 |

## Recently Completed | 最近完成

| ID | Task | Completed | Notes |
|---|---|---|---|
| METH-CMD-20261229 | 统一 CLI 命令体系与本地可执行知识中心 | 2026-12-29 | 69 项目录统一驱动 CLI、详情页与控制台；29 项登记、40 项仅发现、21 个固定动作；157 个 Python 测试、10 个 Node 测试、全量质量门禁与真实浏览器验收通过 |
| METH-WRITEBACK-20261222 | ERP→通用方法论：交付与变更安全五模式回流 | 2026-12-22 | 只读消化 1569 个已提交变更；模式库扩至 21 项，升级 4 个既有技能，修正默认 stash 他线改动旧规则；场景红转绿、52 技能健康 100、中文版 0/0、站点 12/12；详见 2026-12-22_调研记录 |
| METH-AUDIT-20261115 | 企业级/全 AI 方法论全面审计、确定性修复与业务 SKILL/Host 方案 | 2026-11-15 | 四域审计完成；7 组脚本缺陷与规则/技能/双语一致性问题闭环；业务 SKILL 两次同错强制义务与 Host 架构方案形成；独立双轴、101 路径白名单、live/cached、MCP 6/6、中文版与浏览器全量门禁通过；报告见 2026-11_R1_方法论全面审计 |
| WRITEBACK-2026-11 | ERP→方法论回流与本体治理（含 27a089c 主体回流 + #9/#10/#11/#12） | 2026-11-08 | 主体回流 128 文件；换电脑动态路径重关联；writeback 空待办改为 reconcile 定时对账；断链审计 missing=0、版本对齐 2.7.0；索引重命名为 core_18/governance_14/00_52，核实技能总数 52；门控全绿 |
| CRON-REBIND-2026-11 | 三个本地定时任务换电脑后设备关联失效重建 | 2026-11-08 | 夜间自省/技能治理月检/周检创建于换电脑前、绑定旧设备，换电脑后设备 ID 变更导致本地执行失败；经实测更新 query 与暂停/启用均无法重绑，遂删除并按原 query/表达式重建，全部重新绑定当前设备；另清理两个失效 worktree 与 tmp 临时文件 |
| METH-ONBOARDING-01 | 项目接入与技能供应链治理 | 2026-09-21 | 新增技术指纹、逐文件预检、GitHub 候选隔离、来源锁、候选治理、增量知识索引和方法论回归门禁 |
| AI-NATIVE-GOV-01 | 全 AI 原生候选能力评估与验证协议 | 2026-08-09 | 将网页、Skill、工具输出等从可信标签判断升级为项目适配评估、受控验证、授权委托和执行证据契约 |
| AI-NATIVE-GOV-02 | 可执行交付契约门禁 | 2026-08-21 | 新增任务写入范围、阶段准入、新鲜证据与独立双轴复核的 Schema、Skill、校验器和场景回归 |
| BUG-01 | Rule 14: No test = not done 强制完成门禁 | 2026-06-17 | AGENTS.md §6 + verify.js --project-root 自动归档 |
| P5-ALL | P5 工作任务系统 | 2026-07-05 | 5 个原子 (inbox.receive, inbox.classify, task.transition, plan.generate, plan.adjust) + DigitalLifeService 集成 (daily_work_plan/get_daily_plan/execute_daily_plan) + tick_runtime 增强 + 51 测试 |
| TOOL-01 | Multi-tool deploy adapter | 2026-06-17 | tools/adapters.json + tools/deploy.ps1，已部署5个工具 |
| VERIFY-01 | verify.js 增强 | 2026-06-17 | 新增 --project-root 参数，自动保存证据到 docs/测试验收报告/ |
| VALUE-01 | 客户/投资人价值说明文档 | 2026-06-20 | docs/公开材料/CUSTOMER_INVESTOR_VALUE.md，已通过公开边界与方法论审计 |
| PROMO-01 | 图文推广文章 DOCX/PDF | 2026-06-21 | docs/公开材料/推广文章/，3 篇文章各含 docx/pdf/png，已通过基础内容校验 |

---

*Last updated: 2026-12-29*
