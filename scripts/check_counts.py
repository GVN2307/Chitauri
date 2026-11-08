import requests

LANGS = {
    'telugu': 'wd:Q8097',
    'tamil': 'wd:Q5885',
    'malayalam': 'wd:Q36236',
    'kannada': 'wd:Q33673',
    'hindi': 'wd:Q1568',
}

DECADES = [
    ("1970s", 1970, 1979),
    ("1980s", 1980, 1989),
    ("1990s", 1990, 1999),
    ("2000s", 2000, 2009),
    ("2010s", 2010, 2019),
    ("2020s", 2020, 2026),
]

for l_name, qid in LANGS.items():
    print(f"=== {l_name.upper()} ===")
    for d_name, y_start, y_end in DECADES:
        q = f"""
        SELECT (COUNT(DISTINCT ?movie) as ?cnt) WHERE {{
          ?movie wdt:P31 wd:Q11424 ;
                 wdt:P364 {qid} ;
                 wdt:P86 ?composer ;
                 wdt:P577 ?pubDate .
          BIND(YEAR(?pubDate) AS ?year)
          FILTER(?year >= {y_start} && ?year <= {y_end})
          ?composer rdfs:label ?cLabel . FILTER(LANG(?cLabel) = 'en')
        }}
        """
        r = requests.get('https://query.wikidata.org/sparql', params={'query': q, 'format': 'json'}, headers={'User-Agent': 'Chitauri/4.0'}, timeout=30)
        c = r.json()['results']['bindings'][0]['cnt']['value']
        print(f"  {d_name} ({y_start}-{y_end}): {c} films")
