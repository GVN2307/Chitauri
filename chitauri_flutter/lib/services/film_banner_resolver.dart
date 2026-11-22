import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';

/// Multi-tier Film Banner Resolver:
/// Tier 1: In-memory & Persistent Disk Cache (0ms)
/// Tier 2: Wikipedia REST & Search API (Official Film Posters)
/// Tier 3: Apple iTunes Search API (Official 600x600 HD Soundtrack Artwork)
/// Tier 4: YouTube HD Thumbnail Fallback
class FilmBannerResolver {
  static final FilmBannerResolver instance = FilmBannerResolver._internal();
  FilmBannerResolver._internal();

  static const String _cacheFileName = 'film_banners_v1_cache.json';
  final Map<String, String> _memoryCache = {};
  final Map<String, Future<String?>> _inFlightRequests = {};
  bool _isDiskLoaded = false;
  File? _diskCacheFile;

  Future<void> _ensureLoaded() async {
    if (_isDiskLoaded) return;
    try {
      Directory dir;
      try {
        dir = await getApplicationCacheDirectory();
      } catch (_) {
        dir = await getTemporaryDirectory();
      }
      _diskCacheFile = File('${dir.path}/$_cacheFileName');
      if (await _diskCacheFile!.exists()) {
        final content = await _diskCacheFile!.readAsString();
        if (content.trim().isNotEmpty) {
          final map = jsonDecode(content) as Map<String, dynamic>;
          for (final entry in map.entries) {
            if (entry.value is String && (entry.value as String).isNotEmpty) {
              _memoryCache[entry.key] = entry.value as String;
            }
          }
        }
      }
    } catch (e) {
      debugPrint('FilmBannerResolver cache load error: $e');
    }
    _isDiskLoaded = true;
  }

  Future<void> _persistCache() async {
    try {
      if (_diskCacheFile != null) {
        await _diskCacheFile!.writeAsString(jsonEncode(_memoryCache), flush: true);
      }
    } catch (_) {}
  }

  String _buildKey(String movie, String language) {
    return '${movie.toLowerCase().trim()}_${language.toLowerCase().trim()}';
  }

  /// Resolves the highest quality banner URL for a given movie title and language.
  Future<String?> resolveBanner({
    required String movie,
    String language = 'telugu',
    String? currentBannerUrl,
    String? fallbackVideoId,
  }) async {
    if (currentBannerUrl != null && currentBannerUrl.trim().isNotEmpty) {
      return currentBannerUrl;
    }

    final cleanMovie = movie
        .replaceAll(RegExp(r'[\\/:*?"<>|]'), '')
        .replaceAll(RegExp(r'\(Original Soundtrack\)', caseSensitive: false), '')
        .replaceAll(RegExp(r'\(Soundtrack\)', caseSensitive: false), '')
        .replaceAll(RegExp(r'\(OST\)', caseSensitive: false), '')
        .trim();

    if (cleanMovie.isEmpty) return null;

    await _ensureLoaded();
    final key = _buildKey(cleanMovie, language);

    // 1. Check memory / disk cache
    if (_memoryCache.containsKey(key)) {
      return _memoryCache[key];
    }

    // Deduplicate in-flight network requests for the same movie
    if (_inFlightRequests.containsKey(key)) {
      return _inFlightRequests[key];
    }

    final future = _fetchMultiSourceBanner(cleanMovie, language, fallbackVideoId);
    _inFlightRequests[key] = future;

    try {
      final banner = await future;
      if (banner != null && banner.isNotEmpty) {
        _memoryCache[key] = banner;
        _persistCache(); // Fire and forget background save
        return banner;
      }
    } finally {
      _inFlightRequests.remove(key);
    }

    return null;
  }

  Future<String?> _fetchMultiSourceBanner(String movie, String language, String? fallbackVideoId) async {
    final client = http.Client();
    try {
      // =========================================================================
      // TIER 2: Wikipedia REST & Search API (Official Film Posters)
      // =========================================================================
      final wikiBanner = await _queryWikipedia(client, movie, language);
      if (wikiBanner != null && wikiBanner.isNotEmpty) {
        return wikiBanner;
      }

      // =========================================================================
      // TIER 3: Apple iTunes Public Search API (Official 600x600 HD Soundtrack Art)
      // =========================================================================
      final itunesBanner = await _queryITunes(client, movie, language);
      if (itunesBanner != null && itunesBanner.isNotEmpty) {
        return itunesBanner;
      }

      // =========================================================================
      // TIER 4: YouTube HD Thumbnail Fallback
      // =========================================================================
      if (fallbackVideoId != null && fallbackVideoId.isNotEmpty) {
        return 'https://i.ytimg.com/vi/$fallbackVideoId/hqdefault.jpg';
      }
    } catch (e) {
      debugPrint('FilmBannerResolver fetch error for "$movie": $e');
    } finally {
      client.close();
    }
    return null;
  }

  Future<String?> _queryWikipedia(http.Client client, String movie, String language) async {
    try {
      // 1. Try fuzzy search on Wikipedia to handle regional spelling variants
      final searchQueries = [
        '$movie $language film',
        '$movie film',
        movie,
      ];

      for (final query in searchQueries) {
        final searchUri = Uri.parse(
          'https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch=${Uri.encodeComponent(query)}&format=json&srlimit=1',
        );
        final searchResp = await client.get(
          searchUri,
          headers: {'User-Agent': 'ChitauriMusic/4.0 (contact@chitauri.audio)'},
        ).timeout(const Duration(seconds: 4));

        if (searchResp.statusCode == 200) {
          final data = jsonDecode(searchResp.body) as Map<String, dynamic>;
          final results = data['query']?['search'] as List<dynamic>?;
          if (results != null && results.isNotEmpty) {
            final pageTitle = results[0]['title']?.toString() ?? '';
            if (pageTitle.isNotEmpty) {
              final formattedTitle = pageTitle.replaceAll(' ', '_');
              final summaryUri = Uri.parse(
                'https://en.wikipedia.org/api/rest_v1/page/summary/${Uri.encodeComponent(formattedTitle)}',
              );
              final sumResp = await client.get(
                summaryUri,
                headers: {'User-Agent': 'ChitauriMusic/4.0 (contact@chitauri.audio)'},
              ).timeout(const Duration(seconds: 4));

              if (sumResp.statusCode == 200) {
                final sumData = jsonDecode(sumResp.body) as Map<String, dynamic>;
                final thumb = sumData['thumbnail']?['source']?.toString();
                if (thumb != null && thumb.startsWith('http')) {
                  return thumb;
                }
              }
            }
          }
        }
      }
    } catch (_) {}
    return null;
  }

  Future<String?> _queryITunes(http.Client client, String movie, String language) async {
    try {
      final queries = [
        '$movie soundtrack',
        '$movie $language',
        movie,
      ];

      for (final q in queries) {
        final itunesUri = Uri.parse(
          'https://itunes.apple.com/search?term=${Uri.encodeComponent(q)}&media=music&limit=1',
        );
        final resp = await client.get(
          itunesUri,
          headers: {'User-Agent': 'ChitauriMusic/4.0'},
        ).timeout(const Duration(seconds: 4));

        if (resp.statusCode == 200) {
          final data = jsonDecode(resp.body) as Map<String, dynamic>;
          final count = data['resultCount'] as int? ?? 0;
          if (count > 0) {
            final results = data['results'] as List<dynamic>?;
            if (results != null && results.isNotEmpty) {
              final rawArt = results[0]['artworkUrl100']?.toString() ?? '';
              if (rawArt.isNotEmpty) {
                // Upscale to crisp 600x600 HD artwork
                return rawArt
                    .replaceAll('100x100bb.jpg', '600x600bb.jpg')
                    .replaceAll('100x100bb.png', '600x600bb.png');
              }
            }
          }
        }
      }
    } catch (_) {}
    return null;
  }
}
