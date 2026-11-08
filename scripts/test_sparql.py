import requests

query = """
SELECT ?composerLabel (COUNT(?movie) AS ?films) WHERE {
  ?movie wdt:P31 wd:Q11424 ;
         wdt:P364 wd:Q8097 ;
         wdt:P86 ?composer ;
         wdt:P577 ?pubDate .
  BIND(YEAR(?pubDate) AS ?year)
  FILTER(?year >= 1980 && ?year <= 1989)
  ?composer rdfs:label ?composerLabel . FILTER(LANG(?composerLabel) = "en")
}
GROUP BY ?composerLabel
ORDER BY DESC(?films)
"""
r = requests.get("https://query.wikidata.org/sparql", params={"query": query, "format": "json"}, headers={"User-Agent": "Chitauri/4.0"}, timeout=30)
for row in r.json()["results"]["bindings"][:12]:
    print(f"{row['composerLabel']['value']}: {row['films']['value']} films")
