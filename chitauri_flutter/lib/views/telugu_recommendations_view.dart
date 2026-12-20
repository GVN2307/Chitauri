import 'dart:async';
import 'dart:math';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/telugu_song.dart';
import '../models/track.dart';
import '../services/audio_player_service.dart';
import '../services/storage_service.dart';
import '../services/taste_profiler.dart';
import '../services/telugu_catalog_service.dart';
import '../services/song_genuinity_verifier.dart';
import '../services/youtube_service.dart';
import '../theme/pulse_theme.dart';
import '../widgets/cached_banner_image.dart';
import '../widgets/language_onboarding_dialog.dart';
import '../services/recommendation_ml_engine.dart';

enum RecommendationViewMode {
  iconGrid,
  compactList,
}

enum RecommendationSortOption {
  recommended,
  titleAsc,
  titleDesc,
  latestFirst,
  oldestFirst,
}

class TeluguRecommendationsView extends StatefulWidget {
  final VoidCallback? onSwitchToLibrary;
  final Function(DownloadTask task)? onStartDownload;

  const TeluguRecommendationsView({
    super.key,
    this.onSwitchToLibrary,
    this.onStartDownload,
  });

  @override
  State<TeluguRecommendationsView> createState() => _TeluguRecommendationsViewState();
}

class _TeluguRecommendationsViewState extends State<TeluguRecommendationsView>
    with AutomaticKeepAliveClientMixin {
  final TeluguCatalogService _catalogService = TeluguCatalogService.instance;
  final TasteProfiler _tasteProfiler = TasteProfiler.instance;
  final RecommendationMlEngine _mlEngine = RecommendationMlEngine.instance;

  MoodCategory? _activeMoodFilter;
  MoodSuggestion? _currentMoodSuggestion;

  @override
  bool get wantKeepAlive => true;

  List<String> _userLanguages = ['telugu'];
  String _selectedLanguage = 'all';
  String _selectedFilter = 'For You';
  RecommendationViewMode _viewMode = RecommendationViewMode.iconGrid;
  RecommendationSortOption _sortOption = RecommendationSortOption.recommended;

  bool _isLoading = true;
  int _refreshCounter = 0;
  List<ScoredTeluguSong> _allRankedSongs = [];
  List<DynamicPlaylistMix> _dynamicMixes = [];
  List<TeluguSong> _spotlightSongs = [];
  List<String> _topComposers = [];

  // Lazy loading pagination (+24 per scroll page)
  final ScrollController _scrollController = ScrollController();
  int _displayedCount = 24;
  bool _isLoadingMore = false;

  // Active downloads map
  final Map<String, double> _downloadProgress = {};
  final Map<String, String> _downloadStatusText = {};
  final Set<String> _completedSongIds = {};

  StreamSubscription<DownloadProgressEvent>? _progressSub;

  @override
  void initState() {
    super.initState();
    _loadSavedViewMode();
    _initData();
    _subscribeToProgress();
    _scrollController.addListener(_onScroll);
  }

  Future<void> _loadSavedViewMode() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final modeIndex = prefs.getInt('for_you_view_mode');
      if (modeIndex != null && modeIndex >= 0 && modeIndex < RecommendationViewMode.values.length) {
        if (mounted) {
          setState(() {
            _viewMode = RecommendationViewMode.values[modeIndex];
          });
        }
      }
    } catch (_) {}
  }

  void _onScroll() {
    if (_scrollController.position.pixels >= _scrollController.position.maxScrollExtent * 0.75) {
      if (!_isLoadingMore && _displayedCount < _allRankedSongs.length) {
        setState(() {
          _displayedCount = (_displayedCount + 24).clamp(0, _allRankedSongs.length);
        });
      } else if (!_isLoadingMore && _displayedCount >= _allRankedSongs.length) {
        _fetchMoreLiveSongs();
      }
    }
  }

  Future<void> _fetchMoreLiveSongs() async {
    if (_isLoadingMore) return;
    setState(() => _isLoadingMore = true);
    try {
      await _catalogService.loadMoreLiveSongs(language: _selectedLanguage, offset: _displayedCount);
      _applyFilterAndSort();
    } catch (_) {}
    if (mounted) {
      setState(() => _isLoadingMore = false);
    }
  }

  void _subscribeToProgress() {
    _progressSub = YouTubeService.instance.downloadProgressStream.listen((event) {
      if (mounted) {
        setState(() {
          if (event.isCompleted) {
            _completedSongIds.add(event.songId);
            _downloadProgress.remove(event.songId);
            _downloadStatusText.remove(event.songId);
            _tasteProfiler.addDownloadedSong(event.songId, event.title);
          } else {
            _downloadProgress[event.songId] = event.progress;
            _downloadStatusText[event.songId] = event.statusText;
          }
        });
      }
    });
  }

  @override
  void dispose() {
    _scrollController.removeListener(_onScroll);
    _scrollController.dispose();
    _progressSub?.cancel();
    super.dispose();
  }

  Future<void> _initData() async {
    setState(() => _isLoading = true);
    final prefs = await SharedPreferences.getInstance();
    _userLanguages = prefs.getStringList('selected_user_languages') ?? ['telugu'];
    if (_userLanguages.length == 1) {
      _selectedLanguage = _userLanguages.first;
    } else {
      _selectedLanguage = 'all';
    }

    await _tasteProfiler.initialize();
    await _catalogService.initializeCatalog();
    if (!mounted) return;
    _topComposers = _tasteProfiler.getTopComposers(limit: 5);
    _applyFilterAndSort();
    if (mounted) {
      setState(() {
        _isLoading = false;
      });
    }
  }

  void _applyFilterAndSort() {
    // 1. Strict Language Candidate Pool
    List<TeluguSong> rawPool;
    if (_selectedLanguage == 'all') {
      rawPool = _catalogService.allSongs
          .where((s) => _userLanguages.contains(s.language.toLowerCase()))
          .toList();
    } else {
      rawPool = _catalogService.allSongs
          .where((s) => s.language.toLowerCase() == _selectedLanguage.toLowerCase())
          .toList();
    }

    // Verify genuinity & auto-correct song titles before Home feed ranking
    rawPool = SongGenuinityVerifier.instance.filterAndCorrectForHome(rawPool);

    // 2. Filter Pool based on Category Filter Chips
    List<TeluguSong> filteredPool = [];
    if (_activeMoodFilter != null) {
      filteredPool = _mlEngine.clusterByMoodKNN(rawPool, _activeMoodFilter!, k: 50);
    } else {
      switch (_selectedFilter) {
        case 'For You':
          filteredPool = rawPool;
          break;
        case '70s–80s Retro':
          filteredPool = rawPool.where((s) => s.decade == '1970s' || s.decade == '1980s').toList();
          break;
        case '90s–00s Gold':
          filteredPool = rawPool.where((s) => s.decade == '1990s' || s.decade == '2000s').toList();
          break;
        case '2010s–20s Hits':
          filteredPool = rawPool.where((s) => s.decade == '2010s' || s.decade == '2020s').toList();
          break;
        default:
          filteredPool = rawPool.where((s) => s.composer.toLowerCase().contains(_selectedFilter.toLowerCase())).toList();
          break;
      }
    }

    _currentMoodSuggestion = _mlEngine.detectContextualMood(rawPool);

    // 3. Rank candidate songs using TasteProfiler (Strictly exclude downloaded songs from "For You")
    final bool isForYou = (_selectedFilter == 'For You');
    var ranked = _tasteProfiler.rankSongs(filteredPool, excludeDownloaded: isForYou);

    // 4. Apply Sorting
    switch (_sortOption) {
      case RecommendationSortOption.recommended:
        break;
      case RecommendationSortOption.titleAsc:
        ranked.sort((a, b) => a.song.title.toLowerCase().compareTo(b.song.title.toLowerCase()));
        break;
      case RecommendationSortOption.titleDesc:
        ranked.sort((a, b) => b.song.title.toLowerCase().compareTo(a.song.title.toLowerCase()));
        break;
      case RecommendationSortOption.latestFirst:
        ranked.sort((a, b) {
          final yr = b.song.year.compareTo(a.song.year);
          if (yr != 0) return yr;
          final pop = b.song.popularity.compareTo(a.song.popularity);
          if (pop != 0) return pop;
          return a.song.title.toLowerCase().compareTo(b.song.title.toLowerCase());
        });
        break;
      case RecommendationSortOption.oldestFirst:
        ranked.sort((a, b) {
          final yr = a.song.year.compareTo(b.song.year);
          if (yr != 0) return yr;
          final pop = b.song.popularity.compareTo(a.song.popularity);
          if (pop != 0) return pop;
          return a.song.title.toLowerCase().compareTo(b.song.title.toLowerCase());
        });
        break;
    }

    // 5. Generate Dynamic Mixes strictly scoped to active language
    _dynamicMixes = _tasteProfiler.generateDynamicMixes(rawPool, refreshCounter: _refreshCounter);

    // 6. Generate Spotlight Shelf for Rhythm-DNA (Popularity 50–78, high rarity)
    final candidatesForSpotlight = rawPool
        .where((s) => s.popularity >= 50 && s.popularity <= 78)
        .toList();
    candidatesForSpotlight.shuffle(Random(_refreshCounter * 31 + DateTime.now().hour));
    _spotlightSongs = candidatesForSpotlight.take(12).toList();
    if (_spotlightSongs.length < 4) {
      final fallbackSpotlight = rawPool.where((s) => s.popularity >= 50 && s.popularity <= 85).toList();
      fallbackSpotlight.shuffle(Random(_refreshCounter * 17));
      _spotlightSongs = fallbackSpotlight.take(12).toList();
    }

    setState(() {
      _allRankedSongs = _diversifyAdjacentSongs(ranked);
      _spotlightSongs = _diversifyMovies(_spotlightSongs);
      _displayedCount = 24.clamp(0, _allRankedSongs.length);
    });
  }

  /// Ensures adjacent Home cards do not show the same movie/thumbnail side-by-side.
  List<ScoredTeluguSong> _diversifyAdjacentSongs(List<ScoredTeluguSong> items) {
    if (items.length <= 2) return items;
    final remaining = List<ScoredTeluguSong>.from(items);
    final result = <ScoredTeluguSong>[];
    String? lastMovie;
    String? lastBanner;
    while (remaining.isNotEmpty) {
      int pickIdx = 0;
      for (int i = 0; i < remaining.length; i++) {
        final m = remaining[i].song.movie.toLowerCase().trim();
        final b = remaining[i].song.bannerUrl?.trim() ?? '';
        if (m != lastMovie && (b.isEmpty || b != lastBanner)) {
          pickIdx = i;
          break;
        }
      }
      final picked = remaining.removeAt(pickIdx);
      result.add(picked);
      lastMovie = picked.song.movie.toLowerCase().trim();
      lastBanner = picked.song.bannerUrl?.trim() ?? '';
    }
    return result;
  }

  List<TeluguSong> _diversifyMovies(List<TeluguSong> items) {
    if (items.length <= 2) return items;
    final remaining = List<TeluguSong>.from(items);
    final result = <TeluguSong>[];
    String? lastMovie;
    while (remaining.isNotEmpty) {
      int pickIdx = 0;
      for (int i = 0; i < remaining.length; i++) {
        if (remaining[i].movie.toLowerCase().trim() != lastMovie) {
          pickIdx = i;
          break;
        }
      }
      final picked = remaining.removeAt(pickIdx);
      result.add(picked);
      lastMovie = picked.movie.toLowerCase().trim();
    }
    return result;
  }

  Future<void> _openLanguagePreferences() async {
    final chosen = await LanguageOnboardingDialog.show(context, initial: _userLanguages);
    if (chosen != null && mounted) {
      final prefs = await SharedPreferences.getInstance();
      final freshLangs = prefs.getStringList('selected_user_languages') ?? ['telugu'];
      setState(() {
        _userLanguages = freshLangs;
        if (!_userLanguages.contains(_selectedLanguage) && _selectedLanguage != 'all') {
          _selectedLanguage = _userLanguages.first;
        }
      });
      _applyFilterAndSort();
    }
  }

  Future<void> _onSongCardTap(TeluguSong song) async {
    final isDownloaded = _completedSongIds.contains(song.id) || _tasteProfiler.isSongDownloaded(song);
    if (isDownloaded) {
      final tracks = await StorageService.instance.loadTracks();
      Track? match;
      try {
        match = tracks.firstWhere(
          (t) =>
              t.id == song.id ||
              t.title.toLowerCase().trim() == song.title.toLowerCase().trim() ||
              t.title.toLowerCase().contains(song.cleanTitle.toLowerCase()) ||
              song.cleanTitle.toLowerCase().contains(t.title.toLowerCase()),
        );
      } catch (_) {}

      if (match != null && match.filePath.isNotEmpty) {
        await AudioPlayerService.instance.playTrack(match, tracks);
        return;
      }
    }

    _triggerDownload(song);
  }

  Future<void> _triggerDownload(TeluguSong song) async {
    if (_downloadProgress.containsKey(song.id)) return;

    // Register downloaded song for taste profiling
    _tasteProfiler.addDownloadedSong(song.id, song.title);

    setState(() {
      _downloadProgress[song.id] = 0.05;
      _downloadStatusText[song.id] = '0%';
    });

    if (widget.onStartDownload != null) {
      final task = DownloadTask(
        videoId: song.id,
        title: song.title,
        channel: song.subtitle,
        status: DownloadStatus.queued,
        songItem: song,
        artworkUrl: song.bannerUrl,
      );
      widget.onStartDownload!(task);

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Row(
              children: [
                const Icon(Icons.downloading_rounded, color: PulseColors.onPrimary, size: 20),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Added "${song.title}" to Download Queue',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: PulseColors.onPrimary, fontWeight: FontWeight.bold, fontSize: 13),
                  ),
                ),
              ],
            ),
            backgroundColor: PulseColors.primaryMint,
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            duration: const Duration(seconds: 2),
          ),
        );
      }
    }
  }

  void _showDynamicMixModal(DynamicPlaylistMix mix) {
    showModalBottomSheet(
      context: context,
      backgroundColor: PulseColors.cardSurface,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        List<TeluguSong> currentTracks = List.from(mix.tracks);
        int localRefresh = _refreshCounter;
        bool isLoadingMoreInModal = false;

        return StatefulBuilder(
          builder: (modalContext, setModalState) {
            return DraggableScrollableSheet(
              initialChildSize: 0.75,
              minChildSize: 0.45,
              maxChildSize: 0.95,
              expand: false,
              builder: (_, sheetScrollController) {
                sheetScrollController.addListener(() {
                  if (sheetScrollController.position.pixels >= sheetScrollController.position.maxScrollExtent * 0.8) {
                    if (!isLoadingMoreInModal && currentTracks.length < 60) {
                      setModalState(() => isLoadingMoreInModal = true);
                      final rawPool = _selectedLanguage == 'all'
                          ? _catalogService.allSongs.where((s) => _userLanguages.contains(s.language.toLowerCase())).toList()
                          : _catalogService.allSongs.where((s) => s.language.toLowerCase() == _selectedLanguage.toLowerCase()).toList();

                      final nextMixes = _tasteProfiler.generateDynamicMixes(
                        rawPool,
                        refreshCounter: localRefresh + currentTracks.length,
                      );
                      final match = nextMixes.firstWhere(
                        (m) => m.title == mix.title,
                        orElse: () => nextMixes.first,
                      );
                      final fresh = match.tracks.where((t) => !currentTracks.any((c) => c.id == t.id)).toList();
                      setModalState(() {
                        if (fresh.isNotEmpty) {
                          currentTracks.addAll(fresh);
                        }
                        isLoadingMoreInModal = false;
                      });
                    }
                  }
                });

                return Padding(
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Center(
                        child: Container(
                          width: 40,
                          height: 4,
                          decoration: BoxDecoration(
                            color: PulseColors.outlineVariant,
                            borderRadius: BorderRadius.circular(2),
                          ),
                        ),
                      ),
                      const SizedBox(height: 16),
                      Row(
                        children: [
                          if (mix.assetCoverPath != null) ...[
                            ClipRRect(
                              borderRadius: BorderRadius.circular(12),
                              child: Image.asset(
                                mix.assetCoverPath!,
                                width: 50,
                                height: 50,
                                fit: BoxFit.cover,
                              ),
                            ),
                          ] else ...[
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: PulseColors.primaryMint.withOpacity(0.15),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: const Icon(Icons.auto_awesome, color: PulseColors.primaryMint, size: 24),
                            ),
                          ],
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  mix.title,
                                  style: const TextStyle(
                                    color: PulseColors.textWhite,
                                    fontSize: 18,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                                Text(
                                  '${currentTracks.length} tracks • ${mix.subtitle}',
                                  style: const TextStyle(color: PulseColors.textMuted, fontSize: 12),
                                ),
                              ],
                            ),
                          ),
                          IconButton(
                            icon: const Icon(Icons.refresh_rounded, color: PulseColors.primaryMint, size: 22),
                            tooltip: 'Refresh Mix',
                            onPressed: () {
                              setModalState(() {
                                localRefresh += 79;
                                final rawPool = _selectedLanguage == 'all'
                                    ? _catalogService.allSongs.where((s) => _userLanguages.contains(s.language.toLowerCase())).toList()
                                    : _catalogService.allSongs.where((s) => s.language.toLowerCase() == _selectedLanguage.toLowerCase()).toList();
                                final freshMixes = _tasteProfiler.generateDynamicMixes(rawPool, refreshCounter: localRefresh);
                                final match = freshMixes.firstWhere((m) => m.title == mix.title, orElse: () => freshMixes.first);
                                currentTracks = List.from(match.tracks);
                              });
                            },
                          ),
                        ],
                      ),
                      const SizedBox(height: 14),

                      // Download Full Mix Queue Button
                      SizedBox(
                        width: double.infinity,
                        height: 44,
                        child: ElevatedButton.icon(
                          onPressed: () {
                            Navigator.pop(ctx);
                            _queueFullMix(currentTracks);
                          },
                          icon: const Icon(Icons.download_rounded, color: PulseColors.onPrimary, size: 20),
                          label: Text(
                            'Download Full Mix Queue (${currentTracks.length} Songs)',
                            style: const TextStyle(color: PulseColors.onPrimary, fontWeight: FontWeight.bold, fontSize: 13),
                          ),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: PulseColors.primaryMint,
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      const Divider(color: PulseColors.borderSubtle),

                      // Songs List
                      Expanded(
                        child: ListView.separated(
                          controller: sheetScrollController,
                          itemCount: currentTracks.length + (isLoadingMoreInModal ? 1 : 0),
                          separatorBuilder: (_, __) => const SizedBox(height: 8),
                          itemBuilder: (context, idx) {
                            if (idx >= currentTracks.length) {
                              return const Center(
                                child: Padding(
                                  padding: EdgeInsets.all(8.0),
                                  child: SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(strokeWidth: 2, color: PulseColors.primaryMint),
                                  ),
                                ),
                              );
                            }
                            final song = currentTracks[idx];
                            return ListTile(
                              contentPadding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                              leading: ClipRRect(
                                borderRadius: BorderRadius.circular(8),
                                child: CachedBannerImage(
                                  imageUrl: song.bannerUrl,
                                  movie: song.movie,
                                  language: song.language,
                                  videoId: song.id,
                                  width: 48,
                                  height: 48,
                                ),
                              ),
                              title: Text(
                                song.title,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(color: PulseColors.textWhite, fontSize: 14, fontWeight: FontWeight.w600),
                              ),
                              subtitle: Text(
                                song.subtitle,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(color: PulseColors.textMuted, fontSize: 12),
                              ),
                              trailing: IconButton(
                                icon: const Icon(Icons.download_rounded, color: PulseColors.primaryMint, size: 22),
                                onPressed: () {
                                  _triggerDownload(song);
                                },
                              ),
                              onTap: () => _onSongCardTap(song),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
                );
              },
            );
          },
        );
      },
    );
  }

  void _queueFullMix(List<TeluguSong> tracks) {
    int count = 0;
    for (final song in tracks) {
      if (!_tasteProfiler.isSongDownloaded(song)) {
        final task = DownloadTask(
          videoId: song.id,
          title: song.title,
          channel: song.subtitle,
          status: DownloadStatus.queued,
          statusText: 'In Queue',
          progress: 0.0,
          songItem: song,
          artworkUrl: song.bannerUrl,
        );
        widget.onStartDownload?.call(task);
        count++;
      }
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Added $count tracks to sequential download queue!'),
        backgroundColor: PulseColors.primaryMint,
        duration: const Duration(seconds: 4),
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  Future<void> _handleRefresh() async {
    setState(() {
      _refreshCounter++;
      _tasteProfiler.clearSessionImpressions();
    });
    try {
      final added = await _catalogService.fetchDnaTunedSlice(
        profiler: _tasteProfiler,
        language: _selectedLanguage,
      );
      if (!mounted) return;
      _applyFilterAndSort();
      if (added > 0) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              '⚡ DNA Slice synced: +$added fresh tracks tuned to your taste',
              style: const TextStyle(color: PulseColors.primaryMint, fontWeight: FontWeight.bold),
            ),
            backgroundColor: PulseColors.cardSurface,
            duration: const Duration(seconds: 2),
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      debugPrint('Error during onRefresh: $e');
      if (mounted) {
        _applyFilterAndSort();
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    if (_isLoading) {
      return const Center(
        child: CircularProgressIndicator(color: PulseColors.primaryMint),
      );
    }

    final visibleSongs = _allRankedSongs.take(_displayedCount).toList();

    return RefreshIndicator(
      color: PulseColors.primaryMint,
      backgroundColor: PulseColors.cardSurface,
      onRefresh: _handleRefresh,
      child: CustomScrollView(
        controller: _scrollController,
        slivers: [
          // 1. Sticky Control Bar & Filter Header
          SliverToBoxAdapter(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Top Header Row
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
                  child: Row(
                    children: [
                      const Icon(Icons.auto_awesome, color: PulseColors.primaryMint, size: 22),
                      const SizedBox(width: 8),
                      const Text(
                        'For You',
                        style: TextStyle(
                          color: PulseColors.textWhite,
                          fontSize: 22,
                          fontWeight: FontWeight.bold,
                          letterSpacing: -0.4,
                        ),
                      ),
                      const Spacer(),
                      // Refresh Feed Button
                      IconButton(
                        icon: const Icon(Icons.refresh_rounded, color: PulseColors.textMuted, size: 22),
                        tooltip: 'Refresh Feed',
                        onPressed: () {
                          setState(() {
                            _refreshCounter++;
                            _tasteProfiler.clearSessionImpressions();
                          });
                          _applyFilterAndSort();
                        },
                      ),
                      // View Switcher (Square Grid vs List)
                      _buildViewSwitcherButton(),
                      // Sort Menu Button
                      _buildSortMenuButton(),
                      // Manage Languages Button
                      IconButton(
                        icon: const Icon(Icons.language, color: PulseColors.primaryMint, size: 22),
                        tooltip: 'Manage Languages',
                        onPressed: _openLanguagePreferences,
                      ),
                    ],
                  ),
                ),

                // Horizontal Language Pills Bar
                _buildLanguagePillsBar(),
                const SizedBox(height: 12),

                // Section 1: Spotify-Style 2-Column Compact Mix Grid (6 Mix Cards)
                if (_dynamicMixes.isNotEmpty) ...[
                  const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 16),
                    child: Text(
                      'Your Daily Mixes',
                      style: TextStyle(
                        color: PulseColors.textWhite,
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        letterSpacing: -0.2,
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  _buildSpotifyCompactMixGrid(),
                  const SizedBox(height: 16),
                ],

                // Mood AI & Random Forest Shuffler
                _buildMoodUnderstandingShelf(),
                const SizedBox(height: 16),

                // Section 2: "Picked For Your Rhythm-DNA" Spotlight Shelf
                if (_spotlightSongs.isNotEmpty) ...[
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Row(
                      children: [
                        const Text(
                          'Picked For Your Rhythm-DNA',
                          style: TextStyle(
                            color: PulseColors.textWhite,
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                            letterSpacing: -0.2,
                          ),
                        ),
                        const Spacer(),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                          decoration: BoxDecoration(
                            color: PulseColors.primaryMint.withOpacity(0.12),
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(color: PulseColors.primaryMint.withOpacity(0.3)),
                          ),
                          child: const Text(
                            'Pop. 50–78',
                            style: TextStyle(
                              color: PulseColors.primaryMint,
                              fontSize: 10,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 8),
                  _buildSpotlightShelf(),
                  const SizedBox(height: 16),
                ],

                // Section 3: Category Filter Chips Header
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 16),
                  child: Text(
                    'Discover & Explore',
                    style: TextStyle(
                      color: PulseColors.textWhite,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      letterSpacing: -0.2,
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                _buildFilterChips(),
                const SizedBox(height: 10),
              ],
            ),
          ),

          // 2. Main Discovery Feed (SliverGrid or SliverList)
          if (visibleSongs.isEmpty)
            const SliverToBoxAdapter(
              child: Padding(
                padding: EdgeInsets.symmetric(vertical: 40),
                child: Center(
                  child: Text(
                    'No songs found for this selection.',
                    style: TextStyle(color: PulseColors.textMuted),
                  ),
                ),
              ),
            )
          else if (_viewMode == RecommendationViewMode.iconGrid)
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              sliver: SliverGrid(
                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 2,
                  crossAxisSpacing: 12,
                  mainAxisSpacing: 12,
                  childAspectRatio: 0.74,
                ),
                delegate: SliverChildBuilderDelegate(
                  (context, index) {
                    final item = visibleSongs[index];
                    _tasteProfiler.recordSessionImpression(item.song.id);
                    return _buildGridCard(item);
                  },
                  childCount: visibleSongs.length,
                ),
              ),
            )
          else
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              sliver: SliverList(
                delegate: SliverChildBuilderDelegate(
                  (context, index) {
                    final item = visibleSongs[index];
                    _tasteProfiler.recordSessionImpression(item.song.id);
                    return _buildCompactListCard(item);
                  },
                  childCount: visibleSongs.length,
                ),
              ),
            ),

          // 3. Bottom Spacing & Loading Indicator
          SliverToBoxAdapter(
            child: Column(
              children: [
                if (_isLoadingMore)
                  const Padding(
                    padding: EdgeInsets.all(16.0),
                    child: Center(
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: PulseColors.primaryMint,
                      ),
                    ),
                  ),
                const SizedBox(height: 100),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // Language Pills Bar (strictly user-selected languages)
  Widget _buildLanguagePillsBar() {
    final List<Map<String, String>> pills = [];
    if (_userLanguages.length > 1) {
      pills.add({'label': 'All', 'value': 'all'});
    }
    for (final l in _userLanguages) {
      final title = l.isNotEmpty ? l[0].toUpperCase() + l.substring(1) : l;
      pills.add({'label': title, 'value': l});
    }

    return SizedBox(
      height: 34,
      child: ListView.separated(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        scrollDirection: Axis.horizontal,
        itemCount: pills.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (context, index) {
          final p = pills[index];
          final isSelected = _selectedLanguage == p['value'];

          return GestureDetector(
            onTap: () {
              if (_selectedLanguage != p['value']) {
                setState(() {
                  _selectedLanguage = p['value']!;
                });
                _applyFilterAndSort();
              }
            },
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 180),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
              decoration: BoxDecoration(
                color: isSelected ? PulseColors.primaryMint : PulseColors.surfaceContainerHigh,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(
                  color: isSelected ? PulseColors.primaryMint : PulseColors.cardBorder,
                  width: 1,
                ),
              ),
              child: Text(
                p['label']!,
                style: TextStyle(
                  color: isSelected ? PulseColors.onPrimary : PulseColors.textWhite,
                  fontSize: 12,
                  fontWeight: isSelected ? FontWeight.bold : FontWeight.w500,
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  // Section 1: Spotify 2-Column Compact Mix Grid (6 Rectangular Mix Cards)
  Widget _buildSpotifyCompactMixGrid() {
    final displayMixes = _dynamicMixes.take(6).toList();

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: GridView.builder(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 2,
          crossAxisSpacing: 8,
          mainAxisSpacing: 8,
          childAspectRatio: 2.7,
        ),
        itemCount: displayMixes.length,
        itemBuilder: (context, index) {
          final mix = displayMixes[index];
          final firstBanner = mix.tracks.isNotEmpty ? mix.tracks.first.bannerUrl : null;

          return InkWell(
            onTap: () => _showDynamicMixModal(mix),
            borderRadius: BorderRadius.circular(8),
            child: Container(
              decoration: BoxDecoration(
                color: PulseColors.surfaceContainerHigh,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0x1AFFFFFF), width: 0.8),
              ),
              child: Row(
                children: [
                  ClipRRect(
                    borderRadius: const BorderRadius.horizontal(left: Radius.circular(8)),
                    child: mix.assetCoverPath != null
                        ? Image.asset(
                            mix.assetCoverPath!,
                            width: 54,
                            height: 54,
                            fit: BoxFit.cover,
                            errorBuilder: (_, __, ___) => CachedBannerImage(
                              imageUrl: firstBanner,
                              movie: mix.tracks.isNotEmpty ? mix.tracks.first.movie : null,
                              language: mix.tracks.isNotEmpty ? mix.tracks.first.language : null,
                              videoId: mix.tracks.isNotEmpty ? mix.tracks.first.id : null,
                              width: 54,
                              height: 54,
                              fit: BoxFit.cover,
                            ),
                          )
                        : CachedBannerImage(
                            imageUrl: firstBanner,
                            movie: mix.tracks.isNotEmpty ? mix.tracks.first.movie : null,
                            language: mix.tracks.isNotEmpty ? mix.tracks.first.language : null,
                            videoId: mix.tracks.isNotEmpty ? mix.tracks.first.id : null,
                            width: 54,
                            height: 54,
                            fit: BoxFit.cover,
                          ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      mix.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: PulseColors.textWhite,
                        fontSize: 12,
                        fontWeight: FontWeight.bold,
                        height: 1.2,
                      ),
                    ),
                  ),
                  GestureDetector(
                    onTap: () {
                      setState(() {
                        _refreshCounter++;
                      });
                      _applyFilterAndSort();
                    },
                    child: Container(
                      padding: const EdgeInsets.all(6),
                      margin: const EdgeInsets.only(right: 6),
                      decoration: BoxDecoration(
                        color: PulseColors.surfaceContainerLowest.withOpacity(0.5),
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(
                        Icons.refresh_rounded,
                        color: PulseColors.primaryMint,
                        size: 14,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  void _triggerRandomForestShuffle() {
    final rawPool = _selectedLanguage == 'all'
        ? _catalogService.allSongs.where((s) => _userLanguages.contains(s.language.toLowerCase())).toList()
        : _catalogService.allSongs.where((s) => s.language.toLowerCase() == _selectedLanguage.toLowerCase()).toList();

    setState(() {
      _refreshCounter++;
      _activeMoodFilter = null;
      final forestShuffled = _mlEngine.randomForestMoodShuffle(
        rawPool,
        count: 36,
        explorationRate: 0.40,
        randomSeed: _refreshCounter * 47 + DateTime.now().minute,
      );
      _allRankedSongs = forestShuffled.map((song) => ScoredTeluguSong(
        song: song,
        score: (song.popularity / 100.0).clamp(0.70, 0.99),
        recommendationReason: '🌲 Random Forest Discovery',
      )).toList();
      _displayedCount = 24.clamp(0, _allRankedSongs.length);
    });

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: const Row(
          children: [
            Icon(Icons.forest_rounded, color: PulseColors.onPrimary, size: 20),
            SizedBox(width: 8),
            Expanded(
              child: Text(
                'Random Forest shuffled songs & moods across diverse clusters!',
                style: TextStyle(color: PulseColors.onPrimary, fontWeight: FontWeight.bold, fontSize: 12),
              ),
            ),
          ],
        ),
        backgroundColor: const Color(0xFF2E7D32),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        duration: const Duration(seconds: 2),
      ),
    );
  }

  String _getMoodChipLabel(MoodCategory cat) {
    switch (cat) {
      case MoodCategory.breezyMelody:
        return '🌸 Melody';
      case MoodCategory.massEnergy:
        return '⚡ Mass Beats';
      case MoodCategory.chillLofi:
        return '🌙 Late Night';
      case MoodCategory.deepPathos:
        return '💔 Pathos';
      case MoodCategory.retroGold:
        return '📻 Retro 80s';
      case MoodCategory.upbeatParty:
        return '🎉 Peppy Pop';
    }
  }

  Widget _buildMoodUnderstandingShelf() {
    if (_currentMoodSuggestion == null) return const SizedBox.shrink();
    final suggestion = _currentMoodSuggestion!;

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.psychology_outlined, color: PulseColors.primaryMint, size: 20),
              const SizedBox(width: 6),
              const Text(
                'Mood AI & Exploration',
                style: TextStyle(
                  color: PulseColors.textWhite,
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  letterSpacing: -0.2,
                ),
              ),
              const Spacer(),
              // Random Forest Shuffle action button
              InkWell(
                onTap: _triggerRandomForestShuffle,
                borderRadius: BorderRadius.circular(12),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [Color(0xFF2E7D32), Color(0xFF1B5E20)],
                    ),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: PulseColors.primaryMint.withOpacity(0.5)),
                  ),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.shuffle_rounded, color: Colors.white, size: 14),
                      SizedBox(width: 4),
                      Text(
                        'Forest Shuffle',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),

          // Contextual Mood Card
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: PulseColors.surfaceContainerHigh,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: PulseColors.primaryMint.withOpacity(0.2)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: PulseColors.primaryMint.withOpacity(0.15),
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(Icons.auto_awesome, color: PulseColors.primaryMint, size: 18),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            suggestion.title,
                            style: const TextStyle(
                              color: PulseColors.textWhite,
                              fontWeight: FontWeight.bold,
                              fontSize: 14,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            suggestion.timeReason,
                            style: const TextStyle(
                              color: PulseColors.primaryMint,
                              fontSize: 11,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (_activeMoodFilter != null)
                      TextButton(
                        onPressed: () {
                          setState(() {
                            _activeMoodFilter = null;
                          });
                          _applyFilterAndSort();
                        },
                        child: const Text('Reset', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                      ),
                  ],
                ),
                const SizedBox(height: 10),

                // Horizontal Interactive Mood Chips
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: MoodCategory.values.map((cat) {
                      final isSelected = _activeMoodFilter == cat;
                      final label = _getMoodChipLabel(cat);
                      return Padding(
                        padding: const EdgeInsets.only(right: 6),
                        child: ChoiceChip(
                          label: Text(
                            label,
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                              color: isSelected ? PulseColors.onPrimary : PulseColors.textWhite,
                            ),
                          ),
                          selected: isSelected,
                          selectedColor: PulseColors.primaryMint,
                          backgroundColor: PulseColors.surfaceContainerLowest,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16),
                            side: BorderSide(
                              color: isSelected ? PulseColors.primaryMint : const Color(0x2AFFFFFF),
                            ),
                          ),
                          onSelected: (selected) {
                            setState(() {
                              _activeMoodFilter = selected ? cat : null;
                            });
                            _applyFilterAndSort();
                          },
                        ),
                      );
                    }).toList(),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // Section 2: "Picked For Your Rhythm-DNA" Spotlight Shelf (Horizontal scrolling)
  Widget _buildSpotlightShelf() {
    return SizedBox(
      height: 195,
      child: ListView.separated(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        scrollDirection: Axis.horizontal,
        itemCount: _spotlightSongs.length,
        separatorBuilder: (_, __) => const SizedBox(width: 12),
        itemBuilder: (context, index) {
          final song = _spotlightSongs[index];
          final isSaved = _completedSongIds.contains(song.id) || _tasteProfiler.isSongDownloaded(song);
          final isDownloading = _downloadProgress.containsKey(song.id);

          return GestureDetector(
            key: ValueKey('spotlight_song_${song.id}'),
            onTap: () => _onSongCardTap(song),
            child: Container(
              width: 136,
              decoration: BoxDecoration(
                color: PulseColors.cardSurface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: PulseColors.cardBorder, width: 0.8),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  ClipRRect(
                    borderRadius: const BorderRadius.vertical(top: Radius.circular(12)),
                    child: Stack(
                      children: [
                        CachedBannerImage(
                          key: ValueKey('banner_spotlight_${song.id}'),
                          imageUrl: song.bannerUrl,
                          movie: song.movie,
                          language: song.language,
                          videoId: song.id,
                          width: 136,
                          height: 125,
                          fit: BoxFit.cover,
                        ),
                        Positioned(
                          top: 6,
                          right: 6,
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(
                              color: PulseColors.background.withOpacity(0.85),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: Text(
                              '${song.year}',
                              style: const TextStyle(
                                color: PulseColors.primaryMint,
                                fontSize: 9,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(8, 6, 8, 4),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                song.title,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  color: PulseColors.textWhite,
                                  fontSize: 12,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                            if (isDownloading)
                              const SizedBox(
                                width: 14,
                                height: 14,
                                child: CircularProgressIndicator(strokeWidth: 1.8, color: PulseColors.primaryMint),
                              )
                            else
                              Icon(
                                isSaved ? Icons.check_circle_rounded : Icons.download_rounded,
                                color: PulseColors.primaryMint,
                                size: 15,
                              ),
                          ],
                        ),
                        const SizedBox(height: 2),
                        Text(
                          song.subtitle,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            color: PulseColors.textMuted,
                            fontSize: 10,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  // Category Filter Chips
  Widget _buildFilterChips() {
    final List<String> allFilters = [
      'For You',
      '70s–80s Retro',
      '90s–00s Gold',
      '2010s–20s Hits',
      ..._topComposers,
    ];

    return SizedBox(
      height: 38,
      child: ListView.separated(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        scrollDirection: Axis.horizontal,
        itemCount: allFilters.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (context, index) {
          final filter = allFilters[index];
          final isSelected = _selectedFilter == filter;

          return GestureDetector(
            onTap: () {
              setState(() => _selectedFilter = filter);
              _applyFilterAndSort();
            },
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 180),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
              decoration: BoxDecoration(
                color: isSelected ? PulseColors.primaryMint : PulseColors.cardSurface,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: isSelected ? PulseColors.primaryMint : PulseColors.cardBorder,
                  width: 1,
                ),
              ),
              child: Center(
                child: Text(
                  filter,
                  style: TextStyle(
                    color: isSelected ? PulseColors.onPrimary : PulseColors.textWhite,
                    fontSize: 12,
                    fontWeight: isSelected ? FontWeight.bold : FontWeight.w500,
                  ),
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildViewSwitcherButton() {
    final isGrid = _viewMode == RecommendationViewMode.iconGrid;
    return IconButton(
      icon: Icon(
        isGrid ? Icons.grid_view_rounded : Icons.view_list_rounded,
        color: PulseColors.textWhite,
        size: 20,
      ),
      tooltip: isGrid ? 'Switch to List View' : 'Switch to Square Tile Grid',
      onPressed: () async {
        final nextMode = isGrid ? RecommendationViewMode.compactList : RecommendationViewMode.iconGrid;
        setState(() => _viewMode = nextMode);
        final prefs = await SharedPreferences.getInstance();
        await prefs.setInt('for_you_view_mode', nextMode.index);
      },
    );
  }

  Widget _buildSortMenuButton() {
    return PopupMenuButton<RecommendationSortOption>(
      icon: const Icon(Icons.sort_rounded, color: PulseColors.textWhite, size: 20),
      tooltip: 'Sort Recommendations',
      color: PulseColors.cardSurface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      onSelected: (opt) {
        setState(() => _sortOption = opt);
        _applyFilterAndSort();
      },
      itemBuilder: (ctx) => [
        const PopupMenuItem(
          value: RecommendationSortOption.recommended,
          child: Text('Recommended For You', style: TextStyle(color: PulseColors.textWhite, fontSize: 13)),
        ),
        const PopupMenuItem(
          value: RecommendationSortOption.titleAsc,
          child: Text('Title (A–Z)', style: TextStyle(color: PulseColors.textWhite, fontSize: 13)),
        ),
        const PopupMenuItem(
          value: RecommendationSortOption.titleDesc,
          child: Text('Title (Z–A)', style: TextStyle(color: PulseColors.textWhite, fontSize: 13)),
        ),
        const PopupMenuItem(
          value: RecommendationSortOption.latestFirst,
          child: Text('Latest First', style: TextStyle(color: PulseColors.textWhite, fontSize: 13)),
        ),
        const PopupMenuItem(
          value: RecommendationSortOption.oldestFirst,
          child: Text('Oldest First', style: TextStyle(color: PulseColors.textWhite, fontSize: 13)),
        ),
      ],
    );
  }

  // 1. Persistent Square Tile Grid Card
  Widget _buildGridCard(ScoredTeluguSong item) {
    final song = item.song;
    final isSaved = _completedSongIds.contains(song.id) || _tasteProfiler.isSongDownloaded(song);
    final isDownloading = _downloadProgress.containsKey(song.id);

    return Container(
      key: ValueKey('grid_song_${song.id}'),
      decoration: BoxDecoration(
        color: PulseColors.cardSurface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: PulseColors.cardBorder, width: 1),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: () => _onSongCardTap(song),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: ClipRRect(
                borderRadius: const BorderRadius.vertical(top: Radius.circular(14)),
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    CachedBannerImage(
                      key: ValueKey('banner_grid_${song.id}'),
                      imageUrl: song.bannerUrl,
                      movie: song.movie,
                      language: song.language,
                      videoId: song.id,
                      width: double.infinity,
                      height: double.infinity,
                    ),
                    Positioned(
                      top: 8,
                      right: 8,
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: PulseColors.background.withOpacity(0.85),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          song.year.toString(),
                          style: const TextStyle(color: PulseColors.primaryMint, fontSize: 10, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          song.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: PulseColors.textWhite, fontSize: 13, fontWeight: FontWeight.bold),
                        ),
                      ),
                      if (isDownloading)
                        const SizedBox(
                          width: 14,
                          height: 14,
                          child: CircularProgressIndicator(strokeWidth: 1.8, color: PulseColors.primaryMint),
                        )
                      else
                        Icon(
                          isSaved ? Icons.check_circle_rounded : Icons.download_rounded,
                          color: PulseColors.primaryMint,
                          size: 16,
                        ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    song.subtitle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: PulseColors.textMuted, fontSize: 11),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  // 2. Compact List Card
  Widget _buildCompactListCard(ScoredTeluguSong item) {
    final song = item.song;
    final isSaved = _completedSongIds.contains(song.id) || _tasteProfiler.isSongDownloaded(song);
    final isDownloading = _downloadProgress.containsKey(song.id);

    return Container(
      key: ValueKey('list_song_${song.id}'),
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: PulseColors.cardSurface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: PulseColors.cardBorder, width: 1),
      ),
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
        leading: ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: CachedBannerImage(
            key: ValueKey('banner_compact_${song.id}'),
            imageUrl: song.bannerUrl,
            movie: song.movie,
            language: song.language,
            videoId: song.id,
            width: 48,
            height: 48,
          ),
        ),
        title: Text(
          song.title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(color: PulseColors.textWhite, fontSize: 14, fontWeight: FontWeight.bold),
        ),
        subtitle: Text(
          '${song.subtitle} • ${song.eraBadge}',
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(color: PulseColors.textMuted, fontSize: 11.5),
        ),
        trailing: IconButton(
          icon: isDownloading
              ? const SizedBox(
                  width: 20,
                  height: 20,
                  child: CircularProgressIndicator(strokeWidth: 2, color: PulseColors.primaryMint),
                )
              : Icon(
                  isSaved ? Icons.play_arrow_rounded : Icons.download_rounded,
                  color: PulseColors.primaryMint,
                  size: 24,
                ),
          onPressed: () => _onSongCardTap(song),
        ),
        onTap: () => _onSongCardTap(song),
      ),
    );
  }
}
