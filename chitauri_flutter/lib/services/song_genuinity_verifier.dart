import 'dart:convert';
import 'dart:math';
import 'package:http/http.dart' as http;
import '../models/telugu_song.dart';
import '../models/track.dart';
import 'youtube_service.dart';

/// Result of verifying whether a candidate track represents a genuine song
/// and auto-correcting its title/metadata.
class SongVerificationResult {
  final bool isGenuineSong;
  final double authenticityScore; // [0.0, 1.0]
  final String correctedTitle;
  final String correctedArtist;
  final String correctedMovie;
  final bool metadataVerified;
  final List<String> reasons;

  const SongVerificationResult({
    required this.isGenuineSong,
    required this.authenticityScore,
    required this.correctedTitle,
    required this.correctedArtist,
    required this.correctedMovie,
    required this.metadataVerified,
    required this.reasons,
  });

  /// Returns a copy of [original] with auto-corrected title/composer/movie.
  TeluguSong applyTo(TeluguSong original) {
    return TeluguSong(
      id: original.id,
      title: correctedTitle,
      movie: correctedMovie,
      year: original.year,
      decade: original.decade,
      composer: correctedArtist,
      singers: original.singers,
      mood: original.mood,
      popularity: original.popularity,
      language: original.language,
      bannerUrl: original.bannerUrl,
      tempoBucket: original.tempoBucket,
      vibeCategory: original.vibeCategory,
      instrumentation: original.instrumentation,
      bpm: original.bpm,
      rhythmPulse: original.rhythmPulse,
      harmonicMood: original.harmonicMood,
      energyLevel: original.energyLevel,
    );
  }
}

/// Verification Engine that scores song genuinity, cross-checks metadata
/// against live sources (iTunes Search + YouTube Search), and auto-corrects
/// noisy song titles before display on the Home screen.
class SongGenuinityVerifier {
  static final SongGenuinityVerifier instance = SongGenuinityVerifier._();
  SongGenuinityVerifier._();

  static const double genuinityThreshold = 0.65;

  static final List<RegExp> _nonSongPatterns = [
    RegExp(r'\b(official\s+)?trailer\b', caseSensitive: false),
    RegExp(r'\bteaser\b', caseSensitive: false),
    RegExp(r'\binterview\b', caseSensitive: false),
    RegExp(r'\breaction\b', caseSensitive: false),
    RegExp(r'\breview\b', caseSensitive: false),
    RegExp(r'\bpodcast\b', caseSensitive: false),
    RegExp(r'\bmaking\s+of\b', caseSensitive: false),
    RegExp(r'\bbehind\s+the\s+scenes\b', caseSensitive: false),
    RegExp(r'\bbox\s+office\b', caseSensitive: false),
    RegExp(r'\bfull\s+movie\b', caseSensitive: false),
    RegExp(r'\bjukebox\b', caseSensitive: false),
    RegExp(r'\bnon[\s-]*stop\b', caseSensitive: false),
    RegExp(r'\bcompilation\b', caseSensitive: false),
    RegExp(r'\bmashup\b', caseSensitive: false),
    RegExp(r'\bnews\b', caseSensitive: false),
    RegExp(r'\btop\s+\d+\b', caseSensitive: false),
    RegExp(r'\b\d+\s+things\b', caseSensitive: false),
    RegExp(r'\bbefore\s+you\s+die\b', caseSensitive: false),
    RegExp(r'\b\d+\s+years\s+of\b', caseSensitive: false),
    RegExp(r'#shorts\b', caseSensitive: false),
  ];

  static final List<RegExp> _placeholderPatterns = [
    RegExp(r'^cinema\s+track$', caseSensitive: false),
    RegExp(r'^cinema\s+composer$', caseSensitive: false),
    RegExp(r'^unknown\s*(song|track|artist)?$', caseSensitive: false),
    RegExp(r'^title\s+song$', caseSensitive: false),
    RegExp(r'^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)$', caseSensitive: false),
    RegExp(r'^\d+$'),
  ];

  static final List<RegExp> _noiseTagPatterns = [
    RegExp(
      r'[\(\[]\s*(official\s*(music\s*)?video|full\s*(video\s*)?song|lyrical(\s*video)?|audio(\s*song)?|4k|hd|uhd|hq|from\s+["“][^"”]+["”]|video\s*song|with\s+lyrics|telugu|hindi|tamil|malayalam|kannada|english)\s*[\)\]]',
      caseSensitive: false,
    ),
    RegExp(
      r'\b(full\s+video\s+song|lyrical\s+video\s+song|official\s+music\s+video|official\s+video|official\s+audio|full\s+audio\s+song|4k\s+video|hd\s+video)\b',
      caseSensitive: false,
    ),
  ];

  /// Auto-corrects a noisy song title (e.g., from YouTube) into a clean canonical name.
  String normalizeTitle(String rawTitle) {
    var title = rawTitle.trim();
    if (title.isEmpty) return '';

    // Drop trailing pipe metadata: "Butta Bomma | Ala Vaikunthapurramuloo | Allu Arjun"
    if (title.contains('|')) {
      final parts = title.split('|').map((p) => p.trim()).where((p) => p.isNotEmpty).toList();
      if (parts.isNotEmpty) {
        title = parts.first;
      }
    }

    // Strip bracketed/parenthesized YouTube tags & noisy suffixes
    for (final rx in _noiseTagPatterns) {
      title = title.replaceAll(rx, ' ');
    }

    // Strip trailing dash/colon suffixes like "- Full Song", "- Lyrical"
    title = title.replaceAll(
      RegExp(r'[\-\–\—:]\s*(full\s*song|lyrical|audio|video|official|hd|4k).*$', caseSensitive: false),
      '',
    );

    // Strip stray empty brackets/parens and collapse whitespace
    title = title.replaceAll(RegExp(r'\(\s*\)|\[\s*\]'), ' ');
    title = title.replaceAll(RegExp(r'\s{2,}'), ' ').trim();
    title = title.replaceAll(RegExp(r'^[\-\–\—:|]+|[\-\–\—:|]+$'), '').trim();

    return title.isEmpty ? rawTitle.trim() : title;
  }

  /// Synchronous lexical + structural genuinity verifier for fast Home feed gating.
  SongVerificationResult verifySync(TeluguSong song, {int? durationSeconds}) {
    final reasons = <String>[];
    final rawTitle = song.title.trim();
    final cleanedTitle = normalizeTitle(rawTitle);
    final cleanedArtist = song.composer.trim();
    final cleanedMovie = song.movie.trim();

    if (cleanedTitle != rawTitle) {
      reasons.add('Auto-corrected title from "$rawTitle" to "$cleanedTitle"');
    }

    double score = 0.85;

    // 1. Placeholder / empty title check
    if (cleanedTitle.length < 2 ||
        _placeholderPatterns.any((rx) => rx.hasMatch(cleanedTitle))) {
      reasons.add('Rejected placeholder or invalid title');
      return SongVerificationResult(
        isGenuineSong: false,
        authenticityScore: 0.05,
        correctedTitle: cleanedTitle,
        correctedArtist: cleanedArtist,
        correctedMovie: cleanedMovie,
        metadataVerified: false,
        reasons: reasons,
      );
    }
    if (_placeholderPatterns.any((rx) => rx.hasMatch(cleanedArtist))) {
      score -= 0.15;
      reasons.add('Unverified/placeholder artist metadata');
    }

    // 2. Hard non-song content check
    final combined = '$rawTitle $cleanedMovie $cleanedArtist';
    for (final rx in _nonSongPatterns) {
      if (rx.hasMatch(combined)) {
        score -= 0.55;
        reasons.add('Matched non-song pattern: ${rx.pattern}');
      }
    }

    // 3. Duration guard (songs are typically 60s - 540s)
    if (durationSeconds != null) {
      if (durationSeconds < 60) {
        score -= 0.40;
        reasons.add('Duration too short (${durationSeconds}s < 60s)');
      } else if (durationSeconds > 540) {
        score -= 0.45;
        reasons.add('Duration too long (${durationSeconds}s > 540s, likely compilation/jukebox)');
      } else {
        score += 0.05;
      }
    }

    // 4. Metadata completeness bonus
    if (cleanedArtist.isNotEmpty && cleanedMovie.isNotEmpty && song.year >= 1950) {
      score += 0.08;
    }

    final finalScore = score.clamp(0.0, 1.0);
    return SongVerificationResult(
      isGenuineSong: finalScore >= genuinityThreshold,
      authenticityScore: finalScore,
      correctedTitle: cleanedTitle,
      correctedArtist: cleanedArtist,
      correctedMovie: cleanedMovie,
      metadataVerified: false,
      reasons: reasons,
    );
  }

  /// Filters and auto-corrects a list of songs for display on the Home screen.
  List<TeluguSong> filterAndCorrectForHome(List<TeluguSong> songs) {
    final verified = <TeluguSong>[];
    for (final song in songs) {
      final res = verifySync(song);
      if (res.isGenuineSong) {
        verified.add(res.applyTo(song));
      }
    }
    return verified;
  }

  /// Full asynchronous verification cross-checking live iTunes Search + YouTube Search
  /// and auto-correcting title/artist/movie from verified metadata.
  Future<SongVerificationResult> verifyWithSources(
    TeluguSong song, {
    Future<List<YouTubeVideoItem>> Function(String query)? ytSearchFn,
    Future<List<Map<String, dynamic>>> Function(String query)? itunesSearchFn,
  }) async {
    final base = verifySync(song);
    if (base.authenticityScore < 0.25) return base;

    final reasons = List<String>.from(base.reasons);
    double score = base.authenticityScore;
    String bestTitle = base.correctedTitle;
    String bestArtist = base.correctedArtist;
    String bestMovie = base.correctedMovie;
    bool metadataVerified = false;

    final query = '$bestTitle ${bestArtist.isNotEmpty ? bestArtist : bestMovie}'.trim();

    // 1. Cross-check against iTunes Search API (official track registry)
    try {
      final itunesResults = itunesSearchFn != null
          ? await itunesSearchFn(query)
          : await _defaultItunesSearch(query);

      Map<String, dynamic>? bestMatch;
      double bestOverlap = 0.0;
      for (final item in itunesResults) {
        final tName = (item['trackName'] ?? '').toString();
        final overlap = _tokenSimilarity(bestTitle, tName);
        if (overlap > bestOverlap) {
          bestOverlap = overlap;
          bestMatch = item;
        }
      }

      if (bestMatch != null && bestOverlap >= 0.45) {
        final verifiedTrack = normalizeTitle((bestMatch['trackName'] ?? bestTitle).toString());
        final verifiedArtist = (bestMatch['artistName'] ?? bestArtist).toString().trim();
        final verifiedAlbum = (bestMatch['collectionName'] ?? bestMovie).toString().trim();
        if (verifiedTrack.isNotEmpty) bestTitle = verifiedTrack;
        if (verifiedArtist.isNotEmpty) bestArtist = verifiedArtist;
        if (verifiedAlbum.isNotEmpty) bestMovie = verifiedAlbum;
        metadataVerified = true;
        score = max(score, 0.92);
        reasons.add('Verified official track metadata via iTunes (${(bestOverlap * 100).round()}% title match)');
      }
    } catch (_) {
      reasons.add('iTunes verification skipped (network unavailable)');
    }

    // 2. Cross-check against YouTube Search
    try {
      final ytResults = ytSearchFn != null
          ? await ytSearchFn('$bestTitle $bestArtist song')
          : await YouTubeService.instance.search('$bestTitle $bestArtist song');

      if (ytResults.isNotEmpty) {
        int validSongHits = 0;
        int nonSongHits = 0;
        for (final item in ytResults.take(5)) {
          final isNonSong = _nonSongPatterns.any((rx) => rx.hasMatch(item.title));
          final secs = _parseDurationSeconds(item.duration);
          final validDur = secs == 0 || (secs >= 60 && secs <= 540);
          if (!isNonSong && validDur) {
            validSongHits++;
          } else {
            nonSongHits++;
          }
        }
        if (validSongHits >= 2) {
          score = (score + 0.08).clamp(0.0, 1.0);
          metadataVerified = true;
          reasons.add('Confirmed $validSongHits genuine song matches on YouTube');
        } else if (nonSongHits > validSongHits) {
          score = (score - 0.35).clamp(0.0, 1.0);
          reasons.add('YouTube results dominated by non-song content ($nonSongHits/$validSongHits)');
        }
      }
    } catch (_) {
      reasons.add('YouTube verification skipped (network unavailable)');
    }

    return SongVerificationResult(
      isGenuineSong: score >= genuinityThreshold,
      authenticityScore: score,
      correctedTitle: bestTitle,
      correctedArtist: bestArtist,
      correctedMovie: bestMovie,
      metadataVerified: metadataVerified,
      reasons: reasons,
    );
  }

  Future<List<Map<String, dynamic>>> _defaultItunesSearch(String query) async {
    final uri = Uri.https('itunes.apple.com', '/search', {
      'term': query,
      'media': 'music',
      'entity': 'song',
      'limit': '5',
    });
    final resp = await http.get(uri).timeout(const Duration(seconds: 6));
    if (resp.statusCode != 200) return const [];
    final data = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    final results = data['results'] as List? ?? const [];
    return results.cast<Map<String, dynamic>>();
  }

  int _parseDurationSeconds(String raw) {
    final parts = raw.trim().split(':').map((p) => int.tryParse(p) ?? 0).toList();
    if (parts.length == 2) return parts[0] * 60 + parts[1];
    if (parts.length == 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
    return 0;
  }

  double _tokenSimilarity(String a, String b) {
    final tokA = a
        .toLowerCase()
        .replaceAll(RegExp(r'[^a-z0-9\s]'), ' ')
        .split(RegExp(r'\s+'))
        .where((t) => t.isNotEmpty)
        .toSet();
    final tokB = b
        .toLowerCase()
        .replaceAll(RegExp(r'[^a-z0-9\s]'), ' ')
        .split(RegExp(r'\s+'))
        .where((t) => t.isNotEmpty)
        .toSet();
    if (tokA.isEmpty || tokB.isEmpty) return 0.0;
    final inter = tokA.intersection(tokB).length;
    final union = tokA.union(tokB).length;
    return inter / union;
  }
}
