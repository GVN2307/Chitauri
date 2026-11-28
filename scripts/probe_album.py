import urllib.request
import re

url = 'https://naasongs.com.co/bhogi-2026-songs-b.html'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
        print(f"Page length: {len(html)}")
        
        # Extract metadata (Movie Name, Cast, Music, Category, etc.)
        info_lines = re.findall(r'<p>[\s\S]*?</p>', html)
        for p in info_lines:
            text = re.sub(r'<[^>]+>', ' ', p).strip()
            if any(k in text.lower() for k in ['movie', 'cast', 'music', 'year', 'director', 'songs', 'composer']):
                print("INFO P:", text)
                
        # Extract song tracks
        track_matches = re.findall(r'<a[^>]+href=["\']([^"\']+\.mp3)["\'][^>]*>([^<]+)</a>', html)
        if not track_matches:
            track_matches = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>', html)
            
        print(f"Found {len(track_matches)} track links:")
        for t in track_matches[:10]:
            print("Track:", t)
except Exception as e:
    print("Error:", e)
