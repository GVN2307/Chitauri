# Roadmap: Chitauri Audio Suite

## Phases

- [ ] **Phase 1: Core Invariants, Storage Isolation & Privacy** - Enforce zero-backend execution, `.nomedia` vault isolation, path sanitization, and zero-telemetry on-device storage.
- [ ] **Phase 2: Deterministic Audio Engine & Rust Core** - Deliver dual-queue playback, pinned Fisher-Yates shuffle, 3-state repeat, and verified Rust reference core.
- [ ] **Phase 3: Authentic Catalog & Rhythm-DNA Engine** - Enforce zero-placeholder raw metadata, multi-regional sharded catalogs, and CRNN Rhythm-DNA scoring.
- [ ] **Phase 4: Android Mobile Client** - Deliver sub-7s native AAC/M4A downloads, unified queue/banner persistence, Foreground Services, and 16 KB page-aligned APK.
- [ ] **Phase 5: Windows Desktop Client** - Deliver localhost REST API with HTTP 206 streaming, 320 kbps MP3 + ID3v2 tagging, WebView2 visualizer UI, and standalone `chitauri.exe`.

## Phase Details

### Phase 1: Core Invariants, Storage Isolation & Privacy
**Goal**: All client platforms execute InnerTube extraction and local storage operations directly on-device with strict `.nomedia` isolation, path sanitization, and zero telemetry.
**Depends on**: Nothing (first phase)
**Requirements**: CORE-01, CORE-02, CORE-03, CORE-04
**Success Criteria** (what must be TRUE):
  1. Search, stream URL resolution, and audio decoding run directly on-device without any intermediary proxy or backend server.
  2. Initializing `ChitauriMusic/` on Android or Windows atomically creates a zero-byte `.nomedia` file that blocks OS media crawlers while keeping files accessible in file managers.
  3. Filenames with illegal characters or `..` traversal sequences are sanitized/rejected and canonicalized strictly inside `ChitauriMusic/` before any write or delete.
  4. User taste profiles and playback weights persist strictly on-device and can be wiped with a single-tap purge action.
**Plans**: TBD

### Phase 2: Deterministic Audio Engine & Rust Core
**Goal**: Playback state transitions are deterministic, lossless across shuffle toggles, and verified by the Rust reference core test suite.
**Depends on**: Phase 1
**Requirements**: AUD-01, AUD-02, AUD-03
**Success Criteria** (what must be TRUE):
  1. Toggling shuffle preserves `original_queue` and pins the currently playing track to index `0` of `playback_queue` using unbiased Fisher-Yates.
  2. Repeat cycles deterministically through `Off` -> `All` -> `One`, and Repeat-One replays the active track cleanly without silent audio.
  3. Rust reference core (`src/`) compiles cleanly with zero unapproved `unsafe` blocks and passes `player_state_test.rs` and `storage_isolation_test.rs`.
**Plans**: TBD

### Phase 3: Authentic Catalog & Rhythm-DNA Engine
**Goal**: Discovery and Dynamic Mixes serve only authentic regional discography metadata scored by CRNN Rhythm-DNA and Gaussian rarity without duplicates.
**Depends on**: Phase 1
**Requirements**: CAT-01, CAT-02, CAT-03
**Success Criteria** (what must be TRUE):
  1. Catalog ingestion and runtime views contain zero synthetic placeholders, dummy fallbacks, or wikitext/citation artifacts.
  2. Multi-regional sharded catalogs (`<lang>_<decade>.json`) load across Telugu, Tamil, Malayalam, Kannada, Hindi, and Global English.
  3. Dynamic Mixes score tracks via Rhythm-DNA and Gaussian rarity while excluding previously downloaded or recently seen fingerprints (200-item ring buffer).
**Plans**: TBD

### Phase 4: Android Mobile Client
**Goal**: Android users can discover, download in 4–7 seconds, and play isolated offline tracks with lock-screen controls and background wake-lock reliability.
**Depends on**: Phase 1, Phase 2, Phase 3
**Requirements**: AND-01, AND-02, AND-03
**Success Criteria** (what must be TRUE):
  1. "For You" and Dynamic Mix downloads pre-resolve `videoId` in <400ms and complete native 128kbps AAC/M4A download in 4–7 seconds via `MainActivity.kt`.
  2. All downloads route through Tab 3 Queue (`_downloadTasks`), cache cover art to `.covers/`, and persist metadata in `library_metadata.json`.
  3. Background downloads and playback survive screen lock via Kotlin Foreground Services (`PARTIAL_WAKE_LOCK`, `MediaSessionCompat`) in an ABI-split 16 KB page-aligned APK under 65 MB.
**Plans**: TBD
**UI hint**: yes

### Phase 5: Windows Desktop Client
**Goal**: Windows users can search, stream via HTTP 206, download 320 kbps tagged MP3s, and visualize audio in a standalone WebView2 desktop executable.
**Depends on**: Phase 1, Phase 2, Phase 3
**Requirements**: WIN-01, WIN-02, WIN-03
**Success Criteria** (what must be TRUE):
  1. Localhost `ThreadingHTTPServer` serves `/api/*` endpoints and `/stream/{filename}` with HTTP 206 Partial Content range support.
  2. Desktop downloads convert to 320 kbps MP3 with embedded artwork and ID3v2 tags, and the 1260x820 WebView2 UI renders the 36-band spectrum visualizer and turntable animations.
  3. PyInstaller produces a standalone `chitauri.exe` under 25 MB with `install.bat`/`install.ps1` shortcut and `AppUserModelID` integration.
**Plans**: TBD
**UI hint**: yes

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Core Invariants, Storage Isolation & Privacy | 0/TBD | Not started | - |
| 2. Deterministic Audio Engine & Rust Core | 0/TBD | Not started | - |
| 3. Authentic Catalog & Rhythm-DNA Engine | 0/TBD | Not started | - |
| 4. Android Mobile Client | 0/TBD | Not started | - |
| 5. Windows Desktop Client | 0/TBD | Not started | - |
