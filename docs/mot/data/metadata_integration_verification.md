# Apple and YouTube integration verification

Date: 2026-11-29

## Automated verification
- Full Python suite: 583 passed, 1 skipped.
- Integration tests cover successful Apple, YouTube, and YouTube Music
  metadata matches, including a visible identification warning.
- Integration tests cover rejecting conflicting recording identifiers.

## Manual verification
- Apple Music Billie Jean link displayed the specific ambiguity message.
- YouTube Billie Jean link displayed the specific ambiguity message.
- Neither ambiguous request displayed an assumed song or recommendations.

## Limitations
- Apple and YouTube identification uses metadata matching within a bounded
  Deezer search; it does not establish an authoritative cross-service identity.
- Live Apple Music identification and recommendations were verified for
  Die With A Smile; broader catalog coverage remains limited.

## Successful live YouTube verification
- URL: https://www.youtube.com/watch?v=kPa7bsKwL-c
- Song: Die With A Smile.
- Collaboration matching checks detailed catalog performer credits.
- Displayed catalog artist: Lady Gaga.
- Producer credits were displayed.
- BPM was unavailable; the interface displayed the missing-data warning.
- The metadata-based identification warning was displayed.
- Three recommendations appeared with Producer Match tags:
  Angels Like You, Blade Of Grass, and Speechless.

## Successful live Apple Music song resolution
- URL: https://music.apple.com/us/album/die-with-a-smile/1780408425?i=1780408729
- Song resolved as Die With A Smile.
- Apple supplied Lady Gaga & Bruno Mars; both performers were confirmed
  against Deezer contributor credits.
- Producer credits were displayed.
- Missing-BPM and metadata-match warnings were displayed.
- Recommendation results were visually confirmed by Julian.
