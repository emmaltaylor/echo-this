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
- Successful live matching for additional Apple and YouTube songs remains
  to be verified.
