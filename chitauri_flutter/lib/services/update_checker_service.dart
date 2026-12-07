import 'dart:convert';
import 'package:flutter/services.dart' show MethodChannel;
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class AppUpdateInfo {
  final String latestVersion;
  final String downloadUrl;
  final String releaseNotes;

  const AppUpdateInfo({
    required this.latestVersion,
    required this.downloadUrl,
    required this.releaseNotes,
  });
}

/// Checks GitHub Releases for newer versions of Chitauri, enforces once-per-day
/// non-compulsory prompting, respects "Don't remind me again", and redirects
/// to `https://gvn2307.github.io/Chitauri/`.
class UpdateCheckerService {
  static final UpdateCheckerService instance = UpdateCheckerService._();
  UpdateCheckerService._();

  static const String currentVersion = '2.1.0';
  static const String downloadPageUrl = 'https://gvn2307.github.io/Chitauri/';
  static const String releasesApiUrl =
      'https://api.github.com/repos/GVN2307/Chitauri/releases/latest';

  static const String _prefLastPromptDate = 'update_last_prompt_date';
  static const String _prefDontRemind = 'update_dont_remind_again';

  static const MethodChannel _channel =
      MethodChannel('com.chitauri.audio/audio_features');

  /// Compares semantic versions like `v2.2.0` vs `2.1.0`.
  static bool isNewerVersion(String remoteTag, String current) {
    final rParts = _parseVersionParts(remoteTag);
    final cParts = _parseVersionParts(current);
    for (int i = 0; i < 3; i++) {
      if (rParts[i] > cParts[i]) return true;
      if (rParts[i] < cParts[i]) return false;
    }
    return false;
  }

  static List<int> _parseVersionParts(String raw) {
    final cleaned = raw.trim().replaceFirst(RegExp(r'^[vV]'), '').split('+').first;
    final segments = cleaned.split('.');
    return List<int>.generate(3, (i) {
      if (i >= segments.length) return 0;
      return int.tryParse(segments[i].replaceAll(RegExp(r'[^0-9]'), '')) ?? 0;
    });
  }

  static String _todayKey([DateTime? now]) {
    final d = now ?? DateTime.now();
    return '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
  }

  /// Returns true only if the user has not disabled reminders and has not
  /// already been prompted today.
  bool shouldPromptToday(SharedPreferences prefs, {DateTime? now}) {
    if (prefs.getBool(_prefDontRemind) ?? false) return false;
    final lastDate = prefs.getString(_prefLastPromptDate);
    if (lastDate == _todayKey(now)) return false;
    return true;
  }

  Future<void> markPromptedToday(SharedPreferences prefs, {DateTime? now}) async {
    await prefs.setString(_prefLastPromptDate, _todayKey(now));
  }

  Future<void> setDontRemindAgain(SharedPreferences prefs, bool value) async {
    await prefs.setBool(_prefDontRemind, value);
  }

  Future<AppUpdateInfo?> checkForUpdate({
    http.Client? client,
    SharedPreferences? prefs,
    DateTime? now,
  }) async {
    final sp = prefs ?? await SharedPreferences.getInstance();
    if (!shouldPromptToday(sp, now: now)) return null;

    final httpClient = client ?? http.Client();
    try {
      final resp = await httpClient
          .get(Uri.parse(releasesApiUrl), headers: {'Accept': 'application/vnd.github+json'})
          .timeout(const Duration(seconds: 6));
      if (resp.statusCode != 200) return null;

      final data = jsonDecode(resp.body) as Map<String, dynamic>;
      final tag = (data['tag_name'] ?? '').toString().trim();
      if (tag.isEmpty || !isNewerVersion(tag, currentVersion)) return null;

      return AppUpdateInfo(
        latestVersion: tag,
        downloadUrl: downloadPageUrl,
        releaseNotes: (data['body'] ?? '').toString(),
      );
    } catch (_) {
      return null;
    } finally {
      if (client == null) {
        httpClient.close();
      }
    }
  }

  Future<bool> openDownloadPage() async {
    try {
      final ok = await _channel.invokeMethod<bool>('openExternalUrl', {
        'url': downloadPageUrl,
      });
      return ok ?? false;
    } catch (_) {
      return false;
    }
  }
}
