import os
import sys
import json
import time
import shutil
import base64
import urllib.parse
import urllib.request
import threading
import subprocess
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import webview

try:
    from desktop_app.recommendation_engine import DesktopRecommendationEngine
except ImportError:
    from recommendation_engine import DesktopRecommendationEngine

# Optional direct yt_dlp import
try:
    import yt_dlp
    HAS_YTDLP_MODULE = True
except ImportError:
    HAS_YTDLP_MODULE = False


# 1. Directories and Storage Isolation
USER_HOME = Path.home()
MUSIC_DIR = USER_HOME / "Music" / "ChitauriMusic"
MUSIC_DIR.mkdir(parents=True, exist_ok=True)
COVERS_DIR = MUSIC_DIR / ".covers"
COVERS_DIR.mkdir(parents=True, exist_ok=True)

STATE_DIR = USER_HOME / ".chitauri"
STATE_DIR.mkdir(parents=True, exist_ok=True)

# Sentinel for storage isolation
NOMEDIA_SENTINEL = MUSIC_DIR / ".nomedia"
if not NOMEDIA_SENTINEL.exists():
    try:
        NOMEDIA_SENTINEL.touch(exist_ok=True)
    except Exception as e:
        print(f"Warning: Could not create .nomedia: {e}")

CATALOG_FILE = MUSIC_DIR / "tracks_catalog.json"
if not CATALOG_FILE.exists():
    CATALOG_FILE.write_text("[]", encoding="utf-8")

PLAYLISTS_FILE = STATE_DIR / "playlists.json"
PREFS_FILE = STATE_DIR / "preferences.json"
DEFAULT_PREFS = {
    "userName": "Music Lover",
    "favoriteGenre": "All Genres",
    "preferredLanguages": ["telugu", "tamil", "hindi", "english"],
    "forYouViewMode": "grid",
    "libraryViewMode": "grid",
}


def load_json_file(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json_file(path: Path, data) -> None:
    try:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception as exc:
        print(f"JSON save error ({path}): {exc}")


def load_playlists_state() -> dict:
    data = load_json_file(PLAYLISTS_FILE, None)
    if isinstance(data, dict) and "favorites" in data and "playlists" in data:
        return data
    state = {"favorites": [], "playlists": []}
    save_json_file(PLAYLISTS_FILE, state)
    return state


def load_prefs_state() -> dict:
    data = load_json_file(PREFS_FILE, {})
    merged = dict(DEFAULT_PREFS)
    if isinstance(data, dict):
        merged.update(data)
    return merged


# 2. Resource & Binary Resolution
def get_resource_bases() -> list[Path]:
    bases: list[Path] = []
    if hasattr(sys, "_MEIPASS"):
        bases.append(Path(sys._MEIPASS).resolve())
    here = Path(__file__).resolve().parent
    bases.append(here)
    bases.append(here.parent)
    return bases


def resolve_asset_path(*relative_candidates: str) -> Path | None:
    for base in get_resource_bases():
        for rel in relative_candidates:
            candidate = base / rel
            if candidate.exists():
                return candidate
    return None


def find_binary(name: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        bundled = Path(sys._MEIPASS) / f"{name}.exe"
        if bundled.exists():
            return str(bundled)

    found = shutil.which(name)
    if found:
        return found

    winget_paths = (
        list(Path.home().glob(f"AppData/Local/Microsoft/WinGet/Packages/*/{name}.exe"))
        + list(Path.home().glob(f"AppData/Local/Microsoft/WinGet/Packages/*/*/{name}.exe"))
        + list(Path.home().glob(f"AppData/Local/Microsoft/WinGet/Packages/*/*/*/{name}.exe"))
    )
    if winget_paths:
        return str(winget_paths[0])

    return name


YTDLP_BIN = find_binary("yt-dlp")
FFMPEG_BIN = find_binary("ffmpeg")

ACTIVE_DOWNLOADS: dict[str, dict] = {}
DOWNLOAD_LOCK = threading.Lock()
ACTIVE_SERVER_PORT = 0

CATALOG_DIRS = [
    b / sub
    for b in get_resource_bases()
    for sub in ("catalog", "chitauri_flutter/assets/catalog")
]
REC_ENGINE = DesktopRecommendationEngine(CATALOG_DIRS, STATE_DIR)


def format_duration(seconds) -> str:
    try:
        sec = int(seconds)
        m = sec // 60
        s = sec % 60
        return f"{m}:{s:02d}"
    except Exception:
        return "3:30"


def cache_cover_image(item_id: str, url: str | None) -> str:
    """Download banner artwork into MUSIC_DIR/.covers so offline tracks keep crisp covers."""
    if not url or not url.startswith("http"):
        return ""
    safe_id = "".join(c for c in item_id if c.isalnum() or c in ("-", "_"))[:64]
    if not safe_id:
        return url
    dest = COVERS_DIR / f"{safe_id}.jpg"
    if dest.exists() and dest.stat().st_size > 512:
        return f"http://127.0.0.1:{ACTIVE_SERVER_PORT}/covers/{safe_id}.jpg"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Chitauri/4.2"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = resp.read()
        if len(data) > 512:
            dest.write_bytes(data)
            return f"http://127.0.0.1:{ACTIVE_SERVER_PORT}/covers/{safe_id}.jpg"
    except Exception:
        pass
    return url


# 3. Search, Stream & Duration-Guarded Resolution
def resolve_catalog_song_to_youtube(song: dict) -> dict | None:
    """Pre-resolve a catalog song to a verified YouTube video with 90s-540s duration guard."""
    title = song.get("title", "")
    movie = song.get("movie", "")
    composer = song.get("composer", "")
    lang = (song.get("language") or "").lower()
    if lang == "english":
        query = f"{title} {composer} official audio".strip()
    else:
        query = f"{title} {movie} {composer} audio song".strip()

    candidates = perform_search(query, limit=6)
    if not candidates:
        candidates = perform_search(f"{title} {composer}".strip(), limit=5)
    if not candidates:
        return None

    # Prefer 90s-330s (5.5 min guard), fallback up to 540s (9 min hard guard)
    preferred = [c for c in candidates if 90 <= int(c.get("duration") or 0) <= 330]
    if preferred:
        return preferred[0]
    valid = [c for c in candidates if 90 <= int(c.get("duration") or 0) <= 540]
    return valid[0] if valid else candidates[0]


def resolve_live_stream_url(video_id: str) -> dict:
    catalog = get_library_catalog()
    for item in catalog:
        if item.get("id") == video_id and item.get("filename"):
            fp = MUSIC_DIR / item["filename"]
            if fp.exists():
                return {
                    "url": f"http://127.0.0.1:{ACTIVE_SERVER_PORT}/stream/{urllib.parse.quote(item['filename'])}",
                    "is_local": True,
                    "title": item.get("title", ""),
                    "artist": item.get("artist", ""),
                    "thumbnail": item.get("thumbnail", ""),
                }

    if HAS_YTDLP_MODULE:
        try:
            ydl_opts = {
                "format": "bestaudio/best",
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
                stream_url = info.get("url")
                if stream_url:
                    return {
                        "url": stream_url,
                        "is_local": False,
                        "title": info.get("title", ""),
                        "artist": info.get("channel") or info.get("uploader") or "Artist",
                        "thumbnail": info.get("thumbnail") or f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
                        "duration": info.get("duration") or 180,
                    }
        except Exception as e:
            print(f"yt_dlp stream resolution error: {e}")

    try:
        cmd = [YTDLP_BIN, "-g", "-f", "bestaudio/best", f"https://www.youtube.com/watch?v={video_id}"]
        startupinfo = None
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, startupinfo=startupinfo)
        stdout, _ = proc.communicate(timeout=15)
        raw_url = stdout.strip().split("\n")[0].strip()
        if raw_url.startswith("http"):
            return {"url": raw_url, "is_local": False}
    except Exception as e:
        print(f"CLI stream resolution error: {e}")

    return {"error": "Could not resolve stream URL"}


def perform_search(query: str, limit: int = 16) -> list[dict]:
    clean = query.strip()
    if not clean or clean.lower() in ("home", "trending", "yt home"):
        target_query = f"ytsearch{limit}:Trending Music Charts"
    elif clean.startswith(("http://", "https://")) or "youtube.com/" in clean or "youtu.be/" in clean:
        target_query = clean
    else:
        target_query = f"ytsearch{limit}:{clean}"

    if HAS_YTDLP_MODULE:
        try:
            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "extract_flat": True,
                "skip_download": True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                res = ydl.extract_info(target_query, download=False)
                if not res:
                    entries = []
                elif "entries" in res:
                    entries = res.get("entries") or []
                else:
                    entries = [res]

                results = []
                for item in entries:
                    if not item:
                        continue
                    v_id = item.get("id") or ""
                    title = item.get("title") or "Unknown Track"
                    channel = item.get("channel") or item.get("uploader") or "Artist"
                    duration = item.get("duration") or 180
                    duration_str = item.get("duration_string") or format_duration(duration)
                    thumbs = item.get("thumbnails") or []
                    thumb_url = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{v_id}/hqdefault.jpg"
                    results.append({
                        "id": v_id,
                        "title": title,
                        "channel": channel,
                        "duration": duration,
                        "duration_string": duration_str,
                        "thumbnail": thumb_url,
                    })
                if results:
                    return results
        except Exception as e:
            print(f"yt_dlp module search error: {e}")

    try:
        cmd = [YTDLP_BIN, target_query, "--dump-json", "--flat-playlist", "--no-warnings"]
        startupinfo = None
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            startupinfo=startupinfo,
        )
        stdout, _ = proc.communicate(timeout=25)
        results = []
        for line in stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                v_id = data.get("id") or ""
                title = data.get("title") or "Unknown Track"
                channel = data.get("channel") or data.get("uploader") or "Artist"
                duration = data.get("duration") or 180
                duration_str = data.get("duration_string") or format_duration(duration)
                thumbs = data.get("thumbnails") or []
                thumb_url = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{v_id}/hqdefault.jpg"
                results.append({
                    "id": v_id,
                    "title": title,
                    "channel": channel,
                    "duration": duration,
                    "duration_string": duration_str,
                    "thumbnail": thumb_url,
                })
            except Exception:
                continue
        return results
    except Exception as e:
        print(f"CLI search exception: {e}")
        return []


# 4. Background Downloader with 5-Min / 9-Min Guard
def trigger_download(
    video_id: str,
    title: str,
    channel: str,
    thumbnail: str,
    is_duplicate: bool = False,
    duration: int = 0,
    year: int = 0,
    language: str = "",
    catalog_song_id: str = "",
):
    t = threading.Thread(
        target=_download_worker,
        args=(video_id, title, channel, thumbnail, is_duplicate, duration, year, language, catalog_song_id),
        daemon=True,
    )
    t.start()


def _download_worker(
    video_id: str,
    title: str,
    channel: str,
    thumbnail: str,
    is_duplicate: bool,
    duration: int,
    year: int,
    language: str,
    catalog_song_id: str,
):
    safe_title = "".join(c for c in title if c not in '<>:"/\\|?*').strip()
    if not safe_title:
        safe_title = f"Chitauri_{video_id}"

    if is_duplicate:
        idx = 2
        while (MUSIC_DIR / f"{safe_title} ({idx}).mp3").exists():
            idx += 1
        out_filename = f"{safe_title} ({idx}).mp3"
    else:
        out_filename = f"{safe_title}.mp3"

    with DOWNLOAD_LOCK:
        ACTIVE_DOWNLOADS[video_id] = {
            "id": video_id,
            "catalog_id": catalog_song_id,
            "title": safe_title,
            "artist": channel,
            "thumbnail": thumbnail,
            "percent": 5,
            "status": "Starting download...",
            "speed": "--",
        }

    # Safety duration check (> 9 minutes blocked for automatic music grabs)
    if duration and int(duration) > 540:
        with DOWNLOAD_LOCK:
            ACTIVE_DOWNLOADS[video_id]["percent"] = 0
            ACTIVE_DOWNLOADS[video_id]["status"] = f"Skipped: Track exceeds safety guard ({format_duration(duration)})"
            ACTIVE_DOWNLOADS[video_id]["speed"] = "Blocked"
        return

    out_template = str(MUSIC_DIR / (out_filename[:-4] + ".%(ext)s"))
    cmd = [
        YTDLP_BIN,
        "--extractor-args", "youtube:player_client=android,ios;player_skip=webpage,configs",
        "--concurrent-fragments", "4",
        "--retries", "10",
        "--fragment-retries", "10",
        "-f", "ba[ext=m4a]/ba/b",
        "-x",
        "--audio-format", "mp3",
        "--postprocessor-args", "ffmpeg:-threads 4 -b:a 192k -compression_level 9 -write_xing 1",
        "--newline",
        "--no-warnings",
        "--embed-thumbnail",
        "--add-metadata",
        "-o", out_template,
        f"https://www.youtube.com/watch?v={video_id}",
    ]
    if FFMPEG_BIN and Path(FFMPEG_BIN).exists():
        cmd.extend(["--ffmpeg-location", FFMPEG_BIN])

    startupinfo = None
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            startupinfo=startupinfo,
        )

        for line in proc.stdout:
            line = line.strip()
            if "[download]" in line and "%" in line:
                try:
                    parts = line.split("%")[0].split()
                    val = float(parts[-1])
                    p = min(90.0, 10.0 + (val * 0.75))
                    with DOWNLOAD_LOCK:
                        if video_id in ACTIVE_DOWNLOADS:
                            ACTIVE_DOWNLOADS[video_id]["percent"] = round(p, 1)
                            ACTIVE_DOWNLOADS[video_id]["status"] = f"Downloading {round(val)}%"
                            if "at" in line:
                                speed_part = line.split("at")[-1].split("ETA")[0].strip()
                                ACTIVE_DOWNLOADS[video_id]["speed"] = speed_part
                except Exception:
                    pass
            elif "[ExtractAudio]" in line or "[ffmpeg]" in line:
                with DOWNLOAD_LOCK:
                    if video_id in ACTIVE_DOWNLOADS:
                        ACTIVE_DOWNLOADS[video_id]["percent"] = 92
                        ACTIVE_DOWNLOADS[video_id]["status"] = "Tagging ID3 & Artwork..."

        proc.wait()

        final_file = MUSIC_DIR / out_filename
        if not final_file.exists():
            stem = out_filename[:-4]
            candidates = list(MUSIC_DIR.glob(f"{stem}.*"))
            for c in candidates:
                if not c.name.endswith((".nomedia", ".json")):
                    final_file = c
                    out_filename = c.name
                    break

        file_size_mb = round(final_file.stat().st_size / (1024 * 1024), 2) if final_file.exists() else 0
        cached_thumb = cache_cover_image(catalog_song_id or video_id, thumbnail)

        record = {
            "id": video_id,
            "catalog_id": catalog_song_id,
            "title": safe_title,
            "artist": channel,
            "duration": int(duration or 180),
            "duration_string": format_duration(duration or 180),
            "year": year or 0,
            "language": language or "",
            "filename": out_filename,
            "filesize_mb": file_size_mb,
            "thumbnail": cached_thumb,
            "timestamp": int(time.time()),
            "stream_url": f"http://127.0.0.1:{ACTIVE_SERVER_PORT}/stream/{urllib.parse.quote(out_filename)}",
        }
        save_to_catalog(record)

        if catalog_song_id and catalog_song_id in REC_ENGINE.songs_by_id:
            REC_ENGINE.record_song_interaction(REC_ENGINE.songs_by_id[catalog_song_id], downloaded=True)
        else:
            REC_ENGINE.record_song_interaction(title=safe_title, artist=channel, song_id=video_id, downloaded=True)

        with DOWNLOAD_LOCK:
            if video_id in ACTIVE_DOWNLOADS:
                ACTIVE_DOWNLOADS[video_id]["percent"] = 100
                ACTIVE_DOWNLOADS[video_id]["status"] = "Saved to Vault"
                ACTIVE_DOWNLOADS[video_id]["speed"] = "Done"

        def cleanup():
            time.sleep(10)
            with DOWNLOAD_LOCK:
                ACTIVE_DOWNLOADS.pop(video_id, None)

        threading.Thread(target=cleanup, daemon=True).start()
    except Exception as e:
        print(f"Download worker exception: {e}")
        with DOWNLOAD_LOCK:
            if video_id in ACTIVE_DOWNLOADS:
                ACTIVE_DOWNLOADS[video_id]["status"] = f"Failed: {e}"
                ACTIVE_DOWNLOADS[video_id]["percent"] = 0


# 5. Library Management & Synchronization
def save_to_catalog(record: dict) -> None:
    try:
        catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    except Exception:
        catalog = []
    catalog = [t for t in catalog if t.get("filename") != record.get("filename")]
    catalog.insert(0, record)
    CATALOG_FILE.write_text(json.dumps(catalog, indent=2), encoding="utf-8")


def get_library_catalog() -> list[dict]:
    try:
        catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    except Exception:
        catalog = []

    active_files = {}
    for p in MUSIC_DIR.glob("*"):
        if p.is_file() and not p.name.startswith(".") and p.name != "tracks_catalog.json":
            active_files[p.name] = p

    valid_catalog = []
    seen_files = set()
    for item in catalog:
        fn = item.get("filename")
        if fn in active_files:
            file_obj = active_files[fn]
            item["filesize_mb"] = round(file_obj.stat().st_size / (1024 * 1024), 2)
            item["stream_url"] = f"http://127.0.0.1:{ACTIVE_SERVER_PORT}/stream/{urllib.parse.quote(fn)}"
            valid_catalog.append(item)
            seen_files.add(fn)

    for fn, file_obj in active_files.items():
        if fn not in seen_files:
            stem = file_obj.stem
            valid_catalog.append({
                "id": f"local_{int(file_obj.stat().st_mtime)}_{fn[:8]}",
                "title": stem,
                "artist": "Local Offline",
                "duration": 180,
                "duration_string": "3:00",
                "filename": fn,
                "filesize_mb": round(file_obj.stat().st_size / (1024 * 1024), 2),
                "thumbnail": "",
                "timestamp": int(file_obj.stat().st_mtime),
                "stream_url": f"http://127.0.0.1:{ACTIVE_SERVER_PORT}/stream/{urllib.parse.quote(fn)}",
            })

    CATALOG_FILE.write_text(json.dumps(valid_catalog, indent=2), encoding="utf-8")
    REC_ENGINE.sync_library_tracks(valid_catalog)
    return valid_catalog


def delete_track_records(track_ids: list[str]) -> list[dict]:
    id_set = set(track_ids)
    try:
        catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    except Exception:
        catalog = []

    remaining = []
    for item in catalog:
        if item.get("id") in id_set:
            fn = item.get("filename")
            if fn:
                p = MUSIC_DIR / fn
                if p.exists():
                    try:
                        p.unlink()
                    except Exception as e:
                        print(f"Could not unlink {p}: {e}")
        else:
            remaining.append(item)

    CATALOG_FILE.write_text(json.dumps(remaining, indent=2), encoding="utf-8")
    return get_library_catalog()


def compute_storage_stats() -> dict:
    lib = get_library_catalog()
    total_bytes = sum(
        p.stat().st_size
        for p in MUSIC_DIR.glob("*")
        if p.is_file() and not p.name.startswith(".") and p.name != "tracks_catalog.json"
    )
    return {
        "total_tracks": len(lib),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "storage_path": str(MUSIC_DIR),
        "nomedia_active": NOMEDIA_SENTINEL.exists(),
    }


# 6. HTTP REST & Range Server
class ChitauriDesktopServer(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", f"http://127.0.0.1:{ACTIVE_SERVER_PORT}")
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Range, Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/api/for_you":
            lang = query.get("lang", ["all"])[0]
            era = query.get("era", ["For You"])[0]
            mood = query.get("mood", [""])[0]
            sort_by = query.get("sort", ["recommended"])[0]
            refresh = int(query.get("refresh", ["0"])[0] or 0)
            offset = int(query.get("offset", ["0"])[0] or 0)
            limit = int(query.get("limit", ["40"])[0] or 40)
            recent_titles = [t.get("title", "") for t in get_library_catalog()[:4]]
            data = REC_ENGINE.query_for_you(
                language=lang,
                era=era,
                mood_cat=mood,
                sort_by=sort_by,
                refresh_counter=refresh,
                offset=offset,
                limit=limit,
                recent_titles=recent_titles,
            )
            self._send_json(data)
            return

        if path == "/api/similar":
            sid = query.get("id", [""])[0]
            k = int(query.get("k", ["8"])[0] or 8)
            self._send_json({"items": REC_ENGINE.find_similar_knn(sid, k=k)})
            return

        if path == "/api/search":
            q = query.get("q", [""])[0].strip()
            self._send_json(perform_search(q))
            return

        if path == "/api/stream_url":
            video_id = query.get("id", [""])[0].strip()
            if not video_id:
                self._send_json({"error": "Missing video id"}, status=400)
                return
            self._send_json(resolve_live_stream_url(video_id))
            return

        if path == "/api/library":
            tracks = get_library_catalog()
            pl_state = load_playlists_state()
            self._send_json({
                "tracks": tracks,
                "favorites": pl_state["favorites"],
                "playlists": pl_state["playlists"],
            })
            return

        if path == "/api/downloads/status":
            with DOWNLOAD_LOCK:
                items = list(ACTIVE_DOWNLOADS.values())
            self._send_json({"downloads": items})
            return

        if path == "/api/stats":
            self._send_json(compute_storage_stats())
            return

        if path == "/api/preferences":
            prefs = load_prefs_state()
            prefs["taste_summary"] = REC_ENGINE.get_taste_summary()
            self._send_json(prefs)
            return

        if path.startswith("/stream/"):
            rel_name = urllib.parse.unquote(path[len("/stream/"):])
            try:
                file_path = (MUSIC_DIR / rel_name).resolve()
                if not file_path.is_relative_to(MUSIC_DIR.resolve()):
                    self.send_error(403, "Access denied")
                    return
            except Exception:
                self.send_error(400, "Bad Request")
                return
            if not file_path.exists() or not file_path.is_file():
                self.send_error(404, "Audio file not found")
                return
            self._serve_audio_file(file_path)
            return

        if path.startswith("/covers/"):
            rel_name = urllib.parse.unquote(path[len("/covers/"):])
            try:
                fp = (COVERS_DIR / rel_name).resolve()
                if not fp.is_relative_to(COVERS_DIR.resolve()) or not fp.exists():
                    self.send_error(404)
                    return
                self._send_bytes(fp.read_bytes(), "image/jpeg")
            except Exception:
                self.send_error(404)
            return

        if path.startswith("/mix_covers/"):
            rel_name = Path(urllib.parse.unquote(path[len("/mix_covers/"):])).name
            asset = resolve_asset_path(
                f"mix_covers/{rel_name}",
                f"desktop_app/mix_covers/{rel_name}",
                f"chitauri_flutter/assets/mix_covers/{rel_name}",
            )
            if asset and asset.exists():
                self._send_bytes(asset.read_bytes(), "image/png")
                return
            self.send_error(404)
            return

        if path in ("/", "/index.html"):
            index_path = resolve_asset_path("index.html", "desktop_app/index.html")
            if index_path:
                self._send_bytes(index_path.read_bytes(), "text/html; charset=utf-8")
                return

        if path == "/logo.png":
            logo_path = resolve_asset_path("logo.png", "desktop_app/logo.png", "assets/logo.png")
            if logo_path:
                self._send_bytes(logo_path.read_bytes(), "image/png")
                return

        if path in ("/logo.ico", "/favicon.ico"):
            ico_path = resolve_asset_path("logo.ico", "desktop_app/logo.ico", "assets/logo.ico")
            if ico_path:
                self._send_bytes(ico_path.read_bytes(), "image/x-icon")
                return

        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length) if content_length > 0 else b"{}"
        try:
            payload = json.loads(post_data.decode("utf-8"))
        except Exception:
            payload = {}

        if path == "/api/random_forest_shuffle":
            lang = (payload.get("language") or "all").lower()
            count = int(payload.get("count") or 18)
            pool = [s for s in REC_ENGINE.all_songs if (lang == "all" or s["language"] == lang)]
            self._send_json({"items": REC_ENGINE.random_forest_shuffle(pool, count=count)})
            return

        if path == "/api/catalog/play":
            song_id = payload.get("id", "")
            song = REC_ENGINE.songs_by_id.get(song_id) or payload.get("song")
            if not song:
                self._send_json({"error": "Song not found"}, status=404)
                return
            resolved = resolve_catalog_song_to_youtube(song)
            if not resolved or not resolved.get("id"):
                self._send_json({"error": "Could not resolve audio stream"}, status=404)
                return
            stream_info = resolve_live_stream_url(resolved["id"])
            if stream_info.get("url"):
                if song_id in REC_ENGINE.songs_by_id:
                    REC_ENGINE.record_song_interaction(REC_ENGINE.songs_by_id[song_id], downloaded=False)
                self._send_json({
                    "id": resolved["id"],
                    "catalog_id": song.get("id", ""),
                    "title": song.get("title", resolved.get("title", "")),
                    "artist": f"{song.get('movie', '')} · {song.get('composer', '')}".strip(" ·"),
                    "thumbnail": song.get("bannerUrl") or resolved.get("thumbnail") or "/logo.png",
                    "stream_url": stream_info["url"],
                    "duration": resolved.get("duration") or 180,
                })
                return
            self._send_json({"error": "Stream unavailable"}, status=502)
            return

        if path == "/api/catalog/download":
            song_id = payload.get("id", "")
            song = REC_ENGINE.songs_by_id.get(song_id) or payload.get("song")
            if not song:
                self._send_json({"error": "Song not found"}, status=404)
                return

            def _resolve_and_dl():
                resolved = resolve_catalog_song_to_youtube(song)
                if not resolved or not resolved.get("id"):
                    return
                thumb = song.get("bannerUrl") or resolved.get("thumbnail") or ""
                artist = f"{song.get('composer', '')} · {song.get('movie', '')}".strip(" ·") or resolved.get("channel", "Artist")
                trigger_download(
                    resolved["id"],
                    song.get("title") or resolved.get("title", "Track"),
                    artist,
                    thumb,
                    duration=int(resolved.get("duration") or 180),
                    year=int(song.get("year") or 0),
                    language=song.get("language", ""),
                    catalog_song_id=song.get("id", ""),
                )

            threading.Thread(target=_resolve_and_dl, daemon=True).start()
            self._send_json({"status": "resolving", "id": song_id})
            return

        if path == "/api/catalog/dismiss":
            REC_ENGINE.dismiss_song(payload.get("id", ""))
            self._send_json({"status": "dismissed"})
            return

        if path == "/api/download":
            video_id = payload.get("id", "")
            if not video_id:
                self._send_json({"error": "Missing video id"}, status=400)
                return
            trigger_download(
                video_id,
                payload.get("title", ""),
                payload.get("channel", ""),
                payload.get("thumbnail", ""),
                is_duplicate=bool(payload.get("is_duplicate", False)),
                duration=int(payload.get("duration") or 0),
            )
            self._send_json({"status": "started", "id": video_id})
            return

        if path == "/api/delete":
            updated_lib = delete_track_records([payload.get("id", "")])
            self._send_json(updated_lib)
            return

        if path == "/api/delete_batch":
            ids = payload.get("ids") or []
            updated_lib = delete_track_records([str(i) for i in ids])
            self._send_json(updated_lib)
            return

        if path == "/api/library/favorite":
            tid = str(payload.get("id") or "")
            pl_state = load_playlists_state()
            favs = pl_state["favorites"]
            if tid in favs:
                favs.remove(tid)
                active = False
            elif tid:
                favs.append(tid)
                active = True
            else:
                active = False
            save_json_file(PLAYLISTS_FILE, pl_state)
            self._send_json({"favorites": favs, "active": active})
            return

        if path == "/api/playlists/create":
            name = (payload.get("name") or "").strip()
            pl_state = load_playlists_state()
            if name:
                pl = {
                    "id": f"pl_{int(time.time() * 1000)}",
                    "name": name,
                    "track_ids": [],
                    "created_at": int(time.time()),
                }
                pl_state["playlists"].append(pl)
                save_json_file(PLAYLISTS_FILE, pl_state)
            self._send_json(pl_state)
            return

        if path == "/api/playlists/delete":
            pid = payload.get("id", "")
            pl_state = load_playlists_state()
            pl_state["playlists"] = [p for p in pl_state["playlists"] if p.get("id") != pid]
            save_json_file(PLAYLISTS_FILE, pl_state)
            self._send_json(pl_state)
            return

        if path == "/api/playlists/add_track":
            pid = payload.get("playlist_id", "")
            tid = payload.get("track_id", "")
            pl_state = load_playlists_state()
            for p in pl_state["playlists"]:
                if p.get("id") == pid and tid and tid not in p["track_ids"]:
                    p["track_ids"].append(tid)
            save_json_file(PLAYLISTS_FILE, pl_state)
            self._send_json(pl_state)
            return

        if path == "/api/playlists/remove_track":
            pid = payload.get("playlist_id", "")
            tid = payload.get("track_id", "")
            pl_state = load_playlists_state()
            for p in pl_state["playlists"]:
                if p.get("id") == pid:
                    p["track_ids"] = [t for t in p["track_ids"] if t != tid]
            save_json_file(PLAYLISTS_FILE, pl_state)
            self._send_json(pl_state)
            return

        if path == "/api/preferences":
            prefs = load_prefs_state()
            for key in ("userName", "favoriteGenre", "preferredLanguages", "forYouViewMode", "libraryViewMode"):
                if key in payload:
                    prefs[key] = payload[key]
            save_json_file(PREFS_FILE, prefs)
            prefs["taste_summary"] = REC_ENGINE.get_taste_summary()
            self._send_json(prefs)
            return

        if path == "/api/taste/reset":
            REC_ENGINE.reset_taste_profile()
            self._send_json({"status": "reset", "taste_summary": REC_ENGINE.get_taste_summary()})
            return

        if path == "/api/cache/clear":
            removed = 0
            for p in COVERS_DIR.glob("*"):
                if p.is_file():
                    try:
                        p.unlink()
                        removed += 1
                    except Exception:
                        pass
            self._send_json({"status": "cleared", "removed": removed})
            return

        if path == "/api/open_folder":
            if os.name == "nt":
                os.startfile(str(MUSIC_DIR))
            self._send_json({"status": "opened", "path": str(MUSIC_DIR)})
            return

        if path == "/api/install_shortcuts":
            ensure_windows_shortcuts()
            self._send_json({"status": "installed"})
            return

        if path == "/api/save_screenshot":
            name = Path(payload.get("name", "screenshot.png")).name
            data_str = payload.get("data", "")
            if "," in data_str:
                data_str = data_str.split(",", 1)[1]
            try:
                img_bytes = base64.b64decode(data_str)
                target_path = Path(__file__).resolve().parent.parent / name
                target_path.write_bytes(img_bytes)
                self._send_json({"status": "saved", "path": str(target_path)})
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        self.send_error(404, "Not Found")

    def _send_bytes(self, data: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, data, status: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_audio_file(self, file_path: Path) -> None:
        size = file_path.stat().st_size
        range_header = self.headers.get("Range")
        ext = file_path.suffix.lower()
        content_type = "audio/mpeg" if ext == ".mp3" else ("audio/mp4" if ext == ".m4a" else "audio/ogg")

        if not range_header:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            with open(file_path, "rb") as f:
                shutil.copyfileobj(f, self.wfile)
            return

        try:
            parts = range_header.strip().replace("bytes=", "").split("-")
            start = int(parts[0]) if parts[0] else 0
            end = int(parts[1]) if parts[1] else size - 1
            if end >= size:
                end = size - 1
            length = end - start + 1

            self.send_response(206)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()

            with open(file_path, "rb") as f:
                f.seek(start)
                remaining = length
                chunk_size = 64 * 1024
                while remaining > 0:
                    chunk = f.read(min(chunk_size, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except Exception:
            pass

    def log_message(self, format, *args):
        pass


# 7. Windows Desktop App & Start Menu Integration
def ensure_windows_shortcuts():
    if os.name != "nt":
        return

    exe_path = Path(sys.executable).resolve()
    if "python" in exe_path.name.lower():
        candidate = Path(__file__).resolve().parent.parent / "chitauri.exe"
        if candidate.exists():
            exe_path = candidate
        else:
            return

    app_install_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "Programs" / "Chitauri"
    app_install_dir.mkdir(parents=True, exist_ok=True)
    target_exe = app_install_dir / "chitauri.exe"
    target_ico = app_install_dir / "logo.ico"

    ico_source = resolve_asset_path("logo.ico", "desktop_app/logo.ico", "assets/logo.ico")
    if ico_source and ico_source.exists():
        try:
            if not target_ico.exists() or target_ico.stat().st_size != ico_source.stat().st_size:
                shutil.copy2(ico_source, target_ico)
        except Exception:
            pass

    final_exe = exe_path
    if exe_path.resolve() != target_exe.resolve():
        try:
            shutil.copy2(exe_path, target_exe)
            final_exe = target_exe
        except Exception:
            final_exe = target_exe if target_exe.exists() else exe_path

    icon_loc = str(target_ico) if target_ico.exists() else str(final_exe)
    desktop_lnk = Path.home() / "Desktop" / "Chitauri.lnk"
    start_dir = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    start_dir.mkdir(parents=True, exist_ok=True)
    start_lnk = start_dir / "Chitauri.lnk"

    ps_code = f"""
$ws = New-Object -ComObject WScript.Shell

$s1 = $ws.CreateShortcut('{desktop_lnk}')
$s1.TargetPath = '{final_exe}'
$s1.IconLocation = '{icon_loc},0'
$s1.Description = 'Chitauri Audio Suite'
$s1.WorkingDirectory = '{final_exe.parent}'
$s1.Save()

$s2 = $ws.CreateShortcut('{start_lnk}')
$s2.TargetPath = '{final_exe}'
$s2.IconLocation = '{icon_loc},0'
$s2.Description = 'Chitauri Audio Suite'
$s2.WorkingDirectory = '{final_exe.parent}'
$s2.Save()

try {{
    $rk = 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\chitauri.exe'
    if (-not (Test-Path $rk)) {{ New-Item -Path $rk -Force | Out-Null }}
    Set-ItemProperty -Path $rk -Name '(Default)' -Value '{final_exe}'
    Set-ItemProperty -Path $rk -Name 'Path' -Value '{final_exe.parent}'

    $uk = 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\ChitauriAudioSuite'
    if (-not (Test-Path $uk)) {{ New-Item -Path $uk -Force | Out-Null }}
    Set-ItemProperty -Path $uk -Name 'DisplayName' -Value 'Chitauri Audio Suite'
    Set-ItemProperty -Path $uk -Name 'DisplayIcon' -Value '{icon_loc},0'
    Set-ItemProperty -Path $uk -Name 'DisplayVersion' -Value '1.0.0'
    Set-ItemProperty -Path $uk -Name 'Publisher' -Value 'Chitauri Audio (GPL-3.0)'
    Set-ItemProperty -Path $uk -Name 'InstallLocation' -Value '{final_exe.parent}'
    Set-ItemProperty -Path $uk -Name 'NoModify' -Value 1 -Type DWord
    Set-ItemProperty -Path $uk -Name 'NoRepair' -Value 1 -Type DWord
}} catch {{}}
"""
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_code],
            startupinfo=startupinfo,
            check=False,
            timeout=10,
        )
    except Exception as e:
        print(f"Shortcut setup note: {e}")


# 8. Start HTTP Server & Desktop Window
def start_server() -> str:
    global ACTIVE_SERVER_PORT
    server = ThreadingHTTPServer(("127.0.0.1", 0), ChitauriDesktopServer)
    ACTIVE_SERVER_PORT = server.server_port
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return f"http://127.0.0.1:{ACTIVE_SERVER_PORT}"


def main():
    icon_path = None
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.chitauri.audio.desktop")
        except Exception:
            pass

        try:
            ensure_windows_shortcuts()
        except Exception as e:
            print(f"Auto shortcut error: {e}")

        ico = resolve_asset_path("logo.ico", "desktop_app/logo.ico", "assets/logo.ico")
        if ico:
            icon_path = str(ico)

    server_url = start_server()
    print(f"Chitauri Desktop Server running on {server_url}")

    webview.create_window(
        title="Chitauri Audio Suite",
        url=f"{server_url}/index.html",
        width=1260,
        height=820,
        min_size=(980, 640),
        resizable=True,
        background_color="#09090B",
    )

    webview.start(
        debug=False,
        gui="edgechromium" if os.name == "nt" else None,
        icon=icon_path,
        private_mode=False,
        storage_path=str(STATE_DIR / "webview_cache"),
    )


if __name__ == "__main__":
    main()
