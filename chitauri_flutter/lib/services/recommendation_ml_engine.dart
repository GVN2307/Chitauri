import 'dart:math';
import '../models/telugu_song.dart';
import '../models/track.dart';
import 'tune_dna_model_service.dart';

/// Predefined core mood categories for the mood understanding engine
enum MoodCategory {
  breezyMelody,
  massEnergy,
  chillLofi,
  deepPathos,
  retroGold,
  upbeatParty,
}

/// Rich container holding detected mood state and intelligent suggestions
class MoodSuggestion {
  final MoodCategory category;
  final String title;
  final String subtitle;
  final String iconName;
  final String timeReason;
  final List<TeluguSong> recommendedTracks;

  const MoodSuggestion({
    required this.category,
    required this.title,
    required this.subtitle,
    required this.iconName,
    required this.timeReason,
    required this.recommendedTracks,
  });
}

/// Normalized 5-dimensional audio feature vector for machine learning
class AudioFeatureVector {
  final double bpmNormalized; // [0.0, 1.0] where 1.0 = 180 BPM
  final double energy;        // [0.0, 1.0] (high-tempo mass = 0.95, slow melody = 0.35)
  final double valence;       // [0.0, 1.0] (happy/peppy = 0.9, sad/pathos = 0.15)
  final double acousticness;  // [0.0, 1.0] (unplugged/flute = 0.9, synth/electronic = 0.1)
  final double eraScalar;     // [0.0, 1.0] (1970 = 0.0, 2025 = 1.0)
  final double popularity;    // [0.0, 1.0]

  const AudioFeatureVector({
    required this.bpmNormalized,
    required this.energy,
    required this.valence,
    required this.acousticness,
    required this.eraScalar,
    required this.popularity,
  });

  /// Extract normalized feature vector from a TeluguSong / SongItem
  factory AudioFeatureVector.fromSong(TeluguSong song) {
    // 1. Normalized BPM (estimate if not present)
    double bpm = 100.0;
    if (song.bpm != null && song.bpm! > 0) {
      bpm = song.bpm!.toDouble();
    } else {
      final tb = song.tempoBucket ?? song.tuneDna.tempoBucket;
      if (tb.contains('Slow')) {
        bpm = 72.0;
      } else if (tb.contains('Mid-Groove')) {
        bpm = 100.0;
      } else if (tb.contains('Upbeat')) {
        bpm = 125.0;
      } else if (tb.contains('High-Tempo') || tb.contains('Mass')) {
        bpm = 148.0;
      }
    }
    final bpmNorm = (bpm / 180.0).clamp(0.2, 1.0);

    // 2. Energy
    double energy = song.energyLevel ?? 0.5;
    if (song.energyLevel == null) {
      final m = song.mood.toLowerCase();
      if (m.contains('mass') || m.contains('folk') || m.contains('peppy') || m.contains('party')) {
        energy = 0.92;
      } else if (m.contains('pathos') || m.contains('sad') || m.contains('heartbreak')) {
        energy = 0.28;
      } else if (m.contains('classical')) {
        energy = 0.55;
      } else if (m.contains('romantic') || m.contains('melody')) {
        energy = 0.50;
      } else {
        energy = 0.60;
      }
    }

    // 3. Valence (Emotional positivity)
    double valence = 0.50;
    final m = song.mood.toLowerCase();
    if (m.contains('peppy') || m.contains('party') || m.contains('romantic')) {
      valence = 0.85;
    } else if (m.contains('mass') || m.contains('folk')) {
      valence = 0.78;
    } else if (m.contains('melody')) {
      valence = 0.65;
    } else if (m.contains('classical')) {
      valence = 0.58;
    } else if (m.contains('pathos') || m.contains('sad') || m.contains('heartbreak')) {
      valence = 0.20;
    }

    // 4. Acousticness
    double acoustic = 0.50;
    final inst = song.instrumentation ?? song.tuneDna.instrumentation;
    if (inst.contains('Acoustic') || inst.contains('Flute')) {
      acoustic = 0.90;
    } else if (inst.contains('Orchestral')) {
      acoustic = 0.65;
    } else if (inst.contains('Heavy Bass')) {
      acoustic = 0.30;
    } else if (inst.contains('Electronic') || inst.contains('Synth')) {
      acoustic = 0.15;
    }

    // 5. Era Scalar
    final era = ((song.year - 1970) / 55.0).clamp(0.0, 1.0);

    // 6. Popularity
    final pop = (song.popularity / 100.0).clamp(0.0, 1.0);

    return AudioFeatureVector(
      bpmNormalized: bpmNorm,
      energy: energy.clamp(0.0, 1.0),
      valence: valence.clamp(0.0, 1.0),
      acousticness: acoustic.clamp(0.0, 1.0),
      eraScalar: era,
      popularity: pop,
    );
  }

  /// Weighted Euclidean Distance to another audio vector
  double distanceTo(AudioFeatureVector other) {
    const double wBpm = 0.25;
    const double wEnergy = 0.25;
    const double wValence = 0.20;
    const double wAcoustic = 0.15;
    const double wEra = 0.10;
    const double wPop = 0.05;

    final dBpm = bpmNormalized - other.bpmNormalized;
    final dEn = energy - other.energy;
    final dVal = valence - other.valence;
    final dAc = acousticness - other.acousticness;
    final dEra = eraScalar - other.eraScalar;
    final dPop = popularity - other.popularity;

    return sqrt(
      (wBpm * dBpm * dBpm) +
      (wEnergy * dEn * dEn) +
      (wValence * dVal * dVal) +
      (wAcoustic * dAc * dAc) +
      (wEra * dEra * dEra) +
      (wPop * dPop * dPop),
    );
  }

  /// Cosine Similarity [0.0, 1.0]
  double cosineSimilarityWith(AudioFeatureVector other) {
    final dot = (bpmNormalized * other.bpmNormalized) +
        (energy * other.energy) +
        (valence * other.valence) +
        (acousticness * other.acousticness) +
        (eraScalar * other.eraScalar) +
        (popularity * other.popularity);

    final magA = sqrt(
      (bpmNormalized * bpmNormalized) +
      (energy * energy) +
      (valence * valence) +
      (acousticness * acousticness) +
      (eraScalar * eraScalar) +
      (popularity * popularity),
    );

    final magB = sqrt(
      (other.bpmNormalized * other.bpmNormalized) +
      (other.energy * other.energy) +
      (other.valence * other.valence) +
      (other.acousticness * other.acousticness) +
      (other.eraScalar * other.eraScalar) +
      (other.popularity * other.popularity),
    );

    if (magA == 0.0 || magB == 0.0) return 0.5;
    return (dot / (magA * magB)).clamp(0.0, 1.0);
  }
}

/// Single Decision Tree for Random Forest Ensemble
class _RandomDecisionTree {
  final int treeId;
  final double bpmThreshold;
  final double energyThreshold;
  final double valenceThreshold;
  final bool prioritizeEra;
  final String primarySplitFeature;

  _RandomDecisionTree({
    required this.treeId,
    required this.bpmThreshold,
    required this.energyThreshold,
    required this.valenceThreshold,
    required this.prioritizeEra,
    required this.primarySplitFeature,
  });

  /// Evaluates track alignment with this tree's split criterion
  double score(AudioFeatureVector vec, TeluguSong song) {
    double s = 0.5;
    switch (primarySplitFeature) {
      case 'energy':
        s += (vec.energy >= energyThreshold) ? 0.35 : -0.20;
        if (vec.bpmNormalized >= bpmThreshold) s += 0.15;
        break;
      case 'valence':
        s += (vec.valence >= valenceThreshold) ? 0.35 : -0.20;
        if (vec.acousticness >= 0.5) s += 0.15;
        break;
      case 'era':
        if (prioritizeEra) {
          s += (song.year >= 2010) ? 0.30 : 0.10;
        } else {
          s += (song.year < 2005) ? 0.30 : 0.10;
        }
        break;
      case 'rarity':
        s += (song.rarityScore * 0.40);
        break;
      default:
        s += (vec.energy * 0.25) + (vec.valence * 0.25);
    }
    return s.clamp(0.0, 1.0);
  }
}

/// Intelligent Machine Learning Recommendation Engine
/// Combining K-Nearest Neighbors (KNN), Random Forest Multi-Tree Discovery,
/// and Real-Time Mood Understanding.
class RecommendationMlEngine {
  static final RecommendationMlEngine instance = RecommendationMlEngine._internal();
  RecommendationMlEngine._internal() {
    _initializeRandomForest();
    TuneDnaModelService.instance.ensureLoaded();
  }

  final List<_RandomDecisionTree> _forestTrees = [];

  void _initializeRandomForest() {
    final rng = Random(1337);
    const features = ['energy', 'valence', 'era', 'rarity', 'balanced'];
    for (int i = 0; i < 12; i++) {
      _forestTrees.add(_RandomDecisionTree(
        treeId: i,
        bpmThreshold: 0.45 + (rng.nextDouble() * 0.35),
        energyThreshold: 0.30 + (rng.nextDouble() * 0.45),
        valenceThreshold: 0.30 + (rng.nextDouble() * 0.45),
        prioritizeEra: rng.nextBool(),
        primarySplitFeature: features[i % features.length],
      ));
    }
  }

  // ---------------------------------------------------------------------------
  // 1. K-NEAREST NEIGHBORS (KNN) MOOD CLUSTERING
  // ---------------------------------------------------------------------------

  /// Recommends tracks across all genres using the Tune-DNA mini model.
  List<TeluguSong> recommendByTune(
    List<TeluguSong> seeds,
    List<TeluguSong> pool, {
    int k = 18,
  }) {
    return TuneDnaModelService.instance.recommendByTune(
      seeds: seeds,
      pool: pool,
      limit: k,
    );
  }

  /// Recommends track IDs by real-audio Mel-spectrogram Tune-DNA similarity.
  List<String> recommendByAudioFeatures({
    required List<double> seedFeatures,
    required Map<String, List<double>> candidateFeatures,
    int k = 18,
  }) {
    return TuneDnaModelService.instance.recommendByAudioFeatures(
      seedFeatures: seedFeatures,
      candidateFeatures: candidateFeatures,
      limit: k,
    );
  }

  /// Connects and retrieves the K nearest songs to a seed track in acoustic space.
  List<TeluguSong> findKNearestNeighbors(
    TeluguSong seedSong,
    List<TeluguSong> candidatePool, {
    int k = 15,
  }) {
    if (candidatePool.isEmpty) return [];

    final seedVector = AudioFeatureVector.fromSong(seedSong);
    final scored = <MapEntry<TeluguSong, double>>[];

    for (final candidate in candidatePool) {
      if (candidate.id == seedSong.id) continue;
      final candVector = AudioFeatureVector.fromSong(candidate);
      final dist = seedVector.distanceTo(candVector);
      scored.add(MapEntry(candidate, dist));
    }

    // Sort ascending by Euclidean distance (closest acoustic neighbors first)
    scored.sort((a, b) => a.value.compareTo(b.value));
    return scored.take(k).map((e) => e.key).toList();
  }

  /// Groups songs into a specific mood cluster centroid using KNN distance
  List<TeluguSong> clusterByMoodKNN(
    List<TeluguSong> pool,
    MoodCategory mood, {
    int k = 20,
  }) {
    if (pool.isEmpty) return [];
    final centroid = _getMoodCentroid(mood);

    final scored = pool.map((song) {
      final vec = AudioFeatureVector.fromSong(song);
      final dist = centroid.distanceTo(vec);
      return MapEntry(song, dist);
    }).toList();

    scored.sort((a, b) => a.value.compareTo(b.value));
    return scored.take(k).map((e) => e.key).toList();
  }

  AudioFeatureVector _getMoodCentroid(MoodCategory mood) {
    switch (mood) {
      case MoodCategory.breezyMelody:
        return const AudioFeatureVector(
          bpmNormalized: 0.55,
          energy: 0.45,
          valence: 0.70,
          acousticness: 0.85,
          eraScalar: 0.65,
          popularity: 0.80,
        );
      case MoodCategory.massEnergy:
        return const AudioFeatureVector(
          bpmNormalized: 0.88,
          energy: 0.95,
          valence: 0.85,
          acousticness: 0.20,
          eraScalar: 0.75,
          popularity: 0.85,
        );
      case MoodCategory.chillLofi:
        return const AudioFeatureVector(
          bpmNormalized: 0.40,
          energy: 0.32,
          valence: 0.45,
          acousticness: 0.80,
          eraScalar: 0.85,
          popularity: 0.75,
        );
      case MoodCategory.deepPathos:
        return const AudioFeatureVector(
          bpmNormalized: 0.38,
          energy: 0.25,
          valence: 0.18,
          acousticness: 0.88,
          eraScalar: 0.50,
          popularity: 0.78,
        );
      case MoodCategory.retroGold:
        return const AudioFeatureVector(
          bpmNormalized: 0.52,
          energy: 0.48,
          valence: 0.62,
          acousticness: 0.90,
          eraScalar: 0.25,
          popularity: 0.88,
        );
      case MoodCategory.upbeatParty:
        return const AudioFeatureVector(
          bpmNormalized: 0.75,
          energy: 0.85,
          valence: 0.90,
          acousticness: 0.25,
          eraScalar: 0.70,
          popularity: 0.82,
        );
    }
  }

  // ---------------------------------------------------------------------------
  // 2. RANDOM FOREST EXPLORER & MULTI-MOOD SHUFFLER
  // ---------------------------------------------------------------------------

  /// Shuffles and selects candidates using a Random Forest ensemble.
  /// Combines multi-tree votes with an epsilon-exploration rate to ensure
  /// songs and moods are dynamically shuffled without getting stuck in a rut.
  List<TeluguSong> randomForestMoodShuffle(
    List<TeluguSong> pool, {
    int count = 20,
    double explorationRate = 0.25,
    int? randomSeed,
  }) {
    if (pool.isEmpty) return [];

    final seed = randomSeed ?? DateTime.now().millisecondsSinceEpoch;
    final rng = Random(seed);

    final scoredCandidates = <MapEntry<TeluguSong, double>>[];

    for (final song in pool) {
      final vec = AudioFeatureVector.fromSong(song);

      // Aggregate predictions across all trees in the forest
      double ensembleSum = 0.0;
      for (final tree in _forestTrees) {
        ensembleSum += tree.score(vec, song);
      }
      final treeScore = ensembleSum / _forestTrees.length;

      // Add controlled exploration perturbation (Multi-Armed Bandit epsilon exploration)
      final explorationPerturbation = (rng.nextDouble() - 0.5) * explorationRate;
      final finalScore = (treeScore + explorationPerturbation).clamp(0.0, 1.0);

      scoredCandidates.add(MapEntry(song, finalScore));
    }

    // Sort by final forest score with stochastic noise
    scoredCandidates.sort((a, b) => b.value.compareTo(a.value));
    return scoredCandidates.take(count).map((e) => e.key).toList();
  }

  // ---------------------------------------------------------------------------
  // 3. MOOD UNDERSTANDING & TIME-OF-DAY CONTEXT ENGINE
  // ---------------------------------------------------------------------------

  /// Infers the user's current mood based on:
  /// 1. Time of day (Circadian rhythm musical preferences)
  /// 2. Recent listening trajectory (if tracks provided)
  MoodSuggestion detectContextualMood(
    List<TeluguSong> pool, {
    List<Track>? recentTracks,
    DateTime? currentTime,
  }) {
    final now = currentTime ?? DateTime.now();
    final hour = now.hour;

    MoodCategory detected;
    String timeReason;

    // Time-of-day heuristic
    if (hour >= 5 && hour < 11) {
      detected = MoodCategory.breezyMelody;
      timeReason = 'Morning Radiance • Fresh Acoustic Melodies';
    } else if (hour >= 11 && hour < 16) {
      detected = MoodCategory.upbeatParty;
      timeReason = 'Midday Flow • Uplifting Grooves & Energy';
    } else if (hour >= 16 && hour < 21) {
      detected = MoodCategory.massEnergy;
      timeReason = 'Evening Drive & Workout • High-Voltage Mass Beats';
    } else {
      detected = MoodCategory.chillLofi;
      timeReason = 'Late Night Melancholy • Soulful & Lo-Fi Unwinding';
    }

    // If recent tracks exist, check if user strongly leans toward a different mood
    if (recentTracks != null && recentTracks.isNotEmpty) {
      final recentTitles = recentTracks.take(4).map((t) => t.title.toLowerCase()).join(' ');
      if (recentTitles.contains('mass') || recentTitles.contains('dappu') || recentTitles.contains('party')) {
        detected = MoodCategory.massEnergy;
        timeReason = 'Based on your recent playback of high-energy beats';
      } else if (recentTitles.contains('pathos') || recentTitles.contains('sad') || recentTitles.contains('breakup')) {
        detected = MoodCategory.deepPathos;
        timeReason = 'Reflecting your recent soulful listening session';
      }
    }

    final (title, subtitle, icon) = _getMoodMetadata(detected);
    final recommended = clusterByMoodKNN(pool, detected, k: 18);

    return MoodSuggestion(
      category: detected,
      title: title,
      subtitle: subtitle,
      iconName: icon,
      timeReason: timeReason,
      recommendedTracks: recommended,
    );
  }

  (String title, String subtitle, String icon) _getMoodMetadata(MoodCategory cat) {
    switch (cat) {
      case MoodCategory.breezyMelody:
        return ('Breezy Melodies', 'Gentle acoustic flutes, strings & morning harmony', 'spa');
      case MoodCategory.massEnergy:
        return ('High-Voltage Mass', 'Pounding bass, fast percussion & infectious adrenaline', 'bolt');
      case MoodCategory.chillLofi:
        return ('Late Night Chill', 'Soothing midnight ambient, soft vocals & lo-fi warmth', 'nightlight_round');
      case MoodCategory.deepPathos:
        return ('Soulful Pathos', 'Deep emotional violins, heartfelt lyrics & nostalgia', 'favorite');
      case MoodCategory.retroGold:
        return ('Retro Golden Era', 'Timeless 70s & 80s tape warmth and live orchestral magic', 'album');
      case MoodCategory.upbeatParty:
        return ('Peppy Pop & Dance', 'Infectious rhythms, dancefloor hooks & feel-good vibes', 'celebration');
    }
  }
}
