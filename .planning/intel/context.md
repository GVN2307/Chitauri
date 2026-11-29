# Project Context & Developer Notes

## Core Architectural Directives & Repository Layout
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/INSTRUCTIONS.md
- Three platform targets: Windows Desktop (`desktop_app/app.py`, `desktop_app/index.html`, `chitauri.exe`, `install.bat`/`install.ps1`), Android Mobile (`chitauri_flutter/lib/`, `chitauri_flutter/android/`), and Rust Algorithmic Core (`src/`, `Cargo.toml`, `tests/`).
- Decoupled modules: `search` (YouTube search & live trending), `library` (local track scanner, offline playback, `.nomedia` vault inspector), `player` (dual-queue state machine, pinned Fisher-Yates shuffle, 3-state repeat, turntable + spectrum visualizer).
- Deterministic concurrency: Tokio channels in Rust, background worker threads in Python desktop, Kotlin Foreground Services with `PARTIAL_WAKE_LOCK` in Android.

## Coding Standards & Build Procedures
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/INSTRUCTIONS.md
- Forbid `unsafe` blocks in Rust unless approved with safety invariant comments.
- Windows Desktop: run via `python desktop_app\app.py` in `app_venv` (`pywebview`, `pyinstaller`, `yt-dlp`, `pillow`) or compile standalone `chitauri.exe` via PyInstaller (`--onefile --windowed`).

## Security Threat Model & Path Sanitization
- source: c:/Users/veera/Desktop/Codes for fun/Chitauri/SECURITY.md
- Protects against third-party media indexer harvesting (`.nomedia` sentinel), intermediate network eavesdropping (direct `googlevideo.com` egress, zero telemetry), and local filesystem vulnerabilities.
- Filename sanitization: strip `< > : " / \ | ? * \0`, replace `..` traversal sequences, and cap length at 120 characters.
- Canonical path verification: resolve absolute path and assert target is strictly inside `ChitauriMusic/` before any write or delete operation.
