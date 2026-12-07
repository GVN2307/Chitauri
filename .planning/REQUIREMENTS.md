# Requirements: Chitauri Audio Suite

## v1 Requirements

### Core Architecture & Storage Isolation
- **CORE-01**: Execute all YouTube InnerTube search (`youtubei/v1/search`), player (`youtubei/v1/player`), signature deciphering (QuickJS / `yt-dlp` EJS), and audio decoding directly on-device with zero intermediary servers.
- **CORE-02**: Provision `/sdcard/Music/ChitauriMusic/` (Android) and `%USERPROFILE%\Music\ChitauriMusic\` (Windows) with an atomic zero-byte `.nomedia` sentinel file to block OS media crawlers while preserving file manager access.
- **CORE-03**: Enforce filename sanitization (strip `< > : " / \ | ? * \0`, replace `..`, cap at 120 chars) and canonical path verification strictly inside `ChitauriMusic/` before any write or delete.
- **CORE-04**: Store all taste profile computations, feature vectors, and playback history weights strictly on-device (`files/user_taste_profile.json` / `SharedPreferences`) with zero telemetry SDKs and a one-tap purge option.

### Audio Engine & Playback State Machine
- **AUD-01**: Maintain dual-queue state (`original_queue` vs `playback_queue`) with unbiased Fisher-Yates shuffle pinning the active track to index `0`.
- **AUD-02**: Implement deterministic three-state repeat (`Off` -> `All` -> `One`), including fixing Repeat-One silent audio in `audio_player_service.dart` via `await _player.stop()` before `await _player.play(...)`.
- **AUD-03**: Maintain Rust reference core (`src/`, `rodio` 0.17, `symphonia`, Tokio) with unit/integration tests (`player_state_test.rs`, `storage_isolation_test.rs`) and zero unapproved `unsafe` blocks.

### Discovery, Catalog & Rhythm-DNA
- **CAT-01**: Enforce zero synthetic placeholders, dummy fallbacks, or wikitext artifacts; ingest only authentic metadata from verified regional discographies (Wikidata, Wikipedia, MusicBrainz, IMDb).
- **CAT-02**: Serve multi-regional sharded catalog files (`<lang>_<decade>.json` across Telugu, Tamil, Malayalam, Kannada, Hindi, and Global English with deep offset 20–180).
- **CAT-03**: Apply CRNN Deep-Music-Tagger Rhythm-DNA classification (`bpm`, `rhythmPulse`, `harmonicMood`, `energyLevel`, `popularity`), Gaussian rarity scoring `exp(-(popularity - 62)^2 / (2 * 14^2))`, seeded reservoir sampling, and permanent fingerprint exclusion (`downloadedFingerprints`, `seenFingerprintsRingBuffer` size 200).

### Android Mobile Client (`com.chitauri.audio`)
- **AND-01**: Pre-resolve `videoId` in Dart (`youtube_service.dart`) in <400ms with duration guard (90s–540s) and download native 128kbps AAC/M4A (`-f "140/ba[ext=m4a]/ba"`, `--concurrent-fragments 4`) in `MainActivity.kt` in 4–7 seconds without CPU FFmpeg re-encoding.
- **AND-02**: Route all "For You" and Dynamic Mix downloads into `_downloadTasks` in `main.dart` (Tab 3 Queue), cache song banners to `Music/ChitauriMusic/.covers/<sanitizedFileName>.jpg`, and persist metadata in `library_metadata.json`.
- **AND-03**: Run Kotlin Foreground Services (`ChitauriDownloadService`, `ChitauriPlaybackService`) with `PARTIAL_WAKE_LOCK`, `MediaSessionCompat` lock-screen controls, and ABI-split 16 KB page-aligned APK (< 65 MB).

### Windows Desktop Client (`chitauri.exe`)
- **WIN-01**: Expose `ThreadingHTTPServer` on `127.0.0.1` (ephemeral port) with `/api/search`, `/api/stream_url`, `/api/download`, `/api/downloads/status`, `/api/library`, `/api/delete`, `/stream/{filename}` (HTTP 206 Partial Content), and `/api/install_shortcuts`.
- **WIN-02**: Convert desktop downloads to 320 kbps MP3 with embedded artwork and ID3v2 tags via FFmpeg, and render the 1260x820 WebView2 interface with 36-band Web Audio API spectrum visualizer and turntable animations.
- **WIN-03**: Package standalone `chitauri.exe` via PyInstaller (< 25 MB) with `install.bat`/`install.ps1` desktop/Start Menu integration and Windows `AppUserModelID`.

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| CORE-01 | Phase 1 | Complete |
| CORE-02 | Phase 1 | Complete |
| CORE-03 | Phase 1 | Complete |
| CORE-04 | Phase 1 | Complete |
| AUD-01 | Phase 2 | Complete |
| AUD-02 | Phase 2 | Complete |
| AUD-03 | Phase 2 | Complete |
| CAT-01 | Phase 3 | Complete |
| CAT-02 | Phase 3 | Complete |
| CAT-03 | Phase 3 | Complete |
| AND-01 | Phase 4 | Complete |
| AND-02 | Phase 4 | Complete |
| AND-03 | Phase 4 | Complete |
| WIN-01 | Phase 5 | Complete |
| WIN-02 | Phase 5 | Complete |
| WIN-03 | Phase 5 | Complete |
