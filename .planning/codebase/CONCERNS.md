---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
# Codebase Concerns

**Analysis Date:** 2026-11-29

## Tech Debt

**Monolithic UI & Service Files:**
- Issue: Core UI views and services combine presentation, state management, network I/O, and platform bindings in single oversized files.
- Files: `desktop_app/index.html` (1,914+ lines), `desktop_app/app.py` (1,197 lines), `chitauri_flutter/lib/views/library_view.dart` (1,635 lines), `chitauri_flutter/lib/views/telugu_recommendations_view.dart` (1,540 lines), `chitauri_flutter/lib/services/youtube_service.dart` (1,293 lines), `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt` (826 lines)
- Impact: High cognitive load, merge conflicts, and difficulty isolating regressions when modifying playback, downloads, or catalog UI.
- Fix approach: Split `desktop_app/index.html` into modular JS/CSS assets served locally; decompose `youtube_service.dart` into separate cookie/InnerTube/download-queue/native-bridge services; extract `MainActivity.kt` method-channel handlers into dedicated Kotlin controller classes.

**Duplicated Catalog Assets Across Targets:**
- Issue: Identical regional and DNA cluster JSON shards (~35+ files) are duplicated in both `catalog/` and `chitauri_flutter/assets/catalog/`.
- Files: `catalog/`, `chitauri_flutter/assets/catalog/`
- Impact: Catalog updates or sanitation scripts must sync two directories; drift between desktop and mobile catalogs is easy to introduce.
- Fix approach: Maintain a single canonical `catalog/` source and copy/link into `chitauri_flutter/assets/catalog/` during build/packaging scripts.

**Triplicated Business Logic Across Three Stacks:**
- Issue: Queue/shuffle/repeat, `.nomedia` storage isolation, InnerTube resolution, and recommendation scoring are implemented separately in Python (`desktop_app/`), Dart (`chitauri_flutter/lib/`), and Rust (`src/`).
- Files: `desktop_app/recommendation_engine.py`, `chitauri_flutter/lib/services/taste_profiler.dart`, `chitauri_flutter/lib/services/recommendation_ml_engine.dart`, `src/player.rs`, `src/storage.rs`
- Impact: Behavioral drift and 3x maintenance cost for bug fixes or ranking changes.
- Fix approach: Either compile the Rust core (`src/lib.rs`) as a shared FFI library (`flutter_rust_bridge` / `ctypes`) or designate `src/` strictly as an archived reference spec.

**Repository & `.gitignore` Hygiene:**
- Issue: Build outputs, virtual environments, and verification artifacts are left in the workspace root (`chitauri.exe`, `app_venv/`, `verification_assets/`), while `.gitignore` only ignores `venv/`/`.venv/`/`env/` and not `app_venv/`.
- Files: `.gitignore`, `chitauri.exe`, `app_venv/`, `verification_assets/`
- Impact: Risk of committing large binaries/virtualenvs or shipping stale executables.
- Fix approach: Add `app_venv/`, `chitauri.exe`, and `verification_assets/` to `.gitignore` and manage release binaries via GitHub Releases/CI artifacts.

**Heuristic Tune-DNA vs. CRNN Parity:**
- Issue: `AGENTS.md` mandates `kristijanbartol/Deep-Music-Tagger` CRNN Mel-spectrogram classification, but runtime desktop recommendations fall back to keyword heuristics (`infer_tune_dna`) and bucketed feature approximations (`song_feature_vector`) when acoustic fields are absent.
- Files: `desktop_app/recommendation_engine.py` (lines 54-140), `scripts/deep_music_tagger.py`
- Impact: Tracks without pre-tagged `bpm`/`energyLevel` receive coarse mood/tempo estimates.
- Fix approach: Ensure all catalog shards are pre-scored by `scripts/deep_music_tagger.py` at ingestion time and validate required acoustic fields in `scripts/audit_all_catalogs.py`.

## Known Bugs

**Hardcoded Fallback Dummy Tracks in Rust Core (Violates Pure Raw Data Invariant):**
- Issue: `InnerTubeClient::get_fallback_results` returns synthetic placeholder tracks (`"lofi-girl-beats-radio"`, `"hans-zimmer-interstellar"`, `"rust-programming-soundtrack"`) with Unsplash image URLs and fabricated view counts, and `ChitauriApp` seeds initial search results with it.
- Files: `src/innertube.rs` (lines 159-210), `src/app.rs` (line 48)
- Trigger: Launching the Rust UI (`src/app.rs`) or invoking `get_fallback_results`.
- Workaround: None in the Rust binary; violates the `AGENTS.md` zero-placeholder mandate and populates unplayable synthetic `video_id` values.

**Deprecated `datetime.utcnow()` Usage:**
- Symptoms: Emits `DeprecationWarning` on Python 3.12+ when persisting taste profiles.
- Files: `desktop_app/recommendation_engine.py` (line 282)
- Trigger: Any song interaction or taste profile reset that calls `_persist_taste_profile()`.
- Workaround: Replace with `datetime.now(timezone.utc).isoformat()`.

**Global Audio Session `0` Effect Attachment on Android:**
- Symptoms: `Equalizer`, `BassBoost`, and `Virtualizer` attach to audio session `0` (global output mix) in `MainActivity.kt`, which is restricted or non-functional on newer Android versions and affects system-wide audio rather than only Chitauri's player session.
- Files: `chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/MainActivity.kt` (lines 70, 75-116)
- Trigger: Enabling EQ, Bass Boost, or Virtualizer on Android 9+ / 12+ devices.
- Workaround: Pass the active `AudioPlayer` audio session ID from Flutter to Kotlin instead of binding to session `0`.

## Security Considerations

**Unauthenticated Local HTTP Server with Wildcard CORS:**
- Risk: `ChitauriDesktopServer` sets `Access-Control-Allow-Origin: *` on every response (`desktop_app/app.py:635`). Any malicious website open in a browser on the same machine can scan localhost ports and issue state-mutating `POST` requests (`/api/delete_batch`, `/api/open_folder`, `/api/install_shortcuts`, `/api/download`, `/api/save_screenshot`).
- Files: `desktop_app/app.py` (lines 633-642, 777-995)
- Current mitigation: Binds to `127.0.0.1` on an ephemeral port.
- Recommendations: Restrict `Access-Control-Allow-Origin` to the exact `http://127.0.0.1:<port>` origin, require a per-launch random bearer/CSRF token header on all `/api/*` `POST` endpoints, and remove `/api/save_screenshot` in production builds.

**Unvalidated Arbitrary File Write via `/api/save_screenshot`:**
- Risk: `POST /api/save_screenshot` decodes base64 payloads and writes directly to `Path(__file__).resolve().parent.parent / name` without size limits or extension allowlisting.
- Files: `desktop_app/app.py` (lines 980-992)
- Current mitigation: Uses `Path(...).name` to strip directory separators.
- Recommendations: Remove this debug endpoint or gate it behind an explicit dev flag and `.png` allowlist + max payload cap.

**Unbounded `Content-Length` Read in `do_POST`:**
- Risk: `int(self.headers.get("Content-Length", 0))` reads arbitrary request body sizes into memory without bounds checking or `ValueError` handling.
- Files: `desktop_app/app.py` (lines 780-781)
- Current mitigation: None.
- Recommendations: Enforce a strict max payload size (e.g., 1 MB) and return HTTP 413 / 400 on invalid or oversized `Content-Length`.

**Hardcoded Keystore Credentials & `debuggable = true` in `Cargo.toml`:**
- Risk: `[package.metadata.android.signing.release]` stores plaintext `keystore_password = "password123"` and `key_password = "password123"`, and `[package.metadata.android.application]` sets `debuggable = true`.
- Files: `Cargo.toml` (lines 24, 53-57)
- Current mitigation: `*.keystore` and `key.properties` are gitignored, and Flutter Android builds use `chitauri_flutter/android/app/build.gradle`.
- Recommendations: Remove hardcoded passwords and `debuggable = true` from `Cargo.toml`; read signing secrets from environment variables.

**Global Cleartext HTTP Allowed on Android:**
- Risk: `android:usesCleartextTraffic="true"` permits unencrypted HTTP requests anywhere in the Android app.
- Files: `chitauri_flutter/android/app/src/main/AndroidManifest.xml` (line 16)
- Current mitigation: None.
- Recommendations: Set `usesCleartextTraffic="false"` and use a `network_security_config.xml` scoped strictly to `127.0.0.1`/`localhost` if local HTTP is needed.

**Release Build Silently Falls Back to Debug Signing & Disables Minification:**
- Risk: If `key.properties` is absent, `release` build type signs with `signingConfigs.debug`, and `minifyEnabled false` / `shrinkResources false` ships unobfuscated bytecode and unused resources.
- Files: `chitauri_flutter/android/app/build.gradle` (lines 56-63)
- Current mitigation: None.
- Recommendations: Fail release builds when `key.properties` is missing and enable R8 (`minifyEnabled true`, `shrinkResources true`) with ProGuard rules.

## Performance Bottlenecks

**Synchronous Full-Catalog Load at Desktop Startup:**
- Problem: `DesktopRecommendationEngine._load_catalog()` synchronously reads, parses, normalizes, and computes 6D feature vectors for all 30 regional shard JSON files (`5 languages x 6 decades`) in `__init__` before the HTTP server and WebView launch.
- Files: `desktop_app/recommendation_engine.py` (lines 240, 353-380)
- Cause: Eager single-threaded JSON parsing and normalization at import/startup time.
- Improvement path: Lazy-load shards by user `preferredLanguages` first, or cache a pre-normalized SQLite/pickle index in `STATE_DIR` invalidated by `manifest.json` hash.

**Concurrent JSON File Read/Write Races in Desktop Server:**
- Problem: `ThreadingHTTPServer` handles concurrent requests and spawns background download threads, yet `PLAYLISTS_FILE`, `PREFS_FILE`, and `CATALOG_FILE` are read and written without a shared `threading.Lock` or atomic temp-file rename.
- Files: `desktop_app/app.py` (lines 61-91, 845, 881-949)
- Cause: Only `ACTIVE_DOWNLOADS` is guarded by `DOWNLOAD_LOCK`; JSON persistence uses direct `write_text()`.
- Improvement path: Guard state file reads/writes with dedicated locks and write atomically via temporary file + `os.replace()`.

**Uncached `YoutubeExplode` / `http.Client` Instantiation:**
- Problem: `YouTubeService.getAuthenticatedYt()` allocates a fresh `AuthenticatedYoutubeHttpClient(null, cookies)` and `YoutubeExplode` instance per call, risking leaked sockets if callers exit early without `.close()`.
- Files: `chitauri_flutter/lib/services/youtube_service.dart` (lines 126-130)
- Cause: Per-request client creation instead of a shared or `try/finally`-managed client lifecycle.
- Improvement path: Reuse a singleton `http.Client` or wrap every `YoutubeExplode` usage in `try { ... } finally { yt.close(); }`.

## Fragile Areas

**YouTube InnerTube & Scraper Coupling:**
- Files: `chitauri_flutter/lib/services/youtube_service.dart` (lines 51-52, 141-150), `src/innertube.rs` (lines 35, 72), `desktop_app/app.py`
- Why fragile: Hardcodes YouTube InnerTube `clientVersion` (`"2.20240101.00.00"` in Dart, `"19.09.37"` in Rust), mobile `User-Agent` strings, and `youtube_explode_dart: ^2.2.0`. YouTube frequently rotates InnerTube client versions and player JS signatures, breaking search/stream extraction without warning.
- Safe modification: Isolate InnerTube client metadata into a single config/constant per target and test live resolution against multiple video IDs before release.
- Test coverage: Zero automated integration tests for live InnerTube or `yt-dlp` resolution.

**Silent Exception Swallowing:**
- Files: `desktop_app/app.py` (lines 66, 156, 177, 351, 542, 552, 596, 784, 964), `chitauri_flutter/lib/services/youtube_service.dart` (lines 96, 121, and multiple `catch (_) {}` blocks)
- Why fragile: Broad `except Exception:` and `catch (_) {}` blocks mask corrupt JSON, permission errors, and network failures, making runtime bugs hard to diagnose.
- Safe modification: Narrow exception types and log structured warnings to stderr or an in-app diagnostic buffer.
- Test coverage: Untested error/corrupt-file recovery paths.

**Rust `Mutex::lock().unwrap()` on Shared Player State:**
- Files: `src/app.rs` (lines 117, 123, 189, 208, 217), `src/ui/player_view.rs` (lines 14, 141)
- Why fragile: Calling `.unwrap()` on `Mutex::lock()` panics the entire UI if any background thread panics while holding `AudioPlayer`.
- Safe modification: Handle `PoisonError` via `.unwrap_or_else(|e| e.into_inner())` or propagate errors cleanly.
- Test coverage: Covered only for happy-path single-threaded tests in `tests/player_state_test.rs`.

## Scaling Limits

**In-Memory Catalog & Linear Scans:**
- Current capacity: ~30 regional JSON shards loaded into Python lists/dicts (`REC_ENGINE.all_songs`) and Dart in-memory lists.
- Limit: Adding more languages, decades, or >50k tracks will linearly increase startup latency, RAM footprint, and `random_forest_shuffle` / `find_similar_knn` scan times.
- Scaling path: Migrate catalog storage and KNN/filtering queries to indexed SQLite (FTS5 + precomputed feature columns) on both desktop and mobile.

## Dependencies at Risk

**External Runtime CDNs in Desktop Offline UI:**
- Package/Resource: Tailwind Play CDN (`https://cdn.tailwindcss.com`), Google Fonts (`fonts.googleapis.com`), Material Symbols (`desktop_app/index.html:8-12`).
- Risk: When the desktop app runs offline (its primary offline-player use case) or if Tailwind CDN changes/deprecates v3 Play CDN, all styling and icon fonts fail to render.
- Impact: Broken layout and missing icons in `desktop_app/index.html`.
- Migration plan: Compile Tailwind CSS at build time into a local `styles.css` and bundle WOFF2 icon/UI fonts locally inside `desktop_app/`.

**YouTube Extraction Libraries (`youtube_explode_dart` & `youtubedl-android`):**
- Package: `youtube_explode_dart: ^2.2.0` (`chitauri_flutter/pubspec.yaml:14`), `io.github.junkfood02.youtubedl-android:library:0.18.1` (`chitauri_flutter/android/app/build.gradle:70`).
- Risk: Upstream YouTube anti-bot/signature changes regularly break pinned versions.
- Impact: Search, live streaming, and offline audio downloads fail on mobile until packages are bumped.
- Migration plan: Keep `youtubedl-android` / `yt-dlp` updateable and maintain clean fallback boundaries between InnerTube, `youtube_explode_dart`, and `yt-dlp`.

## Missing Critical Features

**No Automated CI/CD Pipeline:**
- Problem: `.github/` contains no CI workflow running `cargo test`, `flutter test`, `flutter analyze`, or Python checks on pull requests.
- Blocks: Automated regression detection across the three platform targets before releases.

**No Offline Bundle of Desktop Frontend Assets:**
- Problem: `desktop_app/index.html` relies on external CDNs for CSS and fonts, lacking a true zero-network UI experience.
- Blocks: Full offline parity for the Windows desktop application.

## Test Coverage Gaps

**Zero Automated Tests for Windows Desktop App (`desktop_app/`):**
- What's not tested: `ChitauriDesktopServer` HTTP endpoints, HTTP 206 Range streaming, path traversal guards, `.nomedia` isolation, playlist/preference persistence, and `DesktopRecommendationEngine` scoring/KNN/Random Forest logic.
- Files: `desktop_app/app.py`, `desktop_app/recommendation_engine.py`, `desktop_app/index.html`
- Risk: High — regressions in server routes, range streaming, or recommendation queries go undetected.
- Priority: High

**Minimal Flutter UI & Service Test Coverage:**
- What's not tested: `YouTubeService`, `StorageService`, `AudioPlayerService`, `AudioFxService`, `MainActivity.kt` platform channels, and all main views (`library_view.dart`, `youtube_search_view.dart`, `vinyl_player_sheet.dart`); `chitauri_flutter/test/widget_test.dart` only asserts `expect(const ChitauriApp(), isNotNull)`.
- Files: `chitauri_flutter/test/widget_test.dart`, `chitauri_flutter/lib/services/`, `chitauri_flutter/lib/views/`
- Risk: High — playback state, download foreground service, and UI regressions are only caught via manual device verification.
- Priority: High

**Rust Core Coverage Limited to Two Integration Files:**
- What's not tested: `src/innertube.rs` JSON parsing, `src/downloader.rs`, and `src/ui/` egui views.
- Files: `tests/player_state_test.rs`, `tests/storage_isolation_test.rs`, `src/innertube.rs`, `src/downloader.rs`
- Risk: Medium — InnerTube response schema changes are not caught by unit tests.
- Priority: Medium

---

*Concerns audit: 2026-11-29*
