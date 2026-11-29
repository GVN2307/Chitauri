---
last_mapped_commit: 0465c27ce6905604b415db27fdc4538a9fdd3142
last_mapped_at: 2026-11-29
---
# Testing Patterns

**Analysis Date:** 2026-11-29

## Test Framework

**Runners:**
- **Flutter / Dart:** `flutter_test` (SDK test runner) configured via `chitauri_flutter/pubspec.yaml` (`dev_dependencies: flutter_test`, `flutter_lints: ^4.0.0`). Executed in CI by `.github/workflows/release.yml`.
- **Rust Core:** Built-in `cargo test` harness (`Cargo.toml`, edition 2021) for `tests/*.rs` integration tests.
- **Python Desktop:** Standalone stdlib test runner in `tests/test_desktop_app.py` (no `pytest` or `unittest` dependency; uses `http.server.ThreadingHTTPServer` + `urllib.request` + custom `assert_test` counter exiting with `sys.exit(1)` on failures).

**Assertion Libraries:**
- **Flutter / Dart:** `package:flutter_test/flutter_test.dart` (`expect`, `equals`, `closeTo`, `greaterThan`, `lessThan`, `containsAll`, `isTrue`, `isNotNull`).
- **Rust:** Standard `assert!`, `assert_eq!`, and `.expect(...)`.
- **Python:** Custom `assert_test(name, condition, details="")` helper in `tests/test_desktop_app.py`.

**Run Commands:**
```bash
# Flutter / Dart tests & static analysis (from chitauri_flutter/)
flutter test
flutter analyze

# Rust core integration tests (from repo root)
cargo test

# Python desktop HTTP server & security tests (from repo root)
python tests/test_desktop_app.py
```

## Test File Organization

**Location:**
- **Flutter / Dart:** Separate `chitauri_flutter/test/` directory mirroring the app's feature areas (`widget_test.dart`, `recommendation_ml_engine_test.dart`, `telugu_recommendations_test.dart`, `tune_dna_recommendations_test.dart`).
- **Rust & Desktop Python:** Top-level `tests/` directory (`tests/player_state_test.rs`, `tests/storage_isolation_test.rs`, `tests/test_desktop_app.py`).
- **Ad-hoc Pipeline/Scraper Verification Scripts:** `scripts/test_*.py` (e.g., `scripts/test_cleaning_pipeline.py`, `scripts/test_junk_filter.py`, `scripts/test_wikidata_harvest.py`) — these are manual verification scripts against live/local catalog data, not automated CI suites.

**Naming:**
- Dart: `<feature>_test.dart`
- Rust: `<domain>_test.rs`
- Python: `test_<module>.py`

**Structure:**
```text
chitauri_flutter/test/
├── recommendation_ml_engine_test.dart
├── telugu_recommendations_test.dart
├── tune_dna_recommendations_test.dart
└── widget_test.dart

tests/
├── player_state_test.rs
├── storage_isolation_test.rs
└── test_desktop_app.py
```

## Test Structure

**Suite Organization (Flutter / Dart):**
Group related assertions by numbered suite or feature using `group(...)` and initialize bindings when testing services that touch platform channels or assets (`TestWidgetsFlutterBinding.ensureInitialized()`):
```dart
// From chitauri_flutter/test/tune_dna_recommendations_test.dart
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Suite 1: Tune DNA & v3 Scoring Math Test', () {
    test('TuneDna parses and calculates accurate cosine-like similarity across vectors', () {
      const melodyAcoustic = TuneDna(
        tempoBucket: 'Mid-Groove (85–115 BPM)',
        vibeCategory: 'Breezy Melody',
        instrumentation: 'Acoustic / Flute / Strings',
      );
      expect(melodyAcoustic.similarityWith(melodyAcoustic), closeTo(1.0, 0.001));
    });
  });
}
```

**Suite Organization (Rust):**
Use `#[test]` functions in `tests/*.rs` importing from the `chitauri` library crate (`src/lib.rs`):
```rust
// From tests/player_state_test.rs
#[test]
fn test_repeat_mode_state_machine() {
    let player_arc = AudioPlayer::new();
    let mut player = player_arc.lock().unwrap();

    assert_eq!(player.repeat_mode, RepeatMode::Off);
    player.cycle_repeat_mode();
    assert_eq!(player.repeat_mode, RepeatMode::All);
}
```

**Patterns:**
- **Setup:** Reset singleton state before scoring tests (e.g., `profiler.clearSessionImpressions()` in `chitauri_flutter/test/tune_dna_recommendations_test.dart`); spin up an ephemeral `ThreadingHTTPServer(("127.0.0.1", 0), ChitauriDesktopServer)` on a daemon thread in `tests/test_desktop_app.py`.
- **Teardown:** Clean up temporary sandbox directories (`fs::remove_dir_all(&test_dir)` in `tests/storage_isolation_test.rs`) and temporary stream payloads in `try ... finally` (`server.shutdown(); server.server_close()` in `tests/test_desktop_app.py`).

## Mocking

**Framework:** No mocking package (no `mockito`, `mocktail`, or `unittest.mock`) is installed in `chitauri_flutter/pubspec.yaml` or `tests/test_desktop_app.py`.

**Patterns:**
- **In-Memory Domain Fixtures:** Construct immutable `const TeluguSong(...)` lists directly in test files (`chitauri_flutter/test/recommendation_ml_engine_test.dart`).
- **Real Localhost HTTP Server:** `tests/test_desktop_app.py` binds `ChitauriDesktopServer` to `127.0.0.1:0` and issues real `urllib.request` calls rather than mocking HTTP handlers.
- **Graceful Hardware Degradation:** `AudioPlayer::new()` in `src/player.rs` catches panics from `OutputStream::try_default()` so `tests/player_state_test.rs` runs on headless machines without audio devices.

**What to Mock / Isolate:**
- Avoid hitting external YouTube/iTunes endpoints in unit tests; test scoring, KNN clustering, shuffle invariants, and path sanitization with deterministic local inputs.

**What NOT to Mock:**
- Do not mock `.nomedia` file creation or HTTP 206 byte-range slicing; test them against real local filesystem sandboxes (`./target/test_sandbox` in `tests/storage_isolation_test.rs`) and the live `ChitauriDesktopServer` loopback socket (`tests/test_desktop_app.py`).

## Fixtures and Factories

**Test Data:**
Use helper factory functions for repeatable multi-track fixtures:
```rust
// From tests/player_state_test.rs
fn create_sample_tracks(count: usize) -> Vec<Track> {
    (0..count)
        .map(|i| Track {
            id: format!("track_{}", i),
            title: format!("Track Title {}", i),
            artist: format!("Artist {}", i),
            duration_secs: 180 + (i as u32 * 10),
            duration_formatted: "03:00".to_string(),
            file_path: format!("/storage/emulated/0/Music/ChitauriMusic/track_{}.mp3", i),
            thumbnail_url: "https://example.com/thumb.jpg".to_string(),
            created_at: i as u64,
        })
        .collect()
}
```
In Dart, use `List.generate(...)` or `const TeluguSong(...)` literals (`chitauri_flutter/test/telugu_recommendations_test.dart`, `chitauri_flutter/test/recommendation_ml_engine_test.dart`).

**Location:**
- Fixtures live inline within each test file; there is no shared `test/fixtures/` directory.

## Coverage

**Requirements:** None enforced in CI (`.github/workflows/release.yml` runs `flutter test` without `--coverage` thresholds, and does not run `cargo test` or `tests/test_desktop_app.py`).

**View Coverage:**
```bash
# Flutter / Dart coverage (from chitauri_flutter/)
flutter test --coverage
```

## Test Types

**Unit Tests:**
- **Dart:** Scoring math (`TasteProfiler`), `TuneDna` vector similarity, 6D `AudioFeatureVector` normalization, KNN clustering, and deterministic seeded `randomForestMoodShuffle` (`chitauri_flutter/test/recommendation_ml_engine_test.dart`, `chitauri_flutter/test/telugu_recommendations_test.dart`, `chitauri_flutter/test/tune_dna_recommendations_test.dart`).
- **Rust:** Dual-queue lossless shuffle invariant, repeat-mode state machine, `.nomedia` atomic sentinel creation, and filename traversal sanitization (`tests/player_state_test.rs`, `tests/storage_isolation_test.rs`).

**Integration Tests:**
- **Python Desktop:** End-to-end HTTP server verification in `tests/test_desktop_app.py` covering `/api/stats`, `/api/library`, `/api/downloads/status`, CORS `OPTIONS`, full `200` streaming, RFC 7233 `206 Partial Content` byte ranges (`bytes=0-499`, `bytes=1000-`), and `403` path traversal blocking (`/stream/../../../../windows/win.ini`).
- **Flutter Widget:** Minimal smoke test in `chitauri_flutter/test/widget_test.dart` checking `const ChitauriApp()` instantiation; UI views (`lib/views/*.dart`) and Kotlin services (`ChitauriDownloadService.kt`, `ChitauriPlaybackService.kt`) lack automated widget/instrumentation tests.

**E2E Tests:**
- Not used (no `integration_test/` or Playwright/Appium suite).

## Common Patterns

**Async / HTTP Testing:**
```python
# From tests/test_desktop_app.py
req = urllib.request.Request(
    f"{base_url}/stream/chitauri_test_stream.mp3",
    headers={"Range": "bytes=0-499"},
)
with urllib.request.urlopen(req) as resp:
    body = resp.read()
    assert_test("Range Stream HTTP 206 Partial Content", resp.status == 206)
    assert_test("Range Content-Length 500", int(resp.headers.get("Content-Length")) == 500)
```

**Error / Security Testing:**
```python
# From tests/test_desktop_app.py
traversal_blocked = False
try:
    req = urllib.request.Request(f"{base_url}/stream/../../../../windows/win.ini")
    with urllib.request.urlopen(req) as resp:
        pass
except urllib.error.HTTPError as e:
    if e.code in (403, 404, 400):
        traversal_blocked = True
except Exception:
    traversal_blocked = True
assert_test("Path Traversal /stream/../../../../windows/win.ini Blocked (HTTP 403)", traversal_blocked)
```

**Floating-Point / Tolerance Assertions:**
```dart
// From chitauri_flutter/test/telugu_recommendations_test.dart
final score = profiler.computeSongScore(song);
expect(score, closeTo(0.20, 0.001));
```

---

*Testing analysis: 2026-11-29*
