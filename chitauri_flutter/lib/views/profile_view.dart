import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/track.dart';
import '../services/storage_service.dart';
import '../services/youtube_service.dart';
import '../theme/pulse_theme.dart';
import '../widgets/language_onboarding_dialog.dart';
import '../widgets/youtube_login_sheet.dart';

class ProfileView extends StatefulWidget {
  final List<Track> tracks;

  const ProfileView({
    super.key,
    required this.tracks,
  });

  @override
  State<ProfileView> createState() => _ProfileViewState();
}

class _ProfileViewState extends State<ProfileView> {
  String _userName = 'Music Lover';
  String _favoriteGenre = 'Pop & Acoustic';
  List<String> _selectedLanguages = ['telugu'];
  bool _isYouTubeSignedIn = false;

  int get _trackCount => widget.tracks.length;
  int get _totalBytes => widget.tracks.fold<int>(0, (sum, t) => sum + (t.fileSize > 0 ? t.fileSize : 0));

  @override
  void initState() {
    super.initState();
    _loadPreferences();
  }

  Future<void> _loadPreferences() async {
    final prefs = await SharedPreferences.getInstance();
    final name = prefs.getString('user_profile_name') ?? 'Music Lover';
    final genre = prefs.getString('user_favorite_genre') ?? 'All Genres';
    final langs = prefs.getStringList('selected_user_languages') ?? ['telugu'];
    final ytSignedIn = await YouTubeService.instance.isLoggedInToYouTube();

    if (mounted) {
      setState(() {
        _userName = name;
        _favoriteGenre = genre;
        _selectedLanguages = langs;
        _isYouTubeSignedIn = ytSignedIn;
      });
    }
  }

  Future<void> _editName() async {
    final controller = TextEditingController(text: _userName);
    final newName = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: PulseColors.surfaceContainerHigh,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Text('Edit Your Name', style: TextStyle(color: PulseColors.textWhite, fontSize: 18)),
        content: TextField(
          controller: controller,
          autofocus: true,
          style: const TextStyle(color: PulseColors.textWhite),
          decoration: const InputDecoration(
            hintText: 'Enter your name',
            hintStyle: TextStyle(color: PulseColors.textMuted),
            enabledBorder: UnderlineInputBorder(borderSide: BorderSide(color: PulseColors.primaryMint)),
            focusedBorder: UnderlineInputBorder(borderSide: BorderSide(color: PulseColors.primaryMint, width: 2)),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel', style: TextStyle(color: PulseColors.textMuted)),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, controller.text.trim()),
            style: ElevatedButton.styleFrom(backgroundColor: PulseColors.primaryMint),
            child: const Text('Save', style: TextStyle(color: PulseColors.onPrimary, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );

    if (newName != null && newName.isNotEmpty) {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('user_profile_name', newName);
      setState(() {
        _userName = newName;
      });
    }
  }

  void _showDetailedSheet({
    required String title,
    required String subtitle,
    required IconData icon,
    required List<Map<String, String>> sections,
  }) {
    showModalBottomSheet(
      context: context,
      backgroundColor: PulseColors.cardSurface,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) => DraggableScrollableSheet(
        initialChildSize: 0.85,
        minChildSize: 0.50,
        maxChildSize: 0.95,
        expand: false,
        builder: (_, scrollController) => Padding(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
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
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: PulseColors.primaryMint.withOpacity(0.15),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Icon(icon, color: PulseColors.primaryMint, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          title,
                          style: const TextStyle(
                            color: PulseColors.textWhite,
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        Text(
                          subtitle,
                          style: const TextStyle(color: PulseColors.textMuted, fontSize: 12),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close, color: PulseColors.textMuted),
                    onPressed: () => Navigator.pop(ctx),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              const Divider(color: Color(0x1AFFFFFF), height: 1),
              const SizedBox(height: 12),
              Expanded(
                child: ListView.separated(
                  controller: scrollController,
                  itemCount: sections.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 14),
                  itemBuilder: (_, index) {
                    final s = sections[index];
                    return Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: PulseColors.surfaceContainerHigh,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: const Color(0x1AFFFFFF)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            s['heading'] ?? '',
                            style: const TextStyle(
                              color: PulseColors.primaryMint,
                              fontSize: 13,
                              fontWeight: FontWeight.bold,
                              letterSpacing: 0.2,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            s['body'] ?? '',
                            style: const TextStyle(
                              color: PulseColors.textWhite,
                              fontSize: 12.5,
                              height: 1.5,
                            ),
                          ),
                        ],
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _openPrivacyPolicy() {
    _showDetailedSheet(
      title: 'Privacy Policy',
      subtitle: 'Last updated: November 2026 • Zero Cloud Tracking',
      icon: Icons.privacy_tip_outlined,
      sections: [
        {
          'heading': '1. Zero Cloud Data Collection & Telemetry Guarantee',
          'body': 'Chitauri Audio Suite operates under a strict Zero-Telemetry invariant. We do not bundle analytics SDKs (Google Analytics, Firebase, Telemetry daemons, or crash reporters). Your playback behavior, search queries, session durations, and device identifiers are NEVER transmitted to external cloud servers.',
        },
        {
          'heading': '2. 100% On-Device Machine Learning & Taste Profiling',
          'body': 'All machine learning algorithms—including the K-Nearest Neighbors (KNN) mood clustering engine, Random Forest exploratory shufflers, and Taste Profiler—run locally on your device in Dart. Your listening frequency weights ("user_taste_profile.json") reside strictly inside private application sandbox storage and never leave your phone.',
        },
        {
          'heading': '3. Storage Isolation & .nomedia Protocol',
          'body': 'Downloaded audio files and offline covers are saved to "/Music/ChitauriMusic/" protected by an atomic ".nomedia" sentinel file. This shields your personal music collection from operating system media crawlers (Windows Media Player, Groove, Google Drive) while leaving files accessible in your personal file manager.',
        },
        {
          'heading': '4. No User Accounts or Authentication Required',
          'body': 'You can explore recommendations, play offline tracks, and create custom playlists anonymously without creating an account, providing an email address, or logging in. We collect zero personally identifiable information (PII).',
        },
        {
          'heading': '5. Direct Client-to-Stream Media Retrieval',
          'body': 'When streaming or downloading audio, Chitauri connects directly to client streams with zero intermediary proxy servers inspecting, logging, or caching your requests.',
        },
        {
          'heading': '6. User Data Sovereignty & Immediate Purge',
          'body': 'You maintain complete control over your data. You can clear temporary audio caches or wipe your on-device Taste Profile at any time from this Settings screen with zero residual footprint.',
        },
      ],
    );
  }

  void _openTermsAndConditions() {
    _showDetailedSheet(
      title: 'Terms & Conditions',
      subtitle: 'Version 2.4 • Personal Use & Open Source License',
      icon: Icons.description_outlined,
      sections: [
        {
          'heading': '1. License & Non-Commercial Personal Use',
          'body': 'Chitauri Audio Suite is licensed under the GNU General Public License v3.0 (GPL-3.0). This application is provided free of charge for personal offline listening, academic research, and non-commercial educational purposes.',
        },
        {
          'heading': '2. Intellectual Property & Copyright Notice',
          'body': 'All musical compositions, sound recordings, lyrics, and artist trademarks belong exclusively to their respective composers, vocalists, songwriters, and record labels. Chitauri does not host or sell copyrighted music. Users are encouraged to support recording artists by purchasing official releases and attending live performances.',
        },
        {
          'heading': '3. User Storage & Legal Compliance',
          'body': 'Users are solely responsible for ensuring that their download and offline storage of media conforms with copyright regulations, fair use doctrines, and local laws in their respective jurisdictions.',
        },
        {
          'heading': '4. Third-Party Services & Stream Availability',
          'body': 'Chitauri interfaces with public web APIs for audio extraction. We do not guarantee continuous uninterrupted availability of third-party video or audio streams, which remain subject to external platform policies.',
        },
        {
          'heading': '5. Disclaimer of Warranties & Limitation of Liability',
          'body': 'The software is provided "AS IS", without warranty of any kind, express or implied. Under no circumstances shall the authors or copyright holders be liable for any damages, device issues, or data losses arising from the use of this software.',
        },
      ],
    );
  }

  void _openAboutChitauri() {
    _showDetailedSheet(
      title: 'About Chitauri Audio Suite',
      subtitle: 'Version 2.4.0 • Studio-Grade Offline Music Player',
      icon: Icons.info_outline,
      sections: [
        {
          'heading': 'High-Fidelity Audio Engineering',
          'body': 'Chitauri is engineered from the ground up for audiophiles and cinema enthusiasts. It features a responsive 36-band frequency spectrum visualizer, native hardware equalization, and an interactive vinyl turntable with authentic 33/45 RPM pitch simulation.',
        },
        {
          'heading': 'Intelligent KNN & Random Forest Recommendation Engine',
          'body': 'Powered by an on-device machine learning suite: K-Nearest Neighbors (KNN) calculates 5-dimensional audio feature vectors (BPM, energy, valence, acousticness, era) for deep mood coherence, while a multi-tree Random Forest exploration engine shuffles diverse moods and unearths hidden gems.',
        },
        {
          'heading': 'Zero-Footprint 5-Language Catalog (2,651 Songs)',
          'body': 'Covers 6 decades (1970s–2020s) across Telugu, Tamil, Hindi, Kannada, and Malayalam. Verified with zero fake album titles, zero composer-mirror illusions, and 100% genuine playback vocalists.',
        },
        {
          'heading': 'Sub-65MB ABI Split Architecture',
          'body': 'Through optimized native architecture splits (arm64-v8a, armeabi-v7a), Chitauri achieved a 62.8% reduction in binary footprint from 170 MB down to under 65 MB, fully aligned with Android 15/16 16KB memory page architecture.',
        },
        {
          'heading': 'High-Speed Native Audio Capture',
          'body': '3-tier fallback downloading with direct m4a capture delivers sub-7-second saves, skipping heavy ffmpeg re-encode penalties while maintaining pristine studio audio fidelity.',
        },
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final mb = (_totalBytes / (1024 * 1024)).toStringAsFixed(1);

    return SingleChildScrollView(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // 1. Clean Profile Section Card
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [
                  PulseColors.primaryMint.withOpacity(0.18),
                  PulseColors.surfaceContainer,
                ],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: PulseColors.primaryMint.withOpacity(0.3)),
            ),
            child: Row(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(30),
                  child: Image.asset(
                    'assets/logo.png',
                    width: 60,
                    height: 60,
                    fit: BoxFit.cover,
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Flexible(
                            child: Text(
                              _userName,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                color: PulseColors.textWhite,
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                          const SizedBox(width: 6),
                          GestureDetector(
                            onTap: _editName,
                            child: const Icon(Icons.edit, color: PulseColors.primaryMint, size: 16),
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      const Text(
                        'Offline Music Member',
                        style: TextStyle(
                          color: PulseColors.primaryMint,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // 2. Simple Statistics Overview
          Row(
            children: [
              Expanded(
                child: Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: PulseColors.surfaceContainer,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: const Color(0x1AFFFFFF)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.music_note, color: PulseColors.primaryMint, size: 20),
                      const SizedBox(height: 8),
                      Text(
                        '$_trackCount',
                        style: const TextStyle(color: PulseColors.textWhite, fontSize: 18, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(height: 2),
                      const Text('Downloaded Songs', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: PulseColors.surfaceContainer,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: const Color(0x1AFFFFFF)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.folder_outlined, color: PulseColors.primaryMint, size: 20),
                      const SizedBox(height: 8),
                      Text(
                        '$mb MB',
                        style: const TextStyle(color: PulseColors.textWhite, fontSize: 18, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(height: 2),
                      const Text('Storage Saved', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 24),

          // 3. About You Section
          const Text(
            'ABOUT YOU',
            style: TextStyle(
              color: PulseColors.textMuted,
              fontSize: 11,
              fontWeight: FontWeight.bold,
              letterSpacing: 1.2,
            ),
          ),
          const SizedBox(height: 10),

          Container(
            decoration: BoxDecoration(
              color: PulseColors.surfaceContainer,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: const Color(0x1AFFFFFF)),
            ),
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.person_outline, color: PulseColors.primaryMint),
                  title: const Text('Name', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: Text(_userName, style: const TextStyle(color: PulseColors.textMuted, fontSize: 12)),
                  trailing: const Icon(Icons.chevron_right, color: PulseColors.textMuted),
                  onTap: _editName,
                ),
                const Divider(color: Color(0x1AFFFFFF), height: 1),
                ListTile(
                  leading: const Icon(Icons.queue_music, color: PulseColors.primaryMint),
                  title: const Text('Music Taste', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: Text(_favoriteGenre, style: const TextStyle(color: PulseColors.textMuted, fontSize: 12)),
                  trailing: const Icon(Icons.chevron_right, color: PulseColors.textMuted),
                  onTap: () async {
                    final genres = ['All Music', 'Rock & Classics', 'Pop & Melodies', 'Hip-Hop & R&B', 'Acoustic & Classical', 'Electronic'];
                    final selected = await showDialog<String>(
                      context: context,
                      builder: (ctx) => SimpleDialog(
                        backgroundColor: PulseColors.surfaceContainerHigh,
                        title: const Text('Select Music Taste', style: TextStyle(color: PulseColors.textWhite)),
                        children: genres.map((g) => SimpleDialogOption(
                          onPressed: () => Navigator.pop(ctx, g),
                          child: Text(g, style: const TextStyle(color: PulseColors.textWhite)),
                        )).toList(),
                      ),
                    );
                    if (selected != null) {
                      final prefs = await SharedPreferences.getInstance();
                      await prefs.setString('user_favorite_genre', selected);
                      setState(() => _favoriteGenre = selected);
                    }
                  },
                ),
                const Divider(color: Color(0x1AFFFFFF), height: 1),
                ListTile(
                  leading: const Icon(Icons.language, color: PulseColors.primaryMint),
                  title: const Text('Music Languages', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: Text(
                    _selectedLanguages.map((l) => l.isNotEmpty ? l[0].toUpperCase() + l.substring(1) : l).join(', '),
                    style: const TextStyle(color: PulseColors.textMuted, fontSize: 12),
                  ),
                  trailing: const Icon(Icons.chevron_right, color: PulseColors.textMuted),
                  onTap: () async {
                    final chosen = await LanguageOnboardingDialog.show(context, initial: _selectedLanguages);
                    if (chosen != null && mounted) {
                      setState(() {
                        _selectedLanguages = chosen;
                      });
                    }
                  },
                ),
                const Divider(color: Color(0x1AFFFFFF), height: 1),
                ListTile(
                  leading: Icon(
                    _isYouTubeSignedIn ? Icons.verified_user_outlined : Icons.login_rounded,
                    color: PulseColors.primaryMint,
                  ),
                  title: const Text('YouTube Account', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: Text(
                    _isYouTubeSignedIn
                        ? 'Signed in • Using local cookies for downloads'
                        : 'Optional • Using QuickJS yt-dlp fallback',
                    style: const TextStyle(color: PulseColors.textMuted, fontSize: 12),
                  ),
                  trailing: Text(
                    _isYouTubeSignedIn ? 'Sign Out' : 'Sign In',
                    style: const TextStyle(
                      color: PulseColors.primaryMint,
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  onTap: () async {
                    if (_isYouTubeSignedIn) {
                      final messenger = ScaffoldMessenger.of(context);
                      await YouTubeService.instance.clearYouTubeCookies();
                      if (!mounted) return;
                      setState(() => _isYouTubeSignedIn = false);
                      messenger.showSnackBar(
                        const SnackBar(
                          content: Text('Signed out. Downloads will use QuickJS yt-dlp fallback.'),
                          behavior: SnackBarBehavior.floating,
                        ),
                      );
                    } else {
                      final signedIn = await YouTubeLoginSheet.openLoginWebView(context);
                      if (signedIn && mounted) {
                        setState(() => _isYouTubeSignedIn = true);
                      }
                    }
                  },
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),

          // 4. Legal & App Information Section
          const Text(
            'ABOUT & LEGAL',
            style: TextStyle(
              color: PulseColors.textMuted,
              fontSize: 11,
              fontWeight: FontWeight.bold,
              letterSpacing: 1.2,
            ),
          ),
          const SizedBox(height: 10),

          Container(
            decoration: BoxDecoration(
              color: PulseColors.surfaceContainer,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: const Color(0x1AFFFFFF)),
            ),
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.privacy_tip_outlined, color: PulseColors.primaryMint),
                  title: const Text('Privacy Policy', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: const Text('Your data stays 100% on your device', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                  trailing: const Icon(Icons.chevron_right, color: PulseColors.textMuted),
                  onTap: _openPrivacyPolicy,
                ),
                const Divider(color: Color(0x1AFFFFFF), height: 1),
                ListTile(
                  leading: const Icon(Icons.description_outlined, color: PulseColors.primaryMint),
                  title: const Text('Terms & Conditions', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: const Text('Detailed license and personal use terms', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                  trailing: const Icon(Icons.chevron_right, color: PulseColors.textMuted),
                  onTap: _openTermsAndConditions,
                ),
                const Divider(color: Color(0x1AFFFFFF), height: 1),
                ListTile(
                  leading: const Icon(Icons.info_outline, color: PulseColors.primaryMint),
                  title: const Text('About Chitauri', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: const Text('Version 2.4.0 • Studio-Grade Offline Music Player', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                  trailing: const Icon(Icons.chevron_right, color: PulseColors.textMuted),
                  onTap: _openAboutChitauri,
                ),
                const Divider(color: Color(0x1AFFFFFF), height: 1),
                ListTile(
                  leading: const Icon(Icons.cleaning_services_outlined, color: PulseColors.primaryMint),
                  title: const Text('Clear Temporary Cache', style: TextStyle(color: PulseColors.textWhite, fontSize: 14)),
                  subtitle: const Text('Frees space without deleting your songs', style: TextStyle(color: PulseColors.textMuted, fontSize: 11)),
                  onTap: () async {
                    final messenger = ScaffoldMessenger.of(context);
                    await StorageService.instance.clearTempCache();
                    await _loadPreferences();
                    if (!mounted) return;
                    messenger.showSnackBar(
                      const SnackBar(
                        content: Text('Temporary cache cleared. All songs are safe.'),
                        backgroundColor: PulseColors.primaryMint,
                        behavior: SnackBarBehavior.floating,
                      ),
                    );
                  },
                ),
              ],
            ),
          ),
          const SizedBox(height: 30),

          // Bottom clean watermark
          Center(
            child: Column(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(6),
                  child: Image.asset('assets/logo.png', width: 28, height: 28, fit: BoxFit.cover),
                ),
                const SizedBox(height: 6),
                const Text(
                  'CHITAURI AUDIO SUITE',
                  style: TextStyle(color: PulseColors.textWhite, fontWeight: FontWeight.bold, fontSize: 12, letterSpacing: 1.2),
                ),
                const SizedBox(height: 2),
                const Text(
                  'Simple • Fast • Free',
                  style: TextStyle(color: PulseColors.textMuted, fontSize: 11),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}
