import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../theme/pulse_theme.dart';

class LanguageOption {
  final String key;
  final String name;
  final String nativeScript;
  final String region;

  const LanguageOption({
    required this.key,
    required this.name,
    required this.nativeScript,
    required this.region,
  });
}

class LanguageOnboardingDialog extends StatefulWidget {
  final bool isFirstLaunch;
  final List<String> initialSelected;

  const LanguageOnboardingDialog({
    super.key,
    this.isFirstLaunch = false,
    this.initialSelected = const [],
  });

  static const List<LanguageOption> availableLanguages = [
    LanguageOption(
      key: 'telugu',
      name: 'Telugu',
      nativeScript: 'తెలుగు',
      region: 'Tollywood & Andhra / Telangana',
    ),
    LanguageOption(
      key: 'tamil',
      name: 'Tamil',
      nativeScript: 'தமிழ்',
      region: 'Kollywood & Tamil Nadu',
    ),
    LanguageOption(
      key: 'malayalam',
      name: 'Malayalam',
      nativeScript: 'മലയാളം',
      region: 'Mollywood & Kerala',
    ),
    LanguageOption(
      key: 'kannada',
      name: 'Kannada',
      nativeScript: 'ಕನ್ನಡ',
      region: 'Sandalwood & Karnataka',
    ),
    LanguageOption(
      key: 'hindi',
      name: 'Hindi',
      nativeScript: 'हिन्दी',
      region: 'Bollywood & Global India',
    ),
    LanguageOption(
      key: 'english',
      name: 'English',
      nativeScript: 'Global',
      region: 'International, Pop & Synth',
    ),
  ];

  static Future<List<String>?> show(
    BuildContext context, {
    bool isFirstLaunch = false,
    List<String>? initial,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final current = initial ?? prefs.getStringList('selected_user_languages') ?? ['telugu'];

    if (!context.mounted) return null;

    return showDialog<List<String>>(
      context: context,
      barrierDismissible: !isFirstLaunch,
      builder: (ctx) => LanguageOnboardingDialog(
        isFirstLaunch: isFirstLaunch,
        initialSelected: current,
      ),
    );
  }

  @override
  State<LanguageOnboardingDialog> createState() => _LanguageOnboardingDialogState();
}

class _LanguageOnboardingDialogState extends State<LanguageOnboardingDialog> {
  late Set<String> _selected;

  @override
  void initState() {
    super.initState();
    _selected = Set.from(
      widget.initialSelected.isNotEmpty ? widget.initialSelected : ['telugu'],
    );
  }

  void _toggleLanguage(String key) {
    setState(() {
      if (_selected.contains(key)) {
        if (_selected.length > 1) {
          _selected.remove(key);
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Please select at least 1 language to personalize your feed.'),
              backgroundColor: PulseColors.surfaceContainerHigh,
              duration: Duration(seconds: 2),
            ),
          );
        }
      } else {
        _selected.add(key);
      }
    });
  }

  Future<void> _saveAndClose() async {
    if (_selected.isEmpty) return;
    final prefs = await SharedPreferences.getInstance();
    final list = _selected.toList();
    await prefs.setStringList('selected_user_languages', list);
    if (mounted) {
      Navigator.of(context).pop(list);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      backgroundColor: PulseColors.surface,
      insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: const BorderSide(color: Color(0x26FFFFFF), width: 1),
      ),
      child: Container(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 36,
                  height: 36,
                  decoration: BoxDecoration(
                    color: PulseColors.primaryMint.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Icon(
                    Icons.language,
                    color: PulseColors.primaryMint,
                    size: 20,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        widget.isFirstLaunch ? 'Welcome to Chitauri' : 'Music Languages',
                        style: const TextStyle(
                          color: PulseColors.textWhite,
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 2),
                      const Text(
                        'Select your preferred regional languages',
                        style: TextStyle(
                          color: PulseColors.textMuted,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
                if (!widget.isFirstLaunch)
                  IconButton(
                    icon: const Icon(Icons.close, color: PulseColors.textMuted, size: 20),
                    onPressed: () => Navigator.of(context).pop(),
                  ),
              ],
            ),
            const SizedBox(height: 16),
            const Divider(color: Color(0x1AFFFFFF), height: 1),
            const SizedBox(height: 14),

            Flexible(
              child: ListView.separated(
                shrinkWrap: true,
                itemCount: LanguageOnboardingDialog.availableLanguages.length,
                separatorBuilder: (_, __) => const SizedBox(height: 8),
                itemBuilder: (ctx, index) {
                  final opt = LanguageOnboardingDialog.availableLanguages[index];
                  final isChecked = _selected.contains(opt.key);

                  return InkWell(
                    onTap: () => _toggleLanguage(opt.key),
                    borderRadius: BorderRadius.circular(12),
                    child: AnimatedContainer(
                      duration: const Duration(milliseconds: 180),
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                      decoration: BoxDecoration(
                        color: isChecked
                            ? PulseColors.primaryMint.withOpacity(0.12)
                            : PulseColors.surfaceContainer,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: isChecked
                              ? PulseColors.primaryMint
                              : const Color(0x1AFFFFFF),
                          width: isChecked ? 1.5 : 1.0,
                        ),
                      ),
                      child: Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Text(
                                      opt.name,
                                      style: TextStyle(
                                        color: isChecked
                                            ? PulseColors.primaryMint
                                            : PulseColors.textWhite,
                                        fontSize: 15,
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: const Color(0x1AFFFFFF),
                                        borderRadius: BorderRadius.circular(6),
                                      ),
                                      child: Text(
                                        opt.nativeScript,
                                        style: TextStyle(
                                          color: isChecked
                                              ? PulseColors.primaryMint
                                              : PulseColors.textMuted,
                                          fontSize: 11,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  opt.region,
                                  style: const TextStyle(
                                    color: PulseColors.textMuted,
                                    fontSize: 11,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          Container(
                            width: 22,
                            height: 22,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              color: isChecked
                                  ? PulseColors.primaryMint
                                  : Colors.transparent,
                              border: Border.all(
                                color: isChecked
                                    ? PulseColors.primaryMint
                                    : PulseColors.textMuted,
                                width: 1.5,
                              ),
                            ),
                            child: isChecked
                                ? const Icon(
                                    Icons.check,
                                    color: PulseColors.onPrimary,
                                    size: 14,
                                  )
                                : null,
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
            ),

            const SizedBox(height: 18),
            SizedBox(
              width: double.infinity,
              height: 46,
              child: ElevatedButton(
                onPressed: _selected.isNotEmpty ? _saveAndClose : null,
                style: ElevatedButton.styleFrom(
                  backgroundColor: PulseColors.primaryMint,
                  disabledBackgroundColor: PulseColors.surfaceContainerHigh,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                  elevation: 0,
                ),
                child: Text(
                  widget.isFirstLaunch ? 'Explore Chitauri' : 'Save Preferences',
                  style: TextStyle(
                    color: _selected.isNotEmpty ? PulseColors.onPrimary : PulseColors.textMuted,
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
