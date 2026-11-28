import json
from pathlib import Path
import re

DECADES = ['1970s', '1980s', '1990s', '2000s', '2010s', '2020s']
VALID_MOODS = {'Melody', 'Mass / Folk', 'Romantic', 'Classical', 'Peppy'}

def verify_dir(base: Path):
    print(f"\n--- Verifying {base} ---")
    total_tracks = 0
    all_composers = set()
    errors = []

    for d in DECADES:
        p = base / f"hindi_{d}.json"
        if not p.exists():
            errors.append(f"Missing file: {p}")
            continue

        tracks = json.loads(p.read_text(encoding="utf-8"))
        print(f"  [{d}] {len(tracks)} tracks")
        total_tracks += len(tracks)

        for idx, t in enumerate(tracks):
            tid = t.get("id", "")
            title = t.get("title", "")
            movie = t.get("movie", "")
            year = t.get("year")
            decade = t.get("decade")
            composer = t.get("composer", "")
            singers = t.get("singers", [])
            mood = t.get("mood", "")
            popularity = t.get("popularity")
            lang = t.get("language")
            banner = t.get("bannerUrl")

            if not tid.startswith(f"hin_{year}_"):
                errors.append(f"[{d} #{idx}] Invalid ID: {tid}")
            if not title or any(c in title for c in "[]{}|"):
                errors.append(f"[{d} #{idx}] Markup in title: {title}")
            if re.search(r"\b(soundtrack|ost)\b|\(ost\)", title, re.IGNORECASE):
                errors.append(f"[{d} #{idx}] OST in title: {title}")
            if title.strip().isdigit():
                errors.append(f"[{d} #{idx}] Numerical title: {title}")
            if not movie:
                errors.append(f"[{d} #{idx}] Missing movie")
            if not isinstance(year, int) or year < 1960 or year > 2030:
                errors.append(f"[{d} #{idx}] Invalid year: {year}")
            if decade != d:
                errors.append(f"[{d} #{idx}] Decade mismatch: {decade} != {d}")
            if not composer or len(composer) < 3:
                errors.append(f"[{d} #{idx}] Invalid composer: {composer}")
            else:
                all_composers.add(composer)
            if not singers or not isinstance(singers, list):
                errors.append(f"[{d} #{idx}] Missing singers: {singers}")
            else:
                for s in singers:
                    if any(c in s for c in "[]{}|"):
                        errors.append(f"[{d} #{idx}] Markup in singer: {s}")
            if mood not in VALID_MOODS:
                errors.append(f"[{d} #{idx}] Invalid mood: {mood}")
            if not isinstance(popularity, int) or not (50 <= popularity <= 100):
                errors.append(f"[{d} #{idx}] Invalid pop: {popularity}")
            if lang != "hindi":
                errors.append(f"[{d} #{idx}] Invalid lang: {lang}")
            if banner is not None:
                errors.append(f"[{d} #{idx}] Invalid bannerUrl: {banner}")

    manifest_p = base / "manifest.json"
    if manifest_p.exists():
        manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
        for d in DECADES:
            s_key = f"hindi_{d}"
            if s_key not in manifest.get("shards", {}):
                errors.append(f"Missing shard key {s_key} in manifest")
            else:
                sc = manifest["shards"][s_key].get("track_count")
                # find actual count
                actual_c = len(json.loads((base / f"hindi_{d}.json").read_text(encoding="utf-8")))
                if sc != actual_c:
                    errors.append(f"Manifest track_count mismatch for {s_key}: {sc} != {actual_c}")

    composers_p = base / "composers.json"
    if composers_p.exists():
        c_data = json.loads(composers_p.read_text(encoding="utf-8"))
        hindi_comp = c_data.get("hindi", [])
        print(f"  Canonical Hindi composers in composers.json: {len(hindi_comp)}")

    print(f"  Total Tracks: {total_tracks}")
    print(f"  Total Unique Composers: {len(all_composers)}")
    if errors:
        print(f"  [FAIL] {len(errors)} errors found:")
        for e in errors[:15]:
            print(f"    - {e}")
        return False
    print(f"  [PASS] 100% Validated with 0 errors!")
    return True

if __name__ == "__main__":
    ok1 = verify_dir(Path("catalog"))
    ok2 = verify_dir(Path("chitauri_flutter/assets/catalog"))
    if ok1 and ok2:
        print("\n=== ALL HINDI SHARDS PASSED ZERO-ILLUSION AUDIT ===")
    else:
        sys.exit(1)
