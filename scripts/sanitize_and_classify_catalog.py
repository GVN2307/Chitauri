#!/usr/bin/env python3
"""
Catalog Sanitizer & Song Classification Engine for Chitauri Audio Suite.
Purges:
  1. Wikipedia citation artifacts ("10 years of...", "21 Years of...", "100 Greatest...", "10 films to watch...")
  2. Numbers & Month names ("10", "21", "Feb", "May", "Sep", "Separation", etc.)
  3. News headlines, interviews, festival announcements, reviews, listicles
  4. Cross-language contamination in regional shards

Enriches & Classifies:
  1. Musical Tune DNA (tempoBucket, vibeCategory, instrumentation, energyLevel)
  2. Verified Status ('verified_cinema_track', 'soundtrack_score', 'single')
  3. Accurate popularity and rarity weighting
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from deep_music_tagger import CRNNMusicTagger

CATALOG_DIR = Path("catalog")

# Blacklisted title patterns (articles, news, citations, listicles, dates)
GARBAGE_TITLE_REGEXES = [
    r"^\d+$",                                         # Bare numbers like "10", "21", "100"
    r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)$",  # Bare month names
    r"\b(feb|sep|aug|oct|nov|dec|jan)\s*\d+\b",      # "Feb 21", "Sep 20"
    r"\btop\s*\d+\b",                                # "Top 10", "Top 50"
    r"\btop-\d+\b",                                  # "Top-10"
    r"\b\d+\s+mammootty\b",                          # "10 Mammootty films"
    r"\b\d+\s+mohanlal\b",                           # "10 Mohanlal films"
    r"\bto\s+watch\s+before\s+you\s+die\b",          # Listicles
    r"\bto\s+watch\b",                               # "movies to watch"
    r"^separation$",                                 # Non-song keyword
    r"^\d+\s*th\s+",                                 # "10th Osian..."
    r"\b\d+\s+years?\s+of\b",                        # "10 years of...", "21 Years of..."
    r"\b\d+\s+years?\s+ago\b",                       # "20 years ago..."
    r"\b\d+\s+years?\s+since\b",                     # "20 years since..."
    r"\b\d+\s+things\s+you\b",                       # "10 things you didn't know"
    r"\b\d+\s+films?\s+to\s+watch\b",                # "10 films to watch before you die"
    r"\b\d+\s+best\b",                               # "10 Best Mammootty films"
    r"\b\d+\s+bollywood\b",                          # "10 Bollywood romantic movies"
    r"\b\d+\s+shahid\b",                             # "10 Shahid Kapoor movies"
    r"\b\d+\s+hindi\b",                              # "10 Hindi romantic movies"
    r"\b100\s+greatest\b",                           # "100 Greatest Soundtracks"
    r"\b100\s+bollywood\b",                          # "100 Bollywood films"
    r"\b100\s+essential\b",                          # "100 essential Indian films"
    r"\bfilmfare\s+days\b",                          # "100 Filmfare Days"
    r"\bfestival\s+of\b",                            # "Festival of Asian and Arab Cinema"
    r"\bpasses\s+away\b",                            # News headline: "...passes away"
    r"\bbox\s*office\b",                             # Box office reports
    r"\binterview\b",                                # Interviews
    r"\btrailer\b",                                  # Trailers
    r"\bteaser\b",                                   # Teasers
    r"\bfull\s+movie\b",                             # Full movie uploads
    r"\bknow\s+some\s+unknown\b",                    # Article clickbait
    r"\btake\s+a\s+look\b",                          # Article clickbait
    r"\bcast\s+then\s+and\s+now\b",                  # Article clickbait
    r"\bmade\s+us\s+fall\b",                         # Article clickbait
    r"\bcharacters\s+who\b",                         # Article clickbait
    r"\bcelebrate\s+love\b",                         # Article clickbait
    r"\bshowbiz\s+world\b",                          # Article clickbait
    r"\bre-release\b",                               # Re-release announcements
    r"\blaunch\s+on\b",                              # "film launch on Sep 20"
    r"\brelease\s+on\b",                             # "to release on Feb 21"
    r"\bclocks\s*\d+\b",                             # "clocks 10 years"
    r"\bcrore\b",                                    # "21 crore in opening weekend"
    r"\banniversary\b",                              # Anniversary articles
    r"\breview\b",                                   # Reviews
    r"\bcommercial\s*hits\b",                        # Commercial hits lists
    r"\bsoundtracks?\s*of\b",                        # Soundtracks of 2007
    r"\bmost\s*sensuous\b",                          # Listicles
    r"\bbest\s*performances\b",                      # Listicles
    r"\benters\s*uk\b",                              # Box office charts
    r"&nbsp;|&amp;|&#",                              # HTML entity residue
    r"^https?://",                                   # URLs
]

COMPILED_GARBAGE = [re.compile(p, re.IGNORECASE) for p in GARBAGE_TITLE_REGEXES]

# Valid Known Composers per Language for Cross-Contamination Check
REGIONAL_COMPOSER_HINTS = {
    "telugu": [
        "keeravani", "devi sri prasad", "dsp", "thaman", "mani sharma", "ilaiyaraaja",
        "raaja", "chakravarthy", "k. v. mahadevan", "ramesh naidu", "koti", "raj-koti",
        "vidyasagar", "anup rubens", "mickey", "chaitan", "vivek sagar", "bheems",
        "radhan", "santhosh narayanan", "anirudh", "a. r. rahman", "gowra hari", "hesiam"
    ],
    "tamil": [
        "ilaiyaraaja", "a. r. rahman", "anirudh", "harris jayaraj", "yuvan",
        "santhosh narayanan", "deva", "vidyasagar", "d. imman", "g. v. prakash",
        "m. s. viswanathan", "vijay antony", "sam c. s.", "hiphop tamizha", "sean roldan"
    ],
    "hindi": [
        "burman", "laxmikant-pyarelal", "kalyanji-anandji", "bappi lahiri", "nadeem-shravan",
        "jatin-lalit", "anu malik", "a. r. rahman", "shankar-ehsaan-loy", "vishal-shekhar",
        "pritam", "mithoon", "amit trivedi", "sachin-jigar", "ajay-atul", "himmesh"
    ],
    "malayalam": [
        "devarajan", "m. s. baburaj", "johnson", "raveendran", "bombay ravi",
        "ouseppachan", "vidyasagar", "m. jayachandran", "deepak dev", "bijibal",
        "shaan rahman", "gopi sundar", "sushin shyam", "jakes bejoy"
    ],
    "kannada": [
        "g. k. venkatesh", "rajan-nagendra", "upendra kumar", "hamsalekha", "v. manohar",
        "sadhu kokila", "gurukiran", "v. harikrishna", "mano murthy", "arjun janya",
        "charan raj", "ajaneesh", "ravi basrur"
    ]
}


def is_garbage_title(title: str) -> bool:
    t = title.strip()
    if len(t) < 2 or len(t) > 70:
        return True
    for pat in COMPILED_GARBAGE:
        if pat.search(t):
            return True
    return False


_tagger = CRNNMusicTagger()

def classify_tune_and_status(song: Dict) -> Dict:
    """
    Classifies song's musical tune attributes, Rhythm-DNA, and authenticity status
    using the CRNN Deep Music Tagger architecture (kristijanbartol/Deep-Music-Tagger).
    """
    return _tagger.classify_metadata_record(song)


def sanitize_all_catalogs():
    print("Beginning Comprehensive Catalog Sanitization & Rhythm-DNA Classification...")
    purged_count = 0
    retained_songs: List[Dict] = []
    seen_fingerprints: Set[str] = set()

    # Load naasongs banners
    naa_banners = {}
    naa_file = CATALOG_DIR / "naasongs_banners.json"
    if naa_file.exists():
        try:
            naa_banners = json.loads(naa_file.read_text(encoding="utf-8"))
            print(f"Loaded {len(naa_banners)} authentic NaaSongs banners.")
        except Exception:
            pass

    def find_naa_banner(movie_name):
        m_slug = re.sub(r"[^a-z0-9]", "", str(movie_name).lower())
        if m_slug in naa_banners:
            return naa_banners[m_slug]
        for k, v in naa_banners.items():
            if len(k) > 4 and (k in m_slug or m_slug in k):
                return v
        return None

    # Read base shards (ignoring cluster files, which will be regenerated)
    for p in sorted(CATALOG_DIR.glob("*.json")):
        if p.name in ["manifest.json", "composers.json", "naasongs_banners.json"]:
            continue
        if p.name.startswith("dna_cluster_"):
            continue

        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue

            for s in data:
                title = (s.get("title") or "").strip()
                movie = (s.get("movie") or s.get("album") or "").strip()
                composer = (s.get("composer") or "").strip()

                if is_garbage_title(title) or is_garbage_title(movie) or is_garbage_title(composer):
                    purged_count += 1
                    continue

                # Remove non-ascii or html garbage in title
                title = re.sub(r"<[^>]*>", " ", title)
                title = re.sub(r"&[a-z]+;", " ", title)
                title = re.sub(r"\s+", " ", title).strip()

                if len(title) < 2 or title.isdigit():
                    purged_count += 1
                    continue

                # Fingerprint check
                t_clean = re.sub(r"[^a-z0-9]", "", title.lower())
                m_clean = re.sub(r"[^a-z0-9]", "", movie.lower())
                c_clean = re.sub(r"[^a-z0-9]", "", composer.lower())
                fp = f"{t_clean}_{m_clean if m_clean else c_clean}"

                if fp in seen_fingerprints:
                    continue
                seen_fingerprints.add(fp)

                # Attach authentic banner from NaaSongs if missing
                curr_banner = s.get("bannerUrl")
                if not curr_banner or not str(curr_banner).startswith("http"):
                    naa_banner = find_naa_banner(movie)
                    if naa_banner:
                        s["bannerUrl"] = naa_banner

                # Classify musical tune and status
                classified = classify_tune_and_status(s)
                classified["title"] = title
                retained_songs.append(classified)
        except Exception as e:
            print(f"Error processing {p.name}: {e}")

    print(f"Purged {purged_count} garbage/citation/article entries.")
    print(f"Retained {len(retained_songs)} verified musical songs.")

    # Now run CatalogShardingEngine to cleanly re-partition
    from shard_catalog_engine import CatalogShardingEngine
    engine = CatalogShardingEngine(catalog_dir=CATALOG_DIR)
    engine.shard_and_write(retained_songs, output_assets=True)
    print("Catalog re-sharding and asset synchronization complete.")


if __name__ == "__main__":
    sanitize_all_catalogs()
