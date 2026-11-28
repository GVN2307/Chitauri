import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/models/telugu_song.dart';
import 'package:chitauri_flutter/models/track.dart';
import 'package:chitauri_flutter/services/recommendation_ml_engine.dart';

void main() {
  group('Suite 8: Recommendation ML Engine & KNN Mood Tests', () {
    final engine = RecommendationMlEngine.instance;

    final sampleSongs = [
      const TeluguSong(
        id: 'tel_2020_mass_01',
        title: 'Blockbuster Beat',
        movie: 'Action Dhamaka',
        year: 2021,
        decade: '2020s',
        composer: 'Thaman S',
        singers: ['Ram Miriyala'],
        mood: 'Mass / Folk',
        popularity: 92,
        bpm: 145,
        energyLevel: 0.95,
      ),
      const TeluguSong(
        id: 'tel_2020_mass_02',
        title: 'Dappu Dhol',
        movie: 'Street Festival',
        year: 2022,
        decade: '2020s',
        composer: 'Devi Sri Prasad',
        singers: ['Rahul Sipligunj'],
        mood: 'Mass / Folk',
        popularity: 88,
        bpm: 140,
        energyLevel: 0.92,
      ),
      const TeluguSong(
        id: 'tel_2023_melody_01',
        title: 'Chirugaali Pata',
        movie: 'Love Diary',
        year: 2023,
        decade: '2020s',
        composer: 'Hesham Abdul Wahab',
        singers: ['Sid Sriram'],
        mood: 'Melody',
        popularity: 85,
        bpm: 90,
        energyLevel: 0.45,
      ),
      const TeluguSong(
        id: 'tel_1985_retro_01',
        title: 'Mounamelanoyi',
        movie: 'Sagara Sangamam',
        year: 1983,
        decade: '1980s',
        composer: 'Ilaiyaraaja',
        singers: ['S. P. Balasubrahmanyam', 'S. Janaki'],
        mood: 'Melody',
        popularity: 96,
        bpm: 82,
        energyLevel: 0.40,
      ),
      const TeluguSong(
        id: 'tel_2024_chill_01',
        title: 'Midnight Rain',
        movie: 'Night Lights',
        year: 2024,
        decade: '2020s',
        composer: 'Vivek Sagar',
        singers: ['Armaan Malik'],
        mood: 'Chill / Lo-Fi',
        popularity: 76,
        bpm: 75,
        energyLevel: 0.32,
      ),
    ];

    test('AudioFeatureVector properly normalizes tempo, energy and mood dimensions', () {
      final massVec = AudioFeatureVector.fromSong(sampleSongs[0]);
      final melodyVec = AudioFeatureVector.fromSong(sampleSongs[2]);

      expect(massVec.energy, greaterThan(0.85));
      expect(massVec.bpmNormalized, greaterThan(0.70));
      expect(melodyVec.energy, lessThan(0.60));
      expect(melodyVec.acousticness, greaterThan(0.50));

      final distToSelf = massVec.distanceTo(massVec);
      expect(distToSelf, equals(0.0));

      final distMassToMelody = massVec.distanceTo(melodyVec);
      expect(distMassToMelody, greaterThan(0.20));

      final cosSim = massVec.cosineSimilarityWith(massVec);
      expect(cosSim, closeTo(1.0, 0.001));
    });

    test('KNN correctly clusters songs by mood and retrieves closest acoustic neighbors', () {
      final seedMass = sampleSongs[0];
      final neighbors = engine.findKNearestNeighbors(seedMass, sampleSongs, k: 2);

      expect(neighbors.isNotEmpty, isTrue);
      // Closest neighbor to mass track should be the other high-energy mass track
      expect(neighbors.first.id, equals('tel_2020_mass_02'));

      final melodyCluster = engine.clusterByMoodKNN(sampleSongs, MoodCategory.breezyMelody, k: 2);
      expect(melodyCluster.isNotEmpty, isTrue);
      expect(melodyCluster.any((s) => s.mood.contains('Melody')), isTrue);
    });

    test('Random Forest Mood Shuffler executes stochastic multi-tree selection', () {
      final shuffled1 = engine.randomForestMoodShuffle(sampleSongs, count: 4, randomSeed: 101);
      final shuffled2 = engine.randomForestMoodShuffle(sampleSongs, count: 4, randomSeed: 9999);

      expect(shuffled1.length, equals(4));
      expect(shuffled2.length, equals(4));
      // Multi-tree exploration yields diverse candidate sets
      expect(shuffled1.any((s) => s.id == sampleSongs[0].id || s.id == sampleSongs[1].id), isTrue);
    });

    test('Contextual Mood Engine adapts to time-of-day and recent playback history', () {
      // 1. Morning (08:00) -> Breezy Melody
      final morning = DateTime(2026, 11, 24, 8, 30);
      final morningMood = engine.detectContextualMood(sampleSongs, currentTime: morning);
      expect(morningMood.category, equals(MoodCategory.breezyMelody));
      expect(morningMood.timeReason, contains('Morning Radiance'));

      // 2. Evening (18:00) -> Mass Energy
      final evening = DateTime(2026, 11, 24, 18, 0);
      final eveningMood = engine.detectContextualMood(sampleSongs, currentTime: evening);
      expect(eveningMood.category, equals(MoodCategory.massEnergy));
      expect(eveningMood.timeReason, contains('Evening Drive'));

      // 3. Late Night (23:00) -> Chill Lo-Fi
      final night = DateTime(2026, 11, 24, 23, 15);
      final nightMood = engine.detectContextualMood(sampleSongs, currentTime: night);
      expect(nightMood.category, equals(MoodCategory.chillLofi));
      expect(nightMood.timeReason, contains('Late Night'));

      // 4. History override: User playing high-energy mass songs at midnight
      final massTracks = <Track>[
        Track(id: '1', title: 'Mass Dappu Party', artist: 'DSP', filePath: '', durationSecs: 210, fileSize: 0),
        Track(id: '2', title: 'Action Mass Beat', artist: 'Thaman', filePath: '', durationSecs: 230, fileSize: 0),
      ];
      final historyMood = engine.detectContextualMood(sampleSongs, recentTracks: massTracks, currentTime: night);
      expect(historyMood.category, equals(MoodCategory.massEnergy));
      expect(historyMood.timeReason, contains('high-energy beats'));
    });
  });
}
