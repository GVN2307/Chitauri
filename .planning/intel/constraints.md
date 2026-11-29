# Technical Constraints & Specifications

## Zero-Backend Architecture Invariant
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/REQUIREMENTS_SPEC.md
- type: nfr
- content: All YouTube search queries, adaptive audio stream extractions, metadata parsing, and media decoding must execute directly on the client machine. No intermediary proxy servers, cloud scrapers, relay proxies, or third-party logging backends are permitted.

## Local Storage Isolation via .nomedia
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/REQUIREMENTS_SPEC.md
- type: nfr
- content: Downloaded audio tracks and metadata must be stored exclusively in `/sdcard/Music/ChitauriMusic/` (Android) or `%USERPROFILE%\Music\ChitauriMusic\` (Windows). An atomic zero-byte `.nomedia` sentinel file must be created upon directory initialization to block OS media crawlers (`MediaScanner`, Windows Media Player, Groove, Google Drive Sync) while preserving native file manager access.

## Zero Telemetry & On-Device ML Privacy
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/REQUIREMENTS_SPEC.md
- type: nfr
- content: Zero analytics SDKs, crash tracking telemetry (Firebase, Sentry, Mixpanel), device fingerprinting, or user accounts. All taste profile computations, feature vectors, and playback history weights are stored strictly on-device (`files/user_taste_profile.json` or `SharedPreferences`), with a one-tap cache & taste profile purge option.

## Deterministic Audio State Machine
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/REQUIREMENTS_SPEC.md
- type: protocol
- content: Dual-queue preservation (`original_queue` vs `playback_queue`). Toggling Shuffle invokes an unbiased Fisher-Yates algorithm pinning the actively playing track to index `0`. Repeat cycles deterministically through `Off` -> `All` -> `One`.

## Zero Placeholders & CRNN Deep-Music-Tagger Raw Data Flow
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/REQUIREMENTS_SPEC.md
- type: schema
- content: Zero synthetic placeholders, dummy fallbacks, citation fragments, or wikitext artifacts. Only authentic metadata from verified regional discographies (Wikidata, Wikipedia, MusicBrainz, IMDb) may flow through the catalog. Genre and tune classifications must adhere to Mel-Spectrogram feature extraction + CRNN (`kristijanbartol/Deep-Music-Tagger`) to assign Rhythm-DNA (`bpm`, `rhythmPulse`, `harmonicMood`, `energyLevel`, `popularity`).

## Platform Targets & Binary Size Limits
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/REQUIREMENTS_SPEC.md
- type: nfr
- content: Windows Desktop (`chitauri.exe`): Microsoft Edge WebView2, Python 3.14 Async REST, standalone `.exe` < 25 MB. Android Client (`com.chitauri.audio`): Flutter 3.x, Kotlin Foreground Services, AAudio/Oboe via `just_audio`, ABI-split APK (`arm64-v8a`, `armeabi-v7a`, `useLegacyPackaging = true`, 16 KB page-aligned) < 65 MB. Rust Reference Core (`chitauri-core`): `egui`/`eframe`, Tokio, `rodio` 0.17 / `symphonia`, static binary < 15 MB.

## Windows Desktop Localhost REST API
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/ARCHITECTURE.md
- type: api-contract
- content: `ThreadingHTTPServer` bound to `127.0.0.1` on an ephemeral port exposing: `GET /api/search?q={query}`, `GET /api/stream_url?id={videoId}`, `POST /api/download`, `GET /api/downloads/status`, `GET /api/library`, `POST /api/delete`, `GET /stream/{filename}` (HTTP 206 Partial Content), and `POST /api/install_shortcuts`.

## Anonymous InnerTube Extraction & Adaptive Audio
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/ARCHITECTURE.md
- type: protocol
- content: Targets `youtubei/v1/search` and `youtubei/v1/player` with anonymous `ANDROID_MUSIC` or `WEB` client headers. Deciphers signature tokens (`s`, `sp`, `url`) via QuickJS / `yt-dlp` EJS. Prioritizes AAC (`itag 140`, 128-160 kbps) and Opus (`itag 251`, 160 kbps); desktop mode converts to 320 kbps MP3 with embedded artwork and ID3v2 tags via FFmpeg.

## Sub-7s Download Pipeline & Pre-Resolution
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/implementation_plan.md
- type: protocol
- content: Pre-resolve `videoId` in Dart (`youtube_service.dart`) in <400ms via InnerTube search with duration guard (90s–540s). Pass direct watch URL to `MainActivity.kt`, downloading native 128kbps AAC/M4A (`-f "140/ba[ext=m4a]/ba"`, `--concurrent-fragments 4`) without CPU FFmpeg re-encoding to complete in 4–7 seconds.

## Unified Queue Routing, Banner Preservation & Repeat-One Fix
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/implementation_plan.md
- type: protocol
- content: Route all "For You" and Dynamic Mix downloads into `_downloadTasks` in `main.dart` (Tab 3 Queue). Cache song banners to `Music/ChitauriMusic/.covers/<sanitizedFileName>.jpg` and persist metadata in `library_metadata.json`. Fix Repeat-One silent audio bug in `audio_player_service.dart` by calling `await _player.stop()` before `await _player.play(...)`.

## Multi-Regional Sharded Catalog & Rhythm-DNA Scoring
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/implementation_plan.md
- type: schema
- content: Sharded catalog files (`<lang>_<decade>.json` across Telugu, Tamil, Malayalam, Kannada, Hindi + Global English with deep offset 20–180). Permanent fingerprint exclusion (`downloadedFingerprints`, `seenFingerprintsRingBuffer` size 200). Gaussian rarity scoring `exp(-(popularity - 62)^2 / (2 * 14^2))` with seeded reservoir sampling for Dynamic Mixes.
