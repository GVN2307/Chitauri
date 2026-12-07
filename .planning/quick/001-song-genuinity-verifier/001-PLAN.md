# Quick Task 001: Song Genuinity & Authenticity Verification Engine

## Goal
Design and implement `SongGenuinityVerifier` to score song authenticity (`0.0–1.0`), verify metadata against live sources (iTunes Search API + YouTube Search), auto-correct noisy song names, and gate the Home screen feed so only genuine songs are shown.

## Plan
1. Create `chitauri_flutter/lib/services/song_genuinity_verifier.dart` with:
   - Lexical/structural genuinity scoring (`verifySync`) + non-song rejection (trailers, interviews, jukeboxes, news, listicles, shorts).
   - Automatic song title cleaner/corrector (`normalizeTitle`).
   - Live cross-verification (`verifyWithSources`) against iTunes Search API & YouTube search (`YouTubeService`).
2. Integrate `SongGenuinityVerifier` into the Home screen (`telugu_recommendations_view.dart`) so displayed songs are verified and auto-corrected.
3. Add comprehensive unit tests in `chitauri_flutter/test/song_genuinity_verifier_test.dart` and run `flutter test`.
4. Update `.planning/STATE.md` with quick task completion.
