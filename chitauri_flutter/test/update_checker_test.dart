import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:chitauri_flutter/services/update_checker_service.dart';
import 'package:chitauri_flutter/widgets/glassmorphic_update_dialog.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('UpdateCheckerService & GlassmorphicUpdateDialog Tests', () {
    test('isNewerVersion compares semantic version tags accurately', () {
      expect(UpdateCheckerService.isNewerVersion('v2.2.0', '2.1.0'), isTrue);
      expect(UpdateCheckerService.isNewerVersion('v2.1.1', '2.1.0'), isTrue);
      expect(UpdateCheckerService.isNewerVersion('v2.1.0', '2.1.0'), isFalse);
      expect(UpdateCheckerService.isNewerVersion('v1.0.0', '2.1.0'), isFalse);
    });

    test('shouldPromptToday enforces once-per-day and Dont remind me again', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final svc = UpdateCheckerService.instance;
      final today = DateTime(2026, 12, 7);
      final tomorrow = DateTime(2026, 12, 8);

      expect(svc.shouldPromptToday(prefs, now: today), isTrue);

      await svc.markPromptedToday(prefs, now: today);
      expect(svc.shouldPromptToday(prefs, now: today), isFalse);
      expect(svc.shouldPromptToday(prefs, now: tomorrow), isTrue);

      await svc.setDontRemindAgain(prefs, true);
      expect(svc.shouldPromptToday(prefs, now: tomorrow), isFalse);
    });

    testWidgets('GlassmorphicUpdateDialog renders update UI, checkbox, OK, and Download button', (tester) async {
      SharedPreferences.setMockInitialValues({});
      bool downloadClicked = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: GlassmorphicUpdateDialog(
              updateInfo: const AppUpdateInfo(
                latestVersion: 'v2.2.0',
                downloadUrl: UpdateCheckerService.downloadPageUrl,
                releaseNotes: 'New release',
              ),
              onDownloadPressed: () => downloadClicked = true,
            ),
          ),
        ),
      );

      expect(find.text('New Update\nAvailable'), findsOneWidget);
      expect(find.text("Don't remind me again"), findsOneWidget);
      expect(find.text('OK'), findsOneWidget);
      expect(find.text('Download Latest Version'), findsOneWidget);

      await tester.tap(find.text("Don't remind me again"));
      await tester.pump();
      await tester.tap(find.text('Download Latest Version'));
      await tester.pump();

      expect(downloadClicked, isTrue);
      final prefs = await SharedPreferences.getInstance();
      expect(prefs.getBool('update_dont_remind_again'), isTrue);
    });
  });
}
