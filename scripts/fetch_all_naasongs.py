import glob
import json
import re
import urllib.request

naa_map = {} # normalized_movie_name -> image_url

for i in ['', '2', '3', '4', '5', '6']:
    sitemap_url = f'https://naasongs.com.co/post-sitemap{i}.xml'
    try:
        req = urllib.request.Request(sitemap_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml = resp.read().decode('utf-8', errors='ignore')
            blocks = re.findall(r'<url>[\s\S]*?</url>', xml)
            for b in blocks:
                loc_m = re.search(r'<loc>https://naasongs\.com\.co/([^<]+)\.html</loc>', b)
                img_m = re.search(r'<image:loc>([^<]+)</image:loc>', b)
                if loc_m and img_m:
                    raw_slug = loc_m.group(1).lower()
                    raw_slug = re.sub(r'-(?:mp3-)?songs.*$', '', raw_slug)
                    clean_slug = re.sub(r'-\d{4}$', '', raw_slug)
                    clean_slug = re.sub(r'[^a-z0-9]', '', clean_slug)
                    if clean_slug and clean_slug not in naa_map:
                        naa_map[clean_slug] = img_m.group(1)
        print(f"Loaded {sitemap_url}, total map size now: {len(naa_map)}")
    except Exception as e:
        print(f"Failed {sitemap_url}: {e}")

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

print(f"Total Telugu songs: {total_telugu}, Matched: {matched} ({matched/total_telugu*100:.1f}%)")

with open('catalog/naasongs_banners.json', 'w', encoding='utf-8') as fp:
    json.dump(naa_map, fp, indent=2)
print("Saved naasongs_banners.json!")
