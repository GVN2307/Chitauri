# Chitauri Audio Suite

## What This Is

Chitauri Audio Suite is a zero-backend, privacy-first cross-platform audio streaming, offline vault, and recommendation suite targeting **Android** (`com.chitauri.audio` via Flutter/Kotlin), **Windows Desktop** (`chitauri.exe` via Python/WebView2), and a **Rust Reference Core** (`src/`). It executes all YouTube InnerTube search, adaptive audio extraction, metadata parsing, and on-device Rhythm-DNA taste modeling directly on the client device without intermediary servers, accounts, or telemetry.

## Core Value

Deliver deterministic, zero-backend audio discovery, sub-7-second offline vaulting, and lossless dual-queue playback with strict `.nomedia` local storage isolation and authentic raw metadata across Android, Windows Desktop, and Rust.

## Target Platforms

- **Android Mobile (`com.chitauri.audio`)**: Flutter 3.x UI, Kotlin Foreground Services (`ChitauriDownloadService`, `ChitauriPlaybackService`), `PARTIAL_WAKE_LOCK`, `MediaSessionCompat`, AAudio/Oboe via `just_audio`, ABI-split APK (`arm64-v8a`, `armeabi-v7a`, `useLegacyPackaging = true`, 16 KB page-aligned) < 65 MB.
- **Windows Desktop (`chitauri.exe`)**: Microsoft Edge WebView2 (`desktop_app/index.html`), Python 3.14 Async REST (`ThreadingHTTPServer` on `127.0.0.1` with HTTP 206 Partial Content), PyInstaller standalone `.exe` < 25 MB.
- **Rust Reference Core (`chitauri-core`)**: `egui`/`eframe`, Tokio, `rodio` 0.17 / `symphonia`, static binary < 15 MB, zero `unsafe` blocks without safety invariant comments.

## <decisions>

### Locked Architectural Decisions & Invariants
- **Zero-Backend Architecture Invariant**: All YouTube search queries, adaptive audio stream extractions, metadata parsing, and media decoding execute directly on the client machine. No intermediary proxy servers, cloud scrapers, relay proxies, or third-party logging backends are permitted.
- **Local Storage Isolation via `.nomedia`**: Downloaded audio tracks and metadata are stored exclusively in `/sdcard/Music/ChitauriMusic/` (Android) or `%USERPROFILE%\Music\ChitauriMusic\` (Windows). An atomic zero-byte `.nomedia` sentinel file is created upon directory initialization to block OS media crawlers (`MediaScanner`, Windows Media Player, Groove, Google Drive Sync) while preserving native file manager access.
- **Zero Telemetry & On-Device ML Privacy**: Zero analytics SDKs, crash tracking telemetry (Firebase, Sentry, Mixpanel), device fingerprinting, or user accounts. All taste profile computations, feature vectors, and playback history weights are stored strictly on-device (`files/user_taste_profile.json` or `SharedPreferences`) with a one-tap cache & taste profile purge option.
- **Zero Placeholders & CRNN Deep-Music-Tagger Raw Data Flow**: Zero synthetic placeholders, dummy fallbacks, citation fragments, or wikitext artifacts. Only authentic metadata from verified regional discographies (Wikidata, Wikipedia, MusicBrainz, IMDb) may flow through the catalog. Genre and tune classifications adhere to Mel-Spectrogram feature extraction + CRNN (`kristijanbartol/Deep-Music-Tagger`) for Rhythm-DNA (`bpm`, `rhythmPulse`, `harmonicMood`, `energyLevel`, `popularity`).
- **Deterministic Audio State Machine**: Dual-queue preservation (`original_queue` vs `playback_queue`). Toggling Shuffle invokes an unbiased Fisher-Yates algorithm pinning the actively playing track to index `0`. Repeat cycles deterministically through `Off` -> `All` -> `One`.
- **Path Sanitization & Canonical Verification**: Strip `< > : " / \ | ? * \0`, replace `..` traversal sequences, cap filenames at 120 characters, and verify canonical paths are strictly inside `ChitauriMusic/` before any write or delete operation.

</decisions>
