"""Dependency-free asyncio web dashboard for MeshWeaver coordinator state."""

import asyncio
import json
from typing import Dict, Any


DASHBOARD_HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MeshWeaver | Control Center</title>
<style>
:root{color-scheme:dark;--bg:#0b1020;--panel:#151d31;--muted:#9aa8c2;--text:#edf2ff;--accent:#69d2c2;--line:#293651;--good:#62d6a5;--warn:#ffca72;--bad:#ff7d8a}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(135deg,#0b1020,#101a2e);font:15px/1.5 system-ui,Segoe UI,sans-serif;color:var(--text)}main{max-width:1200px;margin:auto;padding:32px 22px 56px}.top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:24px}.brand{font-size:25px;font-weight:750;letter-spacing:.2px}.brand span{color:var(--accent)}.sub,.muted{color:var(--muted)}.pill{border:1px solid var(--line);border-radius:999px;padding:7px 12px;color:var(--good);font-size:13px}.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:18px 0}.card,.panel{background:rgba(21,29,49,.94);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:0 12px 34px #0002}.metric{font-size:30px;font-weight:750;margin-top:5px}.label{color:var(--muted);font-size:13px}.layout{display:grid;grid-template-columns:1.2fr .8fr;gap:14px;margin-top:14px}.panel h2{font-size:17px;margin:0 0 14px}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:10px 9px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--muted);font-weight:600}.status{font-weight:700}.online,.SUCCESS{color:var(--good)}.offline,.FAILED{color:var(--bad)}.SUBMITTED,.RUNNING{color:var(--warn)}.empty{padding:22px;color:var(--muted);text-align:center}.foot{color:var(--muted);font-size:12px;margin-top:20px}@media(max-width:850px){.grid{grid-template-columns:repeat(2,1fr)}.layout{grid-template-columns:1fr}}@media(max-width:480px){main{padding:20px 12px}.grid{gap:8px}.card{padding:13px}.metric{font-size:24px}}
</style></head><body><main>
<header class="top"><div><div class="brand">Mesh<span>Weaver</span> Control Center</div><div class="sub">Live peer health, resource scheduling and task execution</div></div><div class="pill" id="connection">Connecting…</div></header>
<section class="grid"><article class="card"><div class="label">Registered peers</div><div class="metric" id="peers">—</div></article><article class="card"><div class="label">Online peers</div><div class="metric" id="online">—</div></article><article class="card"><div class="label">Eligible workers</div><div class="metric" id="eligible">—</div></article><article class="card"><div class="label">Tasks tracked</div><div class="metric" id="tasks">—</div></article></section>
<section class="layout"><article class="panel"><h2>Peer resource status</h2><div class="table-wrap"><table><thead><tr><th>Node</th><th>Peer ID</th><th>CPU</th><th>Available RAM</th><th>Health</th><th>Score</th></tr></thead><tbody id="peerRows"><tr><td colspan="6" class="empty">Waiting for peer reports…</td></tr></tbody></table></div></article>
<article class="panel"><h2>Task lifecycle</h2><div class="grid" style="grid-template-columns:repeat(2,minmax(0,1fr));margin:0 0 10px"><div><div class="label">Succeeded</div><div class="metric" id="success">0</div></div><div><div class="label">Failed</div><div class="metric" id="failed">0</div></div><div><div class="label">Running</div><div class="metric" id="running">0</div></div><div><div class="label">Submitted</div><div class="metric" id="submitted">0</div></div></div><div class="muted" id="taskHint">Task activity will appear here.</div></article></section>
<section class="panel" style="margin-top:14px"><h2>Recent tasks</h2><div class="table-wrap"><table><thead><tr><th>Task ID</th><th>Status</th><th>Submitted</th><th>Completed</th><th>Details</th></tr></thead><tbody id="taskRows"><tr><td colspan="5" class="empty">No tasks submitted yet.</td></tr></tbody></table></div></section>
<div class="foot">Auto-refreshes every 2 seconds · Dashboard data is held in coordinator memory · <span id="updated">—</span></div>
</main><script>
const byId=id=>document.getElementById(id);const fmt=v=>v==null?'—':v;const shortId=v=>v?v.slice(0,12):'—';
function cell(v){const td=document.createElement('td');td.textContent=fmt(v);return td}
function row(values,cls){const tr=document.createElement('tr');values.forEach(v=>tr.appendChild(cell(v)));if(cls)tr.className=cls;return tr}
async function refresh(){try{const res=await fetch('/api/status',{cache:'no-store'});if(!res.ok)throw Error('HTTP '+res.status);const d=await res.json();byId('connection').textContent='● Coordinator connected';byId('peers').textContent=d.summary.registered_peers;byId('online').textContent=d.summary.online_peers;byId('eligible').textContent=d.summary.eligible_peers;byId('tasks').textContent=d.tasks.total;for(const s of ['SUCCESS','FAILED','RUNNING','SUBMITTED'])byId(s.toLowerCase()).textContent=d.tasks.by_status[s]||0;
const pr=byId('peerRows');pr.replaceChildren();if(!d.peers.length)pr.innerHTML='<tr><td colspan="6" class="empty">No peers registered yet. Start a worker node.</td></tr>';else d.peers.forEach(p=>{const tr=row([p.node_id,shortId(p.peer_id),p.cpu_usage==null?'—':p.cpu_usage+'%',p.available_ram==null?'—':p.available_ram+' MB',p.online?'ONLINE':'STALE',p.score==null?'—':p.score]);tr.children[4].className='status '+(p.online?'online':'offline');pr.appendChild(tr)});
const tr=byId('taskRows');tr.replaceChildren();if(!d.recent_tasks.length)tr.innerHTML='<tr><td colspan="5" class="empty">No tasks submitted yet.</td></tr>';else d.recent_tasks.slice().reverse().forEach(t=>{const detail=t.status==='FAILED'?(t.error_type+': '+t.error_message):(t.status==='SUCCESS'?'Result returned':'');const r=row([shortId(t.task_id),t.status,t.submitted_at,t.completed_at,detail]);r.children[1].className='status '+t.status;tr.appendChild(r)});byId('taskHint').textContent=d.tasks.total?`${d.tasks.total} task record(s) retained in coordinator history.`:'Submit a demo task to see its lifecycle.';byId('updated').textContent='Updated '+new Date().toLocaleTimeString();}catch(e){byId('connection').textContent='● Coordinator unavailable';byId('connection').style.color='var(--bad)';}}
refresh();setInterval(refresh,2000);
</script></body></html>'''


def build_dashboard_data(server) -> Dict[str, Any]:
    """Create a JSON-safe snapshot from a UDPServer instance."""
    resources = server.scheduler.get_peer_resources()
    ranked = {item["node_id"]: item for item in server.scheduler.rank_peers()}
    peer_by_node = {
        item.get("node_id"): item
        for item in server.dht.get_all_peer_details()
        if item.get("node_id")
    }
    peers = []
    online_count = 0
    for node_id, report in resources.items():
        online = server.scheduler._is_report_fresh(report)
        online_count += int(online)
        rank = ranked.get(node_id, {})
        peers.append({
            "node_id": node_id,
            "peer_id": peer_by_node.get(node_id, {}).get("peer_id"),
            "cpu_usage": report.get("cpu_usage"),
            "available_ram": report.get("available_ram"),
            "online": online,
            "score": rank.get("score"),
            "endpoint": server.peer_endpoints.get(node_id),
        })
    records = server.result_tracker.list_records()
    # The dashboard needs lifecycle metadata, not serialized task results.
    recent_records = [
        {key: value for key, value in record.items() if key != "result_data"}
        for record in records[-20:]
    ]
    summary = server.result_tracker.get_summary()
    summary["registered_peers"] = len(server.dht.get_all_peer_details())
    summary["online_peers"] = online_count
    summary["eligible_peers"] = len(ranked)
    return {
        "summary": summary,
        "peers": peers,
        "tasks": server.result_tracker.get_summary(),
        "recent_tasks": recent_records,
    }


async def _write_response(writer, status: str, body: bytes, content_type: str) -> None:
    header = (
        f"HTTP/1.1 {status}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Cache-Control: no-store\r\n"
        "Connection: close\r\n\r\n"
    ).encode("ascii")
    writer.write(header + body)
    await writer.drain()


async def handle_dashboard_request(reader, writer, server) -> None:
    try:
        request_line = await asyncio.wait_for(reader.readline(), timeout=3)
        if not request_line:
            return
        parts = request_line.decode("ascii", "replace").strip().split()
        while True:
            line = await asyncio.wait_for(reader.readline(), timeout=3)
            if line in (b"\r\n", b"\n", b""):
                break
        path = parts[1].split("?", 1)[0] if len(parts) >= 2 else "/"
        if path == "/api/status":
            body = json.dumps(build_dashboard_data(server), default=str).encode("utf-8")
            await _write_response(writer, "200 OK", body, "application/json; charset=utf-8")
        elif path in ("/", "/index.html"):
            await _write_response(writer, "200 OK", DASHBOARD_HTML.encode("utf-8"), "text/html; charset=utf-8")
        else:
            await _write_response(writer, "404 Not Found", b"Not found", "text/plain; charset=utf-8")
    except (asyncio.TimeoutError, ConnectionError, BrokenPipeError):
        pass
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except (ConnectionError, BrokenPipeError):
            pass


async def start_dashboard(server, host: str = "127.0.0.1", port: int = 8080):
    return await asyncio.start_server(
        lambda reader, writer: handle_dashboard_request(reader, writer, server),
        host,
        port,
    )
