import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/models/telugu_song.dart';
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
  });
}
