# Patch otomatis mailbox Pabrik Diremotin

`approval_notify.py` memasukkan item approval ke mailbox
pabrik.diremotin.com tanpa manual. Token agent dibaca di sisi ham dari
`~/apps/pabrik/.env` lewat SSH dan tidak pernah keluar ham.

## Kapan Jarvis pakai

- Delegasi agent macet tanpa blocker, atau kartu izin menunggu klik
  Fikham di chat agent itu: buat item `kartu-izin`.
- Keputusan yang menunggu Fikham: buat item `keputusan`, Fikham bisa
  ACC/Tolak langsung di pabrik.diremotin.com dari HP.

## Contoh

```bash
# Kartu izin menunggu (halaman hanya menunjuk chat agent)
python3 ~/workspace/pabrik-mailbox/approval_notify.py \
  --agent Ultron --kind kartu-izin \
  --title "kartu izin menunggu klik" \
  --detail "Delegasi repost Reels macet sejak 12.00, tanpa blocker."

# Keputusan
python3 ~/workspace/pabrik-mailbox/approval_notify.py \
  --agent Wanda --kind keputusan --id apr-cekpc-qc \
  --title "QC brief Cek PC lanjut atau tahan?"

# Tutup item dummy/selesai dari sisi Jarvis
python3 ~/workspace/pabrik-mailbox/approval_notify.py --jawab-tolak apr-cekpc-qc
```

Output: JSON hasil server + baris notifikasi
`⚠️ Approval needs — Agent: judul (kind). ...` untuk diteruskan ke
Fikham/bot Moon. `--id` yang sama aman diulang (idempotency, tidak dobel).
Tanpa `--id`, id dibuat dari nama agent + timestamp.
