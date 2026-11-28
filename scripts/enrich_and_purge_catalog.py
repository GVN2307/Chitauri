import glob
import json
import os
import re
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

# 1. Load NaaSongs banners
with open('catalog/naasongs_banners.json', 'r', encoding='utf-8') as fp:
    naa_banners = json.load(fp)

print(f"Loaded {len(naa_banners)} NaaSongs banners.")

# 2. Compile strict junk patterns
junk_patterns = [
    re.compile(r'\b(?:top\s*\d+|top-\d+|\d+\s*years?|\d+\s*biggest|best\s*performances|most\s*sensuous|enters\s*uk|soundtracks?\s*of|romantic\s*movies?|to\s*watch|clocks\s*\d+|change\s*your\s*life|bags\s*\d+|memorable\s*films|biggest\s*hits|\d+\s*crore|mobile\s*phone|iconic\s*songs|re-release|launch\s*on|release\s*on|commercial\s*hits|\bfeb\s*\d+|\bsep\s*\d+|\baug\s*\d+|\boct\s*\d+|\bnov\s*\d+|\bdec\s*\d+|\bjan\s*\d+|news|review|box\s*office|interview|grosses|anniversary|flock|celebrates?|reminisces|never\s*gets\s*old)\b', re.I),
    re.compile(r'^(?:feb|may|sep|oct|nov|dec|jan|mar|apr|jun|jul|aug|10|20|21|\d{1,2}|n)$', re.I),
    re.compile(r'^(?:february|september|october|november|december|january|august|march|april)$', re.I),
]

def is_junk(title, composer, movie):
    t = str(title).strip()
    c = str(composer).strip()
    m = str(movie).strip()
    
    if len(t) <= 2 or len(c) <= 2:
        return True
    for pat in junk_patterns:
        if pat.search(t) or pat.search(c) or pat.search(m):
            return True
    if len(t) > 60: # News headlines are usually very long
        return True
    return False

def clean_slug(s):
    return re.sub(r'[^a-z0-9]', '', str(s).lower())

def find_naa_banner(movie):
    m_slug = clean_slug(movie)
    if m_slug in naa_banners:
        return naa_banners[m_slug]
    for k, v in naa_banners.items():
        if len(k) > 4 and (k in m_slug or m_slug in k):
            return v
    return None

# Load all original base catalog files (not dna clusters)
base_files = [f for f in glob.glob('catalog/*.json') if 'manifest' not in f and 'naasongs' not in f and 'dna_cluster' not in f]

all_cleaned_songs = []
purged_count = 0
seen_ids = set()

for f in base_files:
    with open(f, 'r', encoding='utf-8') as fp:
        try:
            items = json.load(fp)
            if not isinstance(items, list): continue
            for item in items:
                t = item.get('title', '')
                c = item.get('composer', '')
                m = item.get('movie', '')
                if is_junk(t, c, m):
                    purged_count += 1
                    continue
                s_id = item.get('id', '')
                if s_id in seen_ids:
                    continue
                seen_ids.add(s_id)
                
                # Check NaaSongs banner
                banner = item.get('bannerUrl')
                if not banner or not banner.startswith('http'):
                    naa_img = find_naa_banner(m)
                    if naa_img:
                        item['bannerUrl'] = naa_img
                all_cleaned_songs.append(item)
        except Exception as e:
            print(f"Error reading {f}: {e}")

print(f"Purged {purged_count} junk entries. Cleaned catalog has {len(all_cleaned_songs)} songs.")

# For songs still missing banners, find unique movies and query Wikipedia API in parallel
missing_movies = {} # movie -> lang
for s in all_cleaned_songs:
    if not s.get('bannerUrl'):
        m = s.get('movie', '')
        if m and m not in missing_movies:
            missing_movies[m] = s.get('language', 'telugu')

print(f"Resolving banners for {len(missing_movies)} unique movies via Wikipedia REST API...")

def fetch_wiki_banner(entry):
    movie, lang = entry
    try:
        query = f"{movie} {lang} film"
        url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json&srlimit=1"
        req = urllib.request.Request(url, headers={'User-Agent': 'ChitauriMusic/4.0 (contact@chitauri.audio)'})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            results = data.get('query', {}).get('search', [])
            if results:
                title = results[0]['title'].replace(' ', '_')
                sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
                req2 = urllib.request.Request(sum_url, headers={'User-Agent': 'ChitauriMusic/4.0 (contact@chitauri.audio)'})
                with urllib.request.urlopen(req2, timeout=4) as resp2:
                    sum_data = json.loads(resp2.read().decode('utf-8'))
                    thumb = sum_data.get('thumbnail', {}).get('source')
                    if thumb and thumb.startswith('http'):
                        return (movie, thumb)
    except Exception:
        pass
    return (movie, None)

resolved_wiki_banners = {}
with ThreadPoolExecutor(max_workers=16) as pool:
    for m, banner in pool.map(fetch_wiki_banner, missing_movies.items()):
        if banner:
            resolved_wiki_banners[m] = banner

print(f"Resolved {len(resolved_wiki_banners)} additional banners from Wikipedia.")

# Apply resolved banners
total_with_banners = 0
for s in all_cleaned_songs:
    if not s.get('bannerUrl'):
        m = s.get('movie', '')
        if m in resolved_wiki_banners:
            s['bannerUrl'] = resolved_wiki_banners[m]
    if s.get('bannerUrl'):
        total_with_banners += 1

print(f"Total songs with high-res banners: {total_with_banners}/{len(all_cleaned_songs)} ({total_with_banners/len(all_cleaned_songs)*100:.1f}%)")

# Save cleaned songs by language and decade
lang_decade_groups = {}
for s in all_cleaned_songs:
    lang = s.get('language', 'telugu').lower()
    decade = s.get('decade', '2010s')
    key = f"{lang}_{decade}"
    lang_decade_groups.setdefault(key, []).append(s)

for key, songs in lang_decade_groups.items():
    out_path = f"catalog/{key}.json"
    with open(out_path, 'w', encoding='utf-8') as fp:
        json.dump(songs, fp, indent=2)

print("Saved cleaned language/decade catalog files.")
