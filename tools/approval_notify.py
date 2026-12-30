#!/usr/bin/env python3
"""Patch otomatis mailbox Pabrik Diremotin.

Kirim item approval ke server pabrik di ham lewat SSH. Token agent dibaca
di sisi ham dari ~/apps/pabrik/.env dan tidak pernah keluar ham.

Contoh:
  approval_notify.py --agent Ultron --kind kartu-izin \
      --title "kartu izin menunggu klik" --detail "Delegasi macet sejak 12.00"
  approval_notify.py --agent Wanda --kind keputusan --id apr-contoh \
      --title "setujui rancangan contoh?"
  approval_notify.py --jawab-tolak apr-contoh
"""
import argparse, base64, json, subprocess, sys, time
from datetime import datetime, timezone, timedelta

REMOTE = r'''
import base64, json, sys, urllib.request
payload = json.loads(base64.b64decode(sys.argv[1]))
env = open("/home/fik/apps/pabrik/.env").read().strip()
tokens = json.loads(env.split("=", 1)[1])
token = next(iter(tokens.values()))
path = payload.pop("_path", "/api/approval")
req = urllib.request.Request(
    "http://127.0.0.1:3003" + path,
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json",
             "Authorization": "Bearer " + token,
             "Idempotency-Key": payload.get("_idem", payload.get("id", ""))},
    method="POST")
try:
    with urllib.request.urlopen(req, timeout=15) as r:
        print(r.read().decode())
except urllib.error.HTTPError as e:
    print(json.dumps({"ok": False, "http": e.code, "body": e.read().decode()}))
    sys.exit(1)
'''

def kirim(payload):
    b64 = base64.b64encode(json.dumps(payload).encode()).decode()
    remote_b64 = base64.b64encode(REMOTE.encode()).decode()
    cmd = ["/tmp/ssh-ham.sh",
           f"python3 -c \"import base64,sys;exec(base64.b64decode('{remote_b64}'))\" {b64}"]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        print(out.stdout, out.stderr, file=sys.stderr); sys.exit(out.returncode)
    return json.loads(out.stdout.strip().splitlines()[-1])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent"); ap.add_argument("--title")
    ap.add_argument("--detail", default="")
    ap.add_argument("--kind", choices=["keputusan", "kartu-izin"], default="keputusan")
    ap.add_argument("--id", dest="item_id")
    ap.add_argument("--jawab-tolak", metavar="ID")
    a = ap.parse_args()
    if a.jawab_tolak:
        hasil = kirim({"_path": "/api/approval/answer", "_idem": a.jawab_tolak + ":answer", "id": a.jawab_tolak, "keputusan": "tolak"})
        print(json.dumps(hasil, ensure_ascii=False)); return
    if not a.agent or not a.title:
        ap.error("--agent dan --title wajib (kecuali --jawab-tolak)")
    item_id = a.item_id or f"apr-{a.agent.lower()}-{int(time.time())}"
    hint = (f"Buka chat {a.agent} untuk klik kartu izinnya." if a.kind == "kartu-izin"
            else "Jawab di halaman approval pabrik.diremotin.com.")
    hasil = kirim({"id": item_id, "agent": a.agent, "title": a.title,
                   "detail": a.detail, "kind": a.kind, "chat_hint": hint,
                   "created_at": datetime.now(timezone(timedelta(hours=7))).isoformat()})
    print(json.dumps(hasil, ensure_ascii=False))
    print(hasil.get("notify") or f"⚠️ Approval needs — {a.agent}: {a.title} ({a.kind}). {hint}")

if __name__ == "__main__":
    main()
