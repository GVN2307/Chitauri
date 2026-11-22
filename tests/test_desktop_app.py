import sys
import os
import time
import json
import urllib.request
import urllib.error
import threading
from pathlib import Path

# Add project root and desktop_app to sys.path
WORKSPACE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_DIR))
sys.path.insert(0, str(WORKSPACE_DIR / "desktop_app"))

from desktop_app.app import (
    ChitauriDesktopServer,
    MUSIC_DIR,
    NOMEDIA_SENTINEL,
    CATALOG_FILE,
    get_library_catalog,
    compute_storage_stats
)
from http.server import ThreadingHTTPServer

def run_all_tests():
    print("=" * 60)
    print("CHITAURI DESKTOP APP - UNIT & INTEGRATION TEST SUITE")
    print("=" * 60)
    
    # 1. Start Server on ephemeral port
    server = ThreadingHTTPServer(("127.0.0.1", 0), ChitauriDesktopServer)
    port = server.server_port
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    base_url = f"http://127.0.0.1:{port}"
    print(f"[*] Ephemeral Test Server started on {base_url}")
    
    # Track results
    passed = 0
    failed = 0

    def assert_test(name, condition, details=""):
        nonlocal passed, failed
        if condition:
            print(f"[PASS] {name}")
            passed += 1
        else:
            print(f"[FAIL] {name} - {details}")
            failed += 1

    try:
        # TEST 1: Storage Isolation & .nomedia Sentinel
        assert_test("Storage Sentinel Exists", NOMEDIA_SENTINEL.exists(), f"Path: {NOMEDIA_SENTINEL}")
        
        # TEST 2: GET /api/stats
        req = urllib.request.Request(f"{base_url}/api/stats")
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            assert_test("REST /api/stats HTTP 200", resp.status == 200)
            assert_test("REST /api/stats nomedia_active", data.get("nomedia_active") is True)
            assert_test("REST /api/stats storage_path match", str(MUSIC_DIR) in data.get("storage_path", ""))

        # TEST 3: GET /api/library
        req = urllib.request.Request(f"{base_url}/api/library")
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            assert_test("REST /api/library HTTP 200", resp.status == 200)
            assert_test("REST /api/library returns list", isinstance(data, list))

        # TEST 4: GET /api/downloads/status
        req = urllib.request.Request(f"{base_url}/api/downloads/status")
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            assert_test("REST /api/downloads/status HTTP 200", resp.status == 200)
            assert_test("REST /api/downloads/status has downloads array", "downloads" in data)

        # TEST 5: CORS Headers on OPTIONS /api/search
        req = urllib.request.Request(f"{base_url}/api/search", method="OPTIONS")
        with urllib.request.urlopen(req) as resp:
            assert_test("CORS OPTIONS HTTP 200", resp.status == 200)
            assert_test("CORS Allow-Origin *", resp.headers.get("Access-Control-Allow-Origin") == "*")
            assert_test("CORS Allow-Headers Range", "Range" in (resp.headers.get("Access-Control-Allow-Headers") or ""))

        # TEST 6: HTTP 200 Full Stream (No Range Header)
        test_file = MUSIC_DIR / "chitauri_test_stream.mp3"
        test_payload = b"CHITAURI_AUDIO_TEST_PAYLOAD_" * 400 # 11,200 bytes
        test_file.write_bytes(test_payload)
        
        req = urllib.request.Request(f"{base_url}/stream/chitauri_test_stream.mp3")
        with urllib.request.urlopen(req) as resp:
            body = resp.read()
            assert_test("Stream HTTP 200 Full Content", resp.status == 200)
            assert_test("Stream Content-Type audio/mpeg", resp.headers.get("Content-Type") == "audio/mpeg")
            assert_test("Stream Accept-Ranges bytes", resp.headers.get("Accept-Ranges") == "bytes")
            assert_test("Stream Content-Length match", int(resp.headers.get("Content-Length")) == len(test_payload))
            assert_test("Stream Body integrity match", body == test_payload)

        # TEST 7: HTTP 206 Partial Content (Range bytes=0-499)
        req = urllib.request.Request(f"{base_url}/stream/chitauri_test_stream.mp3", headers={"Range": "bytes=0-499"})
        with urllib.request.urlopen(req) as resp:
            body = resp.read()
            assert_test("Range Stream HTTP 206 Partial Content", resp.status == 206)
            assert_test("Range Content-Range header", resp.headers.get("Content-Range") == f"bytes 0-499/{len(test_payload)}")
            assert_test("Range Content-Length 500", int(resp.headers.get("Content-Length")) == 500)
            assert_test("Range Slice slice match", body == test_payload[0:500])

        # TEST 8: HTTP 206 Open-Ended Range (Range bytes=1000-)
        req = urllib.request.Request(f"{base_url}/stream/chitauri_test_stream.mp3", headers={"Range": "bytes=1000-"})
        with urllib.request.urlopen(req) as resp:
            body = resp.read()
            expected_len = len(test_payload) - 1000
            assert_test("Open-Ended Range HTTP 206", resp.status == 206)
            assert_test("Open-Ended Content-Range", resp.headers.get("Content-Range") == f"bytes 1000-{len(test_payload)-1}/{len(test_payload)}")
            assert_test("Open-Ended Content-Length", int(resp.headers.get("Content-Length")) == expected_len)
            assert_test("Open-Ended Body match", body == test_payload[1000:])

        # TEST 9: Path Traversal Vulnerability Defense
        traversal_blocked = False
        try:
            req = urllib.request.Request(f"{base_url}/stream/../../../../windows/win.ini")
            with urllib.request.urlopen(req) as resp:
                pass
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 400):
                traversal_blocked = True
        except Exception:
            traversal_blocked = True
        assert_test("Path Traversal /stream/../../../../windows/win.ini Blocked (HTTP 403)", traversal_blocked)

        # Clean up test file
        if test_file.exists():
            test_file.unlink()

    finally:
        server.shutdown()
        server.server_close()
        print(f"[*] Ephemeral Test Server stopped.")

    print("=" * 60)
    print(f"RESULTS: {passed} PASSED, {failed} FAILED")
    print("=" * 60)
    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    run_all_tests()
