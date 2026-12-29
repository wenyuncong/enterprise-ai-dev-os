#!/usr/bin/env python3
"""Generate the local knowledge, command-detail, and action-console pages."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

from methodology_command_catalog import build_catalog, utc_now, validate_catalog

TOKEN_PLACEHOLDER = "__CONSOLE_SESSION_TOKEN__"


def inline_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def base_style() -> str:
    return """
:root{color-scheme:light;--bg:#f4f6f8;--panel:#fff;--line:#d9dfe7;--text:#17202a;--muted:#667085;--accent:#175cd3;--ok:#067647;--bad:#b42318;--warn:#b54708;--radius:6px}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif}header{background:#101828;color:#fff;padding:12px 18px;display:flex;align-items:center;gap:16px;flex-wrap:wrap}header strong{font-size:17px}header nav{display:flex;gap:12px}header a{color:#d1e0ff;text-decoration:none}main{padding:12px;max-width:1600px;margin:auto}.toolbar,.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.toolbar{justify-content:space-between;margin-bottom:10px}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px;margin-bottom:10px}.card,.panel{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:10px}.card .metric{font-size:24px;font-weight:700}.muted{color:var(--muted)}button,input,select{font:inherit}button, .button{border:1px solid #b8c2d1;background:#fff;color:#17365d;border-radius:4px;padding:5px 10px;cursor:pointer;text-decoration:none;display:inline-block}button.primary,.button.primary{background:var(--accent);border-color:var(--accent);color:#fff}button:disabled{opacity:.55;cursor:not-allowed}input,select{border:1px solid #b8c2d1;border-radius:4px;padding:6px 8px;background:#fff;min-width:180px}.grid{display:grid;grid-template-columns:minmax(280px,1fr) minmax(340px,2fr);gap:10px}.stack{display:grid;gap:8px}.actions{display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:8px}.action{display:flex;flex-direction:column;gap:6px}.action p{margin:0;min-height:42px}.action button{align-self:flex-start}.group-title{grid-column:1/-1;margin:8px 0 0;font-size:14px}.status{display:inline-block;border-radius:10px;padding:1px 7px;font-size:12px;background:#edf1f5;color:#344054}.status.passed{background:#dcfae6;color:var(--ok)}.status.failed,.status.timeout,.status.interrupted{background:#fee4e2;color:var(--bad)}.status.running,.status.queued{background:#fef0c7;color:var(--warn)}table{border-collapse:collapse;width:100%;background:#fff}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:#eef2f6;position:sticky;top:0}code,pre{font-family:Consolas,"SFMono-Regular",monospace}pre{white-space:pre-wrap;word-break:break-word;background:#101828;color:#e4e7ec;padding:10px;border-radius:4px;max-height:520px;overflow:auto;margin:0}.table-wrap{max-height:66vh;overflow:auto;border:1px solid var(--line);border-radius:var(--radius)}.banner{padding:8px 10px;border-radius:4px;margin-bottom:8px}.banner.error{background:#fee4e2;color:var(--bad);border:1px solid #fda29b}.banner.ok{background:#dcfae6;color:var(--ok);border:1px solid #abefc6}.hidden{display:none!important}.job{cursor:pointer}.job.selected{background:#eff4ff}.small{font-size:12px}.dialog{border:1px solid var(--line);border-radius:var(--radius);max-width:480px}.dialog::backdrop{background:rgba(16,24,40,.45)}@media(max-width:850px){.grid{grid-template-columns:1fr}.cards{grid-template-columns:repeat(2,1fr)}main{padding:8px}th:nth-child(4),td:nth-child(4){display:none}}
"""


def page(title: str, body: str, script: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><link rel="icon" href="data:,"><style>{base_style()}</style></head><body>
<header><strong>方法论本地知识中心</strong><nav><a href="index.html">总览</a><a href="console.html">研发控制台</a><a href="commands.html">CLI 命令详情</a><a href="architecture/index.html">架构知识包</a></nav></header>
<main>{body}</main>{script}</body></html>"""


def render_pages(catalog: dict[str, Any]) -> dict[str, str]:
    summary = catalog["summary"]
    generated = html.escape(catalog["generated_at"])
    index_body = f"""
<div class="toolbar"><div><strong>命令与知识资产</strong><div class="muted">生成时间：{generated}　源指纹：{html.escape(catalog['source_hash'][:12])}</div></div><a class="button primary" href="console.html">打开研发控制台</a></div>
<section class="cards"><div class="card"><div class="muted">已登记命令</div><div class="metric">{summary['registered']}</div><a href="commands.html">查看固定参数</a></div><div class="card"><div class="muted">已发现脚本</div><div class="metric">{summary['discovered']}</div><span class="muted">仅展示，不自动放行</span></div><div class="card"><div class="muted">控制台动作</div><div class="metric">{summary['console_actions']}</div><a href="console.html">执行与查看日志</a></div><div class="card"><div class="muted">架构知识包</div><div class="metric">IR + DAG</div><a href="architecture/index.html">查看静态证据</a></div></section>
<section class="panel"><strong>常用入口</strong><div class="row" style="margin-top:8px"><a class="button" href="console.html">质量门禁与测试</a><a class="button" href="console.html">Git 与工作区</a><a class="button" href="commands.html">命令帮助</a><a class="button" href="command_catalog.json">机器可读目录</a></div><p class="muted">执行能力仅在项目自带的回环服务中生效；静态页面和公网镜像不接受动作请求。</p></section>"""

    commands_body = f"""
<div class="toolbar"><div><strong>CLI 命令详情</strong><div class="muted"><span id="visibleCount">{summary['total']}</span> / {summary['total']} 条　生成时间：{generated}</div></div><a class="button primary" href="console.html">进入可执行控制台</a></div>
<div class="panel toolbar"><input id="search" type="search" placeholder="搜索命令、说明、脚本" aria-label="搜索命令"><select id="group" aria-label="命令分组"><option value="">全部分组</option></select><select id="source" aria-label="登记状态"><option value="">全部来源</option><option value="curated">已登记可执行</option><option value="discovered">仅发现不可执行</option></select><button id="reset">重置</button></div>
<div class="table-wrap"><table><thead><tr><th>命令 ID / 脚本</th><th>分组</th><th>说明</th><th>来源</th><th>固定命令 / 执行边界</th></tr></thead><tbody id="commandRows"></tbody></table></div><p id="empty" class="panel hidden">没有匹配的命令。</p>
<script>const COMMANDS={inline_json(catalog['commands'])};</script>
<script>
const state={{q:'',group:'',source:''}};const rows=document.getElementById('commandRows');
function esc(v){{return String(v??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]))}}
function init(){{[...new Set(COMMANDS.map(x=>x.group))].sort().forEach(g=>group.add(new Option(g,g)));render()}}
function render(){{const q=state.q.toLowerCase();const filtered=COMMANDS.filter(x=>(!state.q||JSON.stringify(x).toLowerCase().includes(q))&&(!state.group||x.group===state.group)&&(!state.source||x.source===state.source));rows.innerHTML=filtered.map(x=>`<tr><td><strong>${{esc(x.id)}}</strong><br><span class="muted">${{esc(x.path||x.title)}}</span></td><td>${{esc(x.group)}}</td><td>${{esc(x.description)}}</td><td><span class="status ${{x.registered?'passed':''}}">${{x.registered?'已登记':'仅发现'}}</span></td><td><details><summary>${{x.runnable?'固定 argv':'未授权执行'}}</summary><code>${{esc(x.displayCommand)}}</code>${{x.registered?'':'<p class="muted">需审查参数并登记后才能执行。</p>'}}</details></td></tr>`).join('');visibleCount.textContent=filtered.length;empty.classList.toggle('hidden',filtered.length>0)}}
search.addEventListener('input',e=>{{state.q=e.target.value;render()}});group.addEventListener('change',e=>{{state.group=e.target.value;render()}});source.addEventListener('change',e=>{{state.source=e.target.value;render()}});reset.addEventListener('click',()=>{{state.q=state.group=state.source='';search.value=group.value=source.value='';render()}});init();
</script>"""

    actions = [
        {
            "id": entry["id"], "title": entry["title"], "group": entry["group"],
            "description": entry["description"],
            "requiresConfirmation": bool(entry.get("console", {}).get("requiresConfirmation")),
        }
        for entry in catalog["commands"] if entry["consoleAction"]
    ]
    console_body = f"""
<div id="error" class="banner error hidden" role="alert"></div><div id="success" class="banner ok hidden" role="status"></div>
<div class="toolbar"><div><strong>研发控制台</strong><div class="muted" id="serverState">正在读取本机状态…</div></div><div class="row"><a class="button" href="commands.html">CLI 详情</a><button id="refresh">刷新状态</button></div></div>
<section class="cards"><div class="card"><div class="muted">分支</div><div class="metric" id="branch">—</div><div id="upstream" class="muted">—</div></div><div class="card"><div class="muted">工作区改动</div><div class="metric" id="dirty">—</div><div id="untracked" class="muted">—</div></div><div class="card"><div class="muted">已登记 / 已发现</div><div class="metric" id="catalogCounts">—</div><div class="muted">同一目录驱动 CLI 与控制台</div></div><div class="card"><div class="muted">运行任务</div><div class="metric" id="running">—</div><div class="muted">共享工作区串行执行</div></div></section>
<section class="panel"><div class="toolbar"><strong>固定动作</strong><input id="actionSearch" type="search" placeholder="筛选动作" aria-label="筛选动作"></div><div id="actions" class="actions"></div></section>
<div class="grid" style="margin-top:10px"><section class="panel"><div class="toolbar"><strong>任务</strong><span class="muted small">点击任务查看日志</span></div><div class="table-wrap"><table><thead><tr><th>动作</th><th>状态</th><th>退出码</th><th>时间</th></tr></thead><tbody id="jobs"></tbody></table></div><p id="noJobs" class="muted">暂无任务。</p></section><section class="panel"><div class="toolbar"><strong id="logTitle">任务日志</strong><button id="download" disabled>下载完整日志</button></div><div id="stepSummary" class="muted small" style="margin-bottom:6px"></div><pre id="log">选择任务后显示日志。</pre></section></div>
<dialog id="confirmDialog" class="dialog"><form method="dialog"><h3>确认执行</h3><p id="confirmText"></p><div class="row"><button value="cancel">取消</button><button id="confirmAction" value="confirm" class="primary">确认执行</button></div></form></dialog>
<script>const ACTIONS={inline_json(actions)};const SESSION_TOKEN="{TOKEN_PLACEHOLDER}";</script>
<script>
const state={{jobs:[],selected:'',logOffset:0,refreshing:false,running:false,logLoading:false,jobRefreshing:false,pendingAction:''}};let successTimer;
function esc(v){{return String(v??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]))}}
function showError(message){{error.textContent=message;error.classList.remove('hidden')}}function clearError(){{error.classList.add('hidden')}}function toast(message){{success.textContent=message;success.classList.remove('hidden');clearTimeout(successTimer);successTimer=setTimeout(()=>success.classList.add('hidden'),4500)}}
async function api(path,options={{}}){{const headers={{'X-Console-Token':SESSION_TOKEN,...(options.headers||{{}})}};if(options.body)headers['Content-Type']='application/json';const response=await fetch(path,{{...options,headers}});const type=response.headers.get('content-type')||'';const data=type.includes('json')?await response.json():await response.text();if(!response.ok)throw new Error(data.error||`HTTP ${{response.status}}`);return data}}
function renderActions(){{const q=actionSearch.value.trim().toLowerCase();const visible=ACTIONS.filter(a=>!q||JSON.stringify(a).toLowerCase().includes(q));const groups={{}};visible.forEach(a=>(groups[a.group]??=[]).push(a));actions.innerHTML=Object.entries(groups).map(([g,items])=>`<h3 class="group-title">${{esc(g)}}</h3>`+items.map(a=>`<article class="card action"><strong>${{esc(a.title)}}</strong><code>${{esc(a.id)}}</code><p class="muted">${{esc(a.description)}}</p><button data-action="${{esc(a.id)}}" class="${{a.requiresConfirmation?'':'primary'}}">${{a.requiresConfirmation?'确认后执行':'执行'}}</button></article>`).join('')).join('');document.querySelectorAll('[data-action]').forEach(b=>b.addEventListener('click',()=>requestAction(b.dataset.action)))}}
async function refresh(){{if(state.refreshing)return;state.refreshing=true;clearError();serverState.textContent='正在刷新…';try{{const data=await api('/api/overview');branch.textContent=data.workspace.branch;upstream.textContent=data.workspace.upstream?`${{data.workspace.upstream}}　ahead ${{data.workspace.ahead??'—'}} / behind ${{data.workspace.behind??'—'}}`:'未设置上游';dirty.textContent=data.workspace.dirty_count;untracked.textContent=`未跟踪 ${{data.workspace.untracked_count}}　HEAD ${{data.workspace.head.slice(0,10)}}`;catalogCounts.textContent=`${{data.catalog.registered}} / ${{data.catalog.discovered}}`;state.jobs=data.jobs;renderJobs();serverState.textContent=`本机回环　${{data.server_time}}`;running.textContent=data.jobs.filter(j=>['queued','running'].includes(j.status)).length}}catch(e){{showError(`状态读取失败：${{e.message}}。请通过 node scripts/js/cli.mjs serve 启动本机服务。`);serverState.textContent='服务不可用'}}finally{{state.refreshing=false}}}}
function renderJobs(){{jobs.innerHTML=state.jobs.map(j=>`<tr class="job ${{state.selected===j.id?'selected':''}}" data-job="${{esc(j.id)}}"><td><strong>${{esc(j.title)}}</strong><br><span class="muted small">${{esc(j.id)}}</span></td><td><span class="status ${{esc(j.status)}}">${{esc(j.status)}}</span><br><span class="small">${{esc(j.current_step||'')}}</span></td><td>${{j.exit_code??'—'}}</td><td class="small">${{esc(j.created_at)}}</td></tr>`).join('');noJobs.classList.toggle('hidden',state.jobs.length>0);document.querySelectorAll('[data-job]').forEach(r=>r.addEventListener('click',()=>selectJob(r.dataset.job)))}}
async function refreshJobs(){{if(state.jobRefreshing||document.hidden)return;state.jobRefreshing=true;try{{const data=await api('/api/jobs');state.jobs=data.jobs;renderJobs();running.textContent=state.jobs.filter(j=>['queued','running'].includes(j.status)).length;if(state.selected)await loadLog(false)}}catch(e){{showError(`任务刷新失败：${{e.message}}`)}}finally{{state.jobRefreshing=false}}}}
async function requestAction(id,confirmed=false){{const action=ACTIONS.find(a=>a.id===id);if(!action)return;if(action.requiresConfirmation&&!confirmed){{state.pendingAction=id;confirmText.textContent=`${{action.title}}：${{action.description}}`;confirmDialog.returnValue='';confirmDialog.showModal();return}}runAction(id,true)}}
async function runAction(id,confirm){{if(state.running)return;state.running=true;clearError();try{{const data=await api('/api/actions',{{method:'POST',body:JSON.stringify({{actionId:id,confirm}})}});state.selected=data.job.id;state.logOffset=0;log.textContent='';toast(`任务已受理：${{id}}`);await refreshJobs()}}catch(e){{showError(`动作未执行：${{e.message}}`)}}finally{{state.running=false}}}}
async function selectJob(id){{state.selected=id;state.logOffset=0;log.textContent='';renderJobs();await loadLog(true)}}
async function loadLog(reset){{if(!state.selected||state.logLoading)return;state.logLoading=true;const selected=state.selected;try{{if(reset){{state.logOffset=0;log.textContent=''}}let hasMore=false;do{{const part=await api(`/api/jobs/${{selected}}/log?offset=${{state.logOffset}}`);if(state.selected!==selected)return;log.textContent+=part.text;state.logOffset=part.next_offset;hasMore=part.has_more}}while(hasMore);const data=await api(`/api/jobs/${{selected}}`);if(state.selected!==selected)return;const job=data.job;logTitle.textContent=`${{job.title}} · ${{job.status}}`;stepSummary.textContent=(job.steps||[]).map(s=>`${{s.id}}=${{s.status}}(${{s.exit_code}})`).join('　');download.disabled=false;if(state.logOffset>0)log.scrollTop=log.scrollHeight}}catch(e){{showError(`日志读取失败：${{e.message}}`)}}finally{{state.logLoading=false}}}}
document.getElementById('refresh').addEventListener('click',refresh);document.getElementById('confirmAction').addEventListener('click',()=>{{const id=state.pendingAction;state.pendingAction='';if(id)runAction(id,true)}});actionSearch.addEventListener('input',renderActions);download.addEventListener('click',async()=>{{if(!state.selected)return;try{{const response=await fetch(`/api/jobs/${{state.selected}}/download`,{{headers:{{'X-Console-Token':SESSION_TOKEN}}}});if(!response.ok)throw new Error(`HTTP ${{response.status}}`);const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=`${{state.selected}}.log`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}}catch(e){{showError(`下载失败：${{e.message}}`)}}}});renderActions();refresh();setInterval(refreshJobs,1800);setInterval(refresh,12000);
</script>"""
    return {
        "index.html": page("方法论本地知识中心", index_body),
        "commands.html": page("CLI 命令详情", commands_body),
        "console.html": page("研发控制台", console_body),
    }


def generate_pages(root: Path, check: bool = False) -> dict[str, Any]:
    root = Path(root).resolve()
    errors = validate_catalog(root)
    if errors:
        raise RuntimeError("; ".join(errors))
    catalog = build_catalog(root)
    output = root / "knowledge"
    required = ["index.html", "commands.html", "console.html", "command_catalog.json"]
    if check:
        problems: list[str] = []
        for name in required:
            if not (output / name).is_file():
                problems.append(f"missing generated file: knowledge/{name}")
        catalog_path = output / "command_catalog.json"
        if catalog_path.exists():
            existing = json.loads(catalog_path.read_text(encoding="utf-8-sig"))
            if existing.get("source_hash") != catalog["source_hash"]:
                problems.append("command catalog is stale: source hash differs")
            if existing.get("summary") != catalog["summary"]:
                problems.append("command catalog is stale: summary differs")
        pages = render_pages(catalog)
        markers = {"index.html": "命令与知识资产", "commands.html": "CLI 命令详情", "console.html": TOKEN_PLACEHOLDER}
        for name, marker in markers.items():
            path = output / name
            if path.exists() and marker not in path.read_text(encoding="utf-8-sig"):
                problems.append(f"generated page lacks required marker: knowledge/{name}")
        return {"passed": not problems, "errors": problems, "source_hash": catalog["source_hash"], "summary": catalog["summary"]}
    output.mkdir(parents=True, exist_ok=True)
    catalog_text = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    (output / "command_catalog.json").write_bytes(catalog_text.encode("utf-8"))
    for name, content in render_pages(catalog).items():
        (output / name).write_bytes(content.encode("utf-8"))
    return {"passed": True, "generated_at": utc_now(), "source_hash": catalog["source_hash"], "summary": catalog["summary"], "files": [f"knowledge/{name}" for name in required]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate or validate the methodology local knowledge center.")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = generate_pages(Path(args.project_root), check=args.check)
    except Exception as exc:
        result = {"passed": False, "errors": [f"{type(exc).__name__}: {exc}"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
