import json
from pathlib import Path

# Career start years of popular composers to guarantee zero anachronisms
CAREER_START = {
    "devi sri prasad": 1999,
    "dsp": 1999,
    "anirudh": 2011,
    "anirudh ravichander": 2011,
    "thaman": 2008,
    "thaman s": 2008,
    "s. thaman": 2008,
    "santhosh narayanan": 2012,
    "g. v. prakash kumar": 2006,
    "g. v. prakash": 2006,
    "harris jayaraj": 2001,
    "yuvan shankar raja": 1997,
    "a. r. rahman": 1992,
    "a.r. rahman": 1992,
    "ar rahman": 1992,
    "mickey j. meyer": 2005,
    "mickey j meyer": 2005,
    "sushin shyam": 2018,
    "jakes bejoy": 2014,
    "shaan rahman": 2009,
    "b. ajaneesh loknath": 2015,
    "ravi basrur": 2014,
    "arjun janya": 2006,
    "amit trivedi": 2008,
    "pritam": 2001,
    "vishal-shekhar": 1999,
    "shankar-ehsaan-loy": 1997,
}

DECADE_RANGES = {
    "1970s": (1970, 1979),
    "1980s": (1980, 1989),
    "1990s": (1990, 1999),
    "2000s": (2000, 2009),
    "2010s": (2010, 2019),
    "2020s": (2020, 2029),
}

catalog_dir = Path("catalog")
assets_catalog_dir = Path("chitauri_flutter/assets/catalog")

cleaned_stats = {}
total_kept = 0
total_removed = 0

for p in sorted(catalog_dir.glob("*.json")):
    if p.name in ["manifest.json", "composers.json"]:
        continue
    
    parts = p.stem.split("_")
    if len(parts) != 2:
        continue
    lang, decade = parts
    min_year, max_year = DECADE_RANGES.get(decade, (1970, 2029))

    data = json.loads(p.read_text(encoding="utf-8"))
    clean_list = []

    for item in data:
        composer = (item.get("composer") or "").strip()
        comp_lower = composer.lower()
        year = item.get("year", 2000)
        title = (item.get("title") or "").strip()

        # Rule 1: No truncated "Sri" or length <= 2 or QIDs
        if comp_lower in ["sri", "various", "unknown", "composer"] or len(composer) <= 2:
            continue
        if composer.startswith("Q") and composer[1:].isdigit():
            continue

        # Rule 2: Strict decade boundary
        if not (min_year <= year <= max_year):
            continue

        # Rule 3: Anachronistic composer check
        anachronistic = False
        for c_key, start_yr in CAREER_START.items():
            if c_key in comp_lower and year < start_yr:
                anachronistic = True
                break
        if anachronistic:
            continue

        # Rule 4: Valid title and singers
        if not title or len(title) < 2:
            continue
        
        # Clean title of any html tags
        import re
        title = re.sub(r"<[^>]*>", " ", title)
        title = re.sub(r"\s+", " ", title).strip()
        item["title"] = title

        movie = item.get("movie", "")
        movie = re.sub(r"<[^>]*>", " ", movie)
        movie = re.sub(r"\s+", " ", movie).strip()
        item["movie"] = movie

        # Ensure decade is correctly set
        item["decade"] = decade
        item["language"] = lang

        clean_list.append(item)

    removed = len(data) - len(clean_list)
    total_removed += removed
    total_kept += len(clean_list)
    cleaned_stats[p.name] = (len(clean_list), removed)

    # Overwrite catalog
    p.write_text(json.dumps(clean_list, ensure_ascii=False, indent=2), encoding="utf-8")
    
    # Overwrite assets/catalog if exists
    asset_p = assets_catalog_dir / p.name
    if asset_p.exists():
        asset_p.write_text(json.dumps(clean_list, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Total kept: {total_kept}, Total removed (polluted/anachronistic/Sri): {total_removed}")
for k, (kept, rem) in cleaned_stats.items():
    if rem > 0:
        print(f"  {k}: kept {kept}, purged {rem}")
