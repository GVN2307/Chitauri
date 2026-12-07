import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/services/secure_asset_vault.dart';
import 'package:chitauri_flutter/services/storage_service.dart';
import 'package:chitauri_flutter/services/taste_profiler.dart';
import 'package:chitauri_flutter/models/track.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Phase 1 Core Invariants Tests', () {
    test('CORE-03: sanitizeFilename strips illegal chars, traversal, and caps at 120 chars', () {
      expect(
        StorageService.sanitizeFilename('../../etc/passwd'),
        '____etc_passwd',
      );
      expect(
        StorageService.sanitizeFilename('Song: <Test>? *Name*|/\\"\x00'),
        'Song_ _Test__ _Name_____',
      );
      final longName = 'A' * 150;
      expect(StorageService.sanitizeFilename(longName).length, 120);
      expect(StorageService.sanitizeFilename('   '), 'chitauri_track');
    });

    test('CORE-04: TasteProfiler.purgeProfile resets weights and session impressions', () async {
      final profiler = TasteProfiler.instance;
      await profiler.recordPlay(
        Track(
          id: 't1',
          title: 'Test Track',
          artist: 'Test Composer',
          filePath: '/tmp/test.m4a',
          durationSecs: 180,
          fileSize: 3200000,
        ),
      );
      expect(profiler.getComposerWeight('Test Composer'), greaterThan(0.0));

      await profiler.purgeProfile();
      expect(profiler.getComposerWeight('Test Composer'), 0.0);
    });

    test('Hardening Layer 2: SecureAssetVault decodes obfuscated vault.bin', () {
      final vaultFile = File('assets/vault.bin');
      expect(vaultFile.existsSync(), isTrue);
      final entries = SecureAssetVault.decodeVaultBytes(vaultFile.readAsBytesSync());
      expect(entries.containsKey('assets/models/tune_dna_audio_model.json'), isTrue);
      expect(entries.containsKey('assets/models/tune_dna_weights.json'), isTrue);
    });
  });
}
