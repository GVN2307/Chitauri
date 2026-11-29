---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
<!-- refreshed: 2026-11-29 -->
<Architecture>
**Analysis Date:** 2026-11-29

## System Overview

Chitauri is a zero-backend, local-first multi-platform audio suite with three client implementations sharing a common data/storage contract (`/Music/ChitauriMusic/` + `.nomedia` + `tracks_catalog.json`) and a sharded regional Rhythm-DNA catalog pipeline:

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Client Presentation Layers                          │
├───────────────────────────┬───────────────────────────┬─────────────────────┤
│   Flutter Mobile UI       │   Windows Desktop UI      │  Rust Reference UI  │
│ `chitauri_flutter/lib/`   │ `desktop_app/index.html`  │ `src/ui/*.rs`       │
└─────────────┬─────────────┴─────────────┬─────────────┴──────────┬──────────┘
              │                           │                        │
              ▼                           ▼                        ▼
┌───────────────────────────┬───────────────────────────┬─────────────────────┐
│  Dart Services & Kotlin   │ Localhost HTTP + Python   │ Rust Core & Tokio   │
│  `chitauri_flutter/lib/   │ `desktop_app/app.py`      │ `src/app.rs`,       │
│  services/` + `MainActivity│ `recommendation_engine.py`│ `player.rs`,        │
│  .kt`, Foreground Services│ (HTTP 206 Range Streaming)│ `downloader.rs`     │
└─────────────┬─────────────┴─────────────┬─────────────┴──────────┬──────────┘
              │                           │                        │
              └───────────────────────────┼────────────────────────┘
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                Local Storage, Isolation & External Sources                  │
│  - Isolated Media Store: `~/Music/ChitauriMusic/` + `.nomedia` sentinel     │
│  - Catalog Shards: `catalog/*.json` & `chitauri_flutter/assets/catalog/`    │
│  - Anonymous Extraction: InnerTube / `yt-dlp` / `youtube_explode_dart`      │
│  - Open Catalog APIs: iTunes Search API, Wikidata/Wikipedia                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| Flutter App Shell | Tab navigation, download queue orchestration, onboarding, mini/vinyl player | `chitauri_flutter/lib/main.dart` |
| Flutter Audio Engine | Dual-queue playback (`_originalQueue` vs `_playbackQueue`), Fisher-Yates shuffle, repeat modes, stream broadcasts | `chitauri_flutter/lib/services/audio_player_service.dart` |
| Flutter Storage Guard | `/ChitauriMusic` provisioning, `.nomedia` sentinel enforcement, `tracks_catalog.json` & `library_metadata.json` | `chitauri_flutter/lib/services/storage_service.dart` |
| Flutter Extraction | YouTube search, stream resolution, and `yt-dlp` native channel download bridge | `chitauri_flutter/lib/services/youtube_service.dart` |
| Flutter Catalog & ML | Sharded JSON catalog loader, `TasteProfiler`, 6D `AudioFeatureVector` KNN & Random Forest | `chitauri_flutter/lib/services/telugu_catalog_service.dart`, `chitauri_flutter/lib/services/recommendation_ml_engine.dart` |
| Android Native Bridge | `MethodChannel` handlers for `hardware_fx`, `ytdlp`, `media_session`, plus foreground services | `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt` |
| Desktop HTTP & WebView Host | Ephemeral `127.0.0.1` `ThreadingHTTPServer`, HTTP 206 range streaming, `pywebview` EdgeChromium host | `desktop_app/app.py` |
| Desktop Web UI | Single-page Tailwind/JS studio with 36-band Web Audio API spectrum visualizer & turntable | `desktop_app/index.html` |
| Desktop ML Engine | 1:1 Python parity with Flutter `TasteProfiler`, KNN mood clustering, and 12-tree Random Forest | `desktop_app/recommendation_engine.py` |
| Rust Reference Core | `eframe`/`egui` immediate-mode app, `rodio` audio sink, `InnerTubeClient`, `Downloader` | `src/app.rs`, `src/player.rs`, `src/innertube.rs`, `src/downloader.rs` |
| Catalog Ingestion Pipeline | Wikidata/Wikipedia/NaaSongs scraping, sanitization, CRNN Rhythm-DNA tagging, and JSON sharding | `scripts/build_regional_dna_catalog.py`, `scripts/deep_music_tagger.py`, `scripts/shard_catalog_engine.py` |

## Pattern Overview

**Overall:** Multi-Platform Local-First Layered Architecture (Zero-Backend Client-Side Suite)

**Key Characteristics:**
- **Zero-Backend Invariant:** No central API server or user database exists. All recommendation scoring, playlist management, audio extraction, and metadata persistence execute locally on the user's device.
- **Dual-Queue Playback State Machine:** Implemented identically across Dart (`chitauri_flutter/lib/services/audio_player_service.dart`) and Rust (`src/player.rs`). Maintains `original_queue` alongside `playback_queue` so toggling shuffle restores exact track order without loss, while pinning the active track to index `0` during Fisher-Yates shuffling.
- **Localhost Bridge Pattern (Desktop):** `desktop_app/app.py` embeds an ephemeral `ThreadingHTTPServer` on `127.0.0.1:0` serving `desktop_app/index.html`, REST `/api/*` endpoints, and HTTP 206 Partial Content audio streams to a `pywebview` EdgeChromium window.
- **Native MethodChannel + Foreground Service Pattern (Android):** Flutter delegates hardware DSP (`Equalizer`, `BassBoost`, `Virtualizer`), `youtubedl-android` (`yt-dlp` + `ffmpeg`), and `MediaSessionCompat` lock-screen controls to Kotlin over three `MethodChannel`s, backed by `ChitauriDownloadService` (`PARTIAL_WAKE_LOCK`) and `ChitauriPlaybackService`.
- **Sharded Static/Remote Catalog:** Regional cinema catalogs are pre-sharded into `{language}_{decade}.json` and `dna_cluster_*.json` files in `catalog/` (with a manifest in `catalog/manifest.json`), updated weekly via GitHub Actions (`.github/workflows/update_catalog.yml`).

## Layers

**Presentation Layer:**
- Purpose: Render responsive dark-mode UI (`#09090B` / `#0B0B0E` obsidian background, `#4ADE80` mint accent), vinyl turntable animations, and interactive queues.
- Location: `chitauri_flutter/lib/views/`, `chitauri_flutter/lib/widgets/`, `desktop_app/index.html`, `src/ui/`
- Contains: Flutter `StatefulWidget` views, Tailwind/Vanilla JS SPA, `egui` immediate-mode renderers.
- Depends on: Application/Service layer (`services/`, `/api/*` REST endpoints, `AppEvent` channels).
- Used by: End users via Android touch UI, Windows `pywebview` window, or `eframe` window.

**Service & Engine Layer:**
- Purpose: Coordinate audio playback, YouTube extraction, recommendation ML (KNN + Random Forest), taste profiling, and storage isolation.
- Location: `chitauri_flutter/lib/services/`, `desktop_app/app.py`, `desktop_app/recommendation_engine.py`, `src/player.rs`, `src/downloader.rs`, `src/innertube.rs`
- Contains: Singleton service classes (Dart), HTTP request handler + `DesktopRecommendationEngine` (Python), `AudioPlayer` + `Downloader` (Rust).
- Depends on: OS native bridges (Kotlin `MethodChannel`, `yt-dlp`/`ffmpeg` subprocesses, `rodio` audio output) and local filesystem.
- Used by: Presentation layer.

**Native Platform & OS Integration Layer:**
- Purpose: Provide hardware audio effects, background execution survival, wake locks, Windows AppUserModelID/shortcuts, and Android media notifications.
- Location: `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/`, `desktop_app/app.py` (lines 1080–1165), `src/lib.rs` (`android_main`)
- Contains: `MainActivity.kt`, `ChitauriDownloadService.kt`, `ChitauriPlaybackService.kt`, PowerShell shortcut provisioning.
- Depends on: Android SDK (`MediaSessionCompat`, `PowerManager.WakeLock`, `youtubedl-android`) and Windows Shell/Win32 APIs.
- Used by: Service & Engine layer.

**Data & Catalog Persistence Layer:**
- Purpose: Store downloaded audio files, cover art, user taste profiles, playlists, and sharded discography metadata with OS media-scanner isolation.
- Location: `~/Music/ChitauriMusic/` (runtime), `~/.chitauri/` (desktop state), `catalog/`, `chitauri_flutter/assets/catalog/`
- Contains: `.nomedia` sentinel, `tracks_catalog.json`, `library_metadata.json`, `user_taste_profile.json`, `playlists.json`, `preferences.json`, `{lang}_{decade}.json`.
- Depends on: Local filesystem (`StorageService`, `storage.rs`, `app.py`).
- Used by: Service & Engine layer and `scripts/` pipeline.

## Data Flow

### Primary Request Path: Track Discovery, Extraction & Local Playback (Flutter Android)

1. `TeluguCatalogService.initializeCatalog()` (`chitauri_flutter/lib/services/telugu_catalog_service.dart:61`) loads sharded regional JSONs (`{lang}_{decade}.json`) from cache/assets and merges live iTunes tracks from `OpenCatalogService.loadCatalog()` (`chitauri_flutter/lib/services/open_catalog_service.dart:31`).
2. `TasteProfiler` (`chitauri_flutter/lib/services/taste_profiler.dart`) and `RecommendationMlEngine` (`chitauri_flutter/lib/services/recommendation_ml_engine.dart`) score and cluster tracks into 6D `AudioFeatureVector`s for the "For You" feed.
3. When the user taps play/download, `MainScreen._startDownload()` (`chitauri_flutter/lib/main.dart:147`) enqueues a `DownloadTask` and invokes `YouTubeService.instance` (`chitauri_flutter/lib/services/youtube_service.dart`), which resolves the YouTube video and delegates extraction to `MainActivity.kt` over the `com.chitauri.audio/ytdlp` `MethodChannel` while `ChitauriDownloadService.kt` holds a `PARTIAL_WAKE_LOCK`.
4. `StorageService` (`chitauri_flutter/lib/services/storage_service.dart`) writes the audio file into `ChitauriMusic/`, ensures `.nomedia` exists, and updates `tracks_catalog.json`.
5. `AudioPlayerService` (`chitauri_flutter/lib/services/audio_player_service.dart`) plays the local file via `audioplayers`, broadcasts state/position streams to `MiniPlayer` / `VinylPlayerSheet`, and syncs metadata/controls to `ChitauriPlaybackService.kt` via `com.chitauri.audio/media_session`.

### Desktop Streaming & Download Path (`desktop_app/`)

1. `desktop_app/index.html` issues `fetch('/api/for_you')` or `fetch('/api/search?q=...')` to `ChitauriDesktopServer` (`desktop_app/app.py:644`).
2. For instant streaming, the UI requests `/api/stream_url` (`desktop_app/app.py:682`) or plays a local file via `/stream/<track_id>` (`desktop_app/app.py:716`) with HTTP `206 Partial Content` byte-range support.
3. For offline download, `POST /api/download` or `POST /api/catalog/download` (`desktop_app/app.py:821`, `854`) spawns a background thread tracked in `ACTIVE_DOWNLOADS`, invoking `yt-dlp`/`ffmpeg` and persisting the track to `~/Music/ChitauriMusic/tracks_catalog.json`.

### Rust Reference Core Event Loop (`src/`)

1. `main()` (`src/main.rs:14`) or `android_main()` (`src/lib.rs:11`) initializes a multi-threaded Tokio runtime and launches `eframe::run_native` with `ChitauriApp` (`src/app.rs:32`).
2. User actions spawn async tasks on `tokio_handle` (`InnerTubeClient::search`, `Downloader::download_track`), which send `AppEvent` messages over `std::sync::mpsc::Sender<AppEvent>`.
3. On each frame, `ChitauriApp::handle_events()` (`src/app.rs:76`) drains `event_rx.try_recv()` and mutates UI state or `Arc<Mutex<AudioPlayer>>`.

**State Management:**
- **Flutter:** Singleton services (`*.instance`) exposing `StreamController.broadcast()` streams; `MainScreen` holds active tab, track list, and download queue in `StatefulWidget` state; preferences persist in `SharedPreferences` and JSON files.
- **Desktop:** Python server persists state in `~/.chitauri/playlists.json`, `~/.chitauri/preferences.json`, and `~/Music/ChitauriMusic/tracks_catalog.json`; browser UI maintains transient playback queue and Web Audio `AnalyserNode` state in `desktop_app/index.html`.
- **Rust:** `ChitauriApp` owns UI state directly and wraps `AudioPlayer` in `Arc<Mutex<AudioPlayer>>` (`src/app.rs:24`).

## Key Abstractions

**`Track` / `TeluguSong` (Unified Media Item):**
- Purpose: Represents either a downloaded local audio file (`Track`) or a catalog discovery item with Rhythm-DNA attributes (`TeluguSong`).
- Examples: `chitauri_flutter/lib/models/track.dart`, `chitauri_flutter/lib/models/telugu_song.dart`, `src/models.rs`
- Pattern: Immutable data models with JSON serialization (`fromJson`/`toJson` in Dart, `serde::Serialize`/`Deserialize` in Rust).

**`AudioFeatureVector` & `TasteProfiler`:**
- Purpose: Converts song metadata (`tempoBucket`, `mood`, `energyLevel`, `year`) into a 6D normalized feature vector (`bpmNormalized`, `energy`, `valence`, `acousticness`, `eraScalar`, `popularity`) for KNN Euclidean clustering and Gaussian rarity-weighted scoring.
- Examples: `chitauri_flutter/lib/services/recommendation_ml_engine.dart:35`, `chitauri_flutter/lib/services/taste_profiler.dart:43`, `desktop_app/recommendation_engine.py:1`
- Pattern: Cross-platform algorithmic parity (Dart and Python implementations mirror each other).

**`StorageService` / `storage.rs` (`.nomedia` Isolation Protocol):**
- Purpose: Centralizes all media writes under `ChitauriMusic/` and atomically maintains `.nomedia` to block OS media scanners while preserving direct file manager access.
- Examples: `chitauri_flutter/lib/services/storage_service.dart:19`, `desktop_app/app.py:30`, `src/storage.rs`
- Pattern: Singleton / module-level filesystem guard with filename sanitization.

## Entry Points

**Flutter Android Mobile App:**
- Location: `chitauri_flutter/lib/main.dart:21` (`main()`) and `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt:44`
- Triggers: Android launcher (`android.intent.action.MAIN`).
- Responsibilities: Ensures `.nomedia` sentinel, initializes `TasteProfiler` and `TeluguCatalogService`, registers Kotlin `MethodChannel`s, and mounts `ChitauriApp`.

**Windows Desktop App:**
- Location: `desktop_app/app.py:1156` (`main()`)
- Triggers: `python desktop_app/app.py` or standalone PyInstaller binary `chitauri.exe`.
- Responsibilities: Sets Windows `AppUserModelID`, ensures shortcuts, starts `ThreadingHTTPServer` on `127.0.0.1:0`, and opens `pywebview` EdgeChromium window (`1260x820`).

**Rust Reference Client (Desktop & Android NativeActivity):**
- Location: `src/main.rs:14` (`main()`) and `src/lib.rs:11` (`android_main()`)
- Triggers: `cargo run` (desktop) or `cargo apk` (Android).
- Responsibilities: Configures Tokio runtime, sets panic crash logging on Android, and runs `eframe` immediate-mode GUI.

## Architectural Constraints

- **Zero Asset Bloat (`.agents/rules/v2-architecture.md`):** Large JSON catalogs and audio files must not bloat app assets; full catalogs are designed to be fetched/cached via HTTPS or sharded cleanly (`catalog/manifest.json` + `TeluguCatalogService.catalogBaseUrl`). Note: `chitauri_flutter/pubspec.yaml` currently bundles `assets/catalog/` as a local fallback.
- **Native Extraction Packaging (`.agents/rules/v2-architecture.md`):** Android builds must retain `useLegacyPackaging = true` in Gradle so `youtubedl-android` can execute uncompressed `.so` binaries (`libpython`, `libffmpeg`, `yt-dlp`) and maintain 16 KB (`0x4000`) page alignment.
- **Duration Guardrails on Search Extraction:** Automated `ytsearch1:` calls enforce duration filtering (`duration > 120 & duration < 480`) to avoid YouTube Shorts and full-movie jukeboxes.
- **Zero Placeholders Invariant (`AGENTS.md`):** Synthetic placeholder titles, mock artists, or hardcoded fallback songs are prohibited; tracks must originate from authentic discography registries.
- **Threading & Concurrency:**
  - Flutter runs UI on the main isolate and offloads `yt-dlp` extraction to Kotlin `CoroutineScope(Dispatchers.IO)` and `ChitauriDownloadService`.
  - Desktop runs `ThreadingHTTPServer` in a daemon thread while `pywebview.start()` owns the main UI thread; shared download state is guarded by `DOWNLOAD_LOCK = threading.Lock()` (`desktop_app/app.py:139`).
  - Rust runs `eframe` on the main thread, `tokio` worker threads for network/downloads, and guards `AudioPlayer` with `Arc<Mutex<AudioPlayer>>`.

## Anti-Patterns

### Bundling Unsharded Monolithic Catalogs in Mobile Assets

**What happens:** Placing large monolithic JSON files directly inside `chitauri_flutter/assets/` increases APK size and memory pressure on startup.
**Why it's wrong:** Violates `.agents/rules/v2-architecture.md` ("Zero Asset Bloat") and slows cold boot parsing.
**Do this instead:** Shard catalogs by language/decade and DNA cluster (`catalog/*.json` indexed by `catalog/manifest.json`) and fetch/cache shards into `getApplicationCacheDirectory()/regional_catalog` (`chitauri_flutter/lib/services/telugu_catalog_service.dart:46`).

### Hardcoded Language or Placeholder Fallbacks

**What happens:** Returning synthetic placeholder track names or assuming a single default language when metadata is missing.
**Why it's wrong:** Violates the Pure Raw Data Invariant in `AGENTS.md` and corrupts `TasteProfiler` and `AudioFeatureVector` scoring.
**Do this instead:** Filter invalid entries at ingestion (`scripts/sanitize_catalog.py`) and derive search queries dynamically from authentic `song.language`, `song.movie`, and `song.composer` attributes.

## Error Handling

**Strategy:** Graceful degradation with local fallbacks and non-blocking UI feedback.

**Patterns:**
- **Flutter:** `try/catch` around `MethodChannel` invocations, disk JSON reads (`StorageService`, `OpenCatalogService`), and `SharedPreferences` so corrupt cache files fall back to empty collections rather than crashing startup.
- **Desktop (`desktop_app/app.py`):** `load_json_file()` returns a safe `default` on decode errors; HTTP endpoints return structured JSON error payloads (`{"error": ...}`) with appropriate HTTP status codes.
- **Rust (`src/`):** Uses `anyhow::Result` / `thiserror` in `downloader.rs` and `innertube.rs`; `AudioPlayer::new()` wraps `rodio::OutputStream::try_default()` in `std::panic::catch_unwind` (`src/player.rs:25`) to survive headless or audio-less environments; `android_main` installs a panic hook writing to `chitauri_crash.log` (`src/lib.rs:12`).

## Cross-Cutting Concerns

**Logging:**
- Flutter: `debugPrint` in services (`OpenCatalogService`, `YouTubeService`) and `android.util.Log` in Kotlin (`MainActivity.kt`).
- Desktop: `print()` diagnostics to stdout for server port, JSON errors, and shortcut setup (`desktop_app/app.py`).
- Rust: `eprintln!` and file-backed `chitauri_crash.log` on Android (`src/lib.rs`).

**Validation:**
- Filename sanitization and path traversal prevention in `StorageService`, `desktop_app/app.py`, and `src/storage.rs`.
- Catalog quality validation and anachronism/placeholder purging in `scripts/sanitize_catalog.py` and `scripts/verify_catalog_quality.py`.

**Authentication:**
- None required; anonymous YouTube client emulation (`AuthenticatedYoutubeHttpClient` in `chitauri_flutter/lib/services/youtube_service.dart:50`, `InnerTubeClient` in `src/innertube.rs`, and `yt-dlp` in `desktop_app/app.py`).

---

*Architecture analysis: 2026-11-29*
