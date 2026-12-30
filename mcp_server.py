#!/usr/bin/env python3
"""MCP server Pabrik Diremotin (stdio, JSON-RPC).

Agent baru cukup pasang MCP ini: board_list, card_add, approval_list,
approval_create, agents_list, heartbeat_report. Data sama dengan
server.py (data/*.json). Token agent lewat env PABRIK_AGENT_TOKEN
di sisi agent, tidak pernah di repo.
"""
import json, sys, time
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"

def load(name): return json.loads((DATA / name).read_text(encoding="utf-8"))
def save(name, obj):
    tmp = DATA / (name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(DATA / name)

TOOLS = [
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
]

def call(name, args):
    if name == "board_list": return load("board.json")
    if name == "agents_list": return load("agents.json")
    if name == "approval_list": return load("approval.json")
    if name == "heartbeat_report":
        return {"ok": True, "agent": args["agent"], "ts": int(time.time())}
    if name == "card_add":
        board = load("board.json")
        col = next((c for c in board["columns"] if c["id"] == args["column"]), None)
        if not col: raise ValueError("kolom tidak dikenal")
        card = {"title": args["title"], "owner": args.get("owner", ""),
                "detail": args.get("detail", ""), "status": col["id"]}
        if not any(k["title"] == card["title"] for k in col["cards"]):
            col["cards"].insert(0, card); save("board.json", board)
        return {"ok": True, "card": card}
    if name == "approval_create":
        items = load("approval.json")
        item = {"id": f"apr-{int(time.time())}", "agent": args["agent"],
                "title": args["title"], "detail": args.get("detail", ""),
                "kind": args.get("kind", "keputusan"),
                "chat_hint": args.get("chat_hint", ""), "created_at": "",
                "status": "menunggu"}
        items["items"].insert(0, item); save("approval.json", items)
        return {"ok": True, "item": item}
    raise ValueError(f"tool tidak dikenal: {name}")

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        req = json.loads(line)
        method, rid = req.get("method"), req.get("id")
        if method == "initialize":
            result = {"protocolVersion": "2024-11-05",
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "pabrik-diremotin", "version": "0.1.0"}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = req.get("params", {})
            try:
                out = call(p["name"], p.get("arguments", {}))
                result = {"content": [{"type": "text",
                          "text": json.dumps(out, ensure_ascii=False)}]}
            except Exception as e:
                result = {"content": [{"type": "text", "text": f"error: {e}"}],
                          "isError": True}
        elif method == "notifications/initialized":
            continue
        else:
            if rid is None: continue
            print(json.dumps({"jsonrpc": "2.0", "id": rid,
                  "error": {"code": -32601, "message": "method tidak dikenal"}}), flush=True)
            continue
        if rid is not None:
            print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}), flush=True)

if __name__ == "__main__":
    main()
