---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
</Technology Stack>
<External Integrations>
**Analysis Date:** 2026-11-29

## APIs & External Services

**YouTube (Zero-Proxy Direct Client Emulation):**
- **YouTube InnerTube API (`https://www.youtube.com/youtubei/v1/search`, `https://www.youtube.com/youtubei/v1/player`)** — Direct on-device search and adaptive audio stream resolution emulating `ANDROID` client (`com.google.android.youtube/19.09.37`) in `src/innertube.rs` and `chitauri_flutter/lib/services/youtube_service.dart`.
  - SDK/Client: `reqwest` (Rust), `http` + `youtube_explode_dart` (Flutter/Dart)
  - Auth: Anonymous (no API key required)
- **YouTube oEmbed & Thumbnails (`https://www.youtube.com/oembed`, `https://i.ytimg.com/vi/...`, `https://img.youtube.com/vi/...`)** — Track metadata and fallback artwork resolution in `chitauri_flutter/lib/services/youtube_service.dart`, `chitauri_flutter/lib/services/storage_service.dart`, and `desktop_app/app.py`.
- **YouTube Web / Mobile Web (`https://m.youtube.com`, `https://www.youtube.com`)** — Embedded WebView browsing with cookie forwarding from Android `CookieManager` to `youtubedl-android` in `chitauri_flutter/lib/views/youtube_webview.dart` and `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt`.
- **yt-dlp / youtubedl-android** — Local extraction engine for audio stream URLs and offline downloads in `desktop_app/app.py` and `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt`.

**Music Metadata & Artwork APIs:**
- **iTunes Search API (`https://itunes.apple.com/search`)** — Live open-catalog track discovery (including English deep-offset anti-crowd queries) and album artwork fallback in `desktop_app/recommendation_engine.py`, `chitauri_flutter/lib/services/open_catalog_service.dart`, and `chitauri_flutter/lib/services/film_banner_resolver.dart`.
  - Auth: None (public unauthenticated REST API)
- **Wikipedia Action & REST APIs (`https://en.wikipedia.org/w/api.php`, `https://en.wikipedia.org/api/rest_v1/page/summary/...`)** — Film banner/poster resolution at runtime (`chitauri_flutter/lib/services/film_banner_resolver.dart`) and tracklist harvesting offline (`scripts/build_regional_dna_catalog.py`, `scripts/enrich_and_purge_catalog.py`, `scripts/harvest_cinema_discography.py`).
  - Auth: None (uses custom `User-Agent` headers in `scripts/`)

**Offline Catalog Harvesting Sources (`scripts/` only, not called at runtime):**
- **Wikidata SPARQL Endpoint (`https://query.wikidata.org/sparql`)** — Regional film/discography harvesting in `scripts/build_regional_dna_catalog.py` and `scripts/harvest_cinema_discography.py`.
- **MusicBrainz Web Service (`https://musicbrainz.org/ws/2/recording`)** — Recording metadata lookup in `scripts/harvest_cinema_discography.py`.
- **IMDb Suggestion API (`https://v3.sg.media-imdb.com/suggestion/x/...`)** — Film metadata lookup in `scripts/harvest_cinema_discography.py`.
- **NaaSongs Sitemaps (`https://naasongs.com.co/sitemap_index.xml`, `post-sitemap*.xml`)** — Sitemap/catalog probing in `scripts/fetch_all_naasongs.py` and `scripts/check_sitemap.py`.
- **Unsplash (`https://images.unsplash.com/photo-...`)** — Mix cover image downloads during offline asset generation in `scripts/generate_mix_covers.py` (bundled locally in `chitauri_flutter/assets/mix_covers/`).

**Remote Catalog Sync:**
- **GitHub Raw Content (`https://raw.githubusercontent.com/GVN2307/Chitauri/main/catalog/`)** — Over-the-air sharded JSON catalog updates (`telugu`, `tamil`, `malayalam`, `kannada`, `hindi` across `1970s`–`2020s`) in `chitauri_flutter/lib/services/telugu_catalog_service.dart`.

**Desktop UI CDN Assets:**
- **Google Fonts & Tailwind CDN (`https://fonts.googleapis.com`, `https://fonts.gstatic.com`, `https://cdn.tailwindcss.com`)** — Loaded by `desktop_app/index.html` for `JetBrains Mono`, `Material Symbols Outlined`, and Tailwind utility classes.

## Data Storage

**Databases:**
- **None (Zero-Database / Local JSON Shards):**
  - Sharded regional catalogs stored as static JSON files in `catalog/` and `chitauri_flutter/assets/catalog/` (`manifest.json`, `composers.json`, `<lang>_<decade>.json`, `dna_cluster_*.json`).
  - Downloaded library metadata stored in `~/Music/ChitauriMusic/tracks_catalog.json` (`desktop_app/app.py`) and Flutter app storage (`chitauri_flutter/lib/services/storage_service.dart`).
  - User playlists and preferences stored in `~/.chitauri/playlists.json` and `~/.chitauri/preferences.json` on desktop (`desktop_app/app.py`), and `SharedPreferences` on Android.

**File Storage:**
- **Local filesystem only:** `~/Music/ChitauriMusic/` (and `.covers/` subdirectory) isolated from OS media indexers via an atomic `.nomedia` sentinel file (`desktop_app/app.py`, `src/storage.rs`, `chitauri_flutter/lib/services/storage_service.dart`).
- **Desktop local streaming:** Embedded `ThreadingHTTPServer` on `127.0.0.1` serving `/stream/<file>` with HTTP `206 Partial Content` byte-range support and `/covers/<id>.jpg` (`desktop_app/app.py`).

**Caching:**
- In-memory and local disk cache (`<ApplicationCacheDirectory>/regional_catalog`) for catalog shards in `chitauri_flutter/lib/services/telugu_catalog_service.dart`.
- Local cover image caching in `~/Music/ChitauriMusic/.covers/` (`desktop_app/app.py`).

## Authentication & Identity

**Auth Provider:**
- **None** — Anonymous, zero-account, zero-telemetry architecture.
- **YouTube WebView Cookie Passthrough (Android only):** Reads session cookies from Android `CookieManager` for `https://www.youtube.com` / `https://m.youtube.com` in `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt` to assist `youtubedl-android` when resolving restricted streams.

## Monitoring & Observability

**Error Tracking:**
- **None** — Zero analytics, zero crash reporting SDKs, zero telemetry.

**Logs:**
- Local `stdout`/`stderr` console logging (`print` in `desktop_app/app.py`, `debugPrint` in Flutter, `android.util.Log` in `MainActivity.kt`).

## CI/CD & Deployment

**Hosting:**
- **GitHub Releases** — Distributes `ChitauriAudio.apk` (split ABIs) and `chitauri.exe` via `.github/workflows/release.yml`.

**CI Pipeline:**
- **GitHub Actions:**
  - `.github/workflows/release.yml` — Triggered on `v*` tags or `workflow_dispatch`; builds Flutter split APKs on `ubuntu-latest` (Java 17, Flutter stable, `flutter test`, `flutter build apk --release --split-per-abi`), builds `chitauri.exe` via PyInstaller on `windows-latest` (Python 3.11), and publishes to GitHub Releases via `softprops/action-gh-release@v2`.
  - `.github/workflows/update_catalog.yml` — Triggered weekly (`cron: '0 3 * * 0'`) or manually; runs `scripts/build_regional_dna_catalog.py`, `scripts/sanitize_catalog.py`, and `scripts/update_manifest.py` on `ubuntu-latest`, committing updated JSON shards to `catalog/` and `chitauri_flutter/assets/catalog/`.

## Environment Configuration

**Required env vars:**
- **Runtime:** None required.
- **CI Release Signing (Optional in `.github/workflows/release.yml`):**
  - `ANDROID_KEYSTORE_BASE64`
  - `ANDROID_KEY_ALIAS`
  - `ANDROID_KEY_PASSWORD`
  - `ANDROID_STORE_PASSWORD`

**Secrets location:**
- GitHub Actions repository secrets (for Android release keystore in `.github/workflows/release.yml`). No `.env` files exist in the workspace.

## Webhooks & Callbacks

**Incoming:**
- **None** — Android `SEND` intent filter (`text/plain` in `chitauri_flutter/android/app/src/main/AndroidManifest.xml`) handles shared YouTube links locally on-device.

**Outgoing:**
- **None** — Localhost HTTP API (`http://127.0.0.1:<port>/api/*`) in `desktop_app/app.py` communicates solely between the PyWebView frontend and Python backend on loopback.

---

*Integration audit: 2026-11-29*
