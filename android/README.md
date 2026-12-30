# Pabrik Diremotin — APK Android native (Kotlin)

Shell native Kotlin satu Activity: WebView ke
`https://pabrik.diremotin.com` (login Cloudflare Access di dalam WebView,
cookie tersimpan). Izin mic Android (`RECORD_AUDIO`) diteruskan ke
`getUserMedia` halaman lewat `WebChromeClient.onPermissionRequest`,
jadi voice note hold-to-talk di ruang diskusi bisa dipakai dari APK.
File chooser halaman juga didukung.

Tanpa AndroidX — hanya framework Android + Kotlin, biar ringan.

## Status

Scaffold lengkap, **belum terbukti build**: VM Jarvis tidak punya
Java/Android SDK (`java: command not found`, tidak ada `~/Android`,
`/opt/android*`, `/usr/lib/android-sdk` per 2026-12-30). Build pertama
dilakukan di mesin yang punya Android Studio / SDK.

## Cara build debug APK

Prasyarat: JDK 17, Android SDK platform 34 + build-tools, Gradle 8.7
(wrapper properties sudah ada; file `gradlew` + `gradle-wrapper.jar`
belum ikut karena dibuat oleh Gradle/Android Studio).

Paling gampang: buka folder `android/` ini di **Android Studio**,
tunggu Gradle sync (Studio membuat wrapper otomatis), lalu
Run ▶ ke HP, atau Build > Build App Bundle(s) / APK(s) > Build APK(s).
Hasil debug: `app/build/outputs/apk/debug/app-debug.apk`.

Lewat terminal (kalau Gradle 8.7 sudah terpasang):

```bash
cd android
gradle wrapper          # sekali saja, membuat gradlew + wrapper jar
./gradlew assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

`local.properties` (isi `sdk.dir=...`) dibuat Android Studio / jangan
di-commit; sudah ditutup `.gitignore` repo.

## Catatan

- `applicationId`: `id.diremotin.pabrik`, minSdk 26, targetSdk 34.
- Release APK butuh keystore signing sendiri, belum disiapkan.
- Voice note butuh halaman pabrik versi voice note (server.py) dan
  izin mic diberikan saat pertama tahan tombol 🎤.
