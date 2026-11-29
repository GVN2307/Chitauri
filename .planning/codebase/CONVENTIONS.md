---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
# Coding Conventions

**Analysis Date:** 2026-11-29

## Naming Patterns

**Files:**
- **Dart / Flutter:** `snake_case.dart` across models, services, views, widgets, and theme (`chitauri_flutter/lib/models/telugu_song.dart`, `chitauri_flutter/lib/services/audio_player_service.dart`, `chitauri_flutter/lib/views/youtube_search_view.dart`, `chitauri_flutter/lib/widgets/vinyl_player_sheet.dart`).
- **Android Kotlin:** `PascalCase.kt` matching the primary class (`chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt`, `ChitauriDownloadService.kt`, `ChitauriPlaybackService.kt`).
- **Python:** `snake_case.py` for modules and scripts (`desktop_app/app.py`, `desktop_app/recommendation_engine.py`, `scripts/build_regional_dna_catalog.py`).
- **Rust:** `snake_case.rs` for modules and `*_test.rs` for integration tests (`src/player.rs`, `src/storage.rs`, `src/ui/library_view.rs`, `tests/player_state_test.rs`).

**Functions & Methods:**
- **Dart / Kotlin:** `camelCase` for public functions/methods and `_camelCase` for library/class-private helpers (`computeSongScore()`, `_performSearch()`, `initMediaSession()`).
- **Python:** `snake_case` for functions/methods and `_leading_underscore` for internal helpers (`load_json_file()`, `normalize_text_key()`, `infer_tune_dna()`).
- **Rust:** `snake_case` for functions and methods (`ensure_nomedia_sentinel()`, `sanitize_filename()`, `toggle_shuffle()`).

**Variables & Constants:**
- **Dart:** `camelCase` for locals/fields, `_camelCase` for private fields (`_playbackQueue`, `_isLoading`); `static const` `camelCase` in theme/service classes (`PulseColors.primaryMint`, `TeluguCatalogService.regionalLanguages`).
- **Kotlin:** `camelCase` for mutable state (`isYtDlpInitialized`), `UPPER_SNAKE_CASE` for channel and notification constants (`CHANNEL_FX`, `NOTIFICATION_CHANNEL_ID`, `NOTIFICATION_ID`).
- **Python:** `snake_case` for locals/parameters; `UPPER_SNAKE_CASE` for module-level paths, regexes, and configuration constants (`MUSIC_DIR`, `NOMEDIA_SENTINEL`, `DEFAULT_PREFS`, `REGIONAL_LANGUAGES`, `_NOISE_TITLE_RE`).
- **Rust:** `snake_case` for locals/fields; `UPPER_SNAKE_CASE` for `pub const` and `static` items (`APP_FOLDER_NAME`, `NOMEDIA_FILENAME`, `CUSTOM_STORAGE_BASE`).

**Types:**
- **Dart / Kotlin / Python:** `PascalCase` for classes and enums (`AudioPlayerService`, `TeluguSong`, `YouTubeSearchView`, `DesktopRecommendationEngine`, `ChitauriDesktopServer`). Note that Dart enums use `lowerCamelCase` values (`RepeatMode.off`, `DownloadStatus.queued`).
- **Rust:** `PascalCase` for structs and enums (`AudioPlayer`, `Track`, `DownloadStatus`, `RepeatMode`, `AppEvent`).

## Code Style

**Formatting:**
- **Dart / Flutter:** Standard `dart format` 2-space indentation, trailing commas on multi-line widget/constructor parameter lists (`chitauri_flutter/lib/views/youtube_search_view.dart`), and `const` constructors wherever possible (`const TeluguSong(...)`, `const ChitauriApp()`).
- **Python:** PEP 8 4-space indentation with `from __future__ import annotations` and Python 3.11+ union type hints (`Path | None`, `list[Path]`, `dict[str, str]`) in `desktop_app/app.py` and `desktop_app/recommendation_engine.py`.
- **Rust:** Standard `rustfmt` 4-space indentation, edition 2021 (`Cargo.toml`).

**Linting:**
- **Dart / Flutter:** Configured in `chitauri_flutter/analysis_options.yaml` using `include: package:flutter_lints/flutter.yaml` (`flutter_lints: ^4.0.0`). Run `flutter analyze` inside `chitauri_flutter/` and keep 0 issues.
- **Python / Rust:** No `.eslintrc`, `ruff.toml`, `pyproject.toml`, or `clippy.toml` config files are present; Python relies on stdlib/PEP 8 conventions and Rust relies on `rustc` warnings + explicit `#[allow(dead_code)]` annotations where needed (`src/models.rs`, `src/storage.rs`).

**UI & Domain Invariants:**
- **Strict Dark Palette:** Enforce the 5 core color tokens defined in `.agents/rules/v2-architecture.md` and `chitauri_flutter/lib/theme/pulse_theme.dart`: `#0B0B0E` (`PulseColors.background`), `#16161A` (`PulseColors.cardSurface`), `#4ADE80` (`PulseColors.primaryMint`), `#FFFFFF` (`PulseColors.textWhite`), and `#A1A1AA` (`PulseColors.textMuted`).
- **Zero Placeholders / Pure Raw Data:** Never introduce synthetic placeholder titles, dummy metadata, or hardcoded fallback tracks (`AGENTS.md`). Purge catalog entries failing schema or junk-title validation at ingestion (`scripts/test_cleaning_pipeline.py`).
- **Zero Asset Bloat:** Never bundle large JSON catalogs or audio files in `assets/` or `res/raw/`; keep only small fallback seeds (max 30 items) locally and fetch full shards over HTTPS (`.agents/rules/v2-architecture.md`).

## Import Organization

**Order:**
1. **Dart (`chitauri_flutter/lib/`):** `dart:*` core libraries (`dart:async`, `dart:convert`, `dart:io`) → `package:flutter/*` and third-party packages (`package:http/http.dart as http`, `package:path_provider/path_provider.dart`) → relative `../models/*`, `../services/*`, `../theme/*` (`chitauri_flutter/lib/services/storage_service.dart`).
2. **Python (`desktop_app/`):** `from __future__ import annotations` → stdlib (`os`, `sys`, `json`, `pathlib`, `urllib.*`, `http.server`) → third-party (`webview`, optional `yt_dlp`) → local package with fallback import for standalone vs package execution (`try: from desktop_app.recommendation_engine import ... except ImportError: from recommendation_engine import ...` in `desktop_app/app.py`).
3. **Rust (`src/`):** `std::*` → external crates (`tokio`, `serde`, `rodio`, `rand`) → `crate::*` (`use crate::models::{RepeatMode, Track};`).

**Path Aliases:**
- Not used. Dart uses relative `../` imports across `lib/` subpackages (`models/`, `services/`, `views/`, `widgets/`, `theme/`) and `package:chitauri_flutter/...` in `chitauri_flutter/test/`.

## Error Handling

**Patterns:**
- **Dart Async & UI Safety:** Guard `setState` calls after `await` with `if (mounted)` (`chitauri_flutter/lib/views/youtube_search_view.dart`) or `if (!context.mounted) return;`. Wrap non-critical platform/storage probes in `try { ... } catch (_) {}` with safe fallbacks (`StorageService.getMusicDir()`).
- **Python Local Server & File I/O:** Catch `Exception` on JSON/file reads and return explicit defaults (`load_json_file(path, default)` in `desktop_app/app.py`). Validate all `/stream/` file paths with `.resolve()` + `.is_relative_to(MUSIC_DIR.resolve())` and return HTTP `403` on traversal attempts.
- **Rust:** Use `io::Result<T>` / `Result<T, String>` (`ensure_nomedia_sentinel` in `src/storage.rs`, `AppEvent::SearchCompleted` in `src/models.rs`), and wrap audio device initialization (`OutputStream::try_default`, `Sink::try_new`) in `std::panic::catch_unwind` so headless/CI environments without audio hardware degrade gracefully (`src/player.rs`).

## Logging

**Framework:** Standard platform outputs (no external logging or analytics SDKs, per zero-backend/zero-telemetry invariant).

**Patterns:**
- **Python:** `print(f"...")` with contextual prefixes (`Warning: Could not create .nomedia: {e}`, `JSON save error ({path}): {exc}`).
- **Rust:** `eprintln!("[CHITAURI PANIC] {info}")` and crash log append to app-private files in `src/lib.rs` (`android_main`).
- **Kotlin:** `android.util.Log` (`MainActivity.kt`).
- **Dart:** Avoid `print` in production widgets (governed by `flutter_lints`); surface user-facing errors in UI state rather than telemetry.

## Comments

**When to Comment:**
- Use section banners (`# 1. Directories and Storage Isolation` in `desktop_app/app.py`, `// SUITE 1: Tune-DNA & v3 Scoring Math Test` in `chitauri_flutter/test/tune_dna_recommendations_test.dart`) to organize long files.
- Comment architectural invariants and non-obvious why-decisions (e.g., `// Critical Invariant: Current playing track MUST remain active and be pinned at index 0` in `tests/player_state_test.rs`).

**Docstrings / Doc Comments:**
- **Rust:** Use `///` doc comments on public storage and API functions (`/// Resolves the dedicated application audio directory and guarantees the .nomedia sentinel.` in `src/storage.rs`).
- **Python:** Use module-level `"""..."""` docstrings explaining algorithmic parity and architecture (`desktop_app/recommendation_engine.py`).

## Function Design

**Size:** Keep pure helpers small and focused (`normalize_text_key`, `infer_tune_dna`, `sanitize_filename`); split complex server handlers and UI screens into dedicated helper methods.

**Parameters:**
- **Dart:** Prefer `required` named parameters for widget and model constructors (`const TeluguSong({required this.id, ...})`, `const YouTubeSearchView({super.key, required this.onStartDownload, ...})`).
- **Python:** Use explicit type annotations on helper signatures (`def save_json_file(path: Path, data) -> None:`).

**Return Values:**
- **Dart:** Return `Future<T>` for async I/O and `Stream<T>` for reactive player state (`isPlayingStream`, `currentTrackStream` in `AudioPlayerService`).
- **Rust:** Return `Option<&Track>` for lookups, `io::Result<bool>` for idempotent file operations, and `Arc<Mutex<Self>>` for shared player state (`AudioPlayer::new()`).

## Module Design

**Exports:**
- **Dart Singletons:** Services expose `static final ClassName instance = ClassName._internal();` with a private constructor (`StorageService.instance`, `AudioPlayerService.instance`, `TasteProfiler.instance`, `RecommendationMlEngine.instance`).
- **Rust Crate Root:** `src/lib.rs` declares all public submodules (`app`, `downloader`, `innertube`, `models`, `player`, `storage`, `ui`) for use by both the binary/Android target and `tests/*.rs`.

**Barrel Files:**
- Not used in Dart or Python; imports reference concrete files directly. `src/ui/mod.rs` acts as the standard Rust module index for UI views.

---

*Convention analysis: 2026-11-29*
