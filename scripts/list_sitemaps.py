import urllib.request
import re

req = urllib.request.Request('https://naasongs.com.co/sitemap_index.xml', headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=10) as resp:
    xml = resp.read().decode('utf-8', errors='ignore')
    sitemaps = re.findall(r'<loc>(https://naasongs\.com\.co/[^<]+)</loc>', xml)
    print("All sitemaps:", sitemaps)
