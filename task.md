# Tasks: Chitauri Audio Suite v4 Upgrade

- [x] **Fix 8: Multi-Regional Rhythm-DNA Catalog Harvesting (`scripts/build_regional_dna_catalog.py`)** <!-- id: 8 -->
  - [x] Write Python harvesting script for Telugu, Tamil, Malayalam, Kannada, Hindi (1970s–2020s) with Rhythm-DNA attributes <!-- id: 8.1 -->
  - [x] Run script and output `catalog/<lang>_<decade>.json` and `catalog/manifest.json` <!-- id: 8.2 -->

- [x] **Fix 7: Multi-Regional Rhythm-DNA Engine & Models (`telugu_song.dart`)** <!-- id: 7 -->
  - [x] Expand `TeluguSong` to `SongItem` with `bpm`, `rhythmPulse`, `harmonicMood`, `energyLevel` <!-- id: 7.1 -->
  - [x] Implement Gaussian Rarity Scoring centered at popularity = 62 <!-- id: 7.2 -->
  - [x] Implement canonical fingerprint deduplication and `normalizedDedupeKey` <!-- id: 7.3 -->

- [x] **Fix 1: Sub-7s Pre-Resolved Downloads & Fast Native Audio Mode** <!-- id: 1 -->
  - [x] In `youtube_service.dart`: implement InnerTube/lightweight search pre-resolver in Dart (<400ms) with duration guard (90s–540s) <!-- id: 1.1 -->
  - [x] In `youtube_service.dart`: pass direct `https://www.youtube.com/watch?v=$videoId` to native channel <!-- id: 1.2 -->
  - [x] In `MainActivity.kt`: enable Fast Native Audio mode (`-f 140/ba[ext=m4a]/ba`, `--concurrent-fragments 4`, no ffmpeg re-encode) <!-- id: 1.3 -->

- [x] **Fix 2: Unified Queue Routing & Banner Persistence** <!-- id: 2 -->
  - [x] Route all "For You" & Dynamic Playlist downloads into `DownloadQueueManager` (Tab 3 "Queue") <!-- id: 2.1 -->
  - [x] Download and cache cover images to `Music/ChitauriMusic/.covers/<id>.jpg` <!-- id: 2.2 -->
  - [x] Save full song metadata to `Music/ChitauriMusic/library_metadata.json` <!-- id: 2.3 -->

- [x] **Fix 3: Repeat Play Blank/Silent Audio Bug** <!-- id: 3 -->
  - [x] In `audio_player_service.dart`: on repeat completion, execute `await _player.stop(); await _player.play(...)` <!-- id: 3.1 -->
  - [x] Verify audio buffer resets cleanly on repeat <!-- id: 3.2 -->

- [x] **Fix 4: Persistent Square Grid UI, Scroll-Jump Fix & Era Lazy Loading** <!-- id: 4 -->
  - [x] Default `ViewMode` to `squareGrid` / `iconGrid` and persist in `SharedPreferences` <!-- id: 4.1 -->
  - [x] Use `PageStorageKey` and maintain `ScrollController` in `initState()` to fix scroll jump <!-- id: 4.2 -->
  - [x] Add `AutomaticKeepAliveClientMixin` to preserve tab scroll state <!-- id: 4.3 -->
  - [x] Make era chips lazy-loaded (20 songs per page on scroll) <!-- id: 4.4 -->

- [x] **Fix 5: Tab 3 ("My MP3 Library") Square Tile View Toggle & Sort Bar** <!-- id: 5 -->
  - [x] Add Square Grid / List View toggle button with `SharedPreferences` persistence <!-- id: 5.1 -->
  - [x] Add 5-option Sort Bar (Date Newest/Oldest, Song A-Z, Z-A, Year/Duration) <!-- id: 5.2 -->
  - [x] Render local cached banners from `.covers/` / `library_metadata.json` <!-- id: 5.3 -->

- [x] **Fix 6: Multi-Regional Catalog Integration & Permanent Fingerprint Exclusion** <!-- id: 6 -->
  - [x] Add language pills: `[ All, Telugu, Tamil, Malayalam, Kannada, Hindi, English ]` <!-- id: 6.1 -->
  - [x] Add Global English API integration with randomized deep offset (20–180) <!-- id: 6.2 -->
  - [x] Implement `downloadedFingerprints` + `seenFingerprintsRingBuffer` (size 200) <!-- id: 6.3 -->
  - [x] Add dynamic mix refresh button (🔄) and infinite lazy loading inside playlist modals <!-- id: 6.4 -->

- [x] **Fix 9: Verification Deliverables & Release Deployment** <!-- id: 9 -->
  - [x] Update and execute Dart unit test suite (`flutter test`) <!-- id: 9.1 -->
  - [x] Execute `flutter analyze` with 0 errors <!-- id: 9.2 -->
  - [x] Build release split APK (`build_apk.ps1`) <!-- id: 9.3 -->
  - [x] Install on `emulator-5554` via ADB and perform live verification <!-- id: 9.4 -->
  - [x] Commit and push to `https://github.com/GVN2307/Chitauri` <!-- id: 9.5 -->

- [x] **Fix 10: Multi-Regional Anti-Illusion Catalog Refactoring (`/swarm`)** <!-- id: 10 -->
  - [x] Refactor Telugu catalog: 616 genuine songs, 34 canonical composers, 0% illusions <!-- id: 10.1 -->
  - [x] Refactor Hindi catalog: 558 genuine songs, 66 canonical composers, 0% illusions (`@hindi-curator`) <!-- id: 10.2 -->
  - [x] Refactor Tamil catalog: 536 genuine songs, 27 canonical composers, 0% illusions (`@tamil-curator`) <!-- id: 10.3 -->
  - [x] Refactor Kannada catalog: 417 genuine songs, 47 canonical composers, 0% illusions (`@kannada-curator`) <!-- id: 10.4 -->
  - [x] Refactor Malayalam catalog: 524 genuine songs, 53 canonical composers, 0% illusions (`@malayalam-curator`) <!-- id: 10.5 -->
  - [x] Comprehensive 30-shard anti-illusion audit & verification (`@catalog-auditor`): 2,651 total verified songs, 0% OST/fake titles, 0% composer==singer illusions <!-- id: 10.6 -->
  - [x] Synchronize 30 shards, `manifest.json`, and `composers.json` across `catalog/` and `chitauri_flutter/assets/catalog/` <!-- id: 10.7 -->
  - [x] Run full Flutter test suite (21/21 passed) <!-- id: 10.8 -->

- [x] **Fix 11: Machine Learning Recommendation Suite, 6 Mix Covers & Detailed Legal Screens** <!-- id: 11 -->
  - [x] Implement K-Nearest Neighbors (KNN) 5D audio feature vector clustering (BPM, energy, valence, acousticness, era) in `recommendation_ml_engine.dart` <!-- id: 11.1 -->
  - [x] Implement 12-tree Random Forest exploratory shuffler with multi-armed bandit epsilon exploration <!-- id: 11.2 -->
  - [x] Implement real-time circadian and history-driven Mood Understanding mechanism <!-- id: 11.3 -->
  - [x] Generate 6 Spotify-grade mix cover artworks in `assets/mix_covers/` and package in `pubspec.yaml` <!-- id: 11.4 -->
  - [x] Add dynamic mood chips and "Forest Shuffle" action to `telugu_recommendations_view.dart` <!-- id: 11.5 -->
  - [x] Upgrade Terms & Conditions, Privacy Policy, and About screens in `profile_view.dart` to comprehensive, detailed bottom sheets <!-- id: 11.6 -->
  - [x] Write Suite 8 unit tests in `recommendation_ml_engine_test.dart` (25/25 tests passing, 0 analyzer issues) <!-- id: 11.7 -->
