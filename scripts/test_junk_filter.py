import glob
import json
import re

junk_patterns = [
    re.compile(r'\b(?:top\s*\d+|top-\d+|\d+\s*years?|\d+\s*biggest|best\s*performances|most\s*sensuous|enters\s*uk|soundtracks?\s*of|romantic\s*movies?|to\s*watch|clocks\s*\d+|change\s*your\s*life|bags\s*\d+|memorable\s*films|biggest\s*hits|\d+\s*crore|mobile\s*phone|iconic\s*songs|re-release|launch\s*on|release\s*on|commercial\s*hits|\bfeb\s*\d+|\bsep\s*\d+|\baug\s*\d+|\boct\s*\d+|\bnov\s*\d+|\bdec\s*\d+|\bjan\s*\d+|news|review|box\s*office|interview|grosses|anniversary|flock|celebrates?|reminisces|never\s*gets\s*old)\b', re.I),
    re.compile(r'^(?:feb|may|sep|oct|nov|dec|jan|mar|apr|jun|jul|aug|10|20|21|\d{1,2}|n)$', re.I),
    re.compile(r'^(?:february|september|october|november|december|january|august|march|april)$', re.I),
]

def is_junk_title(title, composer, movie):
    t = str(title).strip()
    c = str(composer).strip()
    m = str(movie).strip()
    
    if len(t) <= 2 or len(c) <= 2:
        return True, "Too short (<=2 chars)"
        
    for pat in junk_patterns:
        if pat.search(t):
            return True, f"Title matches {pat.pattern}"
        if pat.search(c):
            return True, f"Composer matches {pat.pattern}"
            
    # Check for headline style: length > 50 and words like "in", "with", "to", "as"
    if len(t) > 65:
        return True, "Title is sentence / headline (>65 chars)"
        
    return False, ""

total_songs = 0
purged_count = 0
purged_examples = []

for f in glob.glob('catalog/*.json'):
    if 'manifest' in f or 'naasongs' in f: continue
    with open(f, 'r', encoding='utf-8') as fp:
        try:
            d = json.load(fp)
            if isinstance(d, list):
                for s in d:
                    total_songs += 1
                    is_junk, reason = is_junk_title(s.get('title', ''), s.get('composer', ''), s.get('movie', ''))
                    if is_junk:
                        purged_count += 1
                        if len(purged_examples) < 25:
                            purged_examples.append((s.get('title'), s.get('composer'), s.get('movie'), reason))
        except Exception:
            pass

print(f"Scanned {total_songs} songs. Found {purged_count} junk entries to purge ({purged_count/total_songs*100:.2f}%)")
print("Sample junk entries:")
for p in purged_examples:
    print(p)
