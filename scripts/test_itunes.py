import requests

def test_itunes(term):
    url = f"https://itunes.apple.com/search?term={term}&country=IN&entity=song&limit=3"
    r = requests.get(url, timeout=10)
    data = r.json()
    for item in data.get("results", []):
        track_name = item.get("trackName")
        artist = item.get("artistName")
        collection = item.get("collectionName")
        art = item.get("artworkUrl100", "").replace("100x100bb", "600x600bb")
        year = item.get("releaseDate", "")[:4]
        print(f"Track: {track_name} | Artist: {artist} | Album: {collection} | Year: {year} | Art: {art[:50]}...")

test_itunes("Sagara Sangamam")
print("---")
test_itunes("Shankarabharanam")
