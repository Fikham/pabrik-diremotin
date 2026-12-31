# LOG — Pabrik Diremotin

- 2026-12-30: repo dibuat Fikham, scaffold v0.1 Jarvis: server.py
  board+approval+REST API, mcp_server.py tools agent, data awal dari
  board hidup + approval nyata menunggu. Tes lokal di tests/.
- 2026-12-30: ACC Fikham memproses zip Moon RF1. Desktop Tauri Moon masuk `desktop/`, dipoles brand diremotin.com, server page diselaraskan tema Moon. Wanda QC menyusul.
- 2026-12-30: build Tauri terbukti di VM Jarvis. Rust 1.101.0, webkit2gtk 2.52.6, cargo build --release exit 0 dalam 11m30s, binary moon-factory 16MB SHA-256 44199052..., tes headless Xvfb hidup 12 detik tanpa crash, board-data ter-seed. Bundle .deb/AppImage menyusul.
- 2026-12-30: bundle .deb jadi 4,1MB SHA ae37e23b..., AppImage gagal linuxdeploy di VM ini. Screenshot QC dummy docs/qc/ HP Needs you oranye di atas, desktop scroll header sticky, approval dummy ACC/Tolak+kartu-izin. Menunggu vonis QC ulang Wanda.
- 2026-12-30: QC ulang Wanda APPROVE 6 poin dari screenshot dummy. Batas: teks asli panjang belum teruji.
- 2026-12-30: fix ACC dari HP error: auth tulis terima header Cloudflare Access email tasuke sebagai Fikham; CSS HP satu kolom tombol besar.
- 2026-12-30: desktop sinkron API pabrik.diremotin.com via config lokal CF Access service token + Bearer agent, fallback lokal, target bundle nsis/msi. Token agent desktop di .env ham izin 600.
- 2026-12-30: patch otomatis mailbox tools/approval_notify.py, tes dummy idempotency + tolak bersih, aturan AGENTS Jarvis.
- 2026-12-30: template sesi dev tools/new_project.py dari templates/ BRIEF/LOG/handler, tes dummy /tmp commit 1eef8f1 placeholder bersih folder ada ditolak, dummy dihapus.
- 2026-12-30: MCP over HTTP POST /mcp di server.py, Bearer wajib, 6 tools sama stdio, tes lokal PASS tanpa token 401. Belum deploy.
- 2026-12-30: ruang diskusi per proyek data/discussion.json room umum+pabrik-diremotin, API GET/POST /api/discussion auth+idempotency, MCP discussion_list/discussion_post total 8 tools HTTP+stdio, UI web di bawah approval. Tes lokal salinan: tanpa token 401, token dummy masuk idempotency tidak dobel, GET terbaca, MCP 8 tools discussion_post room baru jalan. Belum deploy.
- 2026-12-30: voice note ruang diskusi web (tombol mic hold-to-talk MediaRecorder, draft preview audio+teks, POST /api/discussion field audio data URL webm/ogg/mp3/m4a maks ~9MB, simpan data/uploads, audio player di pesan) + scaffold APK native Kotlin android/ (WebView pabrik.diremotin.com, RECORD_AUDIO via onPermissionRequest, file chooser). Tes lokal PASS. APK belum terbukti build: VM tanpa Java/Android SDK, cara build di android/README.md.

- 2027-01-01: Board Projects di halaman utama posisi kedua di bawah Ruang Diskusi (chat), data `data/projects.json` kelompok Live/Menunggu/Ditahan, API `/api/projects`, MCP tool `projects_list` (HTTP+stdio) supaya Moon bisa baca. Approval mailbox dan Board Kerja di bawahnya, MCP tailnet/voice note tidak berubah.
