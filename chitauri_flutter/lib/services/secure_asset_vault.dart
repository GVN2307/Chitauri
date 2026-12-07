import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:flutter/services.dart' show rootBundle;

/// Loads obfuscated, zlib-compressed assets from `assets/vault.bin`
/// so internal model/catalog JSON files do not need to sit in plaintext.
class SecureAssetVault {
  static final SecureAssetVault instance = SecureAssetVault._();
  SecureAssetVault._();

  Map<String, String>? _entries;

  Future<String?> loadString(String assetKey) async {
    await _ensureLoaded();
    if (_entries != null && _entries!.containsKey(assetKey)) {
      return _entries![assetKey];
    }
    try {
      return await rootBundle.loadString(assetKey);
    } catch (_) {
      return null;
    }
  }

  Future<void> _ensureLoaded() async {
    if (_entries != null) return;
    try {
      final data = await rootBundle.load('assets/vault.bin');
      _entries = decodeVaultBytes(data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes));
    } catch (_) {
      _entries = const {};
    }
  }

  /// Decodes `vault.bin` bytes into a key -> JSON string map.
  static Map<String, String> decodeVaultBytes(Uint8List bytes) {
    if (bytes.length < 6) return const {};
    if (String.fromCharCodes(bytes.sublist(0, 5)) != 'CHTV1') {
      return const {};
    }
    final payload = bytes.sublist(5);
    int s0 = 0x43686974;
    int s1 = 0x61757269;
    int s2 = 0x5661756C;
    int s3 = 0x74323032;

    final compressed = Uint8List(payload.length);
    for (int i = 0; i < payload.length; i++) {
      final t = (s0 ^ ((s0 << 11) & 0xFFFFFFFF)) & 0xFFFFFFFF;
      s0 = s1;
      s1 = s2;
      s2 = s3;
      s3 = (s3 ^ (s3 >> 19) ^ t ^ (t >> 8)) & 0xFFFFFFFF;
      compressed[i] = payload[i] ^ (s3 & 0xFF);
    }

    final raw = zlib.decode(compressed);
    final decoded = jsonDecode(utf8.decode(raw)) as Map<String, dynamic>;
    return decoded.map((k, v) => MapEntry(k, v.toString()));
  }
}
