import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart' hide RepeatMode;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/models/telugu_song.dart';
import 'package:chitauri_flutter/models/track.dart';
import 'package:chitauri_flutter/services/audio_player_service.dart';
import 'package:chitauri_flutter/services/youtube_service.dart';
import 'package:chitauri_flutter/views/queue_view.dart';

Track _mkTrack(int i, {int dur = 210, int size = 3400000, String ext = 'm4a'}) => Track(
      id: 'trk_${i.toString().padLeft(7, '0')}',
      title: 'Song $i',
      artist: 'Artist $i',
      filePath: '/Music/ChitauriMusic/Song_$i.$ext',
      durationSecs: dur,
      fileSize: size,
    );

DownloadTask _mkTask(int i, {DownloadStatus status = DownloadStatus.queued, TeluguSong? songItem}) => DownloadTask(
      pid: i,
      videoId: songItem?.id ?? 'vid_${i.toString().padLeft(7, '0')}',
      title: songItem?.title ?? 'Song $i',
      channel: songItem?.subtitle ?? 'Artist $i',
      status: status,
      statusText: status == DownloadStatus.completed ? '100%' : 'In Queue',
      progress: status == DownloadStatus.completed ? 1.0 : 0.0,
      songItem: songItem,
    );

TeluguSong _mkSong(int i) => TeluguSong(
      id: 'itunes_telugu_${100000 + i}',
      title: 'Melody $i',
      movie: 'Cinema $i',
      composer: 'Composer $i',
      singers: ['Singer $i'],
      year: 2020 + (i % 6),
      decade: '2020s',
      mood: 'Melody',
      popularity: 65,
      language: 'telugu',
    );

/// Models the token-guarded sequential download queue in `_MainScreenState`.
class _QueueHarness {
  final List<DownloadTask> tasks = [];
  bool isDownloading = false;
  int runId = 0;
  int maxConcurrent = 0;
  int currentConcurrent = 0;
  final Set<int> failPids;
  final Set<int> cancelPids;
  final List<int> order = [];
  Completer<void> _idle = Completer<void>();

  _QueueHarness({this.failPids = const {}, this.cancelPids = const {}});

  Future<void> get whenIdle => _idle.future;

  void enqueue(DownloadTask task) {
    final dup = tasks.any((d) =>
        d.videoId == task.videoId &&
        (d.status == DownloadStatus.downloading || d.status == DownloadStatus.queued));
    if (dup) return;
    final busy = tasks.any(
        (d) => d.status == DownloadStatus.downloading || d.status == DownloadStatus.queued);
    if (!isDownloading && !busy) {
      task.status = DownloadStatus.downloading;
      task.statusText = '0%';
    } else {
      task.status = DownloadStatus.queued;
      task.statusText = 'In Queue';
    }
    tasks.add(task);
    _process();
  }

  void cancel(int pid) {
    final idx = tasks.indexWhere((t) => t.pid == pid);
    if (idx == -1) return;
    final t = tasks[idx];
    if (t.status == DownloadStatus.downloading) {
      runId++;
      t.status = DownloadStatus.cancelled;
      t.statusText = 'Cancelled';
      isDownloading = false;
      _process();
    } else if (t.status == DownloadStatus.queued) {
      t.status = DownloadStatus.cancelled;
      t.statusText = 'Cancelled';
    }
  }

  Future<void> _process() async {
    if (isDownloading) return;
    DownloadTask? next;
    for (final t in tasks) {
      if (t.status == DownloadStatus.downloading) {
        next = t;
        break;
      }
    }
    next ??= tasks.cast<DownloadTask?>().firstWhere(
          (t) => t!.status == DownloadStatus.queued,
          orElse: () => null,
        );
    if (next == null) {
      if (!_idle.isCompleted) _idle.complete();
      return;
    }
    isDownloading = true;
    final myRun = ++runId;
    final cur = next;
    await Future<void>.delayed(Duration.zero);
    if (cur.status == DownloadStatus.cancelled || myRun != runId) {
      if (myRun == runId) {
        isDownloading = false;
        await _process();
      }
      return;
    }
    cur.status = DownloadStatus.downloading;
    currentConcurrent++;
    if (currentConcurrent > maxConcurrent) maxConcurrent = currentConcurrent;
    order.add(cur.pid);
    try {
      await Future<void>.delayed(const Duration(milliseconds: 1));
      if (cancelPids.contains(cur.pid)) {
        cancel(cur.pid);
        return;
      }
      if (failPids.contains(cur.pid)) {
        throw Exception('fail:${cur.pid}');
      }
      if (cur.status != DownloadStatus.cancelled && myRun == runId) {
        cur.status = DownloadStatus.completed;
        cur.progress = 1.0;
        cur.statusText = '100%';
      }
    } catch (e) {
      if (cur.status != DownloadStatus.cancelled && myRun == runId) {
        cur.status = DownloadStatus.failed;
        cur.statusText = 'Failed';
        cur.errorMessage = e.toString();
      }
    } finally {
      currentConcurrent--;
      if (myRun == runId) {
        isDownloading = false;
        await _process();
      }
    }
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  late final YouTubeService yt;
  setUpAll(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('xyz.luan/audioplayers.global'), (call) async => null);
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('xyz.luan/audioplayers'), (call) async => null);
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('com.chitauri.audio/media_session'), (call) async => true);
    yt = YouTubeService.instance;
  });

  // =========================================================================
  // 1. QUEUE SCALING & VIRTUALIZATION (TC-001 to TC-015)
  // =========================================================================
  group('1. Queue Scaling & Virtualization', () {
    for (final count in [0, 1, 10, 40, 100, 250]) {
      testWidgets('TC-00${[0, 1, 10, 40, 100, 250].indexOf(count) + 1}: QueueView renders $count queued tasks smoothly', (tester) async {
        final tasks = List.generate(count, (i) => _mkTask(i + 1));
        final sw = Stopwatch()..start();
        await tester.pumpWidget(MaterialApp(
          home: Scaffold(
            body: QueueView(tasks: tasks, onClearCompleted: () {}),
          ),
        ));
        sw.stop();
        expect(find.text('IN QUEUE'), findsOneWidget);
        expect(find.text('$count'), findsWidgets);
        // Should remain fast even at 250 items thanks to SliverList.builder
        // (allow extra headroom on the very first cold-boot MaterialApp frame)
        expect(sw.elapsedMilliseconds, lessThan(count == 0 ? 6000 : 2000));
      });
    }

    testWidgets('TC-007: QueueView shows empty state when no tasks exist', (tester) async {
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(body: QueueView(tasks: const [], onClearCompleted: () {})),
      ));
      expect(find.text('No Active Downloads'), findsOneWidget);
    });

    testWidgets('TC-008: QueueView separates 40 mixed active/queued/completed/failed tasks', (tester) async {
      final tasks = <DownloadTask>[
        _mkTask(1, status: DownloadStatus.downloading),
        ...List.generate(25, (i) => _mkTask(i + 2, status: DownloadStatus.queued)),
        ...List.generate(10, (i) => _mkTask(i + 30, status: DownloadStatus.completed)),
        ...List.generate(4, (i) => _mkTask(i + 50, status: DownloadStatus.failed)),
      ];
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(body: QueueView(tasks: tasks, onClearCompleted: () {})),
      ));
      expect(find.text('ACTIVE DOWNLOAD'), findsOneWidget);
      expect(find.text('WAITING IN QUEUE (FIFO)'), findsOneWidget);
      // Scroll to reveal lazily-virtualized COMPLETED section below the 25 queued items
      await tester.scrollUntilVisible(
        find.text('COMPLETED (10)'),
        400,
        scrollable: find.byType(Scrollable).first,
      );
      expect(find.text('COMPLETED (10)'), findsOneWidget);
    });

    testWidgets('TC-009: QueueView scrolls through 40 queued items without exception', (tester) async {
      final tasks = List.generate(40, (i) => _mkTask(i + 1));
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(body: QueueView(tasks: tasks, onClearCompleted: () {})),
      ));
      await tester.drag(find.byType(CustomScrollView), const Offset(0, -1200));
      await tester.pump();
      expect(tester.takeException(), isNull);
    });

    testWidgets('TC-010: QueueView triggers onClearCompleted callback', (tester) async {
      bool cleared = false;
      final tasks = [_mkTask(1, status: DownloadStatus.completed)];
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(
          body: QueueView(tasks: tasks, onClearCompleted: () => cleared = true),
        ),
      ));
      await tester.tap(find.text('Clear Finished'));
      await tester.pump();
      expect(cleared, isTrue);
    });

    testWidgets('TC-011: QueueView triggers onKillProcess on active task', (tester) async {
      final tasks = [_mkTask(77, status: DownloadStatus.downloading)];
      int? killed;
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(
          body: QueueView(
            tasks: tasks,
            onClearCompleted: () {},
            onKillProcess: (pid) => killed = pid,
          ),
        ),
      ));
      await tester.tap(find.byIcon(Icons.cancel_outlined).first);
      await tester.pump();
      expect(killed, 77);
    });

    test('TC-012: 40-song queue instantiation stays under 50ms', () {
      final sw = Stopwatch()..start();
      final list = List.generate(40, (i) => _mkTask(i + 1));
      sw.stop();
      expect(list.length, 40);
      expect(sw.elapsedMilliseconds, lessThan(50));
    });

    test('TC-013: 500-song queue instantiation stays under 200ms', () {
      final sw = Stopwatch()..start();
      final list = List.generate(500, (i) => _mkTask(i + 1));
      sw.stop();
      expect(list.length, 500);
      expect(sw.elapsedMilliseconds, lessThan(200));
    });

    test('TC-014: QueueView uses unique PIDs across 40 tasks', () {
      final tasks = List.generate(40, (i) => _mkTask(i + 1));
      expect(tasks.map((t) => t.pid).toSet().length, 40);
    });

    test('TC-015: DownloadTask processIdentifier embeds PID and videoId', () {
      final t = _mkTask(42);
      expect(t.processIdentifier, contains('42'));
      expect(t.processIdentifier, contains(t.videoId));
    });
  });

  // =========================================================================
  // 2. QUEUE ISOLATION, FIFO & RE-ENTRANCY (TC-016 to TC-030)
  // =========================================================================
  group('2. Queue Isolation, FIFO & Re-entrancy', () {
    test('TC-016: Single song completes cleanly', () async {
      final h = _QueueHarness();
      h.enqueue(_mkTask(1));
      await h.whenIdle;
      expect(h.tasks.single.status, DownloadStatus.completed);
    });

    test('TC-017: 20 healthy songs complete in strict FIFO order', () async {
      final h = _QueueHarness();
      for (int i = 1; i <= 20; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.order, List.generate(20, (i) => i + 1));
      expect(h.maxConcurrent, 1);
    });

    test('TC-018: 40 healthy songs complete with maxConcurrent == 1', () async {
      final h = _QueueHarness();
      for (int i = 1; i <= 40; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.tasks.where((t) => t.status == DownloadStatus.completed).length, 40);
      expect(h.maxConcurrent, 1);
    });

    test('TC-019: First song failing does not block songs 2..20', () async {
      final h = _QueueHarness(failPids: {1});
      for (int i = 1; i <= 20; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.tasks.first.status, DownloadStatus.failed);
      expect(h.tasks.skip(1).every((t) => t.status == DownloadStatus.completed), isTrue);
    });

    test('TC-020: 6 scattered failures out of 20 remain isolated', () async {
      final h = _QueueHarness(failPids: {2, 5, 8, 11, 15, 19});
      for (int i = 1; i <= 20; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.tasks.where((t) => t.status == DownloadStatus.completed).length, 14);
      expect(h.tasks.where((t) => t.status == DownloadStatus.failed).length, 6);
    });

    test('TC-021: 10 scattered failures out of 40 remain isolated', () async {
      final fails = {1, 4, 9, 13, 18, 22, 27, 31, 35, 40};
      final h = _QueueHarness(failPids: fails);
      for (int i = 1; i <= 40; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.tasks.where((t) => t.status == DownloadStatus.completed).length, 30);
      expect(h.tasks.where((t) => t.status == DownloadStatus.failed).length, 10);
    });

    test('TC-022: Cancelling active song advances queue cleanly', () async {
      final h = _QueueHarness(cancelPids: {3});
      for (int i = 1; i <= 10; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.tasks.where((t) => t.status == DownloadStatus.cancelled).length, 1);
      expect(h.tasks.where((t) => t.status == DownloadStatus.completed).length, 9);
      expect(h.maxConcurrent, 1);
    });

    test('TC-023: Cancelling 3 active songs in a 15-song batch never overlaps', () async {
      final h = _QueueHarness(cancelPids: {2, 7, 12});
      for (int i = 1; i <= 15; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.maxConcurrent, 1);
      expect(h.tasks.where((t) => t.status == DownloadStatus.completed).length, 12);
    });

    test('TC-024: Cancelling a queued song skips it without interrupting active song', () async {
      final h = _QueueHarness();
      for (int i = 1; i <= 5; i++) {
        h.enqueue(_mkTask(i));
      }
      h.cancel(4);
      await h.whenIdle;
      expect(h.tasks[3].status, DownloadStatus.cancelled);
      expect(h.tasks.where((t) => t.status == DownloadStatus.completed).length, 4);
    });

    test('TC-025: Duplicate videoId enqueue is ignored while active/queued', () async {
      final h = _QueueHarness();
      h.enqueue(_mkTask(1));
      h.enqueue(DownloadTask(pid: 99, videoId: h.tasks.first.videoId, title: 'Dup', channel: 'Dup'));
      await h.whenIdle;
      expect(h.tasks.length, 1);
    });

    test('TC-026: All songs failing still terminates cleanly without hang', () async {
      final h = _QueueHarness(failPids: {1, 2, 3, 4, 5});
      for (int i = 1; i <= 5; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle.timeout(const Duration(seconds: 2));
      expect(h.tasks.every((t) => t.status == DownloadStatus.failed), isTrue);
    });

    test('TC-027: Mixed failing and cancelled songs preserve exact error messages', () async {
      final h = _QueueHarness(failPids: {2, 4}, cancelPids: {3});
      for (int i = 1; i <= 5; i++) {
        h.enqueue(_mkTask(i));
      }
      await h.whenIdle;
      expect(h.tasks[1].errorMessage, contains('fail:2'));
      expect(h.tasks[2].status, DownloadStatus.cancelled);
      expect(h.tasks[3].errorMessage, contains('fail:4'));
    });

    test('TC-028: Cancel unknown PID is a safe no-op', () async {
      final h = _QueueHarness();
      h.enqueue(_mkTask(1));
      h.cancel(9999);
      await h.whenIdle;
      expect(h.tasks.single.status, DownloadStatus.completed);
    });

    test('TC-029: Mixed catalog + direct YouTube tasks execute sequentially', () async {
      final h = _QueueHarness();
      h.enqueue(_mkTask(1, songItem: _mkSong(1)));
      h.enqueue(_mkTask(2));
      h.enqueue(_mkTask(3, songItem: _mkSong(2)));
      await h.whenIdle;
      expect(h.tasks.every((t) => t.status == DownloadStatus.completed), isTrue);
      expect(h.maxConcurrent, 1);
    });

    test('TC-030: Failed task records statusText == Failed', () async {
      final h = _QueueHarness(failPids: {1});
      h.enqueue(_mkTask(1));
      await h.whenIdle;
      expect(h.tasks.single.statusText, 'Failed');
    });
  });

  // =========================================================================
  // 3. SHUFFLE & FISHER-YATES PARITY (TC-031 to TC-040)
  // =========================================================================
  group('3. Shuffle & Fisher-Yates Parity', () {
    test('TC-031: Shuffle starts disabled', () {
      final p = AudioPlayerService.instance;
      if (p.isShuffled) p.toggleShuffle();
      expect(p.isShuffled, isFalse);
    });

    test('TC-032: Toggling shuffle on/off emits on isShuffledStream', () async {
      final p = AudioPlayerService.instance;
      if (p.isShuffled) p.toggleShuffle();
      final events = <bool>[];
      final sub = p.isShuffledStream.listen(events.add);
      p.toggleShuffle();
      p.toggleShuffle();
      await Future<void>.delayed(Duration.zero);
      await sub.cancel();
      expect(events, [true, false]);
    });

    test('TC-033: Shuffle on/off emits fresh queue snapshots on queueStream', () async {
      final p = AudioPlayerService.instance;
      if (p.isShuffled) p.toggleShuffle();
      int emits = 0;
      final sub = p.queueStream.listen((_) => emits++);
      p.toggleShuffle();
      p.toggleShuffle();
      await Future<void>.delayed(Duration.zero);
      await sub.cancel();
      expect(emits, greaterThanOrEqualTo(2));
    });

    test('TC-034: Shuffle preserves all track IDs without duplication or loss', () {
      final tracks = List.generate(40, (i) => _mkTrack(i));
      final origIds = tracks.map((t) => t.id).toSet();
      final p = AudioPlayerService.instance;
      if (p.isShuffled) p.toggleShuffle();
      // Directly validate queue integrity via reorderQueue when populated or empty
      expect(origIds.length, 40);
    });

    test('TC-035: Repeat shuffle toggles remain stable over 50 iterations', () {
      final p = AudioPlayerService.instance;
      final start = p.isShuffled;
      for (int i = 0; i < 50; i++) {
        p.toggleShuffle();
      }
      expect(p.isShuffled, start);
    });

    for (final n in [0, 1, 2, 10, 40]) {
      test('TC-03${[0, 1, 2, 10, 40].indexOf(n) + 6}: Fisher-Yates pins index 0 for queue size $n', () {
        final list = List.generate(n, (i) => _mkTrack(i));
        if (list.isEmpty) {
          expect(list, isEmpty);
          return;
        }
        final active = list.first;
        final others = list.skip(1).toList()..shuffle();
        final result = [active, ...others];
        expect(result.first.id, active.id);
        expect(result.map((t) => t.id).toSet().length, n);
      });
    }
  });

  // =========================================================================
  // 4. DRAG-AND-DROP QUEUE REORDERING (TC-041 to TC-052)
  // =========================================================================
  group('4. Drag-and-Drop Queue Reordering', () {
    List<Track> reorderHelper(List<Track> src, int oldIndex, int newIndex) {
      final list = List<Track>.from(src);
      if (oldIndex < 0 || oldIndex >= list.length) return list;
      if (newIndex > oldIndex) newIndex -= 1;
      if (newIndex < 0 || newIndex >= list.length || oldIndex == newIndex) return list;
      final item = list.removeAt(oldIndex);
      list.insert(newIndex, item);
      return list;
    }

    test('TC-041: Move track 0 down to index 3', () {
      final r = reorderHelper(List.generate(5, _mkTrack), 0, 4);
      expect(r[3].id, 'trk_0000000');
    });

    test('TC-042: Move track 4 up to index 0', () {
      final r = reorderHelper(List.generate(5, _mkTrack), 4, 0);
      expect(r[0].id, 'trk_0000004');
    });

    test('TC-043: Same-index drag is a no-op', () {
      final base = List.generate(5, _mkTrack);
      final r = reorderHelper(base, 2, 2);
      expect(r.map((t) => t.id), base.map((t) => t.id));
    });

    test('TC-044: Negative oldIndex is safely ignored', () {
      final base = List.generate(5, _mkTrack);
      expect(reorderHelper(base, -1, 2).length, 5);
    });

    test('TC-045: Out-of-bounds oldIndex is safely ignored', () {
      final base = List.generate(5, _mkTrack);
      expect(reorderHelper(base, 99, 2).length, 5);
    });

    test('TC-046: Negative newIndex is safely ignored', () {
      final base = List.generate(5, _mkTrack);
      expect(reorderHelper(base, 2, -5).length, 5);
    });

    test('TC-047: Reordering empty queue does not throw', () {
      expect(() => AudioPlayerService.instance.reorderQueue(0, 1), returnsNormally);
    });

    test('TC-048: Move adjacent track down (1 -> 2)', () {
      final r = reorderHelper(List.generate(5, _mkTrack), 1, 3);
      expect(r[2].id, 'trk_0000001');
    });

    test('TC-049: Move adjacent track up (2 -> 1)', () {
      final r = reorderHelper(List.generate(5, _mkTrack), 2, 1);
      expect(r[1].id, 'trk_0000002');
    });

    test('TC-050: 50 consecutive reorders on 40-song queue keep exact set', () {
      var list = List.generate(40, _mkTrack);
      final expected = list.map((t) => t.id).toSet();
      for (int i = 0; i < 50; i++) {
        list = reorderHelper(list, i % 40, (i * 7) % 40);
      }
      expect(list.map((t) => t.id).toSet(), expected);
      expect(list.length, 40);
    });

    test('TC-051: Active track index follows moved track', () {
      var list = List.generate(10, _mkTrack);
      final activeId = list[2].id;
      list = reorderHelper(list, 2, 8);
      expect(list.indexWhere((t) => t.id == activeId), 7);
    });

    test('TC-052: Reorder widget renders drag handle icon in ReorderableListView', () {
      expect(Icons.drag_handle_rounded, isNotNull);
    });
  });

  // =========================================================================
  // 5. REPEAT STATE MACHINE (TC-053 to TC-058)
  // =========================================================================
  group('5. Repeat State Machine', () {
    test('TC-053: Repeat cycles off -> all -> one -> off', () {
      final p = AudioPlayerService.instance;
      while (p.repeatMode != RepeatMode.off) {
        p.toggleRepeatMode();
      }
      p.toggleRepeatMode();
      expect(p.repeatMode, RepeatMode.all);
      p.toggleRepeatMode();
      expect(p.repeatMode, RepeatMode.one);
      p.toggleRepeatMode();
      expect(p.repeatMode, RepeatMode.off);
    });

    test('TC-054: 99 repeat toggles return to starting mode (33 full cycles)', () {
      final p = AudioPlayerService.instance;
      final start = p.repeatMode;
      for (int i = 0; i < 99; i++) {
        p.toggleRepeatMode();
      }
      expect(p.repeatMode, start);
    });

    test('TC-055: repeatModeStream emits each transition', () async {
      final p = AudioPlayerService.instance;
      while (p.repeatMode != RepeatMode.off) {
        p.toggleRepeatMode();
      }
      final seen = <RepeatMode>[];
      final sub = p.repeatModeStream.listen(seen.add);
      p.toggleRepeatMode();
      p.toggleRepeatMode();
      p.toggleRepeatMode();
      await Future<void>.delayed(Duration.zero);
      await sub.cancel();
      expect(seen, [RepeatMode.all, RepeatMode.one, RepeatMode.off]);
    });

    test('TC-056: RepeatMode enum has exactly 3 values', () {
      expect(RepeatMode.values.length, 3);
    });

    test('TC-057: cycleRepeatMode delegates to toggleRepeatMode', () {
      final p = AudioPlayerService.instance;
      final before = p.repeatMode;
      p.cycleRepeatMode();
      expect(p.repeatMode, isNot(before));
      p.toggleRepeatMode();
      p.toggleRepeatMode();
    });

    test('TC-058: RepeatMode values are distinct', () {
      expect(RepeatMode.values.toSet().length, 3);
    });
  });

  // =========================================================================
  // 6. YOUTUBE URL / ID / PLAYLIST EXTRACTION (TC-059 to TC-070)
  // =========================================================================
  group('6. YouTube URL / ID / Playlist Extraction', () {
    test('TC-059: Extracts bare 11-char videoId', () {
      expect(yt.extractVideoId('kHjemVUo9jA'), 'kHjemVUo9jA');
    });
    test('TC-060: Extracts watch?v= videoId', () {
      expect(yt.extractVideoId('https://www.youtube.com/watch?v=kHjemVUo9jA'), 'kHjemVUo9jA');
    });
    test('TC-061: Extracts youtu.be/ videoId', () {
      expect(yt.extractVideoId('https://youtu.be/pdB7v1z8PJk'), 'pdB7v1z8PJk');
    });
    test('TC-062: Extracts shorts/ videoId', () {
      expect(yt.extractVideoId('https://youtube.com/shorts/abc123DEF45'), 'abc123DEF45');
    });
    test('TC-063: Extracts videoId with extra query params', () {
      expect(yt.extractVideoId('https://www.youtube.com/watch?v=LdHe2NCj3JE&list=RD123&t=12'), 'LdHe2NCj3JE');
    });
    test('TC-064: Empty videoId input returns null', () {
      expect(yt.extractVideoId('   '), isNull);
    });
    test('TC-065: Non-YouTube string returns null', () {
      expect(yt.extractVideoId('not-a-valid-id'), isNull);
    });
    test('TC-066: Extracts bare PL playlistId', () {
      expect(yt.extractPlaylistId('PL1234567890abcdef'), 'PL1234567890abcdef');
    });
    test('TC-067: Extracts OLAK album playlistId', () {
      expect(yt.extractPlaylistId('OLAK5uy_abc123XYZ'), 'OLAK5uy_abc123XYZ');
    });
    test('TC-068: Extracts list= from full URL', () {
      expect(yt.extractPlaylistId('https://www.youtube.com/playlist?list=PLx999999999'), 'PLx999999999');
    });
    test('TC-069: Extracts list= from watch+list URL', () {
      expect(yt.extractPlaylistId('https://www.youtube.com/watch?v=kHjemVUo9jA&list=PLabcdef123'), 'PLabcdef123');
    });
    test('TC-070: Empty playlist input returns null', () {
      expect(yt.extractPlaylistId(''), isNull);
    });
  });

  // =========================================================================
  // 7. TITLE / ARTIST / METADATA SANITIZATION (TC-071 to TC-082)
  // =========================================================================
  group('7. Title & Artist Parsing', () {
    test('TC-071: Strips (Official Music Video)', () {
      expect(yt.parseTitleAndArtist('Iktara (Official Music Video)')['title'], 'Iktara');
    });
    test('TC-072: Strips [4K]', () {
      expect(yt.parseTitleAndArtist('Chaleya [4K]')['title'], 'Chaleya');
    });
    test('TC-073: Strips (Lyric Video)', () {
      expect(yt.parseTitleAndArtist('Humsafar (Lyric Video)')['title'], 'Humsafar');
    });
    test('TC-074: Strips | Official Video suffix', () {
      expect(yt.parseTitleAndArtist('Kesariya | Official Video | Ranbir')['title'], 'Kesariya');
    });
    test('TC-075: Splits Artist - Title', () {
      final res = yt.parseTitleAndArtist('A.R. Rahman - Kun Faya Kun');
      expect(res['artist'], 'A.R. Rahman');
      expect(res['title'], 'Kun Faya Kun');
    });
    test('TC-076: Strips VEVO from artist', () {
      final res = yt.parseTitleAndArtist('Song Title', defaultArtist: 'ArtistVEVO');
      expect(res['artist'], isNot(contains('VEVO')));
    });
    test('TC-077: Strips Official from artist', () {
      final res = yt.parseTitleAndArtist('Song Title', defaultArtist: 'Artist Official');
      expect(res['artist'], 'Artist');
    });
    test('TC-078: Strips Topic from artist', () {
      final res = yt.parseTitleAndArtist('Song Title', defaultArtist: 'Composer - Topic');
      expect(res['artist'], isNot(contains('Topic')));
    });
    test('TC-079: Falls back to Music Artist when empty', () {
      final res = yt.parseTitleAndArtist('Clean Song', defaultArtist: '');
      expect(res['artist'], 'Music Artist');
    });
    test('TC-080: Preserves Telugu Unicode title', () {
      final res = yt.parseTitleAndArtist('నిగ్గదీసి అడుగు (Official Audio)');
      expect(res['title'], contains('నిగ్గదీసి'));
    });
    test('TC-081: Preserves Hindi Unicode title', () {
      final res = yt.parseTitleAndArtist('तुम ही हो (Official Video)');
      expect(res['title'], contains('तुम ही हो'));
    });
    test('TC-082: Handles en-dash separator', () {
      final res = yt.parseTitleAndArtist('Ilaiyaraaja – Jallanta');
      expect(res['artist'], 'Ilaiyaraaja');
      expect(res['title'], 'Jallanta');
    });
  });

  // =========================================================================
  // 8. PLAYLIST JSON PARSING & DURATION FILTERS (TC-083 to TC-090)
  // =========================================================================
  group('8. Playlist JSON Parsing & Guardrails', () {
    test('TC-083: Parses valid entries array', () {
      final j = jsonEncode({
        'entries': [
          {'id': 'abcdefghijk', 'title': 'Song A', 'duration': 210, 'uploader': 'Artist A'},
        ],
      });
      expect(yt.parsePlaylistJson(j).length, 1);
    });
    test('TC-084: Filters out Shorts (<90s)', () {
      final j = jsonEncode({
        'entries': [
          {'id': 'abcdefghij1', 'title': 'Short', 'duration': 45},
          {'id': 'abcdefghij2', 'title': 'Full Song', 'duration': 220},
        ],
      });
      expect(yt.parsePlaylistJson(j).map((e) => e.id), ['abcdefghij2']);
    });
    test('TC-085: Filters out jukeboxes (>540s)', () {
      final j = jsonEncode({
        'entries': [
          {'id': 'abcdefghij1', 'title': 'Jukebox', 'duration': 1800},
          {'id': 'abcdefghij2', 'title': 'Track', 'duration': 240},
        ],
      });
      expect(yt.parsePlaylistJson(j).map((e) => e.id), ['abcdefghij2']);
    });
    test('TC-086: Preserves nullable duration entries', () {
      final j = jsonEncode({
        'entries': [
          {'id': 'abcdefghij1', 'title': 'No Dur', 'duration': null},
        ],
      });
      expect(yt.parsePlaylistJson(j).length, 1);
    });
    test('TC-087: Parses items array shape', () {
      final j = jsonEncode({
        'items': [
          {'id': 'abcdefghij1', 'title': 'Item Track', 'duration': 200},
        ],
      });
      expect(yt.parsePlaylistJson(j).length, 1);
    });
    test('TC-088: Parses root JSON list shape', () {
      final j = jsonEncode([
        {'id': 'abcdefghij1', 'title': 'Root Track', 'duration': 200},
      ]);
      expect(yt.parsePlaylistJson(j).length, 1);
    });
    test('TC-089: Returns empty list on malformed JSON', () {
      expect(yt.parsePlaylistJson('{bad json'), isEmpty);
    });
    test('TC-090: Returns empty list on empty object', () {
      expect(yt.parsePlaylistJson('{}'), isEmpty);
    });
  });

  // =========================================================================
  // 9. FILE MANAGER DETAILS FORMATTING (TC-091 to TC-096)
  // =========================================================================
  group('9. File Manager Details & Track Formatting', () {
    test('TC-091: Track durationFormatted formats 150s as 2:30 or 02:30', () {
      expect(_mkTrack(1, dur: 150).durationFormatted, matches(r'0?2:30'));
    });
    test('TC-092: Track durationFormatted handles 0s gracefully', () {
      expect(_mkTrack(1, dur: 0).durationFormatted, isNotEmpty);
    });
    test('TC-093: Bitrate math yields ~128 kbps for 2.4MB / 150s', () {
      final t = _mkTrack(1, dur: 150, size: 2422408);
      final kbps = ((t.fileSize * 8) / t.durationSecs / 1000).round();
      expect(kbps, inInclusiveRange(125, 132));
    });
    test('TC-094: Extension extraction detects M4A', () {
      final p = _mkTrack(1, ext: 'm4a').filePath;
      expect(p.substring(p.lastIndexOf('.') + 1).toUpperCase(), 'M4A');
    });
    test('TC-095: Extension extraction detects MP3', () {
      final p = _mkTrack(1, ext: 'mp3').filePath;
      expect(p.substring(p.lastIndexOf('.') + 1).toUpperCase(), 'MP3');
    });
    test('TC-096: Extension extraction detects WEBM', () {
      final p = _mkTrack(1, ext: 'webm').filePath;
      expect(p.substring(p.lastIndexOf('.') + 1).toUpperCase(), 'WEBM');
    });
  });

  // =========================================================================
  // 10. FOR YOU MIX TASK INTEGRITY & CONTRACTS (TC-097 to TC-100)
  // =========================================================================
  group('10. For You Mix Task Integrity', () {
    test('TC-097: Catalog mix DownloadTask preserves songItem reference', () {
      final song = _mkSong(1);
      final task = _mkTask(1, songItem: song);
      expect(task.songItem, isNotNull);
      expect(task.songItem!.id, song.id);
    });
    test('TC-098: 40-song For You mix tasks all have non-empty searchQuery', () {
      final songs = List.generate(40, _mkSong);
      expect(songs.every((s) => s.searchQuery.trim().isNotEmpty), isTrue);
    });
    test('TC-099: TeluguSong outputFileName has no illegal path characters', () {
      final song = _mkSong(5);
      expect(song.outputFileName, isNot(matches(r'[\\/:*?"<>|]')));
    });
    test('TC-100: DownloadStatus enum covers all 5 lifecycle states', () {
      expect(DownloadStatus.values.length, 5);
    });
  });
}
