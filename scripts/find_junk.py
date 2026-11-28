import os, json, re

patterns = [
    re.compile(r'"(?:title|composer|movie)"\s*:\s*"[^"]*\b(?:feb|may|sep|20\s*n|21\s*n|\b20\b|\b21\b|\b10\b)\b[^"]*"', re.IGNORECASE),
    re.compile(r'"(?:title|composer)"\s*:\s*"[0-9A-Za-z]{1,3}"', re.IGNORECASE),
]

matches = []
for root, dirs, files in os.walk('.'):
    if any(x in root for x in ['.git', '.dart_tool', 'build', 'node_modules']):
        continue
    for f in files:
        if f.endswith(('.json', '.py', '.dart')):
            p = os.path.join(root, f)
            try:
                with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                    for i, line in enumerate(fp, 1):
                        for pat in patterns:
                            if pat.search(line):
                                matches.append((p, i, line.strip()))
                                break
            except Exception as e:
                pass

print(f"Total matches: {len(matches)}")
for m in matches[:50]:
    print(f"{m[0]}:{m[1]} -> {m[2]}")
