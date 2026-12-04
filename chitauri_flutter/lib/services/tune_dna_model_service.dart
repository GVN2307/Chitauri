import 'dart:convert';
import 'dart:math';
import 'package:flutter/services.dart' show rootBundle;
import '../models/telugu_song.dart';

/// Hybrid Tune-DNA Mini Model Service
///
/// Maps any song (Rock, Melody, Pop, Classical, Lo-Fi, Electronic, Folk, Pathos)
/// into an 8-dim acoustic vector, classifies it into 8 universal tune archetypes,
/// and projects it into a 16-dim L2-normalized Tune-DNA embedding for
/// cross-genre tune-based recommendations.
class TuneDnaModelService {
  static final TuneDnaModelService instance = TuneDnaModelService._();
  TuneDnaModelService._();

  bool _loaded = false;
  List<String> _archetypes = const [
    'rock_driven',
    'breezy_melody',
    'upbeat_pop',
    'classical_instrumental',
    'chill_lofi',
    'deep_pathos',
    'electronic_bass',
    'folk_acoustic',
  ];

  Map<String, List<double>> _prototypes = const {
    'rock_driven': [0.72, 0.88, 0.62, 0.18, 0.74, 0.40, 0.42, 0.18],
    'breezy_melody': [0.48, 0.46, 0.72, 0.78, 0.48, 0.25, 0.50, 0.25],
    'upbeat_pop': [0.68, 0.82, 0.86, 0.25, 0.68, 0.35, 0.40, 0.25],
    'classical_instrumental': [0.42, 0.38, 0.50, 0.94, 0.42, 0.20, 0.55, 0.25],
    'chill_lofi': [0.38, 0.30, 0.48, 0.70, 0.30, 0.45, 0.40, 0.15],
    'deep_pathos': [0.36, 0.28, 0.18, 0.76, 0.34, 0.30, 0.52, 0.18],
    'electronic_bass': [0.76, 0.92, 0.68, 0.08, 0.78, 0.55, 0.25, 0.20],
    'folk_acoustic': [0.58, 0.68, 0.74, 0.82, 0.52, 0.32, 0.48, 0.20],
  };

  List<List<double>>? _projectionW;
  List<double>? _projectionB;

  Future<void> ensureLoaded() async {
    if (_loaded) return;
    try {
      final raw = await rootBundle.loadString('assets/models/tune_dna_weights.json');
      final data = jsonDecode(raw) as Map<String, dynamic>;
      _archetypes = List<String>.from(data['archetypes'] as List);
      final protos = data['prototypes'] as Map<String, dynamic>;
      _prototypes = protos.map(
        (k, v) => MapEntry(k, (v as List).map((e) => (e as num).toDouble()).toList()),
      );
      _projectionW = (data['projection_w'] as List)
          .map((row) => (row as List).map((e) => (e as num).toDouble()).toList())
          .toList();
      _projectionB = (data['projection_b'] as List)
          .map((e) => (e as num).toDouble())
          .toList();
    } catch (_) {
      // Safe in-memory defaults remain active for headless/unit-test environments.
    } finally {
      _loaded = true;
    }
  }

  /// Extracts an 8-dim acoustic feature vector from a song's tune/metadata:
  /// [bpm_norm, energy, valence, acousticness, spectral_centroid, bass_ratio, mid_ratio, high_ratio]
  List<double> extractAcousticFeatures(TeluguSong song) {
    final mood = '${song.mood} ${song.tuneDna.vibeCategory} ${song.tuneDna.instrumentation}'.toLowerCase();

    // 1. BPM normalized
    double bpm = (song.bpm ?? 0).toDouble();
    if (bpm <= 0) {
      final tb = (song.tempoBucket ?? song.tuneDna.tempoBucket).toLowerCase();
      if (tb.contains('slow')) {
        bpm = 72;
      } else if (tb.contains('mid')) {
        bpm = 102;
      } else if (tb.contains('upbeat')) {
        bpm = 126;
      } else if (tb.contains('high') || tb.contains('mass')) {
        bpm = 148;
      } else {
        bpm = 105;
      }
    }
    final bpmNorm = (bpm / 180.0).clamp(0.2, 1.0);

    // 2. Energy, Valence, Acousticness, Spectral Centroid, Band Ratios
    double energy = song.energyLevel ?? 0.52;
    double valence = 0.58;
    double acousticness = 0.50;
    double centroid = 0.50;
    double bass = 0.33;
    double mid = 0.44;
    double high = 0.23;

    if (mood.contains('rock') || mood.contains('guitar') || mood.contains('metal') || mood.contains('punk')) {
      energy = song.energyLevel ?? 0.88;
      valence = 0.62;
      acousticness = 0.18;
      centroid = 0.74;
      bass = 0.40;
      mid = 0.42;
      high = 0.18;
    } else if (mood.contains('electronic') || mood.contains('edm') || mood.contains('bass') || mood.contains('mass')) {
      energy = song.energyLevel ?? 0.90;
      valence = 0.70;
      acousticness = 0.10;
      centroid = 0.76;
      bass = 0.54;
      mid = 0.26;
      high = 0.20;
    } else if (mood.contains('pop') || mood.contains('dance') || mood.contains('peppy') || mood.contains('party')) {
      energy = song.energyLevel ?? 0.82;
      valence = 0.85;
      acousticness = 0.26;
      centroid = 0.68;
      bass = 0.35;
      mid = 0.40;
      high = 0.25;
    } else if (mood.contains('classical') || mood.contains('carnatic') || mood.contains('instrumental')) {
      energy = song.energyLevel ?? 0.38;
      valence = 0.50;
      acousticness = 0.94;
      centroid = 0.42;
      bass = 0.20;
      mid = 0.55;
      high = 0.25;
    } else if (mood.contains('lofi') || mood.contains('chill') || mood.contains('ambient')) {
      energy = song.energyLevel ?? 0.30;
      valence = 0.48;
      acousticness = 0.70;
      centroid = 0.30;
      bass = 0.45;
      mid = 0.40;
      high = 0.15;
    } else if (mood.contains('pathos') || mood.contains('sad') || mood.contains('soul') || mood.contains('heartbreak')) {
      energy = song.energyLevel ?? 0.28;
      valence = 0.18;
      acousticness = 0.76;
      centroid = 0.34;
      bass = 0.30;
      mid = 0.52;
      high = 0.18;
    } else if (mood.contains('folk') || mood.contains('unplugged') || mood.contains('acoustic')) {
      energy = song.energyLevel ?? 0.66;
      valence = 0.74;
      acousticness = 0.82;
      centroid = 0.52;
      bass = 0.32;
      mid = 0.48;
      high = 0.20;
    } else if (mood.contains('melody') || mood.contains('breezy') || mood.contains('romantic')) {
      energy = song.energyLevel ?? 0.46;
      valence = 0.72;
      acousticness = 0.78;
      centroid = 0.48;
      bass = 0.25;
      mid = 0.50;
      high = 0.25;
    }

    return [bpmNorm, energy, valence, acousticness, centroid, bass, mid, high];
  }

  /// Classifies a song into probabilities over the 8 universal tune archetypes.
  Map<String, double> classifyTuneArchetypes(TeluguSong song) {
    final x = extractAcousticFeatures(song);
    final scores = <String, double>{};
    double maxLogit = double.negativeInfinity;

    for (final arch in _archetypes) {
      final proto = _prototypes[arch]!;
      double distSq = 0.0;
      for (int i = 0; i < x.length; i++) {
        final d = x[i] - proto[i];
        distSq += d * d;
      }
      final logit = -distSq * 6.0;
      scores[arch] = logit;
      if (logit > maxLogit) maxLogit = logit;
    }

    double sumExp = 0.0;
    final probs = <String, double>{};
    for (final entry in scores.entries) {
      final e = exp(entry.value - maxLogit);
      probs[entry.key] = e;
      sumExp += e;
    }
    if (sumExp > 0) {
      for (final k in probs.keys) {
        probs[k] = probs[k]! / sumExp;
      }
    }
    return probs;
  }

  /// Projects a song's 8-dim acoustic features into a 16-dim L2-normalized Tune-DNA embedding.
  List<double> computeTuneEmbedding(TeluguSong song) {
    final x = extractAcousticFeatures(song);
    if (_projectionW == null || _projectionB == null) {
      // Fallback: L2-normalize the 8-dim vector repeated to 16-dim
      final emb = [...x, ...x];
      return _l2Normalize(emb);
    }

    final emb = List<double>.filled(16, 0.0);
    for (int j = 0; j < 16; j++) {
      double acc = _projectionB![j];
      for (int i = 0; i < 8; i++) {
        acc += x[i] * _projectionW![i][j];
      }
      emb[j] = max(0.0, acc); // ReLU
    }
    return _l2Normalize(emb);
  }

  /// Cosine similarity in [0.0, 1.0] between two songs' Tune-DNA embeddings.
  double tuneSimilarity(TeluguSong a, TeluguSong b) {
    final embA = computeTuneEmbedding(a);
    final embB = computeTuneEmbedding(b);
    double dot = 0.0;
    for (int i = 0; i < embA.length; i++) {
      dot += embA[i] * embB[i];
    }
    return dot.clamp(0.0, 1.0);
  }

  /// Recommends songs from [pool] that best match the tune profile of [seeds].
  List<TeluguSong> recommendByTune({
    required List<TeluguSong> seeds,
    required List<TeluguSong> pool,
    int limit = 20,
  }) {
    if (seeds.isEmpty || pool.isEmpty) return pool.take(limit).toList();

    final seedIds = seeds.map((s) => s.id).toSet();
    final scored = <MapEntry<TeluguSong, double>>[];

    for (final candidate in pool) {
      if (seedIds.contains(candidate.id)) continue;
      double totalSim = 0.0;
      for (final seed in seeds) {
        totalSim += tuneSimilarity(seed, candidate);
      }
      final avgSim = totalSim / seeds.length;
      scored.add(MapEntry(candidate, avgSim));
    }

    scored.sort((a, b) => b.value.compareTo(a.value));
    return scored.take(limit).map((e) => e.key).toList();
  }

  List<double> _l2Normalize(List<double> v) {
    double normSq = 0.0;
    for (final val in v) {
      normSq += val * val;
    }
    final norm = sqrt(normSq) + 1e-8;
    return v.map((val) => val / norm).toList();
  }
}
