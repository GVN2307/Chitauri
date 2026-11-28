import glob
import json
import re
import urllib.request

# Load all naasongs album pages and images from sitemaps
print("Downloading post-sitemap.xml...")
req = urllib.request.Request('https://naasongs.com.co/post-sitemap.xml', headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=10) as resp:
    xml1 = resp.read().decode('utf-8', errors='ignore')

print("Downloading post-sitemap2.xml...")
req2 = urllib.request.Request('https://naasongs.com.co/post-sitemap2.xml', headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req2, timeout=10) as resp2:
    xml2 = resp2.read().decode('utf-8', errors='ignore')

all_xml = xml1 + xml2
blocks = re.findall(r'<url>[\s\S]*?</url>', all_xml)

naa_map = {} # normalized_movie_name -> image_url

for b in blocks:
    loc_m = re.search(r'<loc>https://naasongs\.com\.co/([^<]+)-songs[^<]*\.html</loc>', b)
    img_m = re.search(r'<image:loc>([^<]+)</image:loc>', b)
    if loc_m and img_m:
        raw_slug = loc_m.group(1).lower()
        # Clean slug: remove year, trailing numbers
        clean_slug = re.sub(r'-\d{4}$', '', raw_slug)
        clean_slug = re.sub(r'[^a-z0-9]', '', clean_slug)
        naa_map[clean_slug] = img_m.group(1)

print(f"Total NaaSongs album images mapped: {len(naa_map)}")

# Sample matches in Telugu catalog
matched = 0
total_telugu = 0
for f in glob.glob('catalog/telugu_*.json'):
    with open(f, 'r', encoding='utf-8') as fp:
        songs = json.load(fp)
        for s in songs:
            total_telugu += 1
            m_slug = re.sub(r'[^a-z0-9]', '', s.get('movie', '').lower())
            if m_slug in naa_map:
                matched += 1

print(f"Telugu songs in catalog: {total_telugu}, Direct matches from NaaSongs: {matched} ({matched/total_telugu*100:.1f}%)")
