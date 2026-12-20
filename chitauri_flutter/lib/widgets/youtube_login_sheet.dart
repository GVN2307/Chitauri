import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:webview_flutter/webview_flutter.dart';
import '../services/youtube_service.dart';
import '../theme/pulse_theme.dart';

class YouTubeLoginSheet {
  static const String _promptedKey = 'yt_login_prompted_v1';
  static const String _loginUrl =
      'https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fm.youtube.com%2F';

  /// Prompts the user once (unless [forcePrompt] is true) whether they want to
  /// sign in to YouTube so `yt-dlp` can use authenticated cookies.
  /// Returns `true` if the user completed sign-in, `false` if skipped.
  static Future<bool> askAndSignInIfWanted(
    BuildContext context, {
    bool forcePrompt = false,
  }) async {
    final alreadySignedIn = await YouTubeService.instance.isLoggedInToYouTube();
    if (alreadySignedIn) {
      await YouTubeService.instance.syncCookiesToNative();
      return true;
    }

    if (!forcePrompt) {
      final prefs = await SharedPreferences.getInstance();
      final wasPrompted = prefs.getBool(_promptedKey) ?? false;
      if (wasPrompted) return false;
      await prefs.setBool(_promptedKey, true);
    }

    if (!context.mounted) return false;

    final wantsLogin = await showDialog<bool>(
      context: context,
      barrierDismissible: true,
      builder: (ctx) => AlertDialog(
        backgroundColor: PulseColors.surfaceContainerHigh,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
        title: const Row(
          children: [
            Icon(Icons.login_rounded, color: PulseColors.primaryMint, size: 22),
            SizedBox(width: 10),
            Expanded(
              child: Text(
                'Sign in to YouTube?',
                style: TextStyle(
                  color: PulseColors.textWhite,
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ],
        ),
        content: const Text(
          'YouTube often blocks anonymous downloads with 403 errors. Signing in lets Chitauri use your local browser cookies so downloads work reliably.\n\n'
          'Cookies stay strictly on your device. You can also skip and use the built-in QuickJS yt-dlp fallback (recommended to use a secondary Google account if you sign in).',
          style: TextStyle(
            color: PulseColors.textMuted,
            fontSize: 13.5,
            height: 1.45,
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text(
              'Skip (Use Fallback)',
              style: TextStyle(color: PulseColors.textMuted),
            ),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(
              backgroundColor: PulseColors.primaryMint,
              foregroundColor: PulseColors.onPrimary,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
              ),
            ),
            child: const Text(
              'Sign In',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
    );

    if (wantsLogin != true || !context.mounted) return false;
    return openLoginWebView(context);
  }

  /// Opens an in-app WebView for YouTube sign-in and exports cookies to `yt-dlp`.
  static Future<bool> openLoginWebView(BuildContext context) async {
    final result = await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        fullscreenDialog: true,
        builder: (_) => const _YouTubeLoginPage(),
      ),
    );
    return result == true;
  }
}

class _YouTubeLoginPage extends StatefulWidget {
  const _YouTubeLoginPage();

  @override
  State<_YouTubeLoginPage> createState() => _YouTubeLoginPageState();
}

class _YouTubeLoginPageState extends State<_YouTubeLoginPage> {
  late final WebViewController _controller;
  bool _isLoading = true;
  bool _isSaving = false;
  bool _signedInDetected = false;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(PulseColors.background)
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageStarted: (_) {
            if (mounted) setState(() => _isLoading = true);
          },
          onPageFinished: (url) async {
            if (mounted) setState(() => _isLoading = false);
            await _checkAuthState();
          },
        ),
      )
      ..loadRequest(Uri.parse(YouTubeLoginSheet._loginUrl));
  }

  Future<void> _checkAuthState() async {
    final loggedIn = await YouTubeService.instance.isLoggedInToYouTube();
    if (loggedIn && mounted && !_signedInDetected) {
      setState(() => _signedInDetected = true);
      await _finishAndSaveCookies();
    }
  }

  Future<void> _finishAndSaveCookies() async {
    if (_isSaving) return;
    setState(() => _isSaving = true);
    YouTubeService.instance.invalidateCookieCache();
    final saved = await YouTubeService.instance.syncCookiesToNative();
    if (!mounted) return;
    setState(() => _isSaving = false);

    if (saved) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('YouTube cookies saved locally for downloads.'),
          backgroundColor: PulseColors.primaryMint,
          behavior: SnackBarBehavior.floating,
        ),
      );
      Navigator.of(context).pop(true);
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No YouTube login cookies found yet. Finish signing in or skip.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: PulseColors.background,
      appBar: AppBar(
        backgroundColor: PulseColors.surfaceContainer,
        foregroundColor: PulseColors.textWhite,
        title: const Text(
          'YouTube Sign In',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
        ),
        leading: IconButton(
          icon: const Icon(Icons.close),
          tooltip: 'Skip',
          onPressed: () => Navigator.of(context).pop(false),
        ),
        actions: [
          TextButton(
            onPressed: _isSaving ? null : _finishAndSaveCookies,
            child: _isSaving
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: PulseColors.primaryMint,
                    ),
                  )
                : const Text(
                    'Done',
                    style: TextStyle(
                      color: PulseColors.primaryMint,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
          ),
        ],
        bottom: _isLoading
            ? const PreferredSize(
                preferredSize: Size.fromHeight(2),
                child: LinearProgressIndicator(
                  minHeight: 2,
                  color: PulseColors.primaryMint,
                  backgroundColor: Colors.transparent,
                ),
              )
            : null,
      ),
      body: WebViewWidget(controller: _controller),
    );
  }
}
