#!/usr/bin/env python3
"""Pabrik Diremotin v0.1 — board + approval mailbox + REST API.

Stdlib only. Jalankan: python3 server.py [port]  (default 8199)
Data hidup di data/board.json dan data/approval.json (pull-type, tanpa cron).

Auth tulis: header Authorization: Bearer <token agent>.
Token agent diatur lewat env PABRIK_TOKENS='{"Jarvis":"...","Wanda":"..."}'
di server, tidak pernah di repo. Tanpa env itu, tulis hanya dari localhost.
Kartu-izin runtime Muse TIDAK bisa dijawab lewat API (400), halaman
hanya menunjuk chat agent untuk klik kartunya.
"""
import base64, json, os, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
TOKENS = json.loads(os.environ.get("PABRIK_TOKENS", "{}"))
IDEMPOTENCY = {}

def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))

def save(name, obj):
    tmp = DATA / (name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(DATA / name)

def discussion(room=None):
    d = load("discussion.json")
    msgs = [m for m in d["messages"] if not room or m["room"] == room]
    return {"rooms": d["rooms"], "messages": msgs}

def discussion_post(room, agent, text, image=None, audio=None):
    room = (room or "umum").strip().lower()
    if not room or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in room):
        raise ValueError("room harus slug huruf kecil, angka, strip")
    if not (text or "").strip() and not image and not audio: raise ValueError("text kosong")
    d = load("discussion.json")
    if not any(r["id"] == room for r in d["rooms"]):
        d["rooms"].append({"id": room, "title": room})
    ts = int(time.time())
    msg = {"id": f"msg-{ts}-{len(d['messages'])}", "room": room,
           "agent": agent, "text": (text or "").strip(), "ts": ts}
    if image:
        head, _, b64 = image.partition(",")
        ext = "png" if "png" in head else "jpg" if "jpeg" in head or "jpg" in head else "webp" if "webp" in head else None
        if not ext or len(b64) > 8000000: raise ValueError("gambar tidak didukung atau terlalu besar")
        up = DATA / "uploads"; up.mkdir(exist_ok=True)
        name = f"{msg['id']}.{ext}"
        (up / name).write_bytes(base64.b64decode(b64))
        msg["image"] = f"/uploads/{name}"
    if audio:
        head, _, b64 = audio.partition(",")
        ext = ("webm" if "audio/webm" in head else "ogg" if "audio/ogg" in head
               else "mp3" if "audio/mpeg" in head or "audio/mp3" in head
               else "m4a" if "audio/mp4" in head or "audio/x-m4a" in head or "audio/m4a" in head
               else None)
        if not ext or not b64 or len(b64) > 12000000:
            raise ValueError("audio tidak didukung atau terlalu besar (maks ~9 MB)")
        try: raw = base64.b64decode(b64, validate=True)
        except Exception: raise ValueError("audio base64 tidak valid")
        up = DATA / "uploads"; up.mkdir(exist_ok=True)
        name = f"{msg['id']}-audio.{ext}"
        (up / name).write_bytes(raw)
        msg["audio"] = f"/uploads/{name}"
    d["messages"].append(msg); save("discussion.json", d)
    return msg

MCP_TOOLS = [
 {"name": "board_list", "description": "Baca board pabrik semua kolom dan kartu",
  "inputSchema": {"type": "object", "properties": {}}},
 {"name": "card_add", "description": "Tambah kartu ke kolom board (planned/building/proving/needs-you/merged)",
  "inputSchema": {"type": "object", "required": ["column", "title"],
   "properties": {"column": {"type": "string"}, "title": {"type": "string"},
                  "owner": {"type": "string"}, "detail": {"type": "string"}}}},
 {"name": "approval_list", "description": "Daftar item approval mailbox",
  "inputSchema": {"type": "object", "properties": {}}},
 {"name": "approval_create", "description": "Buat item approval keputusan/kartu-izin untuk Fikham",
  "inputSchema": {"type": "object", "required": ["agent", "title"],
   "properties": {"agent": {"type": "string"}, "title": {"type": "string"},
                  "detail": {"type": "string"}, "kind": {"type": "string"},
                  "chat_hint": {"type": "string"}}}},
 {"name": "agents_list", "description": "Daftar agent tim dan status stay-awake",
  "inputSchema": {"type": "object", "properties": {}}},
 {"name": "heartbeat_report", "description": "Lapor heartbeat stay-awake agent",
  "inputSchema": {"type": "object", "required": ["agent"],
   "properties": {"agent": {"type": "string"}}}},
 {"name": "projects_list", "description": "Baca Board Projects semua proyek Diremotin (live/menunggu/ditahan)",
  "inputSchema": {"type": "object", "properties": {}}},
 {"name": "discussion_list", "description": "Baca ruang diskusi per proyek, opsional filter room",
  "inputSchema": {"type": "object",
   "properties": {"room": {"type": "string"}}}},
 {"name": "discussion_post", "description": "Kirim pesan ke ruang diskusi proyek, room baru otomatis dibuat",
  "inputSchema": {"type": "object", "required": ["room", "text"],
   "properties": {"room": {"type": "string"}, "text": {"type": "string"},
                  "agent": {"type": "string"}}}},
]

def mcp_call(name, args, agent):
    # Kartu-izin tidak bisa dijawab lewat MCP: tidak ada tool answer.
    if name == "board_list": return load("board.json")
    if name == "agents_list": return load("agents.json")
    if name == "approval_list": return load("approval.json")
    if name == "heartbeat_report":
        return {"ok": True, "agent": args.get("agent", agent), "ts": int(time.time())}
    if name == "card_add":
        board = load("board.json")
        col = next((c for c in board["columns"] if c["id"] == args["column"]), None)
        if not col: raise ValueError("kolom tidak dikenal")
        card = {"title": args["title"], "owner": args.get("owner", agent),
                "detail": args.get("detail", ""), "status": col["id"]}
        if not any(k["title"] == card["title"] for k in col["cards"]):
            col["cards"].insert(0, card); save("board.json", board)
        return {"ok": True, "card": card}
    if name == "approval_create":
        kind = args.get("kind", "keputusan")
        if kind not in ("keputusan", "kartu-izin"):
            raise ValueError("kind harus keputusan atau kartu-izin")
        items = load("approval.json")
        item = {"id": args.get("id") or f"apr-{int(time.time())}",
                "agent": args.get("agent", agent), "title": args["title"],
                "detail": args.get("detail", ""), "kind": kind,
                "chat_hint": args.get("chat_hint", ""), "created_at": "",
                "status": "menunggu"}
        if not any(i["id"] == item["id"] for i in items["items"]):
            items["items"].insert(0, item); save("approval.json", items)
        return {"ok": True, "item": item,
                "notify": f"\u26a0\ufe0f Approval needs \u2014 {item['agent']}: {item['title']} ({item['kind']}). {item['chat_hint']}"}
    if name == "projects_list": return load("projects.json")
    if name == "discussion_list": return discussion(args.get("room"))
    if name == "discussion_post":
        return {"ok": True, "message": discussion_post(args["room"], agent, args["text"])}
    raise ValueError(f"tool tidak dikenal: {name}")


PAGE = """<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="/favicon.svg"><title>Pabrik Diremotin</title>
<style>
:root{--navy:#0e1a35;--lav:#c9b8ff;--oranye:#ff7a1a;--bg:#f4f0ff}
*{box-sizing:border-box}body{margin:0;font-family:Archivo,system-ui,sans-serif;background:var(--bg);color:var(--navy)}
header{background:var(--navy);color:#fff;padding:20px;border-bottom:4px solid var(--oranye);position:sticky;top:0;z-index:5}.logo{height:44px;width:auto;display:block;margin:0 0 8px}@media(max-width:640px){.logo{height:36px}}header h1{margin:0;font-size:28px}
header p{margin:6px 0 0;opacity:.85}main{padding:16px;display:grid;gap:16px}
section{background:#fff;border:3px solid var(--navy);box-shadow:6px 6px 0 var(--navy);padding:14px}
h2{margin:0 0 10px}.needs{border-color:var(--oranye);box-shadow:6px 6px 0 var(--oranye)}
.card{border:2px solid var(--navy);padding:10px;margin:8px 0;background:#fff;overflow-wrap:anywhere;min-width:0}
.badge{display:inline-block;white-space:normal;overflow-wrap:anywhere;background:var(--lav);border:2px solid var(--navy);padding:1px 8px;font-weight:700}
.badge.kartu{background:#ddd}.badge.keputusan{background:var(--oranye);color:#fff}
button{font:inherit;font-weight:700;border:2px solid var(--navy);background:var(--lav);padding:6px 14px;cursor:pointer}
.proj{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.proj .card{margin:0}.proj a{color:var(--navy);font-weight:700}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
@media(max-width:640px){.proj{grid-template-columns:1fr}.cols{grid-template-columns:1fr}main{padding:10px}button{padding:10px 18px}}
</style></head><body>
<header><img class="logo" src="/logo-diremotin-white.svg" alt="DIREMOTIN — SOLUSI CERDAS • KERJA TERARAH"><h1>Pabrik Diremotin</h1><p>Board + approval mailbox tim AI. Needs you hanya keputusan Fikham.</p></header>
<main>
<section><h2>💬 Ruang Diskusi</h2>
<label>Room <select id="room" onchange="muatDiskusi()"></select></label>
<div id="diskusi" style="max-height:420px;overflow-y:auto;padding-right:4px">Memuat…</div>
<div id="draft" style="display:none;margin-top:10px"></div>
<form onsubmit="return kirimDiskusi(event)" style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">
<input id="pesan" placeholder="Tulis pesan sebagai Fikham…" style="flex:1;min-width:0;font:inherit;padding:8px;border:2px solid var(--navy)">
<button type="button" id="mic" title="Tahan untuk voice note, lepas untuk selesai" style="touch-action:none;user-select:none;-webkit-user-select:none">🎤 Tahan</button>
<button type="submit">Kirim</button></form></section>
<section><h2>🗂️ Board Projects</h2><p id="proj-meta"><small>Memuat…</small></p><div id="projects">Memuat…</div></section>
<section class="needs"><h2>⚠️ Approval Mailbox</h2><div id="approval">Memuat…</div></section>
<section><h2>Board Kerja</h2><div class="cols" id="board">Memuat…</div></section>
</main>
<script>
async function jawab(id,keputusan){
  const r=await fetch('/api/approval/answer',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id,keputusan})});
  alert(r.ok?'Tercatat: '+keputusan:'Ditolak: '+(await r.text())); muat();
}
async function muat(){
  const a=await (await fetch('/api/approval')).json();
  document.getElementById('approval').innerHTML=a.items.filter(i=>i.status==='menunggu')
    .map(i=>`<div class="card"><span class="badge ${i.kind}">${i.kind}</span>
      <b>${i.agent}</b>: ${i.title}<br><small>${i.detail||''}</small><br>
      ${i.kind==='keputusan'
        ?`<button onclick="jawab('${i.id}','acc')">ACC</button> <button onclick="jawab('${i.id}','tolak')">Tolak</button>`
        :`<small>Halaman ini cuma menunjuk — buka chat ${i.agent} untuk klik kartu izinnya.</small>`}
      </div>`).join('')||'Tidak ada yang menunggu.';
  const pr=await (await fetch('/api/projects')).json();
  document.getElementById('proj-meta').innerHTML='<small>Semua proyek Diremotin dalam satu board · update '+esc(pr.updated)+' · '+esc(pr.note||'')+'</small>';
  document.getElementById('projects').innerHTML=pr.groups.map(g=>
    `<h3>${esc(g.title)} (${g.projects.length})</h3><div class="proj">`+
    g.projects.map(k=>`<div class="card"><b>${esc(k.name)}</b> <span class="badge">${esc(k.status)}</span><br><small>${esc(k.owner||'')}</small><br>${esc(k.detail||'')}${k.link?`<br><a href="${esc(k.link)}" target="_blank" rel="noopener">${esc(k.link)}</a>`:''}</div>`).join('')+'</div>'
  ).join('');
  const b=await (await fetch('/api/board')).json();
  document.getElementById('board').innerHTML=b.columns.map(c=>
    `<div><h3>${c.title||c.id} (${c.cards.length})</h3>`+
    c.cards.map(k=>`<div class="card"><b>${k.title}</b><br><small>${k.owner||''} — ${k.detail||''}</small></div>`).join('')+'</div>'
  ).join('');
}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function muatDiskusi(){
  const sel=document.getElementById('room');
  const d=await (await fetch('/api/discussion'+(sel.value?'?room='+encodeURIComponent(sel.value):''))).json();
  if(!sel.options.length) sel.innerHTML=d.rooms.map(r=>`<option value="${esc(r.id)}">${esc(r.title)}</option>`).join('');
  const box=document.getElementById('diskusi');
  const dekatBawah=box.dataset.pertama!=='1'||box.scrollHeight-box.scrollTop-box.clientHeight<80;
  const posisi=box.scrollTop;
  box.innerHTML=d.messages.map(m=>
    `<div class="card"><span class="badge">${esc(m.agent)}</span> <small>${new Date(m.ts*1000).toLocaleString('id-ID')}</small><br>${esc(m.text)}${m.image?`<br><img src="${esc(m.image)}" style="max-width:100%;border:2px solid var(--navy);margin-top:6px">`:''}${m.audio?`<br><audio controls preload="metadata" src="${esc(m.audio)}" style="width:100%;margin-top:6px"></audio>`:''}</div>`
  ).join('')||'Belum ada pesan di room ini.';
  box.scrollTop=dekatBawah?box.scrollHeight:posisi;box.dataset.pertama='1';
}
async function kirimDiskusi(e){
  e.preventDefault();
  const inp=document.getElementById('pesan');
  if(!inp.value.trim()&&!draftImage&&!draftAudio){inp.focus();return false;}
  const r=await fetch('/api/discussion',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':'web-'+Date.now()},
    body:JSON.stringify({room:document.getElementById('room').value,text:inp.value,image:draftImage,audio:draftAudio})});
  if(r.ok){inp.value='';draftImage=null;draftAudio=null;renderDraft();muatDiskusi();}else alert('Ditolak: '+(await r.text()));
  return false;
}
let draftImage=null, draftAudio=null;
function renderDraft(){
  const d=document.getElementById('draft');
  if(!draftImage&&!draftAudio){d.style.display='none';d.innerHTML='';return;}
  d.style.display='block';
  d.innerHTML=(draftImage?`<img src="${draftImage}" style="max-width:220px;border:2px solid var(--navy)"> <button type="button" onclick="draftImage=null;renderDraft()">Batal gambar</button> `:'')
    +(draftAudio?`<audio controls src="${draftAudio}" style="vertical-align:middle;max-width:100%"></audio> <button type="button" onclick="draftAudio=null;renderDraft()">Batal voice note</button>`:'');
}
let recorder=null, recChunks=[], recStream=null;
async function mulaiRekam(e){
  e.preventDefault();
  if(recorder) return;
  try{ recStream=await navigator.mediaDevices.getUserMedia({audio:true}); }
  catch(err){ alert('Mic tidak bisa diakses: '+err.message); return; }
  const mime=['audio/webm;codecs=opus','audio/webm','audio/ogg;codecs=opus','audio/mp4']
    .find(m=>window.MediaRecorder&&MediaRecorder.isTypeSupported(m));
  recorder=new MediaRecorder(recStream, mime?{mimeType:mime}:undefined);
  recChunks=[];
  recorder.ondataavailable=ev=>{if(ev.data.size)recChunks.push(ev.data);};
  recorder.onstop=()=>{
    const blob=new Blob(recChunks,{type:recorder.mimeType||'audio/webm'});
    recStream.getTracks().forEach(t=>t.stop()); recStream=null; recorder=null;
    const btn=document.getElementById('mic'); btn.textContent='🎤 Tahan'; btn.style.background='';
    if(!blob.size) return;
    const r=new FileReader();
    r.onload=()=>{draftAudio=r.result;renderDraft();document.getElementById('pesan').focus();};
    r.readAsDataURL(blob);
  };
  recorder.start();
  const btn=document.getElementById('mic'); btn.textContent='● Merekam… lepas'; btn.style.background='var(--oranye)';
}
function berhentiRekam(e){ if(e)e.preventDefault(); if(recorder&&recorder.state==='recording')recorder.stop(); }
const micBtn=document.getElementById('mic');
micBtn.addEventListener('pointerdown',mulaiRekam);
micBtn.addEventListener('pointerup',berhentiRekam);
micBtn.addEventListener('pointerleave',berhentiRekam);
micBtn.addEventListener('pointercancel',berhentiRekam);
micBtn.addEventListener('contextmenu',e=>e.preventDefault());
document.addEventListener('paste',e=>{const item=[...(e.clipboardData||{}).items||[]].find(i=>i.type.startsWith('image/'));if(!item)return;const r=new FileReader();r.onload=()=>{draftImage=r.result;renderDraft();document.getElementById('pesan').focus();};r.readAsDataURL(item.getAsFile());});
muat(); muatDiskusi(); setInterval(()=>{muat();muatDiskusi();},10000);
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def agent(self):
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            tok = auth[7:]
            for name, t in TOKENS.items():
                if tok == t: return name
            return None
        if self.headers.get("Cf-Access-Authenticated-User-Email", "").lower() == "tasukehinto@gmail.com":
            return "Fikham"
        if not TOKENS and self.client_address[0] in ("127.0.0.1", "::1"):
            return "localhost"
        return None
    def body_json(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")
    def do_GET(self):
        if self.path in ("/", "/index.html", "/approval.html"):
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        elif self.path in ("/logo-diremotin-white.svg", "/favicon.svg"):
            body = (DATA / Path(self.path).name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        elif self.path.startswith("/uploads/"):
            name = Path(self.path).name
            f = DATA / "uploads" / name
            if not f.exists(): return self.send_json(404, {"error": "tidak ditemukan"})
            body = f.read_bytes()
            self.send_response(200)
            ct = {".png":"image/png",".jpg":"image/jpeg",".webp":"image/webp",
                  ".webm":"audio/webm",".ogg":"audio/ogg",".mp3":"audio/mpeg",".m4a":"audio/mp4"}
            self.send_header("Content-Type", ct.get(Path(name).suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        elif self.path.startswith("/api/discussion"):
            from urllib.parse import urlparse, parse_qs
            room = parse_qs(urlparse(self.path).query).get("room", [None])[0]
            self.send_json(200, discussion(room))
        elif self.path == "/api/board": self.send_json(200, load("board.json"))
        elif self.path == "/api/projects": self.send_json(200, load("projects.json"))
        elif self.path == "/api/approval": self.send_json(200, load("approval.json"))
        elif self.path == "/api/agents": self.send_json(200, load("agents.json"))
        elif self.path == "/api/health":
            self.send_json(200, {"ok": True, "service": "pabrik-diremotin", "ts": int(time.time())})
        else: self.send_json(404, {"error": "tidak ditemukan"})

    def do_mcp(self):
        # MCP over HTTP: Bearer token agent wajib, tanpa kecuali localhost.
        auth = self.headers.get("Authorization", "")
        agent = None
        if auth.startswith("Bearer "):
            for name, t in TOKENS.items():
                if auth[7:] == t: agent = name
        if not agent:
            return self.send_json(401, {"jsonrpc": "2.0", "id": None,
                "error": {"code": -32001, "message": "token agent tidak valid"}})
        try: req = self.body_json()
        except Exception:
            return self.send_json(400, {"jsonrpc": "2.0", "id": None,
                "error": {"code": -32700, "message": "JSON tidak valid"}})
        method, rid = req.get("method"), req.get("id")
        if method == "notifications/initialized" or rid is None:
            self.send_response(202); self.send_header("Content-Length", "0")
            self.end_headers(); return
        if method == "initialize":
            result = {"protocolVersion": "2024-11-05",
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "pabrik-diremotin", "version": "0.1.0"}}
        elif method == "tools/list":
            result = {"tools": MCP_TOOLS}
        elif method == "tools/call":
            p = req.get("params", {})
            try:
                out = mcp_call(p["name"], p.get("arguments", {}), agent)
                result = {"content": [{"type": "text",
                          "text": json.dumps(out, ensure_ascii=False)}]}
            except Exception as e:
                result = {"content": [{"type": "text", "text": f"error: {e}"}],
                          "isError": True}
        elif method == "ping":
            result = {}
        else:
            return self.send_json(200, {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": "method tidak dikenal"}})
        self.send_json(200, {"jsonrpc": "2.0", "id": rid, "result": result})
    def do_POST(self):
        if self.path == "/mcp": return self.do_mcp()
        key = self.headers.get("Idempotency-Key")
        if key and key in IDEMPOTENCY:
            return self.send_json(200, IDEMPOTENCY[key])
        agent = self.agent()
        if not agent:
            return self.send_json(401, {"error": "token agent tidak valid"})
        try: data = self.body_json()
        except Exception: return self.send_json(400, {"error": "JSON tidak valid"})
        result = None
        if self.path == "/api/approval":
            items = load("approval.json")
            item = {"id": data.get("id") or f"apr-{int(time.time())}",
                    "agent": data.get("agent", agent), "title": data["title"],
                    "detail": data.get("detail", ""), "kind": data.get("kind", "keputusan"),
                    "chat_hint": data.get("chat_hint", ""), "created_at": data.get("created_at", ""),
                    "status": "menunggu"}
            if item["kind"] not in ("keputusan", "kartu-izin"):
                return self.send_json(400, {"error": "kind harus keputusan atau kartu-izin"})
            if any(i["id"] == item["id"] for i in items["items"]):
                result = {"ok": True, "duplicate": True, "item": item}
            else:
                items["items"].insert(0, item); save("approval.json", items)
                result = {"ok": True, "item": item,
                          "notify": f"⚠️ Approval needs — {item['agent']}: {item['title']} ({item['kind']}). {item['chat_hint']}"}
        elif self.path == "/api/approval/answer":
            items = load("approval.json")
            item = next((i for i in items["items"] if i["id"] == data.get("id")), None)
            if not item: return self.send_json(404, {"error": "item tidak ditemukan"})
            if item["kind"] == "kartu-izin":
                return self.send_json(400, {"error": "kartu-izin hanya bisa diklik di chat agent, halaman ini cuma menunjuk"})
            if data.get("keputusan") not in ("acc", "tolak"):
                return self.send_json(400, {"error": "keputusan harus acc atau tolak"})
            item["status"] = "dijawab"; item["keputusan"] = data["keputusan"]
            item["dijawab_oleh"] = agent; save("approval.json", items)
            result = {"ok": True, "item": item}
        elif self.path == "/api/board/card":
            board = load("board.json")
            col = next((c for c in board["columns"] if c["id"] == data.get("column")), None)
            if not col: return self.send_json(400, {"error": "kolom tidak dikenal"})
            card = {"title": data["title"], "owner": data.get("owner", agent),
                    "detail": data.get("detail", ""), "status": col["id"]}
            if any(k["title"] == card["title"] for k in col["cards"]):
                result = {"ok": True, "duplicate": True, "card": card}
            else:
                col["cards"].insert(0, card); save("board.json", board)
                result = {"ok": True, "card": card}
        elif self.path == "/api/discussion":
            try:
                msg = discussion_post(data.get("room", "umum"), agent, data.get("text", ""), data.get("image"), data.get("audio"))
            except ValueError as e:
                return self.send_json(400, {"error": str(e)})
            result = {"ok": True, "message": msg}
        elif self.path == "/api/heartbeat":
            result = {"ok": True, "agent": data.get("agent", agent), "ts": int(time.time())}
        else:
            return self.send_json(404, {"error": "tidak ditemukan"})
        if key: IDEMPOTENCY[key] = result
        self.send_json(200, result)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8199
    host = os.environ.get("PABRIK_HOST", "127.0.0.1")
    print(f"Pabrik Diremotin di http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
