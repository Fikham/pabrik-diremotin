#!/usr/bin/env python3
"""Tes lokal pabrik: API, approval, kartu-izin ditolak, MCP tools/list."""
import base64, json, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
proc = subprocess.Popen([sys.executable, str(ROOT/"server.py"), "18199"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def req(path, data=None):
    r = urllib.request.Request("http://127.0.0.1:18199"+path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
try:
    for _ in range(50):
        try:
            code, health = req("/api/health"); break
        except Exception: time.sleep(0.1)
    assert health["ok"], health
    code, board = req("/api/board"); assert code == 200 and board["columns"]
    code, proj = req("/api/projects"); assert code == 200 and proj["groups"], proj
    names = [k["name"] for g in proj["groups"] for k in g["projects"]]
    assert "Claude Code Diremotin" in names and "Arjaya Steel" in names, names
    code, item = req("/api/approval", {"id":"apr-tes","agent":"Jarvis",
        "title":"Tes approval","kind":"keputusan"})
    assert code == 200 and item["ok"], item
    code, ans = req("/api/approval/answer", {"id":"apr-tes","keputusan":"acc"})
    assert code == 200 and ans["item"]["status"] == "dijawab", ans
    req("/api/approval", {"id":"apr-tes-kartu","agent":"Jarvis",
        "title":"Tes kartu","kind":"kartu-izin"})
    code, rej = req("/api/approval/answer", {"id":"apr-tes-kartu","keputusan":"acc"})
    assert code == 400, rej
    # voice note: POST audio data URL, tampil di diskusi, file bisa diambil
    audio = "data:audio/webm;base64," + base64.b64encode(b"\x1aE\xdf\xa3tes-voice-note").decode()
    code, vn = req("/api/discussion", {"room":"umum","text":"tes voice note","audio":audio})
    assert code == 200 and vn["message"]["audio"].endswith(".webm"), vn
    with urllib.request.urlopen("http://127.0.0.1:18199"+vn["message"]["audio"], timeout=5) as resp:
        assert resp.headers.get_content_type() == "audio/webm", resp.headers
        assert b"tes-voice-note" in resp.read()
    code, bad = req("/api/discussion", {"room":"umum","text":"","audio":"data:text/plain;base64,aGk="})
    assert code == 400, bad
    with urllib.request.urlopen("http://127.0.0.1:18199/", timeout=5) as resp:
        page = resp.read().decode()
    assert 'id="mic"' in page and "MediaRecorder" in page and "draftAudio" in page
    assert page.index("Ruang Diskusi") < page.index("Board Projects") < page.index("Approval Mailbox"), "urutan section"
    # bersihkan pesan + file voice note tes
    p = ROOT/"data"/"discussion.json"; d = json.loads(p.read_text())
    d["messages"] = [m for m in d["messages"] if m["id"] != vn["message"]["id"]]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    (ROOT/"data"/"uploads"/Path(vn["message"]["audio"]).name).unlink(missing_ok=True)
    # bersihkan item tes dari data
    p = ROOT/"data"/"approval.json"; d = json.loads(p.read_text())
    d["items"] = [i for i in d["items"] if not i["id"].startswith("apr-tes")]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1))
finally:
    proc.terminate()
out = subprocess.run([sys.executable, str(ROOT/"mcp_server.py")],
    input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n',
    capture_output=True, text=True, timeout=10)
tools = json.loads(out.stdout)["result"]["tools"]
assert {t["name"] for t in tools} >= {"board_list","approval_create","heartbeat_report"}, tools
print("PASS pabrik v0.1: health, board, approval acc, kartu-izin 400, voice note, MCP tools", len(tools))
