---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
</System Prompt>
<Technology Stack>
**Analysis Date:** 2026-11-29

## Languages

**Primary:**
- **Python 3.14.5** (local `app_venv/`) / **Python 3.11** (CI target in `.github/workflows/release.yml` and `.github/workflows/update_catalog.yml`) — Windows desktop application (`desktop_app/app.py`, `desktop_app/recommendation_engine.py`) and offline catalog harvesting/sanitization scripts (`scripts/*.py`).
- **Dart ^3.5.3** (`chitauri_flutter/pubspec.yaml`) — Cross-platform mobile UI, audio orchestration, taste profiling, and YouTube/catalog services (`chitauri_flutter/lib/`).
- **Kotlin** (JVM target 17 in `chitauri_flutter/android/app/build.gradle`) — Native Android platform channels, hardware audio FX, `MediaSessionCompat`, and foreground services (`chitauri_flutter/android/app/src/main/kotlin/com/chitauri/audio/`).
- **Rust (Edition 2021)** (`Cargo.toml`) — Pure Rust reference core, InnerTube client, dual-queue/repeat state machine, and `.nomedia` storage isolation (`src/`).

**Secondary:**
- **HTML5 / CSS3 / Vanilla JavaScript** — Single-page widescreen desktop UI rendered inside PyWebView (`desktop_app/index.html`) using Web Audio API (`AudioContext`, `AnalyserNode`, 36-band frequency visualizer).
- **PowerShell / Batch** — Windows desktop installer (`install.ps1`, `install.bat`) and Android split-APK build script (`build_apk.ps1`).
- **Groovy (Gradle)** — Android build configuration (`chitauri_flutter/android/build.gradle`, `chitauri_flutter/android/app/build.gradle`).

## Runtime

**Environment:**
- **Windows Desktop:** Python 3.14.5 (`app_venv/`) packaged into a standalone 20.6 MB single-file executable (`chitauri.exe`) via PyInstaller; hosts an embedded `ThreadingHTTPServer` on `127.0.0.1` serving `desktop_app/index.html` inside a `pywebview` 1260x820 window.
- **Android Mobile:** Flutter Engine (Embedding v2) on Android (`minSdk = 24`, `targetSdk = 35`, `compileSdk = 35` in `chitauri_flutter/android/app/build.gradle`); Java 17 (Temurin in CI, Eclipse Adoptium 17 locally in `chitauri_flutter/android/gradle.properties`).
- **Rust Reference Core:** Native binary / `rlib` crate (`Cargo.toml`) targeting desktop and Android (`aarch64-linux-android`, `x86_64-linux-android`) with 16 KB page-size alignment (`-Wl,-z,max-page-size=16384` in `.cargo/config.toml`).

**Package Manager:**
- **pip 26.1.1** (`app_venv/`) — Python dependencies (no `requirements.txt` or `pyproject.toml`; CI installs packages inline in `.github/workflows/release.yml`).
- **Pub (Flutter SDK)** (`chitauri_flutter/pubspec.yaml`) — Lockfile: `chitauri_flutter/pubspec.lock` present.
- **Cargo** (`Cargo.toml`) — Lockfile: `Cargo.lock` present.
- **Gradle 8.3** (`chitauri_flutter/android/gradle/wrapper/gradle-wrapper.properties`).

## Frameworks

**Core:**
- **Flutter** (`chitauri_flutter/pubspec.yaml`) — Android mobile UI (`Material Design`), state/service singletons, and WebView integration.
- **PyWebView 6.2.1** (`desktop_app/app.py`) — Native Windows desktop webview wrapper (`pythonnet 3.2.1`, `clr_loader 0.3.1`, `bottle 0.13.4`).
- **eframe 0.30 / egui_extras 0.30** (`Cargo.toml`) — Immediate-mode GUI framework in the Rust reference core (`src/app.rs`, `src/ui/`).
- **Tokio 1.43** (`Cargo.toml`) — Async runtime (`features = ["full"]`) for the Rust core.
- **Tailwind CSS (CDN)** (`desktop_app/index.html`) — Utility styling for the desktop webview UI.

**Testing:**
- **flutter_test** (`chitauri_flutter/pubspec.yaml`) — Flutter widget/unit test runner (`flutter test` in `.github/workflows/release.yml`).
- **cargo test** (`Cargo.toml`, `tests/`) — Rust unit and integration test suites (`tests/`).
- **Python test scripts** (`scripts/test_*.py`) — Ad-hoc verification scripts for catalog cleaning, SPARQL, Wikipedia, iTunes, and NaaSongs matching.

**Build/Dev:**
- **PyInstaller 6.22.3** (`app_venv/`, `.github/workflows/release.yml`) — Compiles `desktop_app/app.py` with bundled `desktop_app/index.html`, `desktop_app/recommendation_engine.py`, `catalog/`, and `chitauri_flutter/assets/mix_covers/` into `dist/chitauri.exe`.
- **Android Gradle Plugin + Kotlin Gradle Plugin** (`chitauri_flutter/android/app/build.gradle`) — Builds split-per-ABI release APKs (`arm64-v8a`, `armeabi-v7a`, `x86_64`) via `build_apk.ps1`.
- **flutter_lints ^4.0.0** (`chitauri_flutter/pubspec.yaml`) — Dart static analysis rules.

## Key Dependencies

**Critical:**
- **yt-dlp 2026.10.21** (Python, `desktop_app/app.py`) — Desktop YouTube search, stream URL resolution, and audio extraction.
- **youtubedl-android 0.18.1** (`io.github.junkfood02.youtubedl-android:library` and `ffmpeg` in `chitauri_flutter/android/app/build.gradle`) — On-device Android YouTube extraction and FFmpeg transcoding/embedding.
- **youtube_explode_dart ^2.2.0** (`chitauri_flutter/pubspec.yaml`, `chitauri_flutter/lib/services/youtube_service.dart`) — Direct Dart YouTube metadata, playlist, and stream resolution.
- **audioplayers ^6.1.0** (`chitauri_flutter/pubspec.yaml`, `chitauri_flutter/lib/services/audio_player_service.dart`) — Mobile audio playback engine.
- **webview_flutter ^4.10.0** (`chitauri_flutter/pubspec.yaml`, `chitauri_flutter/lib/views/youtube_webview.dart`) — Embedded mobile YouTube browser with share/download interception.
- **rodio 0.20** (`symphonia-all` feature in `Cargo.toml`, `src/player.rs`) — Pure Rust audio decoding and playback.
- **reqwest 0.12** (`json`, `stream`, `rustls-tls-webpki-roots` in `Cargo.toml`, `src/innertube.rs`) — Pure Rust HTTP client with Rustls TLS.

**Infrastructure:**
- **Pillow 13.0.0** (`app_venv/`, `.github/workflows/release.yml`) — Image/cover processing and mix cover generation (`scripts/generate_mix_covers.py`).
- **androidx.media:media 1.7.0** & **androidx.core:core-ktx 1.13.1** (`chitauri_flutter/android/app/build.gradle`) — Android `MediaSessionCompat`, lock-screen notifications, and `FileProvider`.
- **kotlinx-coroutines-android 1.7.3** (`chitauri_flutter/android/app/build.gradle`) — Async background execution on Android.
- **path_provider ^2.1.4**, **shared_preferences ^2.3.2**, **http ^1.2.2** (`chitauri_flutter/pubspec.yaml`) — Flutter filesystem paths, preference persistence, and HTTP requests.
- **serde 1.0**, **serde_json 1.0**, **id3 1.16**, **dirs 6.0**, **chrono 0.4**, **rand 0.8**, **regex 1.11**, **anyhow 1.0**, **thiserror 2.0** (`Cargo.toml`) — Rust serialization, ID3 tagging, paths, and utilities.
- **android-activity 0.6**, **winit 0.30** (`Cargo.toml`, Android target only) — Rust native Android activity integration.

## Configuration

**Environment:**
- No `.env` files detected in the repository.
- **Android signing:** Configured via `chitauri_flutter/android/key.properties` (and `release-keystore.jks` in CI from `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `ANDROID_STORE_PASSWORD` secrets in `.github/workflows/release.yml`); falls back to debug signing when absent.
- **Rust Android signing:** Configured in `Cargo.toml` (`[package.metadata.android.signing.release]`).
- **Local user state:** Stored in `~/.chitauri/preferences.json` and `~/.chitauri/playlists.json` on desktop (`desktop_app/app.py`), and `SharedPreferences` on Flutter.
- **Media isolation:** `/Music/ChitauriMusic/.nomedia` sentinel file created atomically on both desktop (`desktop_app/app.py`) and mobile (`chitauri_flutter/lib/services/storage_service.dart`, `src/storage.rs`).

**Build:**
- `Cargo.toml` & `.cargo/config.toml` — Rust crate and Android 16 KB page-size linker flags.
- `chitauri_flutter/pubspec.yaml` — Flutter dependencies and bundled asset declarations (`assets/logo.png`, `assets/catalog/`, `assets/mix_covers/`).
- `chitauri_flutter/android/build.gradle`, `chitauri_flutter/android/app/build.gradle`, `chitauri_flutter/android/gradle.properties` — Android SDK, NDK, Java 17, and Gradle JVM settings (`-Xmx4G`).
- `install.ps1` / `install.bat` — Copies `chitauri.exe` to `%LOCALAPPDATA%\Programs\Chitauri`, creates Desktop/Start Menu shortcuts, and registers `HKCU:\Software\Microsoft\Windows\CurrentVersion\App Paths\chitauri.exe` and `Uninstall\ChitauriAudioSuite`.

## Platform Requirements

**Development:**
- Windows 10/11 (PowerShell) or Linux/macOS for Flutter/Rust; Python 3.11+ (`app_venv/` uses 3.14.5), Flutter SDK (`^3.5.3`), Java 17, Android SDK/NDK (compileSdk 35), Rust toolchain (Edition 2021).
- `ffmpeg` binary on `PATH` (or bundled via `youtubedl-android` on Android) for audio extraction/transcoding.

**Production:**
- **Windows:** Standalone `chitauri.exe` (~20.6 MB, no Python installation required by end users).
- **Android:** Split-per-ABI APKs (`ChitauriAudio-arm64-v8a.apk`, `ChitauriAudio-armeabi-v7a.apk`, `ChitauriAudio-x86_64.apk`) targeting Android 7.0+ (`minSdk 24`) up to Android 15 (`targetSdk 35`).

---

*Stack analysis: 2026-11-29*
