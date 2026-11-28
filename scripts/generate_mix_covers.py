import io
import os
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUTPUT_DIR = Path("chitauri_flutter/assets/mix_covers")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Curated high-quality, royalty-free photography URLs (Pixabay / Unsplash direct CDN)
IMAGE_CONFIGS = [
    {
        "id": "mix_underrated_melodies",
        "title": "MELODIES",
        "subtitle": "Underrated Gems",
        "color1": (40, 20, 80),
        "color2": (120, 40, 180),
        "accent": (230, 100, 255),
        "url": "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=500&auto=format&fit=crop&q=80", # Acoustic strings
    },
    {
        "id": "mix_mass_folk",
        "title": "MASS & FOLK",
        "subtitle": "High-Voltage Beats",
        "color1": (120, 20, 20),
        "color2": (230, 80, 20),
        "accent": (255, 200, 40),
        "url": "https://images.unsplash.com/photo-1470225620780-dba8ba36b745?w=500&auto=format&fit=crop&q=80", # High energy DJ / stage
    },
    {
        "id": "mix_heartbreak_pathos",
        "title": "PATHOS",
        "subtitle": "Late-Night Soul",
        "color1": (10, 25, 60),
        "color2": (30, 80, 140),
        "accent": (90, 180, 255),
        "url": "https://images.unsplash.com/photo-1518495973542-4542c06a5843?w=500&auto=format&fit=crop&q=80", # Moody rainy window / neon
    },
    {
        "id": "mix_retro_gold",
        "title": "RETRO GOLD",
        "subtitle": "80s & 90s Classics",
        "color1": (90, 60, 20),
        "color2": (200, 140, 40),
        "accent": (255, 220, 120),
        "url": "https://images.unsplash.com/photo-1539185441755-769473a23570?w=500&auto=format&fit=crop&q=80", # Vinyl record turntable
    },
    {
        "id": "mix_flute_acoustic",
        "title": "ACOUSTIC",
        "subtitle": "Flutes & Breezes",
        "color1": (15, 60, 45),
        "color2": (30, 140, 90),
        "accent": (74, 222, 128),
        "url": "https://images.unsplash.com/photo-1511192336575-5a79af67a629?w=500&auto=format&fit=crop&q=80", # Nature / Acoustic instruments
    },
    {
        "id": "mix_chill_english",
        "title": "CHILL LO-FI",
        "subtitle": "Midnight Grooves",
        "color1": (45, 15, 75),
        "color2": (100, 35, 140),
        "accent": (200, 120, 255),
        "url": "https://images.unsplash.com/photo-1509198397868-475647b2a1e5?w=500&auto=format&fit=crop&q=80", # Purple chill neon
    },
]

def create_fallback_cover(cfg, size=(400, 400)):
    """Generates a Spotify-quality gradient artwork if internet image download fails."""
    img = Image.new("RGBA", size, cfg["color1"])
    draw = ImageDraw.Draw(img)

    # Vertical / Diagonal Gradient
    c1 = cfg["color1"]
    c2 = cfg["color2"]
    for y in range(size[1]):
        t = y / size[1]
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.line([(0, y), (size[0], y)], fill=(r, g, b, 255))

    # Add geometric ambient circles
    acc = cfg["accent"]
    draw.ellipse([size[0]*0.4, -size[1]*0.2, size[0]*1.2, size[1]*0.6], fill=(acc[0], acc[1], acc[2], 35))
    draw.ellipse([-size[0]*0.2, size[1]*0.5, size[0]*0.6, size[1]*1.3], fill=(acc[0], acc[1], acc[2], 25))

    # Bottom scrim for typography readability
    for y in range(int(size[1] * 0.45), size[1]):
        alpha = int(220 * ((y - size[1] * 0.45) / (size[1] * 0.55)))
        draw.line([(0, y), (size[0], y)], fill=(11, 11, 14, alpha))

    # Typography
    draw.text((24, size[1] - 80), cfg["title"], fill=(255, 255, 255, 255))
    draw.text((24, size[1] - 45), cfg["subtitle"], fill=(acc[0], acc[1], acc[2], 255))
    return img

def build_cover(cfg):
    target_path = OUTPUT_DIR / f"{cfg['id']}.png"
    size = (400, 400)
    img = None

    try:
        print(f"Fetching royalty-free photo for {cfg['id']}...")
        r = requests.get(cfg["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        if r.status_code == 200:
            raw_img = Image.open(io.BytesIO(r.content)).convert("RGBA")
            # Center crop to square
            w, h = raw_img.size
            min_dim = min(w, h)
            left = (w - min_dim) // 2
            top = (h - min_dim) // 2
            cropped = raw_img.crop((left, top, left + min_dim, top + min_dim))
            img = cropped.resize(size, Image.Resampling.LANCZOS)

            # Apply stylized gradient tint overlay
            overlay = Image.new("RGBA", size, (0, 0, 0, 0))
            odraw = ImageDraw.Draw(overlay)
            c1 = cfg["color1"]
            c2 = cfg["color2"]
            for y in range(size[1]):
                t = y / size[1]
                r_c = int(c1[0] * (1 - t) + c2[0] * t)
                g_c = int(c1[1] * (1 - t) + c2[1] * t)
                b_c = int(c1[2] * (1 - t) + c2[2] * t)
                odraw.line([(0, y), (size[0], y)], fill=(r_c, g_c, b_c, 85))

            # Bottom dark scrim
            for y in range(int(size[1] * 0.4), size[1]):
                alpha = int(220 * ((y - size[1] * 0.4) / (size[1] * 0.6)))
                odraw.line([(0, y), (size[0], y)], fill=(11, 11, 14, alpha))

            # Composite image with overlay
            img = Image.alpha_composite(img, overlay)
            draw = ImageDraw.Draw(img)
            acc = cfg["accent"]

            # Add decorative tag
            odraw.rectangle([(24, 24), (110, 48)], fill=(11, 11, 14, 180))
            draw.text((32, 28), "CHITAURI", fill=(acc[0], acc[1], acc[2], 255))
            draw.text((24, size[1] - 80), cfg["title"], fill=(255, 255, 255, 255))
            draw.text((24, size[1] - 45), cfg["subtitle"], fill=(acc[0], acc[1], acc[2], 255))
            print(f"  [OK] Successfully composited photo for {cfg['id']}")
    except Exception as e:
        print(f"  [WARN] Download failed for {cfg['id']}: {e}. Generating procedural artwork...")

    if img is None:
        img = create_fallback_cover(cfg, size)

    img.save(target_path, "PNG")
    print(f"  -> Saved {target_path} ({target_path.stat().st_size} bytes)")

def main():
    print("Generating 6 Spotify-grade Mix Tile Cover Artworks...")
    for cfg in IMAGE_CONFIGS:
        build_cover(cfg)
    print("\n[DONE] All 6 Mix Tile Covers generated successfully!")

if __name__ == "__main__":
    main()
