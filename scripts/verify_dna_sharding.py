#!/usr/bin/env python3
import json
from pathlib import Path

def test_sharding():
    manifest_path = Path("catalog/manifest.json")
    assert manifest_path.exists(), "catalog/manifest.json missing!"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    print(f"Manifest Version: {manifest.get('version')}")
    print(f"Total Songs: {manifest.get('total_songs')}")
    print(f"Total Shards: {len(manifest.get('shards', {}))}")
    print(f"Total DNA Clusters: {len(manifest.get('clusters', {}))}")

    shards = manifest.get("shards", {})
    clusters = manifest.get("clusters", {})
    assert len(shards) > 0, "No shards in manifest"
    assert len(clusters) > 0, "No clusters in manifest"

    max_size_kb = 0.0
    total_tracks_checked = 0

    required_keys = {"id", "title", "movie", "year", "decade", "composer", "singers", "mood", "popularity", "language"}

    for sid, meta in shards.items():
        fname = meta["file"]
        fpath = Path("catalog") / fname
        assert fpath.exists(), f"Shard file {fname} not found on disk!"

        content = fpath.read_text(encoding="utf-8")
        data = json.loads(content)
        assert isinstance(data, list), f"{fname} is not a JSON list!"
        assert len(data) == meta["count"], f"Count mismatch in {fname}: expected {meta['count']}, got {len(data)}"

        size_kb = len(content.encode("utf-8")) / 1024.0
        if size_kb > max_size_kb:
            max_size_kb = size_kb

        assert size_kb < 2000.0, f"Shard {fname} size ({size_kb:.1f} KB) exceeds 2 MB GitHub limit!"

        # Spot check records in each shard
        for item in data[:5]:
            missing = required_keys - set(item.keys())
            assert not missing, f"Missing keys in {fname}: {missing}"
            assert item["id"], f"Empty ID in {fname}"
            assert item["title"], f"Empty title in {fname}"

        total_tracks_checked += len(data)

    print(f"Verified all {len(shards)} shards successfully!")
    print(f"Max shard size: {max_size_kb:.2f} KB (strict < 2000 KB invariant held).")

    for cname, cmeta in clusters.items():
        print(f"Cluster '{cname}': {cmeta['total_tracks']} tracks in shards: {cmeta['shards']}")

    print("\nALL INVARIANTS VERIFIED!")

if __name__ == "__main__":
    test_sharding()
