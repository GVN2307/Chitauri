import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../services/update_checker_service.dart';

/// Displays a clear frosted glassmorphic update dialog with a transparent
/// greenish "Download Latest Version" button, a "Don't remind me again"
/// checkbox, and an "OK" dismiss button.
Future<void> showGlassmorphicUpdateDialog(
  BuildContext context,
  AppUpdateInfo updateInfo,
) {
  return showGeneralDialog<void>(
    context: context,
    barrierDismissible: true,
    barrierLabel: 'Update Available',
    barrierColor: Colors.black.withOpacity(0.55),
    transitionDuration: const Duration(milliseconds: 260),
    pageBuilder: (ctx, anim1, anim2) {
      return GlassmorphicUpdateDialog(updateInfo: updateInfo);
    },
    transitionBuilder: (ctx, anim, _, child) {
      return FadeTransition(
        opacity: CurvedAnimation(parent: anim, curve: Curves.easeOut),
        child: ScaleTransition(
          scale: Tween<double>(begin: 0.94, end: 1.0).animate(
            CurvedAnimation(parent: anim, curve: Curves.easeOutCubic),
          ),
          child: child,
        ),
      );
    },
  );
}

class GlassmorphicUpdateDialog extends StatefulWidget {
  final AppUpdateInfo updateInfo;
  final VoidCallback? onDownloadPressed;

  const GlassmorphicUpdateDialog({
    super.key,
    required this.updateInfo,
    this.onDownloadPressed,
  });

  @override
  State<GlassmorphicUpdateDialog> createState() =>
      _GlassmorphicUpdateDialogState();
}

class _GlassmorphicUpdateDialogState extends State<GlassmorphicUpdateDialog> {
  bool _dontRemindAgain = false;

  Future<void> _dismiss({bool openDownload = false}) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await UpdateCheckerService.instance.markPromptedToday(prefs);
      if (_dontRemindAgain) {
        await UpdateCheckerService.instance.setDontRemindAgain(prefs, true);
      }
    } catch (_) {}

    if (openDownload) {
      if (widget.onDownloadPressed != null) {
        widget.onDownloadPressed!();
      } else {
        await UpdateCheckerService.instance.openDownloadPage();
      }
    }
    if (mounted) {
      Navigator.of(context).pop();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Material(
        color: Colors.transparent,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(28),
            child: BackdropFilter(
              filter: ImageFilter.blur(sigmaX: 22, sigmaY: 22),
              child: Container(
                constraints: const BoxConstraints(maxWidth: 360),
                padding: const EdgeInsets.fromLTRB(24, 28, 24, 22),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(28),
                  gradient: LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [
                      Colors.white.withOpacity(0.16),
                      Colors.white.withOpacity(0.06),
                    ],
                  ),
                  border: Border.all(
                    color: Colors.white.withOpacity(0.28),
                    width: 1.2,
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.black.withOpacity(0.35),
                      blurRadius: 32,
                      offset: const Offset(0, 14),
                    ),
                  ],
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text(
                      'New Update\nAvailable',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 25,
                        fontWeight: FontWeight.w700,
                        height: 1.18,
                        letterSpacing: -0.3,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'A newer version of Chitauri (${widget.updateInfo.latestVersion}) is ready.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: Colors.white.withOpacity(0.80),
                        fontSize: 15,
                        height: 1.38,
                      ),
                    ),
                    const SizedBox(height: 20),
                    InkWell(
                      borderRadius: BorderRadius.circular(10),
                      onTap: () =>
                          setState(() => _dontRemindAgain = !_dontRemindAgain),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 8, vertical: 6),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Container(
                              width: 20,
                              height: 20,
                              decoration: BoxDecoration(
                                borderRadius: BorderRadius.circular(5),
                                color: _dontRemindAgain
                                ? const Color(0xFF10B981)
                                    .withOpacity(0.35)
                                : Colors.white.withOpacity(0.08),
                                border: Border.all(
                                  color: _dontRemindAgain
                                      ? const Color(0xFF34D399)
                                      : Colors.white.withOpacity(0.45),
                                  width: 1.2,
                                ),
                              ),
                              child: _dontRemindAgain
                                  ? const Icon(Icons.check,
                                      size: 14, color: Colors.white)
                                  : null,
                            ),
                            const SizedBox(width: 10),
                            Flexible(
                              child: Text(
                                "Don't remind me again",
                                style: TextStyle(
                                  color: Colors.white.withOpacity(0.85),
                                  fontSize: 13.5,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),
                    Row(
                      children: [
                        TextButton(
                          onPressed: () => _dismiss(openDownload: false),
                          style: TextButton.styleFrom(
                            foregroundColor:
                                Colors.white.withOpacity(0.78),
                            padding: const EdgeInsets.symmetric(
                                horizontal: 18, vertical: 12),
                          ),
                          child: const Text(
                            'OK',
                            style: TextStyle(
                              fontSize: 14.5,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: GestureDetector(
                            onTap: () => _dismiss(openDownload: true),
                            child: Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 16, vertical: 13),
                              decoration: BoxDecoration(
                                borderRadius: BorderRadius.circular(999),
                                color: const Color(0xFF10B981)
                                    .withOpacity(0.22),
                                border: Border.all(
                                  color: const Color(0xFF34D399)
                                      .withOpacity(0.85),
                                  width: 1.4,
                                ),
                                boxShadow: [
                                  BoxShadow(
                                    color: const Color(0xFF10B981)
                                        .withOpacity(0.28),
                                    blurRadius: 16,
                                    spreadRadius: 1,
                                  ),
                                ],
                              ),
                              child: const Text(
                                'Download Latest Version',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: Colors.white,
                                  fontSize: 14,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
