import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import '../models/telugu_song.dart';
import 'open_catalog_service.dart';
import 'taste_profiler.dart';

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
  Completer<List<TeluguSong>>? _initCompleter;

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

  /// Initial load: reads authentic catalog shards from disk cache and bundled asset shards in parallel
  Future<List<TeluguSong>> initializeCatalog() async {
    if (_isInitialized && _allSongs.isNotEmpty) {
      return _allSongs;
    }
    if (_initCompleter != null) {
      return _initCompleter!.future;
    }
    final completer = Completer<List<TeluguSong>>();
    _initCompleter = completer;

    try {
      final cacheDir = await _getCacheDirectory();
      final combined = <TeluguSong>[];
      final seenIds = <String>{};

      // 1. Read sharded catalogs in parallel across all regional languages and decades
      final shardTasks = <Future<List<TeluguSong>>>[];
      final shardKeys = <String>[];

      for (final lang in regionalLanguages) {
        for (final decade in decades) {
          shardKeys.add('${lang}_$decade');
          shardTasks.add(_loadSingleShard(cacheDir, '${lang}_$decade.json'));
        }
      }

      final results = await Future.wait(shardTasks);
      for (int i = 0; i < results.length; i++) {
        final songs = results[i];
        if (songs.isNotEmpty) {
          final shardKey = shardKeys[i];
          final decade = shardKey.split('_').last;
          _decadeShards.putIfAbsent(shardKey, () => []).addAll(songs);
          _decadeShards.putIfAbsent(decade, () => []).addAll(songs);
          for (final s in songs) {
            if (!seenIds.contains(s.id)) {
              seenIds.add(s.id);
              combined.add(s);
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

      completer.complete(_allSongs);
      return _allSongs;
    } catch (e) {
      debugPrint('Error in initializeCatalog: $e');
      completer.complete(_allSongs);
      return _allSongs;
    } finally {
      _initCompleter = null;
    }
  }

  Future<List<TeluguSong>> _loadSingleShard(Directory cacheDir, String shardFileName) async {
    final cachedFile = File('${cacheDir.path}/$shardFileName');
    if (await cachedFile.exists()) {
      try {
        final content = await cachedFile.readAsString();
        final list = jsonDecode(content) as List<dynamic>;
        return list
            .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
            .where((s) => s.isValidSong)
            .toList();
      } catch (_) {}
    }

    try {
      final assetPath = 'assets/catalog/$shardFileName';
      final content = await rootBundle.loadString(assetPath);
      final list = jsonDecode(content) as List<dynamic>;
      return list
          .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
          .where((s) => s.isValidSong)
          .toList();
    } catch (_) {
      return [];
    }
  }

  /// Lightning DNA-Tuned Remote Shard Fetcher:
  /// Instead of downloading all shards, queries remote manifest.json with ETag caching,
  /// resolves shards matching the user's primary/secondary vibe & top composers,
  /// downloads only those ~2-4 targeted shards (~3k-5k songs), and keeps active RAM strictly capped.
  Future<int> fetchDnaTunedSlice({
    TasteProfiler? profiler,
    String language = 'all',
    int maxMemoryCap = 5000,
  }) async {
    final activeProfiler = profiler ?? TasteProfiler.instance;
    final cacheDir = await _getCacheDirectory();
    final client = http.Client();
    int newlyAddedCount = 0;

    try {
      // 1. Fetch or read manifest.json with ETag caching
      Map<String, dynamic>? manifestData;
      final manifestFile = File('${cacheDir.path}/manifest.json');
      final manifestMetaFile = File('${cacheDir.path}/meta_manifest.json');
      String? manifestEtag;

      if (await manifestMetaFile.exists()) {
        try {
          final meta = jsonDecode(await manifestMetaFile.readAsString()) as Map<String, dynamic>;
          manifestEtag = meta['etag'] as String?;
        } catch (_) {}
      }

      final normalizedBase = catalogBaseUrl.endsWith('/') ? catalogBaseUrl : '$catalogBaseUrl/';
      final manifestUrl = '${normalizedBase}manifest.json';
      final manifestHeaders = <String, String>{
        'User-Agent': 'Chitauri/4.2 DNA-Fetcher',
      };
      if (manifestEtag != null && manifestEtag.isNotEmpty) {
        manifestHeaders['If-None-Match'] = manifestEtag;
      }

      try {
        final resp = await client.get(Uri.parse(manifestUrl), headers: manifestHeaders).timeout(
          const Duration(seconds: 8),
        );
        if (resp.statusCode == 200 && resp.body.isNotEmpty) {
          final remote = jsonDecode(resp.body) as Map<String, dynamic>;
          final remoteVer = remote['version'] as String? ?? '1.0.0';
          if (remoteVer.compareTo('4.2.0') >= 0 && remote.containsKey('clusters')) {
            manifestData = remote;
            await manifestFile.writeAsString(resp.body, flush: true);
            await manifestMetaFile.writeAsString(
              jsonEncode({
                'etag': resp.headers['etag'] ?? '',
                'updated_at': DateTime.now().toIso8601String(),
              }),
              flush: true,
            );
          }
        } else if (resp.statusCode == 304 && await manifestFile.exists()) {
          manifestData = jsonDecode(await manifestFile.readAsString()) as Map<String, dynamic>;
        }
      } catch (_) {
        // Fallback to cached manifest or bundled manifest
      }

      if (manifestData == null && await manifestFile.exists()) {
        try {
          manifestData = jsonDecode(await manifestFile.readAsString()) as Map<String, dynamic>;
        } catch (_) {}
      }

      if (manifestData == null) {
        try {
          final bundledManifest = await rootBundle.loadString('assets/catalog/manifest.json');
          manifestData = jsonDecode(bundledManifest) as Map<String, dynamic>;
        } catch (_) {}
      }

      // 2. Resolve target shards based on User Listening DNA
      final targetShardFiles = <String>{};
      final langFilter = language.toLowerCase().trim();

      if (manifestData != null) {
        final clusters = manifestData['clusters'] as Map<String, dynamic>? ?? {};
        final shards = manifestData['shards'] as Map<String, dynamic>? ?? {};

        final primaryVibe = activeProfiler.getPrimaryVibe();
        final topComposers = activeProfiler.getTopComposers(limit: 5).map((c) => c.toLowerCase()).toSet();

        // 2a. Match primary and secondary DNA vibe clusters
        for (final entry in clusters.entries) {
          final clusterVibe = entry.key;
          final clusterMeta = entry.value as Map<String, dynamic>;
          final shardList = (clusterMeta['shards'] as List<dynamic>?)?.map((e) => e.toString()).toList() ?? [];

          if (clusterVibe.toLowerCase() == primaryVibe.toLowerCase() ||
              activeProfiler.vibeWeights.containsKey(clusterVibe)) {
            targetShardFiles.addAll(shardList);
          }
        }

        // 2b. Match shards with user's favorite composers and preferred language
        for (final shardMeta in shards.values) {
          if (shardMeta is Map<String, dynamic>) {
            final shardFile = shardMeta['file'] as String?;
            final shardLang = (shardMeta['language'] as String? ?? '').toLowerCase();
            final shardComposers = (shardMeta['top_composers'] as List<dynamic>?)
                    ?.map((c) => c.toString().toLowerCase())
                    .toList() ??
                [];

            if (shardFile == null) continue;

            final matchesLang = langFilter == 'all' || langFilter.isEmpty || shardLang == langFilter || shardLang == 'all';
            final hasComposerOverlap = shardComposers.any((c) => topComposers.contains(c));

            if (matchesLang && hasComposerOverlap) {
              targetShardFiles.add(shardFile);
            }
          }
        }

        // 2c. If cold-start or few matches, pick latest 2020s & 2010s shards for the language
        if (targetShardFiles.length < 2) {
          for (final shardMeta in shards.values) {
            if (shardMeta is Map<String, dynamic>) {
              final shardFile = shardMeta['file'] as String?;
              final shardLang = (shardMeta['language'] as String? ?? '').toLowerCase();
              final shardDecade = shardMeta['decade'] as String? ?? '';
              if (shardFile == null) continue;

              final matchesLang = langFilter == 'all' || langFilter.isEmpty || shardLang == langFilter;
              if (matchesLang && (shardDecade == '2020s' || shardDecade == '2010s')) {
                targetShardFiles.add(shardFile);
                if (targetShardFiles.length >= 4) break;
              }
            }
          }
        }
      }

      // Limit concurrent shards to top 4 to keep network and memory strictly bounded
      final selectedShards = targetShardFiles.take(4).toList();

      // 3. Parallel fetch of targeted shards with ETag caching
      final fetchedSongs = <TeluguSong>[];
      await Future.wait(selectedShards.map((filename) async {
        final shardFile = File('${cacheDir.path}/$filename');
        final metaFile = File('${cacheDir.path}/meta_$filename');
        String? cachedEtag;

        if (await metaFile.exists()) {
          try {
            final meta = jsonDecode(await metaFile.readAsString()) as Map<String, dynamic>;
            cachedEtag = meta['etag'] as String?;
          } catch (_) {}
        }

        final headers = <String, String>{
          'User-Agent': 'Chitauri/4.2 DNA-Fetcher',
        };
        if (cachedEtag != null && cachedEtag.isNotEmpty) {
          headers['If-None-Match'] = cachedEtag;
        }

        try {
          final urlStr = '$normalizedBase$filename';
          final resp = await client.get(Uri.parse(urlStr), headers: headers).timeout(
            const Duration(seconds: 8),
          );

          if (resp.statusCode == 200 && resp.body.isNotEmpty) {
            final list = jsonDecode(resp.body) as List<dynamic>;
            final parsed = list
                .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
                .where((s) => s.isValidSong)
                .toList();

            if (parsed.isNotEmpty) {
              await shardFile.writeAsString(resp.body, flush: true);
              await metaFile.writeAsString(
                jsonEncode({
                  'etag': resp.headers['etag'] ?? '',
                  'updated_at': DateTime.now().toIso8601String(),
                }),
                flush: true,
              );
              fetchedSongs.addAll(parsed);
            }
          } else if (resp.statusCode == 304 && await shardFile.exists()) {
            final content = await shardFile.readAsString();
            final list = jsonDecode(content) as List<dynamic>;
            final parsed = list
                .map((e) => TeluguSong.fromJson(e as Map<String, dynamic>))
                .where((s) => s.isValidSong)
                .toList();
            fetchedSongs.addAll(parsed);
          }
        } catch (_) {}
      }));

      // 4. Merge fresh DNA songs into active catalog
      final existingFingerprints = <String>{};
      for (final s in _allSongs) {
        existingFingerprints.add(s.canonicalFingerprint);
      }

      for (final s in fetchedSongs) {
        if (!existingFingerprints.contains(s.canonicalFingerprint)) {
          existingFingerprints.add(s.canonicalFingerprint);
          _allSongs.add(s);
          _decadeShards.putIfAbsent('${s.language.toLowerCase()}_${s.decade}', () => []).add(s);
          _decadeShards.putIfAbsent(s.decade, () => []).add(s);
          newlyAddedCount++;
        }
      }

      // Also merge live slice from iTunes public open catalog
      try {
        final live = await OpenCatalogService.instance.fetchLiveCatalogSlice(language: language);
        for (final s in live) {
          if (!existingFingerprints.contains(s.canonicalFingerprint)) {
            existingFingerprints.add(s.canonicalFingerprint);
            _allSongs.add(s);
            _decadeShards.putIfAbsent('${s.language.toLowerCase()}_${s.decade}', () => []).add(s);
            _decadeShards.putIfAbsent(s.decade, () => []).add(s);
            newlyAddedCount++;
          }
        }
      } catch (_) {}

      // 5. Memory Safety Cap: If active songs exceed maxMemoryCap (e.g. 5,000),
      // prune the lowest scoring songs to keep RAM strictly under 8–10 MB.
      if (_allSongs.length > maxMemoryCap) {
        _allSongs.sort((a, b) {
          final scoreA = activeProfiler.computeSongScore(a) + (a.popularity / 200.0);
          final scoreB = activeProfiler.computeSongScore(b) + (b.popularity / 200.0);
          return scoreB.compareTo(scoreA);
        });
        _allSongs = _allSongs.take(maxMemoryCap).toList();

        // Rebuild decade shards with pruned set
        _decadeShards.clear();
        for (final s in _allSongs) {
          _decadeShards.putIfAbsent('${s.language.toLowerCase()}_${s.decade}', () => []).add(s);
          _decadeShards.putIfAbsent(s.decade, () => []).add(s);
        }
      }
    } finally {
      client.close();
    }

    return newlyAddedCount;
  }

  /// Asynchronously fetches sharded JSON files over HTTPS from GitHub with ETag & Last-Modified caching
  Future<void> refreshFromCloud({String language = 'all'}) async {
    await fetchDnaTunedSlice(
      profiler: TasteProfiler.instance,
      language: language,
    );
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
