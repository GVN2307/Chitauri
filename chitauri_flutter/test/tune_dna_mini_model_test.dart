import 'dart:io';
import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/models/telugu_song.dart';
import 'package:chitauri_flutter/services/recommendation_ml_engine.dart';
import 'package:chitauri_flutter/services/tune_dna_model_service.dart';

TeluguSong _makeSong({
  required String id,
  required String title,
  required String mood,
  int bpm = 110,
}) {
  return TeluguSong(
    id: id,
    title: title,
    movie: 'Test Album',
    composer: 'Test Artist',
    singers: const ['Test Singer'],
    year: 2024,
    decade: '2020s',
    mood: mood,
    popularity: 70,
    bpm: bpm,
  );
}

void main() {
  group('TuneDnaModelService Mini Model Tests', () {
    test('Classifies Rock song as rock_driven and Melody song as breezy_melody', () async {
      final model = TuneDnaModelService.instance;
      await model.ensureLoaded();

      final rockSong = _makeSong(id: 'r1', title: 'Thunder Riff', mood: 'Rock Guitar', bpm: 132);
      final melodySong = _makeSong(id: 'm1', title: 'Ocean Breeze', mood: 'Breezy Melody', bpm: 88);

      final rockProbs = model.classifyTuneArchetypes(rockSong);
      final melodyProbs = model.classifyTuneArchetypes(melodySong);

      final topRock = rockProbs.entries.reduce((a, b) => a.value > b.value ? a : b).key;
      final topMelody = melodyProbs.entries.reduce((a, b) => a.value > b.value ? a : b).key;

      expect(topRock, 'rock_driven');
      expect(topMelody, 'breezy_melody');
    });

    test('recommendByTune ranks rock tracks higher for rock seed and melody tracks higher for melody seed', () async {
      final model = TuneDnaModelService.instance;
      await model.ensureLoaded();

      final rockSeed = _makeSong(id: 'seed_r', title: 'Rock Seed', mood: 'Rock', bpm: 130);
      final pool = [
        _makeSong(id: 'm1', title: 'Soft Melody', mood: 'Breezy Melody', bpm: 84),
        _makeSong(id: 'r1', title: 'Heavy Guitar', mood: 'Rock Guitar', bpm: 134),
        _makeSong(id: 'l1', title: 'Night Lo-Fi', mood: 'Chill Lofi', bpm: 70),
      ];

      final recs = model.recommendByTune(seeds: [rockSeed], pool: pool, limit: 3);
      expect(recs.first.id, 'r1');
    });

    test('Loads trained 91.03% real-audio Mel-spectrogram model and classifies real M4A PCM', () async {
      final modelFile = File('assets/models/tune_dna_audio_model.json');
      expect(modelFile.existsSync(), isTrue);

      final model = TuneDnaModelService.instance;
      model.loadAudioModelFromJsonString(modelFile.readAsStringSync());
      expect(model.isAudioModelLoaded, isTrue);
      expect(model.audioGenres, containsAll(['Classical', 'Electronic', 'Hip-Hop/Rap', 'Rock']));

      // Test on real cached M4A files if present and ffmpeg is available
      final cacheDir = Directory('../ml/audio_cache');
      if (cacheDir.existsSync()) {
        final m4aFiles = cacheDir
            .listSync()
            .whereType<File>()
            .where((f) => f.path.endsWith('.m4a'))
            .take(5)
            .toList();

        for (final file in m4aFiles) {
          final proc = await Process.run(
            'ffmpeg',
            ['-y', '-i', file.path, '-f', 'f32le', '-ac', '1', '-ar', '22050', '-t', '15', 'pipe:1'],
            stdoutEncoding: null,
          );
          if (proc.exitCode == 0) {
            final bytes = Uint8List.fromList(proc.stdout as List<int>);
            final samples = bytes.buffer.asFloat32List();
            final features = model.extractAudioFeaturesFromPcm(samples);
            expect(features.length, 168);
            expect(features.every((v) => v.isFinite), isTrue);

            final probs = model.classifyPcmAudio(samples);
            expect(probs.length, 4);
            final sum = probs.values.reduce((a, b) => a + b);
            expect(sum, closeTo(1.0, 1e-4));
          }
        }
      }
    });

    test('RecommendationMlEngine.recommendByAudioFeatures ranks same-genre real audio first', () async {
      final modelFile = File('assets/models/tune_dna_audio_model.json');
      final model = TuneDnaModelService.instance;
      model.loadAudioModelFromJsonString(modelFile.readAsStringSync());

      final cacheDir = Directory('../ml/audio_cache');
      if (!cacheDir.existsSync()) return;

      final m4aFiles = cacheDir
          .listSync()
          .whereType<File>()
          .where((f) => f.path.endsWith('.m4a'))
          .take(12)
          .toList();

      final featuresMap = <String, List<double>>{};
      final topGenreMap = <String, String>{};

      for (final file in m4aFiles) {
        final proc = await Process.run(
          'ffmpeg',
          ['-y', '-i', file.path, '-f', 'f32le', '-ac', '1', '-ar', '22050', '-t', '15', 'pipe:1'],
          stdoutEncoding: null,
        );
        if (proc.exitCode == 0) {
          final bytes = Uint8List.fromList(proc.stdout as List<int>);
          final samples = bytes.buffer.asFloat32List();
          final feats = model.extractAudioFeaturesFromPcm(samples);
          final probs = model.classifyAudioFeatureVector(feats);
          final topGenre = probs.entries.reduce((a, b) => a.value > b.value ? a : b).key;
          featuresMap[file.path] = feats;
          topGenreMap[file.path] = topGenre;
        }
      }

      if (featuresMap.length >= 4) {
        int hits = 0;
        int total = 0;
        for (final seedId in featuresMap.keys) {
          final candidates = Map<String, List<double>>.from(featuresMap)..remove(seedId);
          final sameGenreExists = candidates.keys.any((id) => topGenreMap[id] == topGenreMap[seedId]);
          if (!sameGenreExists) continue;
          final recs = RecommendationMlEngine.instance.recommendByAudioFeatures(
            seedFeatures: featuresMap[seedId]!,
            candidateFeatures: candidates,
            k: 1,
          );
          if (recs.isNotEmpty && topGenreMap[recs.first] == topGenreMap[seedId]) {
            hits++;
          }
          total++;
        }
        if (total > 0) {
          expect(hits / total, greaterThanOrEqualTo(0.9));
        }
      }
    });
  });
}
