# Desktop Pabrik Diremotin — mode sinkron

Desktop Rust+Tauri ini punya dua mode:

- **Mode lokal** (bawaan): board dari file `board-data.json` di folder data app.
- **Mode sinkron**: board + approval mailbox dibaca langsung dari web app
  `https://pabrik.diremotin.com`, tombol ACC/Tolak menulis ke server lalu refresh.
  Status mode tampil di header (🌐 sinkron / 💾 lokal). Sinkron gagal = otomatis
  fallback lokal, alasannya tampil di header.

## Isi config (sekali saja)

Salin `config.example.json` menjadi `config.json` di folder data app, lalu isi:

- Windows: `%APPDATA%\id.diremotin.moonfactory\config.json`
- Linux: `~/.local/share/id.diremotin.moonfactory/config.json`

Isi field:

- `base_url`: `https://pabrik.diremotin.com`
- `cf_access_client_id` + `cf_access_client_secret`: dari Cloudflare Access
  service token (langkah di bawah). Ini yang membuka gerbang Access untuk app,
  menggantikan login OTP email.
- `agent_token`: token agent dari server (`PABRIK_TOKENS` di ham). Wajib untuk
  tombol ACC/Tolak, karena service token Access tidak membawa identitas email.

Saat dev, env `PABRIK_BASE_URL`, `CF_ACCESS_CLIENT_ID`,
`CF_ACCESS_CLIENT_SECRET`, `PABRIK_AGENT_TOKEN` menimpa isi file.
Jangan commit `config.json` — isinya secret.

## Langkah Cloudflare service token (Fikham, sekali saja)

1. Dashboard Cloudflare → Zero Trust → Access controls → Service credentials →
   Create service token, nama `pabrik-desktop`. Salin Client ID dan Client Secret
   (secret hanya tampil sekali) ke `config.json`.
2. Access controls → Applications → `pabrik` → tambah policy baru:
   nama `Desktop service token`, Action **Service Auth**, Include →
   Service Token → pilih `pabrik-desktop`. Policy Tasuke Only yang lama jangan diubah.
3. Di server ham, pastikan env `PABRIK_TOKENS` berisi token agent untuk desktop,
   misalnya `{"FikhamDesktop":"<token-acak>"}`; nilai yang sama masuk `agent_token`.

## Build Windows (.exe)

Target bundle `nsis` dan `msi` sudah ditambah di `tauri.conf.json`, tetapi build
`.exe` harus di mesin Windows atau CI Windows (GitHub Actions `windows-latest`):
`npm install && npm run tauri build` menghasilkan installer NSIS `.exe` dan `.msi`.
VM Linux hanya menghasilkan `.deb`/AppImage.
