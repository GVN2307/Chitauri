# Quick Task 001 Summary: Song Genuinity & Authenticity Verification Engine

## Implemented
- **`SongGenuinityVerifier`** (`chitauri_flutter/lib/services/song_genuinity_verifier.dart`):
  - `normalizeTitle`: Strips YouTube noise (`Full Video Song`, `Lyrical`, `Official Music Video`, `[4K]`, `[HD]`, pipe metadata) to recover clean song titles.
  - `verifySync`: Scores authenticity (`0.0–1.0`), rejects non-song patterns (trailers, teasers, interviews, reactions, reviews, podcasts, jukeboxes, listicles, shorts) and placeholder titles, and validates durations (`60s–540s`).
  - `verifyWithSources`: Cross-checks tracks against live iTunes Search API and YouTube Search (`YouTubeService`), boosting authenticity and auto-correcting title/artist/movie from verified metadata.
  - `filterAndCorrectForHome`: Gates the Home screen feed (`telugu_recommendations_view.dart`) so only genuine songs with clean titles are displayed.
- **Tests** (`chitauri_flutter/test/song_genuinity_verifier_test.dart`): All 4 unit tests passed.
