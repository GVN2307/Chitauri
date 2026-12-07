"""
Packs and obfuscates chitauri_flutter/assets/models/*.json and assets/catalog/*.json
into a single opaque binary chitauri_flutter/assets/vault.bin so internal model and
catalog files are not exposed as plaintext JSON inside the compiled APK.
"""

import glob
import json
import os
import zlib

KEY_SEED = [0x43686974, 0x61757269, 0x5661756C, 0x74323032]


def xor_stream(data: bytes) -> bytes:
    s0, s1, s2, s3 = KEY_SEED
    out = bytearray(len(data))
    for i, b in enumerate(data):
        t = (s0 ^ ((s0 << 11) & 0xFFFFFFFF)) & 0xFFFFFFFF
        s0, s1, s2 = s1, s2, s3
        s3 = (s3 ^ (s3 >> 19) ^ t ^ (t >> 8)) & 0xFFFFFFFF
        out[i] = b ^ (s3 & 0xFF)
    return bytes(out)


def pack_vault(assets_root: str = os.path.join("chitauri_flutter", "assets")) -> str:
    entries = {}
    for sub in ("models", "catalog"):
        folder = os.path.join(assets_root, sub)
        for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
            rel_key = f"assets/{sub}/{os.path.basename(path)}"
            with open(path, "r", encoding="utf-8") as f:
                entries[rel_key] = f.read()

    raw = json.dumps(entries, separators=(",", ":")).encode("utf-8")
    compressed = zlib.compress(raw, level=9)
    obfuscated = xor_stream(compressed)

    out_path = os.path.join(assets_root, "vault.bin")
    with open(out_path, "wb") as f:
        f.write(b"CHTV1" + obfuscated)
    print(f"Packed {len(entries)} assets ({len(raw)} -> {len(obfuscated) + 5} bytes) into {out_path}")
    return out_path


if __name__ == "__main__":
    pack_vault()
