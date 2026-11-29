---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
</Architecture>
<Codebase Structure>
**Analysis Date:** 2026-11-29

## Directory Layout

```
Chitauri/
├── .agents/                    # Workspace agent rules & constraints
│   └── rules/                  # v2-architecture.md constraints
├── .github/workflows/          # CI/CD release & weekly catalog update pipelines
├── .planning/codebase/         # GSD codebase analysis documents
├── assets/                     # Shared branding icons (logo.ico, logo.png)
├── catalog/                    # Canonical sharded regional Rhythm-DNA JSON catalogs
├── chitauri_flutter/           # Primary Flutter + Android native mobile application
│   ├── android/                # Gradle build & Kotlin native services/bridges
│   ├── assets/                 # Bundled Flutter assets (logo, mix_covers, catalog)
│   └── lib/                    # Dart models, services, theme, views, widgets
├── desktop_app/                # Windows Desktop application (Python + pywebview + Web UI)
├── docs/                       # Additional documentation
├── scripts/                    # Python catalog harvesting, CRNN tagging, & sharding scripts
├── src/                        # Pure Rust reference core & eframe/egui client
│   └── ui/                     # Immediate-mode egui view modules
├── tests/                      # Rust integration tests & Python desktop tests
├── verification_assets/        # Captured UI screenshots & XML layout dumps
├── Cargo.toml                  # Rust crate manifest & Android cargo-apk metadata
├── install.bat                 # Windows batch installer wrapper
├── install.ps1                 # PowerShell installer & shortcut provisioning
└── build_apk.ps1               # Android APK build helper script
```

## Directory Purposes

**`chitauri_flutter/lib/`:**
- Purpose: Houses the Flutter mobile application source code.
- Contains: `main.dart` entry point, `models/`, `services/`, `theme/`, `views/`, `widgets/`.
- Key files: `chitauri_flutter/lib/main.dart`, `chitauri_flutter/lib/services/audio_player_service.dart`, `chitauri_flutter/lib/services/storage_service.dart`, `chitauri_flutter/lib/services/youtube_service.dart`, `chitauri_flutter/lib/services/telugu_catalog_service.dart`, `chitauri_flutter/lib/services/recommendation_ml_engine.dart`.

**`chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/`:**
- Purpose: Native Android Kotlin integration for hardware audio FX, `yt-dlp` extraction, media session notifications, and foreground download wake locks.
- Contains: Kotlin `FlutterActivity` and Android `Service` classes.
- Key files: `MainActivity.kt`, `ChitauriDownloadService.kt`, `ChitauriPlaybackService.kt`.

**`desktop_app/`:**
- Purpose: Full-featured Windows Desktop application packaged into `chitauri.exe`.
- Contains: Localhost HTTP/range-streaming server, `pywebview` host, recommendation engine, and single-page HTML/JS/Tailwind studio UI.
- Key files: `desktop_app/app.py`, `desktop_app/index.html`, `desktop_app/recommendation_engine.py`, `desktop_app/logo.ico`, `desktop_app/logo.png`.

**`src/`:**
- Purpose: Pure Rust reference core and cross-platform `eframe`/`egui` client (desktop & `android_main` NativeActivity).
- Contains: Async networking (`InnerTubeClient`, `Downloader`), `rodio` dual-queue `AudioPlayer`, `.nomedia` storage manager, and `egui` views.
- Key files: `src/main.rs`, `src/lib.rs`, `src/app.rs`, `src/player.rs`, `src/storage.rs`, `src/innertube.rs`, `src/downloader.rs`, `src/models.rs`, `src/ui/mod.rs`.

**`catalog/` (and `chitauri_flutter/assets/catalog/`):**
- Purpose: Pre-sharded regional discography and Rhythm-DNA JSON datasets.
- Contains: Language-decade shards (`{language}_{decade}.json` for `hindi`, `kannada`, `malayalam`, `tamil`, `telugu` across `1970s`–`2020s`), DNA cluster shards (`dna_cluster_*.json`), `composers.json`, and `manifest.json`.
- Key files: `catalog/manifest.json`, `catalog/composers.json`, `catalog/dna_cluster_upbeat_groove.json`.

**`scripts/`:**
- Purpose: Offline and CI-driven data engineering pipeline for harvesting, sanitizing, CRNN-tagging, and sharding catalogs.
- Contains: Python scrapers, quality auditors, and unit verification scripts.
- Key files: `scripts/build_regional_dna_catalog.py`, `scripts/deep_music_tagger.py`, `scripts/sanitize_catalog.py`, `scripts/shard_catalog_engine.py`, `scripts/update_manifest.py`, `scripts/verify_catalog_quality.py`.

**`tests/`:**
- Purpose: Automated integration and unit tests for Rust core and Python desktop server.
- Contains: Rust state-machine/storage tests and Python desktop API tests.
- Key files: `tests/player_state_test.rs`, `tests/storage_isolation_test.rs`, `tests/test_desktop_app.py`.

## Key File Locations

**Entry Points:**
- `chitauri_flutter/lib/main.dart`: Flutter mobile app entry (`main()`, `ChitauriApp`, `MainScreen`).
- `desktop_app/app.py`: Windows desktop server & `pywebview` entry (`main()`).
- `src/main.rs`: Rust desktop `eframe` entry (`main()`).
- `src/lib.rs`: Rust Android NativeActivity entry (`android_main()`).

**Configuration:**
- `chitauri_flutter/pubspec.yaml`: Flutter SDK version, Dart dependencies, and asset declarations.
- `Cargo.toml`: Rust dependencies and `cargo-apk` Android metadata/permissions.
- `.github/workflows/update_catalog.yml`: Weekly automated catalog rebuild and commit workflow.
- `.github/workflows/release.yml`: Release build workflow.
- `.agents/rules/v2-architecture.md`: Architectural constraints (zero asset bloat, legacy `.so` packaging, color tokens, duration guardrails).

**Core Logic:**
- `chitauri_flutter/lib/services/audio_player_service.dart`: Mobile dual-queue player & native media session sync.
- `chitauri_flutter/lib/services/recommendation_ml_engine.dart`: Mobile 6D `AudioFeatureVector` KNN & Random Forest engine.
- `desktop_app/recommendation_engine.py`: Desktop 1:1 parity `DesktopRecommendationEngine`.
- `src/player.rs`: Rust `rodio` dual-queue `AudioPlayer`.
- `src/storage.rs` / `chitauri_flutter/lib/services/storage_service.dart`: `.nomedia` media isolation and `tracks_catalog.json` persistence.

**Testing:**
- `tests/player_state_test.rs`: Dual-queue shuffle and repeat state machine tests.
- `tests/storage_isolation_test.rs`: `.nomedia` sentinel and path sanitization tests.
- `tests/test_desktop_app.py`: Desktop HTTP API and server tests.
- `scripts/test_*.py`: Targeted Python pipeline verification scripts.

## Naming Conventions

**Files:**
- **Dart (`chitauri_flutter/lib/`):** `snake_case.dart` matching primary class or view (`audio_player_service.dart`, `vinyl_player_sheet.dart`, `telugu_song.dart`).
- **Kotlin (`chitauri_flutter/android/`):** `PascalCase.kt` matching class name (`MainActivity.kt`, `ChitauriDownloadService.kt`).
- **Python (`desktop_app/`, `scripts/`, `tests/`):** `snake_case.py` (`recommendation_engine.py`, `test_desktop_app.py`).
- **Rust (`src/`, `tests/`):** `snake_case.rs` (`player.rs`, `library_view.rs`, `player_state_test.rs`).
- **Catalog Shards (`catalog/`):** `{language}_{decade}.json` (e.g., `telugu_1990s.json`) and `dna_cluster_{mood}.json` (e.g., `dna_cluster_pathos.json`).

**Directories:**
- **Dart/Rust/Python:** `snake_case` (`chitauri_flutter`, `desktop_app`, `mix_covers`, `verification_assets`).
- **Java/Kotlin Package:** Reverse-DNS `com/chitauri/audio`.

## Where to Add New Code

**New Mobile Screen or Modal (Flutter):**
- View implementation: `chitauri_flutter/lib/views/<feature>_view.dart`
- Reusable UI component: `chitauri_flutter/lib/widgets/<component>.dart`
- Theme tokens: `chitauri_flutter/lib/theme/pulse_theme.dart` (adhere to `#0B0B0E`, `#16161A`, `#4ADE80` tokens)

**New Mobile Background Service or Native Capability:**
- Dart service singleton: `chitauri_flutter/lib/services/<name>_service.dart`
- Android native handler: `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt` or a dedicated `Service` class in the same package.

**New Desktop API Endpoint or UI Panel:**
- REST route handler: `ChitauriDesktopServer.do_GET` / `do_POST` in `desktop_app/app.py`
- Desktop UI & JS state: `desktop_app/index.html`
- Recommendation/ML parity logic: `desktop_app/recommendation_engine.py`

**New Rust Core Module or View:**
- Core domain/engine module: `src/<module>.rs` (export in `src/lib.rs` and `src/main.rs`)
- Immediate-mode UI panel: `src/ui/<panel>_view.rs` (register in `src/ui/mod.rs`)
- Integration tests: `tests/<feature>_test.rs`

**New Catalog Script or Language Shard:**
- Ingestion/processing script: `scripts/<action>.py`
- Output shards: `catalog/<language>_<decade>.json` (regenerate `catalog/manifest.json` via `scripts/update_manifest.py`)

## Special Directories

**`target/`, `build/`, `dist/`, `app_venv/`, `.dart_tool/`:**
- Purpose: Build artifacts, compiled Rust binaries, PyInstaller output, Python virtual environment, and Flutter build caches.
- Generated: Yes
- Committed: No (ignored via `.gitignore`)

**`verification_assets/`:**
- Purpose: Screenshot captures (`*.png`) and Android UI hierarchy XML dumps (`*_dump.xml`) used during visual and ARTEMIS verification.
- Generated: Yes (by test/verification runs)
- Committed: Yes (tracked in repo for auditability)

**`~/Music/ChitauriMusic/` and `~/.chitauri/` (Runtime User Directories):**
- Purpose: Local isolated audio downloads (`.nomedia`), cached cover art (`.covers/`), `tracks_catalog.json`, `playlists.json`, `preferences.json`, and `webview_cache/`.
- Generated: Yes (at runtime)
- Committed: No (outside repository)

---

*Structure analysis: 2026-11-29*
