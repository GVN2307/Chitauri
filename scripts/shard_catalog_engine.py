#!/usr/bin/env python3
"""
Catalog Sharding & Indexing Engine for Chitauri Audio Suite.
Splits massive catalogs (up to 100,000+ tracks) into lean, fast, sub-2MB shards:
  1. Language & Decade Shards (<language>_<decade>[_part<N>].json)
  2. Multi-Dimensional DNA Vibe Clusters (dna_cluster_<vibe_slug>[_part<N>].json)
Generates high-speed manifest.json with SHA-256 ETags and DNA Cluster mappings.
"""

import hashlib
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# Configuration Constants
MAX_SHARD_SIZE_KB = 1500  # Target shard file size ceiling (< 1.5 MB for instant CDN downloads)
MAX_TRACKS_PER_SHARD = 1200  # Max tracks per individual JSON file
CATALOG_DIR = Path("catalog")
FLUTTER_ASSETS_DIR = Path("chitauri_flutter/assets/catalog")

VIBE_CATEGORIES = [
    "High-Energy Mass / Folk",
    "Breezy Melody",
    "Deep Pathos / Heartbreak",
    "Classical / Soulful",
    "Upbeat / Groove",
    "Chill / Late Night",
]

VIBE_SLUGS = {
    "High-Energy Mass / Folk": "mass_folk",
    "Breezy Melody": "breezy_melody",
    "Deep Pathos / Heartbreak": "pathos",
    "Classical / Soulful": "classical",
    "Upbeat / Groove": "upbeat_groove",
    "Chill / Late Night": "chill_lofi",
}


def sanitize_str(s: Optional[str], default: str = "") -> str:
    if not s:
        return default
    # Remove HTML tags and excessive whitespace
    clean = re.sub(r"<[^>]*>", " ", s)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean or default


def normalize_fingerprint(title: str, movie: str, composer: str) -> str:
    t = re.sub(r"[^a-z0-9]", "", title.lower())
    m = re.sub(r"[^a-z0-9]", "", movie.lower())
    c = re.sub(r"[^a-z0-9]", "", composer.lower())
    return f"{t}_{m if m else c}"


def infer_tune_dna(mood: str, year: int = 2000) -> Dict[str, str]:
    m = (mood or "").lower()
    if any(k in m for k in ["mass", "folk", "dappu", "peppy", "party"]):
        return {
            "tempoBucket": "High-Tempo/Mass (>135 BPM)",
            "vibeCategory": "High-Energy Mass / Folk",
            "instrumentation": "Heavy Bass / Percussion",
        }
    if any(k in m for k in ["pathos", "heartbreak", "sad", "breakup"]):
        return {
            "tempoBucket": "Slow (<85 BPM)",
            "vibeCategory": "Deep Pathos / Heartbreak",
            "instrumentation": "Acoustic / Flute / Strings",
        }
    if any(k in m for k in ["classical", "carnatic", "devotional"]):
        return {
            "tempoBucket": "Mid-Groove (85–115 BPM)",
            "vibeCategory": "Classical / Soulful",
            "instrumentation": "Acoustic / Flute / Strings",
        }
    if any(k in m for k in ["synth", "electronic", "dance", "rock", "fast"]):
        return {
            "tempoBucket": "Upbeat (115–135 BPM)",
            "vibeCategory": "Upbeat / Groove",
            "instrumentation": "Electronic / Synth",
        }
    if any(k in m for k in ["chill", "lo-fi", "ambient", "late night", "acoustic"]):
        return {
            "tempoBucket": "Slow (<85 BPM)",
            "vibeCategory": "Chill / Late Night",
            "instrumentation": "Acoustic / Flute / Strings",
        }
    return {
        "tempoBucket": "Mid-Groove (85–115 BPM)",
        "vibeCategory": "Breezy Melody",
        "instrumentation": "Orchestral",
    }


def normalize_song(song: Dict) -> Optional[Dict]:
    title = sanitize_str(song.get("title"))
    movie = sanitize_str(song.get("movie") or song.get("album"), "Cinema Track")
    composer = sanitize_str(song.get("composer"), "Unknown Composer")

    if not title or len(title) < 2:
        return None

    year = song.get("year")
    try:
        year = int(year) if year else 2020
    except (ValueError, TypeError):
        year = 2020

    decade = song.get("decade")
    if not decade:
        decade = f"{(year // 10) * 10}s"

    language = sanitize_str(song.get("language"), "telugu").lower()
    singers = song.get("singers") or []
    if isinstance(singers, str):
        singers = [s.strip() for s in singers.split(",") if s.strip()]

    mood = sanitize_str(song.get("mood"), "Melody")
    pop = song.get("popularity", 80)
    try:
        pop = max(10, min(99, int(pop)))
    except (ValueError, TypeError):
        pop = 80

    # Ensure Tune DNA is populated
    dna = infer_tune_dna(mood, year)
    tempo_bucket = song.get("tempoBucket") or dna["tempoBucket"]
    vibe_category = song.get("vibeCategory") or dna["vibeCategory"]
    instrumentation = song.get("instrumentation") or dna["instrumentation"]

    # Generate deterministic ID if missing
    sid = song.get("id")
    if not sid:
        fp = normalize_fingerprint(title, movie, composer)
        sid = f"{language[:3]}_{year}_{fp[:12]}"

    return {
        "id": sid,
        "title": title,
        "movie": movie,
        "year": year,
        "decade": decade,
        "composer": composer,
        "singers": singers,
        "mood": mood,
        "popularity": pop,
        "language": language,
        "bannerUrl": song.get("bannerUrl"),
        "tempoBucket": tempo_bucket,
        "vibeCategory": vibe_category,
        "instrumentation": instrumentation,
        "bpm": song.get("bpm"),
        "energyLevel": song.get("energyLevel"),
    }


class CatalogShardingEngine:
    def __init__(self, catalog_dir: Path = CATALOG_DIR):
        self.catalog_dir = catalog_dir
        self.catalog_dir.mkdir(parents=True, exist_ok=True)

    def load_existing_catalog(self) -> List[Dict]:
        """Loads and deduplicates all songs from existing catalog JSON files."""
        all_songs: List[Dict] = []
        seen_fingerprints: Set[str] = set()

        for json_file in sorted(self.catalog_dir.glob("*.json")):
            if json_file.name in ["manifest.json", "composers.json"]:
                continue
            # Skip existing generated DNA cluster files when reloading base catalog
            if json_file.name.startswith("dna_cluster_"):
                continue

            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                if not isinstance(data, list):
                    continue
                for item in data:
                    norm = normalize_song(item)
                    if not norm:
                        continue
                    fp = normalize_fingerprint(norm["title"], norm["movie"], norm["composer"])
                    if fp not in seen_fingerprints:
                        seen_fingerprints.add(fp)
                        all_songs.append(norm)
            except Exception as e:
                print(f"Error loading {json_file.name}: {e}")

        print(f"Loaded {len(all_songs)} unique baseline songs from existing catalog files.")
        return all_songs

    def shard_and_write(self, songs: List[Dict], output_assets: bool = True) -> Dict:
        """
        Shards song list into:
          1. Language & Decade shards (partitioned into part1, part2 if > MAX_TRACKS_PER_SHARD)
          2. DNA Vibe Cluster shards
        Generates master manifest.json with ETags.
        """
        deduped: List[Dict] = []
        seen: Set[str] = set()
        for s in songs:
            norm = normalize_song(s)
            if not norm:
                continue
            fp = normalize_fingerprint(norm["title"], norm["movie"], norm["composer"])
            if fp not in seen:
                seen.add(fp)
                deduped.append(norm)

        total_count = len(deduped)
        print(f"Beginning sharding for {total_count} normalized songs...")

        # 1. Group by (language, decade)
        lang_decade_groups: Dict[Tuple[str, str], List[Dict]] = {}
        # 2. Group by DNA Vibe Category
        vibe_groups: Dict[str, List[Dict]] = {}

        languages_present: Set[str] = set()
        for s in deduped:
            lang = s["language"]
            dec = s["decade"]
            vibe = s["vibeCategory"]

            languages_present.add(lang)
            key = (lang, dec)
            lang_decade_groups.setdefault(key, []).append(s)
            vibe_groups.setdefault(vibe, []).append(s)

        manifest_shards: Dict[str, Dict] = {}
        manifest_clusters: Dict[str, Dict] = {}

        # Clean old shards in catalog directory
        for old_file in self.catalog_dir.glob("*.json"):
            if old_file.name in ["composers.json"]:
                continue
            # Keep base files if needed or clean up cluster/part files
            if old_file.name.startswith("dna_cluster_") or "_part" in old_file.name:
                try:
                    old_file.unlink()
                except OSError:
                    pass

        # Write Language & Decade Shards
        for (lang, decade), group_songs in sorted(lang_decade_groups.items()):
            # Sort songs by popularity desc
            group_songs.sort(key=lambda x: x["popularity"], reverse=True)
            chunk_count = math.ceil(len(group_songs) / MAX_TRACKS_PER_SHARD)

            for part_idx in range(chunk_count):
                chunk = group_songs[part_idx * MAX_TRACKS_PER_SHARD : (part_idx + 1) * MAX_TRACKS_PER_SHARD]
                if chunk_count == 1:
                    filename = f"{lang}_{decade}.json"
                    shard_id = f"{lang}_{decade}"
                else:
                    filename = f"{lang}_{decade}_part{part_idx + 1}.json"
                    shard_id = f"{lang}_{decade}_part{part_idx + 1}"

                file_path = self.catalog_dir / filename
                payload = json.dumps(chunk, ensure_ascii=False, indent=2)
                file_path.write_text(payload, encoding="utf-8")

                size_kb = round(len(payload.encode("utf-8")) / 1024, 1)
                sha256_short = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]

                # Extract top composers for this shard
                composer_counts: Dict[str, int] = {}
                for s in chunk:
                    c = s["composer"]
                    composer_counts[c] = composer_counts.get(c, 0) + 1
                top_composers = [c for c, _ in sorted(composer_counts.items(), key=lambda x: x[1], reverse=True)[:5]]

                manifest_shards[shard_id] = {
                    "file": filename,
                    "type": "decade_shard",
                    "language": lang,
                    "decade": decade,
                    "count": len(chunk),
                    "size_kb": size_kb,
                    "sha256_short": sha256_short,
                    "top_composers": top_composers,
                }

        # Write DNA Vibe Cluster Shards
        for vibe, v_songs in sorted(vibe_groups.items()):
            v_songs.sort(key=lambda x: x["popularity"], reverse=True)
            slug = VIBE_SLUGS.get(vibe, re.sub(r"[^a-z0-9]", "_", vibe.lower()))
            chunk_count = math.ceil(len(v_songs) / MAX_TRACKS_PER_SHARD)
            cluster_shard_files: List[str] = []

            for part_idx in range(chunk_count):
                chunk = v_songs[part_idx * MAX_TRACKS_PER_SHARD : (part_idx + 1) * MAX_TRACKS_PER_SHARD]
                if chunk_count == 1:
                    filename = f"dna_cluster_{slug}.json"
                    shard_id = f"dna_{slug}"
                else:
                    filename = f"dna_cluster_{slug}_part{part_idx + 1}.json"
                    shard_id = f"dna_{slug}_part{part_idx + 1}"

                file_path = self.catalog_dir / filename
                payload = json.dumps(chunk, ensure_ascii=False, indent=2)
                file_path.write_text(payload, encoding="utf-8")

                size_kb = round(len(payload.encode("utf-8")) / 1024, 1)
                sha256_short = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]

                composer_counts = {}
                for s in chunk:
                    c = s["composer"]
                    composer_counts[c] = composer_counts.get(c, 0) + 1
                top_composers = [c for c, _ in sorted(composer_counts.items(), key=lambda x: x[1], reverse=True)[:5]]

                manifest_shards[shard_id] = {
                    "file": filename,
                    "type": "dna_cluster",
                    "language": "all",
                    "vibe_category": vibe,
                    "count": len(chunk),
                    "size_kb": size_kb,
                    "sha256_short": sha256_short,
                    "top_composers": top_composers,
                }
                cluster_shard_files.append(filename)

            manifest_clusters[vibe] = {
                "vibe_category": vibe,
                "slug": slug,
                "shards": cluster_shard_files,
                "total_tracks": len(v_songs),
                "primary_tempo": v_songs[0]["tempoBucket"] if v_songs else "Mid-Groove (85–115 BPM)",
            }

        # Build Master Manifest
        manifest = {
            "version": "4.2.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_songs": total_count,
            "languages": sorted(list(languages_present)),
            "shards": manifest_shards,
            "clusters": manifest_clusters,
        }

        manifest_path = self.catalog_dir / "manifest.json"
        manifest_payload = json.dumps(manifest, ensure_ascii=False, indent=2)
        manifest_path.write_text(manifest_payload, encoding="utf-8")
        print(f"Generated master manifest.json with {len(manifest_shards)} shards and {len(manifest_clusters)} DNA clusters.")

        # Sync base assets to Flutter assets directory if requested
        if output_assets and FLUTTER_ASSETS_DIR.exists():
            FLUTTER_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            (FLUTTER_ASSETS_DIR / "manifest.json").write_text(manifest_payload, encoding="utf-8")
            # Sync language decade files to assets for the bundled offline core
            for sid, meta in manifest_shards.items():
                if meta["type"] == "decade_shard":
                    src = self.catalog_dir / meta["file"]
                    dst = FLUTTER_ASSETS_DIR / meta["file"]
                    dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            print("Successfully synced core catalog assets to Flutter bundled directory.")

        return manifest


def main():
    engine = CatalogShardingEngine()
    songs = engine.load_existing_catalog()
    engine.shard_and_write(songs)
    print("Catalog Sharding & Indexing completed successfully.")


if __name__ == "__main__":
    main()
