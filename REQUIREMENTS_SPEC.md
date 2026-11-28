# Chitauri Audio Suite - Master Requirements Specification (v2.5)

**Document Status:** Final Consolidated Baseline  
**Revision Date:** 2026-11-24  
**Project Repository:** `https://github.com/GVN2307/Chitauri`  
**License:** GNU General Public License v3.0 (GPL-3.0)

---

## 1. Executive Summary & Purpose

The **Chitauri Audio Suite** is a high-performance, client-side, zero-backend music ecosystem designed for Android mobile devices and Windows desktop/laptop workstations. It integrates direct YouTube audio extraction, an offline-first storage vault isolated from OS media crawlers, hardware-accelerated playback with real-time spectrum visualization, a 5-language authentic South Asian & Indian film music catalog, and a Spotify-grade dual-branch recommendation engine (K-Nearest Neighbors acoustic clustering + Random Forest exploratory shuffling).

This document serves as the **authoritative, single source of truth** synthesizing all functional, architectural, performance, and legal requirements established across all project iterations and recent user design corrections. It establishes the baseline before embarking on the 100,000-song cloud catalog architecture.

```mermaid
flowchart TD
    User([User]) -->|"Explicit Pull-to-Refresh (Online)"| CloudCatalog["Cloud 100k Sharded Catalog<br>(GitHub Pages / CDN)"]
    User -->|"Offline / Default Session"| LocalSeed["Bundled Offline Seed<br>(2,651 Verified Tracks)"]
    
    CloudCatalog -->|"Targeted DNA Fetch (<80 KB)"| MLEngine["Dual-Branch ML Engine"]
    LocalSeed -->|"Instant Zero-Latency Boot"| MLEngine
    
    MLEngine -->|"Acoustic Proximity"| KNN["5D KNN Clustering"]
    MLEngine -->|"Curated Shuffling"| RF["12-Tree Random Forest + Bandit"]
    MLEngine -->|"Circadian Clock"| Mood["Mood Understanding"]
    
    KNN --> Playback["Hardware Audio Engine<br>(AAudio / Web Audio API)"]
    RF --> Playback
    Mood --> Playback
    
    Playback -->|"Direct Download"| Downloader["Fast Native Extractor<br>(Sub-7s M4A / MP3)"]
    Downloader -->|"Atomic Save"| Vault["Isolated Storage Vault<br>(/Music/ChitauriMusic/ + .nomedia)"]
```

---

## 2. Core Architectural Invariants (Non-Negotiables)

Every component, platform build, and pull request must strictly comply with the following four non-negotiable architectural invariants:

### 2.1 Invariant I: Zero-Backend Architecture
* **No Intermediary Proxies:** The application shall never communicate with, route traffic through, or depend upon proprietary intermediary backend servers, scrapers, relay proxies, or external databases.
* **Direct Client Egress:** All network requests (YouTube audio stream extraction, album artwork fetching, public JSON catalog shard downloads) originate directly from the end-user client machine.
* **Resilience:** The application must function indefinitely without subscription infrastructure or external server maintenance overhead.

### 2.2 Invariant II: Local Storage Isolation via `.nomedia`
* **Isolated Vault:** All downloaded audio tracks and accompanying metadata must be stored exclusively in a sandboxed, dedicated directory:
  * **Android:** `/sdcard/Music/ChitauriMusic/`
  * **Windows Desktop:** `%USERPROFILE%\Music\ChitauriMusic\`
* **Sentinel File (`.nomedia`):** The application must atomically create a zero-byte `.nomedia` file inside `/Music/ChitauriMusic/` upon initial directory initialization.
* **Media Scanner Prevention:** Operating system background crawlers (Android `MediaScanner`, Windows Media Player, Groove, Google Drive Sync) must be blocked from indexing, reorganizing, or aggregating Chitauri tracks into public photo/media galleries.
* **User Control:** Users retain full, unhindered visibility, copy, and export capabilities through native file manager applications.

### 2.3 Invariant III: Absolute Zero Telemetry & Privacy Preservation
* **No Tracking:** Zero analytics SDKs, zero crash tracking telemetry (e.g., Firebase, Sentry, Mixpanel), zero device fingerprinting, and zero user accounts.
* **On-Device Machine Learning:** All taste profile computations, feature vector calculations, acoustic clustering, and playback history weights are stored strictly on-device in private local storage (`files/user_taste_profile.json` or `SharedPreferences`).
* **Cache Purge:** The application must provide a one-tap "Clear Cache & Taste Profile" option that instantly resets all learned affinities and deletes cached temporary files.

### 2.4 Invariant IV: Deterministic Audio State Machine
* **Dual-Queue Preservation:** The audio engine maintains two separate, concurrent queue representations:
  * `original_queue`: The immutable, user-ordered playlist sequence.
  * `playback_queue`: The active shuffled or filtered execution sequence.
* **Pinned Shuffle:** Toggling Shuffle invokes an unbiased Fisher-Yates algorithm that pins the actively playing track to index `0`, preventing playback interruptions or duplicate track plays.
* **Three-State Repeat Cycle:** Repeat cycles deterministically through `Off` $\rightarrow$ `All` $\rightarrow$ `One`.

### 2.5 Invariant V: Zero Placeholders & Deep Music Tagger (CRNN) Raw Data Flow
* **Zero Synthetic Placeholders:** No dummy fallbacks, synthetic titles (`"Cinema Track"`, `"Cinema Composer"`, `"Unknown Song"`), citation fragments (`"10 years of..."`, `"21 Years of..."`), dates (`"Feb"`, `"May"`, `"SEP"`), numbers (`"10"`, `"21"`), or seeded mock strings are tolerated anywhere in the application.
* **Pure Raw Data Invariant:** Only authentic metadata directly from verified regional discographies (Wikidata, Wikipedia, MusicBrainz, IMDb) may flow through the catalog and UI layers.
* **CRNN Deep-Music-Tagger Architecture (`kristijanbartol/Deep-Music-Tagger`)**: All genre and tune classifications must adhere to Mel-Spectrogram feature extraction (STFT log-energy filterbanks) coupled with Convolutional Recurrent Neural Network (2D CNN spectral layers + RNN temporal layers) to accurately assign Rhythm-DNA (`tempoBucket`, `vibeCategory`, `instrumentation`, `energyLevel`) based on real acoustic dynamics.

---

## 3. Platform Specifications

| Requirement Area | Windows Desktop (`chitauri.exe`) | Android Client (`com.chitauri.audio`) | Rust Reference Core (`chitauri-core`) |
| :--- | :--- | :--- | :--- |
| **Runtime / UI** | Microsoft Edge WebView2 (Chromium) / 1260x820 Widescreen | Flutter 3.x / Material 3 Dark Green Theme (`#10b981`) | `egui` / `eframe` immediate mode GUI |
| **Backend / Bridge** | Async Python 3.14 Localhost REST Server (`http://127.0.0.1:port`) | Native Android Kotlin Platform Channels & Foreground Services | Tokio multi-threaded asynchronous runtime |
| **Audio Sinks** | Web Audio API (HTML5 Audio + 36-band FFT visualizer) | AAudio / Oboe hardware DSP offload via `just_audio` | `rodio` 0.17 / `symphonia` decoders |
| **Binary Size** | Standalone Single-File `.exe` < 25 MB | Architecture-Specific Split APK < 65 MB | Static Rust binary < 15 MB |
| **Packaging / OS** | Windows 10/11 64-bit (`install.bat`, `install.ps1`) | Android 7.0+ (API 24 to API 35+ / 16 KB page-aligned) | Cross-platform Linux / Windows CLI |

### 3.1 Android Binary Bloat Mitigation (The 65 MB APK Limit)
* **The Problem:** Bundling `youtubedl-android` with universal native libraries (`libpython`, `libffmpeg`, `libyoutubedl`) for `arm64-v8a`, `armeabi-v7a`, `x86`, and `x86_64` created a ~170 MB monolithic APK.
* **The Mandatory Fix:** Gradle ABI split builds must be enforced:
  * Target specific device architectures: `arm64-v8a` (dominant for 98% modern Android phones) and `armeabi-v7a`.
  * `useLegacyPackaging = true` must be maintained in `android/app/build.gradle` to ensure native libraries are extracted uncompressed.
  * Maximum allowable APK file size for any single architecture: **< 65 MB** (current benchmark: **~63.4 MB**).

---

## 4. Download & Audio Extraction Pipeline

```mermaid
sequenceDiagram
    participant UI as Flutter View
    participant DartResolver as Dart YouTube Service
    participant NativeK as Kotlin Foreground Service
    participant YTDLP as Native yt-dlp / Python
    participant Vault as Storage Vault (/Music/ChitauriMusic/)

    UI->>DartResolver: User taps "Download" (Song, Artist, Movie)
    Note over DartResolver: Step 1: Lightweight Search (<400ms)<br/>Query: ytsearch1:<title> <movie> <composer> audio
    DartResolver->>DartResolver: Apply Duration Guard (90s - 540s)
    DartResolver->>NativeK: Send Direct Stream URL (watch?v=ID)
    
    alt Fast Native Mode (Tier 1)
        NativeK->>YTDLP: Download -f 140/ba[ext=m4a] (--concurrent-fragments 4)
        YTDLP-->>NativeK: Direct M4A Audio (No re-encoding, 3-7s)
    else Re-encode Fallback (Tier 2)
        NativeK->>YTDLP: Download & Extract MP3 (-x --audio-format mp3 -q 0)
        YTDLP-->>NativeK: Re-encoded 320kbps MP3
    end

    NativeK->>Vault: Save file atomically + Embed ID3 Metadata & Artwork
    NativeK->>UI: Broadcast 100% Complete & Update Notification
```

### 4.1 Speed & Efficiency Standards
1. **Pre-Resolved Video ID (<400ms):** Dart performs an instant search lookup before invoking native Python/yt-dlp, avoiding heavy native process spawning overhead for search queries.
2. **Duration Guardrail:** Rejects any candidate video with duration $< 90\text{ seconds}$ (anti-Shorts/promos) or $> 540\text{ seconds}$ (anti-jukebox/full movies).
3. **Fast Native Audio Execution (Sub-7s Benchmark):** Prioritize direct container extraction (`itag 140` M4A AAC) with 4 concurrent fragments. Bypass FFmpeg transcoding whenever the source container contains raw high-bitrate AAC.
4. **Artwork & Metadata Embedding:** Embedded ID3 tags (Title, Artist, Album/Movie, Year, Cover Art) saved directly to the file, with cached copies saved to `Music/ChitauriMusic/.covers/<id>.jpg`.

---

## 5. Music Catalog Strategy & Anti-Illusion Standards

### 5.1 The Offline Seed Catalog (2,651 Verified Tracks)
The application comes pre-bundled with an immutable, zero-latency offline catalog across 5 major Indian film music industries and 6 decades (1970s–2020s):

| Language | Industry | Decades Covered | Verified Tracks | Canonical Composers | Playback Vocalists |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Telugu** | Tollywood | 1970s–2020s | 616 | 34 | 302 |
| **Tamil** | Kollywood | 1970s–2020s | 536 | 27 | 224 |
| **Hindi** | Bollywood | 1970s–2020s | 558 | 66 | 269 |
| **Kannada** | Sandalwood | 1970s–2020s | 417 | 47 | 95 |
| **Malayalam** | Mollywood | 1970s–2020s | 524 | 53 | 142 |
| **TOTAL** | **5 Regional Languages** | **30 Decadal Shards** | **2,651** | **188** | **804** |

### 5.2 Anti-Illusion Quality Standards
* **0% Fake Titles:** Zero tracks containing `(Original Soundtrack)`, `(OST)`, `Soundtrack`, bare numbers, or scrap strings.
* **0% Composer == Singer Mirror Illusions:** Prohibits automated scrapers from setting the playback singer equal to the music director. Every song is verified against genuine playback vocalists (e.g., S. P. Balasubrahmanyam, K. J. Yesudas, Lata Mangeshkar, Kishore Kumar, K. S. Chithra, Shreya Ghoshal, Sid Sriram, Arijit Singh).
* **0% Markup Artifacts:** Zero wikitext formatting (`[[`, `]]`, `{{`, `}}`, `|`).
* **Canonical Rhythm-DNA Attributes:** Every song entry possesses normalized acoustic fields: `bpm`, `rhythmPulse`, `harmonicMood`, `energyLevel`, and `popularity`.

---

## 6. Network Policy & User Flow Rules (User Correction Applied)

> [!IMPORTANT]
> **User Flow & Network Policy Invariant (Explicit Clarification):**
> 1. The user is assumed to have an active internet connection when seeking to discover or download new music.
> 2. **NO Background Auto-Sync:** The app shall **never** perform unprompted background network queries, polling, or silent catalog downloads.
> 3. **Explicit User-Triggered Loading:** Loading additional cloud catalog shards or refreshing recommendation feeds occurs **ONLY** when the user explicitly performs a pull-to-refresh action, taps the "Refresh Feed" button, or selects an un-cached mood/language chip.
> 4. **Graceful Offline Fallback:** If internet is unavailable during an explicit refresh, the app gracefully falls back to the 2,651 pre-bundled offline seed tracks with an informative, non-intrusive toast.

```mermaid
stateDiagram-v2
    [*] --> OfflineSeedMode: App Launch
    OfflineSeedMode --> RenderBundledFeed: Instant boot from 2,651 offline seeds
    
    RenderBundledFeed --> UserRefreshAction: User pulls to refresh or taps 🔄
    
    state UserRefreshAction {
        [*] --> CheckConnectivity
        CheckConnectivity --> OnlineMode: Internet Connected
        CheckConnectivity --> OfflineFallback: No Internet
        
        OnlineMode --> TargetedCloudFetch: Fetch DNA-targeted shard (<80 KB)
        TargetedCloudFetch --> MergeWithLocalCache: Merge into local disk cache
        MergeWithLocalCache --> ReRunMLEngine: Re-rank recommendations
        
        OfflineFallback --> ShowOfflineNotice: Toast: "Using offline catalog"
        ShowOfflineNotice --> ReRunLocalML: Re-rank using bundled seeds
    }
    
    ReRunMLEngine --> RenderUpdatedFeed: Display fresh songs & mixes
    ReRunLocalML --> RenderUpdatedFeed
```

---

## 7. Machine Learning Recommendation Engine

The recommendation system mimics the dual-branch discovery architecture of Spotify, combining exploratory stochastic shuffling with deterministic acoustic feature proximity.

```mermaid
flowchart LR
    SeedTrack["Current Playing Track / User Taste Profile"] --> FeatureVector["Extract 5D Acoustic Vector<br>[BPM, Energy, Valence, Acousticness, Era]"]
    
    FeatureVector --> BranchA["Branch A: Proximity Clustering<br>(K-Nearest Neighbors, K=8)"]
    FeatureVector --> BranchB["Branch B: Exploratory Shuffler<br>(12-Tree Random Forest + Bandit)"]
    
    Clock["Device Clock<br>(Circadian Rhythm)"] --> MoodEngine["Circadian Mood Understanding"]
    
    BranchA --> Blender["Hybrid Reranking Engine<br>Score = 0.35(Comp) + 0.25(Singer) + 0.20(Decade) + 0.20(Pop)"]
    BranchB --> Blender
    MoodEngine --> Blender
    
    Blender --> MixOutput["Output: 6 Curated Daily Mixes + Dynamic Feed"]
```

### 7.1 K-Nearest Neighbors (KNN) 5D Acoustic Clustering
* **Feature Vector Formulation:**
  $$\vec{v} = \left[ \frac{\text{BPM} - 60}{120}, \text{Energy}, \text{Valence}, \text{Acousticness}, \frac{\text{Year} - 1970}{60} \right] \in [0, 1]^5$$
* **Euclidean Proximity Search:** Given a seed track $S$, finds the $k=8$ closest tracks minimizing:
  $$d(S, T) = \sqrt{\sum_{i=1}^5 (v_{S,i} - v_{T,i})^2}$$
* **Purpose:** Generates sonically cohesive playlists ("Flute & Acoustic Melodies", "Soulful Night Melancholy").

### 7.2 Random Forest Exploratory Shuffler (12-Tree Ensemble + Bandit)
* **12-Tree Orthogonal Decisions:** Trees split on acoustic dimensions (e.g., $\text{Energy} > 0.65$, $\text{Valence} < 0.4$, $\text{BPM} \ge 128$).
* **Multi-Armed Bandit ($\epsilon$-Greedy, $\epsilon = 0.15$):**
  * 85% of recommendations exploit proven user affinities (favorite composers, top singers, preferred decades).
  * 15% explore hidden gems across adjacent genres and eras to avoid echo chambers.
* **Gaussian Rarity Curve:** Prioritizes high-quality, underrated gems centered around popularity 62:
  $$R(p) = \exp\left( -\frac{(p - 62)^2}{2 \times 18^2} \right)$$

### 7.3 Circadian Mood Understanding Engine
The engine inspects the local device clock and maps playback to one of four temporal psychological phases:
1. **Morning Radiance (05:00–11:00):** High acousticness ($>0.6$), positive valence ($>0.5$), uplifting acoustic/devotional/classical melodies.
2. **Midday Flow (11:00–17:00):** Balanced energy, medium tempo (90–120 BPM), focus and productivity tracks.
3. **Evening Mass / Workout (17:00–22:00):** High energy ($>0.75$), fast tempo ($>125$ BPM), high danceability mass beats.
4. **Late Night Melancholy (22:00–05:00):** Low valence ($<0.4$), low energy ($<0.45$), slow pathos, ghazals, and acoustic melodies.

### 7.4 Six Curated Daily Mix Covers
The app packages 6 dedicated Spotify-grade 400x400 cover artworks under `assets/mix_covers/`:
1. `mix_underrated_melodies.png` (Teal Acoustic Wave)
2. `mix_mass_folk.png` (Amber Fire / High-Octane Beats)
3. `mix_heartbreak_pathos.png` (Midnight Blue Melancholy)
4. `mix_retro_gold.png` (Vintage Gold Vinyl)
5. `mix_flute_acoustic.png` (Forest Green Bamboo & Flute)
6. `mix_chill_english.png` (Purple Synthwave / International Hits)

---

## 8. The 100,000-Song Cloud Catalog Architecture (Design Foundation)

### 8.1 The Mobile Memory Trap (Why Not 100k in Local RAM?)
* **Disk vs. RAM Reality:** 100,000 minified JSON song records consume **~35 MB on disk** (~8 MB compressed).
* **The Danger:** Parsing 100,000 JSON entries into 100,000 in-memory Dart objects creates an estimated **300–500 MB heap footprint**, causing rapid Out-Of-Memory (OOM) crashes on 3GB/4GB Android devices.
* **The Solution:** Semantic Cloud Micro-Sharding.

### 8.2 Proposed Sharding Matrix
Instead of downloading a massive monolithic 100k catalog, the master catalog will be divided into micro-shards hosted on GitHub Pages or CDN:

```
https://gvn2307.github.io/chitauri-catalog/v1/
  ├── manifest.json                                  # Global index (~12 KB)
  ├── telugu/
  │   ├── 1990s_melancholy.json                      # ~50-80 songs (~45 KB)
  │   ├── 2000s_mass_beats.json                      # ~50-80 songs (~48 KB)
  │   └── 2020s_acoustic_romance.json                # ~50-80 songs (~42 KB)
  ├── tamil/
  │   └── ...
  ├── hindi/
  │   └── ...
  └── english/
      └── ...
```

### 8.3 Targeted DNA Fetching Flow
1. User taps "Pull to Refresh" or switches to a specific mood/decade.
2. The client calculates the user's top affinity vector (e.g., `Language: Telugu`, `Decade: 2000s`, `Mood: Mass Beats`).
3. The client queries the CDN for that **exact micro-shard** ($< 80\text{ KB}$ payload, $< 150\text{ms}$ download).
4. The client parses only those 50–80 songs into memory, passes them through the on-device ML ranker, and caches the raw JSON on disk (`/data/user/0/com.chitauri.audio/cache/`).
5. Total heap overhead remains strictly under **15 MB RAM**, providing a seamless 100k catalog experience on low-end hardware.

---

## 9. Legal, Licensing & Compliance Specifications

1. **Software License:** Licensed under **GNU General Public License v3.0 (GPL-3.0)**. The full source code must remain free, open, and accessible.
2. **Zero-Telemetry Privacy:** Zero personally identifiable information (PII) is ever collected, transmitted, or logged.
3. **Intellectual Property & Fair-Use Notice:** Chitauri is a non-commercial, open-source audio tool designed for personal backup, fair-use playback, and cultural discovery. All underlying musical compositions and sound recordings belong to their respective copyright holders, composers, and record labels.
4. **YouTube Client Emulation:** All stream extractions use publicly accessible web player endpoints and client contexts without bypassing encrypted DRM (e.g., Widevine).

---

## 10. Requirement Traceability Matrix

| Requirement ID | Module / File | Verification Method | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **REQ-INV-01** | `youtube_service.dart`, `app.py` | Network packet audit | 0 calls to third-party proxy backends |
| **REQ-INV-02** | `native_bridge.dart`, `MainActivity.kt` | ADB shell test | `.nomedia` created; excluded from MediaStore |
| **REQ-INV-03** | `profile_view.dart`, `taste_profiler.dart` | Static code & logcat check | 0 telemetry calls; taste profile local-only |
| **REQ-INV-04** | `audio_player_service.dart`, Rust core | Unit tests (25/25) | Fisher-Yates preserves playing track at idx 0 |
| **REQ-APK-01** | `android/app/build.gradle` | `ls -lh` on release APK | Architecture-specific APK < 65 MB |
| **REQ-CAT-01** | `catalog/*.json` | `scripts/verify_catalog_authenticity.py` | 2,651 songs, 0% OST illusions, 0% comp=singer |
| **REQ-REC-01** | `recommendation_ml_engine.dart` | `recommendation_ml_engine_test.dart` | KNN 5D distance & 12-tree RF pass 100% |
| **REQ-NET-01** | `telugu_recommendations_view.dart` | ADB network disconnect test | Pull-to-refresh falls back gracefully to offline seed |
