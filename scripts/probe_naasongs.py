import urllib.request
import re

url = 'https://naasongs.com.co/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
        print(f"Fetched naasongs homepage successfully! Length: {len(html)}")
        
        # Look for article or post links
        articles = re.findall(r'<article[^>]*>[\s\S]*?</article>', html)
        print(f"Found {len(articles)} articles")
        
        # Extract images and album titles
        for a in articles[:10]:
            img_m = re.search(r'src=["\']([^"\']+)["\']', a)
            title_m = re.search(r'<h2[^>]*><a[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>', a)
            if not title_m:
                title_m = re.search(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>', a)
            img = img_m.group(1) if img_m else "no-img"
            link = title_m.group(1) if title_m else "no-link"
            title = title_m.group(2) if title_m else "no-title"
            print(f"Album: {title} | Link: {link} | Img: {img}")
            
except Exception as e:
    print("Error:", e)
