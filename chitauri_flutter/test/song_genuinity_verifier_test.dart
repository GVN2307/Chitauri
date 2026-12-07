import 'package:flutter_test/flutter_test.dart';
import 'package:chitauri_flutter/models/telugu_song.dart';
import 'package:chitauri_flutter/models/track.dart';
import 'package:chitauri_flutter/services/song_genuinity_verifier.dart';

TeluguSong _song({
  required String id,
  required String title,
  String movie = 'Ala Vaikunthapurramuloo',
  String composer = 'Thaman S',
  int year = 2020,
}) {
  return TeluguSong(
    id: id,
    title: title,
    movie: movie,
    year: year,
    decade: '2020s',
    composer: composer,
    singers: const ['Armaan Malik'],
    mood: 'Breezy Melody',
    popularity: 72,
  );
}

void main() {
  group('SongGenuinityVerifier Tests', () {
    test('normalizeTitle strips YouTube noise tags and pipe suffixes', () {
      final v = SongGenuinityVerifier.instance;
      expect(
        v.normalizeTitle('Butta Bomma Full Video Song [4K] | Allu Arjun | Thaman S'),
        'Butta Bomma',
      );
      expect(
        v.normalizeTitle('Samajavaragamana (Lyrical Video) - Full Song'),
        'Samajavaragamana',
      );
      expect(
        v.normalizeTitle('Naatu Naatu (Official Music Video) [HD]'),
        'Naatu Naatu',
      );
    });

    test('verifySync rejects non-song junk, placeholders, and invalid durations', () {
      final v = SongGenuinityVerifier.instance;

      final trailer = v.verifySync(_song(id: '1', title: 'Pushpa 2 Official Trailer'));
      expect(trailer.isGenuineSong, isFalse);
      expect(trailer.authenticityScore, lessThan(0.65));

      final interview = v.verifySync(_song(id: '2', title: 'Director Exclusive Interview'));
      expect(interview.isGenuineSong, isFalse);

      final placeholder = v.verifySync(_song(id: '3', title: 'Cinema Track', composer: 'Cinema Composer'));
      expect(placeholder.isGenuineSong, isFalse);

      final jukebox = v.verifySync(
        _song(id: '4', title: 'Hit Songs Jukebox'),
        durationSeconds: 1800,
      );
      expect(jukebox.isGenuineSong, isFalse);
    });

    test('filterAndCorrectForHome keeps genuine songs and auto-corrects noisy titles', () {
      final v = SongGenuinityVerifier.instance;
      final input = [
        _song(id: '1', title: 'Butta Bomma (Official Video) [4K]'),
        _song(id: '2', title: 'Movie Teaser Reaction'),
        _song(id: '3', title: 'Top 10 Songs of 2024'),
      ];

      final homeFeed = v.filterAndCorrectForHome(input);
      expect(homeFeed.length, 1);
      expect(homeFeed.first.title, 'Butta Bomma');
    });

    test('verifyWithSources cross-verifies iTunes + YouTube and auto-corrects metadata', () async {
      final v = SongGenuinityVerifier.instance;
      final noisy = _song(
        id: 'yt1',
        title: 'Butta Bomma Full Video Song (4K)',
        movie: 'Unknown',
        composer: 'Unknown',
      );

      final res = await v.verifyWithSources(
        noisy,
        itunesSearchFn: (_) async => [
          {
            'trackName': 'Butta Bomma',
            'artistName': 'Armaan Malik & Thaman S',
            'collectionName': 'Ala Vaikunthapurramuloo (Original Motion Picture Soundtrack)',
          },
        ],
        ytSearchFn: (_) async => [
          YouTubeVideoItem(
            id: 'abc123',
            title: 'Butta Bomma Full Video Song',
            channel: 'Aditya Music',
            duration: '3:18',
            views: '10M views',
            url: 'https://www.youtube.com/watch?v=abc123',
            thumbnailUrl: 'https://i.ytimg.com/vi/abc123/hqdefault.jpg',
          ),
          YouTubeVideoItem(
            id: 'def456',
            title: 'Butta Bomma Lyrical Video',
            channel: 'Aditya Music',
            duration: '3:22',
            views: '5M views',
            url: 'https://www.youtube.com/watch?v=def456',
            thumbnailUrl: 'https://i.ytimg.com/vi/def456/hqdefault.jpg',
          ),
        ],
      );

      expect(res.isGenuineSong, isTrue);
      expect(res.metadataVerified, isTrue);
      expect(res.authenticityScore, greaterThanOrEqualTo(0.90));
      expect(res.correctedTitle, 'Butta Bomma');
      expect(res.correctedArtist, 'Armaan Malik & Thaman S');
      expect(res.correctedMovie, contains('Ala Vaikunthapurramuloo'));
    });
  });
}
