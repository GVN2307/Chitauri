import 'dart:async';
import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/models/track.dart';

/// Models the exact sequential token-guarded queue logic used in `_MainScreenState`.
class _IsolatedQueueHarness {
  final List<DownloadTask> tasks = [];
  bool isDownloading = false;
  int activeRunId = 0;
  int maxConcurrent = 0;
  int currentConcurrent = 0;
  final Set<int> failingPids;
  final Set<int> cancelMidFlightPids;
  final List<int> executionOrder = [];

  _IsolatedQueueHarness({
    this.failingPids = const {},
    this.cancelMidFlightPids = const {},
  });

  final Completer<void> _idle = Completer<void>();
  Future<void> get whenIdle => _idle.future;

  void enqueue(DownloadTask task) {
    final hasActiveOrQueued = tasks.any(
      (d) => d.status == DownloadStatus.downloading || d.status == DownloadStatus.queued,
    );
    if (!isDownloading && !hasActiveOrQueued) {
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
    final task = tasks[idx];
    if (task.status == DownloadStatus.downloading) {
      activeRunId++;
      task.status = DownloadStatus.cancelled;
      task.statusText = 'Cancelled';
      isDownloading = false;
      _process();
    } else if (task.status == DownloadStatus.queued) {
      task.status = DownloadStatus.cancelled;
      task.statusText = 'Cancelled';
    }
  }

  Future<void> _process() async {
    if (isDownloading) return;

    DownloadTask? nextTask;
    for (final t in tasks) {
      if (t.status == DownloadStatus.downloading) {
        nextTask = t;
        break;
      }
    }
    nextTask ??= tasks.cast<DownloadTask?>().firstWhere(
          (t) => t!.status == DownloadStatus.queued,
          orElse: () => null,
        );

    if (nextTask == null) {
      if (!_idle.isCompleted) _idle.complete();
      return;
    }

    isDownloading = true;
    final runId = ++activeRunId;
    final currentTask = nextTask;

    // Simulate async login prompt gap before execution starts
    await Future<void>.delayed(const Duration(milliseconds: 2));
    if (currentTask.status == DownloadStatus.cancelled || runId != activeRunId) {
      if (runId == activeRunId) {
        isDownloading = false;
        await _process();
      }
      return;
    }

    currentTask.status = DownloadStatus.downloading;
    currentConcurrent++;
    if (currentConcurrent > maxConcurrent) maxConcurrent = currentConcurrent;
    executionOrder.add(currentTask.pid);

    try {
      await Future<void>.delayed(const Duration(milliseconds: 5));
      if (cancelMidFlightPids.contains(currentTask.pid)) {
        cancel(currentTask.pid);
        return;
      }
      if (failingPids.contains(currentTask.pid)) {
        throw Exception('Simulated HTTP 403 / timeout for PID ${currentTask.pid}');
      }
      if (currentTask.status != DownloadStatus.cancelled && runId == activeRunId) {
        currentTask.status = DownloadStatus.completed;
        currentTask.progress = 1.0;
        currentTask.statusText = '100%';
      }
    } catch (e) {
      if (currentTask.status != DownloadStatus.cancelled && runId == activeRunId) {
        currentTask.status = DownloadStatus.failed;
        currentTask.statusText = 'Failed';
        currentTask.errorMessage = e.toString();
      }
    } finally {
      currentConcurrent--;
      if (runId == activeRunId) {
        isDownloading = false;
        await _process();
      }
    }
  }
}

void main() {
  test('20-song stress test: 6 failures & cancellations never tangle the queue', () async {
    final harness = _IsolatedQueueHarness(
      failingPids: {2, 5, 8, 12, 17},
      cancelMidFlightPids: {14},
    );

    // Enqueue 20 songs rapidly back-to-back
    for (int i = 1; i <= 20; i++) {
      harness.enqueue(DownloadTask(
        pid: i,
        videoId: 'vid_${i.toString().padLeft(7, '0')}',
        title: 'Song $i',
        channel: 'Artist $i',
      ));
    }

    await harness.whenIdle.timeout(const Duration(seconds: 5));

    final completed = harness.tasks.where((t) => t.status == DownloadStatus.completed).toList();
    final failed = harness.tasks.where((t) => t.status == DownloadStatus.failed).toList();
    final cancelled = harness.tasks.where((t) => t.status == DownloadStatus.cancelled).toList();

    expect(completed.length, 14, reason: 'All 14 healthy songs must complete');
    expect(failed.length, 5, reason: 'Only the 5 failing songs should be marked failed');
    expect(cancelled.length, 1, reason: 'Only the 1 cancelled song should be marked cancelled');
    expect(harness.maxConcurrent, 1, reason: 'Queue must never run overlapping tasks');
    expect(harness.executionOrder, List.generate(20, (i) => i + 1),
        reason: 'Songs must process in strict FIFO order');
  });
}
