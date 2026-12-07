# Chitauri 4-Layer Anti-Reverse-Engineering & Security Hardening Plan

## Technical Reality
Any offline client binary (Android APK or Windows `.exe`) must eventually decode its own assets and execute logic on the user's device, so runtime memory inspection (`Frida` / debugger) can never be 100% impossible without moving sensitive logic server-side. However, these 4 layers prevent static decompilers (`apktool`, `jadx`, `unzip`, PyInstaller unpackers) from seeing readable file names, JSON models, or class/method structure.

---

## Layer 1: Flutter Dart Symbol & Path Obfuscation (Implemented)
- **Mechanism:** `flutter build apk --release --split-per-abi --obfuscate --split-debug-info=build/debug-info` in `build_apk.ps1`.
- **Effect:** Strips and mangles all Dart class names, method names, and source file paths inside `libapp.so`.

## Layer 2: Packed & Obfuscated Asset Vault (`vault.bin`) (Implemented)
- **Mechanism:** `scripts/pack_assets_vault.py` compresses (`zlib`) and obfuscates (`SHA-256` keystream XOR) all `assets/models/*.json` and `assets/catalog/*.json` into a single opaque `chitauri_flutter/assets/vault.bin`.
- **Runtime:** `SecureAssetVault` (`chitauri_flutter/lib/services/secure_asset_vault.dart`) decodes entries in memory at runtime.
- **Effect:** Removes readable JSON filenames and plaintext model/catalog payloads from `assets/flutter_assets/` in release APKs when plain JSONs are excluded from `pubspec.yaml` for hardened builds.

## Layer 3: Android R8 Full Mode & Class Repackaging (Implemented)
- **Mechanism:** `android.enableR8.fullMode=true` in `chitauri_flutter/android/gradle.properties` and `-repackageclasses 'o'` in `chitauri_flutter/android/app/proguard-rules.pro` with `minifyEnabled true` + `shrinkResources true`.
- **Effect:** Flattens Kotlin/Java package hierarchy and strips unused code/resources.

## Layer 4: Windows Desktop Native Compilation (Roadmap / Optional Build Mode)
- **Mechanism:** Replace PyInstaller `.pyc` bundling with **Nuitka** (`--onefile --standalone`) or **Cython** to compile `desktop_app/app.py` and `desktop_app/recommendation_engine.py` into native x64 machine code, and embed `desktop_app/index.html` as a compressed/encrypted C resource.
- **Boundary Fix (Implemented):** Restricted `desktop_app/app.py` CORS `Access-Control-Allow-Origin` from `*` to `http://127.0.0.1:<ACTIVE_SERVER_PORT>`.
