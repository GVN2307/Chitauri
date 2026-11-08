import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import '../models/telugu_song.dart';
import 'open_catalog_service.dart';

class TeluguCatalogService {
  static final TeluguCatalogService instance = TeluguCatalogService._internal();
  TeluguCatalogService._internal();

  /// Configurable base URL for sharded JSON catalog hosting (GitHub raw hosted catalog)
  String catalogBaseUrl = 'https://raw.githubusercontent.com/GVN2307/Chitauri/main/catalog/';

  static const List<String> decades = [
    '1970s',
    '1980s',
    '1990s',
    '2000s',
    '2010s',
    '2020s',
  ];

  static const List<String> regionalLanguages = [
    'telugu',
    'tamil',
    'malayalam',
    'kannada',
    'hindi',
  ];

  final Map<String, List<TeluguSong>> _decadeShards = {};
  bool _isInitialized = false;

  /// In-memory all songs cached across all decades
  List<TeluguSong> _allSongs = [];

  List<TeluguSong> get allSongs => List.unmodifiable(_allSongs);

  /// Get or create local cache directory for catalog shards
  Future<Directory> _getCacheDirectory() async {
    Directory base;
    try {
      base = await getApplicationCacheDirectory();
    } catch (_) {
      base = await getTemporaryDirectory();
    }
    final catalogDir = Directory('${base.path}/regional_catalog');
    if (!await catalogDir.exists()) {
      await catalogDir.create(recursive: true);
    }
    return catalogDir;
  }

  /// Initial load: reads authentic catalog shards from disk cache and bundled asset shards
  Future<List<TeluguSong>> initializeCatalog() async {
    if (_isInitialized && _allSongs.isNotEmpty) {
      return _allSongs;
    }

    final cacheDir = await _getCacheDirectory();
    final combined = <TeluguSong>[];
    final seenIds = <String>{};

    // 1. Try reading sharded catalogs across all regional languages and decades
    for (final lang in regionalLanguages) {
      for (final decade in decades) {
        final shardFileName = '${lang}_$decade.json';
        final cachedFile = File('${cacheDir.path}/$shardFileName');
        bool shardLoaded = false;

        // Try local disk cache
        if (await cachedFile.exists()) {
          try {
            final content = await cachedFile.readAsString();
            final list = jsonDecode(content) as List<dynamic>;
            final songs = list
                .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
                .where((s) => s.isValidSong)
                .toList();
            if (songs.isNotEmpty) {
              _decadeShards.putIfAbsent('${lang}_$decade', () => []).addAll(songs);
              _decadeShards.putIfAbsent(decade, () => []).addAll(songs);
              for (final s in songs) {
                if (!seenIds.contains(s.id)) {
                  seenIds.add(s.id);
                  combined.add(s);
                }
              }
              shardLoaded = true;
            }
          } catch (e) {
            debugPrint('Error reading cached shard $shardFileName: $e');
          }
        }

        // Try bundled flutter asset
        if (!shardLoaded) {
          try {
            final assetPath = 'assets/catalog/$shardFileName';
            final content = await rootBundle.loadString(assetPath);
            final list = jsonDecode(content) as List<dynamic>;
            final songs = list
                .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
                .where((s) => s.isValidSong)
                .toList();
            if (songs.isNotEmpty) {
              _decadeShards.putIfAbsent('${lang}_$decade', () => []).addAll(songs);
              _decadeShards.putIfAbsent(decade, () => []).addAll(songs);
              for (final s in songs) {
                if (!seenIds.contains(s.id)) {
                  seenIds.add(s.id);
                  combined.add(s);
                }
              }
              shardLoaded = true;
            }
          } catch (_) {
            // Asset might not exist or test environment without rootBundle
          }
        }
      }
    }

    // 2. Load cached songs from OpenCatalogService (Telugu, Tamil, Hindi, Malayalam, Kannada, English)
    final openCached = await OpenCatalogService.instance.loadCatalog();
    if (openCached.isNotEmpty) {
      for (final s in openCached) {
        if (s.isValidSong && !seenIds.contains(s.id)) {
          seenIds.add(s.id);
          combined.add(s);
          _decadeShards.putIfAbsent('${s.language.toLowerCase()}_${s.decade}', () => []).add(s);
          _decadeShards.putIfAbsent(s.decade, () => []).add(s);
        }
      }
    }

    _allSongs = combined;
    _isInitialized = true;

    // 3. Trigger asynchronous background refresh from remote catalog & live API
    unawaited(refreshFromCloud());

    return _allSongs;
  }

  /// Asynchronously fetches sharded JSON files over HTTPS from GitHub with ETag & Last-Modified caching
  Future<void> refreshFromCloud({String language = 'all'}) async {
    final cacheDir = await _getCacheDirectory();
    bool updatedAny = false;

    final targetLangs = (language == 'all' || language.isEmpty)
        ? regionalLanguages
        : (regionalLanguages.contains(language.toLowerCase()) ? [language.toLowerCase()] : regionalLanguages);

    final client = http.Client();
    try {
      for (final lang in targetLangs) {
        for (final decade in decades) {
          final filename = '${lang}_$decade.json';
          final urlStr = '$catalogBaseUrl$filename';
          final shardFile = File('${cacheDir.path}/$filename');
          final metaFile = File('${cacheDir.path}/meta_${lang}_$decade.json');

          String? cachedEtag;
          String? cachedLastModified;

          if (await metaFile.exists()) {
            try {
              final meta = jsonDecode(await metaFile.readAsString()) as Map<String, dynamic>;
              cachedEtag = meta['etag'] as String?;
              cachedLastModified = meta['last_modified'] as String?;
            } catch (_) {}
          }

          final headers = <String, String>{
            'User-Agent': 'Chitauri/4.0 OpenCatalog',
          };
          if (cachedEtag != null && cachedEtag.isNotEmpty) {
            headers['If-None-Match'] = cachedEtag;
          }
          if (cachedLastModified != null && cachedLastModified.isNotEmpty) {
            headers['If-Modified-Since'] = cachedLastModified;
          }

          try {
            final response = await client.get(Uri.parse(urlStr), headers: headers).timeout(
              const Duration(seconds: 8),
            );

            if (response.statusCode == 200 && response.body.isNotEmpty) {
              final list = jsonDecode(response.body) as List<dynamic>;
              final songs = list
                  .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
                  .where((s) => s.isValidSong)
                  .toList();

              if (songs.isNotEmpty) {
                await shardFile.writeAsString(response.body, flush: true);
                final newMeta = {
                  'etag': response.headers['etag'] ?? '',
                  'last_modified': response.headers['last-modified'] ?? '',
                  'updated_at': DateTime.now().toIso8601String(),
                };
                await metaFile.writeAsString(jsonEncode(newMeta), flush: true);

                _decadeShards['${lang}_$decade'] = songs;
                updatedAny = true;
              }
            } else if (response.statusCode == 304) {
              // Unchanged; cached version is still fresh
              continue;
            }
          } catch (_) {
            // Offline, timeout, or unreachable CDN; keep local cache without crashing
          }
        }
      }
    } finally {
      client.close();
    }

    // Also fetch live slice from OpenCatalogService
    try {
      final liveSongs = await OpenCatalogService.instance.fetchLiveCatalogSlice(language: language);
      if (liveSongs.isNotEmpty) {
        final existingIds = _allSongs.map((s) => s.id).toSet();
        for (final s in liveSongs) {
          if (s.isValidSong && !existingIds.contains(s.id)) {
            _allSongs.add(s);
            existingIds.add(s.id);
            _decadeShards.putIfAbsent('${s.language.toLowerCase()}_${s.decade}', () => []).add(s);
            _decadeShards.putIfAbsent(s.decade, () => []).add(s);
            updatedAny = true;
          }
        }
      }
    } catch (_) {}

    if (updatedAny) {
      final seen = <String>{};
      final combined = <TeluguSong>[];
      for (final list in _decadeShards.values) {
        for (final s in list) {
          if (!seen.contains(s.id)) {
            seen.add(s.id);
            combined.add(s);
          }
        }
      }
      for (final s in _allSongs) {
        if (!seen.contains(s.id)) {
          seen.add(s.id);
          combined.add(s);
        }
      }
      _allSongs = combined;
    }
  }

  /// Load next page of live songs as the user scrolls
  Future<List<TeluguSong>> loadMoreLiveSongs({String language = 'all', int offset = 20}) async {
    final fresh = await OpenCatalogService.instance.fetchLiveCatalogSlice(
      language: language,
      offset: offset,
      limit: 30,
    );
    final existingIds = _allSongs.map((s) => s.id).toSet();
    for (final s in fresh) {
      if (s.isValidSong && !existingIds.contains(s.id)) {
        _allSongs.add(s);
        existingIds.add(s.id);
        _decadeShards.putIfAbsent('${s.language.toLowerCase()}_${s.decade}', () => []).add(s);
        _decadeShards.putIfAbsent(s.decade, () => []).add(s);
      }
    }
    return _allSongs;
  }

  /// Filter songs by language ('telugu', 'tamil', 'malayalam', 'kannada', 'hindi', 'english', or 'all')
  List<TeluguSong> getSongsByLanguage(String language) {
    final lang = language.toLowerCase().trim();
    if (lang == 'all' || lang.isEmpty) {
      return _allSongs;
    }
    return _allSongs.where((s) => s.language.toLowerCase() == lang).toList();
  }

  /// Get songs by specific decade with strict language filtering
  List<TeluguSong> getSongsByDecade(String decade, {String language = 'all'}) {
    final lang = language.toLowerCase().trim();
    if (lang != 'all' && lang.isNotEmpty) {
      final shardKey = '${lang}_$decade';
      if (_decadeShards.containsKey(shardKey)) {
        return _decadeShards[shardKey]!;
      }
      return _allSongs
          .where((s) => s.decade == decade && s.language.toLowerCase() == lang)
          .toList();
    }
    return _allSongs.where((s) => s.decade == decade).toList();
  }

  /// Get all songs for retro era (70s & 80s) with strict language filtering
  List<TeluguSong> getRetroSongs({String language = 'all'}) {
    return [
      ...getSongsByDecade('1970s', language: language),
      ...getSongsByDecade('1980s', language: language),
    ];
  }

  /// Get all songs for gold era (90s & 2000s) with strict language filtering
  List<TeluguSong> getGoldSongs({String language = 'all'}) {
    return [
      ...getSongsByDecade('1990s', language: language),
      ...getSongsByDecade('2000s', language: language),
    ];
  }

  /// Get all songs for modern hits era (2010s & 2020s) with strict language filtering
  List<TeluguSong> getModernHits({String language = 'all'}) {
    return [
      ...getSongsByDecade('2010s', language: language),
      ...getSongsByDecade('2020s', language: language),
    ];
  }

  /// Get songs by composer
  List<TeluguSong> getSongsByComposer(String composer, {String language = 'all'}) {
    final cLower = composer.toLowerCase();
    final list = _allSongs.where((s) => s.composer.toLowerCase().contains(cLower)).toList();
    final lang = language.toLowerCase().trim();
    if (lang == 'all' || lang.isEmpty) return list;
    return list.where((s) => s.language.toLowerCase() == lang).toList();
  }
}
