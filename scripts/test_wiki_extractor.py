import requests
import re
import json

def extract_tracks_from_wiki(title):
    url = 'https://en.wikipedia.org/w/api.php'
    params = {
        'action': 'query',
        'titles': title,
        'prop': 'revisions',
        'rvprop': 'content',
        'format': 'json'
    }
    r = requests.get(url, params=params, headers={'User-Agent': 'ChitauriBot/1.0'}).json()
    page = list(r['query']['pages'].values())[0]
    content = page.get('revisions', [{}])[0].get('*', '')
    
    tracks = []
    for i in range(1, 15):
        t_m = re.search(r'title' + str(i) + r'\s*=\s*([^\n\|]+)', content, re.IGNORECASE)
        s_m = re.search(r'extra' + str(i) + r'\s*=\s*([^\n\|\}]+)', content, re.IGNORECASE)
        if t_m:
            t = re.sub(r'\[\[(?:[^\|\]]+\|)?([^\]]+)\]\]', r'\1', t_m.group(1)).strip().strip('"\'')
            t = re.sub(r'<[^>]*>', '', t).strip()
            singers = []
            if s_m:
                raw_s = re.sub(r'\[\[(?:[^\|\]]+\|)?([^\]]+)\]\]', r'\1', s_m.group(1)).strip()
                raw_s = re.sub(r'<[^>]*>', '', raw_s).strip()
                singers = [s.strip() for s in re.split(r'[,&/]|(?:\sand\s)', raw_s) if s.strip() and len(s.strip()) > 1]
            if t and not t.startswith('!') and len(t) > 1:
                tracks.append((t, singers))
    return tracks

test_movies = [
    'Sankarabharanam (1980 film)',
    'Swathi Muthyam',
    'Geethanjali (1989 film)',
    'Kshana Kshanam',
    'Athadu',
    'Arya (2004 film)',
    'Magadheera',
    'Attarintiki Daredi',
    'Rangasthalam (soundtrack)',
    'Hi Nanna (soundtrack)',
    'Devara: Part 1 (soundtrack)'
]

for m in test_movies:
    res = extract_tracks_from_wiki(m)
    print(f'=== {m} ({len(res)} tracks) ===')
    for t, s in res:
        print(f'   - {t} | Singers: {s}')
