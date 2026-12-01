# Running Echo This

Run commands from the repository root.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

On subsequent runs, activate the existing environment; do not recreate it.

## Private configuration

Live mode no longer requires a Last.fm API key or subscription.

Keep private credentials in `.env`. Copy `.env.example` only when creating
a new configuration; do not overwrite an existing `.env`.

Configuration:
- SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET: optional; both are required
  to enable Spotify links.
- MUSICBRAINZ_USER_AGENT: identifies the application to MusicBrainz.
- ECHO_MAX_CANDIDATES: defaults to 20; allowed range 1–80. Higher values
  increase external requests and response time.

The live factory does not use LASTFM_API_KEY, ODESLI_API_KEY, or
GETSONGBPM_API_KEY. Existing unused entries may remain in your private file.

Environment variables take precedence over `.env`.
Restart the server after changing configuration.

## Demo mode

Uses the local demonstration catalog and requires no API credentials.

```bash
python -m uvicorn backend.main:app --port 8000
```

Open http://127.0.0.1:8000.

Example demonstration link:
https://demo.echothis.test/track/neon-skyline

## Live mode

Uses external music services and requires an internet connection.

```bash
python -m uvicorn backend.live_main:create_live_app --factory --port 8001
```

Open http://127.0.0.1:8001.

Stop with Control+C. This command does not automatically reload code changes.

## Supported links and identification

| Service | Identification |
|---|---|
| Deezer | Track ID, with ISRC where available |
| Spotify | Spotify track metadata mapped to Deezer using the same ISRC |
| Apple Music | Song metadata, performer credits and duration matching |
| YouTube / YouTube Music | Artist and title extracted from video metadata, then catalog matching |

Apple links must identify a song: a `/song/` link or an `/album/` link
containing an `i=` song identifier. Album-only links are not supported.

Use full song URLs. Playlist links, arbitrary websites and unsupported
short-link formats are not accepted.

Apple and YouTube matching is approximate and searches a bounded set of
catalog results. Successful matches display an identification warning.
Conflicting recording identifiers are rejected rather than selecting an
arbitrary version. Some valid song links cannot be resolved.

Comma-separated and spaced-ampersand collaborations are checked against
catalog performer credits. Version labels such as live, acoustic and
instrumental are not discarded to force a match.

## Data sources

- Deezer: catalog metadata, available BPM, public playlists, and artist
  top tracks used as recommendation candidates.
- MusicBrainz: producer credits.
- Spotify: authenticated track metadata.
- Apple iTunes: song metadata lookup.
- YouTube oEmbed: video metadata.

Candidate discovery now uses the source artist's top tracks. It does not
provide Last.fm-style similar-song discovery and can produce a narrower,
artist-focused result set.

Candidates still require a producer, BPM, or verified playlist match to
appear. Sharing an artist alone does not qualify a recommendation.

The original Last.fm client and tests remain as historical implementation
work, but the current live factory does not call Last.fm.

## Limits and missing data

- Missing BPM is represented as unavailable, never as a fabricated value.
- Missing producer or playlist information can prevent those match checks.
- Playlist matching examines a bounded public-playlist sample; it is not
  a comprehensive search of every playlist containing a song.
- The default playlist scan examines up to three playlists, two pages per
  playlist, and twenty peer-track lookups.
- Requests are throttled, with additional MusicBrainz spacing.
- MusicBrainz transient failures use bounded retries and a cooldown.
- An in-memory bounded cache reduces repeated lookups. Results missing
  producer credits have a shorter lifetime to allow recovery.
- Cache contents are cleared when the server restarts.
- External outages, regional availability and catalog changes can affect results.

## Verification

Run automated tests in a second activated terminal, or stop the server first:

```bash
python -m pytest
```

Provider unit tests use mocked responses. Passing them does not prove that
every live song or service is available.

For the frontend JavaScript checks, open:
http://127.0.0.1:8001/tests/test.html

The optional Playwright browser tests may be skipped when their dependencies
are not installed. A skipped browser test is not a completed browser check.

Live examples verified during development:

- Deezer: https://www.deezer.com/track/4603408
- Spotify: https://open.spotify.com/track/5ChkMS8OtdzJeqyybCc9R5
- YouTube: https://www.youtube.com/watch?v=kPa7bsKwL-c
- Apple: https://music.apple.com/us/album/die-with-a-smile/1780408425?i=1780408729

These are examples, not guarantees of future API availability.

Research results and manual verification notes are under `docs/mot/data/`.
