#!/usr/bin/env python3
"""Template sesi dev Pabrik Diremotin: proyek baru satu konteks.

Satu delegator, satu konteks: proyek baru otomatis folder repo lokal
berisi README + BRIEF + LOG + handler dari templates/ repo pabrik,
.gitignore standar secret, git init + commit awal.

Kebijakan: satu proyek satu repo private GitHub Fikham, scan secret
sebelum push, push lewat ham (SSH agent forwarding), log besar di
Brain Diremotin, Wanda QC Prove, kartu board pabrik.

Contoh:
  python3 tools/new_project.py cekpc "Cek kesehatan PC UMKM" Ultron
"""
import argparse
import datetime
import pathlib
import re
import subprocess
import sys

REPO_PABRIK = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = REPO_PABRIK / "templates"
BASE_DEFAULT = pathlib.Path.home() / "workspace" / "repos"

GITIGNORE = """\
.env
.env.*
*.token
*.pem
*.key
id_rsa*
credentials*
*secret*
node_modules/
dist/
target/
__pycache__/
*.tmp
*.tgz
*.zip
*.bak
backups/
data/
.vercel/
"""


def baca_template(nama):
    path = TEMPLATES / nama
    if not path.is_file():
        sys.exit(f"template tidak ditemukan: {path}")
    return path.read_text(encoding="utf-8")


def isi_brief(nama, tujuan, owner):
    teks = baca_template("BRIEF-proyek.md")
    teks = teks.replace("<nama proyek>", nama)
    teks = teks.replace(
        "Tujuan:", f"Tujuan: {tujuan}", 1)
    teks = teks.replace(
        "Pembagian kerja:",
        f"Pembagian kerja: owner {owner}, delegator Jarvis (hub), "
        "Wanda QC Prove sebelum lapor Fikham.", 1)
    teks = teks.replace(
        "Batas/ACC:",
        "Batas/ACC: satu proyek satu repo private, scan secret sebelum "
        "push, push lewat ham, deploy/uang/produksi ACC Fikham dulu. "
        "Kartu-izin runtime hanya diklik Fikham di chat agent.", 1)
    teks = teks.replace(
        "Bukti selesai:",
        "Bukti selesai: no proof no merge — link/file/tes nyata, "
        "kartu board pabrik dipindah Merged, log besar di Brain.", 1)
    return teks


def isi_log(nama, owner):
    tanggal = datetime.date.today().isoformat()
    teks = baca_template("LOG-proyek.md")
    teks = teks.replace("<nama proyek>", nama)
    teks = teks.replace(
        "- <tanggal> <agent>: <selesai apa> — bukti: <link/file/tes>",
        f"- {tanggal} Jarvis: repo proyek dibuat dari template sesi dev "
        f"pabrik, owner {owner} — bukti: commit awal repo lokal.")
    return teks


def isi_handler(nama, tujuan, owner):
    teks = baca_template("handler.md")
    teks = teks.replace("<dari> ke <ke>", f"Jarvis ke {owner}")
    teks = teks.replace(
        "Konteks:",
        f"Konteks: proyek {nama}, satu delegator satu konteks. "
        "Baca BRIEF.md + LOG.md repo ini sebelum mulai, jangan "
        "minta Fikham jelaskan ulang.", 1)
    teks = teks.replace("Tugas:", f"Tugas: {tujuan}", 1)
    teks = teks.replace(
        "Bukti diminta:",
        "Bukti diminta: link/file/tes nyata per klaim selesai, "
        "update LOG.md + kartu board pabrik.", 1)
    teks = teks.replace(
        "Batas:",
        "Batas: scan secret sebelum push, push lewat ham, "
        "Wanda QC Prove, ACC Fikham untuk deploy/uang/produksi.", 1)
    return teks


def isi_readme(nama, tujuan, owner):
    return f"""\
# {nama}

{tujuan}

Owner: {owner}. Delegator: Jarvis (hub Pabrik Diremotin).
Konteks bersama: `BRIEF.md` (tujuan/pembagian/batas/bukti),
`LOG.md` (catatan kerja + bukti), `handler.md` (serah terima tugas).

Aturan: satu proyek satu repo private, scan secret sebelum push,
push lewat ham, log besar di Brain Diremotin, Wanda QC Prove,
no proof no merge.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Buat repo proyek baru dari template sesi dev pabrik.")
    parser.add_argument("nama", help="nama proyek slug, mis. cekpc")
    parser.add_argument("tujuan", help="tujuan proyek satu kalimat")
    parser.add_argument("owner", help="owner agent, mis. Ultron")
    parser.add_argument(
        "--base-dir", default=str(BASE_DEFAULT),
        help="folder induk repo (default ~/workspace/repos)")
    args = parser.parse_args()

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.nama):
        sys.exit("nama proyek harus slug huruf kecil/angka/strip: "
                 f"{args.nama!r}")

    folder = pathlib.Path(args.base_dir).expanduser() / args.nama
    if folder.exists():
        sys.exit(f"folder sudah ada, ditolak: {folder}")

    folder.mkdir(parents=True)
    berkas = {
        "README.md": isi_readme(args.nama, args.tujuan, args.owner),
        "BRIEF.md": isi_brief(args.nama, args.tujuan, args.owner),
        "LOG.md": isi_log(args.nama, args.owner),
        "handler.md": isi_handler(args.nama, args.tujuan, args.owner),
        ".gitignore": GITIGNORE,
    }
    for nama_file, isi in berkas.items():
        (folder / nama_file).write_text(isi, encoding="utf-8")

    def git(*cmd):
        subprocess.run(["git", "-C", str(folder), *cmd],
                       check=True, capture_output=True, text=True)

    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("-c", "user.name=Jarvis", "-c", "user.email=jarvis@diremotin.com",
        "commit", "-q", "-m",
        f"Template sesi dev pabrik: {args.nama} owner {args.owner}")
    commit = subprocess.run(
        ["git", "-C", str(folder), "rev-parse", "--short", "HEAD"],
        check=True, capture_output=True, text=True).stdout.strip()

    print(f"Repo lokal jadi: {folder} commit {commit}")
    print("Isi: " + ", ".join(sorted(berkas)))
    print("\nLangkah berikutnya:")
    print(f"1. Fikham buat repo GitHub private kosong nama {args.nama} "
          "(tanpa README).")
    print("2. Scan secret, lalu push lewat ham (SSH agent forwarding), "
          "verifikasi ls-remote cocok commit lokal.")
    print("3. Tambah kartu board pabrik kolom Planned/Building, "
          f"owner {args.owner}.")
    print("4. Owner baca BRIEF.md + handler.md, kerja, update LOG.md "
          "dengan bukti; Wanda QC Prove sebelum Merged.")


if __name__ == "__main__":
    main()
