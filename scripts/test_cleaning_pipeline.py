import glob
import json
import re
import os

# Load NaaSongs banners
with open('catalog/naasongs_banners.json', 'r', encoding='utf-8') as fp:
    naa_banners = json.load(fp)

print(f"Loaded {len(naa_banners)} NaaSongs banners.")

# Compile strict junk filter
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
    if len(t) > 65:
        return True
    return False

def clean_slug(s):
    return re.sub(r'[^a-z0-9]', '', str(s).lower())

# Match movie against naa_banners
def find_naa_banner(movie):
    m_slug = clean_slug(movie)
    if m_slug in naa_banners:
        return naa_banners[m_slug]
    # Check partial
    for k, v in naa_banners.items():
        if len(k) > 4 and (k in m_slug or m_slug in k):
            return v
    return None

# Process each language / decade file
files_to_process = glob.glob('catalog/*.json')
total_in = 0
total_out = 0
banners_added = 0

cleaned_catalog = {}

for f in files_to_process:
    base = os.path.basename(f)
    if 'manifest' in base or 'naasongs' in base or 'dna_cluster' in base:
        continue
    with open(f, 'r', encoding='utf-8') as fp:
        try:
            songs = json.load(fp)
            if not isinstance(songs, list): continue
            cleaned_songs = []
            for s in songs:
                total_in += 1
                if is_junk(s.get('title', ''), s.get('composer', ''), s.get('movie', '')):
                    continue
                # Attach banner if missing
                curr_banner = s.get('bannerUrl')
                if not curr_banner or not curr_banner.startswith('http'):
                    naa_img = find_naa_banner(s.get('movie', ''))
                    if naa_img:
                        s['bannerUrl'] = naa_img
                        banners_added += 1
                cleaned_songs.append(s)
                total_out += 1
            cleaned_catalog[base] = cleaned_songs
        except Exception as e:
            print(f"Error {base}: {e}")

print(f"Total songs input: {total_in}, Cleaned output: {total_out}, Banners attached: {banners_added}")
