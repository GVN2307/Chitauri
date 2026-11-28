"""Chitauri Desktop Recommendation, Rhythm-DNA, KNN & Random Forest Engine.

Maintains 1:1 algorithmic parity with the mobile Flutter engine:
- Loads authentic regional shards (Telugu, Tamil, Malayalam, Kannada, Hindi)
- Fetches live iTunes Open Catalog slices (including English deep-offset anti-crowd)
- Scores tracks with TasteProfiler (TuneSim + Composer + Singer + Decade + Gaussian Rarity)
- Clusters moods with 6D AudioFeatureVector KNN Euclidean distance
- Shuffles & explores with a 12-tree Random Forest ensemble
"""

from __future__ import annotations

import json
import math
import random
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any


REGIONAL_LANGUAGES = ("telugu", "tamil", "malayalam", "kannada", "hindi")
DECADES = ("1970s", "1980s", "1990s", "2000s", "2010s", "2020s")

_NOISE_TITLE_RE = re.compile(
    r"\b(top\s*\d+|\d+\s*years?|\d+\s*biggest|interview|trailer|teaser|review|box\s*office|re-release|remembers?)\b",
    re.IGNORECASE,
)
_FLUFF_PARENS_RE = re.compile(
    r"\((full\s+video|lyric\s+video|official|audio|video|lyrical|hd|4k|song|audio\s+song)[^)]*\)",
    re.IGNORECASE,
)
_FLUFF_BRACKETS_RE = re.compile(
    r"\[(full\s+video|lyric\s+video|official|audio|video|lyrical|hd|4k|song|audio\s+song)[^\]]*\]",
    re.IGNORECASE,
)
_FLUFF_WORDS_RE = re.compile(
    r"\b(full\s+video\s+song|lyric\s+video|official\s+video|video\s+song|audio\s+song|lyrical\s+song)\b",
    re.IGNORECASE,
)


def normalize_text_key(text: str) -> str:
    clean = (text or "").lower()
    clean = _FLUFF_PARENS_RE.sub("", clean)
    clean = _FLUFF_BRACKETS_RE.sub("", clean)
    clean = _FLUFF_WORDS_RE.sub("", clean)
    return re.sub(r"[^a-z0-9]", "", clean).strip()


def infer_tune_dna(mood: str, genre: str = "") -> dict[str, str]:
    m = (mood or "").lower()
    g = (genre or "").lower()
    if any(k in m for k in ("mass", "folk", "dappu", "peppy", "party")):
        return {
            "tempoBucket": "High-Tempo/Mass (>135 BPM)",
            "vibeCategory": "High-Energy Mass / Folk",
            "instrumentation": "Heavy Bass / Percussion",
        }
    if any(k in m for k in ("pathos", "heartbreak", "sad", "breakup")):
        return {
            "tempoBucket": "Slow (<85 BPM)",
            "vibeCategory": "Deep Pathos / Heartbreak",
            "instrumentation": "Acoustic / Flute / Strings",
        }
    if any(k in m for k in ("classical", "carnatic", "devotional")):
        return {
            "tempoBucket": "Mid-Groove (85–115 BPM)",
            "vibeCategory": "Classical / Soulful",
            "instrumentation": "Acoustic / Flute / Strings",
        }
    if any(k in m for k in ("synth", "electronic")) or any(k in g for k in ("synth", "dance", "pop", "rock")):
        return {
            "tempoBucket": "Upbeat (115–135 BPM)",
            "vibeCategory": "Upbeat / Groove",
            "instrumentation": "Electronic / Synth",
        }
    if any(k in m for k in ("chill", "lo-fi", "ambient", "late night", "acoustic")) or "r&b" in g:
        return {
            "tempoBucket": "Slow (<85 BPM)",
            "vibeCategory": "Chill / Late Night",
            "instrumentation": "Acoustic / Flute / Strings",
        }
    return {
        "tempoBucket": "Mid-Groove (85–115 BPM)",
        "vibeCategory": "Breezy Melody",
        "instrumentation": "Acoustic / Flute / Strings",
    }


def _dna_similarity(a: dict[str, str], b: dict[str, str]) -> float:
    sim = 0.0
    va, vb = a.get("vibeCategory", ""), b.get("vibeCategory", "")
    if va == vb:
        sim += 0.50
    elif (
        ("Melody" in va or "Soulful" in va) and ("Melody" in vb or "Soulful" in vb)
        or ("Mass" in va or "Groove" in va) and ("Mass" in vb or "Groove" in vb)
        or ("Chill" in va or "Pathos" in va) and ("Chill" in vb or "Pathos" in vb)
    ):
        sim += 0.25

    ta, tb = a.get("tempoBucket", ""), b.get("tempoBucket", "")
    if ta == tb:
        sim += 0.30
    else:
        buckets = [
            "Slow (<85 BPM)",
            "Mid-Groove (85–115 BPM)",
            "Upbeat (115–135 BPM)",
            "High-Tempo/Mass (>135 BPM)",
        ]
        if ta in buckets and tb in buckets and abs(buckets.index(ta) - buckets.index(tb)) == 1:
            sim += 0.15

    if a.get("instrumentation") == b.get("instrumentation"):
        sim += 0.20
    else:
        sim += 0.05
    return max(0.0, min(1.0, sim))


def song_feature_vector(song: dict[str, Any]) -> tuple[float, float, float, float, float, float]:
    """Extract normalized 6D AudioFeatureVector (bpm, energy, valence, acoustic, era, pop)."""
    bpm = song.get("bpm") or 0
    if not bpm or bpm <= 0:
        tb = song.get("tempoBucket", "")
        if "Slow" in tb:
            bpm = 72.0
        elif "Mid-Groove" in tb:
            bpm = 100.0
        elif "Upbeat" in tb:
            bpm = 125.0
        elif "High-Tempo" in tb or "Mass" in tb:
            bpm = 148.0
        else:
            bpm = 100.0
    bpm_norm = max(0.2, min(1.0, float(bpm) / 180.0))

    mood = (song.get("mood") or "").lower()
    energy = song.get("energyLevel")
    if energy is None:
        if any(k in mood for k in ("mass", "folk", "peppy", "party")):
            energy = 0.92
        elif any(k in mood for k in ("pathos", "sad", "heartbreak")):
            energy = 0.28
        elif "classical" in mood:
            energy = 0.55
        elif any(k in mood for k in ("romantic", "melody")):
            energy = 0.50
        else:
            energy = 0.60
    energy = max(0.0, min(1.0, float(energy)))

    if any(k in mood for k in ("peppy", "party", "romantic")):
        valence = 0.85
    elif any(k in mood for k in ("mass", "folk")):
        valence = 0.78
    elif "melody" in mood:
        valence = 0.65
    elif "classical" in mood:
        valence = 0.58
    elif any(k in mood for k in ("pathos", "sad", "heartbreak")):
        valence = 0.20
    else:
        valence = 0.50

    inst = song.get("instrumentation") or ""
    if "Acoustic" in inst or "Flute" in inst:
        acoustic = 0.90
    elif "Orchestral" in inst:
        acoustic = 0.65
    elif "Heavy Bass" in inst:
        acoustic = 0.30
    elif "Electronic" in inst or "Synth" in inst:
        acoustic = 0.15
    else:
        acoustic = 0.50

    year = int(song.get("year") or 2000)
    era = max(0.0, min(1.0, (year - 1970) / 55.0))
    pop = max(0.0, min(1.0, float(song.get("popularity") or 65) / 100.0))
    return (bpm_norm, energy, valence, acoustic, era, pop)


def vector_distance(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    weights = (0.25, 0.25, 0.20, 0.15, 0.10, 0.05)
    return math.sqrt(sum(w * ((x - y) ** 2) for w, x, y in zip(weights, a, b)))


MOOD_CENTROIDS: dict[str, tuple[float, float, float, float, float, float]] = {
    "breezyMelody": (0.55, 0.45, 0.70, 0.85, 0.65, 0.80),
    "massEnergy": (0.88, 0.95, 0.85, 0.20, 0.75, 0.85),
    "chillLofi": (0.40, 0.32, 0.45, 0.80, 0.85, 0.75),
    "deepPathos": (0.38, 0.25, 0.18, 0.88, 0.50, 0.78),
    "retroGold": (0.52, 0.48, 0.62, 0.90, 0.25, 0.88),
    "upbeatParty": (0.75, 0.85, 0.90, 0.25, 0.70, 0.82),
}

MOOD_METADATA: dict[str, tuple[str, str]] = {
    "breezyMelody": ("Breezy Melodies", "Gentle acoustic flutes, strings & morning harmony"),
    "massEnergy": ("High-Voltage Mass", "Pounding bass, fast percussion & infectious adrenaline"),
    "chillLofi": ("Late Night Chill", "Soothing midnight ambient, soft vocals & lo-fi warmth"),
    "deepPathos": ("Soulful Pathos", "Deep emotional violins, heartfelt lyrics & nostalgia"),
    "retroGold": ("Retro Golden Era", "Timeless 70s & 80s tape warmth and orchestral classics"),
    "upbeatParty": ("Peppy Pop & Dance", "Infectious rhythms, upbeat hooks & feel-good vibes"),
}


class DesktopRecommendationEngine:
    """Loads authentic catalog shards, maintains TasteProfiler, and runs ML ranking."""

    def __init__(self, catalog_dirs: list[Path], state_dir: Path):
        self.catalog_dirs = catalog_dirs
        self.state_dir = state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.profile_file = self.state_dir / "user_taste_profile.json"
        self.open_cache_file = self.state_dir / "open_catalog_cache.json"

        self.all_songs: list[dict[str, Any]] = []
        self.songs_by_id: dict[str, dict[str, Any]] = {}
        self.session_impressions: dict[str, int] = {}
        self.seen_ring_buffer: list[str] = []
        self.seen_set: set[str] = set()

        self.raw_composer_counts: dict[str, int] = {}
        self.raw_singer_counts: dict[str, int] = {}
        self.raw_decade_counts: dict[str, int] = {}
        self.raw_vibe_counts: dict[str, int] = {}

        self.downloaded_ids: set[str] = set()
        self.downloaded_title_keys: set[str] = set()
        self.downloaded_fingerprints: set[str] = set()

        self._forest_trees = self._build_forest_trees()
        self._load_taste_profile()
        self._load_catalog()

    def _build_forest_trees(self) -> list[dict[str, Any]]:
        rng = random.Random(1337)
        features = ("energy", "valence", "era", "rarity", "balanced")
        trees = []
        for i in range(12):
            trees.append({
                "id": i,
                "bpm_th": 0.45 + rng.random() * 0.35,
                "energy_th": 0.30 + rng.random() * 0.45,
                "valence_th": 0.30 + rng.random() * 0.45,
                "prioritize_era": rng.choice((True, False)),
                "feature": features[i % len(features)],
            })
        return trees

    def _load_taste_profile(self) -> None:
        if not self.profile_file.exists():
            return
        try:
            data = json.loads(self.profile_file.read_text(encoding="utf-8"))
            self.raw_composer_counts = {str(k): int(v) for k, v in (data.get("composerCounts") or {}).items()}
            self.raw_singer_counts = {str(k): int(v) for k, v in (data.get("singerCounts") or {}).items()}
            self.raw_decade_counts = {str(k): int(v) for k, v in (data.get("decadeCounts") or {}).items()}
            self.raw_vibe_counts = {str(k): int(v) for k, v in (data.get("vibeCounts") or {}).items()}
            self.downloaded_ids = set(str(x) for x in (data.get("downloadedSongIds") or []))
            self.downloaded_title_keys = set(str(x) for x in (data.get("downloadedTitleKeys") or []))
            self.downloaded_fingerprints = set(str(x) for x in (data.get("downloadedFingerprints") or []))
        except Exception as exc:
            print(f"Taste profile load warning: {exc}")

    def _persist_taste_profile(self) -> None:
        try:
            payload = {
                "composerCounts": self.raw_composer_counts,
                "singerCounts": self.raw_singer_counts,
                "decadeCounts": self.raw_decade_counts,
                "vibeCounts": self.raw_vibe_counts,
                "downloadedSongIds": sorted(self.downloaded_ids),
                "downloadedTitleKeys": sorted(self.downloaded_title_keys),
                "downloadedFingerprints": sorted(self.downloaded_fingerprints),
                "lastUpdated": datetime.utcnow().isoformat(),
            }
            self.profile_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as exc:
            print(f"Taste profile save warning: {exc}")

    def reset_taste_profile(self) -> None:
        self.raw_composer_counts.clear()
        self.raw_singer_counts.clear()
        self.raw_decade_counts.clear()
        self.raw_vibe_counts.clear()
        self.session_impressions.clear()
        self.seen_ring_buffer.clear()
        self.seen_set.clear()
        self._persist_taste_profile()

    def sync_library_tracks(self, tracks: list[dict[str, Any]]) -> None:
        for t in tracks:
            tid = str(t.get("id") or "")
            title = str(t.get("title") or "")
            artist = str(t.get("artist") or "")
            if tid:
                self.downloaded_ids.add(tid)
            tk = normalize_text_key(title)
            if tk:
                self.downloaded_title_keys.add(tk)
            ak = normalize_text_key(artist)
            if tk:
                self.downloaded_fingerprints.add(f"{tk}_{ak}")

    def _normalize_song(self, item: dict[str, Any]) -> dict[str, Any] | None:
        sid = str(item.get("id") or "").strip()
        title = str(item.get("title") or "").strip()
        if not sid or not title or len(title) <= 2 or len(title) > 85:
            return None
        if _NOISE_TITLE_RE.search(title):
            return None
        movie = str(item.get("movie") or "").strip()
        composer = str(item.get("composer") or "").strip()
        mood = str(item.get("mood") or "Melody").strip()
        year = int(item.get("year") or 2000)
        decade = str(item.get("decade") or f"{(year // 10) * 10}s")
        dna = infer_tune_dna(mood)
        tempo_bucket = item.get("tempoBucket") or dna["tempoBucket"]
        vibe_cat = item.get("vibeCategory") or dna["vibeCategory"]
        inst = item.get("instrumentation") or dna["instrumentation"]
        singers = [str(s) for s in (item.get("singers") or []) if str(s).strip()]
        fp = f"{normalize_text_key(title)}_{normalize_text_key(movie or composer)}"
        song = {
            "id": sid,
            "title": title,
            "movie": movie,
            "year": year,
            "decade": decade,
            "composer": composer,
            "singers": singers,
            "mood": mood,
            "popularity": int(item.get("popularity") or 65),
            "language": str(item.get("language") or "telugu").lower(),
            "bannerUrl": item.get("bannerUrl"),
            "tempoBucket": tempo_bucket,
            "vibeCategory": vibe_cat,
            "instrumentation": inst,
            "bpm": item.get("bpm"),
            "energyLevel": item.get("energyLevel"),
            "fingerprint": fp,
            "dedupeKey": f"{normalize_text_key(title)}_{normalize_text_key(movie)}",
        }
        song["_vec"] = song_feature_vector(song)
        return song

    def _load_catalog(self) -> None:
        seen_fp: set[str] = set()
        loaded: list[dict[str, Any]] = []

        catalog_root = next((d for d in self.catalog_dirs if d.exists()), None)
        if catalog_root:
            for lang in REGIONAL_LANGUAGES:
                for dec in DECADES:
                    shard = catalog_root / f"{lang}_{dec}.json"
                    if not shard.exists():
                        continue
                    try:
                        entries = json.loads(shard.read_text(encoding="utf-8"))
                        for raw in entries:
                            if not isinstance(raw, dict):
                                continue
                            s = self._normalize_song(raw)
                            if s and s["fingerprint"] not in seen_fp:
                                seen_fp.add(s["fingerprint"])
                                loaded.append(s)
                    except Exception:
                        continue

        if self.open_cache_file.exists():
            try:
                cached = json.loads(self.open_cache_file.read_text(encoding="utf-8"))
                for raw in cached:
                    s = self._normalize_song(raw)
                    if s and s["fingerprint"] not in seen_fp:
                        seen_fp.add(s["fingerprint"])
                        loaded.append(s)
            except Exception:
                pass

        self.all_songs = loaded
        self.songs_by_id = {s["id"]: s for s in loaded}

    def fetch_live_open_catalog_slice(self, language: str = "english", offset: int = 0) -> int:
        """Fetch live tracks from Apple iTunes public Search API (free, keyless, 600x600 art)."""
        lang = (language or "english").lower().strip()
        queries: list[tuple[str, str, str]] = []
        if lang in ("english", "all"):
            queries.extend([
                ("US", "Pop Hits", "english"),
                ("US", "Synthwave", "english"),
                ("US", "Acoustic Chill", "english"),
                ("US", "Classic Rock 80s", "english"),
            ])
        if lang in ("telugu", "all"):
            queries.append(("IN", "Telugu Melody Songs", "telugu"))
        if lang in ("tamil", "all"):
            queries.append(("IN", "Tamil Melody Songs", "tamil"))
        if lang in ("hindi", "all"):
            queries.append(("IN", "Hindi Melody Songs", "hindi"))
        if lang == "malayalam":
            queries.append(("IN", "Malayalam Hits", "malayalam"))
        if lang == "kannada":
            queries.append(("IN", "Kannada Hits", "kannada"))

        seen_fp = {s["fingerprint"] for s in self.all_songs}
        added: list[dict[str, Any]] = []

        for country, term, item_lang in queries:
            q_offset = (20 + (int(time.time() * 1000) % 160)) if (item_lang == "english" and offset == 0) else offset
            url = (
                f"https://itunes.apple.com/search?term={urllib.parse.quote(term)}"
                f"&country={country}&media=music&entity=song&limit=25&offset={q_offset}"
            )
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Chitauri/4.2"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                for r in payload.get("results") or []:
                    tid = str(r.get("trackId") or "").strip()
                    title = str(r.get("trackName") or "").strip()
                    artist = str(r.get("artistName") or "").strip()
                    album = str(r.get("collectionName") or artist).strip()
                    if not tid or not title or not artist:
                        continue
                    rel_date = str(r.get("releaseDate") or "2020")
                    try:
                        year = int(rel_date[:4])
                    except Exception:
                        year = 2020
                    year = max(1970, min(2026, year))
                    art = str(r.get("artworkUrl100") or "").replace("100x100bb", "600x600bb")
                    genre = str(r.get("primaryGenreName") or "Pop")
                    raw = {
                        "id": f"itunes_{tid}",
                        "title": title,
                        "movie": album,
                        "year": year,
                        "decade": f"{(year // 10) * 10}s",
                        "composer": artist,
                        "singers": [artist],
                        "mood": genre,
                        "popularity": 72,
                        "language": item_lang,
                        "bannerUrl": art or None,
                    }
                    s = self._normalize_song(raw)
                    if s and s["fingerprint"] not in seen_fp:
                        seen_fp.add(s["fingerprint"])
                        self.all_songs.append(s)
                        self.songs_by_id[s["id"]] = s
                        added.append(raw)
            except Exception:
                continue

        if added:
            try:
                existing_open = []
                if self.open_cache_file.exists():
                    existing_open = json.loads(self.open_cache_file.read_text(encoding="utf-8"))
                merged = (added + existing_open)[:400]
                self.open_cache_file.write_text(json.dumps(merged), encoding="utf-8")
            except Exception:
                pass
        return len(added)

    @property
    def is_cold_start(self) -> bool:
        return not self.downloaded_ids and not self.raw_composer_counts

    def _normalized_weights(self, raw: dict[str, int]) -> dict[str, float]:
        if not raw:
            return {}
        m = max(1, max(raw.values()))
        return {k: min(1.0, v / m) for k, v in raw.items()}

    def record_song_interaction(self, song: dict[str, Any] | None = None, title: str = "", artist: str = "", song_id: str = "", downloaded: bool = False) -> None:
        if song:
            sid = song["id"]
            stitle = song["title"]
            fp = song["fingerprint"]
            comp = song.get("composer") or ""
            if comp:
                self.raw_composer_counts[comp] = self.raw_composer_counts.get(comp, 0) + (2 if downloaded else 1)
            for singer in song.get("singers") or []:
                if singer:
                    self.raw_singer_counts[singer] = self.raw_singer_counts.get(singer, 0) + (2 if downloaded else 1)
            dec = song.get("decade") or ""
            if dec:
                self.raw_decade_counts[dec] = self.raw_decade_counts.get(dec, 0) + (2 if downloaded else 1)
            vibe = song.get("vibeCategory") or ""
            if vibe:
                self.raw_vibe_counts[vibe] = self.raw_vibe_counts.get(vibe, 0) + (2 if downloaded else 1)
            if downloaded:
                self.downloaded_ids.add(sid)
                self.downloaded_title_keys.add(normalize_text_key(stitle))
                self.downloaded_fingerprints.add(fp)
        else:
            if downloaded and song_id:
                self.downloaded_ids.add(song_id)
            if title:
                tk = normalize_text_key(title)
                if downloaded:
                    self.downloaded_title_keys.add(tk)
                    self.downloaded_fingerprints.add(f"{tk}_{normalize_text_key(artist)}")
            if artist and not artist.startswith("YouTube"):
                for part in re.split(r"[,•&/]", artist):
                    p = part.strip()
                    if p:
                        self.raw_composer_counts[p] = self.raw_composer_counts.get(p, 0) + 1
                        self.raw_singer_counts[p] = self.raw_singer_counts.get(p, 0) + 1
        self._persist_taste_profile()

    def dismiss_song(self, song_id: str) -> None:
        song = self.songs_by_id.get(song_id)
        if not song:
            return
        fp = song["fingerprint"]
        if fp in self.seen_set:
            return
        if len(self.seen_ring_buffer) >= 200:
            oldest = self.seen_ring_buffer.pop(0)
            self.seen_set.discard(oldest)
        self.seen_ring_buffer.append(fp)
        self.seen_set.add(fp)

    def _is_downloaded(self, song: dict[str, Any]) -> bool:
        if song["id"] in self.downloaded_ids:
            return True
        if song["fingerprint"] in self.downloaded_fingerprints:
            return True
        tk = normalize_text_key(song["title"])
        if not tk:
            return False
        if tk in self.downloaded_title_keys:
            return True
        return False

    def _compute_song_score(
        self,
        song: dict[str, Any],
        comp_w: dict[str, float],
        singer_w: dict[str, float],
        dec_w: dict[str, float],
        primary_vibe: str,
        apply_decay: bool,
    ) -> tuple[float, str]:
        comp = song.get("composer") or ""
        cw = comp_w.get(comp, 0.0)
        if cw == 0.0 and comp:
            cl = comp.lower()
            for k, v in comp_w.items():
                if cl in k.lower() or k.lower() in cl:
                    cw = v
                    break

        sw = 0.0
        for s in song.get("singers") or []:
            if s in singer_w:
                sw = max(sw, singer_w[s])

        dw = dec_w.get(song.get("decade") or "", 0.0)

        song_dna = {
            "tempoBucket": song.get("tempoBucket", ""),
            "vibeCategory": song.get("vibeCategory", ""),
            "instrumentation": song.get("instrumentation", ""),
        }
        if self.is_cold_start:
            tune_sim = 0.75 if "Melody" in song.get("mood", "") else 0.60
        else:
            user_dna = {
                "tempoBucket": "Mid-Groove (85–115 BPM)",
                "vibeCategory": primary_vibe,
                "instrumentation": "Acoustic / Flute / Strings",
            }
            tune_sim = _dna_similarity(user_dna, song_dna)

        pop = song.get("popularity", 65)
        # Gaussian rarity peaking at popularity = 62
        gaussian_rarity = math.exp(-((pop - 62.0) ** 2) / (2.0 * (16.0 ** 2)))
        underrated_boost = gaussian_rarity if (50 <= pop <= 78) else (0.45 if pop > 78 else 0.25)

        numerator = (0.35 * tune_sim) + (0.25 * cw) + (0.15 * sw) + (0.15 * dw) + (0.10 * underrated_boost)
        impressions = self.session_impressions.get(song["id"], 0) if apply_decay else 0
        score = max(0.0, min(1.0, numerator / (1.0 + 0.35 * impressions)))

        if 50 <= pop <= 78:
            reason = "Underrated Gem"
        elif cw >= 0.35 and cw >= sw and comp:
            reason = f"Because you play {comp}"
        elif sw >= 0.35 and song.get("singers"):
            reason = f"Because you like {song['singers'][0]}"
        elif dw >= 0.5:
            reason = f"Matches your {song['decade']} era"
        else:
            reason = song.get("vibeCategory") or f"{max(70, min(99, round(score * 100)))}% Match"
        return score, reason

    def get_contextual_mood(self, pool: list[dict[str, Any]], recent_titles: list[str] | None = None) -> dict[str, Any]:
        hour = datetime.now().hour
        if 5 <= hour < 11:
            cat = "breezyMelody"
            reason = "Morning Radiance · Fresh Acoustic Melodies"
        elif 11 <= hour < 16:
            cat = "upbeatParty"
            reason = "Midday Flow · Uplifting Grooves & Energy"
        elif 16 <= hour < 21:
            cat = "massEnergy"
            reason = "Evening Drive · High-Voltage Mass Beats"
        else:
            cat = "chillLofi"
            reason = "Late Night Chill · Soulful & Lo-Fi Unwinding"

        if recent_titles:
            joined = " ".join(t.lower() for t in recent_titles[:4])
            if any(k in joined for k in ("mass", "dappu", "party")):
                cat = "massEnergy"
                reason = "Adapted to your recent high-energy playback"
            elif any(k in joined for k in ("pathos", "sad", "breakup")):
                cat = "deepPathos"
                reason = "Adapted to your recent soulful listening session"

        title, subtitle = MOOD_METADATA[cat]
        centroid = MOOD_CENTROIDS[cat]
        ranked = sorted(pool, key=lambda s: vector_distance(centroid, s["_vec"]))[:18]
        return {
            "category": cat,
            "title": title,
            "subtitle": subtitle,
            "reason": reason,
            "tracks": [self._public_song(s) for s in ranked],
        }

    def generate_dynamic_mixes(self, pool: list[dict[str, Any]], refresh_counter: int = 0) -> list[dict[str, Any]]:
        if not pool:
            return []
        now = datetime.now()
        base_seed = (now.year * 10000 + now.month * 100 + now.day) * 24 + now.hour + (refresh_counter * 7919)

        clusters = [
            ("mix_underrated_melodies", "Underrated Melody Gems", "Hidden acoustic & melody pearls",
             lambda s: "Melody" in s["vibeCategory"] or "Melody" in s["mood"] or "Romantic" in s["mood"]),
            ("mix_mass_folk", "High-Voltage Mass & Folk", "Fast dappu beats & high-tempo energy",
             lambda s: "Mass" in s["vibeCategory"] or "Mass" in s["mood"] or "Folk" in s["mood"] or "High-Tempo" in s["tempoBucket"]),
            ("mix_heartbreak_pathos", "Late-Night Heartbreak & Pathos", "Soul-stirring deep emotional melodies",
             lambda s: any(k in s["mood"] or k in s["vibeCategory"] for k in ("Pathos", "Heartbreak", "Sad", "Classical", "Romantic"))),
            ("mix_retro_gold", "Retro 80s & 90s Pure Gold", "Timeless vintage melodies & golden era classics",
             lambda s: s["decade"] in ("1970s", "1980s", "1990s")),
            ("mix_flute_acoustic", "Breezy Flute & Acoustic Vibes", "Unplugged melodies, strings & woodwinds",
             lambda s: "Acoustic" in s["instrumentation"] or "Flute" in s["instrumentation"] or "Melody" in s["mood"]),
            ("mix_chill_english", "Late Night Chill & Lo-Fi", "International synth & mellow late-night grooves",
             lambda s: s["language"] == "english" or "Chill" in s["vibeCategory"] or "Peppy" in s["mood"]),
        ]

        mixes = []
        for idx, (mid, title, subtitle, pred) in enumerate(clusters):
            matching = [s for s in pool if pred(s)]
            if not matching:
                continue
            matching.sort(key=lambda s: s["popularity"], reverse=True)
            candidates = matching[:250]
            rng = random.Random(base_seed + idx * 31)
            rng.shuffle(candidates)
            selected = candidates[:15]
            mixes.append({
                "id": mid,
                "title": title,
                "subtitle": subtitle,
                "cover": f"/mix_covers/{mid}.png",
                "tracks": [self._public_song(s) for s in selected],
            })
        return mixes

    def random_forest_shuffle(self, pool: list[dict[str, Any]], count: int = 20, exploration_rate: float = 0.25) -> list[dict[str, Any]]:
        if not pool:
            return []
        rng = random.Random(int(time.time() * 1000))
        scored = []
        for s in pool:
            bpm_n, en, val, _, era, pop = s["_vec"]
            tree_sum = 0.0
            for t in self._forest_trees:
                f = t["feature"]
                if f == "energy":
                    sc = 0.85 if en >= t["energy_th"] else 0.45
                elif f == "valence":
                    sc = 0.85 if val >= t["valence_th"] else 0.40
                elif f == "era":
                    sc = (0.7 + 0.3 * era) if t["prioritize_era"] else (0.7 + 0.3 * (1.0 - era))
                elif f == "rarity":
                    sc = 0.90 if 0.50 <= pop <= 0.78 else 0.55
                else:
                    sc = 0.5 * bpm_n + 0.5 * en
                tree_sum += sc
            ens = tree_sum / len(self._forest_trees)
            noisy = max(0.0, min(1.0, ens + (rng.random() - 0.5) * exploration_rate))
            scored.append((noisy, s))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [self._public_song(s, score=sc, reason="Random Forest Shuffle") for sc, s in scored[:count]]

    def find_similar_knn(self, song_id: str, k: int = 8) -> list[dict[str, Any]]:
        seed = self.songs_by_id.get(song_id)
        if not seed:
            return []
        sv = seed["_vec"]
        candidates = []
        for s in self.all_songs:
            if s["id"] == song_id:
                continue
            dist = vector_distance(sv, s["_vec"])
            candidates.append((dist, s))
        candidates.sort(key=lambda pair: pair[0])
        return [self._public_song(s, reason=f"KNN Acoustic Match") for _, s in candidates[:k]]

    def query_for_you(
        self,
        language: str = "all",
        era: str = "For You",
        mood_cat: str = "",
        sort_by: str = "recommended",
        refresh_counter: int = 0,
        offset: int = 0,
        limit: int = 40,
        recent_titles: list[str] | None = None,
    ) -> dict[str, Any]:
        lang = (language or "all").lower().strip()
        if lang == "english" and sum(1 for s in self.all_songs if s["language"] == "english") < 20:
            self.fetch_live_open_catalog_slice("english", offset=0)

        if refresh_counter > 0 and offset == 0:
            self.session_impressions.clear()

        pool = [
            s for s in self.all_songs
            if (lang == "all" or s["language"] == lang)
            and not self._is_downloaded(s)
            and s["fingerprint"] not in self.seen_set
        ]

        # Era filter
        if era == "70s-80s Retro":
            pool = [s for s in pool if s["decade"] in ("1970s", "1980s")]
        elif era == "90s-00s Gold":
            pool = [s for s in pool if s["decade"] in ("1990s", "2000s")]
        elif era == "2010s-20s":
            pool = [s for s in pool if s["decade"] in ("2010s", "2020s")]

        # Optional mood KNN filter
        if mood_cat and mood_cat in MOOD_CENTROIDS:
            centroid = MOOD_CENTROIDS[mood_cat]
            pool = sorted(pool, key=lambda s: vector_distance(centroid, s["_vec"]))[:200]

        comp_w = self._normalized_weights(self.raw_composer_counts)
        singer_w = self._normalized_weights(self.raw_singer_counts)
        dec_w = self._normalized_weights(self.raw_decade_counts)
        vibe_w = self._normalized_weights(self.raw_vibe_counts)
        primary_vibe = max(vibe_w.items(), key=lambda kv: kv[1])[0] if vibe_w else "Breezy Melody"

        scored_items: list[tuple[float, dict[str, Any], str]] = []
        if self.is_cold_start and sort_by == "recommended" and not mood_cat:
            by_dec: dict[str, list[dict[str, Any]]] = {}
            for s in pool:
                by_dec.setdefault(s["decade"], []).append(s)
            for dec_list in by_dec.values():
                dec_list.sort(key=lambda x: x["popularity"], reverse=True)
            rnd = 0
            has_more = True
            while has_more:
                has_more = False
                for dec in ("2020s", "2010s", "2000s", "1990s", "1980s", "1970s"):
                    dl = by_dec.get(dec)
                    if dl and rnd < len(dl):
                        s = dl[rnd]
                        sc = max(0.70, min(0.99, s["popularity"] / 100.0))
                        reason = (
                            "Underrated Gem" if 50 <= s["popularity"] <= 78
                            else ("Iconic Classic" if s["popularity"] >= 95 else "Popular Hit")
                        )
                        scored_items.append((sc, s, reason))
                        has_more = True
                rnd += 1
        else:
            for s in pool:
                sc, reason = self._compute_song_score(s, comp_w, singer_w, dec_w, primary_vibe, apply_decay=True)
                scored_items.append((sc, s, reason))

            if sort_by == "title_asc":
                scored_items.sort(key=lambda x: x[1]["title"].lower())
            elif sort_by == "title_desc":
                scored_items.sort(key=lambda x: x[1]["title"].lower(), reverse=True)
            elif sort_by == "latest":
                scored_items.sort(key=lambda x: x[1]["year"], reverse=True)
            elif sort_by == "oldest":
                scored_items.sort(key=lambda x: x[1]["year"])
            else:
                # Deterministic micro-jitter on refresh so top feed rotates noticeably
                if refresh_counter > 0:
                    rng = random.Random(refresh_counter * 997)
                    scored_items.sort(key=lambda x: x[0] + (rng.random() * 0.08), reverse=True)
                else:
                    scored_items.sort(key=lambda x: x[0], reverse=True)

        total_count = len(scored_items)
        page = scored_items[offset : offset + limit]
        for _, s, _ in page:
            self.session_impressions[s["id"]] = self.session_impressions.get(s["id"], 0) + 1

        # Mixes & Contextual Mood use full language pool
        lang_pool = [s for s in self.all_songs if (lang == "all" or s["language"] == lang)]
        mixes = self.generate_dynamic_mixes(lang_pool, refresh_counter=refresh_counter)
        contextual = self.get_contextual_mood(lang_pool, recent_titles=recent_titles)

        return {
            "total": total_count,
            "offset": offset,
            "items": [self._public_song(s, score=sc, reason=r) for sc, s, r in page],
            "mixes": mixes,
            "contextual_mood": contextual,
            "taste_summary": self.get_taste_summary(),
        }

    def get_taste_summary(self) -> dict[str, Any]:
        top_composers = sorted(self.raw_composer_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
        top_decades = sorted(self.raw_decade_counts.items(), key=lambda kv: kv[1], reverse=True)[:3]
        top_vibes = sorted(self.raw_vibe_counts.items(), key=lambda kv: kv[1], reverse=True)[:3]
        return {
            "is_cold_start": self.is_cold_start,
            "catalog_size": len(self.all_songs),
            "top_composers": [{"name": k, "count": v} for k, v in top_composers],
            "top_decades": [{"name": k, "count": v} for k, v in top_decades],
            "top_vibes": [{"name": k, "count": v} for k, v in top_vibes],
        }

    def _public_song(self, s: dict[str, Any], score: float = 0.85, reason: str = "") -> dict[str, Any]:
        return {
            "id": s["id"],
            "title": s["title"],
            "movie": s["movie"],
            "year": s["year"],
            "decade": s["decade"],
            "composer": s["composer"],
            "singers": s["singers"],
            "mood": s["mood"],
            "popularity": s["popularity"],
            "language": s["language"],
            "bannerUrl": s["bannerUrl"],
            "tempoBucket": s["tempoBucket"],
            "vibeCategory": s["vibeCategory"],
            "instrumentation": s["instrumentation"],
            "bpm": s["bpm"],
            "matchPct": max(55, min(99, round(score * 100))),
            "reason": reason or s["vibeCategory"],
        }
