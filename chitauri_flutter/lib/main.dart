import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'models/track.dart';
import 'services/storage_service.dart';
import 'services/taste_profiler.dart';
import 'services/telugu_catalog_service.dart';
import 'services/update_checker_service.dart';
import 'services/youtube_service.dart';
import 'theme/pulse_theme.dart';
import 'views/library_view.dart';
import 'views/profile_view.dart';
import 'views/queue_view.dart';
import 'views/telugu_recommendations_view.dart';
import 'views/youtube_webview.dart';
import 'widgets/glassmorphic_update_dialog.dart';
import 'widgets/language_onboarding_dialog.dart';
import 'widgets/mini_player.dart';
import 'widgets/vinyl_player_sheet.dart';
import 'widgets/youtube_login_sheet.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.light,
    systemNavigationBarColor: PulseColors.surfaceContainerLowest,
    systemNavigationBarIconBrightness: Brightness.light,
  ));

  // Initialize storage directory and .nomedia sentinel
  final storage = StorageService.instance;
  await storage.ensureNomedia();
  unawaited(TasteProfiler.instance.initialize());
  unawaited(TeluguCatalogService.instance.initializeCatalog());

  runApp(const ChitauriApp());
}

class ChitauriApp extends StatelessWidget {
  const ChitauriApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Chitauri',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: PulseColors.background,
        primaryColor: PulseColors.primaryMint,
        colorScheme: const ColorScheme.dark(
          primary: PulseColors.primaryMint,
          secondary: PulseColors.primaryMintBright,
          surface: PulseColors.surfaceContainer,
        ),
        fontFamily: 'Roboto',
      ),
      home: const MainScreen(),
    );
  }
}

class MainScreen extends StatefulWidget {
  const MainScreen({super.key});

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  int _currentTabIndex = 0;
  List<Track> _tracks = [];
  final List<DownloadTask> _downloadTasks = [];
  bool _isPlayerExpanded = false;
  WebViewController? _webViewController;
  DateTime? _lastBackPressTime;
  bool _isDownloading = false;
  int _activeQueueRunId = 0;
  int _lastProgressUpdateMs = 0;

  @override
  void initState() {
    super.initState();
    _loadTracks();
    // Run legacy upgrades once in background safely deferred after initial frame render
    Future.delayed(const Duration(seconds: 4), () async {
      try {
        final prefs = await SharedPreferences.getInstance();
        final alreadyUpgraded = prefs.getBool('legacy_track_names_upgraded_v4') ?? false;
        if (!alreadyUpgraded) {
          await YouTubeService.instance.upgradeLegacyTrackNames();
          await prefs.setBool('legacy_track_names_upgraded_v4', true);
          if (mounted) _loadTracks();
        }
      } catch (_) {}

      // Daily non-compulsory update suggestion check
      try {
        final updateInfo = await UpdateCheckerService.instance.checkForUpdate();
        if (updateInfo != null && mounted) {
          await showGlassmorphicUpdateDialog(context, updateInfo);
        }
      } catch (_) {}
    });

    // Check first-launch language onboarding
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      final prefs = await SharedPreferences.getInstance();
      if (!prefs.containsKey('selected_user_languages')) {
        if (mounted) {
          final chosen = await LanguageOnboardingDialog.show(context, isFirstLaunch: true);
          if (chosen != null && mounted) {
            setState(() {});
          }
        }
      }
    });
  }

  Future<void> _loadTracks() async {
    final t = await StorageService.instance.loadTracks();
    if (mounted) {
      setState(() {
        _tracks = t;
      });
    }
  }

  void _deleteTrack(String trackId) async {
    setState(() {
      _tracks.removeWhere((t) => t.id == trackId);
    });
    await StorageService.instance.deleteTrack(trackId);
    final fresh = await StorageService.instance.loadTracks();
    if (mounted) {
      setState(() {
        _tracks = fresh;
      });
    }
  }

  void _deleteTracks(List<String> trackIds) async {
    final idSet = trackIds.toSet();
    setState(() {
      _tracks.removeWhere((t) => idSet.contains(t.id));
    });
    await StorageService.instance.deleteTracks(trackIds);
    final fresh = await StorageService.instance.loadTracks();
    if (mounted) {
      setState(() {
        _tracks = fresh;
      });
    }
  }

  void _startDownload(DownloadTask task) {
    // If this video is already actively downloading or in queue, do not duplicate
    final isAlreadyActive = _downloadTasks.any(
      (d) => d.videoId == task.videoId && (d.status == DownloadStatus.downloading || d.status == DownloadStatus.queued),
    );
    if (isAlreadyActive) return;

    final hasActiveOrQueued = _downloadTasks.any(
      (d) => d.status == DownloadStatus.downloading || d.status == DownloadStatus.queued,
    );

    setState(() {
      _downloadTasks.removeWhere((d) => d.videoId == task.videoId);
      if (!_isDownloading && !hasActiveOrQueued) {
        // Immediate execution for single download!
        task.status = DownloadStatus.downloading;
        task.statusText = '0%';
      } else {
        // Multiple downloads or playlist: queue behind active download in FIFO order
        task.status = DownloadStatus.queued;
        task.statusText = 'In Queue';
      }
      _downloadTasks.add(task);
    });
    _processDownloadQueue();
  }

  void _processDownloadQueue() async {
    if (_isDownloading) return;

    // Find the next task: first check if a task is already marked downloading,
    // otherwise pick the earliest queued task in FIFO order
    DownloadTask? nextTask;
    for (final t in _downloadTasks) {
      if (t.status == DownloadStatus.downloading) {
        nextTask = t;
        break;
      }
    }
    if (nextTask == null) {
      for (final t in _downloadTasks) {
        if (t.status == DownloadStatus.queued) {
          nextTask = t;
          break;
        }
      }
    }

    if (nextTask == null) return;

    // Claim the queue lock synchronously BEFORE any await so rapid taps can never
    // launch two overlapping queue runners or tangle progress callbacks.
    _isDownloading = true;
    final runId = ++_activeQueueRunId;
    final currentTask = nextTask;

    // Ask once if the user wants to sign in to YouTube so downloads use cookies;
    // if skipped, downloads use native NewPipeExtractor + yt-dlp fallback.
    if (mounted) {
      await YouTubeLoginSheet.askAndSignInIfWanted(context);
    }

    // If this task was cancelled while waiting on the dialog, release cleanly and advance.
    if (currentTask.status == DownloadStatus.cancelled || runId != _activeQueueRunId) {
      if (runId == _activeQueueRunId) {
        _isDownloading = false;
        _processDownloadQueue();
      }
      return;
    }

    setState(() {
      currentTask.status = DownloadStatus.downloading;
      if (currentTask.progress == 0.0) {
        currentTask.statusText = '0%';
      }
    });

    try {
      Track downloadedTrack;
      if (currentTask.songItem != null) {
        downloadedTrack = await YouTubeService.instance.downloadTeluguRecommendation(
          currentTask.songItem!,
          onProgress: (p, statusText) {
            if (currentTask.status == DownloadStatus.cancelled || runId != _activeQueueRunId) return;
            currentTask.progress = p;
            currentTask.statusText = statusText;
            final now = DateTime.now().millisecondsSinceEpoch;
            if (mounted && (now - _lastProgressUpdateMs > 300 || p >= 1.0)) {
              _lastProgressUpdateMs = now;
              setState(() {});
            }
          },
        ).timeout(
          const Duration(minutes: 2),
          onTimeout: () => throw TimeoutException('Download exceeded safety timeout (2 minutes)'),
        );
      } else {
        downloadedTrack = await YouTubeService.instance.downloadAudio(
          currentTask.videoId,
          pid: currentTask.pid,
          processId: currentTask.processIdentifier,
          title: currentTask.title,
          channel: currentTask.channel,
          onMetadataResolved: (resolvedTitle, resolvedArtist) {
            if (currentTask.status != DownloadStatus.cancelled && runId == _activeQueueRunId) {
              currentTask.title = resolvedTitle;
              currentTask.channel = resolvedArtist;
              if (mounted) setState(() {});
            }
          },
          onProgress: (p, statusText) {
            if (currentTask.status == DownloadStatus.cancelled || runId != _activeQueueRunId) return;
            currentTask.progress = p;
            currentTask.statusText = statusText;
            final now = DateTime.now().millisecondsSinceEpoch;
            if (mounted && (now - _lastProgressUpdateMs > 300 || p >= 1.0)) {
              _lastProgressUpdateMs = now;
              setState(() {});
            }
          },
        ).timeout(
          const Duration(minutes: 2),
          onTimeout: () => throw TimeoutException('Download exceeded safety timeout (2 minutes)'),
        );
      }

      if (currentTask.status != DownloadStatus.cancelled && runId == _activeQueueRunId) {
        currentTask.title = downloadedTrack.title;
        currentTask.channel = downloadedTrack.artist;
        currentTask.status = DownloadStatus.completed;
        currentTask.statusText = '100%';
        currentTask.progress = 1.0;
        if (mounted) setState(() {});
        await _loadTracks();
      }
    } catch (err) {
      if (currentTask.status != DownloadStatus.cancelled && runId == _activeQueueRunId) {
        currentTask.status = DownloadStatus.failed;
        currentTask.statusText = 'Failed';
        currentTask.errorMessage = err.toString();
        if (mounted) {
          setState(() {});
          final failedTask = currentTask;
          final loggedIn = await YouTubeService.instance.isLoggedInToYouTube();
          if (mounted && !loggedIn) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: const Text('Download failed. Sign in to YouTube to bypass blocks?'),
                behavior: SnackBarBehavior.floating,
                duration: const Duration(seconds: 6),
                action: SnackBarAction(
                  label: 'Sign In',
                  textColor: PulseColors.primaryMint,
                  onPressed: () async {
                    final signedIn = await YouTubeLoginSheet.openLoginWebView(context);
                    if (signedIn && mounted) {
                      _startDownload(failedTask);
                    }
                  },
                ),
              ),
            );
          }
        }
      }
    } finally {
      if (runId == _activeQueueRunId) {
        _isDownloading = false;
        _processDownloadQueue(); // Always advance cleanly to the next queued song
      }
    }
  }

  void _killProcess(int pid) async {
    final idx = _downloadTasks.indexWhere((t) => t.pid == pid);
    if (idx == -1) return;
    final task = _downloadTasks[idx];

    if (task.status == DownloadStatus.downloading) {
      // Invalidate the current run token so the killed task's finally cannot race
      _activeQueueRunId++;
      if (mounted) {
        setState(() {
          task.status = DownloadStatus.cancelled;
          task.statusText = 'Cancelled';
        });
      }
      await YouTubeService.instance.killProcess(task.processIdentifier);
      _isDownloading = false;
      _processDownloadQueue();
    } else if (task.status == DownloadStatus.queued) {
      if (mounted) {
        setState(() {
          task.status = DownloadStatus.cancelled;
          task.statusText = 'Cancelled';
        });
      }
    }
  }

  void _openFullPlayer() {
    setState(() {
      _isPlayerExpanded = true;
    });
  }

  void _closeFullPlayer() {
    setState(() {
      _isPlayerExpanded = false;
    });
  }

  void _handleBackPress() async {
    if (_isPlayerExpanded) {
      _closeFullPlayer();
      return;
    }

    if (_currentTabIndex == 1 && _webViewController != null) {
      final canGoBack = await _webViewController!.canGoBack();
      if (canGoBack) {
        await _webViewController!.goBack();
        return;
      }
    }

    if (_currentTabIndex != 0) {
      setState(() {
        _currentTabIndex = 0;
      });
      return;
    }

    final now = DateTime.now();
    if (_lastBackPressTime == null || now.difference(_lastBackPressTime!) > const Duration(seconds: 2)) {
      _lastBackPressTime = now;
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Press back again to exit Chitauri'),
          duration: Duration(seconds: 2),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }

    SystemNavigator.pop();
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) {
        if (didPop) return;
        _handleBackPress();
      },
      child: _buildScaffold(),
    );
  }

  Widget _buildScaffold() {
    if (_isPlayerExpanded) {
      return Scaffold(
        body: VinylPlayerSheet(onMinimize: _closeFullPlayer),
      );
    }

    final pages = [
      // Tab 0 (Default Boot): Recommended For You (Telugu & English)
      TeluguRecommendationsView(
        onSwitchToLibrary: () {
          setState(() {
            _currentTabIndex = 2; // Switch to Library
          });
          _loadTracks();
        },
        onStartDownload: _startDownload,
      ),
      // Tab 1: Integrated YouTube Web & Audio Grab
      YouTubeWebViewPage(
        onStartDownload: _startDownload,
        onControllerReady: (c) => _webViewController = c,
      ),
      // Tab 2: Offline Library & Playlists
      LibraryView(
        tracks: _tracks,
        onRefresh: _loadTracks,
        onDelete: _deleteTrack,
        onBatchDelete: _deleteTracks,
      ),
      // Tab 3: Download Queue
      QueueView(
        tasks: _downloadTasks,
        onClearCompleted: () {
          setState(() {
            _downloadTasks.removeWhere((t) => t.status == DownloadStatus.completed);
          });
        },
        onKillProcess: _killProcess,
      ),
      // Tab 4: User Profile & Preferences
      ProfileView(tracks: _tracks),
    ];

    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            // Constant Global Header: Always Strictly "Chitauri" with Official Brand Logo
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              decoration: const BoxDecoration(
                color: PulseColors.surface,
                border: Border(bottom: BorderSide(color: Color(0x1AFFFFFF), width: 1)),
              ),
              child: Row(
                children: [
                  Container(
                    width: 34,
                    height: 34,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(8),
                      boxShadow: [
                        BoxShadow(
                          color: PulseColors.primaryMint.withOpacity(0.35),
                          blurRadius: 10,
                        ),
                      ],
                    ),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(8),
                      child: Image.asset('assets/logo.png', width: 34, height: 34, fit: BoxFit.cover),
                    ),
                  ),
                  const SizedBox(width: 10),
                  const Text(
                    'Chitauri',
                    style: TextStyle(
                      color: PulseColors.textWhite,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      letterSpacing: -0.3,
                    ),
                  ),
                  const Spacer(),
                  // 🌐 Manage Languages button
                  GestureDetector(
                    onTap: () async {
                      final chosen = await LanguageOnboardingDialog.show(context);
                      if (chosen != null && mounted) {
                        setState(() {});
                      }
                    },
                    child: Container(
                      margin: const EdgeInsets.only(right: 10),
                      width: 32,
                      height: 32,
                      decoration: BoxDecoration(
                        color: PulseColors.surfaceContainerHigh,
                        shape: BoxShape.circle,
                        border: Border.all(color: PulseColors.primaryMint.withOpacity(0.4)),
                      ),
                      child: const Icon(
                        Icons.language,
                        color: PulseColors.primaryMint,
                        size: 18,
                      ),
                    ),
                  ),
                  GestureDetector(
                    onTap: () {
                      setState(() {
                        _currentTabIndex = 4; // Switch to Profile tab
                      });
                    },
                    child: Container(
                      width: 32,
                      height: 32,
                      decoration: BoxDecoration(
                        color: _currentTabIndex == 4 ? PulseColors.primaryMint : PulseColors.surfaceContainerHigh,
                        shape: BoxShape.circle,
                        border: Border.all(color: PulseColors.primaryMint.withOpacity(0.4)),
                      ),
                      child: Icon(
                        Icons.person,
                        color: _currentTabIndex == 4 ? PulseColors.onPrimary : PulseColors.primaryMint,
                        size: 18,
                      ),
                    ),
                  ),
                ],
              ),
            ),

            // Current Active Screen
            Expanded(
              child: IndexedStack(
                index: _currentTabIndex,
                children: pages,
              ),
            ),

            // Docked Mini Player
            MiniPlayerWidget(onExpand: _openFullPlayer),
          ],
        ),
      ),
      bottomNavigationBar: Container(
        decoration: const BoxDecoration(
          color: PulseColors.surfaceContainerLowest,
          border: Border(top: BorderSide(color: Color(0x1AFFFFFF), width: 1)),
        ),
        child: BottomNavigationBar(
          currentIndex: _currentTabIndex,
          onTap: (idx) {
            setState(() {
              _currentTabIndex = idx;
            });
            if (idx == 2) {
              _loadTracks();
            }
          },
          backgroundColor: Colors.transparent,
          elevation: 0,
          type: BottomNavigationBarType.fixed,
          selectedItemColor: PulseColors.primaryMint,
          unselectedItemColor: PulseColors.textMuted,
          selectedFontSize: 11,
          unselectedFontSize: 10,
          selectedLabelStyle: const TextStyle(fontWeight: FontWeight.bold),
          items: [
            const BottomNavigationBarItem(
              icon: Icon(Icons.auto_awesome),
              activeIcon: Icon(Icons.auto_awesome, color: PulseColors.primaryMint),
              label: 'For You',
            ),
            const BottomNavigationBarItem(
              icon: Icon(Icons.public),
              activeIcon: Icon(Icons.public, color: PulseColors.primaryMint),
              label: 'Grab',
            ),
            const BottomNavigationBarItem(
              icon: Icon(Icons.library_music),
              activeIcon: Icon(Icons.library_music, color: PulseColors.primaryMint),
              label: 'Library',
            ),
            BottomNavigationBarItem(
              icon: Badge(
                isLabelVisible: _downloadTasks.any((t) => t.status == DownloadStatus.downloading || t.status == DownloadStatus.queued),
                backgroundColor: PulseColors.primaryMint,
                child: const Icon(Icons.download),
              ),
              activeIcon: const Icon(Icons.download, color: PulseColors.primaryMint),
              label: 'Queue',
            ),
            const BottomNavigationBarItem(
              icon: Icon(Icons.person_outline),
              activeIcon: Icon(Icons.person, color: PulseColors.primaryMint),
              label: 'Profile',
            ),
          ],
        ),
      ),
    );
  }
}
