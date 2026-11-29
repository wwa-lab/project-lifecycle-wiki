#!/usr/bin/env python3
"""Local "同步" (sync) button for prod-kb — stdlib only.

Serves a tiny page on 127.0.0.1 (never 0.0.0.0) with a default Dry-run button
and a separate guarded Publish button that requires explicit confirmation
(`PUBLISH`) plus a configured git remote and HEAD commit.

Usage:  .venv/bin/python scripts/sync_server.py [--port 8770]
API:    POST /api/sync   (header X-Prod-KB: sync, optional JSON {"mode":"dry-run"|"publish","confirm":"PUBLISH"})
        GET  /api/status?offset=N                  → {"state", "exit_code", "log", "offset", ...}
"""
from __future__ import annotations

import argparse
import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
PUBLISH = ROOT / "scripts" / "publish.sh"
HOST = "127.0.0.1"
MAX_LOG_CHARS = 512 * 1024


def git_publish_readiness(remote: str = "origin") -> tuple[bool, bool, str]:
    """Return (remote_ready, has_commit, reason_if_blocked)."""
    r1 = subprocess.run(
        ["git", "remote", "get-url", remote],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    remote_ready = r1.returncode == 0
    r2 = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    has_commit = r2.returncode == 0
    if not remote_ready:
        return False, has_commit, f"未配置远程 '{remote}'（禁止发布）"
    if not has_commit:
        return True, False, "仓库尚无提交（HEAD 不存在，请先提交后再发布）"
    return True, True, ""


class Job:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.state = "idle"  # idle | running | success | failed
        self.mode = "dry-run"
        self.exit_code: int | None = None
        self.log = ""
        self.log_start = 0
        self.total_len = 0
        self.started = ""

    def _append_log(self, chunk: str) -> None:
        with self.lock:
            self.log += chunk
            self.total_len += len(chunk)
            if len(self.log) > MAX_LOG_CHARS:
                drop = len(self.log) - MAX_LOG_CHARS
                self.log = self.log[drop:]
                self.log_start += drop

    def start(self, mode: str = "dry-run") -> bool:
        with self.lock:
            if self.state == "running":
                return False
            self.state = "running"
            self.mode = mode
            self.exit_code = None
            self.log = ""
            self.log_start = 0
            self.total_len = 0
            self.started = time.strftime("%Y-%m-%d %H:%M:%S")
        threading.Thread(target=self._run, args=(mode,), daemon=True).start()
        return True

    def _run(self, mode: str) -> None:
        flag = "--publish" if mode == "publish" else "--dry-run"
        proc: subprocess.Popen[str] | None = None
        rc: int | None = None
        final_state = "failed"
        try:
            proc = subprocess.Popen(
                ["bash", str(PUBLISH), flag],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self._append_log(line)
            rc = proc.wait()
            final_state = "success" if rc == 0 else "failed"
        except Exception as exc:
            self._append_log(f"\n[sync_server] Worker error: {exc}\n")
            rc = rc if rc is not None else 1
            final_state = "failed"
        finally:
            if proc is not None and proc.stdout is not None:
                try:
                    proc.stdout.close()
                except Exception:
                    pass
            with self.lock:
                self.exit_code = rc
                self.state = final_state

    def snapshot(self, offset: int) -> dict:
        remote_ready, has_commit, blocked_reason = git_publish_readiness()
        with self.lock:
            if offset < self.log_start:
                chunk = "[... earlier log truncated ...]\n" + self.log
            else:
                chunk = self.log[offset - self.log_start :]
            return {
                "state": self.state,
                "mode": self.mode,
                "exit_code": self.exit_code,
                "started": self.started,
                "log": chunk,
                "offset": self.total_len,
                "remote_ready": remote_ready,
                "has_commit": has_commit,
                "publish_blocked_reason": blocked_reason,
            }


JOB = Job()

PAGE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>知识库同步 · Project Lifecycle Wiki</title>
<style>
  body{font:15px/1.6 -apple-system,"PingFang SC","Helvetica Neue",sans-serif;margin:0;background:#f6f7f9;color:#1f2933}
  main{max-width:860px;margin:40px auto;padding:0 20px}
  h1{font-size:22px;margin:0 0 6px}
  .note{color:#52606d;margin:0 0 18px}
  .row{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:14px}
  button{font-size:15px;padding:9px 22px;border:0;border-radius:6px;background:#3f51b5;color:#fff;cursor:pointer}
  button.pub{background:#b91c1c}
  button:disabled{background:#9aa5b1;cursor:default}
  #state{font-weight:600}
  .ok{color:#0e7c52}.bad{color:#c62828}.run{color:#854d0e}
  pre{background:#111827;color:#e5e7eb;padding:14px;border-radius:6px;min-height:280px;max-height:60vh;overflow:auto;font:12.5px/1.5 Menlo,monospace;white-space:pre-wrap}
  a{color:#3f51b5}
</style></head><body><main>
<h1>项目生命周期协作知识库 · 本地同步</h1>
<p class="note">默认使用<strong>演练（Dry-run）</strong>：仅预览 <code>inbox/</code>、生成周报与导航、校验字段、构建 MI 与严格构建站点，<strong>不移动文件也不推送远程</strong>。
只有在仓库已配置远程且已有提交后，才可点击红色「发布」按钮并在二次确认中输入 <code>PUBLISH</code> 推送到 <code>gh-pages</code>。本页面只在本机 127.0.0.1 可访问。</p>
<div class="row">
  <button id="dry">演练（Dry-run）</button>
  <button id="pub" class="pub">发布（Publish）</button>
  <span id="state">空闲</span>
  <span id="pubNote" class="note" style="margin:0;font-size:13px"></span>
</div>
<pre id="log">（日志会显示在这里）</pre>
<p class="note">本地预览：<code>.venv/bin/mkdocs serve</code> 后打开 http://127.0.0.1:8000</p>
<script>
let offset=0,timer=null;
const btnDry=document.getElementById('dry'),btnPub=document.getElementById('pub'),st=document.getElementById('state'),pubNote=document.getElementById('pubNote'),log=document.getElementById('log');
function updateControls(s){
  const running=s.state==='running';
  btnDry.disabled=running;
  const canPub=Boolean(s.remote_ready&&s.has_commit);
  btnPub.disabled=running||!canPub;
  pubNote.textContent=s.publish_blocked_reason||'已就绪：可确认发布到 gh-pages';
}
function show(s){
  const map={idle:['空闲',''],running:['同步中…','run'],success:['同步成功','ok'],failed:['同步失败（见日志）','bad']};
  const [t,c]=map[s.state]||[s.state,''];
  const modeTag=s.mode==='publish'?'[发布] ':'[演练] ';
  st.textContent=(s.state==='idle'?t:modeTag+t)+(s.exit_code!==null&&s.exit_code!==undefined?'（exit '+s.exit_code+'）':'');
  st.className=c;
  updateControls(s);
}
async function poll(keepBanner=false){
  if(timer){clearTimeout(timer);timer=null;}
  try{
    const r=await fetch('/api/status?offset='+offset);
    const s=await r.json();
    if(s.log){if(offset===0)log.textContent='';log.textContent+=s.log;log.scrollTop=log.scrollHeight;}
    offset=s.offset;
    if(keepBanner&&s.state!=='running'){updateControls(s);}else{show(s);}
    if(s.state==='running'){timer=setTimeout(()=>poll(false),700);}
  }catch(_e){
    st.textContent='无法读取同步状态';
    st.className='bad';
  }
}
async function trigger(mode,confirmWord){
  btnDry.disabled=true;btnPub.disabled=true;
  const headers={'X-Prod-KB':'sync','Content-Type':'application/json'};
  if(confirmWord){headers['X-Prod-KB-Confirm']=confirmWord;}
  let r;
  try{
    r=await fetch('/api/sync',{method:'POST',headers,body:JSON.stringify({mode,confirm:confirmWord||''})});
  }catch(_e){
    st.textContent='请求失败：无法连接本地服务';
    st.className='bad';
    poll(true);
    return;
  }
  if(!r.ok){
    const err=await r.json().catch(()=>({error:'request failed'}));
    st.textContent=r.status===409?'已有同步在运行':'请求被拒绝：'+(err.error||r.status);
    st.className='bad';
    poll(true);
    return;
  }
  offset=0;log.textContent='';
  poll(false);
}
btnDry.onclick=()=>trigger('dry-run','');
btnPub.onclick=()=>{
  if(!window.confirm('确认要执行真实发布（移动 inbox/ 到 raw/ 并推送到 gh-pages）吗？'))return;
  const typed=window.prompt('请输入 PUBLISH 以确认真实发布：','');
  if(typed!=='PUBLISH'){st.textContent='已取消发布（未输入 PUBLISH）';st.className='';return;}
  trigger('publish','PUBLISH');
};
poll();
</script></main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "prodkb-sync/1"

    def _host_ok(self) -> bool:
        # Reject DNS-rebinding style requests: only accept our own loopback Host header.
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in {"127.0.0.1", "localhost"}

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        if not self._host_ok():
            return self._json(403, {"error": "forbidden host"})
        url = urlparse(self.path)
        if url.path == "/":
            return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        if url.path == "/api/status":
            try:
                offset = int(parse_qs(url.query).get("offset", ["0"])[0])
            except ValueError:
                offset = 0
            return self._json(200, JOB.snapshot(max(offset, 0)))
        return self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        # Custom header forces a CORS preflight for cross-site pages, which we never answer → no CSRF.
        if not self._host_ok() or self.headers.get("X-Prod-KB") != "sync":
            return self._json(403, {"error": "forbidden"})
        if urlparse(self.path).path != "/api/sync":
            return self._json(404, {"error": "not found"})

        payload: dict = {}
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            return self._json(400, {"error": "invalid content-length"})
        if length > 4096:
            return self._json(413, {"error": "payload too large"})
        if length > 0:
            raw_body = self.rfile.read(length)
            try:
                parsed = json.loads(raw_body.decode("utf-8"))
                if not isinstance(parsed, dict):
                    return self._json(400, {"error": "body must be JSON object"})
                payload = parsed
            except (UnicodeDecodeError, json.JSONDecodeError):
                return self._json(400, {"error": "invalid JSON body"})

        mode = str(payload.get("mode") or "dry-run")
        if mode not in {"dry-run", "publish"}:
            return self._json(400, {"error": f"invalid mode: {mode!r}"})

        if mode == "publish":
            confirm_body = str(payload.get("confirm") or "")
            confirm_hdr = str(self.headers.get("X-Prod-KB-Confirm") or "")
            if confirm_body != "PUBLISH" or confirm_hdr != "PUBLISH":
                return self._json(400, {"error": "publish requires explicit PUBLISH confirmation"})
            remote_ready, has_commit, reason = git_publish_readiness()
            if not (remote_ready and has_commit):
                return self._json(400, {"error": reason})

        if not JOB.start(mode=mode):
            return self._json(409, {"error": "already running"})
        return self._json(202, {"started": True, "mode": mode})

    def log_message(self, fmt: str, *args) -> None:
        print(f"[sync_server] {self.address_string()} {fmt % args}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8770)
    args = ap.parse_args()
    srv = ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"知识库同步页面: http://{HOST}:{args.port}/  (Ctrl+C 停止)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
