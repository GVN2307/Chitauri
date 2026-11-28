import urllib.request
import re

req = urllib.request.Request('https://naasongs.com.co/post-sitemap.xml', headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=10) as resp:
    xml = resp.read().decode('utf-8', errors='ignore')
    urls = re.findall(r'<loc>(https://naasongs\.com\.co/[^<]+)</loc>', xml)
    images = re.findall(r'<image:loc>([^<]+)</image:loc>', xml)
    print(f"Total post URLs: {len(urls)}, Total images: {len(images)}")
    for u, img in zip(urls[:15], images[:15]):
        print(f"URL: {u} | IMG: {img}")
