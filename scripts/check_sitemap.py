import urllib.request
import re

for sitemap_url in ['https://naasongs.com.co/sitemap_index.xml', 'https://naasongs.com.co/post-sitemap.xml', 'https://naasongs.com.co/robots.txt']:
    try:
        req = urllib.request.Request(sitemap_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            text = resp.read().decode('utf-8', errors='ignore')
            print(f"=== {sitemap_url} (len {len(text)}) ===")
            print(text[:500])
    except Exception as e:
        print(f"Failed {sitemap_url}: {e}")
