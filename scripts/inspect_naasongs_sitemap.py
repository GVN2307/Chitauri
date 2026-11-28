import urllib.request
import re
import json

req = urllib.request.Request('https://naasongs.com.co/post-sitemap.xml', headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=10) as resp:
    xml = resp.read().decode('utf-8', errors='ignore')
    
# Find all <url> blocks with <loc> and <image:loc>
urls_and_imgs = []
blocks = re.findall(r'<url>[\s\S]*?</url>', xml)
for b in blocks:
    loc_m = re.search(r'<loc>(https://naasongs\.com\.co/[^<]+)</loc>', b)
    img_m = re.search(r'<image:loc>([^<]+)</image:loc>', b)
    title_m = re.search(r'<image:title><!\[CDATA\[([^\]]+)\]\]></image:title>', b)
    if loc_m:
        urls_and_imgs.append({
            'url': loc_m.group(1),
            'img': img_m.group(1) if img_m else None,
            'title': title_m.group(1) if title_m else None
        })

print(f"Parsed {len(urls_and_imgs)} albums from post-sitemap.xml")
for item in urls_and_imgs[:10]:
    print(item)
