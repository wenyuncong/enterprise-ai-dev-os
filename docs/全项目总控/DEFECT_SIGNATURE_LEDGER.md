# 缺陷签名台账（Defect Signature Ledger）

> 目的：把「同一处犯错两次就必须建技能」从一句口头要求，变成可机读、可复算、可追责的义务。
> 阶段：**Phase 0 / advisory**。本台账只产生义务与证据，不拦截提交、不自动创建或修改任何技能。

## 1. 与现有机制的关系（不造第二套）

| 资产 | 角色 |
|---|---|
| `scripts/py/evolution_counter.py` + `pattern_ledger.json` | 简易自由文本指纹计数，保留用于快速记录，无窗口/归属/SLA |
| `scripts/py/signature_ledger.py` + `defect_signature_ledger.json` | **本文件**：归一化签名 + 独立事件去重 + 滚动窗口 + 义务与 SLA |
| `scripts/py/event_trace.py` | 5S 过程事件流，经 `contractId` / `eventId` 与本台账互引，不重复建设 |
| `ai-skill-evolver` | 唯一的技能创建/加固评审闸口；本台账只把义务送到它面前 |

技能正文本轮零改动；不新增 business 技能层，不接 git hook，不改 CI。

## 2. 签名与事件口径

**签名五元组**（缺一不可定位，项目专属名称须先映射为中性键）：

| 分量 | 含义 | 示例 |
|---|---|---|
| `rule_id` | 规则/技能稳定标识 | `host.business-math-in-host` |
| `truth_owner` | 数据/领域真相归属 | `facts.sales` |
| `atomic_boundary` | 原子服务/编排/聚合/命令网关边界 | `sales-order` |
| `host_kind` | Host 类型 | `flow`、`document_host`、`page_host:list/document/report/dashboard` |
| `defect_class` | 缺陷类别 | `computed_value`、`hardcoded_field`、`second_command_path`、`local_state_machine`、`missing_writeback_check`、`duplicate_truth` |

- 归一化：小写、去首尾空白、折叠内部空白、统一路径分隔符；`signature_id = "sig_" + sha256(canonical_json)[:16]`，由脚本内部强制归一化，调用方无法绕过。
- 独立事件：`event_id = "evt_" + sha256(contract_id | finding_seq | source_ref)[:16]`。同一 finding 被多个工具重复上报按 `event_id` 幂等去重，只计一次。
- 事件子类型分开计数：`finding` / `same_mistake`（已修复缺陷在同归属再次出现）/ `rework`（同签名在不同交付中第二次及以上被修）。
- **归属缺失**：缺 `truth_owner` 或 `atomic_boundary` → `attribution=unattributed`，事件存档但**不进入任何阈值分母**，也不会稀释或抬高其他签名的计数。
- **分母先行**：先登记事件再判定；计数永远由事件重算，禁止手改计数、状态与截止日期；无事件不等于零缺陷，未埋点不宣称效果。

## 3. 触发规则（义务，不是建议）

| 条件（滚动 90 天内、已归属独立事件） | 结果 |
|---|---|
| 活跃事件 **≥ 2** | `skill_required`：必须新建或加固对应技能，进入 SLA |
| 活跃事件 **≥ 3** | 已关联 `verified` 技能时升级为 `reinforce_required` |
| `same_mistake ≥ 1` 且 `rework ≥ 1` | 同上，强制加固已验证技能 |

- **SLA**：`obligation_due_at = 首次达到阈值的事件时间 + 5 个工作日`（跳过周末，节假日不在本版范围）。
- **状态机**：`observing → obligation_due → obligation_open`（逾期）；`close` 后为 `closed`。
- **闭环后再犯必须重开**：闭环时间之后出现新的已归属事件，义务自动重开并重新计时，这正是 `same_mistake` 存在的意义。
- **防真相分叉**：义务为 `reinforce_required` 时禁止用 `create` 闭环，避免为同一缺陷造第二套技能。
- **fail-closed**：台账损坏、缺必需键、时间格式非法、未知签名、重复闭环，一律以 `rc=2` 报错，绝不当作空台账继续。

## 4. 命令

所有命令在仓库根执行，`--project-root` 默认为当前目录；`--now` 用于复现与测试，正常记录可不传。

```bash
# 记录一次独立缺陷事件（页面 Host 内出现业务计算）
python scripts/py/signature_ledger.py record \
  --rule-id host.business-math-in-host \
  --truth-owner facts.sales \
  --atomic-boundary sales-order \
  --host-kind page_host:document \
  --defect-class computed_value \
  --contract-id dc_example01 --finding-seq 1 \
  --source-ref docs/测试验收报告/2026-11_R1_方法论全面审计.md \
  --event-kind finding

# 复犯：标记子类型，用于强制加固判定
python scripts/py/signature_ledger.py record ... --event-kind same_mistake

# 全量计数（由事件重算）
python scripts/py/signature_ledger.py report --json

# 未闭环义务与逾期清单（周/月治理消费）
python scripts/py/signature_ledger.py obligations --json

# 单个签名完整证据（含事件明细）
python scripts/py/signature_ledger.py show --signature-id sig_xxxx

# 技能创建/加固经 ai-skill-evolver 评审完成后回写闭环
python scripts/py/signature_ledger.py close \
  --signature-id sig_xxxx --action reinforce \
  --skill-ref skills/governance/ai-component-standardizer/SKILL.md \
  --note "Host 计算类缺陷已并入模板契约"
```

## 5. 验证

```bash
python -m py_compile scripts/py/signature_ledger.py scripts/py/test_signature_ledger.py
cd scripts/py && python -m unittest test_signature_ledger
```

23 个用例覆盖：签名归一化与区分度、事件幂等、未归属不进分母、两次触发义务、加固双阈值、滚动窗口滑出、SLA 逾期、闭环与重复闭环拒绝、闭环后重开、`create` 误闭环拒绝、损坏台账 fail-closed、append-only 历史不变、工作日计算。

## 6. 边界与下一步

- 本阶段**不是硬门禁**。按 6A（B/V/E/O）判据，未接入唯提交路径、策略未与变更同版本评审、每次判定未持久化之前，不得对外宣称「提交即拦截」。
- 台账事件目前靠人工/审计结论登记，**尚未接仪器化自动回写**；因此计数是已登记事实，不是缺陷总量，禁止据此计算拦截率或质量提升比例。
- 下一步（未实施，按序）：① 审计 finding 结构化输出自动回写台账；② 选一个高频缺陷类做 Host/flow 静态 scanner，先 WARN 观测；③ 观测期误报与归属补齐达标后，再评估 pre-commit 与 CI 绑定；④ 业务技能 business 层经候选能力评估准入，不在本步创建。
