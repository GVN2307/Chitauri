import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

catalog_dir = Path("catalog")
manifest_shards = {}
total_songs = 0

for p in sorted(catalog_dir.glob("*.json")):
    if p.name in ["manifest.json", "composers.json"]:
        continue
    parts = p.stem.split("_")
    if len(parts) != 2:
        continue
    lang, decade = parts
    payload = p.read_text(encoding="utf-8")
    data = json.loads(payload)
    count = len(data)
    total_songs += count
    size_kb = round(len(payload.encode("utf-8")) / 1024, 1)
    sha256_short = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]

    manifest_shards[f"{lang}_{decade}"] = {
        "file": p.name,
        "language": lang,
        "decade": decade,
        "count": count,
        "size_kb": size_kb,
        "sha256_short": sha256_short,
    }

# Also sanitize composers.json
composers_file = catalog_dir / "composers.json"
if composers_file.exists():
    comps = json.loads(composers_file.read_text(encoding="utf-8"))
    for l_key in comps:
        comps[l_key] = [c for c in comps[l_key] if c.lower() != "sri" and len(c) > 2]
    composers_file.write_text(json.dumps(comps, ensure_ascii=False, indent=2), encoding="utf-8")
    Path("chitauri_flutter/assets/catalog/composers.json").write_text(json.dumps(comps, ensure_ascii=False, indent=2), encoding="utf-8")

manifest = {
    "version": "4.1.0",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "total_songs": total_songs,
    "languages": ["telugu", "tamil", "malayalam", "kannada", "hindi"],
    "shards": manifest_shards,
}

manifest_path = catalog_dir / "manifest.json"
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
Path("chitauri_flutter/assets/catalog/manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Updated manifest.json: {total_songs} clean songs across {len(manifest_shards)} shards.")
