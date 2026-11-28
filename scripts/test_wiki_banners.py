import urllib.request
import urllib.parse
import json

movies = ['Ala Vaikunthapurramuloo', 'Balagam', 'Dasara', 'Waltair Veerayya', 'RRR', 'Pushpa', 'Baby', 'Hi Nanna', 'Hanu-Man', 'Kalki 2898 AD']

for m in movies:
    # 1. Wikipedia search
    wiki_query = f"{m} telugu film"
    wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(wiki_query)}&format=json&srlimit=1"
    banner = None
    try:
        req = urllib.request.Request(wiki_url, headers={'User-Agent': 'ChitauriMusic/4.0 (contact@chitauri.audio)'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            results = data.get('query', {}).get('search', [])
            if results:
                title = results[0]['title'].replace(' ', '_')
                sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
                req2 = urllib.request.Request(sum_url, headers={'User-Agent': 'ChitauriMusic/4.0 (contact@chitauri.audio)'})
                with urllib.request.urlopen(req2, timeout=5) as resp2:
                    sum_data = json.loads(resp2.read().decode('utf-8'))
                    banner = sum_data.get('thumbnail', {}).get('source')
    except Exception as e:
        print(f"Wiki error for {m}: {e}")
        
    print(f"Movie: {m} -> Wiki Banner: {banner}")
