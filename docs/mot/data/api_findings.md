# Person A: API smoke-test findings

## Verified during local testing
- Deezer search and track-detail requests succeeded.
- Billie Jean appeared on multiple albums with the same ISRC: USSM19902991.
- Deezer returned BPM 117.1 on two entries and 0 on another.
- Zero BPM must be treated as unavailable.
- MusicBrainz ISRC lookup resolved to recording f980fc14-e29b-481d-ad3a-5ed9b4ab6340.
- Producer credits returned: Michael Jackson and Quincy Jones.
- MusicBrainz also returned intermittent HTTP 503 errors.
- Last.fm track.getSimilar returned 10 candidates.
- Tests cover one source song; broader coverage remains unverified.

## Remaining work
- Replace retired Odesli integration plans with a viable URL-resolution approach.
- Verify playlist retrieval and agree on its scope.
- Implement provider clients, validation, caching, throttling, and error handling.
- Write mocked unit tests and integrate the provider with the application.
