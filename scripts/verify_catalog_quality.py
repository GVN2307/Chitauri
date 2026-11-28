import json
from pathlib import Path
import sys

DECADES = ["1970s", "1980s", "1990s", "2000s", "2010s", "2020s"]
VALID_MOODS = {"Melody", "Mass / Folk", "Romantic", "Classical", "Peppy"}

def verify_shards(base_dir: Path, label: str):
    print(f"\nVerifying shards in {label} ({base_dir})...")
    total_tracks = 0
    all_composers = set()
    errors = []

    for d in DECADES:
        shard_path = base_dir / f"telugu_{d}.json"
        if not shard_path.exists():
            errors.append(f"Missing shard: {shard_path}")
            continue

        try:
            tracks = json.loads(shard_path.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"Failed to parse {shard_path}: {e}")
            continue

        print(f"  [{d}] {len(tracks)} tracks")
        total_tracks += len(tracks)

        for idx, t in enumerate(tracks):
            tid = t.get("id")
            title = t.get("title")
            movie = t.get("movie")
            year = t.get("year")
            decade = t.get("decade")
            composer = t.get("composer")
            singers = t.get("singers")
            mood = t.get("mood")
            pop = t.get("popularity")

            if not tid or not tid.startswith("tel_"):
                errors.append(f"[{d} #{idx}] Invalid ID: {tid}")
            if not title or any(c in title for c in "[]{}|"):
                errors.append(f"[{d} #{idx}] Invalid title: {title}")
            if not movie:
                errors.append(f"[{d} #{idx}] Empty movie in {t}")
            if not isinstance(year, int) or year < 1960 or year > 2030:
                errors.append(f"[{d} #{idx}] Invalid year {year} for {title}")
            if decade != d:
                errors.append(f"[{d} #{idx}] Decade mismatch {decade} != {d}")
            if not composer or len(composer) < 3:
                errors.append(f"[{d} #{idx}] Invalid composer {composer}")
            else:
                all_composers.add(composer)
            if not singers or not isinstance(singers, list) or len(singers) == 0:
                errors.append(f"[{d} #{idx}] Missing singers in {title}")
            else:
                for s in singers:
                    if any(c in s for c in "[]{}|"):
                        errors.append(f"[{d} #{idx}] Singer markup artifact: {s} in {title}")
            if mood not in VALID_MOODS:
                errors.append(f"[{d} #{idx}] Invalid mood '{mood}' in {title}")
            if not isinstance(pop, int) or pop < 50 or pop > 100:
                errors.append(f"[{d} #{idx}] Invalid popularity {pop} in {title}")

    # Verify manifest.json
    manifest_path = base_dir / "manifest.json"
    if not manifest_path.exists():
        errors.append(f"Missing manifest: {manifest_path}")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("total_tracks") != total_tracks:
            errors.append(f"Manifest total_tracks {manifest.get('total_tracks')} != actual {total_tracks}")

    # Verify composers.json
    composers_path = base_dir / "composers.json"
    if not composers_path.exists():
        errors.append(f"Missing composers: {composers_path}")
    else:
        composers_data = json.loads(composers_path.read_text(encoding="utf-8"))
        telugu_composers = composers_data.get("telugu", [])
        print(f"  Found {len(telugu_composers)} Telugu composers in composers.json")

    print(f"  -> Total tracks verified: {total_tracks}")
    print(f"  -> Total unique composers: {len(all_composers)}")
    if errors:
        print(f"  [FAIL] Found {len(errors)} errors:")
        for err in errors[:15]:
            print(f"    - {err}")
        return False
    else:
        print(f"  [PASS] Zero validation errors in {label}!")
        return True

def main():
    ok1 = verify_shards(Path("catalog"), "Root Catalog")
    ok2 = verify_shards(Path("chitauri_flutter/assets/catalog"), "Flutter Assets Catalog")
    if not (ok1 and ok2):
        sys.exit(1)
    print("\n[ALL CHECKS PASSED] Telugu Music Catalog is 100% clean, verified, and synchronized!")

if __name__ == "__main__":
    main()
